#SchemeSaathi
Find government schemes that may fit your situation and see what to check before applying.

Students · Farmers · Housing · Jobs and employment

Try the demo · Architecture · Run the API · Developer setup
</div>
SchemeSaathi starts with Odisha and central government schemes. A student looking for help with college fees can search by need, skip sensitive questions and see which requirements still need checking.
[!IMPORTANT]
A possible match is preliminary. Only the issuing department decides eligibility. SchemeSaathi helps people prepare applications and never submits them.

Project status
Component	Available today
Frontend	Clickable walkthrough with 13 screens each for mobile and desktop. React and TypeScript integration is in progress.
Guest API	FastAPI search, rule checks and application checklists work without Supabase or an AI provider.
Scheme data	Four initial records have source-checked fields. Public search shows only verified, published schemes. No live job vacancies are included.
Accounts	Supabase authentication, saved schemes, PDF analysis and application tracking require credentials and database migrations.
Try the demo
Download [the offline walkthrough](figma-templates/SchemeSaathi-Walkthrough.html) and open it in a browser. Choose Mobile or Desktop, enable Show links and select Check schemes. No installation, login or Aadhaar number is required.

The walkthrough uses fictional examples and fixed answers. Try skipping household income, then choose Show matches on the loading screen. You can also preview an empty list or a connection error.
How a match works
```mermaid
flowchart TD
    A[Search by need or answer optional questions] --> B[Find verified, published schemes]
    B --> C{Can the rule be checked?}
    C -->|Yes| D[Compare the answer with the rule]
    C -->|Missing information| E[Mark the rule as unknown]
    D --> F[Explain the result and remaining checks]
    E --> F
    F --> G[Review documents and official application steps]
    classDef check fill:#FFF2D8,stroke:#A36A12,color:#563809
    classDef result fill:#E1F4EC,stroke:#126B5A,color:#103F36
    class E check
    class F,G result
```
If a student skips income, the rule stays unknown. The student can still explore the scheme and check the income requirement with the department.
Architecture
```mermaid
flowchart TD
    UI[React and TypeScript] -. Integration in progress .-> API[FastAPI /api/v1]
    API --> Rules[Search and eligibility rules]
    API --> Agent[LangGraph assistant]
    Agent --> Rules
    Data[Verified scheme records] --> Rules
    Agent -. Optional explanations .-> LLM[Groq or configured fallback]
    API -->|Signed-in users| DB[Supabase Auth, database and private storage]
    classDef core fill:#E1F4EC,stroke:#126B5A,color:#103F36
    class API,Rules core
```
LangGraph routes questions to the appropriate tools. The rule engine works independently of the language model, so search and eligibility checks remain available during provider outages.
Run the API
From the backend directory containing pyproject.toml, use Python 3.12+ and uv.
uv sync
uv run uvicorn app.main:app --reload
Open Swagger UI and try the public scheme list. Guest search needs no API keys.
<details>
<summary><strong>Key endpoints</strong></summary>
All paths below use the /api/v1 prefix.
Method	Path	Purpose
GET	/schemes	Filter published schemes by category, location or keyword
GET	/portal-sources	Find official service portals
POST	/discovery/matches	Find possible matches for a profile
POST	/eligibility/assess	Check a scheme against known answers
POST	/schemes/{scheme_id}/prepare-application	Prepare a checklist and official destinations
POST	/assistant/chat	Ask a question about schemes
See OpenAPI for request schemas and authenticated routes. Check liveness and readiness separately.
</details>Developer setup
<details>
<summary><strong>Frontend and design files</strong></summary>Use the [screen and route guide](figma-templates/REACT_HANDOFF.md) to port the [JavaScript prototype](src/app.js) to React. The [Vite entry point](src/main.tsx) still needs an App component and a corrected import for the [root stylesheet](styles.css).

Once those imports are resolved, use Node.js 20.19+ and npm from the frontend directory.
npm install
npm run dev
npm run typecheck
npm run build
Replace the [local matching helpers](src/data/schemes.js) with API calls when connecting the frontend. Keep [fictional fixtures](src/data/mockSchemes.js) separate from published records.
</details><details>
<summary><strong>Supabase, data imports and optional AI</strong></summary>
Copy .env.example to .env in the backend directory. Set SUPABASE_URL and SUPABASE_ANON_KEY or the publishable key. Keep SUPABASE_SERVICE_ROLE_KEY or SUPABASE_SECRET_KEY exclusively on the server for imports.

Apply the files in supabase/migrations/ in filename order using the SQL Editor, or use the CLI with your project reference.
supabase link --project-ref YOUR_PROJECT_REF
supabase db push
Validate the CSV files first. Review the report in data/import_reports/ before running the second command to write records.
uv run python -m app.scripts.import_csv --directory ./data --dry-run
uv run python -m app.scripts.import_csv --directory ./data
Treat data/information.csv as scraped research material. Check the official source before setting source_verification_status=verified, published=true and last_verified_at. Leave unsupported fields blank.

Groq is optional. Set LLM_FALLBACK_PROVIDER to gemini or ollama to enable a fallback. The default is off.
</details><details>
<summary><strong>Tests and current limits</strong></summary>
Run the backend unit suite with uv run pytest. It covers local rules, CSV validation, health and public search. Live Supabase row-level security checks require a separate test project.

PDF text extraction is available. Image OCR, Bhashini translation and scheduled reminder delivery remain pending. Saving a notification does not send it.
</details>
