
# Market Bot — Fully Migrated Version

This is a complete, modular migration of your current `bot_1m_binance.py` into a layered project.

- Crypto via **Binance REST** (1m)
- Stocks via **yfinance** (1m)
- Per-market timezone in alerts (CN/US/HK/Crypto)
- Commands: `!watch`, `!unwatch`, `!list`, `!clear`, `!patterns`
- Cooldown per (user, symbol, pattern), configurable scan interval
- Batch add/remove with spaces/commas (EN/CN punctuation)
- Alerts can go to DM or a fixed channel (`ALERT_CHANNEL_ID`)

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env
# Fill DISCORD_BOT_TOKEN; optionally ALERT_CHANNEL_ID
# Tweak config.yaml thresholds/timezones/intervals if needed

python -m app.main
```

## Notes
- Defaults: 30s scan, 3 minutes cooldown; +0.1% / -0.1% for 1m spike rules.
- Timezone mapping is in `config.yaml`. A-share -> Asia/Shanghai, US/HK/Crypto -> America/New_York by default.
