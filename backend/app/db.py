"""Tiny SQL layer. Same SQL runs on PostgreSQL (psycopg) and SQLite (default)."""
import sqlite3, threading, os
from .config import CFG

SCHEMA = [
 """CREATE TABLE IF NOT EXISTS posts(id TEXT PRIMARY KEY, source TEXT, channel TEXT, author TEXT, ts BIGINT, text TEXT,
    views INTEGER, forwards INTEGER, fwd_from TEXT, reply_to TEXT, verified INTEGER, analysis TEXT)""",
 """CREATE TABLE IF NOT EXISTS evidence(post_id TEXT PRIMARY KEY, evidence_json TEXT, sha256 TEXT, chain TEXT,
    chain_index INTEGER, tx TEXT, created BIGINT)""",
 """CREATE TABLE IF NOT EXISTS blocks(idx INTEGER PRIMARY KEY, ts BIGINT, prev TEXT, evidence_hash TEXT, hash TEXT)""",
 """CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT)""",
 """CREATE TABLE IF NOT EXISTS activity(ts BIGINT, action TEXT, detail TEXT, seq BIGINT)""",
]

class DB:
    def __init__(self, url=None):
        url = url or CFG.DATABASE_URL
        self.pg = url.startswith("postgres")
        self.lock = threading.RLock()
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            self.conn = psycopg.connect(url, autocommit=True, row_factory=dict_row)
            self.kind = "PostgreSQL"
        else:
            path = url.replace("sqlite:///", "", 1)
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            self.conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
            self.conn.row_factory = sqlite3.Row
            self.kind = "SQLite"
        for s in SCHEMA: self.run(s)
        try: self.run("ALTER TABLE evidence ADD COLUMN source TEXT")      # added in v3 (per-platform evidence); fails harmlessly if it exists
        except Exception: pass

    def _q(self, sql): return sql.replace("?", "%s") if self.pg else sql

    def run(self, sql, params=()):
        with self.lock: self.conn.execute(self._q(sql), tuple(params))

    def many(self, sql, rows):
        with self.lock:
            for r in rows: self.conn.execute(self._q(sql), tuple(r))

    def all(self, sql, params=()):
        with self.lock:
            cur = self.conn.execute(self._q(sql), tuple(params))
            return [dict(r) for r in cur.fetchall()]

    def one(self, sql, params=()):
        r = self.all(sql, params); return r[0] if r else None

    def get_meta(self, k, default=None):
        r = self.one("SELECT v FROM meta WHERE k=?", (k,)); return r["v"] if r else default

    def set_meta(self, k, v):
        self.run("INSERT INTO meta(k,v) VALUES(?,?) ON CONFLICT (k) DO UPDATE SET v=excluded.v", (k, v))
