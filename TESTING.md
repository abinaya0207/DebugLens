# Verification record

## Local release review on 14 December 2026

All 77 API tests and 10 frontend tests passed. The isolated SQLite migration,
schema check, HTTP integration run, benchmark, lint, strict TypeScript and
production build passed. Both npm audits and pip-audit reported no known
advisories. The separate [container findings](DEPENDENCY_REVIEW.md) remain open.

The build verifies the upstream notices against the checked-in browser appendix
and the copy in dist. On loopback, headless Chrome loaded the built site with
its configured response headers. The footer link opened the notices at 375 and
1366 pixels. The existing hosted demo returned three Python findings and
rendered the editor with AI disabled. The notice changes have only been tested
locally. Recheck the link and response content type on the next approved release.

## Earlier Windows run

The native Windows run used Python 3.14.7, Node 26.15, npm 11.21, Java 25 and PostgreSQL 18.7. PMD 7.17.0 was installed locally.

| Check | Observed result |
| --- | --- |
| Backend tests | 76 passed, including all 20 labeled samples |
| Frontend tests | 9 passed using Vitest, jsdom and React Testing Library |
| Live Gemini review | Four signed-in API fixtures and a separate Python Chrome workflow with gemini-3.1-flash-lite |
| Frontend lint, strict TypeScript, backend Ruff | Passed |
| Production build | Passed. Vite warned about chunk size and removed annotation comments in Zod |
| Database | Alembic upgrade and check passed. Verified isolated PostgreSQL and disposable SQLite |
| HTTP integration | Passed registration, login, two-owner isolation, storage consent, search, reanalysis, report and deletion |
| Chrome smoke | Passed against local Vite and FastAPI with PostgreSQL. Also tested dist through a loopback Vite preview with the Vercel response headers and a local API proxy |
| Benchmark | 30 of 30 labeled rule occurrences across 20 snippets. See BENCHMARK.md for extras |
| Dependencies | pip check passed. Both npm audits and pip-audit on pinned requirements returned zero known advisories |
| Configuration | Parsed Compose, CI and Render YAML, Vercel JSON. Validated the Blueprint with Render. Original GitHub Actions checks passed on Linux including Compose |

## Reproduce

In backend with an active venv, installed PMD and npm dependencies run

~~~text
python -m pip check
ruff check app
alembic upgrade head
alembic check
python -m pytest -q
python benchmark.py
~~~

The test harness forces an isolated SQLite database and disables live Gemini. Tests exercise real analyzer processes, rejected input, simulated engine timeouts and partial coverage, authentication, filtering, logout, access control, secret blocking, score arithmetic and rule normalization. AI responses are mocked only in tests. An SDK configuration test validates structured-output and timeout options locally.

With a disposable development API running on 127.0.0.1:8000 run `python integration.py` from backend. It creates and removes two temporary accounts and consumes local quotas.

In frontend run

~~~text
npm run lint
npm run check
npm test
npm run build
~~~

React tests mock the browser editor and HTTP transport. They cover navigation, validation, registration, failures, pending feedback, submitted edits, result rendering, test UI and duplicate matching. Node 26 emitted a storage warning in jsdom. Preferences gracefully fall back to memory.

Start both development servers. With Chrome installed, point APP_URL at this project's local Vite address and run `node smoke.mjs` in frontend. For example, in PowerShell use `$env:APP_URL='http://127.0.0.1:5174'` when Vite selected 5174. The script checks the page title, guest analysis, real Monaco rendering, Ruff reanalysis from three findings to two, contract generation, security view, JSON download, print-to-PDF, registration, consent, history, reopening and deletion. It captures screenshots and a PDF in the ignored .local directory. Layout checks cover desktop and 390px mobile widths. UI review included headings, keyboard actions, focus indicators, associated labels and screen-width overflow. No formal accessibility audit or device lab testing has run.

Also run `node release-smoke.mjs` in frontend with the same APP_URL. It creates a disposable user and checks four real analyzer responses and markers, light and dark themes, file validation, clipboard, downloads, JSON contents, PDF creation, diff application and restoration, stale report suppression, empty Insights, history comparison and settings. Selected page widths span 320 to 1440 pixels. The scripts use the local hourly allowances.

