import React from "react";
import { api } from "../api";
import { Btn, Card, Note, Page, Pill, useLoad } from "../ui";
import { PostRow } from "./Feed";

export default function Threats() {
  const L = useLoad<any>("/api/threats"); const t = L.data;
  const add = async (id: string) => {
    try { const r = await api("/api/evidence", { post_id: id }); alert(r.status === "stored" ? "Evidence hashed and stored on the chain." : "This post is already in the evidence chain."); }
    catch (e: any) { alert(e.message); }
  };
  return (
    <Page title="Threats" load={L}>
      {t && (<div className="space-y-3">
        <Note>Risk is a transparent point score from rules (URL checks, urgency, credential requests, scam patterns, breach rumours, impersonation). Review every flag manually.</Note>
        <div className="grid gap-3 md:grid-cols-2">
          <Card title="Bot-like accounts">
            {t.bots.length === 0 && <div className="text-sm text-slate-500">None</div>}
            {t.bots.map((b: any) => <div key={b.author} className="border-b border-slate-100 py-1 text-sm last:border-0 dark:border-slate-800"><b>{b.author}</b> <Pill kind="medium">{b.bot_score}</Pill><div className="text-xs text-red-600">{b.reasons.join(" · ")}</div></div>)}
          </Card>
          <Card title="Possible impersonation">
            {t.impersonation.length === 0 && <div className="text-sm text-slate-500">None</div>}
            {t.impersonation.map((i: any, k: number) => <div key={k} className="border-b border-slate-100 py-1 text-sm last:border-0 dark:border-slate-800"><b>{i.account}</b><div className="text-xs text-red-600">{i.reason}</div></div>)}
          </Card>
        </div>
        <Card title="Flagged posts">
          {t.threats.length === 0 && "No flagged posts"}
          {t.threats.map((p: any) => <PostRow key={p.id} p={p}><Btn className="mt-1" onClick={() => add(p.id)}>🔒 Add to evidence chain</Btn></PostRow>)}
        </Card>
      </div>)}
    </Page>
  );
}
