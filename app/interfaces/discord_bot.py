
import re, discord
from discord.ext import commands
from ..storage import db

def parse_symbols(args: tuple[str, ...]) -> list[str]:
    raw = " ".join(args)
    raw = raw.replace("/", " ")
    cleaned = re.sub(r"[，,;；]+", " ", raw)
    syms = [s.upper().strip() for s in cleaned.split() if s.strip()]
    ok, seen, out = [], set(), []
    for s in syms:
        if re.fullmatch(r"[A-Z0-9\-\.]+", s):
            ok.append(s)
    for s in ok:
        if s not in seen:
            seen.add(s); out.append(s)
    return out[:100]

def build_bot() -> commands.Bot:
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready():
        db.init_db()
        print(f"✅ Logged in as {bot.user} (id={bot.user.id})")

    @bot.command(name="watch")
    async def watch(ctx: commands.Context, *symbols):
        syms = parse_symbols(symbols)
        if not syms:
            return await ctx.reply("用法：`!watch AAPL,TSLA` 或 `!watch BTC-USD ETH-USD`")
        for s in syms:
            db.add_watch(str(ctx.author.id), s)
        await ctx.reply("已加入：" + ", ".join(syms))

    @bot.command(name="unwatch")
    async def unwatch(ctx: commands.Context, *symbols):
        syms = parse_symbols(symbols)
        if not syms: return await ctx.reply("用法：`!unwatch AAPL` 或 `!unwatch AAPL,TSLA`")
        removed, not_found = [], []
        for s in syms:
            (removed if db.remove_watch(str(ctx.author.id), s) else not_found).append(s)
        parts = []
        if removed: parts.append("已移除：" + ", ".join(removed))
        if not_found: parts.append("未找到：" + ", ".join(not_found))
        await ctx.reply("；".join(parts) if parts else "无改动。")

    @bot.command(name="list")
    async def list_cmd(ctx: commands.Context):
        items = db.list_watch(str(ctx.author.id))
        if items:
            await ctx.reply("你在监控：" + "，".join(items))
        else:
            await ctx.reply("清单为空，使用 `!watch ...` 添加。")

    @bot.command(name="clear")
    async def clear_cmd(ctx: commands.Context):
        n = db.clear_watch(str(ctx.author.id))
        await ctx.reply(f"已清空（{n} 条）。")

    @bot.command(name="patterns")
    async def patterns(ctx: commands.Context):
        await ctx.reply("当前规则：1m 急涨/急跌（阈值在 config.yaml），可选 hammer。")

    return bot
