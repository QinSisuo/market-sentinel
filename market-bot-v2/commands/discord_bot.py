"""
Discord Bot命令模块 - 基于原始bot_1m_binance.py的Discord命令
"""
import discord
from discord.ext import commands
from data.database import init_db, add_watch, remove_watch, clear_watch, list_watch
from commands.parser import parse_symbols
from config.settings import PCT_UP, PCT_DOWN, ENABLE_HAMMER, MARKET_TZ_CN, MARKET_TZ_US, MARKET_TZ_CRYPTO, TASK_INTERVAL_SECONDS, COOLDOWN_HOURS

def create_bot() -> commands.Bot:
    """创建Discord Bot实例"""
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready():
        print(f"✅ (1m-binance) Logged in as {bot.user} (id={bot.user.id}) | loop={TASK_INTERVAL_SECONDS}s")
        init_db()

    @bot.command(name="watch")
    async def watch_cmd(ctx: commands.Context, *symbols):
        syms = parse_symbols(symbols)
        if not syms:
            return await ctx.reply("用法：`!watch BTC-USD` 或 `!watch BTC-USD,ETH-USD` 或 `!watch AAPL TSLA`")
        added, dup = add_watch(str(ctx.author.id), syms)
        parts = []
        if added: parts.append("已加入：" + ", ".join(added))
        if dup:   parts.append("已存在：" + ", ".join(dup))
        await ctx.reply("；".join(parts))

    @bot.command(name="unwatch")
    async def unwatch_cmd(ctx: commands.Context, *symbols):
        syms = parse_symbols(symbols)
        if not syms:
            return await ctx.reply("用法：`!unwatch BTC-USD` 或 `!unwatch BTC-USD,ETH-USD`")
        removed, not_found = remove_watch(str(ctx.author.id), syms)
        parts = []
        if removed:   parts.append("已移除：" + ", ".join(removed))
        if not_found: parts.append("未找到：" + ", ".join(not_found))
        await ctx.reply("；".join(parts) if parts else "无改动。")

    @bot.command(name="clear")
    async def clear_cmd(ctx: commands.Context):
        cnt = clear_watch(str(ctx.author.id))
        await ctx.reply(f"已清空你的监控清单(共 {cnt} 条)。")

    @bot.command(name="list")
    async def list_cmd(ctx: commands.Context):
        items = list_watch(str(ctx.author.id))
        if items:
            await ctx.reply("你正在监控(1m)：`" + "`, `".join(items) + "`")
        else:
            await ctx.reply("你还没有添加任何标的，使用 `!watch BTC-USD` 开始。")

    @bot.command(name="patterns")
    async def patterns(ctx: commands.Context):
        txt = (
            "当前监控(1分钟K)：\n"
            f"• 急速上涨：相邻 1 分钟涨幅 ≥ {PCT_UP*100:.2f}%\n"
            f"• 急速下跌：相邻 1 分钟跌幅 ≤ {PCT_DOWN*100:.2f}%\n"
            f"• 锤子线(可选，噪音较大)：ENABLE_HAMMER={ENABLE_HAMMER}\n"
            "• 时间戳时区：按标的所属市场自动选择\n"
            f"  - A股：{MARKET_TZ_CN}  | 美股：{MARKET_TZ_US}  | 加密：{MARKET_TZ_CRYPTO}\n"
            f"(每 {TASK_INTERVAL_SECONDS}s 检测 · 冷却约 {COOLDOWN_HOURS*60:.0f} 分钟)"
        )
        await ctx.reply(txt)

    return bot
