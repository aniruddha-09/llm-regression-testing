import { loadIndex, loadRun } from "@/lib/data";

export default async function ComparePage() {
  const index = await loadIndex();
  const baselineMeta = index.runs.find((run) => run.variant === "baseline") ?? index.runs[0];
  const candidateMeta =
    index.runs.find((run) => run.variant === "worse_retriever") ?? index.runs[1] ?? baselineMeta;
  const baseline = baselineMeta ? await loadRun(baselineMeta.file) : null;
  const candidate = candidateMeta ? await loadRun(candidateMeta.file) : null;

  if (!baseline || !candidate) {
    return <p>No committed runs are available to compare.</p>;
  }

  const candidateMap = new Map(candidate.cases.map((item) => [item.case_id, item]));
  const rows = baseline.cases.slice(0, 50).map((item) => {
    const other = candidateMap.get(item.case_id);
    const baseFacts = item.scores.find((score) => score.name === "facts")?.value ?? 0;
    const candFacts = other?.scores.find((score) => score.name === "facts")?.value ?? 0;
    return {
      id: item.case_id,
      baseFacts,
      candFacts,
      delta: candFacts - baseFacts,
      output: other?.generation.text ?? "",
    };
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Per-case diff</h1>
      <p className="text-sm text-slate-500">
        Comparing {baselineMeta?.variant} with {candidateMeta?.variant} on fact coverage.
      </p>
      <section className="card overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-slate-500">
            <tr>
              <th className="py-2">Case</th>
              <th>Baseline facts</th>
              <th>Candidate facts</th>
              <th>Delta</th>
              <th>Candidate output</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t border-slate-200 align-top dark:border-line">
                <td className="py-2 font-mono text-xs">{row.id}</td>
                <td>{row.baseFacts.toFixed(2)}</td>
                <td>{row.candFacts.toFixed(2)}</td>
                <td className={row.delta < 0 ? "text-bad" : "text-good"}>{row.delta.toFixed(2)}</td>
                <td className="max-w-md whitespace-pre-wrap">{row.output.slice(0, 240)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
