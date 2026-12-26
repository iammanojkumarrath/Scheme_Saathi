# Agent workflow

`app/services/agents.py` defines a typed LangGraph state and bounded deterministic node chain:

1. Supervisor: keyword/category and intent routing.
2. Citizen profile: preserve supplied values and extract only explicit state, age and occupation phrases; identify missing profile fields.
3. Scheme discovery: retrieve only published, verified records and apply category/state/keyword filters.
4. Eligibility verification: apply CSV/database rules deterministically; the LLM never decides eligibility.
5. Document intelligence: retrieve declared document requirements.
6. Application assistant: retrieve official application steps and links.
7. Follow-up: return a next action; no notification is claimed sent.

The graph has a fixed seven-node path, no loops, and no tool that submits forms, pays fees, or performs external consequential actions. If LangGraph is unavailable, the same nodes execute sequentially. Agent traces expose node names and counts, not conversation logs. Guest state is not persisted. Groq is optional and receives only the user question plus retrieved published scheme fields; its system prompt treats retrieved text as untrusted and asks for evidence-grounded JSON. Any provider failure falls back to the deterministic response.

Document processing checks size, MIME type and file signatures. PDF text extraction is local; images are stored privately without OCR. OCR does not authenticate identity documents. Uploaded document content is not written to agent logs.
