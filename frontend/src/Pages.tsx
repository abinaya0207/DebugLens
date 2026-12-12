import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Trash2, ArrowRight, History as HistoryIcon } from "lucide-react";
import { api, credentials, compare } from "./api";
import {
  langs,
  names,
  samples,
  type Report,
  type Summary,
  type User,
} from "./types";
import { useApp } from "./state";

export function Auth({ register }: { register: boolean }) {
  const { account } = useApp();
  const [error, setError] = useState("");
  const mutation = useMutation({
    mutationFn: (data: Record<string, string>) =>
      api<User>(register ? "register" : "login", undefined, data),
    onSuccess: account,
    onError: (e) => setError(e.message),
  });
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const parsed = credentials.safeParse(
      Object.fromEntries(new FormData(e.currentTarget)),
    );
    if (!parsed.success) return setError(parsed.error.issues[0].message);
    setError("");
    mutation.mutate(parsed.data);
  }
  return (
    <main className="page narrow">
      <form className="panel stack" onSubmit={submit} noValidate>
        <h1>{register ? "Create your account" : "Sign in"}</h1>
        <p>
          {register
            ? "Keep private reports, sync editor settings and opt in to Gemini."
            : "Access your history and preferences."}
        </p>
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            minLength={12}
            maxLength={128}
            placeholder="At least 12 characters"
            autoComplete={register ? "new-password" : "current-password"}
            required
          />
        </label>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        {register && (
          <small>
            Use 12–128 characters with at least five distinct characters.
            Password recovery is unavailable.
          </small>
        )}
        <button className="primary" disabled={mutation.isPending}>
          {mutation.isPending
            ? "Please wait…"
            : register
              ? "Create account"
              : "Sign in"}{" "}
          <ArrowRight />
        </button>
        <Link to={register ? "/login" : "/register"}>
          {register ? "Already registered? Sign in" : "Create an account"}
        </Link>
        <Link to="/workspace">Continue as a guest</Link>
      </form>
    </main>
  );
}

export function Settings() {
  const { user, prefs, setPrefs, signOut, account, notify } = useApp();
  async function update(remove = false) {
    if (remove && !confirm("Permanently delete your account and all analyses?"))
      return;
    try {
      await api(
        remove ? "me" : "me/preferences",
        user?.token,
        remove ? undefined : prefs,
        remove ? "DELETE" : "PUT",
      );
      if (remove) {
        account();
      }
      notify(remove ? "Account deleted" : "Preferences saved");
    } catch (e) {
      notify((e as Error).message);
    }
  }
  return (
    <main className="page narrow">
      <section className="panel stack">
        <h1>Settings</h1>
        <p>{user?.email}</p>
        <label>
          Theme
          <select
            value={prefs.theme}
            onChange={(e) =>
              setPrefs({
                ...prefs,
                theme: e.target.value === "dark" ? "dark" : "light",
              })
            }
          >
            <option>dark</option>
            <option>light</option>
          </select>
        </label>
        <label>
          Editor size · {prefs.font}px
          <input
            type="range"
            min="11"
            max="22"
            value={prefs.font}
            onChange={(e) => setPrefs({ ...prefs, font: +e.target.value })}
          />
        </label>
        <label>
          AI explanations
          <select
            value={prefs.level}
            onChange={(e) =>
              setPrefs({
                ...prefs,
                level: e.target.value === "beginner" ? "beginner" : "technical",
              })
            }
          >
            <option>beginner</option>
            <option>technical</option>
          </select>
        </label>
        <small>
          Changes apply on this browser immediately. Save to sync across
          sessions.
        </small>
        <button className="primary" onClick={() => update()}>
          Save to account
        </button>
        <button onClick={signOut}>Sign out everywhere</button>
        <button className="error" onClick={() => update(true)}>
          Delete account
        </button>
      </section>
    </main>
  );
}

