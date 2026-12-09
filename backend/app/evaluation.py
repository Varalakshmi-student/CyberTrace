"""Accuracy check: precision / recall / F1 for threat flags and sentiment on a built-in labelled benchmark (not shown anywhere as data).
The labelled set (data/eval_set.json) is small and hand-written, so treat the numbers as a demonstration, not a benchmark."""
import json, os
from .config import DATA
from . import threats

def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}

def load_set():
    with open(os.path.join(DATA, "eval_set.json"), encoding="utf-8") as f: return json.load(f)

def threat_eval(items, threshold=30):
    tp = fp = fn = tn = 0; wrong = []
    for it in items:
        p = threats.assess_post({"text": it["text"], "author": it.get("author", "someone"), "verified": False})
        flagged = p["risk"] >= threshold
        if flagged and it["threat"]: tp += 1
        elif flagged and not it["threat"]: fp += 1; wrong.append({"text": it["text"], "expected": "benign", "got": f"flagged (risk {p['risk']})", "why": p["reasons"]})
        elif not flagged and it["threat"]: fn += 1; wrong.append({"text": it["text"], "expected": "threat", "got": f"missed (risk {p['risk']})", "why": p["reasons"]})
        else: tn += 1
    n = tp + fp + fn + tn
    return {"threshold": threshold, "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn, "accuracy": round((tp + tn) / n, 3) if n else 0, **prf(tp, fp, fn), "errors": wrong[:12]}

def sentiment_eval(items, nlp):
    labels = ["positive", "neutral", "negative"]; res = nlp.analyze([i["text"] for i in items])
    cm = {a: {b: 0 for b in labels} for a in labels}; wrong = []
    for it, r in zip(items, res):
        cm[it["sentiment"]][r["sentiment_label"]] += 1
        if it["sentiment"] != r["sentiment_label"]: wrong.append({"text": it["text"], "expected": it["sentiment"], "got": r["sentiment_label"]})
    n = len(items); correct = sum(cm[l][l] for l in labels); per = {}
    for l in labels:
        tp = cm[l][l]; fp = sum(cm[o][l] for o in labels if o != l); fn = sum(cm[l][o] for o in labels if o != l); per[l] = prf(tp, fp, fn)
    macro = round(sum(v["f1"] for v in per.values()) / 3, 3)
    return {"engine": res[0]["engine"] if res else "n/a", "n": n, "accuracy": round(correct / n, 3) if n else 0, "macro_f1": macro,
            "per_class": per, "confusion": cm, "errors": wrong[:12]}

def behaviour_eval(posts, gt):
    """Checks account-level detections on the simulated dataset against the planted ground truth."""
    posts = [threats.assess_post(dict(p)) for p in posts]
    coord = {a for g in threats.coordination(posts) for a in g["authors"]}
    bots = {b["author"] for b in threats.bot_scores(posts)}; imp = {i["account"] for i in threats.impersonation(posts)}
    scam = {p["author"] for p in posts if p["risk"] >= 60}
    out = {}
    for name, found, truth in [("Coordinated posting", coord, set(gt["coordinated_accounts"])), ("Bot-like behaviour", bots, set(gt["bot_accounts"])),
                               ("Impersonation", imp, set(gt["impersonation_accounts"])), ("High-risk scam accounts", scam, set(gt["scam_accounts"]))]:
        tp = len(found & truth); fp = len(found - truth); fn = len(truth - found)
        out[name] = {"found": sorted(found), "expected": sorted(truth), "tp": tp, "fp": fp, "fn": fn, **prf(tp, fp, fn)}
    return out

def run(nlp, behaviour=None):
    """behaviour=(posts, ground_truth) is only passed by the unit tests; the app itself has no planted data."""
    items = load_set()
    return {"note": "Small hand-labelled set (48 posts) written by the project team while building the rules, so the threat scores are optimistic. It shows the method; expect lower accuracy on real Telegram data. Sentiment is judged fairly: the keyword method and the AI models are tested on the same posts.",
            "threat": threat_eval(items), "sentiment": sentiment_eval(items, nlp), **({"behaviour": behaviour_eval(*behaviour)} if behaviour else {})}
