import csv
import re
from pathlib import Path
from typing import Any

from app.core.config import get_settings


def data_dir() -> Path:
    path = Path(get_settings().data_directory)
    return path if path.is_absolute() else Path.cwd() / path


def read_csv(name: str) -> list[dict[str, str]]:
    path = data_dir() / name
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return [dict(row) for row in csv.DictReader(file)]


def clean(value: Any) -> str:
    return str(value or "").strip()


def category(value: str) -> str:
    val = value.strip().lower()
    aliases = {"student": "students", "students": "students", "farmer": "farmers",
               "farmers": "farmers", "housing": "housing", "job": "jobs",
               "jobs": "jobs", "employment": "jobs", "jobs and employment": "jobs"}
    return aliases.get(val, val)


def source_status(row: dict[str, str]) -> str:
    status = clean(row.get("source_verification_status") or row.get("verification_status"))
    return status.lower() if status else "unverified"


def scheme_records() -> list[dict[str, Any]]:
    return _normalize_schemes(_reference_rows("schemes", "schemes.csv"))


def _normalize_schemes(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for row in rows:
        row["category"] = category(clean(row.get("category")))
        row["source_verification_status"] = source_status(row)
        row["published"] = clean(row.get("published")).lower() in {"true", "1", "yes"}
    return [row for row in rows if row["published"] and row["source_verification_status"] == "verified"]


def search_scheme_records(keyword: str | None) -> list[dict[str, Any]]:
    if not keyword or not keyword.strip():
        return scheme_records()
    try:
        from app.services.supabase import get_supabase
        client = get_supabase()
        if client is not None:
            terms = re.findall(r"[\w-]+", keyword.casefold())[:12]
            query = " OR ".join(terms) or keyword.strip()
            response = client.rpc("search_schemes", {"search_query": query}).execute()
            if response.data:
                return _normalize_schemes(response.data)
    except Exception:
        pass
    return filter_records(scheme_records(), keyword=keyword)


def portal_records() -> list[dict[str, Any]]:
    result = []
    for index, row in enumerate(_reference_rows("portal_sources", "portal_sources.csv"), 1):
        result.append({**row, "portal_id": clean(row.get("portal_id")) or f"portal-{index:03d}",
                       "category": category(clean(row.get("Category") or row.get("category"))),
                       "portal_name": clean(row.get("Portal_Name") or row.get("portal_name")),
                       "official_url": clean(row.get("Official_URL") or row.get("official_url")),
                       "government_level": clean(row.get("Government_Level") or row.get("government_level")),
                       "description": clean(row.get("Main_Use") or row.get("main_use") or row.get("description")),
                       "source_verification_status": clean(row.get("source_verification_status")) or "unverified",
                       "published": str(row.get("published", "true")).lower() in {"true", "1", "yes"}})
    return result


def job_records() -> list[dict[str, Any]]:
    rows = _reference_rows("job_opportunities", "job_opportunities.csv")
    return [r for r in rows if clean(r.get("status")).lower() == "verified" and
            (r.get("published") is True or clean(r.get("published")).lower() in {"true", "1", "yes"})]


def _reference_rows(table: str, filename: str) -> list[dict[str, Any]]:
    """Read Supabase as the primary source when configured; fall back to local CSV."""
    try:
        from app.services.supabase import get_supabase
        client = get_supabase()
        if client is not None:
            response = client.table(table).select("*").execute()
            # A configured but not-yet-imported Supabase table should not hide
            # the bundled verified CSV dataset used for local development.
            if response.data:
                return response.data
    except Exception:
        # Local CSV remains available during outages and before first import.
        pass
    return read_csv(filename)


def filter_records(rows: list[dict[str, Any]], *, category_filter: str | None = None,
                   state: str | None = None, district: str | None = None,
                   government_level: str | None = None, keyword: str | None = None,
                   verified_only: bool = False) -> list[dict[str, Any]]:
    key = (keyword or "").casefold().strip()
    terms = [term for term in re.findall(r"[\w-]+", key) if len(term) > 2]
    out = []
    for row in rows:
        if category_filter and category(clean(str(row.get("category", "")))) != category_filter:
            continue
        if state:
            row_state = clean(row.get("state"))
            level = clean(row.get("government_level"))
            if row_state and row_state.casefold() != state.casefold():
                continue
            if not row_state and level and level.casefold() not in {"central", "central - rural", "central - urban"} and state.casefold() not in level.casefold():
                continue
        if district and clean(row.get("district")) and district.casefold() != clean(row.get("district")).casefold():
            continue
        if government_level and government_level.casefold() not in clean(row.get("government_level")).casefold():
            continue
        if verified_only and (row.get("source_verification_status") != "verified" or not row.get("published")):
            continue
        haystack = " ".join(clean(v) for v in row.values()).casefold()
        if key and not any(token in haystack for token in (terms or [key])):
            continue
        out.append(row)
    return out
