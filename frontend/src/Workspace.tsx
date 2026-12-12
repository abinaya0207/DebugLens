import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Editor from "@monaco-editor/react";
import {
  Play,
  Upload,
  Copy,
  Download,
  Trash2,
  Maximize,
  Minimize,
  PanelLeft,
  History,
  Settings,
  BookOpen,
  Code2,
  LoaderCircle,
  ChevronDown,
  ShieldCheck,
  LogOut,
  FileJson,
  Printer,
  ScanLine,
} from "lucide-react";
import { Brand, Theme } from "./App";
import { api, download, source } from "./api";
import { mark, type EditorInstance } from "./editor";
import { useApp } from "./state";
import {
  ext,
  langs,
  names,
  samples,
  type Report,
  type Health,
  type Language,
} from "./types";
import Results, { PrintReport } from "./Results";

const tabs = [
  "bugs",
  "fixes",
  "tests",
  "security",
  "complexity",
  "quality",
  "insights",
];
function detect(code: string): Language {
  if (
    /\b(public\s+(class|static|interface|enum)|import java\.|System\.out|package\s+\w+;|class \w+\s*\{[\s\S]{0,500}?\b(int|void|String)\s+\w+)/.test(
      code,
    )
  )
    return "java";
  if (/^\s*(def |print\(|from \w+ import|import \w+\s*$)/m.test(code))
    return "python";
  if (
    /\binterface |:\s*(string|number|boolean|unknown|any)\b|\b(const|let) \w+\s*:/.test(
      code,
    )
  )
    return "typescript";
  return /[;{}]|=>|\b(const|let|function|console\.)/.test(code)
    ? "javascript"
    : "python";
}
export default function Workspace() {
  const { user, prefs, setPrefs, signOut, draft, setDraft, notify, copy } =
    useApp();
  const { code, language, report: r, original } = draft;
  const lang = language === "auto" ? detect(code) : language;
  const { tab = "bugs" } = useParams(),
    navigate = useNavigate(),
    cache = useQueryClient();
  const [collapsed, collapse] = useState(true),
    [full, maximize] = useState(false),
    [width, resize] = useState(54);
  const [context, change] = useState({
    expected: "",
    actual: "",
    error: "",
    trace: "",
  });
  const [ai, enable] = useState(false),
    [save, consent] = useState(false);
  const [editor, ready] = useState<EditorInstance>();
  const input = useRef<HTMLInputElement>(null);
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const { data: health, error } = useQuery({
    queryKey: ["health"],
    queryFn: () => api<Health>("health"),
  });
  const canAI = health?.ai && (!!user || health.guest_ai);
  const current = r && original === code && lang === r.language;
  const run = useMutation({
    mutationFn: () =>
      api<Report>("analyze", user?.token, {
        code,
        language,
        ...(ai && canAI ? context : {}),
        level: prefs.level,
        save_source: !!user && save,
        ai: !!(ai && canAI),
      }),
    onSuccess: (report) => {
      if (!mounted.current) return;
      setDraft((d) =>
        d.code === code && d.language === language
          ? {
              language:
                language === "auto" && report.language !== lang
                  ? report.language
                  : language,
              code,
              original: code,
              report,
            }
          : d,
      );
      cache.invalidateQueries({ queryKey: ["history"] });
      navigate("/workspace/bugs");
      maximize(false);
      if (window.innerWidth <= 760)
        requestAnimationFrame(() =>
          document.querySelector(".output")?.scrollIntoView(),
        );
      enable(false);
      consent(false);
      notify("Analysis complete");
    },
    onError: (e) => {
      if (!mounted.current) return;
      enable(false);
      consent(false);
      notify(e.message);
    },
  });
  const busy = run.isPending;
  function analyse() {
    const check = source.safeParse(code);
    if (!check.success) return notify(check.error.issues[0].message);
    if (!busy) run.mutate();
  }
  const shortcut = useRef(analyse);
  shortcut.current = analyse;
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
        e.preventDefault();
        shortcut.current();
      }
      if (e.key === "Escape") {
        maximize(false);
        collapse(true);
      }
    };
    window.addEventListener("keydown", handler, true);
    return () => window.removeEventListener("keydown", handler, true);
  }, []);
  useEffect(() => {
    if (editor) mark(editor, current ? r.findings : []);
  }, [editor, current, r, lang]);
  function replace(value: string, l: Language | "auto") {
    if (
      code &&
      code !== samples[lang].code &&
      !confirm("Replace the current editor contents?")
    )
      return;
    setDraft({ language: l, code: value });
    change({ expected: "", actual: "", error: "", trace: "" });
    enable(false);
    consent(false);
  }
  async function upload(file?: File) {
    if (!file) return;
    const l = langs.find((l) => file.name.toLowerCase().endsWith("." + ext[l]));
    if (!l || file.size > 32000)
      return notify("Use a .py, .java, .ts or .js file up to 32,000 bytes.");
    try {
      replace(
        source.parse(
          new TextDecoder("utf-8", { fatal: true }).decode(
            await file.arrayBuffer(),
          ),
        ),
        l,
      );
    } catch {
      notify("Use a valid UTF-8 source file with up to 1,200 lines.");
    }
  }
  const limit = user ? health?.user_limit : health?.guest_limit;
  return (
    <>
      <div
        className={
          "work " + (collapsed ? "collapsed " : "") + (full ? "full" : "")
        }
      >
        <div className="bar row">
          <button
            className="icon"
            aria-expanded={!collapsed}
            onClick={() => collapse(!collapsed)}
            title="Toggle sidebar"
          >
            <PanelLeft />
          </button>
          <Brand />
          <span className="crumb">/ &nbsp; Workspace</span>
          <div className="grow" />
          <Theme />
          {user ? (
            <Link to="/settings" className="login">
              Settings
            </Link>
          ) : (
            <Link to="/login">Sign in</Link>
          )}
          <button className="primary" disabled={busy} onClick={analyse}>
            {busy ? <LoaderCircle className="spin" /> : <Play />}
            {busy ? "Analysing…" : "Analyse code"}
          </button>
        </div>
        <div className="desktop">
          <aside>
            <Link title="Workspace" className="selected" to="/workspace">
              <Code2 />
              <span>Workspace</span>
            </Link>
            <Link title="History" to="/history">
              <History />
              <span>History</span>
            </Link>
            <Link title="Help" to="/docs">
              <BookOpen />
              <span>Docs</span>
            </Link>
            <div className="grow" />
            <Link title="Settings" to="/settings">
              <Settings />
              <span>Settings</span>
            </Link>
            {user && (
              <button title="Sign out" onClick={signOut}>
                <LogOut />
                <span>Sign out</span>
              </button>
            )}
          </aside>
          <div
            className="panes"
            style={{ gridTemplateColumns: width + "% 6px minmax(0,1fr)" }}
          >
            <section className="source">
              <div className="tools row">
                <select
                  aria-label="Language"
                  value={language}
                  disabled={busy}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      language: e.target.value as Language | "auto",
                    })
                  }
                >
                  <option value="auto">Auto · {names[lang]}</option>
                  {langs.map((l) => (
                    <option value={l} key={l}>
                      {names[l]}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Samples"
                  value=""
                  disabled={busy}
                  onChange={(e) => {
                    const l = e.target.value as Language;
                    replace(samples[l].code, l);
                  }}
                >
                  <option disabled value="">
                    Samples
                  </option>
                  {langs.map((l) => (
                    <option key={l} value={l}>
                      {names[l]}
                    </option>
                  ))}
                </select>
                <div className="grow" />
                <input
                  type="file"
                  hidden
                  ref={input}
                  accept=".py,.java,.ts,.js"
                  onChange={(e) => {
                    upload(e.target.files?.[0]);
                    e.target.value = "";
                  }}
                />
                <button
                  title="Upload source"
                  disabled={busy}
                  onClick={() => input.current?.click()}
                >
                  <Upload />
                </button>
                <button title="Copy code" onClick={() => copy(code)}>
                  <Copy />
                </button>
                <button
                  title="Download source"
                  onClick={() => download("source." + ext[lang], code)}
                >
                  <Download />
                </button>
                <button
                  disabled={busy}
                  title="Clear editor"
                  onClick={() => replace("", language)}
                >
                  <Trash2 />
                </button>
                <select
                  aria-label="Font size"
                  value={prefs.font}
                  onChange={(e) =>
                    setPrefs({ ...prefs, font: +e.target.value })
                  }
                >
                  {Array.from({ length: 12 }, (_, i) => (
                    <option key={i}>{i + 11}</option>
                  ))}
                </select>
                <button
                  title="Full screen editor"
                  onClick={() => maximize(!full)}
                >
                  {full ? <Minimize /> : <Maximize />}
                </button>
              </div>
              <div className="editor">
                <Editor
                  theme={prefs.theme === "dark" ? "lens" : "vs"}
                  value={code}
                  language={lang}
                  onMount={(ed) => ready(ed)}
                  onChange={(value) => {
                    setDraft((d) => ({ ...d, code: value || "" }));
                  }}
                  options={{
                    readOnly: busy,
                    fontSize: prefs.font,
                    minimap: { enabled: false },
                    padding: { top: 18 },
                    automaticLayout: true,
                    autoIndent: "full",
                    scrollBeyondLastLine: false,
                    tabSize: 4,
                    wordWrap: "on",
                    links: false,
                    ariaLabel: "Source code",
                  }}
                />
              </div>
              <div className="options stack">
                <details>
                  <summary>
                    <ChevronDown /> Debugging context{" "}
                    <small>Optional · Gemini only</small>
                  </summary>
                  <div className="grid grid-cols-2 gap-2">
                    {Object.entries(context).map(([key, value], i) => (
                      <label key={key}>
                        {
                          [
                            "Expected behavior",
                            "Actual behavior",
                            "Error message",
                            "Stack trace",
                          ][i]
                        }
                        <textarea
                          maxLength={3000}
                          value={value}
                          onChange={(e) =>
                            change({ ...context, [key]: e.target.value })
                          }
                        />
                      </label>
                    ))}
                    <label>
                      Explanation
                      <select
                        value={prefs.level}
                        onChange={(e) =>
                          setPrefs({
                            ...prefs,
                            level: e.target.value as typeof prefs.level,
                          })
                        }
                      >
                        <option>beginner</option>
                        <option>technical</option>
                      </select>
                    </label>
                  </div>
                </details>
                <label className="row">
                  <input
                    type="checkbox"
                    disabled={!canAI || busy}
                    checked={ai}
                    onChange={(e) => enable(e.target.checked)}
                  />
                  Send code, diagnostics and context to Gemini this run
                </label>
                {ai ? (
                  <small>
                    Remove credentials first. Likely secrets block external
                    analysis.
                  </small>
                ) : (
                  <small>
                    <ShieldCheck /> Static only ·{" "}
                    {canAI
                      ? "No external AI request"
                      : error
                        ? "API offline"
                        : !health
                          ? "Checking service…"
                          : health.ai
                            ? "Sign in to enable Gemini"
                            : "Gemini is not configured"}
                  </small>
                )}
                {user && (
                  <label className="row">
                    <input
                      type="checkbox"
                      disabled={busy}
                      checked={save}
                      onChange={(e) => consent(e.target.checked)}
                    />
                    Save source and generated content with this report
                  </label>
                )}
              </div>
            </section>
            <div
              className="grip"
              role="separator"
              tabIndex={0}
              aria-label="Resize panels"
              aria-valuenow={width}
              aria-orientation="vertical"
              onKeyDown={(e) => {
                if (e.key === "ArrowRight" || e.key === "ArrowLeft")
                  resize(
                    Math.max(
                      30,
                      Math.min(70, width + (e.key === "ArrowRight" ? 2 : -2)),
                    ),
                  );
              }}
              onPointerDown={(e) =>
                e.currentTarget.setPointerCapture(e.pointerId)
              }
              onPointerMove={(e) => {
                if (e.currentTarget.hasPointerCapture(e.pointerId)) {
                  const rect =
                    e.currentTarget.parentElement!.getBoundingClientRect();
                  resize(
                    Math.max(
                      30,
                      Math.min(
                        70,
                        (100 * (e.clientX - rect.left)) / rect.width,
                      ),
                    ),
                  );
                }
              }}
            />
            <section className="output">
              <div className="row resultHead">
                <ScanLine />
                Analysis
                <div className="grow" />
                {r && current && !busy && (
                  <>
                    <button
                      title="Download JSON"
                      onClick={() =>
                        download("debuglens.json", JSON.stringify(r, null, 2))
                      }
                    >
                      <FileJson />
                      JSON
                    </button>
                    <button
                      title="Print or save PDF"
                      onClick={() => window.print()}
                    >
                      <Printer />
                      Print
                    </button>
                  </>
                )}
              </div>
              <nav aria-label="Analysis views" className="tabs row">
                {tabs.map((t) => (
                  <Link
                    key={t}
                    aria-current={tab === t ? "page" : undefined}
                    className={tab === t ? "active" : ""}
                    to={"/workspace/" + t}
                  >
                    {t}
                    {t === "bugs" && current && r
                      ? " " + r.findings.length
                      : ""}
                  </Link>
                ))}
              </nav>
              <div className="scroll" key={tab} aria-busy={busy}>
                {busy ? (
                  <div role="status" className="empty">
                    <LoaderCircle className="spin" />
                    <h3>Running analysis…</h3>
                    <p>Inspecting source without executing it.</p>
                  </div>
                ) : r && !current ? (
                  <div className="empty" role="status">
                    <ScanLine />
                    <h3>Source changed</h3>
                    <p>
                      Run a new analysis to update diagnostics and exports for
                      the current editor.
                    </p>
                    <button onClick={analyse}>Analyse current code</button>
                    {original && (
                      <button
                        onClick={() => {
                          if (
                            confirm(
                              "Replace the editor contents with the previous analysis source?",
                            )
                          )
                            setDraft({
                              ...draft,
                              language: r.language,
                              code: original,
                            });
                        }}
                      >
                        Restore previous source
                      </button>
                    )}
                  </div>
                ) : r ? (
                  <>
                    <Results
                      key={r.id}
                      report={r}
                      tab={tab}
                      original={original || ""}
                      locate={(f) => {
                        if (current && code) {
                          editor?.revealLineInCenter(f.line);
                          editor?.setPosition({
                            lineNumber: f.line,
                            column: f.column,
                          });
                          editor?.focus();
                        }
                      }}
                    />
                  </>
                ) : (
                  <div className="empty">
                    <ScanLine />
                    <h3>Ready to analyse</h3>
                    <p>
                      Run checks on the sample or paste your own source. Results
                      will appear here.
                    </p>
                    <button onClick={analyse}>
                      Analyse code <kbd>Ctrl ↵</kbd>
                    </button>
                  </div>
                )}
              </div>
            </section>
          </div>
        </div>
        <div className="status row">
          <span>
            {user ? "Personal history" : "Guest mode"}{" "}
            {limit ? "· " + limit + " requests/hour" : ""}
          </span>
          <span>
            {names[lang]} · {code.split("\n").length} lines
          </span>
        </div>
      </div>
      {current && r && !busy && <PrintReport report={r} />}
    </>
  );
}
