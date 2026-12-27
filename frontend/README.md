# SchemeSaathi

SchemeSaathi is a responsive React and TypeScript frontend demo for exploring possible government support. It guides people through optional questions, lets them search by topic, and explains what a real scheme record should show.

## Run locally

Requirements: Node.js 20.19+ (Node 24 is supported) and npm.

```powershell
npm install
npm run dev
```

The Vite server prints the local URL. For a production compile:

```powershell
npm run typecheck
npm run build
npm run preview
```

React dependencies and scripts are declared in `package.json`; npm creates the lockfile when the dependencies install successfully. Python is not used by the frontend. `.venv/` is a project-local Python environment for optional future tooling only; no Python packages are required. `requirements.txt` documents that there are no Python dependencies. To create the empty environment on Windows:

```powershell
python -m venv .venv
```

## Backend integration

The UI calls the FastAPI backend through `SchemeRepository` in `src/data/repository.ts`. It uses `/api/v1/schemes`, `/discovery/matches`, scheme detail endpoints, and the state/district endpoints. Set `VITE_API_BASE_URL` if the API is not at `http://localhost:8000/api/v1`.

Optional profile answers are sent to the SchemeSaathi backend for matching. Sign-in, sign-out, and password reset use the backend auth routes; the access token is kept in `sessionStorage` for the current browser session. No Aadhaar is requested and the frontend does not submit applications. External links open only when a record is marked verified and its URL is HTTPS on a `.gov.in` or `.nic.in` host. The issuing government department makes the final eligibility decision.

Sign-in and password reset screens remain previews; the backend has auth endpoints, but these screens do not yet collect credentials or create sessions.

## Design references

The local SVGs and walkthrough are in `SchemeSaathi-Figma-Handoff/figma-templates/`. They were used as references for layout, palette, screen flow and recovery states. The live Figma file and its prototype links were not checked during this implementation.
