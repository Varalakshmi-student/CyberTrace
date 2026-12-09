import React, { useEffect, useState } from "react";
import { api, getPlatform, getToken, Platform, setPlatform, setToken } from "./api";
import { Icon, Logo, PlatformMark, Spinner } from "./brand";
import Filters from "./Filters";
import Login from "./Login";
import { EmptyState, Note, useLoad } from "./ui";
import Home from "./pages/Home";
import History from "./pages/History";
import Launcher from "./pages/Launcher";
import XHome from "./pages/XHome";
import XSetup from "./pages/XSetup";
import Report from "./pages/Report";
import Telegram from "./pages/Telegram";
import Overview from "./pages/Overview";
import Feed from "./pages/Feed";
import Sentiment from "./pages/Sentiment";
import Trends from "./pages/Trends";
import Audience from "./pages/Audience";
import Network from "./pages/Network";
import Threats from "./pages/Threats";
import Evidence from "./pages/Evidence";
import Evaluation from "./pages/Evaluation";
import Privacy from "./pages/Privacy";

const PAGES: Record<string, React.ComponentType<any>> = { Home, Report, Overview, Feed, Sentiment, Trends, Audience, Network, Threats, Evidence, Evaluation, Privacy, Telegram, XHome, XSetup, History };
const NAV_BASE = (setup: string): [string, string[]][] => [
  ["Start", ["Home", "History"]],
  ["Analysis", ["Report", "Overview", "Feed", "Sentiment", "Trends", "Audience", "Network", "Threats"]],
  ["Integrity", ["Evidence", "Evaluation"]],
  ["Setup", [setup, "Privacy"]],
];
const NAV: Record<Platform, [string, string[]][]> = { telegram: NAV_BASE("Telegram"), x: NAV_BASE("XSetup") };
const HOME: Record<Platform, string> = { telegram: "Home", x: "XHome" };
const TAG: Record<Platform, string> = { telegram: "Telegram live", x: "X live" };
const LABEL: Record<string, string> = { Evaluation: "Accuracy", Telegram: "Telegram setup", XSetup: "X connection", Privacy: "Privacy & security" };
const NEEDS_DATA = new Set(["Report", "Overview", "Feed", "Sentiment", "Trends", "Audience", "Network", "Threats"]);
const NO_FILTER = new Set(["Home", "History", "XHome", "XSetup", "Telegram", "Evidence", "Evaluation", "Privacy"]);

