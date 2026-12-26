"""Validate and idempotently import the CSV source datasets."""
import argparse
import csv
import json
import sys
from datetime import date
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from uuid import NAMESPACE_URL, uuid5

from app.core.config import get_settings
from app.services.csv_store import category

SCHEMAS = {
    "portal_sources.csv": ("portal_sources", ("Portal_Name", "Official_URL"), "portal_id", ("portal_name", "official_url")),
    "schemes.csv": ("schemes", ("scheme_id", "scheme_name", "category", "government_level", "scheme_description", "source_verification_status", "published"), "scheme_id", ()),
    "eligibility_rules.csv": ("eligibility_rules", ("rule_id", "scheme_id", "field_name", "operator", "expected_value"), "rule_id", ()),
    "scheme_documents.csv": ("scheme_documents", ("document_id", "scheme_id", "document_name"), "document_id", ()),
    "application_steps.csv": ("application_steps", ("step_id", "scheme_id", "step_number", "step_title", "instructions"), "step_id", ()),
    "job_opportunities.csv": ("job_opportunities", ("opportunity_id", "title", "organization", "official_url", "source_url"), "opportunity_id", ()),
    "locations.csv": ("locations", ("state", "district", "status"), None, ()),
}
OPERATORS = {"equals", "not_equals", "greater_than", "greater_than_or_equal", "less_than", "less_than_or_equal", "between", "in", "contains", "boolean"}
CATEGORY_ALIASES = {"student": "students", "students": "students", "farmer": "farmers", "farmers": "farmers", "housing": "housing", "job": "jobs", "jobs": "jobs", "employment": "jobs"}
VALID_CATEGORIES = {"students", "farmers", "housing", "jobs"}


def read_file(path: Path, table: str, required: tuple[str, ...]) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames or []
            if not fields:
                return [], ["missing header row"]
            if table == "portal_sources" and "Portal_Name" not in fields and "portal_name" in fields:
                required = ("portal_name", "official_url")
            missing = set(required) - set(fields)
            if missing:
                return [], ["missing columns: " + ", ".join(sorted(missing))]
            rows = []
            for line, raw in enumerate(reader, 2):
                if None in raw:
                    errors.append(f"line {line}: too many values")
                    continue
                row = {k: (v or "").strip() for k, v in raw.items()}
                if not any(row.values()):
                    continue
                rows.append(row)
    except (OSError, UnicodeError, csv.Error) as exc:
        return [], [f"CSV read error: {exc}"]
    return rows, errors


def normalize(row: dict, filename: str) -> dict:
    out = dict(row)
    if filename == "portal_sources.csv":
        out = {"portal_id": row.get("portal_id") or str(uuid5(NAMESPACE_URL, row.get("Official_URL") or row.get("official_url", ""))),
               "category": CATEGORY_ALIASES.get((row.get("Category") or row.get("category", "")).strip().lower(), (row.get("Category") or row.get("category", "")).strip().lower()),
               "government_level": row.get("Government_Level") or row.get("government_level", ""),
               "state": row.get("state", ""), "portal_name": row.get("Portal_Name") or row.get("portal_name", ""),
               "official_url": row.get("Official_URL") or row.get("official_url", ""),
               "main_use": row.get("Main_Use") or row.get("main_use", ""), "jansathi_use": row.get("JanSathi_Use") or row.get("jansathi_use", ""),
               "portal_role": row.get("Portal_Role") or row.get("portal_role", ""), "notes": row.get("Notes") or row.get("notes", ""),
               "source_verification_status": "unverified", "last_verified_at": None, "published": True}
    elif "category" in out:
        out["category"] = category(out["category"])
        if out["category"] not in VALID_CATEGORIES:
            out["_error"] = f"invalid category {out['category']}"
    if filename == "job_opportunities.csv":
        out["published"] = (out.get("status", "").casefold() == "verified" and
                            bool(out.get("official_url")) and bool(out.get("last_verified_at")))
    if filename == "eligibility_rules.csv" and out.get("operator", "").lower() not in OPERATORS:
        out["_error"] = f"invalid operator {out['operator']}"
    if filename in {"portal_sources.csv", "schemes.csv", "job_opportunities.csv"}:
        for field in ("official_url", "source_url", "Official_URL"):
            url = out.get(field, "")
            if url and (urlparse(url).scheme not in {"http", "https"} or not urlparse(url).netloc):
                out["_error"] = f"invalid URL in {field}"
    date_fields = {"schemes.csv": ("effective_from", "effective_to", "last_verified_at"),
                   "eligibility_rules.csv": ("effective_from", "effective_to"),
                   "job_opportunities.csv": ("application_start", "application_deadline", "last_verified_at"),
                   "locations.csv": ("last_verified_at",)}.get(filename, ())
    for field in date_fields:
        value = out.get(field, "")
        if value:
            try:
                date.fromisoformat(value[:10])
            except ValueError:
                out["_error"] = f"invalid ISO date in {field}"
    if filename == "locations.csv" and out.get("source_url"):
        url = urlparse(out["source_url"])
        if url.scheme not in {"http", "https"} or not url.netloc:
            out["_error"] = "invalid URL in source_url"
    return out


