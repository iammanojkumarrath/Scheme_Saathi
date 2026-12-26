# SchemeSaathi data directory

CSV files in this directory are the local source datasets. `portal_sources.csv` is copied from the existing official portal directory without changing its rows. `information.csv` contains scraped portal pages and is retained as a separate research artifact; it is not imported as scheme truth.

`schemes.csv` contains four source-checked records: PM-USP CSSS as listed by NSP, PM-KISAN, PMAY-U 2.0, and Odisha CM KISAN. A portal URL by itself is not a scheme record. Do not set `published=true` or `source_verification_status=verified` until the official source and the represented claims have actually been checked.

`eligibility_rules.csv`, `scheme_documents.csv`, and `application_steps.csv` contain PMAY-U 2.0 details traced to its official FAQ. `locations.csv` contains 36 State/UT choices and Odisha's 30 districts. `job_opportunities.csv` is empty because no live vacancy was verified. Do not invent eligibility, documents, deadlines, or vacancies.

Run validation without changing the database:

```bash
uv run python -m app.scripts.import_csv --directory ./data --dry-run
```

Import/upsert into Supabase after configuring `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`:

```bash
uv run python -m app.scripts.import_csv --directory ./data
```

Each run writes a JSON report in `data/import_reports/`. Original CSVs are never rewritten by the importer.
