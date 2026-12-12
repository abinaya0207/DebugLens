import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { randomUUID } from "node:crypto";
const url = process.env.APP_URL || "http://127.0.0.1:5173";
const browser = await chromium.launch({ channel: "chrome", headless: true });
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
page.setDefaultTimeout(40000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") console.log("Console", m.text().slice(0, 260));
});
await mkdir("../.local", { recursive: true });
const shot = (name) => page.screenshot({ path: "../.local/" + name + ".png" });
const click = (text) => page.getByText(text, { exact: true }).first().click();
const visible = (text) =>
  page.getByText(text, { exact: false }).first().waitFor();
const fits = async () =>
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  );
try {
  await page.goto(url);
  assert.match(await page.title(), /DebugLens/);
  await visible("Run demo");
  await page.waitForTimeout(800);
  await shot("home");
  await fits();
  await click("Run demo");
  await visible("Static findings");
  await page.waitForSelector(".monaco-editor .view-line");
  await page.waitForTimeout(700);
  await shot("work");
  await click("fixes");
  await page.waitForSelector(".monaco-diff-editor");
  await click("Verify fix");
  await visible("3 → 2");
  await shot("diff");
  await click("tests");
  await click("Generate six cases");
  await visible("Contract template");
  await click("security");
  await visible("Review potential risks");
  await page.getByTitle("Print or save PDF").waitFor();
  const result = page.waitForEvent("download");
  await page.getByTitle("Download JSON").click();
  assert.equal((await result).suggestedFilename(), "debuglens.json");
  await page.pdf({ path: "../.local/report.pdf" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(url);
  assert.match(await page.title(), /DebugLens/);
  await visible("Run demo");
  await page.waitForTimeout(500);
  await fits();
  await shot("mobile");
  await click("Open workspace");
  await page.waitForSelector(".monaco-editor .view-line");
  await fits();
  await shot("mobilework");
  await page.setViewportSize({ width: 1366, height: 880 });
  await page.goto(url + "/register");
  await page.locator("[name=email]").fill(randomUUID() + "@example.org");
  await page.locator("[name=password]").fill(randomUUID());
  await click("Create account");
  await page.waitForSelector(".monaco-editor .view-line");
  await page.getByLabel("Save source", { exact: false }).check();
  await page.locator(".bar .primary").click();
  await visible("Static findings");
  await page.getByTitle("History").click();
  await visible("Source saved");
  await click("Open");
  await visible("Static findings");
  await page.getByTitle("Settings").click();
  page.on("dialog", (d) => d.accept());
  const deleted = page.waitForResponse(
    (res) =>
      res.url().endsWith("/api/me") && res.request().method() === "DELETE",
  );
  await click("Delete account");
  assert.equal((await deleted).status(), 204);
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  assert.deepEqual(errors, []);
  console.log("Browser smoke passed");
} catch (e) {
  await shot("failure");
  throw e;
} finally {
  await browser.close();
}
