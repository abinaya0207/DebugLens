import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import type { Report } from "./types";
import { api } from "./api";
import { useApp } from "./state";

export default function ContractTests({ report: r }: { report: Report }) {
  const { draft, setDraft, user } = useApp();
  const [name, setName] = useState(
    draft.original?.match(
      /\b(?:def|function|double|int)\s+([a-zA-Z_]\w*)\s*\(/,
    )?.[1] || "",
  );
  const [operation, setOperation] = useState("mean");
  const run = useMutation({
    mutationFn: () =>
      api<NonNullable<Report["suite"]>>("tests", user?.token, {
        language: r.language,
        function: name,
        operation,
      }),
    onSuccess: (suite) =>
      setDraft((d) =>
        d.report?.id === r.id ? { ...d, report: { ...r, suite } } : d,
      ),
  });
  return (
    <div className="panel stack">
      <h3>Generate from a contract</h3>
      <p>
        Without Gemini, choose the intended behavior for a function taking one
        numeric list. The generator assumes{" "}
        {r.language === "java"
          ? "a static Solution method taking double[]"
          : "an exported function in the solution module"}
        . It expects an exception for missing, empty or nonfinite input.
      </p>
      <label>
        Function name
        <input
          value={name}
          maxLength={64}
          onChange={(e) => setName(e.target.value)}
        />
      </label>
      <label>
        Expected operation
        <select
          value={operation}
          onChange={(e) => setOperation(e.target.value)}
        >
          <option>mean</option>
          <option>sum</option>
          <option>maximum</option>
        </select>
      </label>
      <button
        className="primary"
        disabled={run.isPending || !/^[A-Za-z_]\w*$/.test(name)}
        onClick={() => run.mutate()}
      >
        Generate six cases
      </button>
      {run.error && (
        <p role="alert" className="error">
          {run.error.message}
        </p>
      )}
      <small>
        Only the name, language and operation go to the API. These tests stay in
        the current report and its exports.
      </small>
    </div>
  );
}
