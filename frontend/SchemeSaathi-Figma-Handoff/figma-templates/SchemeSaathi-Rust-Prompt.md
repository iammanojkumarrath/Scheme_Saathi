# Codex task — Build SchemeSaathi in Rust

Act as the frontend engineer for SchemeSaathi. Work in the existing project. Inspect first, then implement the working client, run the checks below, fix failures and report evidence. Continue through working builds wherever the host toolchain allows.

## Understand the problem

People looking for government support may know a need such as tuition, farming costs, training or housing without knowing a scheme name. Eligibility rules, document lists and application steps can be difficult to compare. Missing or stale information can mislead applicants. Start with examples for Odisha and central schemes in India. The audience includes first-time smartphone users and people on slow connections.

The client helps someone explore as a guest, find possible matches, understand why each appeared, see what still needs checking and reach an official source when one is verified. Only the issuing department decides eligibility. No approval predictions or applications.

A teammate owns dataset collection and review. The project owner will supply the agent, retrieval service and API. This task owns the Rust UI and its data boundary. Never scrape from the client, embed service secrets, connect directly to a vector database or invent official facts.

## Inspect and import the design

1. Read applicable AGENTS.md files, the repository instructions, existing manifests, lockfiles, frontend and data types. Check the working tree. Preserve unrelated edits and any working prototype.
2. Open the original design using the Figma connector at https://www.figma.com/design/QwCIPFQbOfkLHWuHE65ML4/SchemeSaathi-%E2%80%94-Government-Benefits-Agent . Inspect the current page, top-level frames, components and prototype links. Record the actual node IDs for desktop and mobile. Retrieve design context and screenshots for the relevant nodes. Treat the design as read-only.
3. Read figma-templates/REACT_HANDOFF.md, flow.py and SchemeSaathi-Walkthrough.html. If the package is unpacked elsewhere, locate these by filename. It contains 13 screen pairs and one workflow reference. If Figma is unavailable, a frame is obscured or a mobile state is absent, use the corresponding local SVG and interaction map. Report the fallback and any conflicts. Do not claim a live import without evidence.
4. Import reusable logo and icon assets locally. Extract colors, spacing, text styles, sizing and interaction states. Rebuild the templates as semantic, responsive Rust components. Avoid screenshot backgrounds, full-screen SVGs as UI, hardcoded screen coordinates, unlabeled hotspots or an embedded copy of the HTML walkthrough. Preserve the design’s visual hierarchy while correcting clipping, inconsistent progress, counts and contrast. Keep a frame-to-component map with the source used for every view.

## Choose a maintainable Rust client

Use stable Rust and Dioxus with its desktop and mobile renderers. Use a shared component tree, typed routes, signals or a small reducer and responsive CSS. Keep UI state and application logic in Rust. Do not generate React, JSX, Next.js or a JavaScript SPA. If the repository has a compatible Rust frontend, follow it. Otherwise add a focused client under frontend/ with its own Cargo manifest, lockfile and Dioxus configuration. Keep any existing vanilla prototype available as reference.

Check rustc, cargo, dx and the installed targets. Use compatible stable versions from official Dioxus documentation and pin compatible dependencies. Prioritize Android and Windows. Keep iOS, macOS and Linux portable. A browser preview is useful for layout checks. A web build alone is insufficient. Keep platform-specific back behavior, external links and networking behind small adapters. Provide reproducible PowerShell setup and launch steps for Windows and Android, with macOS/Xcode instructions for iOS. Report any missing host or SDK as a precise build limitation.

## Implement the complete journey

