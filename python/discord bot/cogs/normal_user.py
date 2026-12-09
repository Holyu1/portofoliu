import discord
from discord import app_commands
from discord.ext import commands
class normal_user(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    @app_commands.command(name="hello", description="Say hello to the bot")
    async def hello(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"Hello, {interaction.user.mention}!")
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author == self.bot.user:
            return
        print(f"{message.author}: {message.content}")
async def setup(bot: commands.Bot):
    await bot.add_cog(normal_user(bot))