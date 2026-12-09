"""CyberTrace API (FastAPI).  Run from backend/:  uvicorn app.main:app --reload"""
import os, re
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .config import CFG
from . import auth, export, privacy, telegram as tg, x as xc
from .service import Service

app = FastAPI(title="CyberTrace")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])
S = Service()                                                 # Telegram
SX = Service(db=S.db, nlp=S.nlp, platform="x")                # X shares the database and AI models, but never mixes data
SERVICES = {"telegram": S, "x": SX}
SX.collector = lambda targets, limit: xc.get().collect(targets, limit)

def svc(plat):
    if plat not in SERVICES: raise HTTPException(404, "Unknown platform")
    return SERVICES[plat]

def _channels(s): return tuple(c for c in (s or "").split("|") if c)

_last_block = {}
@app.middleware("http")
async def require_login(request, call_next):             # only active when DASHBOARD_PASSWORD is set
    if request.method != "OPTIONS" and not auth.allowed(request.url.path, request.headers, request.query_params, CFG.DASHBOARD_PASSWORD):
        return JSONResponse({"detail": "Login required"}, status_code=401)
    resp = await call_next(request)
    if request.url.path == "/api/login":
        S.log("login " + ("ok" if getattr(resp, "status_code", 200) < 400 else "FAILED"), request.client.host if request.client else "")
    return resp

@app.middleware("http")
async def local_only(request, call_next):               # outermost: only this computer may connect (ALLOW_REMOTE=1 to change)
    host = request.client.host if request.client else ""
    if not privacy.allowed(host, request.headers.get("host", ""), CFG.ALLOW_REMOTE):
        import time as _t
        if _t.time() - _last_block.get(host, 0) > 60: _last_block[host] = _t.time(); S.log("blocked", f"connection from {host or 'unknown'} refused (local-only mode)")
        return JSONResponse({"detail": "CyberTrace accepts connections from this computer only."}, status_code=403)
    return await call_next(request)

def _m(x): return privacy.mask(x) if S.hide_text() else x

def guard(fn, *a):
    try: return fn(*a)
    except HTTPException: raise
    except (ValueError, LookupError) as e: raise HTTPException(400, str(e))
    except Exception as e: raise HTTPException(500, f"{type(e).__name__}: {e}")

class Cfg(BaseModel): api_id: str; api_hash: str
class Phone(BaseModel): phone: str
class Code(BaseModel): code: str; password: str = ""
class Collect(BaseModel): channels: str; limit: int = 100
class PostRef(BaseModel): post_id: str
class Flag(BaseModel): enabled: bool

@app.get("/api/health")
def health():
    counts = {k: guard(lambda v=v: v.db.one("SELECT COUNT(*) AS c FROM posts WHERE source=?", (k,))["c"]) for k, v in SERVICES.items()}
    return {"database": S.db.kind, "nlp": S.nlp.info_now(), "chain": guard(lambda: S.chain().info()), "counts": counts, "posts": sum(counts.values())}

# ---- analysis views, one set per platform: /api/telegram/overview, /api/x/overview, ... ----
for _s in ["overview", "sentiment", "trends", "audience", "network", "threats", "alerts"]:
    def _mk(sec):
        def view(plat: str, days: int = 0, channels: str = ""):
            r = guard(svc(plat).report, days, _channels(channels))
            if sec == "threats": return _m({"threats": r["threats"], "coordination": r["coordination"], "bots": r["bots"], "impersonation": r["impersonation"]})
            if sec == "network": return _m({**r["network"], "coordination": r["coordination"]})
            return _m(r[sec])
        return view
    app.get(f"/api/{{plat}}/{_s}")(_mk(_s))

@app.get("/api/{plat}/posts")
def posts(plat: str, q: str = "", label: str = "", days: int = 0, channels: str = ""): return _m(guard(svc(plat).search, q, label, 200, days, _channels(channels)))

