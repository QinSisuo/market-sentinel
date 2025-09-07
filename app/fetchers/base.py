
from typing import Dict, List
import pandas as pd

class CandleFetcher:
    def fetch(self, symbols: List[str], interval: str, lookback: str) -> Dict[str, pd.DataFrame]:
        raise NotImplementedError
