import React from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Bars, Card, COLORS, Page, useLoad } from "../ui";

export default function Trends() {
  const L = useLoad<any>("/api/trends"); const t = L.data;
  const series = t ? Array.from({ length: 6 }, (_, i) => Object.fromEntries([["window", `W${i + 1}`], ...t.spikes.slice(0, 5).map((s: any) => [s.hashtag, s.series[i]])])) : [];
  return (
    <Page title="Trends" load={L}>
      {t && (<div className="space-y-3">
        <Card title="Hashtag spikes (activity per time window; sharp rise in the latest window)">
          {t.spikes.length ? (
            <div style={{ height: 240 }}>
              <ResponsiveContainer>
                <LineChart data={series}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="window" /><YAxis allowDecimals={false} /><Tooltip /><Legend />
                  {t.spikes.slice(0, 5).map((s: any, i: number) => <Line key={s.hashtag} dataKey={s.hashtag} stroke={COLORS[i]} strokeWidth={2} />)}
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : <div className="text-sm text-slate-500">No sharp rises detected</div>}
        </Card>
        <Card title="Topic groups (TF-IDF + K-Means)">
          <div className="grid gap-2 md:grid-cols-2">
            {t.clusters.length === 0 && <div className="text-sm text-slate-500">Not enough posts to group</div>}
            {t.clusters.map((c: any) => (
              <div key={c.cluster} className="rounded-lg border border-slate-200 p-3 text-sm dark:border-slate-800">
                <div className="font-semibold">{c.top_terms.join(", ")}</div>
                <div className="text-xs text-slate-500">{c.size} posts · avg sentiment {c.avg_sentiment} · avg risk {c.avg_risk}</div>
                <div className="mt-1 text-xs italic">"{c.sample}"</div>
              </div>
            ))}
          </div>
        </Card>
        <div className="grid gap-3 md:grid-cols-2">
          <Card title="Rising terms"><table className="w-full text-sm"><tbody>{t.rising.map((r: any) => <tr key={r.term}><td><b>{r.term}</b></td><td>{r.earlier} → {r.recent}</td><td>{r.growth}x</td></tr>)}</tbody></table></Card>
          <Card title="Top hashtags"><Bars rows={t.hashtags.map((h: any) => ["#" + h[0], h[1]])} /></Card>
        </div>
        <Card title="Influential accounts (views + forwards, PageRank, betweenness)">
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-slate-500"><tr><th>Account</th><th>Posts</th><th>Views</th><th>Fwd</th><th>Score</th><th>PageRank</th><th>Between.</th><th>Avg risk</th></tr></thead>
            <tbody>{t.influencers.map((i: any) => <tr key={i.author} className="border-t border-slate-100 dark:border-slate-800"><td>{i.author}</td><td>{i.posts}</td><td>{i.views}</td><td>{i.forwards}</td><td>{i.influence}</td><td>{i.pagerank}</td><td>{i.betweenness}</td><td>{i.avg_risk}</td></tr>)}</tbody>
          </table>
        </Card>
      </div>)}
    </Page>
  );
}
