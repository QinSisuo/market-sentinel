
from typing import Dict, List
import pandas as pd
import yfinance as yf
from .base import CandleFetcher
from ..markets.routing import map_to_yahoo

class Yahoo(CandleFetcher):
    def fetch(self, symbols: List[str], interval: str, lookback: str) -> Dict[str, pd.DataFrame]:
        out: Dict[str, pd.DataFrame] = {}
        if not symbols: return out
        mapping = {s: map_to_yahoo(s) for s in symbols}
        yf_list = list(mapping.values())
        try:
            data = yf.download(yf_list, period=lookback, interval=interval,
                               progress=False, auto_adjust=False, threads=True)
        except Exception as e:
            print("yfinance error:", e); return out

        for orig, ys in mapping.items():
            try:
                if isinstance(data.columns, pd.MultiIndex):
                    df = pd.DataFrame({
                        "Open":  data["Open"][ys],
                        "High":  data["High"][ys],
                        "Low":   data["Low"][ys],
                        "Close": data["Close"][ys],
                        "Volume":data["Volume"][ys],
                    }).dropna()
                else:
                    df = data.dropna()
                if not df.empty: out[orig] = df
            except Exception:
                pass
        return out
