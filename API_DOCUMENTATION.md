# REST reference

The hosted demo provides [Swagger UI](https://debuglens-api-abinaya0207.onrender.com/docs) and [OpenAPI JSON](https://debuglens-api-abinaya0207.onrender.com/openapi.json). Its API base is `https://debuglens-api-abinaya0207.onrender.com/api`. Hosted Gemini is disabled for all accounts.

For local development use [Swagger UI](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) on the running service. All application paths below start with /api. Send JSON with a known Content-Length. Protected routes require an Authorization header containing Bearer followed by the login token.

| Method and path | Authentication | Behavior |
| --- | --- | --- |
| GET /live | Public | Process liveness after startup, without a database query |
| GET /health | Public | Check database access and report parser_isolation, AI configuration and quotas |
| POST /register | Public | Email and password, 201 session |
| POST /login | Public | Email and password, 200 session |
| POST /logout | Required | Invalidate all account sessions, 204 |
| GET /me | Required | Email and preferences |
| PUT /me/preferences | Required | Replace theme, font (11–22) and explanation level |
| DELETE /me | Required | Delete account and reports, 204 |
| POST /analyze | Optional | Static findings, security, complexity, score, optional AI diagnosis, corrections and tests |
| POST /static | Optional | Same response with external AI forcibly disabled. Use for verification |
| POST /report | Optional | Fresh analysis with JSON attachment disposition |
| POST /tests | Optional | Six cases and source from an explicit numeric collection contract |
| GET /history | Required | Up to 20 summaries, newest first |
| GET /history/{id} | Required | Stored report, optionally including source |
| DELETE /history/{id} | Required | Delete one report, 204 |
| DELETE /history | Required | Delete all personal reports, 204 |

## Example

~~~powershell
$base = 'http://127.0.0.1:8000/api'
$data = @{language='python'; code="import math`nprint(missing)"; ai=$false} | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -Uri "$base/analyze" -Body $data -ContentType 'application/json'
$result.findings | Format-Table line,column,severity,source,rule,title
~~~

An analysis accepts code and optional language (auto, python, java, javascript, typescript), ai, save_source, expected, actual, error, trace and level (beginner or technical). Defaults are automatic language detection and false for both opt-ins. Each context field allows 3,000 characters. Source allows 32,000 UTF-8 bytes and 1,200 lines. JSON bodies over 240,000 bytes are rejected.

The report includes id, created, language, engines, complete, findings, complexity, score, deductions, corrected, changes, notices and nullable advice. AI advice includes hypotheses, corrected text, changes, cases, tests and optimization. Findings carry source, rule, severity, category, line, column, title, snippet, explanation and action. Reanalysis submits the candidate separately. Client exports use the existing snapshot and consume no quota.

Positions are one-based, with columns intended for Monaco's UTF-16 model. Static complexity includes time, space (auxiliary), output_space, depth, explanation and suggestion. Unknown represents insufficient structural information. Read complete together with engines and notices. Syntax failures, unavailable tools and truncation can reduce coverage. Older archived reports can lack the new fields.

New Gemini responses include advice.costs with original_time, original_space, corrected_time and corrected_space. The explanatory comparison is in advice.optimization. Older saved advice may omit costs. The top-level complexity field comes from static analysis. The health flag ai indicates a configured key and a positive hourly cap. It does not probe Gemini or indicate remaining quota. A successful provider response requires network access, permission and quota.

POST /tests accepts a language, an ASCII function identifier and operation mean, sum or maximum. It returns contract, cases and tests. The numeric Python template expects TypeError for None and ValueError for empty or nonfinite input. The UI attaches this response to the current export. It does not update a stored record.

History accepts q (rule, category, ID or language), language, severity, day (UTC YYYY-MM-DD) and offset. History details are scoped by authenticated owner. Another user's ID returns 404.

Registration and login share 20 attempts per peer address per UTC hour. Analysis and contract generation share a default allowance of 15 per guest address or 100 per account. Signed-in AI attempts also reserve a shared slot from AI_LIMIT (default 12 per UTC hour) before screening. Guest AI is disabled. Provider failures, blocked credentials, inconsistent Python advice and exhausted model budgets retain static results with notices and null advice.

Errors return a detail field. Typical statuses include 401 for absent or invalid credentials, 409 for registration conflicts, 411 for missing length, 413 for oversized bodies, 422 for malformed fields, 429 for quota exhaustion, 503 for busy analyzers and 504 for request timeout. A partial analysis can return 200 with notices describing missing coverage.
