import { lazy, Suspense, useEffect, useState } from "react";
import {
  Routes,
  Route,
  Link,
  NavLink,
  Outlet,
  Navigate,
  useLocation,
} from "react-router-dom";
import { ArrowUpRight, Sun, Moon, Menu, X } from "lucide-react";
import { useApp } from "./state";
import Landing from "./Landing";
import { Auth, History, Settings, Info } from "./Pages";
const Workspace = lazy(() => import("./Workspace"));
export function Brand() {
  return (
    <Link className="brand" to="/">
      <img src="/mark.svg" width="33" alt="" />
      DebugLens
    </Link>
  );
}
export function Theme() {
  const { prefs, setPrefs } = useApp();
  return (
    <button
      className="icon"
      title="Switch theme"
      onClick={() =>
        setPrefs({ ...prefs, theme: prefs.theme === "dark" ? "light" : "dark" })
      }
    >
      {prefs.theme === "dark" ? <Sun /> : <Moon />}
    </button>
  );
}
function Layout() {
  const { user } = useApp(),
    [open, toggle] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => {
    toggle(false);
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <>
      <header>
        <div className="wrap row">
          <Brand />
          <nav aria-label="Main" className={open ? "open" : ""}>
            <NavLink to="/workspace">Workspace</NavLink>
            <NavLink to="/history">History</NavLink>
            <NavLink to="/docs">Docs</NavLink>
            <NavLink to="/about">About</NavLink>
          </nav>
          <div className="row actions">
            <Theme />
            <Link className="login" to={user ? "/settings" : "/login"}>
              {user ? "Settings" : "Sign in"}
            </Link>
            <Link
              className="btn primary"
              to={user ? "/workspace" : "/register"}
            >
              {user ? "Workspace" : "Get started"}
              <ArrowUpRight />
            </Link>
            <button
              className="icon mobile"
              aria-expanded={open}
              title="Navigation"
              onClick={() => toggle(!open)}
            >
              {open ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <Outlet />
      <footer className="wrap row">
        <Brand />
        <span>Static analysis with optional AI</span>
        <Link to="/docs">Documentation</Link>
        <Link to="/about">About</Link>
        <a href="/THIRD_PARTY_NOTICES.md">Third-party notices</a>
      </footer>
    </>
  );
}
export default function App() {
  const { user } = useApp(),
    location = useLocation();
  return (
    <Suspense
      fallback={
        <div className="loading" role="status">
          Loading workspace…
        </div>
      }
    >
      <Routes>
        <Route
          path="/workspace/:tab?"
          element={<Workspace key={user?.email ?? "guest"} />}
        />
        <Route element={<Layout />}>
          <Route index element={<Landing />} />
          {["login", "register"].map((p) => (
            <Route
              key={p}
              path={p}
              element={
                user ? (
                  <Navigate replace to={location.state?.next || "/workspace"} />
                ) : (
                  <Auth key={p} register={p === "register"} />
                )
              }
            />
          ))}
          {["docs", "about", "*"].map((p) => (
            <Route key={p} path={p} element={<Info page={p} />} />
          ))}
          <Route
            path="settings"
            element={user ? <Settings /> : <Navigate to="/login" />}
          />
          <Route
            path="history"
            element={
              user ? (
                <History />
              ) : (
                <Navigate to="/login" state={{ next: "/history" }} />
              )
            }
          />
        </Route>
      </Routes>
    </Suspense>
  );
}
