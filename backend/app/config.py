"""Settings from environment variables or backend/.env (copy .env.example to .env)."""
import os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
os.makedirs(DATA, exist_ok=True)

def _load_env():
    p = os.path.join(BASE, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"'))
_load_env()

class CFG:
    # sqlite:///data/cybertrace.db (default)  or  postgresql://user:password@localhost:5432/cybertrace
    DATABASE_URL = os.environ.get("DATABASE_URL") or "sqlite:///" + os.path.join(DATA, "cybertrace.db")
    DASHBOARD_PASSWORD = os.environ.get("DASHBOARD_PASSWORD", "")            # empty = no login
    SESSION_PASSPHRASE = os.environ.get("SESSION_PASSPHRASE", "")            # empty = Telegram login stored as a normal file
    ALLOW_REMOTE = os.environ.get("ALLOW_REMOTE", "").lower() in ("1", "on", "true", "yes")   # default: only this PC may connect
    NLP_BACKEND = os.environ.get("NLP_BACKEND", "auto")          # auto | huggingface | lexicon
    HF_SENTIMENT = os.environ.get("HF_SENTIMENT", "cardiffnlp/twitter-roberta-base-sentiment-latest")
    HF_EMOTION = os.environ.get("HF_EMOTION", "j-hartmann/emotion-english-distilroberta-base")
    HF_MULTI = os.environ.get("HF_MULTI", "cardiffnlp/twitter-xlm-roberta-base-sentiment")   # Hindi, Arabic and other non-English posts
    HF_MULTILINGUAL = os.environ.get("HF_MULTILINGUAL", "on").lower() in ("on", "1", "true", "yes")
    HF_IRONY = os.environ.get("HF_IRONY", "cardiffnlp/twitter-roberta-base-irony")
    RPC_URL = os.environ.get("CHAIN_RPC_URL", "http://127.0.0.1:8545")
    DEPLOYMENT = os.environ.get("CHAIN_DEPLOYMENT", os.path.join(os.path.dirname(BASE), "contracts", "deployment.json"))
