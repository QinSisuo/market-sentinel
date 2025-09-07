
from dataclasses import dataclass
import pandas as pd
from .ohlcv import pct_change_last

@dataclass
class PatternResult:
    name: str
    fired: bool
    meta: dict

def spike_up(df: pd.DataFrame, threshold: float) -> PatternResult:
    pct = pct_change_last(df)
    return PatternResult("spike_up", pct >= threshold, {"pct": pct})

def spike_down(df: pd.DataFrame, threshold: float) -> PatternResult:
    pct = pct_change_last(df)
    return PatternResult("spike_down", pct <= threshold, {"pct": pct})

def hammer(df: pd.DataFrame) -> PatternResult:
    if len(df) < 4: return PatternResult("hammer", False, {})
    closes = df["Close"].iloc[-4:]
    if closes.isna().any(): return PatternResult("hammer", False, {})
    trend_down = (closes.iloc[0] > closes.iloc[1] > closes.iloc[2])
    k = df.iloc[-1]; o,h,l,c = k["Open"],k["High"],k["Low"],k["Close"]
    body = abs(c-o); lower = min(c,o)-l; upper = h-max(c,o); eps = 1e-6
    fired = trend_down and (lower >= 2*max(body,eps)) and (upper <= body*0.5)
    return PatternResult("hammer", fired, {})
