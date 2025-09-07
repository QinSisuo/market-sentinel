import os, sqlite3, asyncio, datetime as dt, re
from contextlib import closing
from dotenv import load_dotenv
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands, tasks
import pandas as pd
import requests
import yfinance as yf  # 仅用于股票；只测加密时不会调用

# ---------- Env ----------
load_dotenv()
BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
ALERT_CHANNEL_ID = os.getenv("ALERT_CHANNEL_ID")  # 可留空=私信

# —— 时区配置（按市场）——
MARKET_TZ_CN = os.getenv("MARKET_TZ_CN", "Asia/Shanghai")
MARKET_TZ_US = os.getenv("MARKET_TZ_US", "America/New_York")
MARKET_TZ_CRYPTO = os.getenv("MARKET_TZ_CRYPTO", "America/New_York")
MARKET_TZ_DEFAULT = os.getenv("MARKET_TZ_DEFAULT", "America/New_York")

# 阈值与节流（1m联调用值更灵敏）
PCT_UP = float(os.getenv("PCT_UP", "0.001"))        # +0.1%
PCT_DOWN = float(os.getenv("PCT_DOWN", "-0.001"))   # -0.1%

# 检测间隔（秒）
TASK_INTERVAL_SECONDS = int(os.getenv("TASK_INTERVAL_SECONDS", "30"))

# 冷却：优先读分钟，其次读小时（兼容旧配置）
_COOL_MIN = os.getenv("COOLDOWN_MINUTES")
if _COOL_MIN is not None and _COOL_MIN != "":
    COOLDOWN_HOURS = float(_COOL_MIN) / 60.0
else:
    COOLDOWN_HOURS = float(os.getenv("COOLDOWN_HOURS", "0.05"))  # 默认≈3分钟

# 是否启用锤子线检测
ENABLE_HAMMER = os.getenv("ENABLE_HAMMER", "0") in ("1","true","True")

# Binance HTTP
BINANCE_BASE = os.getenv("BINANCE_BASE", "https://api.binance.com")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "10"))

# yfinance 备用（仅股票）
YF_INTERVAL = os.getenv("INTERVAL", "1m")
YF_PERIOD = os.getenv("PERIOD", "7d")

DB_PATH = os.getenv("DB_PATH", "market.db")

# ---------- DB ----------
def init_db():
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
    removed, not_found = [], []
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        for s in symbols:
            c.execute("DELETE FROM watched WHERE user_id=? AND symbol=?", (user_id, s))
            (removed if c.rowcount > 0 else not_found).append(s)
    return removed, not_found

def clear_watch(user_id: str) -> int:
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        c = conn.cursor()
        c.execute("DELETE FROM watched WHERE user_id=?", (user_id,))
        cnt = c.rowcount
        c.execute("DELETE FROM last_alert WHERE user_id=?", (user_id,))
        return cnt

def list_watch(user_id: str) -> list[str]:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT symbol FROM watched WHERE user_id=? ORDER BY symbol", (user_id,))
        return [r[0] for r in c.fetchall()]

# ---------- Helpers ----------
def parse_symbols(args: tuple[str, ...]) -> list[str]:
    raw = " ".join(args)
    cleaned = re.sub(r"[，,;；]+", " ", raw)
    syms = [s.upper().strip() for s in cleaned.split() if s.strip()]
    ok, seen, out = [], set(), []
    for s in syms:
        # 仅允许 A-Z 0-9 - .（防止 !WATCH 混入）
        if re.fullmatch(r"[A-Z0-9\-\.]+", s):
            ok.append(s)
    for s in ok:
        if s not in seen:
            seen.add(s); out.append(s)
    return out[:100]

def is_cn_stock(sym: str) -> bool:
    """
    识别 A 股常见 yfinance 代码后缀：
    - 上交所: .SS / .SH
    - 深交所: .SZ
    """
    s = sym.upper().strip()
    return s.endswith(".SS") or s.endswith(".SH") or s.endswith(".SZ")

