import uuid
from pathlib import PurePath
from typing import Any

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.core.config import get_settings
from app.schemas import AssistantRequest, DiscoveryRequest, EligibilityRequest, SearchRequest
from app.services.auth import current_user, optional_current_user
from app.services.csv_store import category, filter_records, job_records, portal_records, read_csv, scheme_records, search_scheme_records, _reference_rows
from app.services.eligibility import assess
from app.services.agents import invoke_workflow
from app.services.supabase import auth_client, get_supabase, get_user_client

router = APIRouter()


def success(message: str, data: Any, request_id: str | None = None):
    extra = {}
    if isinstance(data, tuple):
        data, extra = data
    return {"success": True, "message": message, "data": data,
            "meta": {"request_id": request_id or str(uuid.uuid4()), **extra}}


def scheme_by_id(scheme_id: str):
    row = next((x for x in scheme_records() if x.get("scheme_id", "").casefold() == scheme_id.casefold()
                and x.get("published") and x.get("source_verification_status") == "verified"), None)
    if not row:
        raise HTTPException(status_code=404, detail={"code": "SCHEME_NOT_FOUND", "message": "Scheme not found"})
    return row


def validate_location(state: str | None, district: str | None) -> None:
    rows = _reference_rows("locations", "locations.csv")
    known_states = {r.get("state", "").casefold() for r in rows if r.get("state")}
    if state and known_states and state.casefold() not in known_states:
        raise HTTPException(422, detail={"code": "UNKNOWN_STATE", "message": "Choose a state or Union Territory from the location list"})
    known_districts = {r.get("district", "").casefold() for r in rows
                       if r.get("state", "").casefold() == (state or "").casefold() and r.get("district")}
    if district and known_districts and district.casefold() not in known_districts:
        raise HTTPException(422, detail={"code": "UNKNOWN_DISTRICT", "message": "Choose a district from the selected state's location list"})


class Credentials(BaseModel):
    email: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class EmailRequest(BaseModel):
    email: str


@router.get("/meta")
def meta():
    settings = get_settings()
    return success("Application metadata", {"app_name": settings.app_name, "language": settings.default_language,
                   "categories": ["students", "farmers", "housing", "jobs"], "auth_enabled": settings.supabase_configured,
                   "scheme_records": len(scheme_records()), "portal_sources": len(portal_records())})


@router.get("/categories")
def categories():
    return success("Categories retrieved", [{"id": c, "name": n} for c, n in
                   [("students", "Students"), ("farmers", "Farmers"), ("housing", "Housing"), ("jobs", "Jobs and Employment")]])


@router.get("/locations/states")
def states():
    values = sorted({r.get("state", "").strip() for r in _reference_rows("locations", "locations.csv") if r.get("state", "").strip()})
    return success("States retrieved", values)


@router.get("/locations/districts")
def districts(state: str = Query(..., min_length=2)):
    values = sorted({r.get("district", "").strip() for r in _reference_rows("locations", "locations.csv")
                     if r.get("district", "").strip() and r.get("state", "").casefold() == state.casefold()})
    return success("Districts retrieved", values)


