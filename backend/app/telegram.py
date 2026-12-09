"""Live Telegram collection with the official Telegram API (Telethon).
Telethon needs:  python -m pip install telethon   (run.bat does this for you)
Credentials: api_id + api_hash from https://my.telegram.org -> API development tools."""
import asyncio, threading, os, json, re, hashlib

from .config import DATA, CFG as APP
from . import secure
CFG = os.path.join(DATA, "telegram_config.json")
SESSION = os.path.join(DATA, "telegram_session")
ENC = os.path.join(DATA, "telegram_session.enc")          # used only when SESSION_PASSPHRASE is set

try:
    import telethon
    from telethon import TelegramClient
    from telethon.errors import SessionPasswordNeededError, FloodWaitError, PhoneCodeInvalidError, PhoneCodeExpiredError
    INSTALLED = True
except Exception:
    INSTALLED = False

class TG:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        self.client = None; self.phone = None; self.hash = None; self.names = {}

    def run(self, coro, timeout=180):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    @staticmethod
    def need():
        if not INSTALLED: raise ValueError("Telethon is not installed. Run:  python -m pip install telethon")

    def cfg(self):
        try: return json.load(open(CFG))
        except Exception: return {}

    async def _client(self):
        c = self.cfg()
        if not c.get("api_id"): raise ValueError("Save your api_id and api_hash first.")
        if self.client is None:
            if APP.SESSION_PASSPHRASE:                                  # encrypted login: kept in memory, saved encrypted
                from telethon.sessions import StringSession
                s = secure.decrypt(open(ENC, "rb").read(), APP.SESSION_PASSPHRASE) if os.path.exists(ENC) else ""
                self.client = TelegramClient(StringSession(s), int(c["api_id"]), c["api_hash"])
            else:
                self.client = TelegramClient(SESSION, int(c["api_id"]), c["api_hash"])
        if not self.client.is_connected(): await self.client.connect()
        return self.client

    def _persist(self, cl):
        """Save the login encrypted (only when SESSION_PASSPHRASE is set)."""
        if APP.SESSION_PASSPHRASE:
            with open(ENC, "wb") as f: f.write(secure.encrypt(cl.session.save(), APP.SESSION_PASSPHRASE))

    @staticmethod
    def session_info():
        try: import cryptography; has = True
        except Exception: has = False
        return {"passphrase_set": bool(APP.SESSION_PASSPHRASE), "encrypted_file": os.path.exists(ENC), "plain_file": os.path.exists(SESSION + ".session"), "cryptography_installed": has}

    def status(self):
        if not INSTALLED: return {"installed": False}
        c = self.cfg(); out = {"installed": True, "configured": bool(c.get("api_id")), "authorized": False}
        if out["configured"]:
            async def f():
                cl = await self._client(); ok = await cl.is_user_authorized()
                if ok and APP.SESSION_PASSPHRASE and not os.path.exists(ENC): self._persist(cl)
                me = await cl.get_me() if ok else None
                return ok, (me.first_name if me else None)
            try: out["authorized"], out["name"] = self.run(f(), 30)
            except Exception as e: out["error"] = str(e)
        return out

    def configure(self, api_id, api_hash):
        self.need()
        if not str(api_id).strip().isdigit() or not re.fullmatch(r"[0-9a-fA-F]{32}", api_hash.strip()):
            raise ValueError("api_id must be a number and api_hash a 32-character hex string (from my.telegram.org).")
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        json.dump({"api_id": int(api_id), "api_hash": api_hash.strip()}, open(CFG, "w"))
        self.client = None
        return {"ok": True}

    def send_code(self, phone):
        self.need()
        async def f():
            cl = await self._client()
            self.phone = phone.strip(); r = await cl.send_code_request(self.phone); self.hash = r.phone_code_hash
        try: self.run(f())
        except FloodWaitError as e: raise ValueError(f"Telegram says wait {e.seconds} seconds before asking for another code.")
        return {"ok": True}

    def sign_in(self, code, password=""):
        self.need()
        async def f():
            cl = await self._client()
            try:
                await cl.sign_in(self.phone, code.strip(), phone_code_hash=self.hash)
            except SessionPasswordNeededError:
                if not password: return "password"
                await cl.sign_in(password=password)
            self._persist(cl)
            return "ok"
        try: r = self.run(f())
        except (PhoneCodeInvalidError, PhoneCodeExpiredError): raise ValueError("That code is wrong or expired. Request a new one.")
        return {"result": r}

    def logout(self):
        self.need()
        async def f():
            cl = await self._client()
            if await cl.is_user_authorized(): await cl.log_out()
            self.client = None
        self.run(f())
        for ext in (".session", ".session-journal", ".enc"):
            try: os.remove(SESSION + ext)
            except OSError: pass
        return {"ok": True}

    @staticmethod
    def _name(ent, fallback=""):
        """Display name used both in the chat list and as the 'channel' of collected posts (so they match)."""
        n = getattr(ent, "title", None) or " ".join(x for x in (getattr(ent, "first_name", None), getattr(ent, "last_name", None)) if x)
        return n or getattr(ent, "username", None) or str(fallback)

    def dialogs(self, include_all=False, limit=500):
        """include_all=False: channels and groups only (old behaviour). include_all=True: every chat, including contacts and bots."""
        self.need(); limit = max(1, min(int(limit), 1000))
        async def f():
            cl = await self._client(); out = []
            async for d in cl.iter_dialogs(limit=limit if include_all else 100):
                e = d.entity
                if d.is_channel or d.is_group:
                    kind = "channel" if getattr(e, "broadcast", False) else "group"
                elif include_all and d.is_user and not getattr(e, "is_self", False) and not getattr(e, "deleted", False):
                    kind = "bot" if getattr(e, "bot", False) else "contact"
                else: continue
                out.append({"id": d.id, "title": self._name(e, d.id), "kind": kind, "username": getattr(e, "username", None), "unread": d.unread_count or 0})
            return out
        return self.run(f())

    async def _fwd_name(self, cl, m):
        f = m.fwd_from
        if not f: return None
        if f.from_name: return f.from_name
        if f.from_id:
            k = str(f.from_id)
            if k not in self.names:
                try: e = await cl.get_entity(f.from_id); self.names[k] = getattr(e, "title", None) or "user_" + hashlib.sha256(k.encode()).hexdigest()[:6]
                except Exception: self.names[k] = "unknown_source"
            return self.names[k]
        return None

    def send_to_me(self, text):
        """Send a message to your own Telegram 'Saved Messages' (used for alert notifications)."""
        self.need()
        async def f():
            cl = await self._client()
            if not await cl.is_user_authorized(): raise ValueError("Not logged in to Telegram yet.")
            await cl.send_message("me", text[:4000])
        self.run(f()); return {"ok": True}

    def collect(self, targets, limit=100):
        """targets: list of channel usernames / links / numeric ids. Returns post dicts for the engine."""
        self.need(); limit = int(limit) or None      # 0 / empty = every message the chat has
        async def f():
            cl = await self._client()
            if not await cl.is_user_authorized(): raise ValueError("Not logged in to Telegram yet.")
            posts = []
            for t in targets:
                t = t.strip().lstrip("@").replace("https://t.me/", "").replace("t.me/", "")
                if not t: continue
                ent = await cl.get_entity(int(t) if re.fullmatch(r"-?\d+", t) else t)
                title = self._name(ent, t)
                broadcast = bool(getattr(ent, "broadcast", False))
                async for m in cl.iter_messages(ent, limit=limit):
                    text = m.message or ""
                    for en in (m.entities or []):             # hidden links are a classic phishing trick
                        u = getattr(en, "url", None)
                        if u: text += " " + u
                    if not text.strip(): continue
                    # channels: use the channel name. groups: pseudonymise senders (no personal profiling)
                    author = title if broadcast else "user_" + hashlib.sha256(str(m.sender_id).encode()).hexdigest()[:6]
                    rt = getattr(getattr(m, "reply_to", None), "reply_to_msg_id", None)
                    posts.append({"id": f"{title}/{m.id}".replace(" ", "_"), "reply_to": (f"{title}/{rt}".replace(" ", "_") if rt else None), "author": author, "channel": title, "ts": int(m.date.timestamp()),
                                  "text": text.strip(), "views": m.views or 0, "forwards": m.forwards or 0,
                                  "fwd_from": await self._fwd_name(cl, m), "verified": bool(getattr(ent, "verified", False)) and broadcast})
            return posts
        try: posts = self.run(f())
        except FloodWaitError as e: raise ValueError(f"Telegram rate limit: wait {e.seconds} seconds and try again.")
        if not posts: raise ValueError("No text messages found in those chats.")
        return posts

_t = None
def get():
    global _t
    if _t is None: _t = TG()
    return _t