With Docker and the root Compose environment prepared, run `docker compose up --build --detach --wait` from the root, then `python backend/check_stack.py`. This check needs a fresh disposable Compose database and the default single analysis slot. It checks the SPA, health, mandatory parser isolation, tool names and a missing-name rule per language. Three simultaneous Java requests exercise backpressure. Contract requests reach the guest quota with different forwarded headers. The Docker job in CI uses port 8080. The [isolated Compose test](https://github.com/abinaya0207/DebugLens/actions/runs/49083232350) exercised all four engines, a concurrent Java burst, the proxy quota and a disposable PostgreSQL restore. The image export in that run failed after those checks and was changed to use a local image tag.

The [Linux CI run on 3da61cc](https://github.com/abinaya0207/DebugLens/actions/runs/49083570965) passed the stack, synthetic database restore, free-limit startup and image scan jobs. The startup probe ran with networking disabled, 0.10 CPU and a 512 MiB cgroup. Python took 2.39 seconds, Java 39.89, TypeScript 18.25 and JavaScript 5.00. The cgroup peak reached 250 MiB. These are single synthetic fixtures on that specific image and runner. They do not measure steady-state throughput, real user requests or Render compatibility. The scan reported 60 high-severity package matches, nine with listed fixes. Subsequent image changes limit the shipped PMD distribution to the required Java libraries.

The [smaller runtime image on e7bedbb](https://github.com/abinaya0207/DebugLens/actions/runs/49084196714) passed all three jobs. With 20 selected Java libraries the constrained startup probes took 1.97 seconds for Python, 29.08 for Java, 12.55 for TypeScript and 4.00 for JavaScript. Peak memory reached 250 MiB. Trivy reported 48 high package matches, zero critical and one entry with a listed fix. See the latest container job for the scan after removing the runtime Python installer. Counts refer to package matches, which can include multiple packages affected by one advisory.

## Live Gemini verification

The opt-in Chrome check made a genuine request through the local UI and API with a temporary account. The final run identified the missing count, rendered three hypotheses, four changes, all six test categories and six Pytest functions. The diff's candidate matched the static reanalysis submission. Findings went from three to zero. The UI matched the returned time and space estimates before and after correction. Source and generated content were absent from the history document. The test deleted its account.

To repeat with authorization, start both servers, configure the backend key and open PowerShell in frontend. This consumes one model generation per run and submits only a bundled synthetic example. It is separate from automated unit tests and CI.

~~~powershell
$env:APP_URL='http://127.0.0.1:5174'
$env:DEBUGLENS_LIVE_GEMINI='1'
node gemini-smoke.mjs
~~~

For the four-language check use a second terminal in backend, activate the venv, set `$env:DEBUGLENS_LIVE_GEMINI='1'` and run `python live_review.py`. This consumes up to four model calls. Clear the opt-in afterwards with `Remove-Item Env:DEBUGLENS_LIVE_GEMINI` in each terminal.

| Synthetic API fixture | Hypotheses | Static findings before → after |
| --- | ---: | ---: |
| Python average | 3 | 1 → 0 |
| JavaScript sum | 1 | 1 → 0 |
| TypeScript sum | 1 | 1 → 0 |
| Java sum | 2 | 3 → 1 |

Each response contained the function name in the proposed source and tests, six case categories and four time/space comparison fields. Static reanalysis completed for all four candidates. The Python fixture explicitly requested TypeError for None and ValueError for an empty list. The correction and tests both contained these markers. A separate regression checks that the previous return-zero versus TypeError contradiction is withheld. The Java candidate retained a diagnostic. Its rule was not recorded. Model outputs may differ between runs.

## Hosted verification

On 13 December 2026 the [workspace](https://debuglens-abinaya0207.vercel.app/workspace) and [API](https://debuglens-api-abinaya0207.onrender.com/api/health) served application revision `9bfc8a9`. Its [GitHub Actions run](https://github.com/abinaya0207/DebugLens/actions/runs/49087072724) passed all three jobs, including 77 backend and nine frontend tests. The image scan reported 47 high or critical package matches with no published fixes listed. A passing build does not rule out security issues.

Headless Chrome used synthetic samples against the deployed API. Each report marked analysis complete, returned no AI advice and displayed the findings in Monaco.

| Sample | Engines besides shared rules | Findings and line numbers |
| --- | --- | --- |
| Python | Python AST, Bandit, Ruff | F401 (1), F821 (5), DL004 (6) |
| Java | Javac, PMD | UnusedLocalVariable (3), DL001 (4) |
| JavaScript | ESLint | no-unused-vars (2), no-undef (3), no-unreachable (4) |
| TypeScript | TypeScript | TS2322 (2), TS6133 (2), TS18047 (3) |

A clean TypeScript sample returned zero findings. Checks also covered test generation, applying and undoing a suggested change, exports and responsive layouts. The browser test deleted its temporary account and received HTTP 204.

The API reported database readiness, active parser isolation and disabled AI for guests and signed-in users. Checks covered the allowed Vercel origin, rejection of an unrelated origin, login and logout, cross-account access denial, default source omission, opt-in storage and deletion. The Render startup probes recorded a peak of 253 MiB. Java took about 23 seconds in that probe. These measurements describe startup on one instance.

## Remaining verification

Live Gemini browser coverage is limited to the local Python workflow. Other languages were exercised through the local API. Generated tests and corrections are never executed by this check. The original commit passed [the three GitHub Actions jobs](https://github.com/abinaya0207/DebugLens/actions/runs/49082377335), including the Docker stack. Sustained load, production proxy behavior under concurrency and a third-party security review remain open. The workspace loads lazily but the production chunk including Monaco is about 1.18 MB gzip.
