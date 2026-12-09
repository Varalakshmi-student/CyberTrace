import React from "react";
import { Card, Note, Page, useLoad } from "../ui";

const pct = (x: number) => `${Math.round(x * 100)}%`;
const Metric = ({ label, value }: { label: string; value: string }) => (
  <div className="rounded-lg border border-slate-200 px-3 py-2 dark:border-slate-800"><div className="text-xl font-bold">{value}</div><div className="text-xs text-slate-500">{label}</div></div>
);

export default function Evaluation() {
  const L = useLoad<any>("/api/evaluation"); const e = L.data;
  return (
    <Page title="Accuracy check" load={L}>
      {e && (<div className="space-y-3">
        <Note>{e.note}</Note>
        <Card title={`Threat flags (risk 30 or more) · ${e.threat.n} labelled posts`}>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Metric label="precision" value={pct(e.threat.precision)} /><Metric label="recall" value={pct(e.threat.recall)} />
            <Metric label="F1" value={pct(e.threat.f1)} /><Metric label="accuracy" value={pct(e.threat.accuracy)} />
          </div>
          <p className="mt-2 text-xs text-slate-500">True positives {e.threat.tp} · false positives {e.threat.fp} · false negatives {e.threat.fn} · true negatives {e.threat.tn}</p>
          {e.threat.errors.map((x: any, i: number) => <div key={i} className="mt-1 text-xs text-red-600">{x.got} (expected {x.expected}): {x.text}</div>)}
        </Card>
        <Card title={`Sentiment · engine: ${e.sentiment.engine}`}>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Metric label="accuracy" value={pct(e.sentiment.accuracy)} /><Metric label="macro F1" value={pct(e.sentiment.macro_f1)} />
            {Object.entries(e.sentiment.per_class).slice(0, 2).map(([k, v]: any) => <Metric key={k} label={`${k} F1`} value={pct(v.f1)} />)}
          </div>
          <table className="mt-3 text-sm"><thead className="text-xs text-slate-500"><tr><th className="pr-4 text-left">actual \ predicted</th>{["positive", "neutral", "negative"].map((c) => <th key={c} className="px-3">{c}</th>)}</tr></thead>
            <tbody>{Object.entries(e.sentiment.confusion).map(([row, cols]: any) => <tr key={row}><td className="pr-4 font-medium">{row}</td>{["positive", "neutral", "negative"].map((c) => <td key={c} className={`px-3 text-center ${row === c ? "font-bold text-emerald-600" : ""}`}>{cols[c]}</td>)}</tr>)}</tbody></table>
          <p className="mt-2 text-xs text-slate-500">Install the AI models (see README) and compare: the Hugging Face models should score clearly higher than the keyword method.</p>
        </Card>
      </div>)}
    </Page>
  );
}
