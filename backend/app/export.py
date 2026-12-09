"""CSV and printable-report exports."""
import csv, io, html, time
from datetime import datetime, timezone

def _csv(rows, header):
    buf = io.StringIO(); w = csv.writer(buf); w.writerow(header)
    for r in rows: w.writerow(r)
    return buf.getvalue()

def alerts_csv(report):
    return _csv([[a["severity"], a["type"], a["title"], a["detail"], a["ref"]] for a in report["alerts"]], ["severity", "type", "title", "detail", "reference"])

def flagged_csv(report):
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    return _csv([[p["id"], p["author"], iso(p["ts"]), p["risk"], p["risk_level"], "; ".join(p["reasons"]), p["sentiment_label"], p["text"]] for p in report["threats"]],
                ["post_id", "account", "time_utc", "risk", "level", "reasons", "sentiment", "text"])

def evidence_csv(ev):
    return _csv([[i["post_id"], i["status"], i["sha256"], i["chain"], i["index"], i["tx"] or "", i["detail"]] for i in ev["items"]],
                ["post_id", "status", "sha256", "chain", "index", "tx", "detail"])

def report_html(report, health, ev, evaluation, title="CyberTrace analysis report"):
    e = html.escape; o = report["overview"]
    rows = lambda items: "".join(f"<tr>{''.join(f'<td>{e(str(c))}</td>' for c in r)}</tr>" for r in items)
    alerts = rows([[a["severity"], a["type"], a["title"], a["detail"]] for a in report["alerts"][:25]])
    flagged = rows([[p["author"], p["risk"], "; ".join(p["reasons"][:3]), p["text"][:120]] for p in report["threats"][:25]])
    evid = rows([[i["post_id"], i["status"], i["sha256"][:24] + "…", i["chain"]] for i in ev["items"]])
    t = evaluation["threat"]; s = evaluation["sentiment"]
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>CyberTrace report</title>
<style>body{{font:14px system-ui,Segoe UI,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#111}}h1{{margin-bottom:0}}h2{{margin-top:28px;border-bottom:1px solid #ccc}}
table{{border-collapse:collapse;width:100%;font-size:12px}}td,th{{border:1px solid #ddd;padding:4px 6px;text-align:left;vertical-align:top}}th{{background:#f3f4f6}}.k span{{display:inline-block;margin-right:24px}}
.note{{background:#fffbeb;border-left:4px solid #f59e0b;padding:6px 10px;margin:10px 0}}@media print{{.noprint{{display:none}}}}</style></head><body>
<p class="noprint"><button onclick="window.print()">Print / Save as PDF</button></p>
<h1>{html.escape(title)}</h1><div>Generated {time.strftime("%Y-%m-%d %H:%M")} · data: {e(str(health.get("dataset")))} · database: {e(str(health.get("database")))} · NLP: {e(str(health["nlp"].get("engine")))} · chain: {e(str(health["chain"].get("backend")))}</div>
<div class="note">All scores are heuristic indicators for analyst review, not proof about any individual. Public data only.</div>
<h2>Summary</h2><div class="k"><span><b>{o["posts"]}</b> posts</span><span><b>{o["channels"]}</b> accounts</span><span><b>{o["risk"].get("high", 0)}</b> high-risk</span><span><b>{o["risk"].get("medium", 0)}</b> medium-risk</span>
<span><b>{o["coordinated_groups"]}</b> coordinated groups</span><span><b>{o["bot_accounts"]}</b> bot-like</span><span><b>{o["impersonation"]}</b> impersonation</span><span>avg sentiment <b>{o["avg_sentiment"]}</b></span></div>
<h2>Alerts</h2><table><tr><th>Severity</th><th>Type</th><th>Alert</th><th>Detail</th></tr>{alerts}</table>
<h2>Flagged posts</h2><table><tr><th>Account</th><th>Risk</th><th>Reasons</th><th>Text</th></tr>{flagged}</table>
<h2>Evidence integrity ({"all valid" if ev["valid"] else "TAMPERING DETECTED"})</h2><table><tr><th>Post</th><th>Status</th><th>SHA-256</th><th>Chain</th></tr>{evid or "<tr><td colspan=4>No evidence stored</td></tr>"}</table>
<h2>Accuracy check</h2><div>Threat flags: precision {t["precision"]}, recall {t["recall"]}, F1 {t["f1"]} on {t["n"]} labelled posts. Sentiment ({e(s["engine"])}): accuracy {s["accuracy"]}, macro-F1 {s["macro_f1"]}.</div>
<div class="note">{e(evaluation["note"])}</div></body></html>"""


def combined_html(parts, health, evaluation):
    """One printable page with a section per platform. parts = [(label, report, evidence)]."""
    pages = [report_html(r, health, ev, evaluation, f"{label} analysis") for label, r, ev in parts]
    head = pages[0][:pages[0].index("<h1>")].replace("CyberTrace report", "CyberTrace combined report")
    bodies = [p[p.index("<h1>"):p.index("</body>")] for p in pages]
    return head + "<h1>CyberTrace combined report</h1><p>One section per platform. Each platform's data is analysed separately.</p>" + "<hr style='margin:32px 0'>".join(bodies) + "</body></html>"