@router.get("/portal-sources")
def portals(category_filter: str | None = Query(None, alias="category"), government_level: str | None = None,
            state: str | None = None, keyword: str | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    rows = filter_records(portal_records(), category_filter=category(category_filter) if category_filter else None,
                          government_level=government_level, state=state, keyword=keyword)
    return success("Portal sources retrieved", (rows[offset:offset + limit], {"total": len(rows)}))


@router.get("/portal-sources/{portal_id}")
def portal_detail(portal_id: str):
    row = next((r for r in portal_records() if r["portal_id"] == portal_id), None)
    if not row:
        try:
            row = portal_records()[int(portal_id) - 1]
        except (ValueError, IndexError):
            raise HTTPException(404, detail={"code": "PORTAL_NOT_FOUND", "message": "Portal source not found"})
    return success("Portal source retrieved", row)


@router.get("/schemes")
def schemes(category_filter: str | None = Query(None, alias="category"), state: str | None = None,
            district: str | None = None, government_level: str | None = None, scheme_status: str | None = None,
            keyword: str | None = None, verified_only: bool = False, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    validate_location(state, district)
    source_rows = search_scheme_records(keyword) if keyword else scheme_records()
    rows = filter_records(source_rows, category_filter=category(category_filter) if category_filter else None,
                          state=state, district=district, government_level=government_level,
                          keyword=None if keyword and source_rows is not None else keyword, verified_only=verified_only)
    if scheme_status:
        rows = [r for r in rows if r.get("scheme_status", "").casefold() == scheme_status.casefold()]
    return success("Schemes retrieved", (rows[offset:offset + limit], {"total": len(rows), "available": len(rows) > 0}))


@router.post("/schemes/search")
def scheme_search(request: SearchRequest):
    validate_location(request.state, request.district)
    source_rows = search_scheme_records(request.keyword) if request.keyword else scheme_records()
    rows = filter_records(source_rows, category_filter=request.category, state=request.state,
                          district=request.district, government_level=request.government_level,
                          keyword=None if request.keyword and source_rows is not None else request.keyword, verified_only=request.verified_only)
    if request.scheme_status:
        rows = [row for row in rows if row.get("scheme_status", "").casefold() == request.scheme_status.casefold()]
    return success("Schemes retrieved", (rows[request.offset:request.offset + request.limit], {"total": len(rows)}))


@router.get("/jobs/opportunities")
def job_opportunities(keyword: str | None = None, state: str | None = None,
                      limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    rows = filter_records(job_records(), keyword=keyword, state=state)
    return success("Verified job opportunities retrieved", (rows[offset:offset + limit], {"total": len(rows)}))


@router.get("/schemes/{scheme_id}")
@router.get("/schemes/{scheme_id}/details")
def scheme_detail(scheme_id: str):
    row = scheme_by_id(scheme_id)
    sources = [row.get("source_url") or row.get("official_url")] if row.get("source_url") or row.get("official_url") else []
    return success("Scheme details retrieved", {**row, "eligibility_rules": [r for r in _reference_rows("eligibility_rules", "eligibility_rules.csv") if r.get("scheme_id") == scheme_id],
                   "documents": [r for r in _reference_rows("scheme_documents", "scheme_documents.csv") if r.get("scheme_id") == scheme_id],
                   "application_steps": [r for r in _reference_rows("application_steps", "application_steps.csv") if r.get("scheme_id") == scheme_id],
                   "source_status": row.get("source_verification_status", "unavailable"),
                   "official_source": sources[0] if sources else "official_source_unavailable"})


@router.get("/schemes/{scheme_id}/documents")
def scheme_documents(scheme_id: str):
    scheme_by_id(scheme_id)
    return success("Scheme document requirements retrieved", [r for r in _reference_rows("scheme_documents", "scheme_documents.csv") if r.get("scheme_id") == scheme_id])


@router.get("/schemes/{scheme_id}/application-steps")
def application_steps(scheme_id: str):
    scheme_by_id(scheme_id)
    return success("Application steps retrieved", [r for r in _reference_rows("application_steps", "application_steps.csv") if r.get("scheme_id") == scheme_id])


@router.get("/schemes/{scheme_id}/sources")
def scheme_sources(scheme_id: str):
    row = scheme_by_id(scheme_id)
    source = row.get("source_url") or row.get("official_url")
    return success("Scheme source retrieved", {"source_status": row.get("source_verification_status", "unavailable"),
                   "source_url": source or "official_source_unavailable", "source_name": row.get("source_name", ""),
                   "last_verified_at": row.get("last_verified_at", "")})


@router.post("/discovery/matches")
def discovery(request: DiscoveryRequest):
    validate_location(request.location.state or request.profile.state,
                      request.location.district or request.profile.district)
    rows = filter_records(scheme_records(), category_filter=request.category, state=request.location.state or request.profile.state,
                          district=request.location.district or request.profile.district)
    rules = read_csv("eligibility_rules.csv")
    matches = []
    for row in rows:
        assessment = assess(row.get("scheme_id", ""), request.profile.model_dump(), rules)
        matches.append({"scheme": row, "eligibility": assessment, "why_it_appeared": "Category and location filters matched; profile conditions are evaluated separately.",
                        "next_step": "Review the official source and complete missing profile details."})
    return success("Possible matches retrieved", (matches, {"count": len(matches), "verified_dataset_only": True}))


@router.post("/eligibility/assess")
def eligibility(request: EligibilityRequest):
    scheme_by_id(request.scheme_id)
    return success("Preliminary eligibility assessment completed", assess(request.scheme_id, request.profile.model_dump(), _reference_rows("eligibility_rules", "eligibility_rules.csv")))


@router.post("/eligibility/bulk-assess")
def bulk_eligibility(request: DiscoveryRequest):
    validate_location(request.location.state or request.profile.state,
                      request.location.district or request.profile.district)
    rules = _reference_rows("eligibility_rules", "eligibility_rules.csv")
    rows = filter_records(scheme_records(), category_filter=request.category,
                          state=request.location.state or request.profile.state,
                          district=request.location.district or request.profile.district)
    return success("Preliminary assessments completed", [assess(r.get("scheme_id", ""), request.profile.model_dump(), rules) for r in rows])


@router.post("/schemes/{scheme_id}/prepare-application")
def prepare_application(scheme_id: str, profile: dict[str, Any]):
    scheme = scheme_by_id(scheme_id)
    docs = [d for d in _reference_rows("scheme_documents", "scheme_documents.csv") if d.get("scheme_id") == scheme_id]
    steps = [s for s in _reference_rows("application_steps", "application_steps.csv") if s.get("scheme_id") == scheme_id]
    missing = [k for k in ("state", "district", "age_range", "occupation", "income_range") if not profile.get(k)]
    return success("Application preparation checklist ready", {"scheme_id": scheme_id, "scheme_name": scheme.get("scheme_name"),
                   "documents": docs, "steps": steps, "missing_profile_fields": missing,
                   "official_application_url": scheme.get("application_url") or "official_source_unavailable",
                   "submission_performed": False})


@router.post("/assistant/chat")
async def assistant(request: AssistantRequest, user=Depends(optional_current_user)):
    from app.services.llm import grounded_answer
    result = invoke_workflow({"message": request.message, "category": request.category,
                              "profile": request.profile.model_dump()})
    response = await grounded_answer(request.message, result["schemes"], request.language)
    provider_answer = response is not None
    if response is None:
        language = request.language.lower().split("-")[0]
        if not result["schemes"]:
            response = {"hi": "स्थानीय सत्यापित योजना डेटासेट में मेल खाती प्रकाशित योजना नहीं मिली। आप आधिकारिक पोर्टल देख सकते हैं या व्यापक खोज आज़मा सकते हैं।",
                        "or": "ସ୍ଥାନୀୟ ଯାଞ୍ଚିତ ଯୋଜନା ତଥ୍ୟରେ ମେଳ ଖାଉଥିବା ପ୍ରକାଶିତ ଯୋଜନା ମିଳିଲା ନାହିଁ। ଆପଣ ସରକାରୀ ପୋର୍ଟାଲ ଦେଖନ୍ତୁ କିମ୍ବା ଅଧିକ ବ୍ୟାପକ ଖୋଜ କରନ୍ତୁ।"}.get(language, result["response"])
        else:
            response = result["response"]
    workflow_id = None
    if user is not None:
        try:
            saved = _user_table("workflow_runs", user).insert({
                "user_id": user.id, "objective": request.message[:8000], "category": result.get("category"),
                "status": "completed", "current_step": result.get("next_action"),
                "state": {"intent": result.get("intent"), "next_action": result.get("next_action"),
                          "agents_run": result.get("trace", [])},
                "pending_user_actions": result.get("missing_profile_fields", [])}).execute().data
            if saved:
                workflow_id = saved[0]["id"]
                step_rows = [{"workflow_id": workflow_id, "step_number": i, "agent_name": name,
                              "status": "completed", "result_summary": "Agent step completed."}
                             for i, name in enumerate(result.get("trace", []), 1)]
                if step_rows:
                    _user_table("workflow_steps", user).insert(step_rows).execute()
                    _user_table("agent_logs", user).insert([{"workflow_id": workflow_id, "user_id": user.id,
                        "agent_name": name, "event_type": "completed", "metadata": {"step_number": i}}
                        for i, name in enumerate(result.get("trace", []), 1)]).execute()
        except Exception:
            workflow_id = None
    return success("Assistant response generated", {"response": response, "intent": result["intent"],
                   "category": result.get("category"), "schemes": result["schemes"],
                   "assessments": result["assessments"], "source_references": [r.get("source_url") for r in result["schemes"] if r.get("source_url")],
                   "recommended_next_action": result["next_action"],
                   "additional_information_required": result.get("missing_profile_fields", []),
                   "language": request.language, "language_support": "provider_generated" if provider_answer else "localized_no_match_fallback_or_english",
                   "workflow": {"id": workflow_id, "persisted": workflow_id is not None,
                                "agents_run": result.get("trace", []), "steps": min(len(result.get("trace", [])), 7)}})


@router.get("/workflows")
def list_workflows(user=Depends(current_user)):
    rows = _user_table("workflow_runs", user).select("id,objective,category,status,current_step,pending_user_actions,last_activity_at,created_at").eq("user_id", user.id).order("last_activity_at", desc=True).limit(100).execute().data
    return success("Workflows retrieved", rows)


@router.get("/workflows/{workflow_id}")
def workflow_detail(workflow_id: str, user=Depends(current_user)):
    row = _user_table("workflow_runs", user).select("*").eq("id", workflow_id).eq("user_id", user.id).maybe_single().execute().data
    if not row:
        raise HTTPException(404, detail={"code": "WORKFLOW_NOT_FOUND", "message": "Workflow not found"})
    steps = _user_table("workflow_steps", user).select("*").eq("workflow_id", workflow_id).order("step_number").execute().data
    return success("Workflow retrieved", {"run": row, "steps": steps})


@router.post("/auth/signin")
def auth_signin(credentials: Credentials):
    try:
        result = auth_client().auth.sign_in_with_password({"email": credentials.email, "password": credentials.password})
        return success("Signed in", result.model_dump())
    except RuntimeError as exc:
        raise HTTPException(503, detail={"code": "AUTH_UNAVAILABLE", "message": str(exc)}) from exc
    except Exception as exc:
        raise HTTPException(401, detail={"code": "INVALID_CREDENTIALS", "message": "Unable to sign in with those credentials"}) from exc


@router.post("/auth/signup")
def auth_signup(credentials: Credentials):
    try:
        return success("Account created", auth_client().auth.sign_up({"email": credentials.email, "password": credentials.password}).model_dump())
    except RuntimeError as exc:
        raise HTTPException(503, detail={"code": "AUTH_UNAVAILABLE", "message": str(exc)})


@router.post("/auth/signout")
async def auth_signout(user=Depends(current_user)):
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(8)) as client:
            response = await client.post(f"{settings.supabase_url.rstrip('/')}/auth/v1/logout",
                headers={"apikey": settings.supabase_anon_key or settings.supabase_publishable_key,
                         "Authorization": f"Bearer {user.access_token}"})
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(503, detail={"code": "AUTH_UNAVAILABLE", "message": "Could not revoke Supabase session"}) from exc
    return success("Signed out", {})


@router.post("/auth/refresh")
def auth_refresh(request: RefreshRequest):
    return success("Session refreshed", auth_client().auth.refresh_session(request.refresh_token).model_dump())


@router.post("/auth/password/reset")
def password_reset(request: EmailRequest):
    auth_client().auth.reset_password_for_email(request.email)
    return success("Password reset requested", {})


@router.post("/auth/password/update")
async def password_update(request: dict[str, str], user=Depends(current_user)):
    if not request.get("password"):
        raise HTTPException(422, detail={"code": "PASSWORD_REQUIRED", "message": "password is required"})
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(8)) as client:
            response = await client.put(f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
                headers={"apikey": settings.supabase_anon_key or settings.supabase_publishable_key,
                         "Authorization": f"Bearer {user.access_token}"}, json={"password": request["password"]})
            response.raise_for_status()
            return success("Password updated", {"id": user.id})
    except httpx.HTTPError as exc:
        raise HTTPException(400, detail={"code": "PASSWORD_UPDATE_FAILED", "message": "Password update failed"}) from exc


@router.get("/auth/me")
def auth_me(user=Depends(current_user)):
    return success("Current user retrieved", {"id": user.id, "email": user.email})


@router.get("/profile")
def get_profile(user=Depends(current_user)):
    return success("Profile retrieved", _user_table("profiles", user).select("*").eq("id", user.id).maybe_single().execute().data)


@router.put("/profile")
def put_profile(payload: dict[str, Any], user=Depends(current_user)):
    return success("Profile saved", _user_table("profiles", user).upsert({**payload, "id": user.id}).execute().data)


@router.delete("/profile")
def delete_profile(user=Depends(current_user)):
    _user_table("profiles", user).delete().eq("id", user.id).execute()
    return success("Profile deleted", {})


def _user_table(name: str, user):
    client = get_user_client(user.access_token)
    if client is None:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Supabase is not configured"})
    return client.table(name)


@router.get("/saved-schemes")
def saved_schemes(user=Depends(current_user)):
    return success("Saved schemes retrieved", _user_table("saved_schemes", user).select("*").eq("user_id", user.id).execute().data)


@router.post("/saved-schemes")
def save_scheme(payload: dict[str, str], user=Depends(current_user)):
    return success("Scheme saved", _user_table("saved_schemes", user).upsert({"user_id": user.id, "scheme_id": payload["scheme_id"]}).execute().data)


@router.delete("/saved-schemes/{scheme_id}")
def unsave_scheme(scheme_id: str, user=Depends(current_user)):
    _user_table("saved_schemes", user).delete().eq("user_id", user.id).eq("scheme_id", scheme_id).execute()
    return success("Saved scheme removed", {})


@router.get("/saved-searches")
def saved_searches(user=Depends(current_user)):
    return success("Saved searches retrieved", _user_table("saved_searches", user).select("*").eq("user_id", user.id).execute().data)


@router.post("/saved-searches")
def save_search(payload: dict[str, Any], user=Depends(current_user)):
    return success("Search saved", _user_table("saved_searches", user).insert({"user_id": user.id,
                   "name": payload.get("name", "Saved search"), "query": payload.get("query", {})}).execute().data)


@router.delete("/saved-searches/{saved_search_id}")
def delete_saved_search(saved_search_id: str, user=Depends(current_user)):
    _user_table("saved_searches", user).delete().eq("id", saved_search_id).eq("user_id", user.id).execute()
    return success("Saved search deleted", {})


@router.get("/applications")
def applications(user=Depends(current_user)):
    return success("Applications retrieved", _user_table("applications", user).select("*").eq("user_id", user.id).execute().data)


@router.post("/applications/drafts")
def create_application(payload: dict[str, Any], user=Depends(current_user)):
    return success("Application draft saved", _user_table("applications", user).insert({**payload, "user_id": user.id, "submission_status": "draft"}).execute().data)


@router.get("/applications/{application_id}")
def application_detail(application_id: str, user=Depends(current_user)):
    return success("Application retrieved", _user_table("applications", user).select("*").eq("id", application_id).eq("user_id", user.id).single().execute().data)


@router.patch("/applications/{application_id}")
def update_application(application_id: str, payload: dict[str, Any], user=Depends(current_user)):
    submission_status = payload.get("submission_status")
    if submission_status is not None and submission_status not in ("draft", "prepared"):
        raise HTTPException(422, detail={"code": "APPLICATION_SUBMISSION_DISABLED", "message": "The backend does not submit applications"})
    return success("Application updated", _user_table("applications", user).update(payload).eq("id", application_id).eq("user_id", user.id).execute().data)


@router.get("/tasks")
def tasks(user=Depends(current_user)):
    return success("Tasks retrieved", _user_table("application_tasks", user).select("*").eq("user_id", user.id).execute().data)


@router.post("/tasks")
def create_task(payload: dict[str, Any], user=Depends(current_user)):
    return success("Task created", _user_table("application_tasks", user).insert({**payload, "user_id": user.id, "status": "pending"}).execute().data)


@router.patch("/tasks/{task_id}")
def update_task(task_id: str, payload: dict[str, Any], user=Depends(current_user)):
    return success("Task updated", _user_table("application_tasks", user).update(payload).eq("id", task_id).eq("user_id", user.id).execute().data)


@router.delete("/tasks/{task_id}")
def delete_task(task_id: str, user=Depends(current_user)):
    _user_table("application_tasks", user).delete().eq("id", task_id).eq("user_id", user.id).execute()
    return success("Task deleted", {})


@router.get("/notifications")
def notifications(user=Depends(current_user)):
    return success("Notifications retrieved", _user_table("notifications", user).select("*").eq("user_id", user.id).execute().data)


@router.post("/notifications")
def create_notification(payload: dict[str, Any], user=Depends(current_user)):
    return success("Notification record created; delivery has not been attempted", _user_table("notifications", user).insert({**payload, "user_id": user.id, "status": "pending"}).execute().data)


@router.patch("/notifications/{notification_id}")
def update_notification(notification_id: str, payload: dict[str, Any], user=Depends(current_user)):
    if payload.get("status") in ("delivered", "failed"):
        raise HTTPException(422, detail={"code": "DELIVERY_STATE_MANAGED_BY_PROVIDER", "message": "Only a delivery provider can mark a notification delivered or failed"})
    if payload.get("status") is not None and payload["status"] not in ("pending", "scheduled", "read"):
        raise HTTPException(422, detail={"code": "INVALID_NOTIFICATION_STATUS", "message": "Unsupported notification status"})
    return success("Notification updated", _user_table("notifications", user).update(payload).eq("id", notification_id).eq("user_id", user.id).execute().data)


@router.post("/documents/analyze")
async def analyze_document(file: UploadFile = File(...), user=Depends(current_user)):
    settings = get_settings()
    if file.content_type not in {"application/pdf", "image/jpeg", "image/png"}:
        raise HTTPException(415, detail={"code": "UNSUPPORTED_FILE", "message": "Only PDF, JPG, and PNG files are supported"})
    data = await file.read(settings.max_upload_size_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(413, detail={"code": "FILE_TOO_LARGE", "message": "Upload exceeds configured limit"})
    signatures = {"application/pdf": data.startswith(b"%PDF-"), "image/jpeg": data.startswith(b"\xff\xd8\xff"),
                  "image/png": data.startswith(b"\x89PNG\r\n\x1a\n")}
    if not signatures.get(file.content_type, False):
        raise HTTPException(415, detail={"code": "INVALID_FILE_CONTENT", "message": "File content does not match its declared type"})
    extracted = ""
    if file.content_type == "application/pdf":
        import fitz
        doc = fitz.open(stream=data, filetype="pdf")
        if doc.page_count > 100:
            doc.close()
            raise HTTPException(413, detail={"code": "TOO_MANY_PAGES", "message": "PDF documents are limited to 100 pages"})
        extracted = "\n".join(doc.load_page(i).get_text() for i in range(doc.page_count))[:50000]
        doc.close()
    document_id = str(uuid.uuid4())
    safe_filename = PurePath(file.filename or "upload").name.replace("/", "_").replace("\\", "_")[:120]
    storage_path = f"{user.id}/{document_id}/{safe_filename}"
    key = settings.supabase_anon_key or settings.supabase_publishable_key
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20)) as client:
            stored = await client.post(f"{settings.supabase_url.rstrip('/')}/storage/v1/object/{settings.storage_bucket}/{storage_path}",
                headers={"apikey": key, "Authorization": f"Bearer {user.access_token}",
                         "Content-Type": file.content_type, "x-upsert": "false"}, content=data)
            stored.raise_for_status()
            stored_upload = True
        metadata = {"id": document_id, "user_id": user.id, "document_name": safe_filename,
                    "content_type": file.content_type, "storage_path": storage_path, "byte_size": len(data),
                    "analysis_metadata": {"text_extracted": bool(extracted), "verification": "not_authenticated"}}
        _user_table("user_documents", user).insert(metadata).execute()
    except Exception as exc:
        if "stored_upload" in locals():
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(5)) as cleanup_client:
                    await cleanup_client.delete(f"{settings.supabase_url.rstrip('/')}/storage/v1/object/{settings.storage_bucket}",
                        headers={"apikey": key, "Authorization": f"Bearer {user.access_token}"}, json={"prefixes": [storage_path]})
            except Exception:
                pass
        raise HTTPException(503, detail={"code": "DOCUMENT_STORAGE_ERROR", "message": "Private document storage is unavailable"}) from exc
    return success("Document analyzed and stored privately; OCR identity verification is not performed", {
        "document_id": document_id, "filename": file.filename, "content_type": file.content_type,
        "text_excerpt": extracted, "verification": "not_authenticated"})


