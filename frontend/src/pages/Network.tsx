import React, { useEffect, useRef } from "react";
// @ts-ignore - cytoscape ships its own types in newer versions
import cytoscape from "cytoscape";
import { Card, COLORS, Page, useLoad } from "../ui";

const EDGE: Record<string, string> = { forward: "#22d3ee", mention: "#94a3b8", reply: "#34d399", "shared link": "#fbbf24" };

export default function Network() {
  const L = useLoad<any>("/api/network"); const n = L.data;
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!n || !box.current || n.nodes.length === 0) return;
    const maxPr = Math.max(0.01, ...n.nodes.map((x: any) => x.pagerank));
    const cy = cytoscape({
      container: box.current,
      elements: [
        ...n.nodes.map((x: any) => ({ data: { id: x.id, label: x.id.slice(0, 20), size: 14 + (x.pagerank / maxPr) * 34, color: COLORS[x.community % COLORS.length], flagged: x.flagged ? 1 : 0 } })),
        ...n.edges.map((e: any, i: number) => ({ data: { id: "e" + i, source: e.source, target: e.target, color: EDGE[e.kinds[0]] || "#94a3b8", w: Math.min(5, 1 + e.weight / 2) } })),
      ],
      style: [
        { selector: "node", style: { "background-color": "data(color)", width: "data(size)", height: "data(size)", label: "data(label)", "font-size": 9, color: "#cbd5e1", "text-valign": "bottom", "text-margin-y": 3 } },
        { selector: "node[flagged = 1]", style: { "border-width": 3, "border-color": "#fb7185" } },
        { selector: "edge", style: { width: "data(w)", "line-color": "data(color)", "target-arrow-color": "data(color)", "target-arrow-shape": "triangle", "curve-style": "bezier", opacity: 0.6 } },
      ],
      layout: { name: "cose", animate: false, padding: 20 },
    });
    return () => cy.destroy();
  }, [n]);
  return (
    <Page title="Network" load={L}>
      {n && (<div className="space-y-3">
        <Card title={`${n.nodes.length} accounts · ${n.edges.length} links · ${n.communities} communities`}>
          <div ref={box} style={{ height: 480 }} />
          <p className="mt-2 text-xs text-slate-500">Node size = PageRank · colour = community · red ring = flagged (coordination, bot-like or impersonation). Lines: blue forwards, grey mentions, green replies, amber shared links.</p>
        </Card>
        <Card title="Coordinated posting groups">
          {n.coordination.length === 0 && <div className="text-sm text-slate-500">None detected</div>}
          {n.coordination.map((g: any, i: number) => (
            <div key={i} className="border-b border-slate-100 py-2 text-sm last:border-0 dark:border-slate-800">
              <b>{g.authors.length} accounts</b> posted near-identical text within {g.span_min} min
              <div className="text-xs text-slate-500">{g.authors.join(", ")}</div><div className="italic">"{g.sample}"</div>
            </div>
          ))}
          <p className="mt-2 text-xs text-slate-500">Coordination is a signal for review, not proof of intent.</p>
        </Card>
      </div>)}
    </Page>
  );
}
