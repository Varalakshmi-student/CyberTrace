import React from "react";
import { createPortal } from "react-dom";
import { Icon, Logo, Spinner } from "./brand";
import { Btn } from "./ui";

export type Job = { title: string; step: number; read?: number; error?: string };

/** Full-screen "Analyzing…" progress card shared by Telegram and X. Rendered in a portal so blur/transform parents can't trap it. */
export default function AnalyzeOverlay({ job, steps, unit = "messages", onClose }: { job: Job | null; steps: string[]; unit?: string; onClose: () => void }) {
  if (!job) return null;
  return createPortal(
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="glass glow-cyan w-full max-w-md rounded-3xl bg-[#0a0f1e]/90 p-6 text-center">
        <div className="mx-auto mb-2 w-fit"><Logo size={72} /></div>
        <h3 className="font-display text-xl font-bold">{job.step === -1 ? "Analysis failed" : "Analyzing"}</h3>
        <p className="mb-4 truncate text-sm text-slate-400">{job.title}</p>
        {job.step === -1 ? (
          <>
            <p className="mb-4 rounded-lg bg-rose-500/10 p-3 text-left text-sm text-rose-300">{job.error}</p>
            <Btn onClick={onClose}>Close</Btn>
          </>
        ) : (
          <ol className="space-y-2.5 text-left text-sm">
            {steps.map((s, i) => (
              <li key={i} className={`flex items-start gap-3 ${i > job.step ? "opacity-40" : ""}`}>
                <span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center">{i < job.step ? <Icon name="Check" size={18} className="text-neon-mint" /> : i === job.step ? <Spinner size={18} /> : <span className="h-2 w-2 rounded-full bg-slate-600" />}</span>
                <span>{s}{i === 0 && job.read !== undefined ? <b className="mono ml-1 text-neon-mint">· {job.read} {unit}</b> : ""}</span>
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>, document.body);
}
