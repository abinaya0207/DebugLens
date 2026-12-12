import { PieChart, Pie } from "recharts";
import { Bug, ShieldAlert, Gauge, CircleCheck, Layers } from "lucide-react";
import type { Finding, Report } from "./types";

export function distribution(
  items: Finding[],
  key: "category" | "severity" | "rule",
) {
  const counts = new Map<string, number>();
  for (const i of items) counts.set(i[key], 1 + (counts.get(i[key]) || 0));
  return Array.from(counts, ([name, count]) => ({ name, count })).sort(
    (a, b) => b.count - a.count || a.name.localeCompare(b.name),
  );
}

const colors = ["#9684fa", "#55bddd", "#f5b767", "#df87c5", "#59c5a0"];
export default function Insights({ report: r }: { report: Report }) {
  const n = r.findings.length;
  const categories = distribution(r.findings, "category").map((item, i) => ({
    ...item,
    fill: colors[i % colors.length],
  }));
  const severity = distribution(r.findings, "severity");
  const rules = distribution(r.findings, "rule");
  const cards = [
    { title: "Findings", amount: n, icon: Bug },
    {
      title: "Security",
      amount: r.findings.filter((f) => f.category === "Security").length,
      icon: ShieldAlert,
    },
    {
      title: r.complete === false ? "Partial score" : "Quality",
      amount: r.score + "/100",
      icon: Gauge,
    },
    { title: "Rules hit", amount: rules.length, icon: Layers },
  ];
  return (
    <>
      <div className="metrics">
        {cards.map(({ title, amount, icon: Icon }) => (
          <section key={title}>
            <small>
              <Icon />
              {title}
            </small>
            <b>{amount}</b>
          </section>
        ))}
      </div>
      {!n ? (
        <section className="panel stack">
          <CircleCheck />
          <h3>No findings to chart</h3>
          <p>
            The completed checks found no matching issues. Review important
            inputs separately.
          </p>
        </section>
      ) : (
        <>
          <section className="panel stack">
            <h3>By category</h3>
            <div className="categoryChart">
              <div className="chartRing" aria-hidden="true">
                <PieChart accessibilityLayer={false} width={122} height={122}>
                  <Pie
                    data={categories}
                    dataKey="count"
                    outerRadius={58}
                    innerRadius={45}
                    stroke="none"
                    paddingAngle={categories.length > 1 ? 3 : 0}
                    isAnimationActive={false}
                  />
                </PieChart>
                <strong>{n}</strong>
              </div>
              <ul className="grow">
                {categories.map((c) => (
                  <li key={c.name} className="row">
                    <i style={{ background: c.fill }} />
                    {c.name}
                    <strong className="ml-auto">{c.count}</strong>
                  </li>
                ))}
              </ul>
            </div>
          </section>
          <section className="panel stack">
            <h3>Severity</h3>
            <div className="severityBar" aria-hidden="true">
              {severity.map((s) => (
                <i key={s.name} className={s.name} style={{ flex: s.count }} />
              ))}
            </div>
            <div className="row flex-wrap">
              {severity.map((s) => (
                <span key={s.name} className={"capitalize " + s.name}>
                  {s.name} · {s.count} ({Math.round((s.count * 100) / n)}%)
                </span>
              ))}
            </div>
          </section>
          <section className="panel stack">
            <h3>Most frequent rules</h3>
            {rules.slice(0, 8).map((s) => (
              <div className="ruleLine" key={s.name}>
                <div className="row spread">
                  <code>{s.name}</code>
                  <strong>{s.count}</strong>
                </div>
                <div>
                  <i
                    style={{ width: (s.count / rules[0].count) * 100 + "%" }}
                  />
                </div>
              </div>
            ))}
            <small>
              Showing {Math.min(8, rules.length)} of {rules.length} rules. Bar
              lengths are relative to the most frequent rule.
            </small>
          </section>
        </>
      )}
    </>
  );
}
