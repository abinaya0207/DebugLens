# Security and privacy

## Threat model

The API receives untrusted code as plain text and processes it with third-party parsers. It accepts no dependency manifest, plugin settings, archive or executable upload. The client restricts file type and byte count. The API independently validates text, language and size and assigns fixed filenames.

No endpoint runs the submitted program, generated tests or corrections. Analysis uses temporary directories, a reduced child environment, fixed argument lists without a shell, process deadlines, capped accepted output and concurrency limits. With Linux prlimit, subprocesses are limited to 12 CPU seconds, 4 MiB per file, 256 descriptors and zero core dump bytes. Python workers have a 384 MiB address space cap. Node and Java receive heap caps. Wall deadlines vary from 5 to 22 seconds for native development. Isolated Node and PMD runs have 30 and 35 second ceilings for CPU-constrained hosts. The JDK helper disables annotation processing. One analysis runs per process by default. Compose sets additional resource limits. Windows development lacks Linux resource controls. The production image requires PARSER_ISOLATION. A non-root launcher applies no-new-privileges, [Landlock filesystem restrictions](https://docs.kernel.org/userspace-api/landlock.html) and a [seccomp filter](https://man7.org/linux/man-pages/man2/seccomp.2.html). Workers receive a minimal environment, their own temporary directory, read access to fixed runtimes and analyzer files, and no new network sockets. Process creation is blocked while runtime threads remain available. A Linux user-level process limit of 96 applies alongside the cgroup budget. Startup checks a synthetic file outside the job, socket denial, process creation, resource limits and all language engines. The API refuses startup if the checks fail.

The API and parsers still share a kernel, operating-system user and container memory budget. Resource exhaustion, parser vulnerabilities and incomplete cleanup remain risks. For hostile multi-tenant workloads, use independent worker containers with separate identities and hard memory budgets.

## Accounts and persistence

Passwords use salted Argon2id with 32 MiB memory, three passes and one lane. See the [OWASP storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html). JWTs use a server-only HS256 secret, a one-hour expiration and a random per-account session version. Sign-out invalidates all sessions when the API is available. Memory-only browser tokens are lost on reload. Browser preferences contain only theme, editor font size and explanation level. Registration and login share 20 requests per peer address per UTC hour. Email verification, password recovery and MFA are absent.

ORM queries bind parameters. Record lookups always include owner ID. The response to a missing or foreign ID is identical. Signed-in analyses retain summaries and sanitized diagnostics until deletion. Source storage is a per-request opt-in. When enabled, raw source, excerpts and generated text can be present in the database and its backups. No separate application-level encryption is implemented. Downloaded JSON and printouts can contain source even when history storage is off. Clear them separately on shared devices.

The development project directory is under OneDrive. Git exclusions do not prevent cloud sync. Keep private deployments, secrets and database storage on appropriately protected nonsynced volumes. The local PostgreSQL instance created for verification uses a separate port and an isolated data directory. It is a development instance, unsuitable for production credentials or data.

## AI boundary

Static requests never need a model key. For an AI request the UI discloses transmission and the server checks configuration, guest policy, common credential patterns, context and selected Bandit findings before sending anything to Gemini. A match blocks the model call and leaves a notice. Detection is incomplete. Remove confidential content and check provider retention policies before using AI. The prompt treats all submitted fields as data, gives the model no execution tools and requests a typed response. Treat suggestions as untrusted even when schema-valid. Review every change. React renders text, and code links are disabled in Monaco.

## Local credential review

Rotated the development signing secret and cluster administrator password, and configured a separate randomly credentialed PostgreSQL application role. The login is a non-superuser with migration rights. Counts for users, analyses and diagnostics stayed unchanged through the rotation. Previous sessions require a new sign-in. The administrator password file, database and local configuration remain ignored. The local Compose example uses its own bootstrap database user and must stay isolated from production.

The owner confirmed replacement of the development Gemini key and revocation of the old key before the initial commit. A live synthetic review succeeded with the replacement. For future rotations, use [Google AI Studio](https://ai.google.dev/gemini-api/docs/api-key). Restrict it to the intended API, update only the ignored backend environment, restart, verify one authorized synthetic request, then revoke the old key and review usage. If active misuse is suspected, revoke first. Review sync history and move sensitive files outside synced storage. Use fresh deployment secrets independent of development.

Production rejects guest AI. AI_LIMIT caps signed-in attempts across accounts using database counters. Set zero or remove the key for a static service. A public registration form still allows quota abuse. Restrict access and set provider-side limits before offering AI outside the development environment.

## Operational review

- Keep environment files, database backups and logs private. Do not enable SQL echo, verbose model logging or body capture in proxies.
- Use HTTPS and precise allowed origins. Restrict ingress body size and timeouts. Limit requests independently of application quotas. Apply provider quotas to contain registration abuse.
- Both npm audits and pip-audit on pinned Python requirements reported no known advisories in the review. The PMD download is checksum-pinned. The Linux workflow additionally scans the API image and bundled JARs with Trivy. Inspect high-severity matches even when the job is green. Critical findings fail the scan. A clean application package audit cannot establish image safety. Keep the DOMPurify override under review and plan a compatible upgrade from ESLint 9.
- Rotate signing keys and affected credentials after suspected exposure. Review log and backup retention. Report concerns privately to the project owner with a minimal sanitized example.

## Container dependencies

The [container dependency review](DEPENDENCY_REVIEW.md) maps 47 high-severity package matches to 11 Debian advisories. It documents the affected operations, existing controls and follow-up checks. Keep the full Trivy findings visible and re-evaluate them on each image rebuild.
