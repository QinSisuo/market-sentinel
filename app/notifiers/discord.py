
import discord

class DiscordNotifier:
    def __init__(self, bot: discord.Client, alert_channel_id: str | None):
        self.bot = bot
        self.alert_channel_id = alert_channel_id

    async def send(self, user_id: str, message: str):
        try:
            user = await self.bot.fetch_user(int(user_id))
            if self.alert_channel_id:
                ch = self.bot.get_channel(int(self.alert_channel_id))
                if ch:
                    await ch.send(f"{user.mention}\n{message}")
                    return
            await user.send(message)
        except Exception as e:
            print(f"send error for user {user_id}: {e}")
