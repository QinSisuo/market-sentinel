
from typing import Dict
import pandas as pd

class Rule:
    name: str
    intervals: list[str]
    def eval(self, frames: Dict[str, pd.DataFrame]) -> tuple[bool, dict]:
        raise NotImplementedError
