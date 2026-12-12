const fs = require("node:fs"),
  path = require("node:path");
const typed = process.argv[2] === "typescript";
const name = typed ? "input.ts" : "input.js",
  code = fs.readFileSync(name, "utf8");
const ts = require("typescript");
const file = ts.createSourceFile(name, code, ts.ScriptTarget.Latest, true);
const rows = [];
let depth = 0,
  work = 0,
  sort = 0,
  aux = 0,
  output = 0,
  recursive = false;
function scope(root) {
  const returned = new Set(),
    growth = new Map(),
    declared = new Map();
  function grow(key, degree) {
    growth.set(key, Math.max(growth.get(key) || 0, degree));
  }
  function visit(n, d = 0, target = "") {
    if (ts.isFunctionLike(n)) {
      scope(n);
      return;
    }
    if (ts.isIterationStatement(n, false)) {
      depth = Math.max(depth, d + 1);
      ts.forEachChild(n, (c) => visit(c, d + Number(c === n.statement)));
      return;
    }
    if (ts.isVariableDeclaration(n)) {
      target = n.name.getText(file);
      declared.set(target, d);
    }
    if (
      ts.isReturnStatement(n) ||
      (root.body === n && ts.isArrowFunction(root))
    ) {
      target = "@output";
      const value = n.expression ?? n;
      if (ts.isIdentifier(value)) returned.add(value.text);
    }
    if (ts.isCallExpression(n)) {
      const member = ts.isPropertyAccessExpression(n.expression);
      const name = member ? n.expression.name.text : n.expression.getText(file);
      const obj = member ? n.expression.expression.getText(file) : "";
      if (
        name === root.name?.getText(file) ||
        name === root.parent?.name?.getText(file)
      )
        recursive = true;
      if (member && ["push", "add", "set", "unshift"].includes(name))
        grow(obj, d - (declared.get(obj) || 0));
      if (member && ["sort", "toSorted"].includes(name)) {
        sort = Math.max(sort, d + 1);
        aux = Math.max(aux, 1);
      }
      if (
        member &&
        ["filter", "map", "slice", "concat", "toSorted", "flatMap"].includes(
          name,
        )
      )
        grow(target, 1);
      const iter =
        member &&
        [
          "filter",
          "map",
          "reduce",
          "find",
          "includes",
          "forEach",
          "slice",
          "concat",
          "indexOf",
          "some",
          "every",
          "flatMap",
        ].includes(name);
      if (iter) work = Math.max(work, d + 1);
    }
    if (
      ts.isBinaryExpression(n) &&
      [ts.SyntaxKind.SlashToken, ts.SyntaxKind.PercentToken].includes(
        n.operatorToken.kind,
      ) &&
      n.right.getText(file) === "0"
    ) {
      const p = file.getLineAndCharacterOfPosition(n.right.getStart(file));
      rows.push([
        p.line + 1,
        p.character + 1,
        "DL001",
        "Zero divisor",
        "warning",
      ]);
    }
    ts.forEachChild(n, (c) =>
      visit(
        c,
        d,
        ts.isVariableDeclaration(n) || ts.isReturnStatement(n) ? target : "",
      ),
    );
  }
  if (root === file) visit(root);
  else if (root.body) visit(root.body);
  for (const [key, degree] of growth) {
    if (returned.has(key) || key === "@output")
      output = Math.max(output, degree);
    else aux = Math.max(aux, degree);
  }
}
scope(file);
if (!typed) {
  const globals = require("globals");
  const { Linter } = require("eslint");
  const messages = new Linter().verify(code, {
    languageOptions: { globals: { ...globals.browser, ...globals.node } },
    linterOptions: { noInlineConfig: true },
    rules: {
      "no-undef": 2,
      "no-unused-vars": 1,
      "no-unreachable": 2,
      "no-constant-condition": [1, { checkLoops: true }],
      "no-cond-assign": 2,
      eqeqeq: 1,
      "no-dupe-keys": 2,
      "no-self-compare": 1,
      "valid-typeof": 2,
    },
  });
  for (const m of messages)
    rows.push([
      m.line || 1,
      m.column || 1,
      m.ruleId || "syntax",
      m.message,
      m.severity === 2 ? "error" : "warning",
    ]);
} else {
  const options = {
    strict: true,
    noEmit: true,
    noResolve: true,
    noUnusedLocals: true,
    noUnusedParameters: true,
    types: [],
    skipLibCheck: true,
    allowUnreachableCode: false,
    target: ts.ScriptTarget.ES2022,
    moduleDetection: ts.ModuleDetectionKind.Force,
    lib: ["lib.es2022.d.ts", "lib.dom.d.ts"],
  };
  // Expose a virtual file system containing only the snippet and bundled standard declarations.
  const dir = path.dirname(ts.getDefaultLibFilePath(options));
  const libs = new Map(
    fs
      .readdirSync(dir)
      .filter((s) => /^lib[\w.]*\.d\.ts$/.test(s))
      .map((s) => [s, fs.readFileSync(path.join(dir, s), "utf8")]),
  );
  const read = (f) => (f === name ? code : libs.get(f));
  const host = {
    getSourceFile: (f, v) =>
      read(f) === undefined
        ? undefined
        : ts.createSourceFile(f, read(f), v, true),
    getDefaultLibFileName: () => "lib.es2022.d.ts",
    writeFile() {},
    getCurrentDirectory: () => "",
    getDirectories: () => [],
    fileExists: (f) => read(f) !== undefined,
    readFile: read,
    getCanonicalFileName: (f) => f,
    useCaseSensitiveFileNames: () => true,
    getNewLine: () => "\n",
  };
  const program = ts.createProgram([name], options, host);
  for (const m of [
    ...program.getSyntacticDiagnostics(),
    ...program.getSemanticDiagnostics(),
  ]) {
    if (m.file?.fileName !== name) continue;
    const p = m.file.getLineAndCharacterOfPosition(m.start || 0);
    rows.push([
      p.line + 1,
      p.character + 1,
      "TS" + m.code,
      ts.flattenDiagnosticMessageText(m.messageText, " "),
      [6133, 6192, 6196].includes(m.code) ? "warning" : "error",
    ]);
  }
}
console.log(
  JSON.stringify([
    rows.slice(0, 100),
    [depth, work, sort, aux, output, recursive],
  ]),
);
