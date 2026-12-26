import re
from typing import Any, TypedDict

from app.services.csv_store import _reference_rows, filter_records, scheme_records, search_scheme_records
from app.services.eligibility import assess


class AgentState(TypedDict, total=False):
    message: str
    category: str | None
    profile: dict[str, Any]
    intent: str
    schemes: list[dict[str, Any]]
    assessments: list[dict[str, Any]]
    next_action: str
    response: str
    missing_profile_fields: list[str]
    documents: list[dict[str, Any]]
    application_steps: list[dict[str, Any]]
    trace: list[str]


def classify(message: str, category_hint: str | None) -> tuple[str | None, str]:
    text = message.casefold()
    category = category_hint
    if not category:
        for name, words in {"students": ("student", "scholarship", "study", "college"),
                            "farmers": ("farmer", "agriculture", "crop", "kisan"),
                            "housing": ("housing", "house", "awas", "pmay"),
                            "jobs": ("job", "employment", "apprentice", "career")}.items():
            if any(word in text for word in words):
                category = name
                break
    intent = "eligibility" if any(x in text for x in ("eligible", "qualify", "eligibility")) else "discover"
    if any(x in text for x in ("apply", "application", "documents")):
        intent = "application_guidance"
    return category, intent


def supervisor_agent(state: AgentState) -> AgentState:
    category, intent = classify(state.get("message", ""), state.get("category"))
    state["category"], state["intent"] = category, intent
    state["trace"] = ["supervisor"]
    return state


def citizen_profile_agent(state: AgentState) -> AgentState:
    profile = state.get("profile", {})
    message = state.get("message", "")
    if not profile.get("state"):
        match = re.search(r"\b(odisha|delhi|maharashtra|karnataka|tamil nadu|kerala|bihar|uttar pradesh)\b", message, re.I)
        if match:
            profile["state"] = match.group(1).title()
    if not profile.get("occupation"):
        for occupation in ("student", "farmer", "unemployed", "homemaker", "senior citizen", "self-employed", "employed"):
            if re.search(rf"\b{re.escape(occupation)}\b", message, re.I):
                profile["occupation"] = occupation
                break
    if not profile.get("age_range"):
        age_range = re.search(r"\b(?:age\s*)?(\d{1,2})\s*(?:-|to)\s*(\d{1,2})\b", message, re.I)
        age = re.search(r"\b(?:age\s+is\s+|i am\s+|i'm\s+)(\d{1,2})\b", message, re.I)
        if age_range:
            profile["age_range"] = f"{age_range.group(1)}-{age_range.group(2)}"
        elif age:
            profile["age_range"] = age.group(1)
    state["profile"] = {k: v for k, v in profile.items() if v is not None and v != ""}
    state["missing_profile_fields"] = [field for field in ("state", "age_range", "occupation") if not state["profile"].get(field)]
    state["trace"].append("citizen_profile")
    return state


def scheme_discovery_agent(state: AgentState) -> AgentState:
    source_rows = search_scheme_records(state.get("message"))
    rows = filter_records(source_rows, category_filter=state.get("category"),
                          state=state.get("profile", {}).get("state"),
                          district=state.get("profile", {}).get("district"), verified_only=True)
    state["schemes"] = rows[:20]
    state["trace"].append("scheme_discovery")
    return state


def eligibility_verification_agent(state: AgentState) -> AgentState:
    rules = _reference_rows("eligibility_rules", "eligibility_rules.csv")
    state["assessments"] = [assess(r.get("scheme_id", ""), state.get("profile", {}), rules) for r in state.get("schemes", [])]
    state["trace"].append("eligibility_verification")
    return state


def document_intelligence_agent(state: AgentState) -> AgentState:
    ids = {r.get("scheme_id") for r in state.get("schemes", [])}
    state["documents"] = [r for r in _reference_rows("scheme_documents", "scheme_documents.csv") if r.get("scheme_id") in ids]
    state["trace"].append("document_intelligence")
    return state


def application_assistant_agent(state: AgentState) -> AgentState:
    ids = {r.get("scheme_id") for r in state.get("schemes", [])}
    state["application_steps"] = [r for r in _reference_rows("application_steps", "application_steps.csv") if r.get("scheme_id") in ids]
    state["trace"].append("application_assistant")
    return state


def follow_up_agent(state: AgentState) -> AgentState:
    state["next_action"] = "complete_profile" if state.get("missing_profile_fields") else "review_official_sources"
    rows = state.get("schemes", [])
    state["response"] = (f"I found {len(rows)} matching scheme records in the available verified dataset." if rows
                         else "I could not find a matching published scheme in the local verified dataset. You can browse official portal sources or try a broader search.")
    state["trace"].append("follow_up")
    return state


try:
    from langgraph.graph import END, StateGraph

    graph = StateGraph(AgentState)
    graph.add_node("supervisor", supervisor_agent)
    graph.add_node("citizen_profile", citizen_profile_agent)
    graph.add_node("scheme_discovery", scheme_discovery_agent)
    graph.add_node("eligibility_verification", eligibility_verification_agent)
    graph.add_node("document_intelligence", document_intelligence_agent)
    graph.add_node("application_assistant", application_assistant_agent)
    graph.add_node("follow_up", follow_up_agent)
    graph.set_entry_point("supervisor")
    graph.add_edge("supervisor", "citizen_profile")
    graph.add_edge("citizen_profile", "scheme_discovery")
    graph.add_edge("scheme_discovery", "eligibility_verification")
    graph.add_edge("eligibility_verification", "document_intelligence")
    graph.add_edge("document_intelligence", "application_assistant")
    graph.add_edge("application_assistant", "follow_up")
    graph.add_edge("follow_up", END)
    WORKFLOW = graph.compile()
except ImportError:
    WORKFLOW = None


def invoke_workflow(state: AgentState) -> AgentState:
    if WORKFLOW is None:
        for node in (supervisor_agent, citizen_profile_agent, scheme_discovery_agent,
                     eligibility_verification_agent, document_intelligence_agent,
                     application_assistant_agent, follow_up_agent):
            state = node(state)
        return state
    return WORKFLOW.invoke(state)
