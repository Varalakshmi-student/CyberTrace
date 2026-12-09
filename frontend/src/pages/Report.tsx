import React from "react";
import { api, filters, getPlatform, linkUrl } from "../api";
import { Gauge, Icon, PlatformMark } from "../brand";
import { Bars, Btn, Card, EmptyState, Kpi, Page, Pill, useLoad, when } from "../ui";

const SEV: Record<string, string> = { high: "bg-rose-400 shadow-[0_0_10px_#fb7185]", medium: "bg-amber-400 shadow-[0_0_10px_#fbbf24]", low: "bg-emerald-400 shadow-[0_0_10px_#34d399]" };
const NEXT: [string, string][] = [["Threats", "All flagged messages"], ["Network", "Who talks to whom"], ["Sentiment", "Mood over time"], ["Trends", "Hashtags & topics"], ["Audience", "Languages & activity"], ["Evidence", "Sealed on the chain"]];

export default function Report({ go }: { go: (p: string) => void }) {
  const L = useLoad<any>("/api/summary"); const d = L.data;
  if (d?.empty) return <EmptyState go={go} platform={getPlatform()} />;
  const what = filters.channels.length ? filters.channels.join(", ") : "all analyzed chats";
  const seal = async (id: string) => { try { const r = await api("/api/evidence", { post_id: id }); alert(r.status === "stored" ? "Evidence hashed and stored on the chain." : "This message is already in the evidence chain."); } catch (e: any) { alert(e.message); } };
  return (
    <Page title="Analysis report" load={L}>
      {d && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 text-sm text-slate-400">
            <PlatformMark plat={getPlatform()} size={18} /><span>Report for <b className="text-slate-100">{what}</b></span>
            <span className="mono text-xs">· {when(d.stats.first_ts)} → {when(d.stats.last_ts)}</span>
            <span className="ml-auto flex gap-2"><a href={linkUrl("/api/export/report")} target="_blank" rel="noreferrer"><Btn>Printable report</Btn></a><a href={linkUrl("/api/export/flagged.csv")}><Btn>Flagged CSV</Btn></a></span>
          </div>

          <div className="grid gap-4 lg:grid-cols-[340px_1fr]">
            <Card title="Overall risk">
              <Gauge score={d.score} level={d.level} />
              <div className="mono mt-2 flex justify-between text-[10px] text-slate-500"><span className="text-emerald-400">0–19 low</span><span className="text-amber-300">20–44 moderate</span><span className="text-orange-400">45–69 high</span><span className="text-rose-400">70+ critical</span></div>
              <p className="mt-3 text-center text-[11px] leading-snug text-slate-500">{d.how}</p>
            </Card>
            <Card title="What we found">
              <ul className="space-y-3">
                {d.findings.map((f: any, i: number) => (
                  <li key={i} className="flex gap-3">
                    <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${SEV[f.severity] || SEV.low}`} />
                    <div><div className="text-sm font-semibold">{f.title}</div>{f.detail && <div className="text-xs text-slate-400">{f.detail}</div>}</div>
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
            <Kpi value={d.stats.messages} label="messages" /><Kpi value={d.stats.accounts} label="accounts" />
            <Kpi value={d.stats.flagged} label="flagged" tone="text-amber-300" /><Kpi value={d.stats.high} label="high-risk" tone="text-rose-400" />
            <Kpi value={d.stats.avg_sentiment} label="avg mood (-1..1)" tone={d.stats.avg_sentiment < -0.1 ? "text-rose-400" : d.stats.avg_sentiment > 0.1 ? "text-emerald-300" : "text-slate-200"} /><Kpi value={d.stats.views} label="total views" />
          </div>

          {d.top_flagged.length > 0 && (
            <Card title={`Top flagged messages (${d.top_flagged.length})`}>
              <div className="space-y-3">
                {d.top_flagged.map((p: any) => (
                  <div key={p.id} className="rounded-xl border border-white/10 bg-white/[.03] p-3">
                    <div className="mb-1 flex flex-wrap items-center gap-2 text-xs"><Pill kind={p.level}>{p.level} · {p.risk}</Pill><b>{p.author}</b><span className="mono text-slate-500">{when(p.ts)}</span></div>
                    <div className="text-sm">“{p.text}”</div>
                    {p.urls.length > 0 && <div className="mono mt-1 break-all text-xs text-neon-amber">{p.urls.join("  ·  ")}</div>}
                    <div className="mt-2 flex flex-wrap items-center gap-1.5">{p.reasons.map((r: string, i: number) => <span key={i} className="rounded-full bg-rose-500/10 px-2 py-0.5 text-[11px] text-rose-300">{r}</span>)}<Btn className="ml-auto !py-0.5 !text-xs" onClick={() => seal(p.id)}><Icon name="Lock" size={12} className="mr-1 inline" />Seal as evidence</Btn></div>
                  </div>
                ))}
              </div>
            </Card>
          )}

          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Most active accounts">
              <table className="w-full text-sm"><thead className="mono text-[11px] uppercase text-slate-500"><tr><th className="text-left">Account</th><th className="text-right">Msgs</th><th className="text-right">Flagged</th><th className="text-right">Avg risk</th></tr></thead>
                <tbody>{d.accounts.map((a: any) => <tr key={a.account} className="border-t border-white/5"><td className="max-w-[12rem] truncate py-1.5">{a.account}</td><td className="mono text-right">{a.messages}</td><td className="mono text-right">{a.flagged || "–"}</td><td className="mono text-right" style={{ color: a.avg_risk >= 60 ? "#fb7185" : a.avg_risk >= 30 ? "#fbbf24" : "#94a3b8" }}>{a.avg_risk}</td></tr>)}</tbody></table>
            </Card>
            <Card title="Mood, emotions and languages">
              <div className="space-y-4">
                <Bars rows={["positive", "neutral", "negative"].map((k) => [k, d.stats.sentiment[k] || 0] as [string, number])} />
                {d.emotions.length > 0 && <Bars rows={d.emotions as [string, number][]} color="bg-gradient-to-r from-violet-500 to-pink-500" />}
                <Bars rows={Object.entries(d.languages).sort((a: any, b: any) => b[1] - a[1]).slice(0, 5) as [string, number][]} color="bg-gradient-to-r from-emerald-400 to-cyan-400" />
              </div>
            </Card>
          </div>

          {d.domains.length > 0 && <Card title="Links shared"><Bars rows={d.domains as [string, number][]} color="bg-gradient-to-r from-amber-400 to-orange-500" /></Card>}

          <Card title="Go deeper">
            <div className="grid grid-cols-2 gap-2 md:grid-cols-3 xl:grid-cols-6">
              {NEXT.map(([p, t]) => <button key={p} onClick={() => go(p)} className="rounded-xl border border-white/10 bg-white/[.03] p-3 text-left transition hover:border-neon-cyan/50"><Icon name={p} size={18} className="mb-1 text-neon-cyan" /><div className="text-sm font-semibold">{p}</div><div className="text-[11px] text-slate-500">{t}</div></button>)}
            </div>
          </Card>
        </div>
      )}
    </Page>
  );
}
