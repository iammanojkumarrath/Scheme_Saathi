# SchemeSaathi design handoff

[Open the existing Figma design](https://www.figma.com/design/QwCIPFQbOfkLHWuHE65ML4/SchemeSaathi-%E2%80%94-Government-Benefits-Agent)

The filename is retained for compatibility with the original task. The client is implemented as a responsive React and TypeScript web app. The local Figma package remains a design reference; its SVGs are not embedded as full-screen application views.

## What is ready

The local set contains 13 desktop layouts at 1440 × 900, 13 mobile layouts at 390 × 844 and one reference map. Ten phone designs are new. The previous canvas showed mobile Home, Matches and Scheme details. The Figma connector reached its plan limit and the cloud editor lacked WebGL. The latest live inventory, native links and frame positions remain unverified. The desktop importer inspects the current page before editing. Treat its summary as a preflight, then check the canvas and presentation after it runs.

Open `SchemeSaathi-Walkthrough.html` locally in a browser. Choose a size, enable **Show links** and start on Home. Use the screen menu for alternate entry points. On Loading, the preview controls below the design let you choose success, empty results or a connection error. The standalone walkthrough uses fixed examples and never sends entered data. It is a design aid. A successful offline click does not establish that Figma has a matching interaction.

## Inventory and destinations

Each filename stem identifies both `<stem>.svg` and `mobile-<stem>.svg`. Names use the number, title and device. An asterisk marks a new phone layout.

| ID | Screen | Stem | Suggested route or state | Navigation |
|---|---|---|---|---|
| 01 | Home | home | / | Check schemes → 02. Search or any category → 07. Optional Sign in → 12. |
| 02 | Location * | questions | /questions/location | State and optional district. Back → 01. Continue or Skip → 03. |
| 03 | About you * | question-about | /questions/about | Optional age range and occupation. Back → 02. Continue or Skip → 04. |
| 04 | Income * | question-income | /questions/income | Yearly household income range. Back → 03. Continue or Skip → 05. |
| 05 | Review answers * | review-answers | /questions/review | Edit → 02, 03 or 04. Back → 04. Clear → 01. See possible matches → 06. |
| 06 | Loading * | loading-results | /matches, loading | Back → 05. The importer requests a 1.5 second example transition to 07. The actual app waits for data. |
| 07 | Matches | results | /matches, ready | Details → 08. Source → 09. Review → 05. Home → 01. |
| 08 | Scheme details | details | /schemes/:id | Back → 07. Source → 09. Review → 05. |
| 09 | Source status * | source-status | /schemes/:id, unavailable or stale | Back to details → 08. Mobile also offers 07. |
| 10 | Empty matches * | empty-results | /matches, empty | Change answers → 05. Clear filters → 07. Home also available on mobile. |
| 11 | Connection error * | connection-error | /matches, error | Retry → 06. Review → 05. |
| 12 | Sign in * | optional-login | /sign-in, optional preview | Guest → 01. Forgot password → 13. |
| 13 | Password reset * | password-reset | /reset, optional preview | Back → 12. Mobile guest action → 01. |

The reference map is separate from the 26 screens. The native setup requests Home as the first flow on each device with separate starts for empty matches and connection error. The diagram links to the four desktop recovery examples. All result cards demonstrate one sample student detail layout. The implemented client must use the selected ID. Search, profile choices, filters, language, help, edit persistence, clearing, signing in and sending reset emails are illustrative in the designs.

## Interaction and data rules

- Guest access starts on Home. No identity number, login, microphone or exact income is required. The optional account branch is purely illustrative. Never collect credentials in this demo.
- A skipped answer stays unknown. Retain other choices during edits. Editing from review should return directly to review after saving. Changing state clears an incompatible district. Clear answers resets the profile. Clear filters removes the query and topic without discarding profile answers.
- In the working client keep the query, category, answers and results scroll position through details and back. Remember the previous page for source status, including direct access from a card. Retry the same request. Discard responses that arrive after a newer search.
- Treat absent, stale and verified sources distinctly. A missing date is shown as unverified. Explain why a record appears and what still needs checking. Only the department decides eligibility. Never submit an application or show a fictional entry as a verified fact.
- The data owner will supply reviewed Odisha and central records. Use separate fixtures in the meantime. Agent and retrieval calls belong behind a backend interface. No vector store or model keys belong in a client.

## Components and accessibility

| UI element | Reuse and behavior |
|---|---|
| AppHeader | Logo, current language, accessible help. Keep the optional account branch secondary. |
| ActionButton, BackLink | Primary, secondary, text and disabled variants. Use visible focus and at least 44 × 44 logical pixels. |
| ProgressSteps, SelectField | Four numbered steps, visible labels, optional hints, selected values and inline errors. |
| AnswerSummary | Accessible Edit labels such as “Edit district”. Keep skipped values explicit. |
| SchemeCard | Department, short benefit, reason, missing checks, date and separate Details and Source actions. |
| SourceNotice, EligibilityNotice | Include text and an icon. A warning must be understandable in monochrome. |
| ResultsState | Loading announcement, empty suggestions, connection retry and the successful list. |

The desktop importer creates shared mobile header, Continue and Skip components where the new screens use them. Other parts are named groups or existing artwork. The table describes reusable web components. The importer uses existing buttons where its layer match is reliable and adds named hit areas for the remaining controls.

Use paper #F7F8F5, white surfaces, ink #172B32, green #126B5A, secondary #52655B, borders #788D82 and saffron #F3AD44 for accents. New layouts use 24 px gutters, 52–54 px primary controls and 14–16 px labels. In the app, support dynamic type, reflow, keyboard navigation, reduced motion and live status announcements. Older desktop art includes compact annotation text. Use readable scalable sizes in code. Device and assistive technology behavior still require verification.

## Review record

Rendered and visually reviewed the 13 mobile designs and the desktop overview locally. The source inventory contains 102 clickable screen targets across both sizes. Source dimensions and target bounds were checked and the preview and desktop plugin scripts passed syntax checks. Native import, prototype playback, live fit view, cross-device accessibility and real backend behavior have not been verified.

## React implementation record

The React app uses shared header, footer, progress, select, answer summary, scheme card, source badge and recovery-state components. Its screen flow is Home → optional questions → review → matches → details/source status. Search and topic browsing can also go directly from Home to matches. The app keeps profile answers, query and topic in client state while moving between screens; it does not put profile data in the URL. Result requests go through a typed `SchemeRepository` boundary with a local demo implementation.

All four current records are clearly labelled fictional examples. Their department names and scheme facts are placeholders, and none has a verified URL or last-checked date. The Help page can preview empty, connection-error and stale-source states. No actual authentication, source verification, API call, eligibility decision or application submission is implemented.

Source-to-view map: `home.svg` and `mobile-home.svg` inform Home; `questions.svg` and `mobile-questions.svg` inform Location; `question-about` and `question-income` pairs inform the optional answer steps; `review-answers` pairs inform review; `loading-results` pairs inform loading; `results` pairs inform cards and filters; `details` pairs inform details; `source-status` pairs inform source explanations; `empty-results` and `connection-error` pairs inform recovery; and the optional-login/password-reset pairs inform guest-only previews. `workflow-map.svg` and `flow.py` inform navigation. Responsive HTML and CSS are used rather than the reference SVGs as page backgrounds.

The standalone local walkthrough source and reference map were reviewed. The live Figma file, live prototype links, native import and rendered walkthrough were not verified as part of this implementation. The earlier Dioxus/Rust task text is superseded by the React and TypeScript request.
