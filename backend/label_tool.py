"""Honest accuracy on YOUR real data.
  1) python label_tool.py export [telegram|x] [N]   -> data/to_label.csv  (default: live Telegram data, 200 posts)
  2) Open it in Excel. For each row fill  threat  with 1 (really a scam/phishing/threat) or 0, and  sentiment  with positive / neutral / negative.
     Rows you leave blank are skipped. Save as data/labelled.csv (CSV UTF-8).
  3) python label_tool.py evaluate [data/labelled.csv]   -> precision / recall / F1 and sentiment accuracy on your labels.
Run with the backend venv active, inside the backend folder."""
import csv, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.config import DATA

def export(source="telegram", n=200, path=None):
    from app.db import DB; from app.config import CFG
    db = DB(CFG.DATABASE_URL); rows = db.all("SELECT id, author, text FROM posts WHERE source=?", (source,))
    random.Random(1).shuffle(rows); rows = rows[:n]; path = path or os.path.join(DATA, "to_label.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["id", "author", "text", "threat", "sentiment"])
        for r in rows: w.writerow([r["id"], r["author"], r["text"].replace("\n", " "), "", ""])
    return path, len(rows)

def load_labels(path):
    items = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            t, s = (r.get("threat") or "").strip(), (r.get("sentiment") or "").strip().lower()
            it = {"text": r["text"], "author": r.get("author") or "someone"}
            if t in ("0", "1"): it["threat"] = t == "1"
            if s in ("positive", "neutral", "negative"): it["sentiment"] = s
            if "threat" in it or "sentiment" in it: items.append(it)
    return items

def evaluate(path):
    from app import evaluation
    from app.nlp import NLP
    items = load_labels(path); out = {"labelled_rows": len(items)}
    th = [i for i in items if "threat" in i]; se = [i for i in items if "sentiment" in i]
    if th: out["threat"] = evaluation.threat_eval(th)
    if se: n = NLP(); n.state = "loading"; n._load_models(); out["sentiment"] = evaluation.sentiment_eval(se, n)
    return out

if __name__ == "__main__":
    a = sys.argv[1:] or ["help"]
    if a[0] == "export": print("Wrote %s (%d posts). Fill the threat and sentiment columns, save as data/labelled.csv" % export(*(a[1:2] or ["telegram"]), *([int(a[2])] if len(a) > 2 else [])))
    elif a[0] == "evaluate":
        r = evaluate(a[1] if len(a) > 1 else os.path.join(DATA, "labelled.csv"))
        print(json.dumps({k: ({x: y for x, y in v.items() if x != "errors"} if isinstance(v, dict) else v) for k, v in r.items()}, indent=2))
    else: print(__doc__)
