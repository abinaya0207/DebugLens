import samples from "./samples.json";
export { samples };
export type Language = keyof typeof samples;
export const langs = Object.keys(samples) as Language[];
export const names = {
  python: "Python",
  javascript: "JavaScript",
  typescript: "TypeScript",
  java: "Java",
};
export const ext = {
  python: "py",
  javascript: "js",
  typescript: "ts",
  java: "java",
};
export type Finding = (typeof samples.python.findings)[number];
export interface Advice {
  hypotheses: {
    symptom: string;
    cause: string;
    fix: string;
    alternative: string;
    line: number | null;
  }[];
  optimization: string;
  costs?: {
    original_time: string;
    original_space: string;
    corrected_time: string;
    corrected_space: string;
  } | null;
  tests: string;
  cases: { kind: string; inputs: string; expected: string }[];
}
export interface Report {
  id: string;
  created: string;
  language: Language;
  findings: Finding[];
  notices: string[];
  engines: string[];
  complete?: boolean;
  score: number;
  deductions: Record<string, number>;
  complexity: {
    time: string;
    space: string;
    output_space?: string;
    depth: number;
    explanation: string;
    suggestion: string;
  };
  changes: string[];
  corrected: string | null;
  code: string | null;
  advice: Advice | null;
  suite?: Pick<Advice, "tests" | "cases"> & { contract: string };
}
export interface Summary extends Pick<
  Report,
  "id" | "created" | "language" | "score"
> {
  saved: boolean;
  complete?: boolean;
  total: number;
  errors: number;
  frequent: string;
}
export interface Prefs {
  theme: "dark" | "light";
  font: number;
  level: "beginner" | "technical";
}
export interface User {
  email: string;
  preferences: Prefs;
  token: string;
}
export interface Health {
  ai: boolean;
  guest_ai: boolean;
  guest_limit: number;
  user_limit: number;
}
