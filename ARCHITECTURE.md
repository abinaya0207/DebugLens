# Architecture notes

~~~mermaid
flowchart TD
  Monaco -->|snapshot| API[FastAPI validators and bearer auth]
  API --> Quota[PostgreSQL usage counters]
  Quota --> Slot[Process semaphore]
  Slot --> Static[Fixed adapters in temporary directories]
  Static --> Normalize[Findings, coverage, costs and deductions]
  Normalize -->|opt-in and screening| Gemini
  Gemini --> Validate[Schema and Python consistency checks]
  Validate --> Report
  Normalize --> Report
  Report -->|signed in, redact unless consented| Database[(PostgreSQL)]
  Report --> UI[Insights and editable diff]
  UI -->|explicit static reanalysis| API
~~~

## One request, several kinds of evidence

A Monaco model is the editable source. The draft also holds a snapshot of the last submission. Editing source or changing language hides stale results, exports and markers. The previous snapshot remains available to restore. The candidate diff owns a separate model. Changing a candidate invalidates its last verification.

FastAPI validates the JSON body. The server checks a bearer token if supplied, applies an atomic usage counter and admits one analysis per process by default, configurable through ANALYSIS_SLOTS. A request that finds all slots occupied receives 503. The counter is incremented before admission, so retries also count. Analysis endpoints share one orchestration path to keep the API and exports consistent.

## Analyzer contract

The registry maps a language to a fixed filename and an adapter taking a Scan object. Each adapter reports one-based positions, severity, rule, title, source, category, explanation and recommended action. Scan extracts the source line, tracks successful tools and appends failure notices. Rule and location matches preserve source attribution. AI hypotheses appear separately and never affect deterministic counts. Deduplication handles matching rule IDs, not general semantic equivalence.

Python parsing runs in a separate interpreter. The AST visitor catches simple invalid operations and statements after unconditional exits. Ruff works on a temporary copy and only its safe fixes are offered. Bandit inspects the original first. A trusted JDK helper parses and attributes a Java 21 compilation unit with an empty project classpath and annotation processing disabled. It visits the syntax tree and returns diagnostic codes and coordinates without generating class files. PMD runs separately via a fixed classpath. ESLint receives fixed rules and ignores inline configuration. TypeScript reads the snippet and bundled declaration files through a small compiler host. External module resolution is disabled.

To add a language, implement an adapter, register its file, extend the language types, detection and Monaco registration, add labeled samples and verify the runtime image. A new diagnostic source should supply stable identifiers and explicit partial-failure handling.

## Scoring and estimates

Start at 100. Subtract 10 per error, four per warning and another five for each security finding. Subtract one per line over 100 characters up to ten, five per nested loop level up to 15, and three if a file with at least 20 lines lacks a recognized comment. Clamp to zero. AI output cannot change this calculation. Review notices before comparing scores because unavailable engines reduce coverage.

The Python, TypeScript and Java syntax trees provide loop nesting and collection growth estimates. Assume n elements per loop, constant-size values and amortized constant-time appends. Sequential scans use the dominant cost. Two nested scans appending one element per pair can create O(n²) elements. A directly returned list counts toward output space. The same list held as a temporary before returning a scalar counts toward auxiliary space. Recognized comparison sorts assume O(n log n) work with up to O(n) temporary storage. Recognized direct recursion, missing structural data and parse failures give Unknown. Aliases, dependent bounds, indirect recursion and library internals can defeat the estimates. No timing or memory measurements are inferred.

Insights groups the current findings by category, severity and rule. Partial runs flag missing coverage. An empty chart or score of 100 cannot establish correctness or safety.

## Storage and identity

Users store the password hash, session version and preference JSON. Logging out replaces the session version, invalidating all outstanding JWTs for that account. Reloading clears the browser copy. The server still enforces the one-hour expiry.

Analyses contain owner, time, language, summary JSON and a deferred report document. Diagnostics project rule, severity and category into indexed rows for filtering. Without consent, the archived document removes raw messages, excerpts, corrections, advice and source. Records and diagnostics are committed together. Database foreign keys cascade account and history deletion. Usage buckets store a keyed hash of identity and UTC hour, and stale buckets are pruned on new buckets.

## Optional reasoning

A provider protocol accepts a JSON payload and framework. A system instruction describes the task and separates source as untrusted data. The official SDK requests structured output. Pydantic validates the shape, lengths and coverage of all six case kinds. A separate Python parser screens proposed Python and Pytest text for syntax errors and some conflicting None guards. It never runs the code. Other languages rely on the shared response schema and prompt for consistency. No check establishes behavioral equivalence. Invalid responses leave static results intact. The independent contract generator uses explicit numeric assumptions and fixed templates without model access.

Verification compares multisets keyed by rule and title. A moved line can still match. Identical messages on different lines can be ambiguous, and message changes can look like a removal and an addition. Comparing redacted history to detailed reports is approximate.
