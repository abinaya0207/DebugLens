import {
  render,
  screen,
  fireEvent,
  waitFor,
  cleanup,
} from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { Provider } from "./state";
import App from "./App";
import { compare, source } from "./api";
import { samples } from "./types";

vi.mock("./editor", () => ({ mark: vi.fn() }));
vi.mock("@monaco-editor/react", () => ({
  default: ({
    value,
    onChange,
  }: {
    value: string;
    onChange: (v: string) => void;
  }) => (
    <textarea
      aria-label="Mock editor"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  ),
  DiffEditor: () => <div>Mock diff</div>,
}));
const fetcher = vi.fn();
const response = (content: unknown, status = 200) =>
  new Response(JSON.stringify(content), { status });
function show(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <QueryClientProvider
        client={
          new QueryClient({ defaultOptions: { queries: { retry: false } } })
        }
      >
        <Provider>
          <App />
        </Provider>
      </QueryClientProvider>
    </MemoryRouter>,
  );
}
beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("fetch", fetcher);
});
afterEach(() => {
  cleanup();
  fetcher.mockReset();
  vi.unstubAllGlobals();
});

it("links to the distributed notices without requiring a login", () => {
  show("/");
  expect(
    screen.getByRole("link", { name: "Third-party notices" }),
  ).toHaveAttribute("href", "/THIRD_PARTY_NOTICES.md");
});
it("switches benchmark examples", () => {
  show("/");
  expect(
    screen.getByText(
      "Undefined name " +
        String.fromCharCode(96) +
        "count" +
        String.fromCharCode(96),
    ),
  ).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: /TypeScript/ }));
  expect(screen.getByText(/not assignable/)).toBeVisible();
});
it("guards history and catches malformed login before the network", async () => {
  show("/history");
  fireEvent.click(await screen.findByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(/email/i);
  expect(fetcher).not.toHaveBeenCalled();
});
it("shows authentication errors", async () => {
  fetcher.mockResolvedValue(response({ detail: "Invalid password" }, 401));
  show("/login");
  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: "demo@example.org" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "a long password" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Invalid password",
  );
});
it("opens the editor after registration", async () => {
  fetcher
    .mockResolvedValueOnce(
      response({
        email: "demo@example.org",
        token: "test",
        preferences: { font: 14, level: "beginner", theme: "dark" },
      }),
    )
    .mockResolvedValue(response({ ai: false }));
  show("/register");
  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: "demo@example.org" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "a long password" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  expect(
    await screen.findByLabelText("Mock editor", {}, { timeout: 8000 }),
  ).toHaveValue(samples.python.code);
  expect(screen.getByText(/Personal history/)).toBeVisible();
});
it("sends edited source and renders the pending state and diagnostics", async () => {
  let finish!: (value: Response) => void;
  fetcher.mockResolvedValueOnce(response({ ai: false })).mockImplementationOnce(
    () =>
      new Promise<Response>((resolve) => {
        finish = resolve;
      }),
  );
  show("/workspace");
  const editor = await screen.findByLabelText("Mock editor");
  fireEvent.change(editor, { target: { value: "print(count)" } });
  fireEvent.click(screen.getAllByRole("button", { name: /Analyse code/ })[0]);
  expect(await screen.findByText("Running analysis…")).toBeVisible();
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  expect(JSON.parse(fetcher.mock.calls[1][1].body)).toMatchObject({
    code: "print(count)",
    ai: false,
    save_source: false,
  });
  finish(
    response({
      id: "abc",
      language: "python",
      notices: [],
      findings: samples.python.findings,
      engines: ["Ruff"],
      score: 78,
      deductions: {},
      complexity: {},
      changes: [],
    }),
  );
  expect(await screen.findByText("Static findings · 3")).toBeVisible();
  fireEvent.click(screen.getByText("tests"));
  expect(screen.getByText("Generate six cases")).toBeVisible();
  fireEvent.change(editor, { target: { value: "print(2)" } });
  expect(screen.getByText("Source changed")).toBeVisible();
  expect(screen.queryByTitle("Download JSON")).toBeNull();
  expect(screen.queryByText("Generate six cases")).toBeNull();
});
it("shows a missing page", () => {
  show("/missing");
  expect(screen.getByRole("heading")).toHaveTextContent("404");
});
it("explains the sign-in requirement while guest Gemini access is off", async () => {
  fetcher.mockResolvedValue(response({ ai: true, guest_ai: false }));
  show("/workspace");
  expect(await screen.findByText(/Sign in to enable Gemini/)).toBeVisible();
  expect(screen.getByLabelText(/Send code, diagnostics/)).toBeDisabled();
});
it("compares repeated findings as a multiset", () => {
  const [a, b] = samples.python.findings;
  expect(compare([a, a], [a, b])).toEqual({
    resolved: [a],
    remaining: [a],
    introduced: [b],
  });
});
it("enforces bytes for Unicode source", () => {
  expect(source.safeParse("λ".repeat(17000)).success).toBe(false);
});
