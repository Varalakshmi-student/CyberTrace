"""Optional encryption of the saved Telegram login (SESSION_PASSPHRASE in backend/.env).
Fernet (AES-128-CBC + HMAC-SHA256) from the 'cryptography' package, key derived from your passphrase with scrypt."""
import base64, hashlib, os

MAGIC = b"CT1"

def _fernet(passphrase, salt):
    try: from cryptography.fernet import Fernet
    except Exception: raise ValueError("Session encryption needs the 'cryptography' package:  python -m pip install cryptography")
    key = hashlib.scrypt(passphrase.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return Fernet(base64.urlsafe_b64encode(key))

def encrypt(text, passphrase):
    salt = os.urandom(16); return MAGIC + salt + _fernet(passphrase, salt).encrypt(text.encode("utf-8"))

def decrypt(blob, passphrase):
    if not blob.startswith(MAGIC) or len(blob) < 20: raise ValueError("Saved Telegram login is not in the expected encrypted format.")
    try: return _fernet(passphrase, blob[3:19]).decrypt(blob[19:]).decode("utf-8")
    except ValueError: raise
    except Exception: raise ValueError("Wrong SESSION_PASSPHRASE, or the saved login file is damaged. Fix the passphrase in backend/.env, or delete backend/data/telegram_session.enc and log in again.")
