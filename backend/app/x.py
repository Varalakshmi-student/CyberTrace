"""Live X (Twitter) connector using the official X API v2 with an app Bearer Token (public posts only).
- Search:   GET /2/tweets/search/recent   (posts of the last 7 days that match a query)
- Account:  GET /2/users/by/username/:u   then   GET /2/users/:id/tweets   (newest posts of one account)
X's API is paid (pay-per-use credits for new developers), so every request costs money: collect only what you need."""
import json, os, re, threading, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from .config import DATA

CFG_FILE = os.path.join(DATA, "x_config.json")
BASE = os.environ.get("X_API_BASE", "https://api.x.com").rstrip("/")
TWEET_FIELDS = "created_at,public_metrics,author_id,entities,referenced_tweets,in_reply_to_user_id,lang"
USER_FIELDS = "username,name,verified,verified_type,created_at,public_metrics"
EXPANSIONS = "author_id,referenced_tweets.id,referenced_tweets.id.author_id"

class XError(Exception): pass

def _http(url, token, timeout=30):
    """Returns (status, headers, body_text). Separate function so the tests can replace it."""
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token, "User-Agent": "CyberTrace/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace")
    except urllib.error.URLError as e: raise XError(f"Could not reach X ({e.reason}). Check your internet connection.")

def _clean_token(t):
    t = (t or "").strip().strip('"').strip("'")
    if t.lower().startswith("bearer "): t = t[7:].strip()
    return t

