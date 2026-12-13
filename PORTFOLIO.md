# Placement and portfolio guide

## GitHub description

A four-language debugging workbench with Monaco, FastAPI, real compiler and lint diagnostics, optional Gemini review, static fix verification and privacy-aware PostgreSQL history.

## Portfolio description

I built DebugLens to help developers understand a diagnostic and check whether a proposed edit actually changes it. The application normalizes output from Python AST, Ruff, Bandit, Javac, PMD, ESLint and the TypeScript compiler. Developers can trace findings to a line, inspect an editable diff and compare the results of another static pass. An optional Gemini integration adds structured hypotheses and test suggestions. The static workflow works without credentials.

## Resume bullets

- Built a React and FastAPI debugging platform for four languages, integrating Monaco and seven analysis components behind a shared diagnostic schema.
- Implemented PostgreSQL-backed history with JWT authentication, Argon2id password hashing, owner-scoped queries and per-request source retention controls.
- Built a static reanalysis workflow and a 20-snippet regression benchmark that detected 30 labeled rule occurrences, with six additional findings reported separately.
- Verified core workflows with 77 backend tests, nine frontend tests and Chrome checks for all four languages on the [hosted workspace](https://debuglens-abinaya0207.vercel.app/workspace). The hosted demo uses static analysis only.

## Two-minute demonstration

Start in guest mode. Show the Python example, then run it. Explain why the undefined variable and unreachable statement are different issues. Open the Ruff diff and verify the cleanup. The important result is that two problems remain. Decide how to handle an empty list, edit the candidate, recheck it and show the generated mean contract. Switch to TypeScript to demonstrate the difference between a type error and a lint warning. End with history consent and a printable report.

## Interview introduction

I built DebugLens around a question I wanted a debugging tool to answer. After I change the code, which problems remain? I normalize compiler and lint results into one format, keep a snapshot of the submission and rerun the same checks on a proposed change. The main design trade-off is safety versus certainty. Parsing the file avoids executing untrusted submissions, but I cannot promise that a fix preserves behavior. I show the remaining diagnostics and give the developer tests to review separately.

## Concepts to study

Study AST visitors and scope resolution, TypeScript compiler hosts, static versus dynamic analysis, asymptotic estimates, multiset matching, REST status codes, React Query invalidation, JWT signing, password hashing, database transactions and indexing, structured model outputs, prompt injection and process isolation.

## Interview questions

**Why combine deterministic tools with a model?**

A compiler can reproduce a type mismatch. A model can suggest what the author intended using context and a stack trace. I separate those outputs so an uncertain explanation cannot change the static score.

**How does verification handle a line moving?**

I match by rule and message and consume each match once. This handles repeated messages better than a set. A changed message can still look like a new issue. A future version could match syntax-tree context.

**How do you protect private history?**

The token identifies the user. Every record query includes that user's ID. The default archive removes raw messages because even a diagnostic title can reveal identifiers. The HTTP integration test tries to access and delete another user's record.

**What does the benchmark prove?**

It confirms that these installed versions detected 30 expected rule occurrences in 20 selected examples. The fixture labels are incomplete and tailored to the rules. A general precision claim would require independent exhaustive labels and negative examples.

**Why avoid running the submitted program?**

Parsing supplies useful evidence while avoiding direct program execution. An analyzer itself still processes untrusted data. A public service should use disposable isolated workers with restricted capabilities.

**How would you scale the service?**

Move costly work to bounded job queues with separate workers for each runtime. Add cancellation, queue wait metrics and per-job budgets. Keep credentials out of workers and preserve opt-in retention across retries.

**Can a score of 100 prove correctness?**

No. It means no measured penalties were applied. It can miss logic errors, unobserved paths or incomplete analyzer coverage. I show the executed engines and notices with the score.

**What has been verified about Gemini?**

I verified a real Gemini review from the browser using a synthetic Python example. The UI displayed the provider's hypotheses, correction, generated Pytest cases and complexity comparison. Static findings went from three to zero after reanalysis. In a separate live API run across all four languages, the proposed Java edit reduced three findings to one. I use that example to explain why a candidate needs review. Runtime correctness remains unverified.
