# DebugLens engineering review

12 December 2026 · Native Windows development environment

**Decision** — Ready for local demonstration and controlled staging checks. Public operation still requires isolation, capacity and hosted integration tests. No external deployment, repository publication, billing activation or paid provisioning took place.

Open the [workspace](http://127.0.0.1:5174/workspace), [API health](http://127.0.0.1:8000/api/health) or [Swagger](http://127.0.0.1:8000/docs). The local PostgreSQL server uses loopback port 55439. Sign in again after the credential change.

## Follow-up after the initial review

The repository has since been published privately. The [original Linux CI run](https://github.com/abinaya0207/DebugLens/actions/runs/49082377335) passed, including the Compose test. The deployment changes add a mandatory Linux parser launcher, isolation checks and four startup fixtures. See [testing](TESTING.md) and the [progress log](PROGRESS.md) for subsequent results. The rest of this document records the original local review.

## What changed

| Area | Change and verification |
| --- | --- |
| Diagnostics | Added Java 21 compiler attribution alongside PMD and enabled unused import checks. Improved column conversion and severity treatment. Missing tools, parse failures and limited output indicate partial coverage. Tested missing-name location and error severity in all four languages. |
| AI | Asked Gemini to preserve signatures, exceptions, ordering, mutation and duplicate counts. Added one shared input contract, typed costs, six case categories, failure notices and a Python syntax and consistency screen. A known contradictory None example is rejected. The independent Python mean template now distinguishes missing and empty inputs. |
| Complexity | Added separate auxiliary and output estimates. Tests cover nested collection growth in all four languages and Python examples for sequential scans, sorting, a reduction and direct recursion. A returned all-pairs list can use O(n²) output and O(1) auxiliary space under the stated assumptions. A temporary all-pairs list can use O(n²) auxiliary space. |
| Score and Insights | Tested deductions, caps and floor. Error −10, warning −4, security −5 extra, lines over 100 characters −1 each up to 10, nested levels beyond the first −5 each up to 15, missing recognized comment in 20+ lines −3. Score starts at 100 and stops at zero. Cards, category, severity and rule charts use the current report and show an empty state. No score proves safety. |
| Workspace | Improved responsive navigation, keyboard use and theme presentation. Protect drafts when reopening reports. Hide stale findings, markers and report downloads after edits. Compare separately, apply explicitly and restore the previous source. |
| Accounts | Verified login, logout, token expiry, password hashing, owner isolation, history filters, deletion and per-run source retention. Default archived reports omit code, tool text and generated content. |
| Operations | Added production guards, database-backed signed-in AI budget, configurable concurrency, JDK-enabled Docker build and CI stack check. Vercel uses SPA rewrites and security headers. Render starts the migration before the API. |

## Results

| Language | Static tools | Real Gemini hypotheses | Findings before → after proposed correction |
| --- | --- | ---: | ---: |
| Python | AST, Ruff and Bandit | 3 | 1 → 0 |
| Java | Javac and PMD | 2 | 3 → 1 |
| JavaScript | ESLint and structural traversal | 1 | 1 → 0 |
| TypeScript | TypeScript compiler and structural traversal | 1 | 1 → 0 |

All four signed-in synthetic API requests used gemini-3.1-flash-lite. Each returned a correction, test source, six case kinds, optimization guidance and time and space comparisons. The Python request specified TypeError for None and ValueError for an empty list. Both exception names appeared in the correction and tests. A separate live Python browser workflow checked the displayed response against the API. **One Java finding remained** and the smoke run did not record its rule. No submission, correction or generated test was executed. These are static comparisons. Behavior and test correctness still require independent review.

- **71 backend tests and 9 frontend tests passed.** Ruff, ESLint, strict TypeScript, Vite production build, Alembic upgrade and schema check passed. Live PostgreSQL integration passed with disposable accounts.
- The [benchmark](BENCHMARK.md) matched 30 expected rule occurrences in 20 selected examples with six additional unclassified occurrences. It covers syntax, undefined names, unused imports, selected logic problems and security patterns. Four separate clean fixtures passed. This sample cannot establish general detection accuracy.
- Chrome checked real Monaco markers, file handling, clipboard, downloads, JSON, print/PDF, diff, apply, restore, history and settings. Selected layouts ranged from 320 to 1440 pixels. The compiled frontend passed the extended workflow through a local preview with Vercel headers and a loopback proxy. Deployment behavior still needs a hosted check.
- Production compilation reported large chunks and removed Zod annotation comments. The lazy workspace chunk including Monaco is about 1.17 MB gzip. See [reproduction steps](TESTING.md).

## Security findings and remaining work

The local JWT secret and PostgreSQL administrator password were rotated. FastAPI now uses a separate non-superuser role with migration rights. User, analysis and diagnostic counts were unchanged through rotation. Real environment files are ignored, and templates use placeholders. The current credentials were absent from Git-visible files, compiled frontend assets and the local PostgreSQL log. Git had no commits or remotes at review. This check cannot cover prior backups, synced copies or logs retained elsewhere.

**Credential follow-up.** The owner confirmed that the previous key was revoked. The replacement passed a signed-in browser check before the initial commit. Follow the [credential procedure](SECURITY.md) for future rotations. Public guest AI stays disabled. Static checks remain available when model access fails. Keep public AI disabled until access, usage limits and retention have been reviewed.

Both npm audits and the pinned Python dependency audit reported no known advisories. Input limits, CORS, protected routes, request limits, disabled annotation processing, temporary files, deadlines, failure handling and credential screening were reviewed. Model responses receive no executable tools. Secret screening and syntax checks are incomplete. Before multi-user public access isolate parsers from network and credentials, verify Linux limits, scan the built image and Java dependencies, test proxy quotas, peak load and backup recovery. Windows lacks the Linux process limits. No formal accessibility assessment or independent security assessment has run.

## Release procedure and approvals

1. Follow the [preflight and GitHub commands](DEPLOYMENT.md#github) after the owner approves repository creation and upload. Review the license, secret exclusions and staged paths. Keep the repository private. Check the frontend, backend and container CI jobs.
2. After hosting approval, [provision PostgreSQL](DEPLOYMENT.md#hosted-postgresql), test restore, then [apply the Render Blueprint](DEPLOYMENT.md#render). Use DATABASE_URL, JWT_SECRET, ORIGINS and PRODUCTION. Keep GUEST_AI false. Review GUEST_LIMIT, USER_LIMIT, AI_LIMIT and ANALYSIS_SLOTS. Render supplies PORT. GEMINI_API_KEY and GEMINI_MODEL are backend-only and optional. POSTGRES_PASSWORD is for local Compose.
3. [Import frontend in Vercel](DEPLOYMENT.md#vercel). Set only VITE_API_URL to the HTTPS Render origin. Update Render ORIGINS to the exact production web origin. Recheck health, four engines, owner isolation, source consent and browser navigation. Use the [hosting and rollback notes](DEPLOYMENT.md#verify-after-deployment).
4. Docker was unavailable locally. YAML and JSON parsing and a native proxy test passed. Image builds, container networking, GitHub Actions, hosted TLS, free-tier capacity and live hosting remain unverified. Obtain separate approval for publication, external provisioning, any paid plan or billing activation.

The [portfolio guide](PORTFOLIO.md) contains résumé bullets, a short introduction, demo steps and interview questions. See also [architecture](ARCHITECTURE.md) and the [API contract](API_DOCUMENTATION.md).
