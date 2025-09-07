
import pandas as pd

def vwap(df: pd.DataFrame) -> pd.Series:
    vol = df["Volume"].replace(0, 1e-9)
    return (df["Close"] * vol).cumsum() / vol.cumsum()

def pct_change_last(df: pd.DataFrame) -> float:
    if len(df) < 2: return 0.0
    c0, c1 = df["Close"].iloc[-1], df["Close"].iloc[-2]
    if c1 == 0: return 0.0
    return (c0 / c1 - 1.0)
