"""
技术形态检测模块 - 基于原始bot_1m_binance.py的检测函数
"""
import pandas as pd
from zoneinfo import ZoneInfo
from config.settings import PCT_UP, PCT_DOWN, ENABLE_HAMMER, MARKET_TZ_CN, MARKET_TZ_US, MARKET_TZ_CRYPTO, MARKET_TZ_DEFAULT

def detect_1m(df: pd.DataFrame, pct_up: float, pct_down: float, with_hammer: bool):
    """检测1分钟K线的技术形态"""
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

def tz_for_symbol(sym: str) -> str:
    """根据交易品种确定时区"""
    from data.fetchers import is_crypto, is_cn_stock, is_us_stock
    
    if is_crypto(sym):
        return MARKET_TZ_CRYPTO
    if is_cn_stock(sym):
        return MARKET_TZ_CN
    if is_us_stock(sym):
        return MARKET_TZ_US
    return MARKET_TZ_DEFAULT

def format_time_price(df, tz_name: str) -> tuple[str, float]:
    """从最新一根K线取时间与收盘价；时间转到 tz_name"""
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
