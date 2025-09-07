
import asyncio, pandas as pd
from typing import Dict
from zoneinfo import ZoneInfo

from ..fetchers.binance import BinanceREST
from ..fetchers.yahoo import Yahoo
from ..rules.presets import build_rules
from ..rules.engine import eval_rules
from ..storage import db
from ..notifiers.discord import DiscordNotifier
from ..markets.routing import is_crypto, tz_for_symbol

def format_time_price(df: pd.DataFrame, tzname: str) -> tuple[str, float]:
    ts = df.index[-1]
    if getattr(ts, "tzinfo", None) is None:
        from datetime import timezone
        ts = ts.replace(tzinfo=timezone.utc)
    local = ts.astimezone(ZoneInfo(tzname))
    return local.strftime("%Y-%m-%d %H:%M"), float(df["Close"].iloc[-1])

class MonitorLoop:
    def __init__(self, cfg, bot):
        self.cfg = cfg
        self.bot = bot
        self.rules = build_rules(cfg.thresholds)
        self.binance = BinanceREST()
        self.yahoo = Yahoo()
        self.notifier = DiscordNotifier(bot, cfg.alert_channel_id)

    async def once(self):
        syms = db.all_symbols()
        if not syms: return
        crypto = [s for s in syms if is_crypto(s)]
        stocks = [s for s in syms if s not in crypto]

        frames: Dict[str, Dict[str, pd.DataFrame]] = {"1m": {}}
        if crypto:
            frames["1m"].update(self.binance.fetch(crypto, "1m", "7d"))
        if stocks:
            frames["1m"].update(self.yahoo.fetch(stocks, "1m", "7d"))

        rows = db.watched_rows()
        for user_id, sym in rows:
            df = frames["1m"].get(sym)
            if df is None or len(df) < 2: continue

            fired = eval_rules(self.rules, {"1m": df})
            if not fired: continue

            tzname = tz_for_symbol(sym, self.cfg.timezones)
            t, px = format_time_price(df, tzname)
            lines = []
            send_ok = False
            for name, meta in fired:
                if db.can_alert(user_id, sym, name, self.cfg.cooldown_minutes):
                    zh = {"spike_up_1m":"1m 急速上涨", "spike_down_1m":"1m 急速下跌", "hammer_1m":"1m 锤子线"}.get(name, name)
                    lines.append(f"🔔 **{sym}** {zh}（{t} {tzname} · 价格 {px:.4f}）")
                    send_ok = True
            if not send_ok: continue
            msg = "\n".join(lines) + f"\n（每{self.cfg.interval_seconds}s 检测 · 冷却 {self.cfg.cooldown_minutes} 分钟）"
            await self.notifier.send(user_id, msg)

    async def run_forever(self):
        while True:
            try:
                await self.once()
            except Exception as e:
                print("monitor error:", e)
            await asyncio.sleep(self.cfg.interval_seconds)