export default function App() {
  const [plat, setPlat] = useState<Platform | null>(null);   // null = show the Telegram / X chooser
  const [page, setPage] = useState("Home");
  const [version, setVersion] = useState(0);
  const [fver, setFver] = useState(0);                 // bumps when date/chat filters change
  const [needLogin, setNeedLogin] = useState(false);   // only when the backend has DASHBOARD_PASSWORD
  useEffect(() => {
    const on = () => { setToken(""); setNeedLogin(true); };
    window.addEventListener("ct-login", on);
    api("/api/auth").then((a) => { if (a.required && !getToken()) setNeedLogin(true); }).catch(() => {});
    return () => window.removeEventListener("ct-login", on);
  }, []);
  const health = useLoad<any>("/api/health?v=" + version);
  const loadingModels = health.data?.nlp?.state === "loading";
  useEffect(() => {                       // while AI models load in the background, re-check every 5 s
    if (!loadingModels) return;
    const t = window.setInterval(health.reload, 5000);
    return () => window.clearInterval(t);
  }, [loadingModels]);
  useEffect(() => { if (health.data?.nlp?.state === "ready") setVersion((v) => v + 1); }, [health.data?.nlp?.state === "ready"]);
  const h = health.data;
  const go = (p: string) => { setPage(p === "Home" ? HOME[getPlatform()] : p); window.scrollTo({ top: 0 }); };
  const pick = (p: Platform | null) => {
    if (p) { setPlatform(p); document.documentElement.dataset.platform = p; setPage(HOME[p]); setFver((v) => v + 1); }
    else delete document.documentElement.dataset.platform;
    setPlat(p); setVersion((v) => v + 1); window.scrollTo({ top: 0 });
  };
  if (needLogin) return <Login onDone={() => { setNeedLogin(false); setVersion((v) => v + 1); }} />;
  if (!plat) return <Launcher onPick={pick} />;
  const Cur = PAGES[page];
  const count = h?.counts?.[plat] ?? h?.posts ?? 0;
  const empty = h && count === 0 && NEEDS_DATA.has(page);
  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <nav className="glass z-10 flex shrink-0 gap-1 overflow-x-auto border-0 border-b border-white/10 p-3 md:sticky md:top-0 md:h-screen md:w-60 md:flex-col md:gap-0.5 md:overflow-y-auto md:border-b-0 md:border-r">
        <button onClick={() => go("Home")} className="mb-1 hidden items-center gap-3 px-2 py-2 text-left md:flex">
          <Logo size={40} />
          <div><div className="font-display text-lg font-bold leading-none tracking-tight">Cyber<span className="grad-text">Trace</span></div><div className="mono mt-1 text-[10px] uppercase tracking-[.16em] text-slate-500">{TAG[plat]}</div></div>
        </button>
        <div className="mb-1 flex items-center gap-1 rounded-xl border border-white/10 bg-black/20 p-1 text-xs">
          {(["telegram", "x"] as Platform[]).map((p) => <button key={p} onClick={() => p !== plat && pick(p)} className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg px-2 py-1.5 font-semibold transition ${plat === p ? "bg-white/15 text-white" : "text-slate-400 hover:text-slate-100"}`}><PlatformMark plat={p} size={16} />{p === "x" ? "X" : "Telegram"}</button>)}
        </div>
        <button onClick={() => pick(null)} className="mono mb-1 hidden px-3 text-left text-[10px] uppercase tracking-[.16em] text-slate-500 hover:text-slate-200 md:block">← All platforms</button>
        {NAV[plat].map(([group, items]) => (
          <div key={group} className="flex gap-1 md:mt-3 md:block">
            <div className="mono mb-1 hidden px-3 text-[10px] uppercase tracking-[.18em] text-slate-600 md:block">{group}</div>
            {items.map((p) => (
              <button key={p} onClick={() => go(p)} className={`group relative flex w-full items-center gap-2.5 whitespace-nowrap rounded-xl px-3 py-2 text-left text-sm transition ${page === p ? "bg-gradient-to-r from-neon-cyan/20 to-neon-violet/15 text-white shadow-[inset_0_0_0_1px_rgb(var(--c1)/.35)]" : "text-slate-400 hover:bg-white/5 hover:text-slate-100"}`}>
                {page === p && <span className="absolute left-0 top-2 hidden h-5 w-1 rounded-r bg-neon-cyan shadow-[0_0_10px_rgb(var(--c1))] md:block" />}
                <Icon name={p === "XHome" ? "Home" : p} size={17} className={page === p ? "text-neon-cyan" : "text-slate-500 group-hover:text-slate-300"} />{LABEL[p] || p}
              </button>
            ))}
          </div>
        ))}
        <div className="mono mt-auto hidden px-3 pt-4 text-[10px] leading-relaxed text-slate-600 md:block">Scores are indicators, not proof. Public data only.</div>
      </nav>
      <main className="min-w-0 max-w-6xl flex-1 p-4 md:p-7">
        <div className="mono mb-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-500">
          {h ? (<>
            <span className="flex items-center gap-1.5"><span className={`h-2 w-2 rounded-full ${count ? "bg-neon-mint shadow-[0_0_8px_#34d399]" : "bg-slate-600"}`} />{count ? `${count.toLocaleString()} live ${plat === "x" ? "posts" : "messages"}` : "no data yet"}</span>
            <span>NLP: {h.nlp.engine}{h.nlp.multilingual ? " + multilingual" : ""}</span><span>Chain: {h.chain.backend}</span><span>DB: {h.database}</span>
          </>) : health.err ? <span className="text-rose-400">Backend not reachable: {health.err}</span> : <span className="flex items-center gap-2"><Spinner size={14} /> Connecting…</span>}
        </div>
        {loadingModels && <Note>AI models are loading in the background (first run downloads about 1 to 2 GB). You can already analyze chats; sentiment uses the simple keyword method until the models are ready, then results update automatically.</Note>}
        {h?.nlp?.note && h.nlp.engine === "lexicon" && !loadingModels && <Note>{h.nlp.note}. Install the AI models for better sentiment, emotion and sarcasm (see README).</Note>}
        {!NO_FILTER.has(page) && !empty && <Filters key={"f" + version} dataset={h?.dataset || ""} onChange={() => setFver((v) => v + 1)} />}
        {empty ? <EmptyState go={go} platform={plat} /> : <Cur key={plat + page + version + "-" + fver} onHealth={() => setVersion((v) => v + 1)} go={go} />}
      </main>
    </div>
  );
}