export function History() {
  const { user, draft, setDraft, notify } = useApp(),
    navigate = useNavigate();
  const [filter, set] = useState({
      q: "",
      language: "",
      severity: "",
      day: "",
    }),
    [offset, page] = useState(0),
    [pair, pick] = useState<Report[]>([]);
  const query = new URLSearchParams(
    Object.entries(filter).filter(([, v]) => v),
  );
  query.set("offset", String(offset));
  const { data, isPending, error, refetch } = useQuery({
    queryKey: ["history", query.toString(), user?.email],
    queryFn: () => api<Summary[]>("history?" + query, user?.token),
  });
  function change(key: string, v: string) {
    set({ ...filter, [key]: v });
    page(0);
  }
  async function action(key: string, mode: string) {
    try {
      if (mode === "delete") {
        if (
          !confirm(
            key
              ? "Delete this analysis?"
              : "Delete your entire history including stored source?",
          )
        )
          return;
        await api(
          key ? "history/" + key : "history",
          user?.token,
          undefined,
          "DELETE",
        );
        pick([]);
        page(0);
        await refetch();
        return;
      }
      const r = await api<Report>("history/" + key, user?.token);
      if (mode === "compare") {
        pick((p) =>
          p.some((i) => i.id === key)
            ? p.filter((i) => i.id !== key)
            : [...p.slice(-1), r],
        );
        return;
      }
      if (
        draft.code &&
        draft.original !== draft.code &&
        draft.code !== samples.python.code &&
        !confirm("Replace your unsaved editor changes with this report?")
      )
        return;
      setDraft({
        language: r.language,
        code: r.code || "",
        original: r.code || "",
        report: r,
      });
      navigate("/workspace");
    } catch (e) {
      notify((e as Error).message);
    }
  }
  return (
    <main className="page stack">
      <div className="row flex-wrap spread">
        <h1>Analysis history</h1>
        <button onClick={() => action("", "delete")}>Clear history</button>
      </div>
      <p>Filter by UTC date or compare two reports in selection order.</p>
      <div className="row filters">
        <input
          type="search"
          aria-label="Search"
          placeholder="Rule, category or ID"
          value={filter.q}
          onChange={(e) => change("q", e.target.value)}
        />
        {(["language", "severity"] as const).map((k) => (
          <select
            key={k}
            aria-label={k}
            value={filter[k]}
            onChange={(e) => change(k, e.target.value)}
          >
            <option value="">Any {k}</option>
            {(k === "language" ? langs : ["warning", "error", "info"]).map(
              (o) => (
                <option key={o}>{o}</option>
              ),
            )}
          </select>
        ))}
        <input
          aria-label="UTC date"
          type="date"
          value={filter.day}
          onChange={(e) => change("day", e.target.value)}
        />
      </div>
      {pair.length === 2 && (
        <div className="panel">
          Compared in selection order · Score {pair[0].score} → {pair[1].score}{" "}
          ·{" "}
          {Object.entries(compare(pair[0].findings, pair[1].findings))
            .map(([k, v]) => v.length + " " + k)
            .join(" · ")}
          <p>
            Based on rule and title. Source-free history uses generic titles.
            Partial results may omit findings.
          </p>
        </div>
      )}
      {isPending ? (
        "Loading…"
      ) : error ? (
        <p className="error">{error.message}</p>
      ) : !data?.length ? (
        <p>
          No matching reports. <Link to="/workspace">Analyse code</Link>
        </p>
      ) : (
        <>
          <div
            className="trend row"
            role="img"
            aria-label={
              "Quality scores from oldest to newest " +
              data
                .slice()
                .reverse()
                .map((r) => r.score)
                .join(", ")
            }
          >
            Quality trend <small>oldest to newest on this page</small>
            {data
              .slice()
              .reverse()
              .map((d) => (
                <b
                  key={d.id}
                  style={{ height: 4 + d.score * 0.48 }}
                  title={d.score + "/100"}
                />
              ))}
          </div>
          {data.map((r) => (
            <div className="row panel record" key={r.id}>
              <HistoryIcon />
              <div className="grow">
                <strong>
                  {names[r.language]} · {r.total} findings · {r.score}/100{" "}
                  {r.complete === false ? "(partial)" : ""}
                </strong>
                <p>
                  {new Date(r.created).toLocaleString()} ·{" "}
                  {r.saved ? "Source saved" : "Summary only"} · Top rule{" "}
                  {r.frequent}
                </p>
              </div>
              <button onClick={() => action(r.id, "open")}>Open</button>
              <button
                aria-pressed={pair.some((p) => p.id === r.id)}
                onClick={() => action(r.id, "compare")}
              >
                Compare
              </button>
              <button
                title="Delete analysis"
                onClick={() => action(r.id, "delete")}
              >
                <Trash2 />
              </button>
            </div>
          ))}
        </>
      )}
      <div className="row">
        <button disabled={!offset} onClick={() => page(offset - 20)}>
          Previous
        </button>
        <button
          disabled={data?.length !== 20}
          onClick={() => page(offset + 20)}
        >
          Next
        </button>
      </div>
    </main>
  );
}
export function Info({ page }: { page: string }) {
  return (
    <main className="page prose stack">
      {page === "docs" ? (
        <>
          <h1>Using DebugLens</h1>
          <h2>Start with a single file</h2>
          <p>
            Choose an example or upload a UTF-8 .py, .js, .ts or .java file up
            to 32,000 bytes and 1,200 lines. Auto-detection uses syntax hints.
            Choose a language manually for ambiguous snippets. Use Ctrl or ⌘ +
            Enter to analyse.
          </p>
          <h2>What runs</h2>
          <p>
            Python uses AST, Ruff and Bandit. Java uses PMD and Javac with a
            complete class. JavaScript uses ESLint. TypeScript uses strict
            compiler diagnostics without project imports. Checks see one file
            and can miss problems. No submitted program or test runs.
          </p>
          <h2>Feedback and fixes</h2>
          <p>
            Click a finding to locate it. Review Ruff or Gemini suggestions in
            Fixes, or edit a candidate manually. Reanalyse to compare rule and
            message counts. A clean report cannot prove correctness or security.
          </p>
          <h2>Read the estimates</h2>
          <p>
            Auxiliary space covers working memory. Output space covers directly
            returned collections. A nested loop returning all pairs may need
            quadratic output even with constant temporary space. Recursive costs
            can be unknown.
          </p>
          <p>
            Sign in to opt in to Gemini for a single run. Review its tests
            against the proposed behavior. Without Gemini, generate six
            contract-based tests for numeric lists in Tests.
          </p>
          <h2>Privacy and limits</h2>
          <p>
            Guest requests are limited per address per UTC hour. See the
            workspace for configured limits. Source goes to the API. Gemini
            receives source, context and diagnostics only when enabled for the
            request. Remove credentials first. Secret screening is approximate.
          </p>
          <p>
            Signed-in history stores summaries automatically. Saving source also
            retains generated content. Delete records from History. Tokens are
            memory-only and expire after one hour or a page reload. Password
            reset is unavailable.
          </p>
        </>
      ) : page === "about" ? (
        <>
          <h1>About DebugLens</h1>
          <p>
            DebugLens is a developer workbench for understanding why code fails.
            It pairs reproducible compiler and lint findings with optional
            explanations from Gemini.
          </p>
          <p>
            React and Monaco power the editor. FastAPI coordinates isolated tool
            processes and stores account history in PostgreSQL. Scores expose
            each deduction, and every report identifies the tools that ran.
          </p>
          <Link to="/docs">Read the guide</Link>
        </>
      ) : (
        <>
          <h1>404 · Page not found</h1>
          <p>This route does not exist.</p>
        </>
      )}
      <Link className="btn primary" to="/workspace">
        Open workspace <ArrowRight />
      </Link>
    </main>
  );
}
