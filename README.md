# DebugLens

DebugLens helps developers trace compiler and lint diagnostics to a line of code, compare a proposed fix and see which findings remain. It supports **Python, Java, JavaScript and TypeScript**. Static analysis runs without an account or AI key. The hosted demo keeps AI disabled. A local installation can offer opt-in Gemini review to signed-in users.

**[Open DebugLens](https://debuglens-abinaya0207.vercel.app)** · [Workspace](https://debuglens-abinaya0207.vercel.app/workspace) · [API status](https://debuglens-api-abinaya0207.onrender.com/api/health) · [Swagger](https://debuglens-api-abinaya0207.onrender.com/docs)

Try **Run demo** with the built-in examples. The free API can take a minute or more to wake after inactivity. Use non-sensitive snippets only. The browser sends source to the hosted analyzer.

[Run locally](#run-locally) · [Architecture](ARCHITECTURE.md) · [API](API_DOCUMENTATION.md) · [Test results](TESTING.md) · [Security](SECURITY.md)

![DebugLens landing page with a real Python benchmark example](docs/home.png)

[Workspace screenshot](docs/work.png) · [Monaco comparison](docs/diff.png) · [Insights](docs/insights.png) · [Mobile preview](docs/mobile.png)

## Engineering highlights

- **Traceable diagnostics.** FastAPI normalizes findings from seven analysis components into a common format. React and Monaco use the rule, severity and source position to show each finding in the editor.
- **Reviewable changes.** Reanalysis compares findings before and after an edit. The original stays intact until the developer applies the candidate. Model suggestions never change the static score.
- **Private history.** PostgreSQL stores reports by owner. Saving source and generated content requires separate consent for each submission.
- **Regression evidence.** [Local checks](TESTING.md) passed 77 backend tests and 10 frontend tests. The hosted site was tested with all four languages. The [benchmark](BENCHMARK.md) detected all 30 labeled rule occurrences across 20 handpicked snippets, alongside six additional findings. These figures describe the fixtures only.

## Try the debugging loop

1. Click **Run demo** on the Python example. A live request checks the same snippet shown in the benchmark preview.
2. Inspect the unused import, missing count and unreachable statement. Click a finding to navigate to the source.
3. Open **Fixes** and verify Ruff's cleanup. The example changes from three findings to two. The arithmetic still needs a decision about empty inputs.
4. Edit the candidate, review the diff and explicitly apply it. Reanalyse to create a fresh report.
5. In **Tests**, select a numeric collection contract or review generated Gemini cases if configured. Print to PDF or download JSON. No submitted program is executed.

### Use Gemini locally

Put GEMINI_API_KEY in the ignored `backend/.env` and restart the API from the backend directory. Leave all example files blank for secrets. Sign in or create a local account, open the workspace and optionally expand **Debugging context**. Check **Send code, diagnostics and context to Gemini this run** before clicking **Analyse code**. Each review is opt-in. Inspect Bugs, Fixes, Tests and Complexity. Guest access to Gemini is disabled by default. The landing page demo always runs static checks.

## Capabilities

| Language | Actual checks | Boundaries |
| --- | --- | --- |
| Python | AST traversal, Ruff, Bandit, safe Ruff fixes | Literal error patterns and lints, no runtime imports |
| Java | Javac syntax and symbol analysis targeting Java 21, PMD including unused imports, literal zero divisors | Supply a complete class. No project classpath or annotation processors |
| JavaScript | ESLint scope, conditions and reachability, TypeScript parser for structural hints | Standalone modern JS with Node and browser globals, no JSX |
| TypeScript | Strict compiler diagnostics, bundled standard declarations and parser traversal | No project modules, external declarations or TSX |

All languages include shared defensive checks, estimates of time, auxiliary and output space, and itemized quality deductions. Insights shows severity, categories and frequently triggered rules. Incomplete runs are flagged. Editing the analyzed source hides stale results and exports until you restore the snapshot or reanalyse. The editor supports auto-detection, manual selection, local UTF-8 file input, sample loading, marker hovers, resizing, full-window editing, themes, font size, copy and downloads.

The workspace includes a root cause view, editable diff, before/after matching, diagnostic charts, test export, printable HTML and JSON. Registered users can save preferences, search private history, compare two reports, remove records and delete their account. Guests can analyse without signing in.

## System design

~~~mermaid
flowchart LR
    UI[React + Monaco] -->|JSON and optional JWT| API[FastAPI]
    API --> Gate[Validation and usage limits]
    Gate --> Scan[Analyzer registry]
    Scan --> Python[AST / Ruff / Bandit]
    Scan --> Java[Javac / PMD]
    Scan --> JS[ESLint / TypeScript]
    Python --> Merge[Normalize and score]
    Java --> Merge
    JS --> Merge
    Merge --> Report[Report]
    Merge -->|Consent and secret screening| AI[Gemini]
    AI -->|Validated suggestions| Report
    Report --> UI
    API --> DB[(PostgreSQL)]
    Report -->|Signed-in history| DB
~~~

React, strict TypeScript, Vite, Tailwind CSS, React Router and TanStack Query form the client. Monaco powers both editors. Lucide, Framer Motion and Recharts support navigation, transitions and charts. Zod validates input. The Python service uses FastAPI, Pydantic, Uvicorn, SQLAlchemy, Alembic, psycopg, Argon2id and PyJWT. The optional provider uses the official Google Gen AI SDK.

~~~text
frontend/
  src/              routes, editor, results, accounts, API and tests
  public/           logo
  smoke.mjs         real browser workflow
backend/
  app/              schemas, auth, history, engines, provider, test generator
  analyze.cjs       controlled ESLint and TypeScript host
  migrations/       Alembic history
  tests/            isolated tests
  benchmark.py      labeled snippets and report generator
  integration.py    local HTTP and database exercise
docs/               captured UI screenshots
.github/workflows/  CI checks
~~~

## Run locally

Choose [native installation](#native-installation) for development or [Docker Compose](#docker-compose) for the container configuration. Both use the same API. Gemini is optional.

### Docker Compose

Use a password manager to generate two independent 64-character random hex strings. Copy `.env.example` to `.env` and set POSTGRES_PASSWORD and JWT_SECRET. Run `docker compose up --build`. The frontend is at [localhost:8080](http://localhost:8080), with PostgreSQL on a private Docker network. The API runs migrations before startup. Use `docker compose down` to stop while retaining the database volume. Use a Linux Docker host with Landlock ABI 3 or later and seccomp. The API tests the parser boundary and all four languages during startup. Native Windows development lacks these kernel controls.

### Native installation

Use Python 3.14, Node 24 or a compatible newer runtime, npm and a full JDK 21+. This workspace was tested with Node 26, Java 25 and PostgreSQL 18.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
npm.cmd ci --prefix backend --ignore-scripts
npm.cmd ci --prefix frontend
curl.exe -fL 'https://github.com/pmd/pmd/releases/download/pmd_releases%2F7.17.0/pmd-dist-7.17.0-bin.zip' -o .local-pmd.zip
if ((Get-FileHash .local-pmd.zip).Hash -ne '440F6855769C1A651CEBD735133CBA188DF077881AF31BD923766B869482BEBD') { throw 'PMD checksum mismatch' }
Expand-Archive -LiteralPath .local-pmd.zip -DestinationPath backend
~~~

For a short local demo, leave `backend/.env` absent. The API defaults to SQLite and creates a temporary signing secret. Restarting invalidates sessions. Use PostgreSQL and an explicit secret for a persistent environment.

For PostgreSQL, create a dedicated non-superuser login and an empty database owned by it using your database administrator. From psql, the commands are `CREATE ROLE lens LOGIN;`, `\password lens` and `CREATE DATABASE debuglens OWNER lens;`. Copy `backend/.env.example` to `backend/.env`. Set DATABASE_URL to the SQLAlchemy psycopg URL and generate JWT_SECRET as above. Create a separate login for deployment. On Unix use `.venv/bin` in place of `.venv\Scripts`.

### Start the native services

From the project root, run the API in one PowerShell terminal after starting the database.

~~~powershell
Set-Location backend
..\.venv\Scripts\alembic upgrade head
..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Start the frontend in a second terminal from the project root.

~~~powershell
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1
~~~

Open the address Vite prints, usually [localhost:5173](http://127.0.0.1:5173). Vite proxies `/api` to port 8000. Check [API health](http://127.0.0.1:8000/api/health) and [Swagger](http://127.0.0.1:8000/docs). Stop the services with Ctrl+C.

<details>
<summary>Restart an existing Windows PostgreSQL development cluster</summary>

This optional example assumes PostgreSQL 18 and a previously initialized, ignored `.local/pg` directory. A fresh checkout contains no database files. Run from the project root.

~~~powershell
$pg = 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe'
& $pg -D .local/pg status
if ($LASTEXITCODE -ne 0) { & $pg -D .local/pg -l .local/pg.log -o "-p 55439 -h 127.0.0.1" start }
~~~

Stop this cluster with `& $pg -D .local/pg stop`.

</details>

## Configuration

| Variable | Where | Purpose |
| --- | --- | --- |
| DATABASE_URL | API | PostgreSQL URL using postgresql+psycopg. Production requires TLS |
| JWT_SECRET | API | Random signing secret, at least 32 characters |
| ORIGINS | API | Comma-separated frontend origins without paths or trailing slashes |
| GEMINI_API_KEY, GEMINI_MODEL | API only | Optional opt-in Gemini. Default model is gemini-3.1-flash-lite |
| GUEST_AI | API | Keep false. Required false in production |
| AI_LIMIT | API | Shared signed-in Gemini requests per UTC hour, default 12. Zero disables them |
| ANALYSIS_SLOTS | API | Concurrent analyses per process, default 1, range 1–4 |
| GUEST_LIMIT, USER_LIMIT | API | 15 and 100 requests per UTC hour by default |
| PRODUCTION | API | Enforces PostgreSQL, a configured secret, HTTPS origins, disabled guest AI and parser isolation |
| DEBUGLENS_ENV_FILE | API | Optional runtime configuration file, including a private Render mount. Defaults to .env |
| PARSER_ISOLATION | API | Enabled in Docker. Requires the bundled Linux launcher. Leave disabled for native Windows development |
| VITE_API_URL | Web build | API origin without /api. Blank uses same-origin /api via Vite or Nginx. Set the public HTTPS API origin on Vercel |

## Development and verification

- Run `python -m pytest -q` and `python benchmark.py` from backend with the virtual environment active. Run `npm run lint`, `npm test` and `npm run build` from frontend. See [testing](TESTING.md) and [benchmark results](BENCHMARK.md).
- See [release review](RELEASE_REVIEW.md), [API examples](API_DOCUMENTATION.md), [architecture](ARCHITECTURE.md), [security](SECURITY.md) and [deployment](DEPLOYMENT.md). Deployment templates cover Vercel and Render with an external PostgreSQL service. See the [project walkthrough](PORTFOLIO.md) for a short demonstration and design trade-offs.

## Privacy and limitations

Source always goes to the analysis API. Guest source is temporary. Signed-in history stores metadata by default. Saving source explicitly also retains generated content. Gemini is off by default. Remove secrets before submitting code. Exported files may contain sensitive text.

Analysis is single-file and heuristic. Generated tests and AI recommendations are unverified. Password reset and live code execution are unavailable. Next steps include independent worker isolation, a larger held-out benchmark, richer Java flow analysis and a configured email recovery flow.

## License

All rights reserved. See [LICENSE](LICENSE) for the project terms.
Third-party code retains its upstream terms. See [third-party notices](THIRD_PARTY_NOTICES.md) and the [browser license appendix](frontend/public/THIRD_PARTY_NOTICES.md). The frontend build checks the appendix against installed packages and includes it in the distribution.
