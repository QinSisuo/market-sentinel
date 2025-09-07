
from typing import Dict, List
import pandas as pd
from .base import Rule

def eval_rules(rules: List[Rule], frames: Dict[str, pd.DataFrame]) -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    for r in rules:
        ok, meta = r.eval(frames)
        if ok: out.append((r.name, meta))
    return out
