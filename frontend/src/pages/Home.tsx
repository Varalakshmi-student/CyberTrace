import React from "react";
import { filters } from "../api";
import { Icon, Logo, RadarBackdrop, Spinner } from "../brand";
import MyChats from "../MyChats";
import { Btn, Card, useLoad, when } from "../ui";

const FEATURES: [string, string][] = [["Threats", "Scam & phishing links"], ["Network", "Bot & coordination networks"], ["Sentiment", "Mood & emotion in any language"], ["Evidence", "Tamper-proof blockchain evidence"]];
const STEPS = [["Connect", "Add your Telegram API keys and log in once."], ["Pick a chat", "Channels, groups, contacts, bots — all listed."], ["Analyze", "Get a risk score, findings and full details."]];

export default function Home({ onHealth, go }: { onHealth: () => void; go: (p: string) => void }) {
  const st = useLoad<any>("/api/telegram/status"); const fi = useLoad<any>("/api/filters");
  const s = st.data; const chats: any[] = fi.data?.chats || [];
  const open = (title: string) => { filters.days = 0; filters.channels = [title]; onHealth(); go("Report"); };
  return (
    <div className="space-y-5">
      <section className="glass relative overflow-hidden rounded-3xl p-7 md:p-10">
        <RadarBackdrop />
        <div className="relative max-w-2xl">
          <div className="mono mb-3 inline-flex items-center gap-2 rounded-full border border-neon-cyan/30 bg-neon-cyan/10 px-3 py-1 text-[11px] uppercase tracking-[.18em] text-neon-cyan"><span className="relative flex h-2 w-2"><span className="absolute h-2 w-2 animate-pulseRing rounded-full bg-neon-mint" /><span className="h-2 w-2 rounded-full bg-neon-mint" /></span>Live Telegram intelligence</div>
          <h1 className="font-display text-4xl font-bold leading-tight tracking-tight md:text-6xl">Spot scams, bots and <span className="grad-text animate-shimmer">coordinated attacks</span> on Telegram.</h1>
          <p className="mt-4 max-w-xl text-base text-slate-300">Pick any chat from your own account and CyberTrace analyses it live: risk score, suspicious links, fake accounts, mood in every language, and evidence sealed on a blockchain.</p>
          <div className="mt-6 flex flex-wrap gap-2">
            {FEATURES.map(([p, t]) => <button key={p} onClick={() => go(p)} className="flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-xs text-slate-200 transition hover:border-neon-cyan/60"><Icon name={p} size={14} className="text-neon-cyan" />{t}</button>)}
          </div>
        </div>
      </section>

      {!s ? <div className="flex items-center gap-2 text-slate-400"><Spinner /> {st.err ? "Error: " + st.err : "Checking Telegram…"}</div>
        : !s.installed ? <Card title="Telegram library missing"><p className="text-sm">Run <code className="mono rounded bg-black/40 px-1.5 py-0.5">python -m pip install telethon</code> in the backend environment (setup.bat does this) and restart.</p></Card>
        : !s.authorized ? (
          <Card title="Get started">
            <div className="grid gap-3 sm:grid-cols-3">
              {STEPS.map(([t, d], i) => <div key={t} className="rounded-xl border border-white/10 bg-white/[.03] p-4"><div className="font-display text-3xl font-bold text-neon-cyan/80">0{i + 1}</div><div className="mt-1 font-semibold">{t}</div><div className="text-sm text-slate-400">{d}</div></div>)}
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-3"><Btn primary onClick={() => go("Telegram")}>{s.configured ? "Log in to Telegram" : "Connect Telegram"}</Btn><span className="text-xs text-slate-500">Your keys and login stay on this computer. Only chats of your own account are read.</span></div>
            {s.error && <p className="mt-2 text-sm text-rose-400">{s.error}</p>}
          </Card>
        ) : (
          <Card title={`Signed in${s.name ? " as " + s.name : ""} · choose a chat to analyze`}>
            <MyChats onDone={onHealth} go={go} />
          </Card>
        )}

      {chats.length > 0 && (
        <Card title="Recently analyzed">
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
            {chats.map((c) => (
              <button key={c.channel} onClick={() => open(c.channel)} className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[.03] p-3 text-left transition hover:border-neon-cyan/50 hover:bg-white/[.06]">
                <Logo size={30} spin={false} /><div className="min-w-0 flex-1"><div className="truncate text-sm font-semibold">{c.channel}</div><div className="mono text-[11px] text-slate-500">{c.n} messages · {when(c.last)}</div></div><Icon name="Report" size={16} className="text-neon-cyan" />
              </button>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
