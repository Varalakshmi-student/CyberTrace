"""Optional dashboard password (set DASHBOARD_PASSWORD in backend/.env). Empty = no login (default, nothing changes)."""
import hmac, hashlib

OPEN_PATHS = ("/api/login", "/api/auth")

def token_for(password):
    return hmac.new(password.encode("utf-8"), b"cybertrace-dashboard", hashlib.sha256).hexdigest()

def allowed(path, headers, query, password):
    """True if the request may proceed. Only /api/ paths are protected; the page itself loads and shows the login form."""
    if not password or not path.startswith("/api/") or path in OPEN_PATHS: return True
    tok = (headers.get("authorization", "") or "").removeprefix("Bearer ").strip() or query.get("token", "")
    return hmac.compare_digest(tok, token_for(password))

def check_password(given, password):
    return bool(password) and hmac.compare_digest(given.encode("utf-8"), password.encode("utf-8"))
