import Link from "next/link";
import { loadIndex, loadSummary } from "@/lib/data";

function pct(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

export default async function HomePage() {
  const index = await loadIndex();
  const summary = await loadSummary();
  const metrics = index.runs[0] ? Object.keys(index.runs[0].means) : [];

  return (
    <div className="space-y-8">
      <section className="grid gap-4 md:grid-cols-3">
        <div className="card">
          <div className="text-sm text-slate-500">Committed runs</div>
          <div className="mt-2 text-3xl font-semibold">{index.runs.length}</div>
        </div>
        <div className="card">
          <div className="text-sm text-slate-500">Latest pass rate</div>
          <div className="mt-2 text-3xl font-semibold">
            {index.runs[0] ? pct(index.runs[0].pass_rate) : "n/a"}
          </div>
        </div>
        <div className="card">
          <div className="text-sm text-slate-500">Gate false-positive rate</div>
          <div className="mt-2 text-3xl font-semibold">
            {typeof (summary?.false_positive as { rate?: number } | undefined)?.rate === "number"
              ? pct((summary?.false_positive as { rate: number }).rate)
              : "n/a"}
          </div>
        </div>
      </section>

      <section className="card overflow-x-auto">
        <h2 className="mb-4 text-lg font-semibold">Run history</h2>
        <table className="w-full text-left text-sm">
          <thead className="text-slate-500">
            <tr>
              <th className="py-2">Variant</th>
              <th>Model</th>
              <th>Pass rate</th>
              <th>Git</th>
              <th>Started</th>
            </tr>
          </thead>
          <tbody>
            {index.runs.map((run) => (
              <tr key={run.file} className="border-t border-slate-200 dark:border-line">
                <td className="py-2">
                  <Link className="text-accent" href={`/runs/${run.file.replace(".json", "")}/`}>
                    {run.variant}
                  </Link>
                </td>
                <td>{run.model}</td>
                <td>{pct(run.pass_rate)}</td>
                <td className="font-mono text-xs">{run.git_sha.slice(0, 8)}</td>
                <td>{run.started_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card overflow-x-auto">
        <h2 className="mb-4 text-lg font-semibold">Metric trends</h2>
        <table className="w-full text-left text-sm">
          <thead className="text-slate-500">
            <tr>
              <th className="py-2">Variant</th>
              {metrics.map((metric) => (
                <th key={metric}>{metric}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {index.runs.map((run) => (
              <tr key={run.file} className="border-t border-slate-200 dark:border-line">
                <td className="py-2">{run.variant}</td>
                {metrics.map((metric) => (
                  <td key={metric}>{(run.means[metric] ?? 0).toFixed(3)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
