import React from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Bars, Card, Page, useLoad } from "../ui";

export default function Sentiment() {
  const L = useLoad<any>("/api/sentiment"); const s = L.data;
  return (
    <Page title="Sentiment, emotions & sarcasm" load={L}>
      {s && (<div className="space-y-3">
        <Card title="Daily sentiment">
          <div style={{ height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={s.daily}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="day" /><YAxis allowDecimals={false} /><Tooltip /><Legend />
                <Bar dataKey="positive" stackId="a" fill="#34d399" /><Bar dataKey="neutral" stackId="a" fill="#64748b" /><Bar dataKey="negative" stackId="a" fill="#fb7185" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <div className="grid gap-3 md:grid-cols-2">
          <Card title="Emotions detected (posts)"><Bars rows={Object.entries(s.emotions).sort((a: any, b: any) => b[1] - a[1]) as any} color="bg-violet-600" /></Card>
          <Card title="Possible sarcasm (check manually)">
            {s.sarcastic.length === 0 && <div className="text-sm text-slate-500">None found</div>}
            {s.sarcastic.map((p: any) => <div key={p.id} className="border-b border-slate-100 py-1 text-sm last:border-0 dark:border-slate-800"><b>{p.author}</b> <span className="text-xs text-slate-500">{Math.round(p.sarcasm * 100)}%</span><div>{p.text}</div></div>)}
          </Card>
        </div>
      </div>)}
    </Page>
  );
}