@router.get("/documents")
def list_documents(user=Depends(current_user)):
    result = _user_table("user_documents", user).select("id,scheme_id,application_id,document_name,content_type,byte_size,analysis_metadata,created_at").eq("user_id", user.id).execute()
    return success("Documents retrieved", result.data)


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, user=Depends(current_user)):
    rows = _user_table("user_documents", user).select("id,storage_path").eq("id", document_id).eq("user_id", user.id).execute().data or []
    if not rows:
        raise HTTPException(404, detail={"code": "DOCUMENT_NOT_FOUND", "message": "Document not found"})
    settings = get_settings()
    async with httpx.AsyncClient(timeout=httpx.Timeout(10)) as client:
        response = await client.delete(f"{settings.supabase_url.rstrip('/')}/storage/v1/object/{settings.storage_bucket}",
            headers={"apikey": settings.supabase_anon_key or settings.supabase_publishable_key,
                     "Authorization": f"Bearer {user.access_token}"}, json={"prefixes": [rows[0]["storage_path"]]})
        if response.is_error:
            raise HTTPException(503, detail={"code": "DOCUMENT_STORAGE_ERROR", "message": "Could not delete private document"})
    _user_table("user_documents", user).delete().eq("id", document_id).eq("user_id", user.id).execute()
    return success("Document deleted", {})
