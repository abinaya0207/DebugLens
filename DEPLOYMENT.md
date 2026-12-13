# Release guide

## Existing portfolio deployment

Update the existing projects in place. The GitHub repository stays private while the web interface and API are publicly reachable. No billing activation is required for this configuration.

| Component | Production configuration |
| --- | --- |
| [Vercel frontend](https://debuglens-abinaya0207.vercel.app) | Hobby project `debuglens-abinaya0207`, GitHub main, Vite, root `frontend`, output `dist` |
| [Render API](https://debuglens-api-abinaya0207.onrender.com/api/health) | Free Docker service `debuglens-api-abinaya0207` in Singapore, root `backend`, automatic deployments off |
| Neon | Free project DebugLens, PostgreSQL 18 in Singapore. A dedicated application login has schema migration rights and no admin membership |
| [Source and CI](https://github.com/abinaya0207/DebugLens) | Private GitHub repository, main branch, three Actions jobs |

Vercel receives only the public API origin through `VITE_API_URL`. Its response policy allows the same origin and the production Render host. Render allows the exact Vercel production origin in `ORIGINS`. Keep `PRODUCTION=true`, `PARSER_ISOLATION=true`, `ANALYSIS_SLOTS=1`, `AI_LIMIT=0` and `GUEST_AI=false`. No model key is installed on either host.

In this deployment Render mounts a [secret file](https://render.com/docs/configure-environment-variables) at the path selected by `DEBUGLENS_ENV_FILE`. It contains a fresh JWT signing secret and the application role's SQLAlchemy database URL. Store replacement values only in the service secret settings. Neon uses [verified TLS](https://neon.com/docs/connect/connect-securely) with hostname checking and channel binding. For `sslmode=verify-full`, the API supplies the certifi CA bundle when the connection uses the system default. A specific custom CA path takes precedence.

For an authorized release, verify GitHub Actions on the intended commit, select that commit on the existing Render service and check the startup probes. Use the existing Vercel production project for frontend changes. Recheck the public domain, browser network requests and [database readiness](https://debuglens-api-abinaya0207.onrender.com/api/health). If only documentation changed, the deployed app can remain at the last tested code commit.

The setup notes below describe fresh installations. Do not apply a second Blueprint to the existing service.

## Before exposing the API

1. Run [the checks](TESTING.md) and inspect [security boundaries](SECURITY.md). On a Docker host, follow the README to prepare the root .env. Free ports 8000 and 8080 on that host, then run `docker compose config --quiet`, `docker compose up --build --detach --wait`, `python backend/check_stack.py` and `docker compose down`. Check all four engines. Verify CPU and memory limits, private temp storage and ingress limits.
2. Use a dedicated PostgreSQL database and a restricted login. Configure backups and check a restore. Use a private network where possible, encrypted storage and a TLS connection. The first deployment runs migrations. For multiple instances move migrations to a single coordinated release step.
3. Confirm the proxy trust boundary. The default container disables forwarded headers, so visitors behind a platform proxy can share a quota. Apply trusted client limits at ingress. Do not trust arbitrary forwarded IP headers.
4. Review the LICENSE and change it deliberately if granting reuse rights. Check ignored files with `git status --ignored --short`. Avoid staging local configuration, database files, analyzer downloads or user exports.

## GitHub

The initial commit `ed820d8` is on the private main branch. Keep repository visibility private. In an existing checkout, use `git remote get-url origin` to check that the destination is `https://github.com/abinaya0207/DebugLens.git`. Run the tests and scan the staged changes and full history for credentials before an authorized push. Use `git push origin main` for a normal fast-forward update. Review the result in [GitHub Actions](https://github.com/abinaya0207/DebugLens/actions).

<details>
<summary>First push from a fresh repository</summary>

After approval use GitHub → New repository. Choose the owner, name it DebugLens, select Private and skip automatic README, license and ignore files. Copy the HTTPS clone URL without credentials. Replace YOUR_GITHUB_USERNAME with the selected owner below. The initial release is already committed on main. From the project root confirm a clean working tree, the intended commit and no existing origin before adding the remote.

~~~powershell
git status --short --branch
git log -1 --oneline
git remote
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/DebugLens.git
git push -u origin main
~~~

</details>

The workflow under .github/workflows runs checks on pushes and pull requests. It has read-only contents permission and no deployment job.

Wait for all three Checks jobs on main, including the Docker test. Resolve failures before provisioning any service. Public visibility requires separate approval.

## Hosted PostgreSQL

For an intermittent preview, [Neon Free](https://neon.com/pricing) provides 100 compute unit hours per project per month with automatic scale-to-zero. Keep synthetic data only until restore procedures and access restrictions have been tested with the chosen provider. Render Free PostgreSQL expires after 30 days.

1. In the approved provider dashboard choose a region close to the API, verify plan limits and create an empty debuglens database. Provision a dedicated non-superuser owner for this database or grant it migration rights on the target schema. Restrict network access to the API where possible.
2. Copy the direct database connection information into the Render secret editor only. Use `postgresql+psycopg://USER:PERCENT_ENCODED_PASSWORD@HOST:PORT/DB?sslmode=verify-full`. Use the provider's CA trust configuration. If the connection already contains query parameters, append the TLS setting with an ampersand. Avoid duplicate sslmode parameters.
3. Test backup and restore before storing real data. The startup command runs `alembic upgrade head` from the backend directory. For maintenance with the same protected environment run `alembic current` and `alembic check`. Do not apply local SQLite data or credentials to production.

## Render

After hosting approval select New → Blueprint in Render, connect the private GitHub repository, choose main and point to the root render.yaml. Review the proposed plan before applying the [Render Blueprint](https://render.com/docs/blueprint-spec) configuration. The service name is debuglens-api. If needed, choose a unique service name. Its context is backend and its Dockerfile is backend/Dockerfile. The template requests a free instance and disables automatic deployments. Check plan availability and memory before creating anything. PMD or simultaneous jobs can exceed small instance limits. The Docker build installs Python dependencies, Node, locked JS analyzers, Java and checksum-verified PMD. The start command applies Alembic then runs Uvicorn on PORT. The platform probe uses /api/live after the isolated analyzer startup checks. It avoids keeping an idle external database awake. Use /api/health separately to verify database access. Expect parser_isolation to be true and guest_ai to be false.

Supply DATABASE_URL and ORIGINS at creation. If the final frontend origin is unknown, use `https://frontend.invalid` temporarily. CORS alone cannot restrict direct HTTP clients. Keep the provider key absent during setup. Review the configuration, apply the Blueprint and wait for healthy status. Copy the assigned HTTPS service origin. Confirm `/api/health` returns `status` equal to `ok` and `/docs` loads. Later releases require manual deployment of the reviewed commit.

Verify PRODUCTION=true, PARSER_ISOLATION=true, a generated JWT_SECRET, ORIGINS to the exact approved HTTPS Vercel origin and DATABASE_URL in SQLAlchemy form. Convert a provider URL's scheme to postgresql+psycopg. Use sslmode=verify-full with a trusted CA where supported. Production also accepts verify-ca or require. Percent-encode credentials. Never paste secrets into render.yaml or frontend variables.

The Blueprint sets AI_LIMIT to zero and omits GEMINI_API_KEY for the static preview. To change this, first obtain explicit approval and configure a positive AI_LIMIT. To enable the optional service after checking usage terms and billing, configure the key only on Render and select a supported GEMINI_MODEL. This project defaults to [Gemini 3.1 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite). GUEST_AI defaults to false. Configure provider-side spend and request caps before public access.

## Vercel

Choose Add New → Project, import the authorized repository and choose frontend as the root with the [Vite preset](https://vercel.com/docs/frameworks/frontend/vite). Use npm ci, npm run build and output dist. Set VITE_API_URL to the Render HTTPS origin without /api or a trailing slash. Select the production environment, choose main as the production branch and deploy only after approval. Copy the stable production origin, open the Render service → Environment, replace ORIGINS with that exact HTTPS origin without a trailing slash and save with redeployment. Rebuild the web project after changing VITE_API_URL. The vercel.json configuration supports browser routes and adds response headers. If the host changes, update the connect-src allowlist in frontend/vercel.json along with VITE_API_URL. Keep preview origins out of production CORS unless explicitly approved.

## Hosting limits and sizing

The Compose API has a 1 GiB memory budget, two CPUs and 160 processes. These are starting limits for testing. Measure peak memory and latency on the target host with Java and TypeScript before deciding on capacity. Java starts Javac and PMD in sequence. Heap caps of 144 and 192 MiB exclude JVM overhead, the API, database pool and other processes. Keep ANALYSIS_SLOTS at one until measured. The image requires a Linux kernel with Landlock ABI 3 or newer and seccomp filter support. If startup rejects a host, choose a compatible host or keep the service offline. Never turn isolation off to pass a health check.

[Render compute plans](https://render.com/docs/compute-plans) list a 512 MB, 0.1 CPU free instance. Slow starts, timeouts and memory pressure are plausible here. [Render free service rules](https://render.com/docs/free) include idle spin-down after 15 minutes, 750 shared instance hours per workspace per month and a 30-day free PostgreSQL lifespan. Use persistent backed-up PostgreSQL for retained reports. Check current [Vercel Hobby limits](https://vercel.com/docs/plans/hobby) and [personal, noncommercial use terms](https://vercel.com/legal/terms). Verify provider quotas and data policies before enabling Gemini. If limits are inadequate, pause for approval before changing plans or enabling billing.

## Verify after deployment

Confirm /api/health, /docs, hard reloads of /workspace and /history, worker asset loading, CORS preflight and a static check for each language. Test ownership with two disposable accounts and inspect the privacy defaults. Monitor 429, 503 and timeout rates without collecting source. Keep the prior application image and a database backup for rollback. Never downgrade a populated database without inspecting the migration.
