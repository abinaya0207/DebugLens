import { chromium } from "playwright-core";
import { randomUUID } from "node:crypto";
import { readFile, mkdir } from "node:fs/promises";
import assert from "node:assert/strict";

const url = new URL(process.env.APP_URL || "http://127.0.0.1:5173");
assert.equal(url.hostname, "127.0.0.1");
const browser = await chromium.launch({ channel: "chrome", headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
await page
  .context()
  .grantPermissions(["clipboard-read", "clipboard-write"], {
    origin: url.origin,
  });
await mkdir("../.local", { recursive: true });
const errors = [];
page.on("pageerror", (err) => errors.push(err.name));
page.on("dialog", (d) => d.accept());
const byTitle = (title) => page.getByTitle(title, { exact: true });
const tab = (name) =>
  page.locator(".tabs").getByText(name, { exact: true }).click();
const shot = (name) =>
  page.screenshot({ path: "../.local/review-" + name + ".png" });
const fits = async () =>
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  );
const post = (path) =>
  page.waitForResponse(
    (r) =>
      r.url() === url.origin + "/api/" + path &&
      r.request().method() === "POST",
    { timeout: 100000 },
  );
const download = async (locator) => {
  const event = page.waitForEvent("download");
  await locator.click();
  return readFile(await (await event).path(), "utf8");
};
const run = async () => {
  const pending = post("analyze");
  await page.locator(".bar .primary").click();
  const res = await pending;
  assert(res.ok());
  assert(!res.request().postDataJSON().ai);
  await page
    .locator(".scroll")
    .getByText(/Static findings/)
    .waitFor();
  return res.json();
};
let token,
  stage = "home";
try {
  await page.goto(url.href);
  assert.match(await page.title(), /DebugLens/);
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await fits();
  }
  await page.goto(url.origin + "/register");
  await page.locator("[name=email]").fill(randomUUID() + "@example.org");
  await page.locator("[name=password]").fill(randomUUID());
  const registration = post("register");
  await page.getByRole("button", { name: "Create account" }).click();
  token = (await (await registration).json()).token;
  assert(token);
  await page.waitForSelector(".monaco-editor .view-line");
  for (const lang of ["javascript", "typescript", "java", "python"]) {
    stage = lang + " markers";
    await page.getByLabel("Samples").selectOption(lang);
    const report = await run();
    assert.equal(report.language, lang);
    assert(report.findings.length);
    await page.waitForSelector(
      ".editor .squiggly-error, .editor .squiggly-warning",
    );
    console.log(lang, report.findings.length, "findings and Monaco markers");
  }
  stage = "insights";
  await tab("insights");
  await page.getByText("By category").waitFor();
  await shot("insights");
  for (const width of [820, 768, 390, 320]) {
    stage = "width " + width;
    await page.setViewportSize({ width, height: 860 });
    await fits();
    if (width === 390) await shot("mobile");
  }
  await page.setViewportSize({ width: 1366, height: 900 });
  await byTitle("Switch theme").click();
  await page.waitForSelector("html[data-theme=light]");
  await shot("light");
  await byTitle("Switch theme").click();
  stage = "clipboard";
  const before = await download(byTitle("Download source"));
  await byTitle("Copy code").click();
  await page.waitForFunction(
    (expected) =>
      navigator.clipboard
        .readText()
        .then((s) => s.replaceAll("\r\n", "\n") === expected),
    before,
  );
  stage = "tests";
  await tab("tests");
  await page.getByText("Generate six cases").click();
  await page.locator(".scroll pre").waitFor();
  const tests = await download(
    page.locator(".scroll").getByTitle("Download", { exact: true }),
  );
  assert(
    tests.includes("def test_normal") && tests.includes("def test_exception"),
  );
  const report = JSON.parse(await download(byTitle("Download JSON")));
  assert.equal(report.suite.tests, tests);
  await page.emulateMedia({ media: "print" });
  assert(await page.locator(".print").isVisible());
  assert((await page.pdf()).length > 5000);
  await page.emulateMedia({ media: "screen" });
  stage = "apply";
  await tab("fixes");
  await page.waitForSelector(".monaco-diff-editor");
  assert.equal(await download(byTitle("Download source")), before);
  await page.getByText("Apply", { exact: true }).click();
  await page.getByText("Source changed").waitFor();
  assert.equal(await byTitle("Download JSON").count(), 0);
  assert.equal(await download(byTitle("Download source")), report.corrected);
  await page.getByText("Restore previous source").click();
  assert.equal(await download(byTitle("Download source")), before);
  stage = "upload";
  await byTitle("Clear editor").click();
  await page.locator(".bar .primary").click();
  await page.getByText(/Use 1–32/).waitFor();
  const input = page.locator("input[type=file]");
  const upload = (name, code) =>
    input.setInputFiles({
      name,
      mimeType: "text/plain",
      buffer: Buffer.from(code),
    });
  await upload("bad.txt", "unsuitable");
  await page.getByText(/Use a .py/).waitFor();
  await upload("good.ts", "export const total: number = 4;");
  assert.equal(
    await page.getByLabel("Language", { exact: true }).inputValue(),
    "typescript",
  );
  const clean = await run();
  assert.equal(clean.findings.length, 0);
  await tab("insights");
  await page.getByText("No findings to chart").waitFor();
  stage = "history";
  await byTitle("History").click();
  await page.getByText("Analysis history", { exact: true }).waitFor();
  await page.getByLabel("language", { exact: true }).selectOption("typescript");
  await page.waitForFunction(
    () => document.querySelectorAll(".record").length === 2,
  );
  await page.getByText("Compare", { exact: true }).first().click();
  await page.getByText("Compare", { exact: true }).last().click();
  await page.getByText(/Compared in selection order/).waitFor();
  await page.getByText("Clear history").click();
  await page.getByText(/No matching reports/).waitFor();
  stage = "settings";
  await page.locator("header").getByText("Settings").click();
  await page.getByLabel("AI explanations").selectOption("technical");
  await page.getByText("Save to account").click();
  await page.getByText("Preferences saved").waitFor();
  await page.getByText("Delete account").click();
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  token = undefined;
  for (const path of ["docs", "about", "login", "register", "nonexistent"]) {
    await page.goto(url.origin + "/" + path);
    await page.getByRole("heading").first().waitFor();
    await page.setViewportSize({ width: 375, height: 830 });
    await fits();
  }
  assert.deepEqual(errors, []);
  console.log("Release browser checks passed");
} catch (e) {
  console.log("Failed at", stage, e.name, errors);
  await shot("failure");
  process.exitCode = 1;
} finally {
  if (token)
    await page.request.delete(url.origin + "/api/me", {
      headers: { Authorization: "Bearer " + token },
    });
  await browser.close();
}
