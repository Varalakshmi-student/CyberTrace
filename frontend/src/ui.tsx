import React, { useEffect, useState } from "react";
import { api } from "./api";
import { Logo, Spinner, useCountUp } from "./brand";

export function useLoad<T = any>(url: string) {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState("");
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let on = true;
    setErr("");
    api<T>(url).then((d) => on && setData(d)).catch((e) => on && setErr(e.message));
    return () => { on = false; };
  }, [url, tick]);
  return { data, err, reload: () => setTick((t) => t + 1) };
}

export const Card = ({ title, children, className = "" }: { title?: string; children: React.ReactNode; className?: string }) => (
  <section className={`glass animate-rise rounded-2xl p-4 shadow-lg shadow-black/20 ${className}`}>
    {title && <h3 className="mb-3 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[.14em] text-slate-400"><span className="h-1.5 w-1.5 rounded-full bg-neon-cyan shadow-[0_0_8px_#22d3ee]" />{title}</h3>}
    {children}
  </section>
);

export const Kpi = ({ value, label, tone = "" }: { value: React.ReactNode; label: string; tone?: string }) => {
  const num = typeof value === "number" && Number.isInteger(value) ? value : null; const n = useCountUp(num ?? 0, 700);
  return (
    <Card><div className={`font-display text-3xl font-bold tabular-nums ${tone || "text-white"}`}>{num !== null ? n.toLocaleString() : value}</div><div className="mono mt-0.5 text-[11px] uppercase tracking-wider text-slate-500">{label}</div></Card>
  );
};

const PILL: Record<string, string> = {
  positive: "bg-emerald-500/90", low: "bg-emerald-500/90", neutral: "bg-slate-500/80", negative: "bg-rose-500/90", high: "bg-rose-500/90", critical: "bg-rose-600", moderate: "bg-amber-500/90", medium: "bg-amber-500/90",
};
export const Pill = ({ kind, children }: { kind: string; children: React.ReactNode }) => (
  <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium text-white ${PILL[kind] || "bg-slate-500/80"}`}>{children}</span>
);

export const Note = ({ children }: { children: React.ReactNode }) => (
  <div className="glass mb-4 rounded-xl border-l-4 !border-l-neon-cyan px-3 py-2 text-sm text-slate-300">{children}</div>
);

export const Bars = ({ rows, color = "bg-blue-600" }: { rows: [string, number][]; color?: string }) => {
  const max = Math.max(1, ...rows.map((r) => r[1]));
  if (!rows.length) return <div className="text-sm text-slate-500">No data</div>;
  return (
    <div className="space-y-1.5">
      {rows.map(([k, v]) => (
        <div key={k} className="flex items-center gap-2 text-xs">
          <span className="w-32 shrink-0 truncate text-slate-400" title={k}>{k}</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-white/5"><div className={`h-full rounded-full ${color === "bg-blue-600" ? "bg-gradient-to-r from-neon-cyan to-neon-violet" : color}`} style={{ width: `${Math.max(3, (v / max) * 100)}%`, transition: "width .8s ease" }} /></div>
          <b className="mono w-10 text-right">{v}</b>
        </div>
      ))}
    </div>
  );
};

export const Page = ({ title, load, children }: { title: string; load: { err: string; data: any }; children: React.ReactNode }) => (
  <div className="space-y-3">
    <h2 className="font-display text-2xl font-bold tracking-tight"><span className="grad-text">{title}</span></h2>
    {load.err ? <Note>Error: {load.err}</Note> : !load.data ? <div className="flex items-center gap-2 text-slate-500"><Spinner /> Loading…</div> : children}
  </div>
);

export const Btn = ({ primary, ...p }: React.ButtonHTMLAttributes<HTMLButtonElement> & { primary?: boolean }) => (
  <button {...p} className={`rounded-xl border px-3.5 py-1.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${primary ? "border-transparent bg-gradient-to-r from-neon-cyan to-neon-violet text-white shadow-[0_6px_24px_-6px_rgb(var(--c1)/.6)] hover:brightness-110" : "border-white/15 bg-white/5 text-slate-200 hover:border-neon-cyan/60 hover:bg-white/10"} ${p.className || ""}`} />
);

export const Input = (p: React.InputHTMLAttributes<HTMLInputElement>) => (
  <input {...p} className={`rounded-xl border border-white/15 bg-black/25 px-3 py-1.5 text-sm ${p.className || ""}`} />
);

/** Shown instead of data pages while nothing has been analysed yet. */
export const EmptyState = ({ go, platform = "telegram" }: { go: (p: string) => void; platform?: string }) => (
  <div className="glass mx-auto mt-10 max-w-xl rounded-3xl p-8 text-center animate-rise">
    <div className="mx-auto mb-3 w-fit"><Logo size={64} /></div>
    <h2 className="font-display text-2xl font-bold">Nothing analysed yet</h2>
    <p className="mx-auto mt-2 max-w-md text-sm text-slate-400">{platform === "x" ? <>Nothing from X yet. Add your X access token, type an <b className="text-slate-200">@account</b>, <b className="text-slate-200">#hashtag</b> or keywords, and press <b className="text-slate-200">Analyze</b>. The results appear here.</> : <>Nothing from Telegram yet. Connect your account, pick a channel, group or contact, and press <b className="text-slate-200">Analyze</b>. The results appear here.</>}</p>
    <Btn primary className="mt-5" onClick={() => go("Home")}>{platform === "x" ? "Search X and analyze" : "Pick a chat to analyze"}</Btn>
  </div>
);

export const when = (t: number) => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
export const COLORS = ["#22d3ee", "#34d399", "#fbbf24", "#a78bfa", "#f472b6", "#38bdf8", "#a3e635", "#fb7185"];
