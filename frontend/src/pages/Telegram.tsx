import React, { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { Btn, Card, Input, Note, useLoad } from "../ui";

export default function Telegram({ onHealth, go }: { onHealth: () => void; go: (p: string) => void }) {
  const st = useLoad<any>("/api/telegram/status");
  const s = st.data;
  const [aid, setAid] = useState(""); const [ah, setAh] = useState("");
  const [phone, setPhone] = useState(""); const [code, setCode] = useState(""); const [pw, setPw] = useState("");
  const [chans, setChans] = useState(""); const [limit, setLimit] = useState(100);
  const [msg, setMsg] = useState(""); const [dialogs, setDialogs] = useState<any[]>([]);
  const [auto, setAuto] = useState(false);
  const [wipeEv, setWipeEv] = useState(false);
  const nt = useLoad<any>("/api/notify");
  const sc = useLoad<any>("/api/schedule");
  const [sch, setSch] = useState<{ channels: string; limit: number; minutes: number } | null>(null);
  const timer = useRef<number | null>(null);

  const run = async (f: () => Promise<any>, ok?: string) => {
    try { await f(); if (ok) setMsg(ok); st.reload(); } catch (e: any) { setMsg("Error: " + e.message); }
  };
  const collect = async (quiet = false) => {
    if (!quiet) setMsg("Collecting…");
    try {
      const r = await api("/api/telegram/collect", { channels: chans, limit });
      setMsg(`Collected ${r.collected} messages (${r.total} in the live dataset). Open Overview, Threats or Network.`);
      onHealth();
    } catch (e: any) { setMsg("Error: " + e.message); setAuto(false); }
  };
  useEffect(() => {
    if (timer.current) window.clearInterval(timer.current);
    if (auto) timer.current = window.setInterval(() => collect(true), 60000);
    return () => { if (timer.current) window.clearInterval(timer.current); };
  }, [auto, chans, limit]);

  if (!s) return <div className="text-slate-500">{st.err ? "Error: " + st.err : "Loading…"}</div>;
  if (!s.installed)
    return (
      <Card title="Live Telegram API">
        <p className="mb-2 font-semibold">Telethon is not installed.</p>
        <code className="rounded bg-slate-100 px-2 py-1 text-sm dark:bg-slate-800">python -m pip install telethon</code>
        <p className="mt-2 text-sm text-slate-500">Then restart the backend. setup.bat does this for you.</p>
      </Card>
    );
  return (
    <div className="space-y-3">
      <h2 className="text-xl font-bold">Live Telegram API</h2>
      <Card title="Step 1 · API credentials">
        <p className="mb-2 text-sm text-slate-500">Log in at <b>my.telegram.org</b> → API development tools → create an app, then copy api_id and api_hash. They are stored only on this computer.</p>
        <div className="flex flex-wrap gap-2">
          <Input placeholder="api_id (number)" value={aid} onChange={(e) => setAid(e.target.value)} className="w-40" />
          <Input placeholder="api_hash (32 characters)" value={ah} onChange={(e) => setAh(e.target.value)} className="w-80" />
          <Btn primary onClick={() => run(() => api("/api/telegram/config", { api_id: aid, api_hash: ah }), "Credentials saved.")}>Save</Btn>
          {s.configured && <span className="self-center text-sm font-semibold text-emerald-600">✓ saved</span>}
        </div>
      </Card>
      {s.configured && (
        <Card title="Step 2 · Log in to Telegram">
          {s.authorized ? (
            <div className="flex items-center gap-3"><span className="font-semibold text-emerald-600">✓ Logged in as {s.name}</span>
              <Btn onClick={() => confirm("Log out and delete the saved session?") && run(() => api("/api/telegram/logout", {}), "Logged out.")}>Log out</Btn></div>
          ) : (
            <>
              <p className="mb-2 text-sm text-slate-500">Telegram sends a code to your Telegram app. Use a phone number you own.</p>
              <div className="flex flex-wrap gap-2">
                <Input placeholder="+91XXXXXXXXXX" value={phone} onChange={(e) => setPhone(e.target.value)} className="w-44" />
                <Btn onClick={() => run(() => api("/api/telegram/send_code", { phone }), "Code sent. Check your Telegram app.")}>Send code</Btn>
                <Input placeholder="code" value={code} onChange={(e) => setCode(e.target.value)} className="w-28" />
                <Input type="password" placeholder="2-step password (if any)" value={pw} onChange={(e) => setPw(e.target.value)} className="w-56" />
                <Btn primary onClick={() => run(async () => {
                  const r = await api("/api/telegram/sign_in", { code, password: pw });
                  if (r.result === "password") throw new Error("This account has 2-step verification. Enter the password and click Log in again.");
                }, "Logged in.")}>Log in</Btn>
              </div>
              {s.error && <p className="mt-2 text-sm text-red-600">{s.error}</p>}
            </>
          )}
        </Card>
      )}
      {s.authorized && <Card title="Your chats"><p className="mb-2 text-sm text-slate-400">All your channels, groups and contacts are listed on the <b>Home</b> page. Press Analyze next to a chat there.</p><Btn primary onClick={() => go("Home")}>Open Home</Btn></Card>}
      {s.authorized && (
        <Card title="Or type channel usernames yourself (optional)">
          <p className="mb-2 text-sm text-slate-500">Public channels by username, or chats you have joined. Separate several with commas so the network and coordination analysis can compare them.</p>
          <div className="flex flex-wrap items-center gap-2">
            <Input placeholder="telegram, durov, bbcnews" value={chans} onChange={(e) => setChans(e.target.value)} className="w-80" />
            <Input type="number" min={0} value={limit} onChange={(e) => setLimit(+e.target.value)} className="w-24" title="messages per chat (0 = all)" />
            <Btn primary onClick={() => collect()}>Collect</Btn>
            <label className="text-sm text-slate-500"><input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /> auto-refresh every 60 s</label>
          </div>
          {msg && <p className="mt-2 text-sm text-slate-500">{msg}</p>}
          <div className="mt-3"><Btn onClick={() => run(async () => setDialogs(await api("/api/telegram/dialogs")))}>Show my channels &amp; groups</Btn></div>
          <ul className="mt-2 text-sm">
            {dialogs.map((d) => (
              <li key={d.id} className="border-b border-slate-100 py-1 dark:border-slate-800">
                <a href="#" className="text-blue-600" onClick={(e) => { e.preventDefault(); setChans((c) => (c ? c + ", " : "") + d.id); }}>{d.title}</a> <span className="text-xs text-slate-500">{d.kind}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {s.authorized && (
        <Card title="Alert notifications">
          <p className="mb-2 text-sm text-slate-500">When a collection finds new <b>high</b> alerts, send a summary to your own Telegram <b>Saved Messages</b>. Each alert is sent once.</p>
          <div className="flex flex-wrap items-center gap-3">
            <label className="text-sm"><input type="checkbox" checked={!!nt.data?.enabled} onChange={(e) => run(async () => { await api("/api/notify", { enabled: e.target.checked }); nt.reload(); })} /> Send alerts to my Saved Messages</label>
            <Btn onClick={() => run(() => api("/api/notify/test", {}), "Test message sent. Check Saved Messages in Telegram.")}>Send test</Btn>
          </div>
        </Card>
      )}
      {s.authorized && sc.data && (
        <Card title="Automatic collection (scheduled)">
          <p className="mb-2 text-sm text-slate-500">Collect the channels below by itself while the backend is running (no need to keep this page open). Telegram may slow your account if you collect very often.</p>
          {(() => {
            const v = sch || { channels: sc.data.channels, limit: sc.data.limit, minutes: sc.data.minutes };
            const save = (enabled: boolean) => run(async () => { await api("/api/schedule", { enabled, ...v }); setSch(null); sc.reload(); }, enabled ? "Automatic collection is ON." : "Automatic collection is OFF.");
            return (
              <div className="space-y-2">
                <Input placeholder="channels, comma separated" value={v.channels} onChange={(e) => setSch({ ...v, channels: e.target.value })} className="w-full" />
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  every <Input type="number" value={v.minutes} onChange={(e) => setSch({ ...v, minutes: Number(e.target.value) })} className="w-20" /> minutes ·
                  <Input type="number" value={v.limit} onChange={(e) => setSch({ ...v, limit: Number(e.target.value) })} className="w-20" /> messages per chat
                  <Btn primary onClick={() => save(true)}>{sc.data.enabled ? "Update & keep ON" : "Turn ON"}</Btn>
                  {sc.data.enabled && <Btn onClick={() => save(false)}>Turn OFF</Btn>}
                </div>
                <div className="text-xs text-slate-500">
                  Status: <b>{sc.data.enabled ? "ON" : "OFF"}</b>
                  {sc.data.last_run ? ` · last run ${new Date(sc.data.last_run * 1000).toLocaleString()}` : ""}
                  {sc.data.next_run ? ` · next about ${new Date(sc.data.next_run * 1000).toLocaleString()}` : ""}
                  {sc.data.error && <span className="text-red-600"> · last error: {sc.data.error}</span>}
                </div>
              </div>
            );
          })()}
        </Card>
      )}
      {!s.authorized && msg && <p className="text-sm text-slate-500">{msg}</p>}
      <Card title="Delete collected data (privacy)">
        <p className="mb-2 text-sm text-slate-500">Removes every live Telegram message CyberTrace has stored on this PC and clears the dashboard. Your Telegram account and chats are not touched. If automatic collection is ON, it will collect again, so turn it OFF first.</p>
        <label className="mb-2 block text-sm"><input type="checkbox" checked={wipeEv} onChange={(e) => setWipeEv(e.target.checked)} /> Also delete saved evidence records (they contain the post text; the blockchain keeps only anonymous hashes)</label>
        <Btn onClick={() => confirm("Delete all collected live Telegram data from this computer?" + (wipeEv ? " Saved evidence records will be deleted too." : "")) && run(async () => {
          const r = await api("/api/data/delete", { evidence: wipeEv }); setMsg(`Deleted ${r.posts_deleted} messages` + (wipeEv ? ` and ${r.evidence_deleted} evidence records.` : ".")); onHealth();
        })}>Delete collected live data</Btn>
        {msg && <p className="mt-2 text-sm text-slate-500">{msg}</p>}
      </Card>
      <Note>Use only public data you are allowed to analyse and follow Telegram's API terms and India's DPDP Act, 2023. In groups, senders appear as anonymous codes (user_xxxxxx), never names. Nothing personal is stored on the blockchain.</Note>
    </div>
  );
}
