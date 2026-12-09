import React, { useEffect, useRef, useState } from "react";

/** Animated radar-shield logo. */
export const Logo = ({ size = 36, spin = true }: { size?: number; spin?: boolean }) => (
  <svg width={size} height={size} viewBox="0 0 64 64" fill="none" aria-label="CyberTrace">
    <defs>
      <linearGradient id="ctg" x1="8" y1="4" x2="56" y2="60"><stop style={{ stopColor: "rgb(var(--c1))" }} /><stop offset=".55" style={{ stopColor: "rgb(var(--c2))" }} /><stop offset="1" stopColor="#34d399" /></linearGradient>
      <linearGradient id="cts" x1="32" y1="32" x2="58" y2="14"><stop style={{ stopColor: "rgb(var(--c1))" }} stopOpacity=".9" /><stop offset="1" style={{ stopColor: "rgb(var(--c1))" }} stopOpacity="0" /></linearGradient>
      <clipPath id="ctc"><path d="M32 4l24 8v18c0 15-10 25-24 30C18 55 8 45 8 30V12z" /></clipPath>
    </defs>
    <path d="M32 4l24 8v18c0 15-10 25-24 30C18 55 8 45 8 30V12z" fill="#0a0f1e" stroke="url(#ctg)" strokeWidth="2.5" />
    <g clipPath="url(#ctc)">
      <g className="text-neon-cyan" stroke="currentColor"><circle cx="32" cy="32" r="9" strokeOpacity=".35" /><circle cx="32" cy="32" r="18" strokeOpacity=".2" /><circle cx="32" cy="32" r="27" strokeOpacity=".12" /></g>
      <g className={spin ? "animate-sweep" : ""} style={{ transformOrigin: "32px 32px" }}><path d="M32 32L60 14A33 33 0 0 1 64 32z" fill="url(#cts)" /></g>
    </g>
    <path d="M23 33l6 6 12-13" stroke="url(#ctg)" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const ICONS: Record<string, string> = {
  Home: "M3 11l9-8 9 8M5 10v10h14V10",
  Report: "M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7",
  Overview: "M4 13h6V4H4zM14 20h6V4h-6zM4 20h6v-3H4z",
  Feed: "M4 6h16M4 12h16M4 18h10",
  Sentiment: "M12 21a9 9 0 100-18 9 9 0 000 18zM8 14s1.5 2.5 4 2.5S16 14 16 14M9 9.5h.01M15 9.5h.01",
  Trends: "M3 17l6-6 4 4 8-8M15 7h6v6",
  Audience: "M16 20v-1a4 4 0 00-4-4H7a4 4 0 00-4 4v1M9.5 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM21 20v-1a4 4 0 00-3-3.9M16 4.1a3.5 3.5 0 010 6.8",
  Network: "M12 5a2 2 0 100-4 2 2 0 000 4zM5 21a2 2 0 100-4 2 2 0 000 4zM19 21a2 2 0 100-4 2 2 0 000 4zM12 5v6M12 11l-6 6M12 11l6 6",
  Threats: "M12 3l9 16H3zM12 10v4M12 17h.01",
  Evidence: "M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5zM9 12l2 2 4-4",
  Evaluation: "M12 21a9 9 0 100-18 9 9 0 000 18zM12 16a4 4 0 100-8 4 4 0 000 8zM12 12h.01",
  History: "M3 12a9 9 0 109-9 9 9 0 00-6.4 2.6L3 8M3 3v5h5M12 7v5l3 2",
  XSetup: "M12 15a3 3 0 100-6 3 3 0 000 6zM19.4 15a1.7 1.7 0 00.3 1.8l.1.1a2 2 0 01-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.8-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 01-4 0v-.1a1.7 1.7 0 00-1.1-1.5 1.7 1.7 0 00-1.8.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.8 1.7 1.7 0 00-1.5-1H3a2 2 0 010-4h.1a1.7 1.7 0 001.5-1.1 1.7 1.7 0 00-.3-1.8l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.8.3H9a1.7 1.7 0 001-1.5V3a2 2 0 014 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.8-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.8V9a1.7 1.7 0 001.5 1H21a2 2 0 010 4h-.1a1.7 1.7 0 00-1.5 1z",
  Telegram: "M21 3L3 10.5l6 2.5 2 6 3-4 5 3.5zM9 13L21 3",
  Privacy: "M6 11h12v10H6zM8 11V8a4 4 0 018 0v3",
  Check: "M5 12l5 5 9-10", Alert: "M12 8v5M12 17h.01", Lock: "M6 11h12v10H6zM8 11V8a4 4 0 018 0v3", Spark: "M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18",
};
export const Icon = ({ name, size = 18, className = "" }: { name: string; size?: number; className?: string }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true"><path d={ICONS[name] || ICONS.Spark} /></svg>
);

export const Spinner = ({ size = 18 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" className="animate-spin text-neon-cyan" fill="none"><circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity=".2" strokeWidth="3" /><path d="M21 12a9 9 0 00-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" /></svg>
);

/** Counts up to a number when it first appears. */
export function useCountUp(target: number, ms = 800) {
  const [v, setV] = useState(0); const raf = useRef(0);
  useEffect(() => {
    const t0 = performance.now(); const from = 0;
    const step = (t: number) => { const k = Math.min(1, (t - t0) / ms); setV(Math.round(from + (target - from) * (1 - Math.pow(1 - k, 3)))); if (k < 1) raf.current = requestAnimationFrame(step); };
    raf.current = requestAnimationFrame(step); return () => cancelAnimationFrame(raf.current);
  }, [target, ms]);
  return v;
}

export const LEVEL_STYLE: Record<string, { color: string; label: string }> = {
  low: { color: "#34d399", label: "LOW RISK" }, moderate: { color: "#fbbf24", label: "MODERATE RISK" }, high: { color: "#fb923c", label: "HIGH RISK" }, critical: { color: "#fb7185", label: "CRITICAL RISK" },
};

/** Risk gauge: 270-degree arc that fills to the score. */
export function Gauge({ score, level }: { score: number; level: string }) {
  const R = 78, C = 2 * Math.PI * R, ARC = C * 0.75; const [on, setOn] = useState(false); const n = useCountUp(score, 1100);
  useEffect(() => { const t = setTimeout(() => setOn(true), 60); return () => clearTimeout(t); }, []);
  const st = LEVEL_STYLE[level] || LEVEL_STYLE.low; const fill = ARC * (on ? Math.min(100, score) / 100 : 0);
  return (
    <div className="relative mx-auto h-56 w-56">
      <svg viewBox="0 0 200 200" className="h-full w-full -rotate-[225deg]" style={{ filter: `drop-shadow(0 0 14px ${st.color}66)` }}>
        <circle cx="100" cy="100" r={R} fill="none" stroke="rgba(148,163,184,.15)" strokeWidth="14" strokeLinecap="round" strokeDasharray={`${ARC} ${C}`} />
        <circle cx="100" cy="100" r={R} fill="none" stroke={st.color} strokeWidth="14" strokeLinecap="round" strokeDasharray={`${fill} ${C}`} style={{ transition: "stroke-dasharray 1.1s cubic-bezier(.2,.8,.2,1)" }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <div className="font-display text-6xl font-bold tabular-nums" style={{ color: st.color }}>{n}</div>
        <div className="mono -mt-1 text-[11px] tracking-[.2em]" style={{ color: st.color }}>{st.label}</div>
        <div className="mt-1 text-[10px] text-slate-500">out of 100</div>
      </div>
    </div>
  );
}

/** Big decorative radar used on the welcome screen (conic-gradient sweep, like a real radar). */
export const RadarBackdrop = () => (
  <div className="pointer-events-none absolute -right-16 -top-20 h-[460px] w-[460px] opacity-50 md:right-6 md:opacity-90" aria-hidden="true">
    <svg viewBox="0 0 400 400" className="absolute inset-0 h-full w-full text-neon-cyan" fill="none">
      {[40, 90, 140, 190].map((r) => <circle key={r} cx="200" cy="200" r={r} stroke="currentColor" strokeOpacity={0.3 - r / 1000} />)}
      <path d="M200 6V394M6 200H394" stroke="currentColor" strokeOpacity=".12" />
      {[[290, 120], [140, 290], [260, 270], [110, 150]].map(([x, y], i) => (<g key={i}><circle cx={x} cy={y} r="4" fill={i === 0 ? "#fb7185" : "#34d399"} /><circle cx={x} cy={y} r="4" fill="none" stroke={i === 0 ? "#fb7185" : "#34d399"} className="animate-pulseRing" style={{ transformOrigin: `${x}px ${y}px`, animationDelay: `${i * 0.6}s` }} /></g>))}
    </svg>
    <div className="absolute inset-[5px] animate-sweep rounded-full" style={{ background: "conic-gradient(from 0deg, rgb(var(--c1) / 0) 0deg, rgb(var(--c1) / 0) 270deg, rgb(var(--c1) / .38) 360deg)" }} />
  </div>
);

/** Simple generic marks used to tell the platforms apart (not the official logos). */
export const TelegramMark = ({ size = 28, className = "" }: { size?: number; className?: string }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none" className={className} aria-label="Telegram"><circle cx="16" cy="16" r="15" fill="#2AABEE" /><path d="M7 15.6l16.4-6.3c.8-.3 1.5.2 1.2 1.4l-2.8 13.2c-.2.9-.8 1.1-1.5.7l-4.2-3.1-2 2c-.2.2-.4.4-.9.4l.3-4.3 7.8-7c.3-.3-.1-.5-.5-.2L10.3 18l-4.2-1.3c-.9-.3-.9-.9.2-1.3z" fill="#fff" /></svg>
);
export const XMark = ({ size = 28, className = "" }: { size?: number; className?: string }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none" className={className} aria-label="X"><circle cx="16" cy="16" r="15" fill="#0b0f19" stroke="#e2e8f0" strokeWidth="1.5" /><path d="M10 9.5l12 13M22 9.5l-12 13" stroke="#f8fafc" strokeWidth="2.6" strokeLinecap="round" /></svg>
);
export const PlatformMark = ({ plat, size = 28 }: { plat: string; size?: number }) => (plat === "x" ? <XMark size={size} /> : <TelegramMark size={size} />);
