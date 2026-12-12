import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Play,
  Sparkles,
  ShieldCheck,
  ScanLine,
  GitCompare,
  TriangleAlert,
  CircleX,
  ChevronRight,
  Code2,
  Activity,
  CheckCircle2,
  Maximize2,
  LoaderCircle,
} from "lucide-react";
import {
  samples,
  names,
  langs,
  ext,
  type Language,
  type Report,
  type Finding,
} from "./types";
import { useApp } from "./state";
import { api } from "./api";

function Waves() {
  return (
    <svg
      viewBox="0 0 1600 710"
      preserveAspectRatio="none"
      aria-hidden="true"
      className="waves"
    >
      <defs>
        <linearGradient id="wave">
          <stop stopColor="#634fff" />
          <stop offset=".21" stopColor="#a174ff" />
          <stop offset=".5" stopColor="#593fe4" stopOpacity=".2" />
          <stop offset=".79" stopColor="#865bff" />
          <stop offset="1" stopColor="#555bff" />
        </linearGradient>
      </defs>
      {Array.from({ length: 46 }, (_, i) => (
        <path
          key={i}
          fill="none"
          stroke="url(#wave)"
          opacity={0.1 + i / 240}
          strokeWidth={i % 9 === 0 ? 1.3 : 0.75}
          d={
            "M -20 " +
            (242 + i * 4) +
            " C 205 " +
            (232 + i * 7) +
            " 225 " +
            (630 - i * 3) +
            " 640 " +
            (490 + i * 4) +
            " S 1050 " +
            (710 - i * 7) +
            " 1270 " +
            (470 - i * 2) +
            " S 1440 " +
            (240 + i * 6) +
            " 1630 " +
            (206 + i * 4)
          }
        />
      ))}
      {Array.from({ length: 90 }, (_, i) => (
        <circle
          key={i}
          cx={(i * 787) % 1600}
          cy={30 + ((i * i * 23) % 440)}
          r={i % 4 === 0 ? 1.45 : 0.8}
          opacity={0.15 + (i % 5) / 10}
          fill="#baa6ff"
        />
      ))}
    </svg>
  );
}
function Syntax({ line }: { line: string }) {
  return (
    <>
      {line.split(/("[^"]*"|'[^']*'|\b\w+\b)/g).map((s, i, a) => (
        <span
          key={i}
          className={
            /^(return|import|def|public|class|function|const|int|void|null|string|number|let)$/.test(
              s,
            )
              ? "keyword"
              : /^\d+$/.test(s)
                ? "number"
                : /^['"]/.test(s)
                  ? "string"
                  : a[i + 1]?.startsWith("(")
                    ? "func"
                    : /^(numbers|total|scores|name|items|sum|count|tax)$/.test(
                          s,
                        )
                      ? "var"
                      : ""
          }
        >
          {s}
        </span>
      ))}
    </>
  );
}
export function Severity({ f }: { f: Finding }) {
  return f.severity === "error" ? (
    <CircleX className="error" aria-label="Error" />
  ) : (
    <TriangleAlert className="warning" aria-label="Warning" />
  );
}
export default function Landing() {
  const { draft, setDraft, user, notify } = useApp(),
    navigate = useNavigate();
  const [lang, select] = useState<Language>("python"),
    [busy, load] = useState(false),
    [focus, highlight] = useState<number>();
  const { code, findings } = samples[lang];
  async function open(run = false) {
    if (
      draft.code &&
      !langs.some((l) => samples[l].code === draft.code) &&
      !confirm("Replace your current editor contents with this example?")
    )
      return;
    load(true);
    try {
      const report = run
        ? await api<Report>("static", user?.token, { code, language: lang })
        : undefined;
      setDraft({
        code,
        language: lang,
        report,
        original: report ? code : undefined,
      });
      navigate("/workspace");
    } catch (e) {
      notify((e as Error).message);
    } finally {
      load(false);
    }
  }
  return (
    <main className="landing">
      <Waves />
      <section className="hero wrap">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
        >
          <div className="eyebrow">
            <Sparkles /> AI-powered code analysis
          </div>
          <h1>
            Find bugs. <span>Understand why.</span>
          </h1>
          <p>
            DebugLens combines static analysis and AI to explain root causes,
            <br className="wide" /> suggest fixes, and generate tests for your
            code.
          </p>
          <div className="row justify-center ctas">
            <Link className="btn primary" to="/workspace">
              Open workspace <ArrowRight />
            </Link>
            <button disabled={busy} onClick={() => open(true)}>
              {busy ? <LoaderCircle className="spin" /> : <Play />}
              {busy ? "Analysing…" : "Run demo"}
            </button>
          </div>
        </motion.div>
        <div className="preview">
          <div className="previewHead row">
            <div className="lights">
              <i />
              <i />
              <i />
            </div>
            <div className="languages row">
              {langs.map((l) => (
                <button
                  disabled={busy}
                  onClick={() => {
                    select(l);
                    highlight(undefined);
                  }}
                  aria-pressed={l === lang}
                  className={l === lang ? "active" : ""}
                  key={l}
                >
                  <span className={"lang " + l}>
                    {l === "java" ? "J" : ext[l]}
                  </span>
                  {names[l]}
                </button>
              ))}
            </div>
            <button
              title="Open example in workspace"
              className="icon"
              disabled={busy}
              onClick={() => open()}
            >
              <Maximize2 />
            </button>
          </div>
          <div className="demoGrid">
            <div className="demoCode">
              <div className="row file">
                <Code2 /> {lang === "java" ? "Input" : "example"}.{ext[lang]}
              </div>
              <pre>
                {code.split("\n").map((s, i) => {
                  const f = findings.find((f) => f.line === i + 1);
                  return (
                    <div
                      key={i}
                      className={
                        (f?.severity || "") +
                        (focus === i + 1 ? " focused" : "")
                      }
                    >
                      <b>{i + 1}</b>
                      <Syntax line={s} />
                      {"\n"}
                    </div>
                  );
                })}
              </pre>
            </div>
            <div className="demoReport">
              <div className="row">
                <Activity /> Analysis results{" "}
                <span className="pill">{findings.length} issues</span>
              </div>
              {findings.map((f) => (
                <button
                  key={f.rule}
                  className={"issue " + (focus === f.line ? "chosen" : "")}
                  onClick={() =>
                    highlight(focus === f.line ? undefined : f.line)
                  }
                >
                  <Severity f={f} />
                  <span>
                    {f.title}
                    <small>
                      Line {f.line} · {f.source} · {f.rule}
                    </small>
                    {focus === f.line && <small>{f.action}</small>}
                  </span>
                  <ChevronRight />
                </button>
              ))}
            </div>
          </div>
          <div className="demoFoot row">
            <CheckCircle2 /> Example analysis{" "}
            <span>Static checks · No code executed</span>
          </div>
        </div>
      </section>
      <section className="wrap features">
        <div className="kicker">HOW IT WORKS</div>
        <h2>From finding to follow-up check</h2>
        <div className="grid md:grid-cols-3 gap-10">
          {[
            [
              ScanLine,
              "Inspect the source",
              "Paste or upload a file. Run language-specific tools including Ruff, Bandit, PMD, Javac, ESLint and the TypeScript compiler.",
            ],
            [
              ShieldCheck,
              "Explore the cause",
              "Follow each diagnostic to its line. Opt in to Gemini for possible root causes, corrections and test cases.",
            ],
            [
              GitCompare,
              "Review the difference",
              "Edit a proposed fix in Monaco, rerun static checks and export a report with the remaining findings.",
            ],
          ].map(([Icon, title, text]) => (
            <article key={String(title)}>
              <Icon />
              <h3>{String(title)}</h3>
              <p>{String(text)}</p>
            </article>
          ))}
        </div>
        <Link className="btn primary" to="/workspace">
          Try DebugLens <ArrowRight />
        </Link>
      </section>
    </main>
  );
}
