
import sqlite3, datetime as dt
from contextlib import closing

DB_PATH = "market.db"

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS watched(
            user_id TEXT NOT NULL,
            symbol  TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(user_id, symbol)
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS last_alert(
            user_id TEXT NOT NULL,
            symbol  TEXT NOT NULL,
            pattern TEXT NOT NULL,
            last_ts TEXT NOT NULL,
            PRIMARY KEY(user_id, symbol, pattern)
        )""")

def add_watch(user_id: str, symbol: str):
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("INSERT OR IGNORE INTO watched VALUES (?,?,?)",
                  (user_id, symbol, dt.datetime.utcnow().isoformat()))

def remove_watch(user_id: str, symbol: str) -> bool:
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("DELETE FROM watched WHERE user_id=? AND symbol=?", (user_id, symbol))
        return c.rowcount > 0

def list_watch(user_id: str) -> list[str]:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT symbol FROM watched WHERE user_id=? ORDER BY symbol", (user_id,))
        return [r[0] for r in c.fetchall()]

def clear_watch(user_id: str) -> int:
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("DELETE FROM watched WHERE user_id=?", (user_id,))
        n = c.rowcount
        c.execute("DELETE FROM last_alert WHERE user_id=?", (user_id,))
        return n

def all_symbols() -> list[str]:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT DISTINCT symbol FROM watched")
        return [r[0] for r in c.fetchall()]

def watched_rows() -> list[tuple[str,str]]:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT user_id, symbol FROM watched ORDER BY user_id")
        return [(r[0], r[1]) for r in c.fetchall()]

def can_alert(user_id: str, symbol: str, pattern: str, cooldown_minutes: int) -> bool:
    now = dt.datetime.utcnow()
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("SELECT last_ts FROM last_alert WHERE user_id=? AND symbol=? AND pattern=?",
                  (user_id, symbol, pattern))
        row = c.fetchone()
        if not row:
            c.execute("INSERT OR REPLACE INTO last_alert VALUES (?,?,?,?)",
                      (user_id, symbol, pattern, now.isoformat()))
            return True
        last = dt.datetime.fromisoformat(row[0])
        if (now - last).total_seconds() >= cooldown_minutes * 60:
            c.execute("UPDATE last_alert SET last_ts=? WHERE user_id=? AND symbol=? AND pattern=?",
                      (now.isoformat(), user_id, symbol, pattern))
            return True
        return False
