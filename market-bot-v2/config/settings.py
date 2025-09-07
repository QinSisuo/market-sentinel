"""
配置管理模块 - 基于原始bot_1m_binance.py的环境变量配置
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# Discord配置
BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
ALERT_CHANNEL_ID = os.getenv("ALERT_CHANNEL_ID")  # 可留空=私信

# 时区配置（按市场）
MARKET_TZ_CN = os.getenv("MARKET_TZ_CN", "Asia/Shanghai")
MARKET_TZ_US = os.getenv("MARKET_TZ_US", "America/New_York")
MARKET_TZ_CRYPTO = os.getenv("MARKET_TZ_CRYPTO", "America/New_York")
MARKET_TZ_DEFAULT = os.getenv("MARKET_TZ_DEFAULT", "America/New_York")

# 阈值与节流（1m联调用值更灵敏）
PCT_UP = float(os.getenv("PCT_UP", "0.001"))        # +0.1%
PCT_DOWN = float(os.getenv("PCT_DOWN", "-0.001"))   # -0.1%

# 检测间隔（秒）
TASK_INTERVAL_SECONDS = int(os.getenv("TASK_INTERVAL_SECONDS", "30"))

# 冷却：优先读分钟，其次读小时（兼容旧配置）
_COOL_MIN = os.getenv("COOLDOWN_MINUTES")
if _COOL_MIN is not None and _COOL_MIN != "":
    COOLDOWN_HOURS = float(_COOL_MIN) / 60.0
else:
    COOLDOWN_HOURS = float(os.getenv("COOLDOWN_HOURS", "0.05"))  # 默认≈3分钟

# 是否启用锤子线检测
ENABLE_HAMMER = os.getenv("ENABLE_HAMMER", "0") in ("1","true","True")

# Binance HTTP
BINANCE_BASE = os.getenv("BINANCE_BASE", "https://api.binance.com")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "10"))

# yfinance 备用（仅股票）
YF_INTERVAL = os.getenv("INTERVAL", "1m")
YF_PERIOD = os.getenv("PERIOD", "7d")

# 数据库路径
DB_PATH = os.getenv("DB_PATH", "market.db")
