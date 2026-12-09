import React, { useState } from "react";
import { api, filters, getPlatform } from "../api";
import { PlatformMark } from "../brand";
import { Btn, Card, Kpi, Note, useLoad, when } from "../ui";

/** Every past analysis of this platform that is still stored, with overall totals. Open, or remove one. */
export default function History({ go, onHealth }: { go: (p: string) => void; onHealth: () => void }) {
  const fi = useLoad<any>("/api/filters");
  const [msg, setMsg] = useState("");
  const plat = getPlatform();
  if (!fi.data) return <div className="text-slate-500">{fi.err ? "Error: " + fi.err : "Loading…"}</div>;
  const chats: any[] = fi.data.chats || []; const total = chats.reduce((a, c) => a + c.n, 0);
  const open = (c: string) => { filters.days = 0; filters.channels = [c]; go("Report"); };
  const openAll = () => { filters.days = 0; filters.channels = []; go("Report"); };
  const remove = async (c: string) => {
    if (!confirm(`Remove the stored data of "${c}" from this computer?`)) return;
    try { const r = await api("/api/data/delete_chat", { channel: c }); setMsg(`Removed ${r.deleted} items of ${c}.`); fi.reload(); onHealth(); } catch (e: any) { setMsg("Error: " + e.message); }
  };
  return (
    <div className="space-y-3">
      <h2 className="font-display text-2xl font-bold tracking-tight"><span className="grad-text">History</span></h2>
      <div className="grid gap-3 sm:grid-cols-3">
        <Kpi value={chats.length} label={plat === "x" ? "SEARCHES & ACCOUNTS" : "CHATS ANALYSED"} />
        <Kpi value={total} label={plat === "x" ? "POSTS STORED" : "MESSAGES STORED"} />
        <Kpi value={fi.data.first_ts ? new Date(fi.data.first_ts * 1000).toLocaleDateString() : "–"} label="OLDEST RECORD" />
      </div>
      <Card title="All past analyses">
        {chats.length === 0 ? <p className="text-sm text-slate-400">Nothing stored yet. Analyze something from Home and it will be listed here.</p> : (
          <>
            <div className="mb-3"><Btn primary onClick={openAll}>Open report for everything</Btn></div>
            <div className="divide-y divide-white/10">
              {chats.map((c) => (
                <div key={c.channel} className="flex items-center gap-3 py-2.5">
                  <PlatformMark plat={plat} size={26} />
                  <div className="min-w-0 flex-1"><div className="truncate text-sm font-semibold">{c.channel}</div><div className="mono text-[11px] text-slate-500">{c.n} {plat === "x" ? "posts" : "messages"}{c.last ? ` · latest ${when(c.last)}` : ""}</div></div>
                  <Btn onClick={() => open(c.channel)}>Open report</Btn><Btn onClick={() => remove(c.channel)}>Remove</Btn>
                </div>
              ))}
            </div>
          </>
        )}
        {msg && <p className="mt-2 text-sm text-slate-400">{msg}</p>}
      </Card>
      <Note>Everything stays on this computer until you remove it. You can also set automatic deletion on the Privacy page.</Note>
    </div>
  );
}
