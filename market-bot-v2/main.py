"""
主程序入口 - 基于原始bot_1m_binance.py的主函数
"""
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import BOT_TOKEN
from data.database import init_db
from commands.discord_bot import create_bot
from monitoring.loop import create_monitor_task

def main():
    """主函数"""
    init_db()
    if not BOT_TOKEN:
        raise SystemExit("Missing DISCORD_BOT_TOKEN in .env")
    
    bot = create_bot()
    monitor = create_monitor_task(bot)
    
    @bot.event
    async def on_ready():
        monitor.change_interval(seconds=30)  # 使用配置中的间隔
        monitor.start()
    
    bot.run(BOT_TOKEN)

if __name__ == "__main__":
    main()
