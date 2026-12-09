import React, { useState } from "react";
import { Card, Input, Page, Pill, useLoad, when } from "../ui";

export function PostRow({ p, children }: { p: any; children?: React.ReactNode }) {
  return (
    <div className="border-b border-slate-100 py-2 last:border-0 dark:border-slate-800">
      <div className="text-sm"><b>{p.author}</b> <span className="text-xs text-slate-500">{when(p.ts)} · {p.views} views · {p.lang}</span>{" "}
        <Pill kind={p.sentiment_label}>{p.sentiment_label}</Pill> <Pill kind={p.risk_level}>risk {p.risk}</Pill>
        {p.sarcasm >= 0.5 && <> <Pill kind="medium">sarcasm?</Pill></>}</div>
      <div className="text-sm">{p.text}</div>
      {p.reasons?.length > 0 && <div className="text-xs text-red-600">⚠ {p.reasons.join(" · ")}</div>}
      {children}
    </div>
  );
}

export default function Feed() {
  const [q, setQ] = useState(""); const [label, setLabel] = useState("");
  const L = useLoad<any[]>(`/api/posts?q=${encodeURIComponent(q)}&label=${label}`);
  return (
    <Page title="Feed" load={{ err: L.err, data: L.data || [] }}>
      <div className="mb-3 flex gap-2">
        <Input placeholder="search text or channel" value={q} onChange={(e) => setQ(e.target.value)} className="w-72" />
        <select value={label} onChange={(e) => setLabel(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-2 text-sm dark:border-slate-700 dark:bg-slate-900">
          {["", "positive", "neutral", "negative", "high", "medium"].map((x) => <option key={x} value={x}>{x || "All"}</option>)}
        </select>
      </div>
      <Card>{(L.data || []).map((p) => <PostRow key={p.id} p={p} />)}{L.data?.length === 0 && "No posts"}</Card>
    </Page>
  );
}
