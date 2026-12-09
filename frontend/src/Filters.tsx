import React, { useEffect, useState } from "react";
import { api, filters, getPlatform } from "./api";

const RANGES: [number, string][] = [[0, "All time"], [1, "Last 1 day"], [3, "Last 3 days"], [7, "Last 7 days"], [30, "Last 30 days"]];

/** Date range + channel filter. Ranges are counted back from the newest post in the dataset. */
export default function Filters({ dataset, onChange }: { dataset: string; onChange: () => void }) {
  const [list, setList] = useState<{ channel: string; n: number }[]>([]);
  const [days, setDays] = useState(filters.days);
  const [chans, setChans] = useState<string[]>(filters.channels);
  useEffect(() => { api("/api/filters").then((r) => setList(r.chats || [])).catch(() => setList([])); }, [dataset]);
  const apply = (d: number, c: string[]) => { filters.days = d; filters.channels = c; setDays(d); setChans(c); onChange(); };
  const toggle = (a: string) => apply(days, chans.includes(a) ? chans.filter((x) => x !== a) : [...chans, a]);
  const active = days > 0 || chans.length > 0;
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2 text-xs">
      <span className="text-slate-500">Filter:</span>
      <select value={days} onChange={(e) => apply(Number(e.target.value), chans)} className="rounded-xl border border-white/15 bg-black/30 px-2 py-1">
        {RANGES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
      <details className="relative">
        <summary className="cursor-pointer rounded-xl border border-white/15 bg-black/30 px-2 py-1">
          {chans.length ? `${chans.length} selected` : getPlatform() === "x" ? "All analysed searches & accounts" : "All analysed chats"}
        </summary>
        <div className="glass absolute z-20 mt-1 max-h-64 w-72 overflow-auto rounded-xl !bg-[#0a0f1e] p-2 shadow-xl">
          {list.length === 0 && <div className="text-slate-500">No data yet.</div>}
          {list.map((c) => (
            <label key={c.channel} className="flex items-center gap-2 py-0.5">
              <input type="checkbox" checked={chans.includes(c.channel)} onChange={() => toggle(c.channel)} />
              <span className="truncate">{c.channel}</span><span className="ml-auto text-slate-500">{c.n}</span>
            </label>
          ))}
        </div>
      </details>
      {active && <button onClick={() => apply(0, [])} className="rounded-lg px-2 py-1 text-neon-cyan underline">Clear filters</button>}
      {active && <span className="text-slate-500">Showing filtered results (days counted back from the newest post).</span>}
    </div>
  );
}
