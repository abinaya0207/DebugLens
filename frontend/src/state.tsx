import {
  createContext,
  useContext,
  useState,
  useEffect,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import {
  samples,
  type Prefs,
  type User,
  type Report,
  type Language,
} from "./types";
const defaults: Prefs = { theme: "dark", font: 14, level: "beginner" };
export type Draft = {
  code: string;
  language: Language | "auto";
  report?: Report;
  original?: string;
};
const initial: Draft = { language: "python", code: samples.python.code };
function useStore() {
  const [user, setUser] = useState<User>();
  const [prefs, setPrefs] = useState<Prefs>(() => {
    try {
      return JSON.parse(localStorage.getItem("prefs") || "null") || defaults;
    } catch {
      return defaults;
    }
  });
  const [message, notify] = useState("");
  const [draft, setDraft] = useState<Draft>(initial);
  const client = useQueryClient();
  useEffect(() => {
    document.documentElement.dataset.theme = prefs.theme;
    try {
      localStorage.setItem("prefs", JSON.stringify(prefs));
    } catch {
      /* Private browsing can disable storage. Keep settings in memory. */
    }
  }, [prefs]);
  useEffect(() => {
    if (message) {
      const t = setTimeout(() => notify(""), 4200);
      return () => clearTimeout(t);
    }
  }, [message]);
  function account(u?: User) {
    client.clear();
    setUser(u);
    if (u) setPrefs(u.preferences);
    else setDraft(initial);
  }
  useEffect(() => {
    if (!user) return;
    const clear = () => {
      client.clear();
      setUser(undefined);
      setDraft(initial);
      notify("Session expired. Sign in again.");
    };
    const timer = setTimeout(clear, 3600000);
    window.addEventListener("session-expired", clear);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("session-expired", clear);
    };
  }, [user, client]);
  async function signOut() {
    try {
      await api("logout", user?.token, undefined, "POST");
      notify("Signed out");
    } catch {
      notify(
        "Local session cleared. Server revocation could not be confirmed.",
      );
    } finally {
      account();
    }
  }
  async function copy(value: string) {
    try {
      await navigator.clipboard.writeText(value);
      notify("Copied to clipboard");
    } catch {
      notify("Clipboard blocked. Select and copy the text manually.");
    }
  }
  return {
    user,
    prefs,
    setPrefs,
    account,
    signOut,
    notify,
    message,
    copy,
    draft,
    setDraft,
  };
}
const Context = createContext<ReturnType<typeof useStore> | null>(null);
export function Provider({ children }: { children: ReactNode }) {
  const state = useStore();
  return (
    <Context.Provider value={state}>
      {children}
      {state.message && (
        <div role="status" className="toast">
          {state.message}
        </div>
      )}
    </Context.Provider>
  );
}
export function useApp() {
  return useContext(Context)!;
}
