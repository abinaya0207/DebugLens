# Analyzer benchmark

Detected **30 of 30** labeled rule occurrences (100.0%) across 20 snippets.

The run also produced 6 extra distinct rule occurrences. These are unlabelled findings, so they cannot be counted as either correct or false alarms without further review. The separate clean-file tests cover one example per language and are excluded from this denominator.

| Sample | Language | Expected rules | Observed rules | Matched |
|---|---|---|---|---|
| 1 | python | F401, F821, DL004 | DL004, F401, F821 | 3/3 |
| 2 | javascript | no-unused-vars, no-undef, no-unreachable | no-undef, no-unreachable, no-unused-vars | 3/3 |
| 3 | typescript | TS2322, TS18047 | TS18047, TS2322, TS6133 | 2/2 |
| 4 | java | UnusedLocalVariable, DL001 | DL001, UnusedLocalVariable | 2/2 |
| 5 | python | DL002, DL001 | DL001, DL002 | 2/2 |
| 6 | python | invalid-syntax | invalid-syntax | 1/1 |
| 7 | python | B311 | B311 | 1/1 |
| 8 | javascript | no-constant-condition, HTML | HTML, no-constant-condition, no-undef | 2/2 |
| 9 | javascript | syntax | syntax | 1/1 |
| 10 | typescript | TS2322, TS2304 | TS2304, TS2322, TS6133 | 2/2 |
| 11 | typescript | TS7027 | TS6133, TS7027 | 1/1 |
| 12 | java | UnusedPrivateField | UnusedPrivateField | 1/1 |
| 13 | java | compiler.err.illegal.start.of.type | compiler.err.illegal.start.of.type, compiler.err.premature.eof | 1/1 |
| 14 | java | UnnecessaryImport, compiler.err.cant.resolve.location | UnnecessaryImport, compiler.err.cant.resolve.location | 2/2 |
| 15 | typescript | TS6133 | TS2792, TS6133 | 1/1 |
| 16 | typescript | TS1109 | TS1109 | 1/1 |
| 17 | javascript | no-unused-vars | no-unused-vars | 1/1 |
| 18 | python | B105 | B105 | 1/1 |
| 19 | java | B105 | B105 | 1/1 |
| 20 | typescript | B105 | B105 | 1/1 |

Run `python benchmark.py` in backend with all engines installed. Cases and labels live in `backend/benchmark.py`. Each expected rule counts once per snippet. Extra diagnostics are listed and do not change coverage. The fixtures target implemented checks, so this is a regression measure. It cannot establish general recall, precision, runtime correctness or security. No AI calls or program execution. The first four results also populate the landing page examples.
