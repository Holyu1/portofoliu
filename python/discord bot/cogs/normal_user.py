import discord
from discord import app_commands
from discord.ext import commands
import youtube_dl
youtube_dl.utils.bug_reports_message = lambda: ''
ytdl_format_options = {
    'format': 'bestaudio/best',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'auto',
    'source_address': '0.0.0.0',  # bind to ipv4 since ipv6 addresses cause issues sometimes
}
ytdl = youtube_dl.YoutubeDL(ytdl_format_options)
class normal_user(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    @app_commands.command(name="hello", description="Say hello to the bot")
    async def hello(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"Hello, {interaction.user.mention}!")
    @app_commands.command(name="yt", description="Play a YouTube video in a voice channel")
    async def yt(self, interaction: discord.Interaction, url: str):
        # Check if the user is in a voice channel
        if interaction.user.voice is None:
            await interaction.response.send_message("You must be in a voice channel to use this command.", ephemeral=True)
            return

        # Get the voice channel of the user
        voice_channel = interaction.user.voice.channel

        # Connect to the voice channel
        vc = await voice_channel.connect()

        # Download the audio from YouTube
        info = ytdl.extract_info(url, download=False)
        url2 = info['formats'][0]['url']

        # Play the audio in the voice channel
        vc.play(discord.FFmpegPCMAudio(url2), after=lambda e: print(f'Player error: {e}') if e else None)

        await interaction.response.send_message(f"Now playing: {info['title']}")
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author == self.bot.user:
            return
        print(f"{message.author}: {message.content}")

async def setup(bot: commands.Bot):
    await bot.add_cog(normal_user(bot))