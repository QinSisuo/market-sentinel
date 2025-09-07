"""
监控循环模块 - 基于原始bot_1m_binance.py的监控逻辑
"""
import asyncio
import sqlite3
from contextlib import closing
from discord.ext import tasks

from data.database import get_all_symbols, get_watched_rows, can_alert
from data.fetchers import is_crypto, fetch_binance_1m, fetch_yf_1m
from detection.patterns import detect_1m, tz_for_symbol, format_time_price
from config.settings import PCT_UP, PCT_DOWN, ENABLE_HAMMER, TASK_INTERVAL_SECONDS, COOLDOWN_HOURS, ALERT_CHANNEL_ID, DB_PATH

def create_monitor_task(bot):
    """创建监控任务"""
    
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
            suffix = f"(1m · {time_str} {tz_name} · 价格 {px:.4f})"
            msgs = []
            if pats["up"] and can_alert(user_id, sym, "UP"):
                msgs.append(f"📈 **{sym}** 1m 急速上涨 {suffix}")
            if pats["down"] and can_alert(user_id, sym, "DOWN"):
                msgs.append(f"📉 **{sym}** 1m 急速下跌 {suffix}")
            if pats["hammer"] and can_alert(user_id, sym, "HAMMER"):
                msgs.append(f"🔔 **{sym}** 1m 可能出现\"底部反转（锤子线）\" {suffix}")

            if not msgs:
                continue

            content = "\n".join(msgs) + f"\n(每{TASK_INTERVAL_SECONDS}s 检测 · 冷却 {COOLDOWN_HOURS*60:.0f} 分钟)"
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

    return monitor
