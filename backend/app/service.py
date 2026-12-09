"""Application logic shared by the API: storage, analysis, reports, evidence."""
import json, re, time, threading, weakref
from . import analytics, evaluation, export, threats, telegram as tg
from .chain import canonical, sha256_hex, pick_chain
from .db import DB
from .nlp import NLP, URL_RE
from .lang import detect_language

TAG_RE = re.compile(r"#(\w+)"); MENTION_RE = re.compile(r"@(\w{4,})")
EV_FIELDS = ["id", "channel", "author", "ts", "text", "views", "forwards", "fwd_from", "reply_to"]

from . import privacy

class Service:
    """One platform's live data ("telegram" or "x"). Platforms share the database and the AI models but never mix their data."""
    LABEL = {"telegram": "Telegram", "x": "X"}
    @property
    def label(self): return self.LABEL[self.platform]
    _all = weakref.WeakSet()

    def __init__(self, db=None, nlp=None, scheduler=True, platform="telegram"):
        self.platform = platform
        self.db = db or DB(); self.nlp = nlp or NLP(); self._cache = None; self._eval = None; Service._all.add(self)
        self.notifier = lambda text: tg.get().send_to_me(text)      # both platforms alert your own Telegram Saved Messages
        self.collector = (lambda targets, limit: tg.get().collect(targets, limit)) if platform == "telegram" else None
        if platform == "telegram": self._drop_legacy_sample()
        self._bg = self.nlp.start_background_load(on_ready=self.reanalyze_all)
        if scheduler: threading.Thread(target=self._scheduler_loop, daemon=True).start()

    # ---------- scheduled collection ----------
    DEFAULT_SCHEDULE = {"enabled": False, "channels": "", "limit": 100, "minutes": 30}

    def schedule(self):
        cfg = {**self.DEFAULT_SCHEDULE, **json.loads(self.db.get_meta(self._k("schedule"), "{}"))}
        last = float(self.db.get_meta(self._k("schedule_last"), "0") or 0)
        return {**cfg, "last_run": int(last) or None, "next_run": int(last + cfg["minutes"] * 60) if cfg["enabled"] and last else None,
                "error": self.db.get_meta(self._k("schedule_error"), "") or None}

    def set_schedule(self, enabled, channels, limit, minutes):
        channels = (channels or "").strip(); limit = int(limit); minutes = int(minutes)
        if enabled and not [c for c in re.split(r"[,\n]+", channels) if c.strip()]: raise ValueError("Enter at least one channel to collect automatically.")
        if minutes < 1: raise ValueError("Interval must be at least 1 minute.")
        if limit < 0: raise ValueError("Number of messages cannot be negative (0 means all).")
        self.db.set_meta(self._k("schedule"), json.dumps({"enabled": bool(enabled), "channels": channels, "limit": limit, "minutes": minutes}))
        if enabled: self.db.set_meta(self._k("schedule_last"), "0")
        self.db.set_meta(self._k("schedule_error"), ""); self.log("schedule", "automatic collection ON" if enabled else "automatic collection OFF"); return self.schedule()

    def run_schedule_once(self, now=None):
        """Collect the scheduled channels if the interval has passed. Returns the number of messages collected, or None if nothing ran."""
        cfg = self.schedule(); now = time.time() if now is None else now
        if not cfg["enabled"] or now - float(self.db.get_meta(self._k("schedule_last"), "0") or 0) < cfg["minutes"] * 60: return None
        self.db.set_meta(self._k("schedule_last"), str(now))
        try:
            targets = [c.strip() for c in re.split(r"[,\n]+", cfg["channels"]) if c.strip()]
            n = self.ingest(self.collector(targets, cfg["limit"])); self.db.set_meta(self._k("schedule_error"), ""); self.log("scheduled collect", f"{n} messages from {len(targets)} chat(s)")
            try: self.notify_new_alerts()
            except Exception: pass
            return n
        except Exception as e:
            self.db.set_meta(self._k("schedule_error"), f"{type(e).__name__}: {e}"); return None

    def _scheduler_loop(self):
        while True:
            time.sleep(30)
            try: self.run_schedule_once()
            except Exception: pass
            try: self.purge_old()
            except Exception: pass

    def reanalyze_all(self):
        """Called when the AI models are ready: re-score every stored post with them."""
        rows = self.db.all("SELECT id, text, analysis FROM posts")
        for i in range(0, len(rows), 32):
            batch = rows[i:i + 32]; res = self.nlp.analyze([r["text"] for r in batch])
            for r, x in zip(batch, res):
                a = json.loads(r["analysis"] or "{}"); a.update(x)
                self.db.run("UPDATE posts SET analysis=? WHERE id=?", (json.dumps(a, ensure_ascii=False), r["id"]))
        for sv in list(Service._all): sv._cache = None; sv._eval = None

    # ---------- data ----------
    def dataset(self): return self.platform       # live data only; the app has no sample data

    def _k(self, key):
        """Settings that belong to one platform (schedule, notifications) are stored under a platform-specific key."""
        return key if self.platform == "telegram" else f"{self.platform}_{key}"

    def _drop_legacy_sample(self):
        """Older versions stored simulated posts. Remove them (and evidence made from them) once."""
        ids = [r["id"] for r in self.db.all("SELECT id FROM posts WHERE source='sample'")]
        if ids:
            self.db.run("DELETE FROM posts WHERE source='sample'")
            for i in ids: self.db.run("DELETE FROM evidence WHERE post_id=?", (i,))
            self.db.set_meta("dataset", "telegram"); self.log("sample data removed", f"{len(ids)} simulated posts")

    def ingest(self, posts, source=None):
        source = source or self.platform
        texts = [p["text"] for p in posts]; res = self.nlp.analyze(texts) if texts else []
        from .nlp import script_lang
        from .lang import detect_language
        rows = []
        for p, r in zip(posts, res):
            a = {**r, "lang": script_lang(p["text"]), "language": detect_language(p["text"]), "urls": URL_RE.findall(p["text"]),
                 "hashtags": [h.lower() for h in TAG_RE.findall(p["text"])], "mentions": [m.lower() for m in MENTION_RE.findall(p["text"])]}
            rows.append((p["id"], source, p.get("channel") or p["author"], p["author"], int(p["ts"]), p["text"], int(p.get("views") or 0),
                         int(p.get("forwards") or 0), p.get("fwd_from"), p.get("reply_to"), 1 if p.get("verified") else 0, json.dumps(a, ensure_ascii=False)))
        self.db.many("""INSERT INTO posts(id,source,channel,author,ts,text,views,forwards,fwd_from,reply_to,verified,analysis)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                        ON CONFLICT (id) DO UPDATE SET views=excluded.views, forwards=excluded.forwards, analysis=excluded.analysis""", rows)
        self._cache = None
        if source == self.platform: self.purge_old()
        return len(rows)

    def posts(self, days=0, channels=()):
        """days > 0: only the last N days of the dataset (counted back from its newest post). channels: only these accounts."""
        out = []
        for r in self.db.all("SELECT * FROM posts WHERE source=? ORDER BY ts", (self.dataset(),)):
            a = json.loads(r.pop("analysis") or "{}"); r["verified"] = bool(r["verified"]); r.update(a); r.setdefault("language", detect_language(r["text"])); out.append(r)
        if channels: keep = set(channels); out = [p for p in out if p["author"] in keep or p.get("channel") in keep]
        if days and out: cut = max(p["ts"] for p in out) - int(days) * 86400; out = [p for p in out if p["ts"] >= cut]
        return out

    def filters_info(self):
        rows = self.db.all("SELECT author, COUNT(*) AS n FROM posts WHERE source=? GROUP BY author ORDER BY n DESC", (self.dataset(),))
        span = self.db.one("SELECT MIN(ts) AS a, MAX(ts) AS b FROM posts WHERE source=?", (self.dataset(),)) or {}
        chats = self.db.all("SELECT channel, COUNT(*) AS n, MAX(ts) AS last FROM posts WHERE source=? GROUP BY channel ORDER BY last DESC", (self.dataset(),))
        return {"channels": rows, "chats": chats, "first_ts": span.get("a"), "last_ts": span.get("b")}

    def report(self, days=0, channels=()):
        n = self.db.one("SELECT COUNT(*) AS c FROM posts WHERE source=?", (self.dataset(),))["c"]
        key = (self.dataset(), n, int(days or 0), tuple(sorted(channels)))
        if not self._cache or self._cache[0] != key: self._cache = (key, analytics.build_report(self.posts(days, channels)))
        return self._cache[1]

    def summary(self, days=0, channels=()):
        """The detailed analysis shown after pressing Analyze (and on the Report page)."""
        rep = self.report(days, channels); return analytics.insights(rep, self.posts(days, channels))

    def search(self, q="", label="", limit=200, days=0, channels=()):
        q = q.lower(); ps = []
        for p in self.posts(days, channels):
            threats.assess_post(p)
            if q and q not in p["text"].lower() and q not in p["author"].lower(): continue
            if label and label not in (p["sentiment_label"], p["risk_level"]): continue
            ps.append(p)
        return sorted(ps, key=lambda p: -p["ts"])[:limit]

    # ---------- accuracy, export, notifications ----------
    def evaluation(self):
        key = (self.nlp.state, self.nlp.info.get("engine"), self.nlp.multi is not None)
        if not self._eval or self._eval[0] != key:
            self._eval = (key, evaluation.run(self.nlp))
        return self._eval[1]

    def _out(self, x): return privacy.mask(x) if self.hide_text() else x

    def export_csv(self, kind, days=0, channels=()):
        if kind == "alerts": return export.alerts_csv(self._out(self.report(days, channels)))
        if kind == "flagged": return export.flagged_csv(self._out(self.report(days, channels)))
        if kind == "evidence": return export.evidence_csv(self.evidence())
        raise ValueError("unknown export")

    def export_report(self, health, days=0, channels=()): return export.report_html(self._out(self.report(days, channels)), health, self.evidence(), self.evaluation())

    def notify_enabled(self): return self.db.get_meta(self._k("notify"), "0") == "1"
    def set_notify(self, on): self.db.set_meta(self._k("notify"), "1" if on else "0")

    def notify_new_alerts(self):
        """Send NEW high-severity alerts to your Telegram Saved Messages (each alert is sent once)."""
        if not self.notifier or not self.notify_enabled(): return 0
        sent = set(json.loads(self.db.get_meta(self._k("notified"), "[]")))
        new = [a for a in self.report()["alerts"] if a["severity"] == "high" and f'{a["type"]}:{a["ref"]}' not in sent]
        if not new: return 0
        text = f"CyberTrace alert ({self.label})\n" + "\n".join(f"- {a['title']}: {a['detail']}" for a in new[:10])
        self.notifier(text)
        sent |= {f'{a["type"]}:{a["ref"]}' for a in new}
        self.db.set_meta(self._k("notified"), json.dumps(sorted(sent)[-500:]))
        return len(new)

    # ---------- privacy settings, retention, activity log ----------
    def privacy_settings(self):
        return {"retention_days": int(self.db.get_meta("retention_days", "0") or 0), "hide_text": self.db.get_meta("hide_text", "0") == "1"}

    def hide_text(self): return self.db.get_meta("hide_text", "0") == "1"

    def set_privacy(self, retention_days, hide_text):
        d = int(retention_days)
        if not 0 <= d <= 3650: raise ValueError("Keep-days must be between 0 (off) and 3650.")
        self.db.set_meta("retention_days", str(d)); self.db.set_meta("hide_text", "1" if hide_text else "0"); self._cache = None
        self.log("settings", f"auto-delete after {d} days" if d else "auto-delete off"); self.log("settings", "message text hidden" if hide_text else "message text shown")
        self.purge_old(); return self.privacy_settings()

    def purge_old(self, now=None):
        """Delete collected Telegram messages older than the keep-days setting (by message date). Returns how many were removed."""
        d = self.privacy_settings()["retention_days"]
        if not d: return 0
        cut = int((time.time() if now is None else now) - d * 86400)
        n = self.db.one("SELECT COUNT(*) AS c FROM posts WHERE source=? AND ts < ?", (self.platform, cut))["c"]
        if n:
            self.db.run("DELETE FROM posts WHERE source=? AND ts < ?", (self.platform, cut)); self._cache = None
            self.log("auto-delete", f"{n} messages older than {d} days removed")
        return n

    def log(self, action, detail=""):
        """Activity log (what happened and when; never message text)."""
        try:
            self.db.run("INSERT INTO activity(ts, action, detail, seq) VALUES(?,?,?,?)", (int(time.time()), action, (("X · " if self.platform == "x" else "") + str(detail))[:300], time.time_ns()))
            self.db.run("DELETE FROM activity WHERE seq < (SELECT MIN(seq) FROM (SELECT seq FROM activity ORDER BY seq DESC LIMIT 1000) t)")
        except Exception: pass

    def activity(self, limit=200): return self.db.all("SELECT ts, action, detail FROM activity ORDER BY seq DESC LIMIT ?", (int(limit),))
    def clear_activity(self): self.db.run("DELETE FROM activity"); self.log("activity log", "cleared")

    # ---------- privacy: delete collected live data ----------
    def delete_chat(self, channel):
        """Removes the stored posts of ONE chat / search / account on this platform (evidence records are kept)."""
        n = self.db.one("SELECT COUNT(*) AS c FROM posts WHERE source=? AND channel=?", (self.platform, channel))["c"]
        self.db.run("DELETE FROM posts WHERE source=? AND channel=?", (self.platform, channel)); self._cache = None
        self.log("delete", f"removed {n} items of {channel}"[:200]); return {"deleted": n}

    def delete_live_data(self, include_evidence=False):
        """Removes every collected Telegram post.
        include_evidence=True also removes stored evidence records for posts that no longer exist (they contain the post text).
        The chain keeps only anonymous hashes, which cannot be turned back into text."""
        n = self.db.one("SELECT COUNT(*) AS c FROM posts WHERE source=?", (self.platform,))["c"]
        self.db.run("DELETE FROM posts WHERE source=?", (self.platform,))
        ev = 0
        if include_evidence:
            ev = self.db.one("SELECT COUNT(*) AS c FROM evidence WHERE post_id NOT IN (SELECT id FROM posts)")["c"]
            self.db.run("DELETE FROM evidence WHERE post_id NOT IN (SELECT id FROM posts)")
        self.db.set_meta(self._k("notified"), "[]"); self._cache = None
        self.log("data deleted", f"{n} messages" + (f" and {ev} evidence records" if include_evidence else ""))
        return {"posts_deleted": n, "evidence_deleted": ev}

    # ---------- evidence ----------
    def chain(self): return pick_chain(self.db)

    def restore_chain(self):
        """Hardhat keeps its chain in memory, so a node restart wipes it. Replay the ORIGINAL hashes recorded at anchoring time
        onto the new contract, in order. Evidence changed since then still mismatches, so tampering is not hidden."""
        ch = self.chain()
        if getattr(ch, "name", "") != "hardhat": return 0
        rows = self.db.all("SELECT * FROM evidence WHERE chain != ? AND chain != 'local' ORDER BY chain_index, created", (ch.label(),))
        n = 0
        for r in rows:
            try: res = ch.store(r["sha256"])
            except Exception: continue
            self.db.run("UPDATE evidence SET chain=?, chain_index=?, tx=? WHERE post_id=?", (ch.label(), res["index"], res["tx"], r["post_id"])); n += 1
        return n

    def add_evidence(self, post_id):
        self.restore_chain()
        ex = self.db.one("SELECT * FROM evidence WHERE post_id=?", (post_id,))
        if ex: return {"status": "already stored", "sha256": ex["sha256"]}
        p = self.db.one("SELECT * FROM posts WHERE id=?", (post_id,))
        if not p: raise ValueError("Post not found")
        js = canonical({k: p.get(k) for k in EV_FIELDS}); h = sha256_hex(js); ch = self.chain(); res = ch.store(h)
        self.db.run("INSERT INTO evidence(post_id,evidence_json,sha256,chain,chain_index,tx,created,source) VALUES(?,?,?,?,?,?,?,?)",
                    (post_id, js, h, ch.label(), res["index"], res["tx"], int(time.time()), p.get("source") or self.platform))
        self.log("evidence", f"post {post_id} hashed")
        return {"status": "stored", "sha256": h, "index": res["index"], "chain": ch.label(), "tx": res["tx"]}

    def evidence(self):
        restored = self.restore_chain(); ch = self.chain(); items = []; ok_all = True
        for e in self.db.all("SELECT * FROM evidence WHERE COALESCE(source, 'telegram')=? ORDER BY created, chain_index, post_id", (self.platform,)):
            status, detail = "VALID", "Re-hashed evidence matches the hash on the chain"
            now_hash = sha256_hex(e["evidence_json"])
            if e["chain"] != ch.label():
                status, detail = "UNVERIFIABLE", "Stored on a different chain (the Hardhat node was restarted or the backend changed)"
            else:
                rec = ch.get(e["chain_index"])
                if rec is None: status, detail = "TAMPERED", "Chain record is missing"
                else:
                    on_chain, link_ok = rec
                    if not link_ok: status, detail = "TAMPERED", "Chain links are broken"
                    elif on_chain != e["sha256"]: status, detail = "TAMPERED", "Hash on chain differs from the stored hash"
                    elif now_hash != on_chain: status, detail = "TAMPERED", "Stored evidence was changed after it was hashed"
            if status == "TAMPERED": ok_all = False
            items.append({"post_id": e["post_id"], "sha256": e["sha256"], "recomputed": now_hash, "chain": e["chain"], "index": e["chain_index"],
                          "tx": e["tx"], "status": status, "detail": detail, "evidence": json.loads(e["evidence_json"])})
        return {"valid": ok_all, "chain": ch.info(), "items": items, "restored": restored}

    def reanchor(self, post_id):
        """After the chain was reset, hash the CURRENT stored evidence again and store it on the current chain.
        This trusts the database content as it is now, so use it only when you know it was not changed."""
        e = self.db.one("SELECT * FROM evidence WHERE post_id=?", (post_id,))
        if not e: raise ValueError("No stored evidence for that post")
        ch = self.chain()
        if e["chain"] == ch.label(): return {"status": "already on the current chain"}
        h = sha256_hex(e["evidence_json"]); res = ch.store(h)
        self.db.run("UPDATE evidence SET sha256=?, chain=?, chain_index=?, tx=?, created=? WHERE post_id=?", (h, ch.label(), res["index"], res["tx"], int(time.time()), post_id))
        return {"status": "re-anchored", "chain": ch.label(), "index": res["index"]}

    def tamper(self, post_id):
        e = self.db.one("SELECT * FROM evidence WHERE post_id=?", (post_id,))
        if not e: raise ValueError("No stored evidence for that post")
        d = json.loads(e["evidence_json"]); d["text"] += " [edited]"
        self.db.run("UPDATE evidence SET evidence_json=? WHERE post_id=?", (canonical(d), post_id))

    def restore(self, post_id):
        p = self.db.one("SELECT * FROM posts WHERE id=?", (post_id,))
        if not p: raise ValueError("Original post not found")
        self.db.run("UPDATE evidence SET evidence_json=? WHERE post_id=?", (canonical({k: p.get(k) for k in EV_FIELDS}), post_id))
