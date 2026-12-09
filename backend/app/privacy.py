"""Privacy and access helpers: hide message text, local-only network guard."""
TEXT_KEYS = {"text", "sample"}

def mask(obj):
    """Deep copy with message text replaced by a placeholder (scores, reasons, accounts and counts stay visible)."""
    if isinstance(obj, dict): return {k: (f"[hidden · {len(v)} chars]" if k in TEXT_KEYS and isinstance(v, str) else mask(v)) for k, v in obj.items()}
    if isinstance(obj, list): return [mask(x) for x in obj]
    return obj

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
def _host_only(h):
    h = (h or "").strip().lower()
    if h.startswith("["): return h[1:].split("]")[0]
    return h.rsplit(":", 1)[0] if h.count(":") == 1 else h

def allowed(client_host, host_header, allow_remote=False):
    """Only this computer may use the backend (also blocks DNS-rebinding by checking the Host header)."""
    if allow_remote: return True
    return (client_host or "") in LOOPBACK and (not host_header or _host_only(host_header) in LOOPBACK)