def is_us_stock(sym: str) -> bool:
    """
    粗略判断美股：纯字母/数字或带点但不是 .SS/.SH/.SZ/.HK 等亚洲后缀。
    更严谨可以维护白名单/黑名单；这里先用简单规则。
    """
    s = sym.upper().strip()
    # 常见非美股后缀
    if s.endswith((".SS", ".SH", ".SZ", ".HK")):
        return False
    # 只要不是包含明显的交易所后缀，就当作美股（适合联调）
    return True

def tz_for_symbol(sym: str) -> str:
    """
    市场 → 时区：
    - 加密 → MARKET_TZ_CRYPTO
    - A股 → MARKET_TZ_CN
    - 美股 → MARKET_TZ_US
    - 其他 → MARKET_TZ_DEFAULT
    """
    if is_crypto(sym):
        return MARKET_TZ_CRYPTO
    if is_cn_stock(sym):
        return MARKET_TZ_CN
    if is_us_stock(sym):
        return MARKET_TZ_US
    return MARKET_TZ_DEFAULT

def is_crypto(sym: str) -> bool:
    s = sym.upper()
    # 认为含有 USD/USDT 或常见币名即为加密
    return s.endswith("-USD") or s.endswith("USDT") or s in ("BTC","ETH","SOL","BNB","XRP","DOGE","ADA")

def map_to_binance(sym: str) -> str | None:
    """
    将用户输入的加密代码映射为 Binance 交易对：
    - BTC-USD / BTC/USD / btc-usd  -> BTCUSDT
    - BTC-USDT / BTC/USDT          -> BTCUSDT
    - BTCUSDT                      -> BTCUSDT
    - BTC / ETH                    -> BTCUSDT / ETHUSDT
    - 其它形如 XXX-USD/USDT       -> XXXUSDT
    """
    s = sym.upper().strip()

    # 常见币名直连 USDT
    direct = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT",
              "BNB": "BNBUSDT", "XRP": "XRPUSDT", "ADA": "ADAUSDT",
              "DOGE": "DOGEUSDT"}
    if s in direct:
        return direct[s]

    # 统一分隔符：支持 -, /, 空格
    s = s.replace("/", "-").replace(" ", "")

    # 处理以 USD/USDT 结尾的写法（带不带横杠都行）
    if s.endswith("-USDT"):
        base = s[:-5]  # 去掉 "-USDT"
        return f"{base}USDT"
    if s.endswith("USDT"):
        base = s[:-4]
        # 可能是 "BTC-USDT" 被上面漏掉的情况（理论上不会到这，但做兜底）
        base = base.replace("-", "")
        return f"{base}USDT"

    if s.endswith("-USD"):
        base = s[:-4]  # 去掉 "-USD"
        return f"{base}USDT"
    if s.endswith("USD"):
        base = s[:-3]
        base = base.replace("-", "")
        return f"{base}USDT"

    # 已经是无分隔的 "BTCUSDT" 之类
    if s.endswith("USDT") and "-" not in s:
        return s

    # 其它未知格式：返回 None 让上层走 yfinance（股票）
    return None

