
import datetime as dt, requests, pandas as pd
from typing import Dict, List
from .base import CandleFetcher
from ..markets.routing import map_to_binance

class BinanceREST(CandleFetcher):
    def __init__(self, base: str = "https://api.binance.com", timeout: float = 10.0):
        self.base = base
        self.timeout = timeout

    def fetch(self, symbols: List[str], interval: str, lookback: str) -> Dict[str, pd.DataFrame]:
        out: Dict[str, pd.DataFrame] = {}
        for sym in symbols:
            bs = map_to_binance(sym)
            if not bs: continue
            url = f"{self.base}/api/v3/klines"
            params = {"symbol": bs, "interval": interval, "limit": 500}
            try:
                r = requests.get(url, params=params, timeout=self.timeout)
                r.raise_for_status()
                arr = r.json()
                if not isinstance(arr, list) or not arr: continue
                rows = []
                for k in arr:
                    rows.append({
                        "ts": dt.datetime.utcfromtimestamp(k[0]/1000.0).replace(tzinfo=dt.timezone.utc),
                        "Open": float(k[1]), "High": float(k[2]),
                        "Low": float(k[3]),  "Close": float(k[4]),
                        "Volume": float(k[5]),
                    })
                df = pd.DataFrame(rows).set_index("ts")
                out[sym] = df[["Open","High","Low","Close","Volume"]]
            except Exception as e:
                print(f"binance error {sym}: {e}")
        return out
