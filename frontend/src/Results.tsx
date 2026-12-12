import ContractTests from "./ContractTests";
import { useState, useRef } from "react";
import { DiffEditor } from "@monaco-editor/react";
import Insights, { distribution } from "./Insights";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Copy, Download, ShieldAlert } from "lucide-react";
import { type Report, type Finding, names, ext } from "./types";
import { Severity } from "./Landing";
import { useApp } from "./state";
import { api, compare, download, source } from "./api";

const limitations =
  "Static checks can miss problems and report false positives. They cannot guarantee security or runtime correctness. AI suggestions and tests are unverified.";
function Assets({ value, file }: { value: string; file: string }) {
  const { copy } = useApp();
  return (
    <>
      <button title="Copy" onClick={() => copy(value)}>
        <Copy />
      </button>
      <button title="Download" onClick={() => download(file, value)}>
        <Download />
      </button>
    </>
  );
}
function Fixes({ r, original }: { r: Report; original: string }) {
  const { prefs, user, setDraft, notify } = useApp();
  const [candidate, edit] = useState(r.corrected || original),
    [large, expand] = useState(false);
  const cleanup = useRef<{ dispose(): void } | null>(null);
  const cache = useQueryClient();
  const verify = useMutation({
    mutationFn: (code: string) =>
      api<Report>("static", user?.token, { code, language: r.language }),
    onSuccess: () => cache.invalidateQueries({ queryKey: ["history"] }),
  });
  if (!original)
    return (
      <p>
        Source was omitted from history. Paste the original and analyse again to
        use comparison.
      </p>
    );
  const after = verify.variables === candidate ? verify.data : undefined;
  const label = r.advice
    ? "Gemini suggestion · Unverified"
    : r.corrected
      ? "Ruff safe fixes · Review before applying"
      : "Manual correction";
  return (
    <div className={"stack " + (large ? "expanded" : "")}>
      <div className="row spread">
        <h3>{label}</h3>
        <button onClick={() => expand(!large)}>
          {large ? "Collapse" : "Expand"}
        </button>
      </div>
      {r.changes.map((c, i) => (
        <p key={i}>{c}</p>
      ))}
      <p>
        Edit the right side or revert individual changes with the gutter arrows.
        The original stays intact until you apply.
      </p>
      <DiffEditor
        keepCurrentOriginalModel
        keepCurrentModifiedModel
        height={large ? "50vh" : "310px"}
        original={original}
        modified={candidate}
        language={r.language}
        theme={prefs.theme === "dark" ? "lens" : "vs"}
        options={{
          automaticLayout: true,
          wordWrap: "on",
          diffWordWrap: "on",
          lineNumbersMinChars: 2,
          renderSideBySide: true,
          useInlineViewWhenSpaceIsLimited: false,
          originalEditable: false,
          renderMarginRevertIcon: true,
          fontSize: prefs.font,
          minimap: { enabled: false },
          links: false,
          scrollBeyondLastLine: false,
        }}
        onMount={(ed) => {
          cleanup.current?.dispose();
          const m = ed.getModifiedEditor();
          cleanup.current = m.onDidChangeModelContent(() => edit(m.getValue()));
          const models = ed.getModel();
          ed.onDidDispose(() => {
            cleanup.current?.dispose();
            queueMicrotask(() => {
              models?.original.dispose();
              models?.modified.dispose();
            });
          });
        }}
      />
      <div className="row flex-wrap">
        <button
          className="primary"
          disabled={verify.isPending || !source.safeParse(candidate).success}
          onClick={() => verify.mutate(candidate)}
        >
          {verify.isPending ? "Checking…" : "Verify fix"}
        </button>
        <button
          disabled={
            !source.safeParse(candidate).success ||
            candidate === original ||
            verify.isPending
          }
          onClick={() => {
            if (confirm("Replace editor contents with this candidate?")) {
              setDraft((d) => ({
                ...d,
                code: candidate,
                language: r.language,
              }));
              notify("Candidate applied. Reanalyse for a new report.");
            }
          }}
        >
          Apply
        </button>
        <Assets file={"corrected." + ext[r.language]} value={candidate} />
      </div>
      {verify.error && (
        <p role="alert" className="error">
          {verify.error.message}
        </p>
      )}
      {after && (
        <div className="panel stack">
          <h3>
            Findings · {r.findings.length} → {after.findings.length}
          </h3>
          {after.notices.map((n) => (
            <p key={n}>{n}</p>
          ))}
          {after.complete === false ||
          r.complete === false ||
          after.engines.join() !== r.engines.join() ? (
            <p className="notice">
              Comparable coverage is required to report resolved findings.
              Review both runs.
            </p>
          ) : (
            Object.entries(compare(r.findings, after.findings)).map(
              ([name, items]) => (
                <div key={name}>
                  <strong className="capitalize">
                    {name} ({items.length})
                  </strong>
                  {items.map((f, i) => (
                    <p key={i}>
                      {f.rule} · {f.title}
                    </p>
                  ))}
                </div>
              ),
            )
          )}
          <small>
            Matches rule and title, ignoring line movement. Static reanalysis
            cannot prove runtime correctness.
          </small>
        </div>
      )}
    </div>
  );
}
function Tests({ r }: { r: Report }) {
  const a = r.advice || r.suite;
  if (!a) return <p>No test cases generated yet.</p>;
  const suffix = ext[r.language];
  return (
    <div className="stack">
      <h3>
        {r.language === "java"
          ? "JUnit 5"
          : r.language === "python"
            ? "Pytest"
            : "Vitest"}{" "}
        · Unverified
      </h3>
      <p>
        Review inputs, expected outputs and code before use. No tests have run.
      </p>
      {r.advice && <p>Generated by Gemini from this analysis.</p>}
      {r.suite && <p>Contract template · {r.suite.contract}</p>}
      {a.cases.map((c, i) => (
        <article key={i}>
          <strong className="capitalize">{c.kind}</strong>
          <p>
            {c.inputs} → {c.expected}
          </p>
        </article>
      ))}
      <div className="row">
        <Assets
          value={a.tests}
          file={
            suffix === "py"
              ? "test_solution.py"
              : suffix === "java"
                ? "SolutionTest.java"
                : "solution.test." + suffix
          }
        />
      </div>
      <pre>{a.tests}</pre>
    </div>
  );
}
function Causes({ r }: { r: Report }) {
  if (!r.advice) return null;
  return (
    <div className="stack">
      <h3>Possible root causes · Gemini</h3>
      <p>AI hypotheses are unverified.</p>
      {!r.advice.hypotheses.length && (
        <p>Gemini reported no specific root cause.</p>
      )}
      {r.advice.hypotheses.map((h, i) => (
        <div className="panel" key={i}>
          <strong>
            {h.line ? "L" + h.line + " · " : ""}
            {h.symptom}
          </strong>
          <p>{h.cause}</p>
          <p>Suggested fix — {h.fix}</p>
          <p>Alternative — {h.alternative}</p>
        </div>
      ))}
    </div>
  );
}
function Complexity({ r }: { r: Report }) {
  const costs = r.advice?.costs;
  return (
    <>
      <h3>Static complexity estimates</h3>
      <p>
        Time {r.complexity.time} · Auxiliary space {r.complexity.space} · Output
        space {r.complexity.output_space ?? "Unknown"}
      </p>
      <p>{r.complexity.explanation}</p>
      <p>{r.complexity.suggestion}</p>
      {r.advice && (
        <div>
          <h3>Gemini comparison · Unverified</h3>
          {costs && (
            <table className="my-3 w-full table-fixed text-left">
              <thead>
                <tr>
                  <th scope="col">Estimate</th>
                  <th scope="col">Original</th>
                  <th scope="col">Corrected</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">Time</th>
                  <td>{costs.original_time}</td>
                  <td>{costs.corrected_time}</td>
                </tr>
                <tr>
                  <th scope="row">Auxiliary space</th>
                  <td>{costs.original_space}</td>
                  <td>{costs.corrected_space}</td>
                </tr>
              </tbody>
            </table>
          )}
          <p>{r.advice.optimization}</p>
        </div>
      )}
    </>
  );
}
function Quality({ r }: { r: Report }) {
  return (
    <>
      <h3>
        {r.complete === false ? "Partial quality score" : "Quality"} · {r.score}
        /100
      </h3>
      <p>Even a perfect score cannot establish correctness or security.</p>
      <p>
        Start at 100, subtract the following penalties and stop at zero. Each
        loop level after the first costs five points, capped at 15. A missing
        comment costs three points on files with 20 or more lines. Each line
        longer than 100 characters costs one point, capped at ten.
      </p>
      {Object.entries(r.deductions).map(([key, value]) => (
        <div className="row spread" key={key}>
          {key}
          <strong>−{value}</strong>
        </div>
      ))}
      <p>
        Address errors first, then review security warnings, split nested loops
        and document intent. Scores reflect only checks that ran.
      </p>
    </>
  );
}
export default function Results({
  report: r,
  tab,
  original,
  locate,
}: {
  report: Report;
  tab: string;
  original: string;
  locate: (f: Finding) => void;
}) {
  const security = r.findings.filter((f) => f.category === "Security");
  const list = tab === "security" ? security : r.findings;
  return (
    <div className="stack">
      {r.complete === false && (
        <p className="notice">
          Coverage is incomplete. Treat scores and comparisons as provisional.
        </p>
      )}
      {r.notices.map((n, i) => (
        <div key={i} className="notice">
          {n}
        </div>
      ))}
      <small>
        {names[r.language]} · {r.engines.join(" · ")}
      </small>
      {tab === "fixes" ? (
        <Fixes r={r} original={original} />
      ) : tab === "tests" ? (
        <>
          {!r.advice && <ContractTests report={r} />}
          <Tests r={r} />
        </>
      ) : tab === "quality" ? (
        <Quality r={r} />
      ) : tab === "complexity" ? (
        <Complexity r={r} />
      ) : tab === "insights" ? (
        <Insights report={r} />
      ) : (
        <>
          {tab === "security" ? (
            <p className="row">
              <ShieldAlert />
              Review potential risks. A clean scan cannot guarantee security.
            </p>
          ) : (
            <Causes r={r} />
          )}
          <h3>Static findings · {list.length}</h3>
          {!list.length && <p>No matches in the checks that ran.</p>}
          {list.map((f, i) => (
            <details className="diagnostic" key={i} open={i === 0}>
              <summary onClick={() => locate(f)}>
                <Severity f={f} />
                <span>
                  {f.title}
                  <small>
                    Ln {f.line}, Col {f.column} · {f.rule} · {f.source}
                  </small>
                </span>
              </summary>
              {f.snippet && <pre>{f.snippet}</pre>}
              <p>{f.explanation}</p>
              <strong>Suggested action</strong>
              <p>{f.action}</p>
            </details>
          ))}
        </>
      )}
      <small>{limitations}</small>
    </div>
  );
}
export function PrintReport({ report: r }: { report: Report }) {
  return (
    <article className="print">
      <h1>DebugLens · {names[r.language]} report</h1>
      <p>
        {r.created} · {r.engines.join(", ")}
      </p>
      <p>
        {r.findings.length} static findings ·{" "}
        {distribution(r.findings, "severity")
          .map((x) => x.count + " " + x.name)
          .join(" · ")}
      </p>
      {r.notices.map((n) => (
        <p key={n}>{n}</p>
      ))}
      {r.findings.map((f, i) => (
        <section key={i}>
          <h3>
            {f.category} · {f.severity} · L{f.line}:{f.column} · {f.source}{" "}
            {f.rule}
          </h3>
          <strong>{f.title}</strong>
          <pre>{f.snippet}</pre>
          <p>
            {f.explanation} {f.action}
          </p>
        </section>
      ))}
      <Quality r={r} />
      <Complexity r={r} />
      <Causes r={r} />
      {r.corrected && (
        <>
          <h3>{r.advice ? "Gemini" : "Ruff"} proposed changes</h3>
          <p>{r.changes.join(" · ")}</p>
          <pre>{r.corrected}</pre>
        </>
      )}
      <Tests r={r} />
      <p>{limitations}</p>
    </article>
  );
}