def fetch_binance_1m(symbols: list[str]) -> dict[str, pd.DataFrame]:
    out = {}
    for sym in symbols:
        bs = map_to_binance(sym)
        if not bs: 
            continue
        url = f"{BINANCE_BASE}/api/v3/klines"
        params = {"symbol": bs, "interval": "1m", "limit": 500}
        try:
            r = requests.get(url, params=params, timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            arr = r.json()
            if not isinstance(arr, list) or not arr:
                continue
            rows = []
            for k in arr:
                rows.append({
                    "ts": dt.datetime.utcfromtimestamp(k[0]/1000.0).replace(tzinfo=dt.timezone.utc),
                    "Open": float(k[1]), "High": float(k[2]),
                    "Low": float(k[3]),  "Close": float(k[4]),
                    "Volume": float(k[5]),
                })
            df = pd.DataFrame(rows)
            df.set_index(pd.to_datetime(df["ts"]), inplace=True)
            out[sym] = df[["Open","High","Low","Close","Volume"]]
        except Exception as e:
            print(f"binance error {sym}: {e}")
    return out

def fetch_yf_1m(symbols: list[str]) -> dict[str, pd.DataFrame]:
    # 仅股票；若网络不通可能报错，但不会影响加密
    out = {}
    if not symbols:
        return out
    try:
        data = yf.download(symbols, period=YF_PERIOD, interval=YF_INTERVAL,
                           progress=False, auto_adjust=False, threads=True)
    except Exception as e:
        print("yfinance error:", e)
        return out
    for sym in symbols:
        try:
            if isinstance(data.columns, pd.MultiIndex):
                df = pd.DataFrame({
                    "Open":  data["Open"][sym],
                    "High":  data["High"][sym],
                    "Low":   data["Low"][sym],
                    "Close": data["Close"][sym],
                    "Volume":data["Volume"][sym],
                }).dropna()
            else:
                df = data.dropna()
            out[sym] = df
        except Exception:
            pass
    return out

def detect_1m(df: pd.DataFrame, pct_up: float, pct_down: float, with_hammer: bool):
    out = {"up": False, "down": False, "hammer": False}
    if df is None or len(df) < 4:
        return out
    c0, c1 = df["Close"].iloc[-1], df["Close"].iloc[-2]
    if pd.notna(c0) and pd.notna(c1) and c1 != 0:
        pct = (c0 / c1 - 1.0)
        if pct >= pct_up: out["up"] = True
        if pct <= pct_down: out["down"] = True
    if with_hammer:
        closes = df["Close"].iloc[-4:]
        if all(pd.notna(x) for x in closes):
            trend_down = (closes.iloc[0] > closes.iloc[1] > closes.iloc[2])
            k = df.iloc[-1]
            o, h, l, c = k["Open"], k["High"], k["Low"], k["Close"]
            body = abs(c - o); lower = min(c, o) - l; upper = h - max(c, o); eps = 1e-6
            if trend_down and (lower >= 2 * max(body, eps)) and (upper <= body * 0.5):
                out["hammer"] = True
    return out

def format_time_price(df, tz_name: str) -> tuple[str, float]:
    """
    从最新一根K线取时间与收盘价；时间转到 tz_name。
    """
    ts = df.index[-1]
    # 统一先转到UTC再到目标时区
    if getattr(ts, "tzinfo", None) is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    ts_local = ts.astimezone(ZoneInfo(tz_name))
    time_str = ts_local.strftime("%Y-%m-%d %H:%M")
    price = float(df["Close"].iloc[-1])
    return time_str, price

# ---------- Discord ----------
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ (1m-binance) Logged in as {bot.user} (id={bot.user.id}) | loop={TASK_INTERVAL_SECONDS}s")
    init_db()
    monitor.change_interval(seconds=TASK_INTERVAL_SECONDS)
    monitor.start()

@bot.command(name="watch")
async def watch_cmd(ctx: commands.Context, *symbols):
    syms = parse_symbols(symbols)
    if not syms:
        return await ctx.reply("用法：`!watch BTC-USD` 或 `!watch BTC-USD,ETH-USD` 或 `!watch AAPL TSLA`")
    added, dup = add_watch(str(ctx.author.id), syms)
    parts = []
    if added: parts.append("已加入：" + ", ".join(added))
    if dup:   parts.append("已存在：" + ", ".join(dup))
    await ctx.reply("；".join(parts))

@bot.command(name="unwatch")
async def unwatch_cmd(ctx: commands.Context, *symbols):
    syms = parse_symbols(symbols)
    if not syms:
        return await ctx.reply("用法：`!unwatch BTC-USD` 或 `!unwatch BTC-USD,ETH-USD`")
    removed, not_found = remove_watch(str(ctx.author.id), syms)
    parts = []
    if removed:   parts.append("已移除：" + ", ".join(removed))
    if not_found: parts.append("未找到：" + ", ".join(not_found))
    await ctx.reply("；".join(parts) if parts else "无改动。")

@bot.command(name="clear")
async def clear_cmd(ctx: commands.Context):
    cnt = clear_watch(str(ctx.author.id))
    await ctx.reply(f"已清空你的监控清单（共 {cnt} 条）。")

@bot.command(name="list")
async def list_cmd(ctx: commands.Context):
    items = list_watch(str(ctx.author.id))
    if items:
        await ctx.reply("你正在监控（1m）：`" + "`, `".join(items) + "`")
    else:
        await ctx.reply("你还没有添加任何标的，使用 `!watch BTC-USD` 开始。")

@bot.command(name="patterns")
async def patterns(ctx: commands.Context):
    txt = (
        "当前监控（1分钟K）：\n"
        f"• 急速上涨：相邻 1 分钟涨幅 ≥ {PCT_UP*100:.2f}%\n"
        f"• 急速下跌：相邻 1 分钟跌幅 ≤ {PCT_DOWN*100:.2f}%\n"
        f"• 锤子线（可选，噪音较大）：ENABLE_HAMMER={ENABLE_HAMMER}\n"
        "• 时间戳时区：按标的所属市场自动选择\n"
        f"  - A股：{MARKET_TZ_CN}  | 美股：{MARKET_TZ_US}  | 加密：{MARKET_TZ_CRYPTO}\n"
        f"（每 {TASK_INTERVAL_SECONDS}s 检测 · 冷却约 {COOLDOWN_HOURS*60:.0f} 分钟）"
    )
    await ctx.reply(txt)

# ---------- 轮询 ----------
@tasks.loop(seconds=TASK_INTERVAL_SECONDS)
async def monitor():
    # 拉所有去重后的标的
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT DISTINCT symbol FROM watched")
        all_syms = [r[0] for r in c.fetchall()]
    if not all_syms:
        return

    crypto = [s for s in all_syms if is_crypto(s)]
    stocks = [s for s in all_syms if s not in crypto]

    dfs: dict[str, pd.DataFrame] = {}
    if crypto:
        dfs.update(fetch_binance_1m(crypto))
    if stocks:
        # 即使 yfinance 有 TLS 问题，也不会影响 crypto 已获取的数据
        dfs.update(fetch_yf_1m(stocks))

    # 准备通知通道
    alert_channel = None
    if ALERT_CHANNEL_ID:
        try:
            alert_channel = bot.get_channel(int(ALERT_CHANNEL_ID))
        except Exception:
            alert_channel = None

    # 遍历每个用户-标的
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("SELECT user_id, symbol FROM watched ORDER BY user_id")
        rows = c.fetchall()

    for user_id, sym in rows:
        df = dfs.get(sym)
        if df is None or len(df) < 4:
            continue

        pats = detect_1m(df, PCT_UP, PCT_DOWN, ENABLE_HAMMER)
        if not any(pats.values()):
            continue

        # 取时间与价格，拼文案
        tz_name = tz_for_symbol(sym)
        time_str, px = format_time_price(df, tz_name)
        suffix = f"（1m · {time_str} {tz_name} · 价格 {px:.4f}）"
        msgs = []
        if pats["up"] and can_alert(user_id, sym, "UP"):
            msgs.append(f"📈 **{sym}** 1m 急速上涨 {suffix}")
        if pats["down"] and can_alert(user_id, sym, "DOWN"):
            msgs.append(f"📉 **{sym}** 1m 急速下跌 {suffix}")
        if pats["hammer"] and can_alert(user_id, sym, "HAMMER"):
            msgs.append(f"🔔 **{sym}** 1m 可能出现“底部反转（锤子线）” {suffix}")

        if not msgs:
            continue

        content = "\n".join(msgs) + f"\n（每{TASK_INTERVAL_SECONDS}s 检测 · 冷却 {COOLDOWN_HOURS*60:.0f} 分钟）"
        try:
            user = await bot.fetch_user(int(user_id))
            if alert_channel:
                await alert_channel.send(f"{user.mention}\n{content}")
            else:
                await user.send(content)
        except Exception as e:
            print("send error:", e)

@monitor.before_loop
async def before_monitor():
    await bot.wait_until_ready()

if __name__ == "__main__":
    init_db()
    if not BOT_TOKEN:
        raise SystemExit("Missing DISCORD_BOT_TOKEN in .env")
    bot.run(BOT_TOKEN)