def _epoch(s):
    try: return int(datetime.strptime(s.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S.%f%z").timestamp())
    except ValueError:
        try: return int(datetime.strptime(s.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z").timestamp())
        except ValueError: return int(time.time())

def expand_text(t):
    """X wraps every link in a t.co shortener. Replace it with the real destination, otherwise every link would look like a shortened (suspicious) URL."""
    text = t.get("text") or ""
    for u in (t.get("entities") or {}).get("urls", []) or []:
        short, real = u.get("url"), u.get("unwound_url") or u.get("expanded_url")
        if not short: continue
        if real and re.match(r"https?://(www\.)?(twitter|x)\.com/[^/]+/status/\d+/(photo|video)/", real): real = ""      # attached media, not a link
        text = text.replace(short, real or "")
    return re.sub(r"[ \t]+\n", "\n", re.sub(r" {2,}", " ", text)).strip()

class XClient:
    archive = None       # None = not tried yet, True = full-history search works, False = plan lacks it
    def __init__(self): self.lock = threading.Lock(); self.usage = {"posts": 0, "lookups": 0}

    # ---- configuration ----
    def cfg(self):
        try:
            with open(CFG_FILE, encoding="utf-8") as f: return json.load(f)
        except (OSError, ValueError): return {}

    def token(self): return _clean_token(os.environ.get("X_BEARER_TOKEN") or self.cfg().get("bearer_token"))

    def status(self):
        t = self.token()
        return {"installed": True, "configured": bool(t), "hint": ("…" + t[-4:]) if t else None, "from_env": bool(os.environ.get("X_BEARER_TOKEN"))}

    def configure(self, token):
        t = _clean_token(token)
        if len(t) < 30 or " " in t: raise ValueError("That does not look like an X Bearer Token (a long string of letters, digits and symbols). Copy it from the X Developer Console, Keys and tokens.")
        os.makedirs(DATA, exist_ok=True)
        with open(CFG_FILE, "w", encoding="utf-8") as f: json.dump({"bearer_token": t}, f)
        try: os.chmod(CFG_FILE, 0o600)
        except OSError: pass
        return self.status()

    def forget(self):
        try: os.remove(CFG_FILE)
        except OSError: pass
        return self.status()

    # ---- API calls ----
    def _get(self, path, params):
        t = self.token()
        if not t: raise XError("X is not connected yet. Open X setup and paste your Bearer Token.")
        url = BASE + path + "?" + urllib.parse.urlencode(params, safe=",:")
        status, headers, body = _http(url, t)
        try: data = json.loads(body) if body else {}
        except ValueError: data = {"detail": body[:200]}
        if status == 200: return data
        detail = data.get("detail") or data.get("title") or (data.get("errors") or [{}])[0].get("message") or body[:200]
        h = {k.lower(): v for k, v in headers.items()}
        if status == 401: raise XError("X rejected the Bearer Token (401). Copy it again from the Developer Console, or regenerate it.")
        if status == 402: raise XError("Your X API credits are used up (402). Add credits in the X Developer Console, then try again.")
        if status == 403: raise XError(f"X refused this request (403): {detail}. Your X API plan may not include this endpoint, or the app is not attached to a project.")
        if status == 404: raise XError(f"Not found on X (404): {detail}")
        if status == 429:
            reset = h.get("x-rate-limit-reset")
            when = ""
            if reset and reset.isdigit(): when = " Try again after " + datetime.fromtimestamp(int(reset)).strftime("%H:%M") + "."
            raise XError("X rate limit reached (429)." + when)
        raise XError(f"X returned an error ({status}): {detail}")

    def verify(self):
        """Cheap check that the token works: look up one public account."""
        d = self._get("/2/users/by/username/X", {"user.fields": "username"}); self.usage["lookups"] += 1
        if not d.get("data"): raise XError("X answered but returned no data. Check that your app has API access.")
        return {"ok": True, "checked": "@" + d["data"]["username"]}

    def _page(self, path, base, limit, minimum, per=100):
        """Follows pagination until `limit` posts were read (limit 0 = keep going until X has no more). Returns (tweets, users_by_id, referenced_tweets_by_id)."""
        tweets, users, refs, token = [], {}, {}, None
        while not limit or len(tweets) < limit:
            p = dict(base); p["max_results"] = max(minimum, min(per, (limit - len(tweets)) if limit else per))
            if token: p["next_token" if "search" in path else "pagination_token"] = token
            d = self._get(path, p)
            for u in (d.get("includes") or {}).get("users", []): users[u["id"]] = u
            inc = d.get("includes") or {}
            for r in inc.get("tweets", []) or inc.get("posts", []) or []: refs[r["id"]] = r
            got = d.get("data") or []; tweets += got; self.usage["posts"] += len(got)
            token = (d.get("meta") or {}).get("next_token")
            if not got or not token: break
        return (tweets[:limit] if limit else tweets), users, refs

    # ---- turning X data into CyberTrace posts ----
    @staticmethod
    def to_posts(tweets, users, refs, label):
        out = []
        for t in tweets:
            u = users.get(t.get("author_id"), {}); name = u.get("username") or ("user" + str(t.get("author_id", "")))
            m = t.get("public_metrics") or {}
            fwd_from = reply_to = None
            for r in (t.get("referenced_tweets") or t.get("referenced_posts") or []):
                if r.get("type") in ("retweeted", "quoted") and not fwd_from:
                    a = users.get((refs.get(r["id"]) or {}).get("author_id"), {}).get("username"); fwd_from = a or None
                elif r.get("type") == "replied_to": reply_to = "x:" + r["id"]
            vt = u.get("verified_type")
            verified = vt in ("business", "government") if vt else bool(u.get("verified"))     # paid "blue" checks do not count as official
            text = expand_text(t)
            if not text: continue
            out.append({"id": "x:" + t["id"], "channel": label, "author": name, "ts": _epoch(t.get("created_at", "")), "text": text,
                        "views": int(m.get("impression_count") or m.get("like_count") or 0), "forwards": int(m.get("retweet_count") or 0) + int(m.get("quote_count") or 0),
                        "fwd_from": fwd_from, "reply_to": reply_to, "verified": verified})
        return out

    def collect_one(self, target, limit):
        target = target.strip()
        if target.startswith("@") and re.fullmatch(r"@\w{1,15}", target):
            name = target[1:]
            ud = self._get("/2/users/by/username/" + name, {"user.fields": USER_FIELDS}); self.usage["lookups"] += 1
            if not ud.get("data"): raise XError(f"No X account named {target}.")
            tw, users, refs = self._page(f"/2/users/{ud['data']['id']}/tweets", {"tweet.fields": TWEET_FIELDS, "expansions": EXPANSIONS, "user.fields": USER_FIELDS}, limit, 5)
            users[ud["data"]["id"]] = ud["data"]; label = "@" + ud["data"]["username"]
        else:
            q = target.lstrip("@") if target.startswith("@") else target
            base = {"query": q, "tweet.fields": TWEET_FIELDS, "expansions": EXPANSIONS, "user.fields": USER_FIELDS}
            tw = None
            if self.archive is not False:        # try the full history first; fall back to the last 7 days if the X plan does not include it
                try: tw, users, refs = self._page("/2/tweets/search/all", base, limit, 10, per=500); self.archive = True
                except XError as e:
                    if "(403)" not in str(e) and "(401)" not in str(e) and "(404)" not in str(e): raise
                    self.archive = False; self.usage["note"] = "Your X plan does not include full history search, so only the last 7 days were searched."
            if tw is None: tw, users, refs = self._page("/2/tweets/search/recent", base, limit, 10)
            label = "search: " + q
        return self.to_posts(tw, users, refs, label[:80])

    def collect(self, targets, limit):
        limit = max(0, int(limit)); self.usage = {"posts": 0, "lookups": 0}; out, seen = [], set()
        for t in targets:
            for p in self.collect_one(t, limit):
                if p["id"] not in seen: seen.add(p["id"]); out.append(p)
        if not out: raise XError("X returned no posts for that search or account (it may be empty or protected, or your X plan only searches the last 7 days).")
        return out

_inst = None
def get():
    global _inst
    if _inst is None: _inst = XClient()
    return _inst
