import React, { useState } from "react";
import { api } from "../api";
import { Btn, Card, Input, Note, useLoad } from "../ui";

/** Connect X (token), check it, schedule collection, delete X data. */
export default function XSetup({ onHealth, go }: { onHealth: () => void; go: (p: string) => void }) {
  const st = useLoad<any>("/api/x/status");
  const sc = useLoad<any>("/api/schedule");
  const nt = useLoad<any>("/api/notify");
  const [token, setToken] = useState(""); const [msg, setMsg] = useState("");
  const [sch, setSch] = useState<{ channels: string; limit: number; minutes: number } | null>(null);
  const [wipeEv, setWipeEv] = useState(false);
  const s = st.data;
  const run = async (f: () => Promise<any>, ok?: string) => { try { const r = await f(); if (ok) setMsg(ok); st.reload(); return r; } catch (e: any) { setMsg("Error: " + e.message); } };

  return (
    <div className="space-y-3">
      <h2 className="font-display text-2xl font-bold tracking-tight"><span className="grad-text">X connection</span></h2>
      <Card title="Step 1 · Get an access token (Bearer Token)">
        <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-300">
          <li>Sign in at <b>developer.x.com</b> with your X account and open the Developer Console.</li>
          <li>Create a Project and an App (any name).</li>
          <li>Open the app's <b>Keys and tokens</b> tab and generate the <b>Bearer Token</b>. Copy it.</li>
          <li>Paste it below. It is saved only on this PC (file permissions locked), or set the <code className="mono rounded bg-black/40 px-1">X_BEARER_TOKEN</code> environment variable instead.</li>
        </ol>
      </Card>
      <Card title="Step 2 · Paste and test">
        {!s ? <div className="text-slate-500">{st.err ? "Error: " + st.err : "Loading…"}</div> : (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <Input type="password" placeholder="Bearer Token" value={token} onChange={(e) => setToken(e.target.value)} className="w-96 max-w-full" />
              <Btn primary disabled={!token.trim()} onClick={() => run(async () => { await api("/api/x/config", { token }); setToken(""); }, "Token saved. Press Test connection.")}>Save</Btn>
              {s.configured && <Btn onClick={() => run(async () => { const r = await api("/api/x/verify", {}); setMsg("Token works (checked " + (r.checked || "X") + ")."); return r; })}>Test connection</Btn>}
              {s.configured && !s.from_env && <Btn onClick={() => confirm("Remove the saved X token from this computer?") && run(() => api("/api/x/forget", {}), "Token removed.")}>Remove token</Btn>}
            </div>
            <p className="mt-2 text-sm">{s.configured ? <span className="font-semibold text-emerald-500">✓ Token saved ({s.hint}){s.from_env ? " from environment" : ""}</span> : <span className="text-slate-400">No token yet.</span>}</p>
            {msg && <p className="mt-2 text-sm text-slate-300">{msg}</p>}
            {s.configured && <div className="mt-3"><Btn primary onClick={() => go("Home")}>Go and analyze</Btn></div>}
          </>
        )}
      </Card>
      <Card title="Limits">
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">
          <li>CyberTrace puts no limit on posts or history. Searches use X's full history when your X plan includes it, otherwise X only allows the last 7 days.</li>
          <li>If X rate-limits you, CyberTrace shows X's message and when to retry.</li>
        </ul>
      </Card>
      {s?.configured && sc.data && (
        <Card title="Automatic collection (scheduled)">
          <p className="mb-2 text-sm text-slate-400">Re-collect your searches on a timer while the backend runs. Use 0 posts for all.</p>
          {(() => {
            const v = sch || { channels: sc.data.channels, limit: sc.data.limit ?? 50, minutes: sc.data.minutes || 60 };
            const save = (enabled: boolean) => run(async () => { await api("/api/schedule", { enabled, ...v }); setSch(null); sc.reload(); }, enabled ? "Automatic collection is ON." : "Automatic collection is OFF.");
            return (
              <div className="space-y-2">
                <Input placeholder="@account, #hashtag, keywords (comma separated)" value={v.channels} onChange={(e) => setSch({ ...v, channels: e.target.value })} className="w-full" />
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  every <Input type="number" value={v.minutes} onChange={(e) => setSch({ ...v, minutes: Number(e.target.value) })} className="w-20" /> minutes ·
                  <Input type="number" value={v.limit} onChange={(e) => setSch({ ...v, limit: Number(e.target.value) })} className="w-20" /> posts per search
                  <Btn primary onClick={() => save(true)}>{sc.data.enabled ? "Update & keep ON" : "Turn ON"}</Btn>
                  {sc.data.enabled && <Btn onClick={() => save(false)}>Turn OFF</Btn>}
                </div>
                <div className="text-xs text-slate-500">Status: <b>{sc.data.enabled ? "ON" : "OFF"}</b>{sc.data.last_run ? ` · last run ${new Date(sc.data.last_run * 1000).toLocaleString()}` : ""}{sc.data.error && <span className="text-rose-400"> · last error: {sc.data.error}</span>}</div>
              </div>
            );
          })()}
        </Card>
      )}
      <Card title="Alert notifications">
        <p className="mb-2 text-sm text-slate-400">When an analysis finds new <b>high</b> alerts, send a summary to your own Telegram <b>Saved Messages</b> (each alert once). Telegram must be logged in on the Telegram side.</p>
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-sm"><input type="checkbox" checked={!!nt.data?.enabled} onChange={(e) => run(async () => { await api("/api/notify", { enabled: e.target.checked }); nt.reload(); })} /> Send X alerts to my Telegram Saved Messages</label>
          <Btn onClick={() => run(() => api("/api/notify/test", {}), "Test message sent. Check Saved Messages in Telegram.")}>Send test</Btn>
        </div>
      </Card>
      <Card title="Delete collected X data (privacy)">
        <p className="mb-2 text-sm text-slate-400">Removes every X post CyberTrace stored on this PC. Telegram data and your X account are not touched.</p>
        <label className="mb-2 block text-sm"><input type="checkbox" checked={wipeEv} onChange={(e) => setWipeEv(e.target.checked)} /> Also delete saved X evidence records</label>
        <Btn onClick={() => confirm("Delete all collected X data from this computer?") && run(async () => { const r = await api("/api/data/delete", { evidence: wipeEv }); setMsg(`Deleted ${r.posts_deleted} posts` + (wipeEv ? ` and ${r.evidence_deleted} evidence records.` : ".")); onHealth(); })}>Delete collected X data</Btn>
      </Card>
      <Note>Use only public data you are allowed to analyse and follow X's developer terms and India's DPDP Act, 2023.</Note>
    </div>
  );
}
