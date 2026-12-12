import { loader, type Monaco } from "@monaco-editor/react";
import * as monaco from "monaco-editor/editor";
import "monaco-editor/features/register.all";
import "monaco-editor/languages/definitions/python/register";
import "monaco-editor/languages/definitions/java/register";
import "monaco-editor/languages/definitions/javascript/register";
import "monaco-editor/languages/definitions/typescript/register";
import Worker from "monaco-editor/editor/editor.worker?worker";
import type { Finding } from "./types";
self.MonacoEnvironment = { getWorker: () => new Worker() };
loader.config({ monaco: monaco as Monaco });
monaco.editor.defineTheme("lens", {
  base: "vs-dark",
  inherit: true,
  rules: [
    { token: "keyword", foreground: "BF9AFF" },
    { token: "number", foreground: "FFB684" },
    { token: "string", foreground: "88DFBD" },
    { token: "identifier", foreground: "ACD8FF" },
  ],
  colors: {
    "editor.background": "#0e1019",
    "editor.lineHighlightBackground": "#181b29",
    "editorLineNumber.foreground": "#77819c",
  },
});
export type EditorInstance = monaco.editor.IStandaloneCodeEditor;
export function mark(editor: EditorInstance, findings: Finding[]) {
  const model = editor.getModel();
  if (!model) return;
  monaco.editor.setModelMarkers(
    model,
    "DebugLens",
    findings.map((f) => ({
      startLineNumber: f.line,
      endLineNumber: f.line,
      startColumn: f.column,
      endColumn:
        f.column +
        Math.max(
          1,
          model.getWordAtPosition({ lineNumber: f.line, column: f.column })
            ?.word.length || 1,
        ),
      message: f.title + " — " + f.action,
      source: f.source,
      code: f.rule,
      severity:
        f.severity === "error"
          ? monaco.MarkerSeverity.Error
          : monaco.MarkerSeverity.Warning,
    })),
  );
}
