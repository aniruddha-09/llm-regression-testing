import { notFound } from "next/navigation";
import { loadIndex, loadRun } from "@/lib/data";

export async function generateStaticParams() {
  const index = await loadIndex();
  if (index.runs.length === 0) {
    return [{ id: "baseline" }];
  }
  return index.runs.map((run) => ({ id: run.file.replace(".json", "") }));
}

export default async function RunPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const run = await loadRun(`${id}.json`);
  if (!run) {
    notFound();
  }
  const failing = run.cases.filter(
    (item) => item.error || item.scores.some((score) => !score.passed),
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{id}</h1>
        <p className="text-sm text-slate-500">
          {run.metadata.model} · {run.metadata.git_sha.slice(0, 12)} · pass rate{" "}
          {(run.aggregates.pass_rate * 100).toFixed(1)}%
        </p>
      </div>
      <section className="grid gap-3 md:grid-cols-4">
        {Object.entries(run.aggregates.means).map(([name, value]) => (
          <div key={name} className="card">
            <div className="text-sm text-slate-500">{name}</div>
            <div className="text-2xl font-semibold">{value.toFixed(3)}</div>
          </div>
        ))}
      </section>
      <section className="card overflow-x-auto">
        <h2 className="mb-3 text-lg font-semibold">Failing cases</h2>
        <table className="w-full text-left text-sm">
          <thead className="text-slate-500">
            <tr>
              <th className="py-2">Case</th>
              <th>Failed scorers</th>
              <th>Model output</th>
            </tr>
          </thead>
          <tbody>
            {failing.slice(0, 40).map((item) => (
              <tr key={item.case_id} className="border-t border-slate-200 align-top dark:border-line">
                <td className="py-2 font-mono text-xs">{item.case_id}</td>
                <td>{item.scores.filter((score) => !score.passed).map((score) => score.name).join(", ") || item.error}</td>
                <td className="max-w-xl whitespace-pre-wrap text-slate-600 dark:text-slate-300">
                  {item.generation.text.slice(0, 400)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
