import discord
from discord import app_commands
from discord.ext import commands
import youtube_dl

youtube_dl.utils.bug_reports_message = lambda: ''
ytdl_format_options = {
    'format': 'bestaudio/best',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(extractor)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'source_address': '0.0.0.0',
}
ytdl = youtube_dl.YoutubeDL(ytdl_format_options)


class normal_user(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="hello", description="Say hello to the bot")
    async def hello(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"Hello, {interaction.user.mention}!")

    @app_commands.command(name="yt", description="Play a YouTube video in a voice channel")
    @app_commands.describe(url="YouTube video URL or search query")
    async def yt(self, interaction: discord.Interaction, url: str):
        if interaction.user.voice is None:
            await interaction.response.send_message("You must be in a voice channel to use this command.", ephemeral=True)
            return

        voice_channel = interaction.user.voice.channel
        vc = await voice_channel.connect()
        info = ytdl.extract_info(url, download=False)
        url2 = info['formats'][0]['url']
        vc.play(discord.FFmpegPCMAudio(url2), after=lambda e: print(f'Player error: {e}') if e else None)
        await interaction.response.send_message(f"Now playing: {info['title']}")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author == self.bot.user:
            return
        try:
            content = message.content
        except Exception as exc:
            content = None
            content_error = exc
        else:
            content_error = None

        if content_error is not None or not isinstance(content, str):
            reason = f"Invalid message.content type or access: {content_error or type(content).__name__}"
            runner = getattr(self.bot, "run_command_unittests", None)
            if callable(runner):
                await runner(reason)
            else:
                print(reason)
            return

        print(f"{message.author}: {content}")

        process_commands = getattr(self.bot, "process_commands", None)
        if callable(process_commands):
            await process_commands(message)
async def setup(bot: commands.Bot):
    await bot.add_cog(normal_user(bot))