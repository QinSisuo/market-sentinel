
from .base import Rule
from ..indicators import patterns as P

class SpikeUp1m(Rule):
    name = "spike_up_1m"
    intervals = ["1m"]
    def __init__(self, threshold: float): self.threshold = threshold
    def eval(self, frames):
        r = P.spike_up(frames["1m"], self.threshold); return (r.fired, r.meta)

class SpikeDown1m(Rule):
    name = "spike_down_1m"
    intervals = ["1m"]
    def __init__(self, threshold: float): self.threshold = threshold
    def eval(self, frames):
        r = P.spike_down(frames["1m"], self.threshold); return (r.fired, r.meta)

class Hammer1m(Rule):
    name = "hammer_1m"
    intervals = ["1m"]
    def eval(self, frames):
        r = P.hammer(frames["1m"]); return (r.fired, r.meta)

def build_rules(thresholds: dict) -> list[Rule]:
    rules: list[Rule] = []
    if "spike_up_1m" in thresholds:
        rules.append(SpikeUp1m(thresholds["spike_up_1m"]))
    if "spike_down_1m" in thresholds:
        rules.append(SpikeDown1m(thresholds["spike_down_1m"]))
    if thresholds.get("enable_hammer_1m", False):
        rules.append(Hammer1m())
    return rules
