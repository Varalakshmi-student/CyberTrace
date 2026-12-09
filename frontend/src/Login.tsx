import React, { useState } from "react";
import { api, setToken } from "./api";
import { Btn, Card, Input } from "./ui";

/** Shown only when the backend has DASHBOARD_PASSWORD set. */
export default function Login({ onDone }: { onDone: () => void }) {
  const [pw, setPw] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true); setErr("");
    try { const r = await api("/api/login", { password: pw }); setToken(r.token); onDone(); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="mx-auto mt-24 max-w-sm p-4">
      <Card title="CyberTrace · Login">
        <p className="mb-2 text-sm text-slate-500">This dashboard is password protected.</p>
        <div className="flex gap-2">
          <Input type="password" placeholder="Password" value={pw} onChange={(e) => setPw(e.target.value)} onKeyDown={(e) => e.key === "Enter" && go()} className="flex-1" />
          <Btn primary onClick={go} disabled={busy || !pw}>Log in</Btn>
        </div>
        {err && <p className="mt-2 text-sm text-red-600">{err}</p>}
      </Card>
    </div>
  );
}
