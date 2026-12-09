import React, { useEffect, useMemo, useState } from "react";
import { api, filters } from "./api";
import { Icon, Spinner } from "./brand";
import AnalyzeOverlay from "./AnalyzeOverlay";
import { Btn, Input } from "./ui";

const TABS: [string, string][] = [["all", "All"], ["channel", "Channels"], ["group", "Groups"], ["contact", "Contacts"], ["bot", "Bots"]];
const KIND_STYLE: Record<string, string> = { channel: "bg-neon-cyan/15 text-neon-cyan", group: "bg-neon-violet/20 text-slate-200", contact: "bg-emerald-500/15 text-emerald-300", bot: "bg-amber-500/15 text-amber-300" };
const STEPS = ["Reading messages from Telegram and analysing language, sentiment and emotion", "Scanning for scam links, bots, coordination and impersonation, and building the network", "Preparing your report"];

/** Every chat of the logged-in account. Press Analyze: staged real analysis, then the report opens. */
export default function MyChats({ onDone, go }: { onDone: () => void; go: (p: string) => void }) {
  const [chats, setChats] = useState<any[] | null>(null);
  const [err, setErr] = useState(""); const [q, setQ] = useState(""); const [tab, setTab] = useState("all");
  const [limit, setLimit] = useState(200);
  const [job, setJob] = useState<{ chat: any; step: number; read?: number; error?: string } | null>(null);
  const load = () => { setChats(null); setErr(""); api("/api/telegram/dialogs?all=1").then(setChats).catch((e) => { setErr(e.message); setChats([]); }); };
  useEffect(load, []);
  const shown = useMemo(() => (chats || []).filter((c) => (tab === "all" || c.kind === tab) && (c.title + " " + (c.username || "")).toLowerCase().includes(q.trim().toLowerCase())), [chats, q, tab]);
  const count = (k: string) => (chats || []).filter((c) => k === "all" || c.kind === k).length;

  const analyze = async (c: any) => {
    setJob({ chat: c, step: 0 });
    try {
      const r = await api("/api/telegram/collect", { channels: String(c.id), limit });          // step 1: read + language/sentiment/emotion analysis
      filters.days = 0; filters.channels = r.chats && r.chats.length ? r.chats : [c.title];
      setJob({ chat: c, step: 1, read: r.collected });
      await api("/api/summary");                                                                  // step 2: threat scan, bots, network, report
      setJob({ chat: c, step: 2, read: r.collected }); await new Promise((ok) => setTimeout(ok, 700));
      onDone(); go("Report"); setJob(null);
    } catch (e: any) { setJob({ chat: c, step: -1, error: e.message }); }
  };

  return (
    <>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <div className="relative"><Input placeholder="Search your chats…" value={q} onChange={(e) => setQ(e.target.value)} className="w-72 !pl-9" /><Icon name="Feed" size={15} className="pointer-events-none absolute left-3 top-2.5 text-slate-500" /></div>
        <span className="text-xs text-slate-500">messages to read</span>
        <select value={limit} onChange={(e) => setLimit(+e.target.value)} className="rounded-xl border border-white/15 bg-black/30 px-2 py-1.5 text-sm">{[50, 100, 200, 500, 1000, 5000, 0].map((n) => <option key={n} value={n}>{n || "All"}</option>)}</select>
        <Btn onClick={load}>Refresh</Btn>
      </div>
      <div className="mb-3 flex flex-wrap gap-1.5 text-xs">
        {TABS.map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={`rounded-full border px-3 py-1 transition ${tab === k ? "border-transparent bg-gradient-to-r from-neon-cyan to-neon-violet text-white" : "border-white/15 text-slate-300 hover:border-neon-cyan/60"}`}>{l} <span className="opacity-70">{count(k)}</span></button>)}
      </div>
      {chats === null && <div className="flex items-center gap-2 py-6 text-sm text-slate-400"><Spinner /> Loading your chats from Telegram…</div>}
      {err && <p className="text-sm text-rose-400">{err}</p>}
      <div className="grid max-h-[26rem] gap-2 overflow-auto pr-1 sm:grid-cols-2 xl:grid-cols-3">
        {shown.map((c) => (
          <div key={c.id} className="group flex items-center gap-3 rounded-xl border border-white/10 bg-white/[.03] p-3 transition hover:border-neon-cyan/50 hover:bg-white/[.06]">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-gradient-to-br from-neon-cyan/30 to-neon-violet/30 font-display text-base font-bold">{(c.title || "?").trim().charAt(0).toUpperCase()}</div>
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-semibold">{c.title}</div>
              <div className="flex items-center gap-1.5 text-[11px]"><span className={`rounded px-1.5 py-px ${KIND_STYLE[c.kind] || ""}`}>{c.kind}</span>{c.username && <span className="truncate text-slate-500">@{c.username}</span>}</div>
            </div>
            <Btn primary disabled={!!job} onClick={() => analyze(c)}>Analyze</Btn>
          </div>
        ))}
        {chats && chats.length > 0 && shown.length === 0 && <div className="col-span-full py-3 text-sm text-slate-500">No chat matches “{q}”.</div>}
      </div>

      <AnalyzeOverlay job={job && { title: job.chat.title, step: job.step, read: job.read, error: job.error }} steps={STEPS} onClose={() => setJob(null)} />
    </>
  );
}
