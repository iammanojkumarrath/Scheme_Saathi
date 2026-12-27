# SchemeSaathi backend

SchemeSaathi is a FastAPI backend for public discovery of government schemes and official service sources, preliminary rule-based eligibility checks, application preparation, and optional authenticated user tracking. The first supported categories are **students**, **farmers**, **housing**, and **jobs and employment**. State and district are data fields; Odisha is the initial priority.

The backend does not submit applications or make official eligibility decisions. Search and eligibility work without Groq or Supabase. Four initial scheme records have source-checked fields; unsupported details remain blank and only source-verified published records appear in public scheme search. The existing scraped `data/information.csv` is retained as page research material and is not treated as a verified scheme database.

## Requirements and setup

Python 3.12+ and `uv` are required. Create the local environment and install packages:

```bash
uv sync
cp .env.example .env
```

Set configuration in `.env`. Supabase and LLM credentials are optional for guest search, but Supabase is required for auth and saved account data. The Supabase service-role key is used only by the importer and must never be sent to a client.

Run database migrations in order using the Supabase SQL Editor or Supabase CLI:

```bash
supabase link --project-ref <your-project-ref>
supabase db push
```

If using SQL Editor, execute files under `supabase/migrations/` in filename order. Configure `SUPABASE_URL`, `SUPABASE_ANON_KEY` (or publishable key), and a server-only `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_SECRET_KEY` for imports. Never put a secret key in the frontend.

Import data (validation-only dry run):

```bash
uv run python -m app.scripts.import_csv --directory ./data --dry-run
```

Import/upsert into Supabase:

```bash
uv run python -m app.scripts.import_csv --directory ./data
```

Start the API:

```bash
uv run uvicorn app.main:app --reload
```

Swagger: <http://localhost:8000/docs> · OpenAPI: <http://localhost:8000/openapi.json> · Liveness: <http://localhost:8000/health> · Readiness: <http://localhost:8000/health/ready>

## Configuration

See [.env.example](.env.example). Pydantic Settings reads environment variables and `.env`. Optional providers disable cleanly when keys are empty. CORS defaults to local development origins; set an explicit comma-separated list for deployment. The in-memory rate limit is per process and is intended for local/single-process use; deploy behind a gateway or use a shared limiter for multi-instance production.

Groq uses its OpenAI-compatible API and is optional. Gemini or Ollama can be selected explicitly with `LLM_FALLBACK_PROVIDER=gemini` or `ollama`; fallback is disabled by default. Bhashini configuration is present, but a Bhashini translation adapter is not implemented. The assistant uses deterministic retrieval and routing if no configured provider is available.

## API overview

All business routes use `/api/v1` and return `{success,message,data,meta}` envelopes. Validation and operational errors return `{success:false,message,error,meta}`. FastAPI publishes exact request/response schemas in OpenAPI.

### Public discovery

* `GET /api/v1/meta`, `/categories`, `/locations/states`, `/locations/districts?state=Odisha`
* `GET /api/v1/portal-sources` with category, government_level, state, keyword, limit, and offset filters; `GET /api/v1/portal-sources/{portal_id}`
* `GET /api/v1/schemes` with category, state, district, government_level, scheme_status, keyword, verified_only, limit, and offset
* `POST /api/v1/schemes/search` with a validated JSON search body
* `GET /api/v1/schemes/{scheme_id}` (also `/details`), `/documents`, `/application-steps`, `/sources`
* `POST /api/v1/discovery/matches`, `/eligibility/assess`, `/eligibility/bulk-assess`
* `POST /api/v1/schemes/{scheme_id}/prepare-application`
* `GET /api/v1/jobs/opportunities` for verified published vacancy rows
* `POST /api/v1/assistant/chat`

### Authentication and account features

* `POST /api/v1/auth/signup`, `/signin`, `/signout`, `/refresh`, `/password/reset`, `/password/update`; `GET /api/v1/auth/me`
* `/profile`, `/saved-searches`, `/saved-schemes`, `/applications`, `/tasks`, `/notifications`, and `/workflows` support their documented GET/POST/PUT/PATCH/DELETE operations and require a Supabase bearer access token.
* `/documents/analyze`, `/documents`, and `/documents/{id}` require authentication. PDF text extraction and private Supabase Storage upload/delete are implemented. Image OCR is not enabled.

The API derives account ownership from the verified Supabase token. RLS is defined in migrations. The application layer also scopes user table queries to the authenticated user's ID.

## Source data and verification

`data/` is the local source repository. The existing portal directory was copied to `data/portal_sources.csv` preserving its original columns and values. `data/information.csv` contains scraped website page rows, but a scraped portal page is not a scheme record. The scheme CSV contains four checked records and PMAY-U 2.0 rules/documents/steps have the official FAQ as their source. Location options include the National Portal of India's State/UT directory and the Government of Odisha's district list. No live job vacancies were added.

The importer discovers all expected CSVs, validates headers, duplicate IDs, URLs, rule operators, and scheme foreign keys, writes a JSON report to `data/import_reports/`, supports dry-run, and uses Supabase upsert for repeatable imports. Input CSV files are not modified by import.

For schemes, set `source_verification_status=verified`, `published=true`, and `last_verified_at` only after checking the named official source. Do not enter fictitious vacancies or application dates. CSV schemas and field meanings are documented in [data/schemas/README.md](data/schemas/README.md).

## Workflow and eligibility

The LangGraph workflow uses typed state and deterministic supervisor routing. The local rule engine supports `equals`, `not_equals`, numeric comparisons, `between`, `in`, `contains`, and `boolean`. Missing/unsupported profile values are `unknown`; they do not fail a rule. A positive result is phrased as a possible match, never approval. Application preparation returns a checklist and official destinations and never submits an application.

When configured, Groq receives the user question and retrieved published scheme fields only. The deterministic search and eligibility paths do not depend on an LLM and remain available during provider outages.

## Tests

```bash
uv run pytest
```

Unit tests cover deterministic rule behavior, empty data validation, CSV availability, health, and public search. Tests do not call live government portals, Supabase, or LLM APIs. Supabase RLS integration tests require a separately configured test project and are not run by the default suite.

## Deployment

Run migrations before deploying the API, configure production CORS origins and secrets in the deployment environment, use HTTPS, and keep service-role credentials server-side. Use multiple Uvicorn workers only with a shared rate limiter. Add a scheduled worker before expecting reminder delivery; current notification APIs persist records and explicitly report that delivery has not occurred.

## Current integration limits

Supabase Auth and database routes are implemented but require project credentials and applied migrations. No live Supabase connection or RLS exercise could be run in this workspace. Groq is optional and no request is made unless configured. The LangGraph specialist node chain is implemented, with deterministic local fallback. Image OCR, email delivery, and scheduled reminder dispatch are not implemented; notification records are persisted as pending and are not reported as sent. The `uv` dependency install and pytest suite could not run here because package downloads are blocked by DNS/network restrictions.
