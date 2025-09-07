
import asyncio, discord
from app.config.loader import load_config
from app.interfaces.discord_bot import build_bot
from app.scheduler.loop import MonitorLoop
from app.storage.db import init_db

def main():
    cfg = load_config()
    if not cfg.discord_token:
        raise SystemExit("Missing DISCORD_BOT_TOKEN in .env")
    init_db()
    bot = build_bot()

    @bot.event
    async def on_ready():
        print(f"Loop every {cfg.interval_seconds}s; cooldown {cfg.cooldown_minutes}m")
        loop = MonitorLoop(cfg, bot)
        bot.loop.create_task(loop.run_forever())

    bot.run(cfg.discord_token)

if __name__ == "__main__":
    main()
