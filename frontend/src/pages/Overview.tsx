import React from "react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { linkUrl } from "../api";
import { Card, Kpi, Page, Pill, useLoad } from "../ui";

const SENT = { positive: "#059669", neutral: "#64748b", negative: "#dc2626" } as Record<string, string>;

export default function Overview() {
  const L = useLoad<any>("/api/overview"); const o = L.data;
  return (
    <Page title="Overview" load={L}>
      {o && (<>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Kpi value={o.posts} label="posts" />
          <Kpi value={o.channels} label="channels / accounts" />
          <Kpi value={(o.risk.high || 0) + (o.risk.medium || 0)} label="posts flagged" tone="text-red-600" />
          <Kpi value={o.coordinated_groups} label="coordinated groups" />
          <Kpi value={o.bot_accounts + o.impersonation} label="bot / impersonation flags" />
        </div>
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          <Card title={`Sentiment mix (average ${o.avg_sentiment})`}>
            <div style={{ height: 220 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={Object.entries(o.sentiment).map(([name, value]) => ({ name, value }))} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} label>
                    {Object.keys(o.sentiment).map((k) => <Cell key={k} fill={SENT[k]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="Top alerts">
            {o.top_alerts.length === 0 && <div className="text-sm text-slate-500">No alerts</div>}
            {o.top_alerts.map((a: any, i: number) => (
              <div key={i} className="border-b border-slate-100 py-2 last:border-0 dark:border-slate-800">
                <Pill kind={a.severity}>{a.type}</Pill> <b className="text-sm">{a.title}</b>
                <div className="text-xs text-red-600">{a.detail}</div>
              </div>
            ))}
          </Card>
        </div>
        <Card title="Export" className="mt-3">
          <div className="flex flex-wrap gap-2 text-sm">
            <a className="rounded-lg border border-slate-300 px-3 py-1.5 dark:border-slate-700" href={linkUrl("/api/export/alerts.csv")}>Alerts (CSV)</a>
            <a className="rounded-lg border border-slate-300 px-3 py-1.5 dark:border-slate-700" href={linkUrl("/api/export/flagged.csv")}>Flagged posts (CSV)</a>
            <a className="rounded-lg border border-slate-300 px-3 py-1.5 dark:border-slate-700" href={linkUrl("/api/export/evidence.csv")}>Evidence (CSV)</a>
            <a className="rounded-lg border border-blue-600 bg-blue-600 px-3 py-1.5 text-white" href={linkUrl("/api/export/report")} target="_blank" rel="noreferrer">Printable report (save as PDF)</a>
          </div>
        </Card>
        <p className="mt-3 text-xs text-slate-500">All scores are indicators for human verification, not proof about any individual.</p>
      </>)}
    </Page>
  );
}
