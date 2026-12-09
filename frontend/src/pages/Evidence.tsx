import React from "react";
import { api } from "../api";
import { Btn, Card, Page, useLoad } from "../ui";

const TONE: Record<string, string> = { VALID: "text-emerald-600", TAMPERED: "text-red-600", UNVERIFIABLE: "text-amber-600" };

export default function Evidence() {
  const L = useLoad<any>("/api/evidence"); const e = L.data;
  const act = async (path: string, id: string) => { try { await api("/api/evidence/" + path, { post_id: id }); L.reload(); } catch (x: any) { alert(x.message); } };
  return (
    <Page title="Evidence integrity" load={L}>
      {e && (<div className="space-y-3">
        <Card title="Blockchain status">
          <div className="text-sm"><b>{e.chain.backend}</b><div className="text-xs text-slate-500">{e.chain.detail}{e.chain.block !== undefined && ` · block ${e.chain.block} · ${e.chain.records} records`}</div></div>
          {e.restored > 0 && <div className="mt-2 rounded-md bg-blue-50 px-3 py-2 text-sm text-blue-800 dark:bg-slate-800 dark:text-blue-300">Blockchain memory: {e.restored} record(s) were restored on the new chain after the Hardhat node restarted. Their original hashes were replayed, so changed evidence still shows as TAMPERED.</div>}
          <div className="mt-2 text-lg font-bold">All records: <span className={e.valid ? "text-emerald-600" : "text-red-600"}>{e.valid ? "VALID" : "TAMPERING DETECTED"}</span></div>
          <p className="text-xs text-slate-500">Only SHA-256 hashes are on the chain. The evidence itself stays in the database; re-hashing it and comparing with the chain shows whether it was changed. Add posts from the Threats page.</p>
        </Card>
        <Card>
          {e.items.length === 0 && <div className="text-sm text-slate-500">No evidence stored yet.</div>}
          {e.items.map((i: any) => (
            <div key={i.post_id} className="border-b border-slate-100 py-3 text-sm last:border-0 dark:border-slate-800">
              <div className="flex flex-wrap items-center gap-2"><b>{i.post_id}</b><span className={`font-bold ${TONE[i.status]}`}>{i.status}</span>
                <span className="ml-auto flex gap-2"><Btn onClick={() => act("tamper", i.post_id)}>Tamper test</Btn><Btn onClick={() => act("restore", i.post_id)}>Restore</Btn>
                  {i.status === "UNVERIFIABLE" && <Btn primary onClick={() => confirm("Hash the evidence as it is stored now and put it on the current chain? Only do this if you know the stored evidence was not changed.") && act("reanchor", i.post_id)}>Re-anchor</Btn>}</span></div>
              <div className="text-xs text-slate-500">{i.detail}</div>
              <div className="mt-1 break-all font-mono text-[11px] text-slate-500">stored {i.sha256}<br />now&nbsp;&nbsp;&nbsp; {i.recomputed}<br />chain {i.chain} · index {i.index}{i.tx && ` · tx ${i.tx.slice(0, 18)}…`}</div>
            </div>
          ))}
        </Card>
      </div>)}
    </Page>
  );
}
