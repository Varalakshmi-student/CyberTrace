"""Aggregate analytics: sentiment, trends (hashtag spikes, TF-IDF + K-Means), network (NetworkX), audience, alerts."""
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from urllib.parse import urlparse
from .nlp import words, script_lang
from . import threats

STOP = set("the a an and or to of in on for is are was were be been it this that with as at by from you your we our i me my they them he she his her not no yes will can just have has had do does did so if but about all more out up new now get got".split())
TOPICS = {"Cybersecurity": "hack breach phishing malware ransomware leak exploit security vulnerability patch".split(),
          "Finance/Crypto": "crypto bitcoin investment trading profit airdrop bank upi loan".split(),
          "Tech/AI": "ai app software update launch model api startup code".split(),
          "News/Events": "breaking news government election police event announced".split(),
          "Jobs/Education": "job hiring internship exam college course jobs vacancy".split()}

def topic_clusters(posts, k_max=6):
    """TF-IDF + K-Means groups related posts. Returns [] if scikit-learn is missing or data is too small."""
    docs = [p for p in posts if len(words(p["text"])) >= 4]
    if len(docs) < 12: return []
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.cluster import KMeans
    except Exception: return []
    import re
    texts = [re.sub(r"https?://\S+", " ", p["text"]) for p in docs]
    vec = TfidfVectorizer(stop_words="english", min_df=2, max_df=.8, ngram_range=(1, 2), token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]{2,}\b")
    try: X = vec.fit_transform(texts)
    except ValueError: return []
    k = max(2, min(k_max, len(docs) // 10))
    km = KMeans(n_clusters=k, n_init=10, random_state=42).fit(X)
    terms = vec.get_feature_names_out(); out = []
    for c in range(k):
        members = [docs[i] for i, l in enumerate(km.labels_) if l == c]
        if not members: continue
        top = [terms[i] for i in km.cluster_centers_[c].argsort()[::-1][:5]]
        out.append({"cluster": c, "size": len(members), "top_terms": top,
                    "avg_sentiment": round(sum(m["sentiment"] for m in members) / len(members), 2),
                    "avg_risk": round(sum(m["risk"] for m in members) / len(members)),
                    "sample": members[0]["text"][:120]})
    return sorted(out, key=lambda x: -x["size"])

def hashtag_spikes(posts, windows=6):
    """Hashtag activity per time window; flags sharp rises in the latest window versus earlier ones."""
    if not posts: return []
    tmin = min(p["ts"] for p in posts); tmax = max(p["ts"] for p in posts); span = max(1, tmax - tmin)
    per = defaultdict(lambda: [0] * windows)
    for p in posts:
        w = min(windows - 1, int((p["ts"] - tmin) / span * windows))
        for h in set(p["hashtags"]): per[h][w] += 1
    out = []
    for h, c in per.items():
        last, before = c[-1], c[:-1]; base = sum(before) / len(before)
        ratio = (last + 1) / (base + 1)
        if last >= 3 and ratio >= 2: out.append({"hashtag": "#" + h, "series": c, "latest": last, "baseline": round(base, 1), "growth": round(ratio, 1)})
    return sorted(out, key=lambda x: -x["growth"])[:10]

def rising_terms(posts):
    tmin = min((p["ts"] for p in posts), default=0); tmax = max((p["ts"] for p in posts), default=1)
    cut = tmin + (tmax - tmin) * 2 / 3; early, late = Counter(), Counter()
    for p in posts:
        ws = {w for w in words(p["text"]) if w not in STOP and len(w) > 3}
        (late if p["ts"] >= cut else early).update(ws)
    out = []
    for w, c in late.items():
        if c >= 3:
            r = (c + 1) / (early.get(w, 0) * .5 + 1)
            if r >= 2: out.append({"term": w, "recent": c, "earlier": early.get(w, 0), "growth": round(r, 1)})
    return sorted(out, key=lambda x: -x["growth"])[:10]

def build_graph(posts, flagged_authors):
    """NetworkX graph: forwards, mentions, replies, shared links. PageRank, centrality and communities."""
    import networkx as nx
    D = nx.DiGraph(); known = {p["author"] for p in posts}; lower = {a.lower(): a for a in known}
    owner = {p["id"]: p["author"] for p in posts}
    def add(a, b, kind, w=1):
        if a == b or not a or not b: return
        if D.has_edge(a, b): D[a][b]["weight"] += w; D[a][b]["kinds"].add(kind)
        else: D.add_edge(a, b, weight=w, kinds={kind})
    for p in posts:
        D.add_node(p["author"])
        if p.get("fwd_from"): add(p["author"], p["fwd_from"], "forward")
        for m in p["mentions"]: add(p["author"], lower.get(m, m), "mention")
        if p.get("reply_to") and p["reply_to"] in owner: add(p["author"], owner[p["reply_to"]], "reply")
    dom = defaultdict(set)
    for p in posts:
        for u in p["urls"]: dom[(urlparse(u).hostname or "").removeprefix("www.")].add(p["author"])
    for d, au in dom.items():
        au = sorted(au)
        if 2 <= len(au) <= 6:
            for i in range(len(au)):
                for j in range(i + 1, len(au)): add(au[i], au[j], "shared link", .5)
    if D.number_of_nodes() == 0: return {"nodes": [], "edges": [], "communities": 0}
    try: pr = nx.pagerank(D, weight="weight")
    except Exception: pr = {n: 1 / D.number_of_nodes() for n in D}
    deg = nx.degree_centrality(D)
    btw = nx.betweenness_centrality(D) if D.number_of_nodes() <= 400 else {n: 0 for n in D}
    U = D.to_undirected(); comm = {}
    try:
        from networkx.algorithms.community import greedy_modularity_communities
        for i, c in enumerate(greedy_modularity_communities(U, weight="weight")):
            for n in c: comm[n] = i
    except Exception: pass
    nodes = [{"id": n, "pagerank": round(pr[n] * 100, 2), "degree": round(deg[n], 3), "betweenness": round(btw[n], 3),
              "community": comm.get(n, 0), "flagged": n in flagged_authors, "connections": D.degree(n)} for n in D]
    edges = [{"source": a, "target": b, "kinds": sorted(d["kinds"]), "weight": round(d["weight"], 1)} for a, b, d in D.edges(data=True)]
    return {"nodes": nodes, "edges": edges, "communities": len(set(comm.values()))}

def influencers(posts, graph):
    ch = defaultdict(lambda: {"posts": 0, "views": 0, "fwd": 0, "risk": 0})
    for p in posts:
        c = ch[p["author"]]; c["posts"] += 1; c["views"] += p.get("views", 0); c["fwd"] += p.get("forwards", 0); c["risk"] += p["risk"]
    nd = {n["id"]: n for n in graph["nodes"]}
    out = [{"author": a, "posts": v["posts"], "views": v["views"], "forwards": v["fwd"], "avg_risk": round(v["risk"] / v["posts"]),
            "influence": round(math.log1p(v["views"]) * 5 + v["fwd"] * .5, 1), "pagerank": nd.get(a, {}).get("pagerank", 0),
            "betweenness": nd.get(a, {}).get("betweenness", 0), "community": nd.get(a, {}).get("community", 0)} for a, v in ch.items()]
    return sorted(out, key=lambda x: -x["influence"])[:12]

def build_report(posts):
    """posts: dicts with nlp fields (sentiment, sentiment_label, emotions, sarcasm, lang, urls, hashtags, mentions) already set."""
    for p in posts: threats.assess_post(p)
    n = len(posts) or 1
    sc = Counter(p["sentiment_label"] for p in posts); emo = Counter()
    for p in posts: emo.update({k: 1 for k in p["emotions"]})
    days = defaultdict(lambda: {"positive": 0, "neutral": 0, "negative": 0})
    for p in posts: days[datetime.fromtimestamp(p["ts"], timezone.utc).strftime("%m-%d")][p["sentiment_label"]] += 1
    coord = threats.coordination(posts); bots = threats.bot_scores(posts); imp = threats.impersonation(posts)
    flagged = {a for g in coord for a in g["authors"]} | {b["author"] for b in bots} | {i["account"] for i in imp}
    graph = build_graph(posts, flagged); infl = influencers(posts, graph)
    tags = Counter(); topw = Counter()
    for p in posts:
        tags.update(p["hashtags"]); topw.update({w for w in words(p["text"]) if w not in STOP and len(w) > 3})
    spikes = hashtag_spikes(posts); clusters = topic_clusters(posts); rising = rising_terms(posts)
    hours = Counter(datetime.fromtimestamp(p["ts"], timezone.utc).hour for p in posts); langs = Counter(p["lang"] for p in posts)
    topics = Counter()
    for p in posts:
        ws = set(words(p["text"]))
        for t, kw in TOPICS.items():
            if ws & set(kw): topics[t] += 1
    rl = Counter(p["risk_level"] for p in posts)
    thr = sorted([p for p in posts if p["risk"] >= 30], key=lambda p: -p["risk"])
    sarcastic = sorted([p for p in posts if p.get("sarcasm", 0) >= .5], key=lambda p: -p["sarcasm"])
    alerts = []
    for p in thr[:10]:
        alerts.append({"type": "threat", "severity": p["risk_level"], "title": f"{p['risk_level'].title()}-risk post from {p['author']} (score {p['risk']})",
                       "detail": "; ".join(p["reasons"][:3]), "ref": p["id"]})
    for g in coord: alerts.append({"type": "coordination", "severity": "high", "title": f"{len(g['authors'])} accounts posted near-identical text within {g['span_min']} min",
                                   "detail": ", ".join(g["authors"][:5]), "ref": g["posts"][0]})
    for b in bots: alerts.append({"type": "bot", "severity": "medium", "title": f"Bot-like behaviour: {b['author']} (score {b['bot_score']})", "detail": "; ".join(b["reasons"]), "ref": b["author"]})
    for i in imp: alerts.append({"type": "impersonation", "severity": "medium", "title": f"Possible impersonation: {i['account']}", "detail": i["reason"], "ref": i["account"]})
    for s in spikes[:3]: alerts.append({"type": "trend", "severity": "low", "title": f"Sharp rise: {s['hashtag']} ({s['growth']}x)", "detail": f"{s['latest']} posts in the latest window", "ref": s["hashtag"]})
    order = {"high": 0, "medium": 1, "low": 2}; alerts.sort(key=lambda a: order[a["severity"]])
    return {
        "overview": {"posts": len(posts), "channels": len({p["author"] for p in posts}), "sentiment": dict(sc), "risk": dict(rl),
                     "coordinated_groups": len(coord), "bot_accounts": len(bots), "impersonation": len(imp),
                     "views": sum(p.get("views", 0) for p in posts), "avg_sentiment": round(sum(p["sentiment"] for p in posts) / n, 2),
                     "top_alerts": alerts[:6]},
        "sentiment": {"counts": dict(sc), "emotions": dict(emo), "daily": [{"day": d, **v} for d, v in sorted(days.items())],
                      "sarcastic": [{"id": p["id"], "author": p["author"], "text": p["text"][:160], "sarcasm": p["sarcasm"]} for p in sarcastic[:8]]},
        "trends": {"hashtags": tags.most_common(12), "terms": topw.most_common(15), "spikes": spikes, "rising": rising, "clusters": clusters, "influencers": infl},
        "audience": {"note": "Aggregate estimates from public post content and timing only. No individual is profiled and no age or gender is inferred.",
                     "languages": dict(langs), "languages_detailed": dict(Counter(p.get("language", "English") for p in posts)), "active_hours_utc": [{"hour": h, "posts": hours.get(h, 0)} for h in range(24)], "interests": dict(topics)},
        "network": graph, "coordination": coord, "bots": bots, "impersonation": imp,
        "threats": thr, "alerts": alerts,
    }


# ---------------------------------------------------------------- analysis summary (the "report" shown after Analyze)
def _domain(u):
    try: return (urlparse(u if "//" in u else "//" + u).hostname or u).lower().removeprefix("www.")
    except ValueError: return u.lower()

def insights(rep, posts):
    """Plain-language summary of one analysis: overall risk score, verdict, findings, top flagged messages, accounts.
    posts: the same posts the report was built from (risk fields are added here)."""
    for p in posts: threats.assess_post(p)
    n = len(posts)
    if not n: return {"empty": True}
    ov = rep["overview"]; high = [p for p in posts if p["risk"] >= 60]; med = [p for p in posts if 30 <= p["risk"] < 60]
    flagged = sorted([p for p in posts if p["risk"] >= 30], key=lambda p: -p["risk"])
    coord, bots, imp = rep["coordination"], rep["bots"], rep["impersonation"]
    top = max(p["risk"] for p in posts)
    score = min(100, round(top * 0.5 + min(25, 5 * len(high)) + min(10, 4 * len(coord)) + min(8, 4 * len(bots)) + min(7, 3 * len(imp)) + min(10, len(med))))
    if not flagged and not coord and not bots and not imp: score = min(score, 12)
    level = "low" if score < 20 else "moderate" if score < 45 else "high" if score < 70 else "critical"
    reasons = Counter(r.split(":")[0].strip() for p in flagged for r in p["reasons"]); doms = Counter(_domain(u) for p in posts for u in p["urls"])
    risky_links = sorted({(_domain(u), p["risk"]) for p in flagged for u in p["urls"]}, key=lambda x: -x[1])[:8]
    first, last = min(p["ts"] for p in posts), max(p["ts"] for p in posts)
    sc = ov["sentiment"]; dom = max(("positive", "neutral", "negative"), key=lambda k: sc.get(k, 0)); emo = sorted(rep["sentiment"]["emotions"].items(), key=lambda kv: -kv[1])
    langs = rep["audience"]["languages_detailed"]; authors = Counter(p["author"] for p in posts)
    F = []
    def add(kind, sev, title, detail=""): F.append({"kind": kind, "severity": sev, "title": title, "detail": detail})
    if flagged:
        add("threat", "high" if high else "medium", f"{len(flagged)} of {n} messages ({round(100 * len(flagged) / n)}%) show threat indicators" + (f", {len(high)} of them high-risk" if high else ""),
            "Most common signals: " + ", ".join(f"{k} ({v})" for k, v in reasons.most_common(4)) if reasons else "")
    else: add("threat", "low", "No strong threat indicators found in these messages", "No look-alike links, scam wording or credential requests crossed the alert threshold.")
    if risky_links: add("links", "high" if risky_links[0][1] >= 60 else "medium", f"{len(risky_links)} suspicious link domain(s)", ", ".join(d for d, _ in risky_links[:5]))
    if coord: add("coordination", "high", f"{len(coord)} group(s) of accounts posting near-identical text", "; ".join(", ".join(g["authors"][:4]) for g in coord[:2]))
    if bots: add("bot", "medium", f"{len(bots)} bot-like account(s)", ", ".join(b["author"] for b in bots[:4]))
    if imp: add("impersonation", "medium", f"{len(imp)} possible impersonation(s)", "; ".join(f"{i['account']} ({i['reason']})" for i in imp[:2]))
    add("sentiment", "medium" if sc.get("negative", 0) / n > .4 else "low", f"Mood is mostly {dom} ({round(100 * sc.get(dom, 0) / n)}%)",
        ("Top emotions: " + ", ".join(f"{k} ({v})" for k, v in emo[:3])) if emo else "")
    if rep["trends"]["spikes"]: s = rep["trends"]["spikes"][0]; add("trend", "low", f"{s['hashtag']} is rising fast ({s['growth']}x)", f"{s['latest']} posts in the latest window")
    if len(langs) > 1: add("language", "low", f"{len(langs)} languages detected", ", ".join(f"{k} ({v})" for k, v in sorted(langs.items(), key=lambda kv: -kv[1])[:4]))
    peak = max(rep["audience"]["active_hours_utc"], key=lambda h: h["posts"]); add("activity", "low", f"Busiest hour: {peak['hour']:02d}:00 UTC", f"Most active account: {authors.most_common(1)[0][0]} ({authors.most_common(1)[0][1]} messages)")
    acc = []
    for a, c in authors.most_common(8):
        ps = [p for p in posts if p["author"] == a]; acc.append({"account": a, "messages": c, "avg_risk": round(sum(p["risk"] for p in ps) / c), "flagged": sum(1 for p in ps if p["risk"] >= 30)})
    return {"empty": False, "score": score, "level": level,
            "how": "Score = half of the worst message's risk + points for high-risk messages, coordinated groups, bot-like and impersonating accounts. An indicator, not proof.",
            "stats": {"messages": n, "accounts": ov["channels"], "views": ov["views"], "first_ts": first, "last_ts": last, "avg_sentiment": ov["avg_sentiment"],
                      "sentiment": sc, "high": len(high), "medium": len(med), "flagged": len(flagged)},
            "findings": F, "top_flagged": [{"id": p["id"], "author": p["author"], "risk": p["risk"], "level": p["risk_level"], "reasons": p["reasons"][:4], "text": p["text"][:220], "urls": p["urls"][:3], "ts": p["ts"]} for p in flagged[:6]],
            "domains": doms.most_common(6), "accounts": acc, "emotions": emo[:5], "languages": dict(langs)}