@app.get("/api/{plat}/summary")
def summary(plat: str, days: int = 0, channels: str = ""): return _m(guard(svc(plat).summary, days, _channels(channels)))

@app.get("/api/{plat}/filters")
def filters(plat: str): return guard(svc(plat).filters_info)

class Login(BaseModel): password: str
class Sched(BaseModel): enabled: bool; channels: str = ""; limit: int = 100; minutes: int = 30

@app.get("/api/auth")
def auth_status(): return {"required": bool(CFG.DASHBOARD_PASSWORD)}
@app.post("/api/login")
def login(b: Login):
    if not auth.check_password(b.password, CFG.DASHBOARD_PASSWORD):
        import time; time.sleep(0.5); raise HTTPException(401, "Wrong password")
    return {"token": auth.token_for(CFG.DASHBOARD_PASSWORD)}

@app.get("/api/{plat}/schedule")
def schedule_get(plat: str): return guard(svc(plat).schedule)
@app.post("/api/{plat}/schedule")
def schedule_set(plat: str, b: Sched): return guard(svc(plat).set_schedule, b.enabled, b.channels, b.limit, b.minutes)

# ---- live Telegram (Telethon) ----
@app.get("/api/telegram/status")
def tg_status(): return guard(tg.get().status)
@app.post("/api/telegram/config")
def tg_config(b: Cfg): return guard(tg.get().configure, b.api_id, b.api_hash)
@app.post("/api/telegram/send_code")
def tg_send(b: Phone): return guard(tg.get().send_code, b.phone)
@app.post("/api/telegram/sign_in")
def tg_sign(b: Code):
    r = guard(tg.get().sign_in, b.code, b.password)
    if r.get("result") == "ok": S.log("telegram login", "signed in")
    return r
@app.post("/api/telegram/logout")
def tg_out():
    r = guard(tg.get().logout); S.log("telegram logout", "saved login deleted"); return r
@app.get("/api/telegram/dialogs")
def tg_dialogs(all: int = 0): return guard(tg.get().dialogs, bool(all))
@app.post("/api/telegram/collect")
def tg_collect(b: Collect):
    def run():
        targets = [x for x in re.split(r"[,\n]+", b.channels) if x.strip()]
        if not targets: raise ValueError("Enter at least one channel username.")
        posts = tg.get().collect(targets, b.limit); n = S.ingest(posts, "telegram"); S.log("collect", f"{n} messages from " + ", ".join(sorted({p["channel"] for p in posts}))[:200])
        try: notified = S.notify_new_alerts()
        except Exception as ex: notified = f"notification failed: {ex}"
        return {"collected": n, "total": S.report()["overview"]["posts"], "notified": notified, "chats": sorted({p["channel"] for p in posts})}
    return guard(run)

# ---- live X (official API v2, Bearer Token) ----
class XTok(BaseModel): token: str
class XCollect(BaseModel): targets: str; limit: int = 100
@app.get("/api/x/status")
def x_status(): return guard(xc.get().status)
@app.post("/api/x/config")
def x_config(b: XTok):
    r = guard(xc.get().configure, b.token); SX.log("x token", "Bearer Token saved"); return r
@app.post("/api/x/forget")
def x_forget():
    r = guard(xc.get().forget); SX.log("x token", "Bearer Token removed"); return r
@app.post("/api/x/verify")
def x_verify(): return guard(xc.get().verify)
@app.post("/api/x/collect")
def x_collect(b: XCollect):
    def run():
        targets = [t.strip() for t in re.split(r"[,\n]+", b.targets) if t.strip()]
        if not targets: raise ValueError("Type an @account, a #hashtag or a search phrase.")
        try: posts = xc.get().collect(targets, b.limit)
        except xc.XError as e: raise ValueError(str(e))
        n = SX.ingest(posts); chats = sorted({p["channel"] for p in posts}); SX.log("collect", f"{n} posts from " + ", ".join(chats)[:200])
        try: notified = SX.notify_new_alerts()
        except Exception as ex: notified = f"notification failed: {ex}"
        return {"collected": n, "total": SX.report()["overview"]["posts"], "chats": chats, "notified": notified, "api_usage": dict(xc.get().usage)}
    return guard(run)

