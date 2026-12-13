# Engineering log

- Started in an empty Windows workspace. Git initialized. Found Node 26, npm 11, Python 3.14, JDK 25, PostgreSQL 18 binaries and Chrome. Docker and PMD missing from PATH. No Gemini key in shell.
- Installed dependencies, pinned DOMPurify 3.5.1 following audit and installed PMD 7.17.0 locally. Migrated isolated PostgreSQL and verified startup.
- Implemented the API, protected accounts, private history, hybrid review, static rechecks, printable and JSON exports. Four language engines detected 22/22 expected rules in the initial fixtures.
- Built the public site, responsive Monaco workspace, diff, insight tabs, history and settings. Chrome confirmed guest analysis and a change from three to two findings after the Ruff fix.
- Corrected registration routing, Monaco disposal, account deletion navigation and the preference fallback for disabled storage. Added six-case contract test generation in all four languages, independent of Gemini.
- Final verification passed 35 backend and eight frontend tests, the four-language benchmark (22/22 labeled rule occurrences), linting, strict type checking, production compilation, PostgreSQL migrations and two-account HTTP integration. Headless Chrome passed the responsive workflow, diff, contract tests, report download, history and account lifecycle. See TESTING.md for scope.
- Added container files, CI checks, deployment templates, security notes, API and architecture references, real screenshots and portfolio material. Reviewed the Git exclusions and confirmed the preview and API remained reachable at handoff.

## Gemini follow-up

- Verified the configured backend key against Google's model catalog. Two live reviews of the bundled Python example passed through the signed-in browser workflow with gemini-3.1-flash-lite. Guest AI remains disabled.
- Added an explicit before/after time and auxiliary space schema and UI comparison with compatibility for older reports. Added fixed failure notices for quota and access problems. Added an opt-in Chrome check and verified source-free history and temporary account deletion.
- Final checks passed 36 backend and nine frontend tests, lint, TypeScript and the production build. See TESTING.md for the live run and its limits.

## Release review · 12 December 2026

- Rotated local JWT and PostgreSQL credentials, moved the API onto a dedicated non-superuser and checked data counts and migrations. Added a global model budget, safer diagnostic reporting, compiler attribution and syntax-aware space estimates.
- Expanded the regression dataset to 20 snippets. Four live language reviews returned typed suggestions, six test categories and time/space comparisons. The final suite passed 71 backend tests and nine frontend tests. Browser coverage now includes real uploads, clipboard, restoration, stale reports and the new Insights visuals.
- Updated all nine project guides and added RELEASE_REVIEW.md. Aligned offline Python missing-input expectations, checked the production browser bundle with deployment headers and verified the Vite API proxy across four languages. Benchmark detected 30 expected rules plus six extra occurrences across 20 examples. CI now includes a container job.

## Private repository preparation

- The owner confirmed revocation of the old Gemini key. The replacement passed a live Python review in Chrome. The temporary account was removed.
- Reviewed the release files and screenshots, expanded ignore rules and validated the CI workflow locally with actionlint. The initial release targets a private DebugLens repository.

## Private publication and deployment preparation

- Verified the authenticated GitHub owner, private visibility and empty target. Published the existing initial commit without rewriting it. Compared all 87 uploaded files with Git blob hashes, including the README and screenshots. The initial frontend, backend and container jobs passed.
- Authenticated both hosting CLIs and validated render.yaml with Render. Added startup checks for the Linux parser boundary and all four languages. Added five API and sandbox policy tests. Local backend tests reached 76 passes.
- The production template requests fresh secrets from the hosting environment. It disables guest AI and sets the model budget to zero.

- CI verified the isolated container across all four languages. Checks covered a 3-request Java burst, forwarded header handling, the guest quota and a synthetic PostgreSQL backup and restore. The first constrained Linux run and image scan are recorded in TESTING.md.

## Hosted demo

- Deployed the Vercel frontend and Render API with Neon PostgreSQL on free plans. Fixed database certificate verification by supplying a trusted CA bundle. The isolated analyzers use a dedicated Linux user to avoid sharing process limits with unrelated workloads.
- Verified production readiness, CORS, account boundaries and storage consent. The live Chrome checks passed for all four languages with hosted AI disabled. See [test evidence](TESTING.md#hosted-verification) and the [release guide](DEPLOYMENT.md).

## Open verification

- AI output and generated tests remain unverified at runtime.
- Repeat the browser and API checks after application releases. Sustained load testing, email recovery, independent security review and formal accessibility review remain open. The application server never executes generated tests.
