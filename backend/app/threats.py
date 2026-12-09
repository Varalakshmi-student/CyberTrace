"""Cyber-threat indicators. Everything is a transparent rule with reasons; scores are indicators for analyst review, not proof."""
import re, math, statistics
from collections import Counter, defaultdict
from urllib.parse import urlparse
from .nlp import words, URL_RE

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "shorturl.at", "ow.ly"}
RISKY_TLD = {"xyz", "top", "click", "tk", "ml", "ga", "cf", "gq", "icu", "work", "support", "live"}
BRANDS = ["paypal", "amazon", "google", "microsoft", "binance", "sbi", "hdfc", "icici", "paytm", "telegram", "whatsapp", "netflix", "apple", "instagram"]
URGENCY = ["urgent", "immediately", "within 24 hours", "last chance", "act now", "limited time", "expires today", "verify now", "account suspended", "blocked"]
CRED = ["password", "otp", "seed phrase", "private key", "cvv", "pin ", "login", "verify your account", "kyc"]
SCAM = ["giveaway", "double your", "guaranteed profit", "investment plan", "send 0.", "airdrop", "free crypto", "claim your prize", "lottery", "work from home earn"]
BREACH = ["data breach", "database leaked", "leaked database", "dump", "ransomware", "exploit", "zero-day", "credentials leaked", "hacked", "0day"]
RUMOUR = ["rumour", "rumor", "not confirmed", "reports claim", "anyone verified", "leaked"]
OFFICIAL = ["hdfcbank.com", "icicibank.com", "sbi.co.in", "onlinesbi.sbi", "paytm.com", "google.com", "amazon.in", "amazon.com", "paypal.com",
            "microsoft.com", "netflix.com", "apple.com", "instagram.com", "whatsapp.com", "telegram.org", "t.me", "binance.com"]
# Scam wording in other languages (Hindi, romanised Hindi, Spanish, French, German, Portuguese). URLs are checked the same for every language.
URGENCY_ML = ["तुरंत", "जल्दी करें", "अभी करें", "turant", "jaldi karo", "abhi karo", "khata band", "ahora mismo", "cuenta suspendida", "dernière chance",
              "compte suspendu", "sofort handeln", "konto gesperrt", "conta suspensa", "última chance"]
CRED_ML = ["ओटीपी", "पासवर्ड", "पिन नंबर", "contraseña", "mot de passe", "passwort", "senha", "verifica tu cuenta", "vérifiez votre compte", "bestätigen sie ihr konto"]
SCAM_ML = ["इनाम", "लॉटरी", "मुफ्त", "जीत गए", "inaam", "lottery jeet", "paise double", "has ganado", "premio gratis", "vous avez gagné", "cadeau gratuit",
           "gewinnspiel", "sie haben gewonnen", "você ganhou", "prêmio grátis"]
IMPERSON = re.compile(r"(official|support|admin|helpdesk|security team|customer care)", re.I)

def lev(a, b):
    if abs(len(a) - len(b)) > 3: return 9
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j-1] + 1, prev[j-1] + (ca != cb)))
        prev = cur
    return prev[-1]

def score_url(u):
    """URL indicators: look-alike domains, raw IPs, missing HTTPS, shorteners, risky endings, punycode."""
    host = (urlparse(u).hostname or "").lower().removeprefix("www.")
    pts, why = 0, []
    parts = host.split(".")
    if u.lower().startswith("http://"): pts += 10; why.append("Link is not HTTPS")
    if host in SHORTENERS: pts += 20; why.append(f"URL shortener ({host}) hides the destination")
    if parts and parts[-1] in RISKY_TLD: pts += 20; why.append(f"Frequently abused domain ending .{parts[-1]}")
    if re.fullmatch(r"[\d.]+", host): pts += 30; why.append("Raw IP address instead of a domain")
    if "xn--" in host: pts += 25; why.append("Punycode (look-alike characters) domain")
    if host.count("-") >= 2: pts += 10; why.append("Many hyphens in domain")
    core = parts[-2] if len(parts) >= 2 else host
    norm = core.translate(str.maketrans("0135", "oles"))
    if host not in SHORTENERS and not any(host == d or host.endswith('.' + d) for d in OFFICIAL):
        for b in BRANDS:
            if core == b: continue
            close = len(norm) >= 5 and lev(norm, b) <= (1 if len(b) <= 5 else 2)
            if close or norm.startswith(b) or norm.split("-")[0] == b or (b in norm and len(b) >= 4):
                pts += 35; why.append(f"Looks like a fake of '{b}'"); break
    return min(pts, 70), why, host