class Priv(BaseModel): retention_days: int = 0; hide_text: bool = False
@app.get("/api/privacy")
def privacy_get():
    return {**S.privacy_settings(), "session": tg.get().session_info(), "local_only": not CFG.ALLOW_REMOTE, "password_set": bool(CFG.DASHBOARD_PASSWORD)}
@app.post("/api/privacy")
def privacy_set(b: Priv):
    r = guard(S.set_privacy, b.retention_days, b.hide_text); guard(SX.purge_old); return r
@app.get("/api/activity")
def activity(): return guard(S.activity, 200)
@app.post("/api/activity/clear")
def activity_clear(): return guard(lambda: (S.clear_activity(), {"ok": True})[1])

class Wipe(BaseModel): evidence: bool = False
@app.post("/api/{plat}/data/delete")
def data_delete(plat: str, b: Wipe): return guard(svc(plat).delete_live_data, b.evidence)

# ---- evidence ----
@app.get("/api/{plat}/evidence")
def ev_list(plat: str): return _m(guard(svc(plat).evidence))
@app.post("/api/{plat}/evidence")
def ev_add(plat: str, b: PostRef): return guard(svc(plat).add_evidence, b.post_id)
@app.post("/api/{plat}/evidence/tamper")
def ev_tamper(plat: str, b: PostRef): return guard(lambda: (svc(plat).tamper(b.post_id), {"ok": True})[1])
@app.post("/api/{plat}/evidence/restore")
def ev_restore(plat: str, b: PostRef): return guard(lambda: (svc(plat).restore(b.post_id), {"ok": True})[1])

@app.post("/api/{plat}/evidence/reanchor")
def ev_reanchor(plat: str, b: PostRef): return guard(svc(plat).reanchor, b.post_id)

# ---- accuracy check, exports, notifications ----
@app.get("/api/evaluation")
def evaluation(): return guard(S.evaluation)

@app.get("/api/{plat}/export/{kind}.csv")
def export_csv(plat: str, kind: str, days: int = 0, channels: str = ""):
    data = guard(svc(plat).export_csv, kind, days, _channels(channels))
    return Response(content=data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=cybertrace-{kind}.csv"})

@app.get("/api/{plat}/export/report")
def export_report(plat: str, days: int = 0, channels: str = ""): return HTMLResponse(guard(lambda: svc(plat).export_report(health(), days, _channels(channels))))

# Alerts for both platforms are delivered to your own Telegram "Saved Messages" (so Telegram must be logged in).
@app.get("/api/{plat}/notify")
def notify_get(plat: str): return {"enabled": svc(plat).notify_enabled()}
@app.post("/api/{plat}/notify")
def notify_set(plat: str, b: Flag): return guard(lambda: (svc(plat).set_notify(b.enabled), {"enabled": svc(plat).notify_enabled()})[1])
@app.post("/api/{plat}/notify/test")
def notify_test(plat: str): return guard(lambda: svc(plat).notifier(f"CyberTrace test alert ({svc(plat).label}): notifications are working."))

@app.get("/api/combined/report")
def combined_report():
    return HTMLResponse(guard(lambda: export.combined_html([(s.label, s._out(s.report()), s.evidence()) for s in SERVICES.values()], health(), S.evaluation())))

class DelChat(BaseModel): channel: str
@app.post("/api/{plat}/data/delete_chat")
def data_delete_chat(plat: str, b: DelChat): return guard(svc(plat).delete_chat, b.channel)

# serve the built frontend if present (npm run build); dev uses the Vite server instead
_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frontend", "dist")
if os.path.isdir(_dist): app.mount("/", StaticFiles(directory=_dist, html=True), name="ui")
