"""
数据库操作模块 - 基于原始bot_1m_binance.py的数据库函数
"""
import sqlite3
import datetime as dt
from contextlib import closing
from config.settings import DB_PATH, COOLDOWN_HOURS

def init_db():
    """初始化数据库表"""
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS watched (
            user_id TEXT NOT NULL,
            symbol  TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(user_id, symbol)
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS last_alert (
            user_id TEXT NOT NULL,
            symbol  TEXT NOT NULL,
            pattern TEXT NOT NULL,
            last_ts TEXT NOT NULL,
            PRIMARY KEY(user_id, symbol, pattern)
        )""")

def can_alert(user_id: str, symbol: str, pattern: str, cooldown_hours=COOLDOWN_HOURS) -> bool:
    """检查是否可以发送预警（冷却时间检查）"""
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
        if (now - last).total_seconds() >= cooldown_hours * 3600:
            c.execute("UPDATE last_alert SET last_ts=? WHERE user_id=? AND symbol=? AND pattern=?",
                      (now.isoformat(), user_id, symbol, pattern))
            return True
        return False

def add_watch(user_id: str, symbols: list[str]) -> tuple[list[str], list[str]]:
    """添加监控品种"""
    added, dup = [], []
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        for s in symbols:
            try:
                c.execute("INSERT OR IGNORE INTO watched VALUES (?,?,?)",
                          (user_id, s, dt.datetime.utcnow().isoformat()))
                if c.rowcount == 0:
                    dup.append(s)
                else:
                    added.append(s)
            except Exception:
                pass
    return added, dup

def remove_watch(user_id: str, symbols: list[str]) -> tuple[list[str], list[str]]:
    """移除监控品种"""
    removed, not_found = [], []
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        for s in symbols:
            c.execute("DELETE FROM watched WHERE user_id=? AND symbol=?", (user_id, s))
            (removed if c.rowcount > 0 else not_found).append(s)
    return removed, not_found

def clear_watch(user_id: str) -> int:
    """清空用户的监控列表"""
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("DELETE FROM watched WHERE user_id=?", (user_id,))
        cnt = c.rowcount
        c.execute("DELETE FROM last_alert WHERE user_id=?", (user_id,))
        return cnt

def list_watch(user_id: str) -> list[str]:
    """获取用户的监控列表"""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT symbol FROM watched WHERE user_id=? ORDER BY symbol", (user_id,))
        return [r[0] for r in c.fetchall()]

def get_all_symbols() -> list[str]:
    """获取所有监控的品种"""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT DISTINCT symbol FROM watched")
        return [r[0] for r in c.fetchall()]

def get_watched_rows() -> list[tuple[str, str]]:
    """获取所有用户-品种对"""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT user_id, symbol FROM watched ORDER BY user_id")
        return [(r[0], r[1]) for r in c.fetchall()]
