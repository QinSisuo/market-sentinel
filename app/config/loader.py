
import os, yaml
from dataclasses import dataclass
from typing import Any, Dict
from dotenv import load_dotenv

@dataclass
class Config:
    interval_seconds: int
    cooldown_minutes: int
    timezones: Dict[str, str]
    routes: Dict[str, Any]
    thresholds: Dict[str, Any]
    discord_token: str
    alert_channel_id: str | None

def load_config() -> Config:
    load_dotenv()
    with open("config.yaml", "r", encoding="utf-8") as f:
        y = yaml.safe_load(f) or {}

    task = y.get("task", {})
    markets = y.get("markets", {})
    tz = (markets.get("timezone") or {})
    routes = y.get("routes", {})
    thresholds = y.get("thresholds", {})

    token = os.getenv("DISCORD_BOT_TOKEN") or ""
    alert_channel_id = os.getenv("ALERT_CHANNEL_ID") or None

    return Config(
        interval_seconds = int(task.get("interval_seconds", 30)),
        cooldown_minutes = int(task.get("cooldown_minutes", 3)),
        timezones = {
            "cn": tz.get("cn", "Asia/Shanghai"),
            "us": tz.get("us", "America/New_York"),
            "hk": tz.get("hk", "Asia/Hong_Kong"),
            "crypto": tz.get("crypto", "America/New_York"),
            "default": tz.get("default", "America/New_York"),
        },
        routes = routes,
        thresholds = thresholds,
        discord_token = token,
        alert_channel_id = alert_channel_id,
    )
