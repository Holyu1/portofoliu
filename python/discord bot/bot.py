import logging
import discord
from discord.ext import commands
import config
botlogger = logging.getLogger('bot')
class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents = intents, command_prefix=commands.when_mentioned)
    async def setup_hook(self):
        await self.load_extension('cogs.normal_user')
        await self.tree.sync()
    async def on_ready(self):
        print(f'Logged in as {self.user} (ID: {self.user.id})')
