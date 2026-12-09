import React, { useState } from "react";
import { api, filters } from "../api";
import { Icon, RadarBackdrop, Spinner, XMark } from "../brand";
import AnalyzeOverlay, { Job } from "../AnalyzeOverlay";
import { Btn, Card, Input, Note, useLoad, when } from "../ui";

const STEPS = ["Reading posts from X and analysing language, sentiment and emotion", "Scanning for scam links, bots, coordination and impersonation, and building the network", "Preparing your report"];
const EXAMPLES = ["@NASA", "#cybersecurity", "free crypto giveaway", "\"phishing\" lang:en -is:retweet"];

const kindOf = (t: string) => (/^@\w{1,15}$/.test(t.trim()) ? "Account timeline" : t.trim().startsWith("#") ? "Hashtag search" : "Keyword search");

/** X (Twitter) home: search an @account, #hashtag or keywords, press Analyze, get the report. Live data only. */
export default function XHome({ onHealth, go }: { onHealth: () => void; go: (p: string) => void }) {
  const st = useLoad<any>("/api/x/status");
  const fi = useLoad<any>("/api/filters");
  const [q, setQ] = useState(""); const [limit, setLimit] = useState(50);
  const [job, setJob] = useState<Job | null>(null);
  const s = st.data;
  const targets = q.split(/[,\n]/).map((t) => t.trim()).filter(Boolean);

  const analyze = async (text?: string) => {
    const t = (text ?? q).split(/[,\n]/).map((x) => x.trim()).filter(Boolean);
    if (!t.length) return;
    setJob({ title: t.join(", "), step: 0 });
    try {
      const r = await api("/api/x/collect", { targets: t.join(","), limit });
      filters.days = 0; filters.channels = r.chats && r.chats.length ? r.chats : [];
      setJob({ title: t.join(", "), step: 1, read: r.collected });
      await api("/api/summary");
      setJob({ title: t.join(", "), step: 2, read: r.collected }); await new Promise((ok) => setTimeout(ok, 700));
      onHealth(); go("Report"); setJob(null);
    } catch (e: any) { setJob({ title: t.join(", "), step: -1, error: e.message }); }
  };

  return (
    <div className="space-y-5">
      <section className="glass relative overflow-hidden rounded-3xl p-6 md:p-9 animate-rise">
        <RadarBackdrop />
        <div className="relative max-w-2xl">
          <div className="mono mb-3 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/5 px-3 py-1 text-[11px] uppercase tracking-[.18em] text-slate-200"><XMark size={14} /> X live</div>
          <h1 className="font-display text-4xl font-bold leading-tight tracking-tight md:text-5xl">Search X. <span className="grad-text animate-shimmer">Analyze it live.</span></h1>
          <p className="mt-3 max-w-xl text-slate-300">Type an account, a hashtag or any keywords. CyberTrace reads the public posts, scores scams, bots, coordinated pushes and impersonation, and gives you a report. Nothing is pre-loaded.</p>
        </div>
      </section>

      {!s ? <div className="flex items-center gap-2 text-slate-400"><Spinner /> {st.err ? "Error: " + st.err : "Checking X connection…"}</div>
        : !s.configured ? (
          <Card title="Connect X first">
            <p className="text-sm text-slate-300">X lets apps read posts only with an access token from your own developer account. It takes about two minutes, and the token stays on this computer.</p>
            <div className="mt-4"><Btn primary onClick={() => go("XSetup")}>Add my X access token</Btn></div>
          </Card>
        ) : (
          <Card title="Search & analyze">
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative min-w-[16rem] flex-1"><Input placeholder="@account, #hashtag or keywords (separate several with commas)" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && analyze()} className="w-full !py-2.5 !pl-9 text-base" /><Icon name="Feed" size={16} className="pointer-events-none absolute left-3 top-3.5 text-slate-500" /></div>
              <select value={limit} onChange={(e) => setLimit(+e.target.value)} className="rounded-xl border border-white/15 bg-black/30 px-2 py-2.5 text-sm" title="posts to read per search">{[10, 50, 100, 500, 1000, 5000, 0].map((n) => <option key={n} value={n}>{n ? `${n} posts` : "All posts"}</option>)}</select>
              <Btn primary disabled={!targets.length || !!job} onClick={() => analyze()}>Analyze</Btn>
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-400">
              {targets.length > 0 && <span className="rounded-full bg-white/10 px-2 py-0.5 text-slate-200">{targets.map(kindOf).join(" + ")}</span>}
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5 text-xs">
              <span className="text-slate-500">Try:</span>
              {EXAMPLES.map((e) => <button key={e} onClick={() => setQ(e)} className="mono rounded-full border border-white/15 px-2.5 py-1 text-slate-300 transition hover:border-neon-cyan/60 hover:text-white">{e}</button>)}
            </div>
            <p className="mt-3 text-xs text-slate-500">Keyword and hashtag searches look through X's full history when your X plan allows it, otherwise the last 7 days (CyberTrace tells you which). An @account reads that account's posts, newest first.</p>
          </Card>
        )}

      {fi.data?.chats?.length > 0 && (
        <Card title="Recently analyzed on X">
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
            {fi.data.chats.map((c: any) => (
              <button key={c.channel} onClick={() => { filters.days = 0; filters.channels = [c.channel]; go("Report"); }} className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[.03] p-3 text-left transition hover:border-neon-cyan/50 hover:bg-white/[.06]">
                <XMark size={26} />
                <div className="min-w-0 flex-1"><div className="truncate text-sm font-semibold">{c.channel}</div><div className="mono text-[11px] text-slate-500">{c.n} posts{c.last ? ` · ${when(c.last)}` : ""}</div></div>
              </button>
            ))}
          </div>
        </Card>
      )}
      <Note>Public posts only. Scores are indicators, not proof. Follow X's developer terms and India's DPDP Act, 2023. Nothing personal goes on the blockchain, only SHA-256 hashes.</Note>
      <AnalyzeOverlay job={job} steps={STEPS} unit="posts" onClose={() => setJob(null)} />
    </div>
  );
}
