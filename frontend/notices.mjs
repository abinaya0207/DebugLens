// Read package data only. Do not load dependency code to generate notices.
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

function read(path) {
  return readFileSync(path, "utf8")
    .replace(/^\uFEFF/, "")
    .replace(/\r\n?/g, "\n")
    .replace(/[ \t]+$/gm, "")
    .trimEnd();
}

const lock = JSON.parse(read("package-lock.json"));
const output = "public/THIRD_PARTY_NOTICES.md";
const sections = [
  `# DebugLens third-party notices

DebugLens contributors reserve all rights to the original application.
The third-party components below retain their own licenses. Keep the
applicable copyright, license, attribution and disclaimer text with copies.

This inventory includes every production package in the frontend lockfile,
including type-only packages, and the Vite and Tailwind CSS notices for
generated assets. It includes Monaco's third-party notices, Lucide's Feather
credits and both licensing options supplied with DOMPurify.

## Icons

Microsoft's Visual Studio Code Codicons ship with Monaco as an unmodified
font. Source https://github.com/microsoft/vscode-codicons
License https://creativecommons.org/licenses/by/4.0/
Keep this credit and license link and identify any changes. The CC BY 4.0
legal text also appears in the Monaco notices below.`,
];
for (const [path, entry] of Object.entries(lock.packages)) {
  if (
    !path ||
    (entry.dev &&
      !["node_modules/vite", "node_modules/tailwindcss"].includes(path))
  )
    continue;
  const pkg = JSON.parse(read(join(path, "package.json")));
  if (
    !entry.license ||
    pkg.version !== entry.version ||
    !path.endsWith("node_modules/" + pkg.name)
  ) {
    throw new Error("Check installed version and license for " + path);
  }
  const files = readdirSync(path, { withFileTypes: true })
    .filter(
      (f) =>
        f.isFile() &&
        /^(licen[cs]e|copying|copyright|notice|thirdparty)/i.test(f.name),
    )
    .map((f) => f.name)
    .sort();
  if (!files.some((name) => /^(licen[cs]e|copying)/i.test(name))) {
    throw new Error("Missing license for " + path);
  }
  sections.push(`## ${pkg.name} ${entry.version} (${entry.license})`);
  for (const name of files) {
    let body = read(join(path, name));
    if (pkg.name === "vite" && name === "LICENSE.md") {
      // Only the Vite core helpers are shipped, not the build tool's own dependency tree.
      body = body.split("# Licenses of bundled dependencies")[0].trimEnd();
    }
    if (!body || body.includes("\uFFFD") || body.includes("~~~~~~~~")) {
      throw new Error("Review license encoding and delimiters for " + path);
    }
    sections.push(`### ${name}\n\n~~~~~~~~text\n${body}\n~~~~~~~~`);
  }
}
const content = sections.join("\n\n") + "\n";
if (process.argv.includes("--write")) writeFileSync(output, content);
for (const file of [
  output,
  ...(process.argv.includes("--dist") ? ["dist/THIRD_PARTY_NOTICES.md"] : []),
]) {
  if (read(file) !== content.trimEnd()) {
    throw new Error(
      "Stale notices in " +
        file +
        ". Run npm run notices and review the changes.",
    );
  }
}
console.log(
  "Verified notices for",
  sections.filter((s) => s.startsWith("## ")).length,
  "packages",
);
