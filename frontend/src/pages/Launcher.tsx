import React from "react";
import { Logo, RadarBackdrop, Spinner, TelegramMark, XMark } from "../brand";
import { useLoad } from "../ui";
import { linkUrl, Platform } from "../api";

const CARDS: { id: Platform; name: string; tag: string; blurb: string; points: string[]; mark: React.ReactNode; accent: string }[] = [
  { id: "telegram", name: "Telegram", tag: "Channels, groups and contacts", blurb: "Log in once, see all your chats, press Analyze on any of them.", mark: <TelegramMark size={52} />, accent: "from-sky-400/25 to-indigo-500/20 hover:border-sky-400/60",
    points: ["Every channel, group, contact and bot", "Scam links, bots, coordination", "Evidence sealed on the blockchain"] },
  { id: "x", name: "X", tag: "Accounts, hashtags and keywords", blurb: "Search any @account, #hashtag or keywords and analyze the live posts.", mark: <XMark size={52} />, accent: "from-slate-300/20 to-slate-500/15 hover:border-slate-200/60",
    points: ["Last 7 days of public posts", "Fake giveaways, bot swarms, spam", "Same report, network and evidence tools"] },
];

/** First screen: pick a platform. Each platform opens its own complete app with its own live data. */
export default function Launcher({ onPick }: { onPick: (p: Platform) => void }) {
  const h = useLoad<any>("/api/health");
  const tg = useLoad<any>("/api/telegram/status");
  const x = useLoad<any>("/api/x/status");
  const state = (id: Platform) => {
    if (id === "telegram") return !tg.data ? null : !tg.data.installed ? "Library missing" : tg.data.authorized ? `Logged in${tg.data.name ? " as " + tg.data.name : ""}` : tg.data.configured ? "Ready to log in" : "Not connected";
    return !x.data ? null : x.data.configured ? "Token saved" : "Not connected";
  };
  return (
    <div className="relative grid min-h-screen place-items-center overflow-hidden p-4 md:p-8">
      <div className="pointer-events-none absolute inset-0 opacity-60"><RadarBackdrop /></div>
      <div className="relative w-full max-w-5xl animate-rise">
        <div className="mb-8 flex flex-col items-center text-center">
          <Logo size={78} />
          <h1 className="mt-3 font-display text-4xl font-bold tracking-tight md:text-5xl">Cyber<span className="grad-text">Trace</span></h1>
          <p className="mt-2 max-w-xl text-slate-300">Live threat intelligence for social media. Choose a platform to open its workspace.</p>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          {CARDS.map((c) => {
            const st = state(c.id); const n = h.data?.counts?.[c.id];
            return (
              <button key={c.id} onClick={() => onPick(c.id)} className={`glass group relative rounded-3xl border border-white/10 bg-gradient-to-br ${c.accent} p-6 text-left transition duration-300 hover:-translate-y-1 hover:shadow-[0_20px_60px_-20px_rgba(255,255,255,.25)]`}>
                <div className="flex items-center gap-4">
                  {c.mark}
                  <div><div className="font-display text-2xl font-bold">{c.name} <span className="text-slate-400">Live</span></div><div className="text-sm text-slate-400">{c.tag}</div></div>
                </div>
                <p className="mt-4 text-sm text-slate-200">{c.blurb}</p>
                <ul className="mt-3 space-y-1 text-xs text-slate-400">{c.points.map((p) => <li key={p} className="flex gap-2"><span className="text-neon-mint">✓</span>{p}</li>)}</ul>
                <div className="mono mt-5 flex items-center justify-between border-t border-white/10 pt-3 text-[11px] text-slate-400">
                  <span className="flex items-center gap-2">{st === null ? <Spinner size={12} /> : <span className={`h-2 w-2 rounded-full ${/Logged|saved|Ready/.test(st) ? "bg-neon-mint shadow-[0_0_8px_#34d399]" : "bg-slate-600"}`} />}{st ?? "Checking…"}</span>
                  <span>{n === undefined ? "" : n ? `${n.toLocaleString()} analysed` : "no data yet"}</span>
                </div>
                <div className="mt-4 inline-flex items-center gap-2 rounded-xl bg-white/10 px-4 py-2 text-sm font-semibold transition group-hover:bg-white/20">Open {c.name} Live <span aria-hidden>→</span></div>
              </button>
            );
          })}
        </div>
        <div className="mt-5 text-center"><a href="/api/combined/report" target="_blank" rel="noreferrer" onClick={(e) => { e.preventDefault(); window.open(linkUrl("/api/combined/report"), "_blank"); }} className="rounded-xl border border-white/15 px-4 py-2 text-sm text-slate-300 transition hover:border-white/40 hover:text-white">Combined report (Telegram + X)</a></div>
        <p className="mono mt-4 text-center text-[11px] text-slate-500">Each platform keeps its own data, reports and evidence. Public data only. Scores are indicators, not proof.</p>
      </div>
    </div>
  );
}
