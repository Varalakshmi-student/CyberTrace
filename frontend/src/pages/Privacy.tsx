import React, { useEffect, useState } from "react";
import { api } from "../api";
import { Btn, Card, Input, Note, Page, useLoad, when } from "../ui";

const Row = ({ ok, label, hint }: { ok: boolean; label: string; hint: string }) => (
  <li className="flex items-start gap-2 py-1 text-sm">
    <span className={`mt-0.5 inline-block h-2.5 w-2.5 rounded-full ${ok ? "bg-emerald-500" : "bg-amber-500"}`} />
    <span><b>{label}</b> <span className="text-slate-500">{hint}</span></span>
  </li>
);

export default function Privacy({ onHealth }: { onHealth?: () => void }) {
  const P = useLoad<any>("/api/privacy"); const A = useLoad<any[]>("/api/activity");
  const [days, setDays] = useState(0); const [hide, setHide] = useState(false); const [msg, setMsg] = useState("");
  useEffect(() => { if (P.data) { setDays(P.data.retention_days); setHide(P.data.hide_text); } }, [P.data]);
  const save = async () => {
    try { await api("/api/privacy", { retention_days: days, hide_text: hide }); setMsg("Saved."); P.reload(); A.reload(); onHealth && onHealth(); }
    catch (e: any) { setMsg("Error: " + e.message); }
  };
  const clear = async () => { await api("/api/activity/clear", {}); A.reload(); };
  const p = P.data; const ses = p?.session || {};
  return (
    <Page title="Privacy & security" load={P}>
      {p && (
        <>
          <Card title="Protection status">
            <ul>
              <Row ok={p.local_only} label="Local-only access" hint={p.local_only ? "Only this computer can open CyberTrace." : "ALLOW_REMOTE is ON: other computers on your network can connect. Turn it off in backend/.env unless you need it."} />
              <Row ok={p.password_set} label="Dashboard password" hint={p.password_set ? "Login required." : "Not set (fine on your own PC). Add DASHBOARD_PASSWORD in backend/.env to enable."} />
              <Row ok={ses.passphrase_set && ses.encrypted_file && !ses.plain_file} label="Encrypted Telegram login"
                hint={ses.passphrase_set
                  ? (ses.plain_file ? "A plain login file still exists. Log out on the Telegram page and log in again to store it encrypted." : ses.encrypted_file ? "Saved login is encrypted with your passphrase." : "Passphrase is set; it will be encrypted when you log in to Telegram.")
                  : "Not enabled. Add SESSION_PASSPHRASE in backend/.env, restart, then log in again."} />
              {ses.passphrase_set && !ses.cryptography_installed && <li className="text-sm text-red-600">The 'cryptography' package is missing: run  python -m pip install cryptography  in the backend venv.</li>}
              <Row ok={p.hide_text} label="Message text hidden" hint={p.hide_text ? "Message text is replaced by [hidden] on screen and in exports." : "Messages are shown normally."} />
              <Row ok={p.retention_days > 0} label="Auto-delete" hint={p.retention_days > 0 ? `Collected messages older than ${p.retention_days} days are removed.` : "Off: collected messages stay until you delete them."} />
            </ul>
          </Card>
          <Card title="Settings">
            <label className="mb-2 block text-sm"><input type="checkbox" checked={hide} onChange={(e) => setHide(e.target.checked)} /> Hide message text (safe for demos and screenshots; scores, reasons and accounts stay visible)</label>
            <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
              Auto-delete collected messages older than <Input type="number" min={0} value={days} onChange={(e) => setDays(Math.max(0, Number(e.target.value)))} className="w-24" /> days (0 = off)
            </div>
            <p className="mb-2 text-xs text-slate-500">Counted from the message's own date, so collecting a chat whose messages are all older than this limit leaves nothing to analyse. </p>
            <Btn primary onClick={save}>Save settings</Btn> {msg && <span className="ml-2 text-sm text-slate-500">{msg}</span>}
          </Card>
          <Card title="Activity log (what happened on this PC; never message text)">
            <div className="mb-2"><Btn onClick={clear}>Clear log</Btn></div>
            <ul className="max-h-80 overflow-auto text-sm">
              {(A.data || []).map((a: any, i: number) => (
                <li key={i} className="flex gap-2 border-b border-slate-100 py-1 dark:border-slate-800">
                  <span className="w-40 shrink-0 text-xs text-slate-500">{when(a.ts)}</span><b className="w-36 shrink-0">{a.action}</b><span className="truncate text-slate-500">{a.detail}</span>
                </li>
              ))}
              {A.data && A.data.length === 0 && <li className="py-2 text-slate-500">Nothing logged yet.</li>}
            </ul>
          </Card>
          <Note>The log records logins (and failed attempts), Telegram login/logout, which chats were collected, exports, deletions and settings changes. It keeps the last 1000 entries.</Note>
        </>
      )}
    </Page>
  );
}