def assess_post(p):
    """Adds risk, risk_level, reasons to a post dict (needs p['text'], p['author'], p['verified'])."""
    t = p.get("text", ""); low = t.lower()
    urls = URL_RE.findall(t); risk = 0; reasons = []; best = 0
    for u in urls:
        pts, why, _ = score_url(u)
        best = max(best, pts); reasons += why
    risk += best
    def hit(lst, pts, msg):
        nonlocal risk
        h = [x for x in lst if x in low]
        if h: risk += pts; reasons.append(f'{msg}: "{h[0]}"')
    hit(URGENCY, 15, "Urgency pressure"); hit(CRED, 20, "Asks for credentials/secrets"); hit(SCAM, 25, "Scam pattern")
    hit(URGENCY_ML, 15, "Urgency pressure (other language)"); hit(CRED_ML, 20, "Asks for credentials/secrets (other language)"); hit(SCAM_ML, 25, "Scam pattern (other language)")
    hit(BREACH, 15, "Breach/attack claim (verify source)")
    if any(b in low for b in BREACH) and any(x in low for x in RUMOUR):
        risk += 20; reasons.append("Unconfirmed breach rumour wording")
    if IMPERSON.search(p.get("author", "")) and not p.get("verified"):
        risk += 15; reasons.append("Unverified account name imitates official/support")
    p["risk"] = min(100, risk)
    p["risk_level"] = "high" if risk >= 60 else "medium" if risk >= 30 else "low"
    p["reasons"] = list(dict.fromkeys(reasons))
    return p

def shingles(t, k=3):
    w = words(re.sub(r"https?://\S+", "", t))
    return {" ".join(w[i:i+k]) for i in range(max(1, len(w) - k + 1))} if w else set()

def coordination(posts, window=1800, thr=.7):
    """3+ different accounts posting near-identical text within `window` seconds (Jaccard on word shingles)."""
    items = sorted([(p, shingles(p["text"])) for p in posts if len(words(p["text"])) >= 5], key=lambda x: x[0]["ts"])
    groups, used = [], set()
    for i, (a, sa) in enumerate(items):
        if a["id"] in used: continue
        g = [a]
        for b, sb in items[i+1:]:
            if b["ts"] - a["ts"] > window: break
            if b["author"] != a["author"] and sa and sb and len(sa & sb) / len(sa | sb) >= thr: g.append(b)
        if len({x["author"] for x in g}) >= 3:
            used |= {x["id"] for x in g}
            groups.append({"posts": [x["id"] for x in g], "authors": sorted({x["author"] for x in g}),
                           "sample": a["text"][:140], "span_min": round((g[-1]["ts"] - g[0]["ts"]) / 60, 1)})
    return groups

def bot_scores(posts, min_posts=6):
    """Bot-like behaviour per account: machine-regular timing, repeated own text, link-only posting, bursts."""
    by = defaultdict(list)
    for p in posts: by[p["author"]].append(p)
    out = []
    for a, ps in by.items():
        if len(ps) < min_posts: continue
        ps.sort(key=lambda p: p["ts"]); ts = [p["ts"] for p in ps]
        gaps = [b - c for b, c in zip(ts[1:], ts[:-1]) if b - c > 0]
        pts, why = 0, []
        if len(gaps) >= 4:
            m = statistics.mean(gaps); cv = statistics.pstdev(gaps) / m if m else 9
            if cv < 0.15: pts += 40; why.append(f"Posts at machine-regular intervals (~{round(m/60)} min apart)")
        sh = [frozenset(shingles(p["text"])) for p in ps]
        dup = sum(1 for i, s in enumerate(sh) if s and any(s == x for x in sh[:i])) / len(ps)
        if dup >= .5: pts += 30; why.append(f"{round(dup*100)}% of its posts repeat its own earlier text")
        link = sum(1 for p in ps if URL_RE.search(p["text"])) / len(ps)
        if link >= .8: pts += 20; why.append(f"{round(link*100)}% of posts are mostly links")
        hours = Counter(t // 3600 for t in ts)
        if hours and max(hours.values()) >= 30: pts += 20; why.append("Burst of 30+ posts in one hour")
        if pts >= 40: out.append({"author": a, "posts": len(ps), "bot_score": min(100, pts), "reasons": why})
    return sorted(out, key=lambda x: -x["bot_score"])

def impersonation(posts):
    """Account names that nearly copy another account's name seen in the same data, or imitate 'official/support'."""
    names = sorted({p["author"] for p in posts}); verified = {p["author"] for p in posts if p.get("verified")}
    out = []
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().translate(str.maketrans("1l|0", "iloo")))
    vol = Counter(p["author"] for p in posts)
    for i, a in enumerate(names):
        for b in names[i+1:]:
            series = lambda s: re.sub(r"[_\-\s]*\d+$", "", s)       # PrizeHub_01 / PrizeHub_02 are a numbered series, not imitation
            if series(a) == series(b) and series(a) != a: continue
            if a != b and len(a) >= 6 and (norm(a) == norm(b) or lev(norm(a), norm(b)) <= 1):
                src, cp = (a, b) if vol[a] >= vol[b] else (b, a)
                out.append({"account": cp, "imitates": src, "reason": f"Name is almost identical to '{src}'"})
        if IMPERSON.search(a) and a not in verified:
            out.append({"account": a, "imitates": "an official/support service", "reason": "Unverified name claims to be official/support"})
    return out