| View | Required behavior |
|---|---|
| Home | Use “Find government schemes that may fit your situation.” Show Check schemes, labelled search with submit and clear, Students, Farmers, Jobs, Housing, English selector, Help, optional Sign in and a no-login/no-Aadhaar privacy note. |
| Location | Step 1 of 4. State and optional district. Changing state clears any invalid district. Support skipping. Use fixture locations only. |
| About you | Step 2 of 4. Age band and occupation, each optional. Use explicit, readable choices. |
| Income | Step 3 of 4. Optional yearly household income band. Explain its purpose. Offer Prefer not to say. Never require an exact amount. |
| Review | Step 4 of 4. Show skipped fields and individual Edit actions. Return to Review after editing. Clear answers resets the draft. See possible matches starts matching. |
| Loading | Announce progress. Allow Back to cancel. Show real request state. Avoid artificial delays in production. |
| Matches | Display the actual count, search, topic filter, clear filters, review and restart. Each card has a fictional scheme name, department, one-sentence benefit, match reason, remaining checks, verification state, last-checked date or unavailable, View details and Official source. |
| Scheme details | Resolve by selected ID. Show intended audience, benefits, eligibility, documents, ordered steps, source and final-decision reminder. Preserve filters and scroll position on return. |
| Source status | Distinguish missing, unverified, stale and verified records. A missing or untrusted URL opens an explanation with Back. Only open a verified HTTPS government destination supplied by trusted backend data and allowed by project policy. |
| Empty | Explain that no result is not a rejection. Offer change answers and clear filters. |
| Connection error | Keep answers. Retry the same request and allow back navigation. |
| Optional sign-in and password reset | Provide the two reference views with an obvious guest route, forgot-password navigation and return. Clearly mark preview-only actions. Disable credential collection, submissions and email sending until there is a real auth contract. |

Search and topic browsing must work directly from Home. In the wizard, Back restores the last state, Continue keeps current selections and Skip clears only the current step’s answers. A skipped answer is unknown. Match reasons must use actual profile or search evidence. Keep the entire app usable as a guest. Add a short accessible Help view describing the demo, privacy and source limitations. Support English first and prepare strings for reviewed Odia and Hindi translations.

## Implement the data boundary

Inspect src/data/mockSchemes.js and src/data/schemes.js if present. Port their fictional examples into a separate Rust fixture module or local JSON. Label all examples visibly. Use serde models for UserProfile, Category, Scheme, MatchRequest, SchemeMatch, SourceStatus and an error type. Keep fields optional where the source may omit information. Separate view state from domain data.

Define a small async repository with search, match_schemes and get_scheme operations. Supply an in-memory implementation by default. Give Students, Farmers, Jobs and Housing distinct, consistent fixtures. Respect known criteria and surface missing criteria. Never infer exclusion from an unknown field. Use deterministic fixture matching, with no real scheme claims.

When an actual API contract exists, adapt to it in a separate implementation using a configurable base URL. Otherwise document proposed request and response examples, keep the mock repository active and mark the backend integration pending. Keep model keys and retrieval logic server-side. Treat agent text as untrusted plain text. Do not log, persist or put profile answers in URLs. Bound requests, ignore stale results, prevent duplicate submissions and handle offline, malformed responses, missing records and retries. Include a development-only way to reproduce empty, loading, offline and source-warning examples.

## Quality and acceptance

- Start from warm white #F7F8F5, ink #172B32, teal #126B5A and restrained saffron. Use visible field labels, a strong focus ring, icon plus text feedback, scalable type, 44–48 px minimum touch targets, appropriate screen-reader semantics and an announced error or result summary. Respect safe areas and the on-screen keyboard.
- Inspect 320, 390, 768, 1024 and 1440 px widths plus landscape, window resizing and 200% text. Use one column on narrow phones, multi-column layouts only when readable, and scrolling for overflow. Check keyboard-only navigation, Android Back, focus restoration and deep links with invalid IDs.
- Run cargo fmt --check, relevant cargo clippy and cargo test commands. Add focused tests for skip, edit, clear, back, category search, unknown answers, matching explanations, missing sources, invalid links, stale responses and retry. Run the main guest journey end to end and compare screenshots with the reference designs. Build and launch the available desktop and Android targets using the selected Dioxus CLI. Give exact results for each target and distinguish compilation from emulator or real-device verification.
- Deliver the working project, assets, frame mapping, concise README, build commands, API integration notes, checks performed and remaining blockers. Do not publish the app, add real authentication, request personal IDs or build unrelated features.