def validate(directory: Path) -> dict:
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "files": {}, "errors": [], "warnings": []}
    discovered = sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*.csv") if "import_reports" not in p.parts)
    report["discovered_csv_files"] = discovered
    supported = set(SCHEMAS)
    for relative in discovered:
        if Path(relative).name in supported:
            continue
        try:
            with (directory / relative).open("r", encoding="utf-8-sig", newline="") as file:
                header = next(csv.reader(file), [])
            report["files"][relative] = {"records": "not counted", "status": "not_imported", "columns": header, "errors": []}
            report["warnings"].append(f"{relative}: inspected but not a configured source dataset; excluded from import")
        except Exception as exc:
            report["files"][relative] = {"records": 0, "status": "invalid", "errors": [str(exc)]}
    records: dict[str, list[dict]] = {}
    for filename, (table, required, key, _) in SCHEMAS.items():
        path = directory / filename
        if not path.exists():
            report["files"][filename] = {"records": 0, "status": "missing", "errors": []}
            report["warnings"].append(f"{filename}: absent, no records available")
            continue
        rows, errors = read_file(path, table, required)
        normalized = [normalize(r, filename) for r in rows]
        ids: set[str] = set()
        for idx, row in enumerate(normalized, 2):
            if row.get("_error"):
                errors.append(f"line {idx}: {row['_error']}")
            if key or filename == "locations.csv":
                record_id = row.get(key, "") if key else "|".join((row.get("state", "").casefold(), row.get("district", "").casefold()))
                if not record_id:
                    errors.append(f"line {idx}: missing {key}")
                elif record_id in ids:
                    errors.append(f"line {idx}: duplicate {key}={record_id}")
                ids.add(record_id)
        records[filename] = normalized
        report["files"][filename] = {"records": len(rows), "status": "valid" if not errors else "invalid", "errors": errors}
    scheme_ids = {r.get("scheme_id") for r in records.get("schemes.csv", [])}
    for filename in ("eligibility_rules.csv", "scheme_documents.csv", "application_steps.csv"):
        for n, row in enumerate(records.get(filename, []), 2):
            if row.get("scheme_id") not in scheme_ids:
                report["files"].setdefault(filename, {"records": len(records.get(filename, [])), "status": "valid", "errors": []})["errors"].append(f"line {n}: unknown scheme_id {row.get('scheme_id')}")
                report["files"][filename]["status"] = "invalid"
    return report


def import_rows(directory: Path, report: dict, dry_run: bool) -> None:
    if dry_run:
        return
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        report["errors"].append("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for database import; validation completed only")
        return
    from supabase import create_client
    client = create_client(settings.supabase_url, settings.supabase_service_role_key)
    imported_rows = 0
    for filename, (table, _required, key, _) in SCHEMAS.items():
        file_report = report["files"].get(filename, {})
        if file_report.get("status") == "invalid":
            continue
        with (directory / filename).open("r", encoding="utf-8-sig", newline="") as f:
            rows = [normalize(r, filename) for r in csv.DictReader(f)]
        rows = [{k: v for k, v in row.items() if not k.startswith("_")} for row in rows]
        if not rows:
            continue
        key_fields = [key] if key else ["state", "district"]
        existing = client.table(table).select("*").execute().data or []
        existing_map = {tuple(str(item.get(k, "") or "") for k in key_fields): item for item in existing}
        inserted = updated = unchanged = 0
        for row in rows:
            record_key = tuple(str(row.get(k, "") or "") for k in key_fields)
            old = existing_map.get(record_key)
            if old is None:
                inserted += 1
            elif all(str(old.get(k, "") or "") == str(value or "") for k, value in row.items()):
                unchanged += 1
            else:
                updated += 1
        if key:
            client.table(table).upsert(rows, on_conflict=key).execute()
        else:
            client.table(table).upsert(rows, on_conflict="state,district").execute()
        file_report["imported"] = len(rows)
        file_report["inserted"] = inserted
        file_report["updated_existing"] = updated
        file_report["unchanged"] = unchanged
        imported_rows += len(rows)
    client.table("data_import_logs").insert({"source_file": "data/*.csv", "dry_run": False,
        "records_seen": sum(f.get("records", 0) for f in report["files"].values() if isinstance(f.get("records"), int)),
        "records_imported": imported_rows,
        "error_count": sum(len(f.get("errors", [])) for f in report["files"].values()), "report": report}).execute()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, default=Path("./data"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    report = validate(args.directory.resolve())
    import_rows(args.directory.resolve(), report, args.dry_run)
    report["dry_run"] = args.dry_run
    out_dir = args.directory.resolve() / "import_reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if report["errors"] or any(x["status"] == "invalid" for x in report["files"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
