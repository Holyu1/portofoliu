import asyncio
import re
from typing import Optional, cast
from urllib.parse import parse_qs, urlparse

import discord
from discord import app_commands
from discord.ext import commands
import imageio_ffmpeg
import yt_dlp


def _parse_youtube_start_time(timestamp: str) -> Optional[int]:
    if timestamp.isdigit():
        return int(timestamp)
    match = re.fullmatch(r'(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?', timestamp.lower())
    if not match or not any(match.groups()):
        return None
    hours, minutes, seconds = (int(value or 0) for value in match.groups())
    return hours * 3600 + minutes * 60 + seconds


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
    'source_address': '0.0.0.0',
    'extractor_args': {'youtube': {'player_client': ['android_vr']}},
}
ytdl = yt_dlp.YoutubeDL(ytdl_format_options)  # type: ignore[arg-type]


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
            await interaction.response.send_message(
                "You must be in a voice channel to use this command.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(thinking=True)

        try:
            voice_channel = interaction.user.voice.channel
            existing_voice = getattr(interaction.guild, "voice_client", None)
            if existing_voice is None:
                vc = await voice_channel.connect()
            else:
                if existing_voice.channel.id != voice_channel.id:
                    await existing_voice.move_to(voice_channel)
                vc = existing_voice

            info = await asyncio.to_thread(ytdl.extract_info, url, download=False)
            if not info:
                raise RuntimeError("YouTube returned no playable media information")

            url2 = info.get('url')
            if not url2:
                formats = info.get('formats') or []
                if formats:
                    url2 = formats[-1].get('url')
            if not url2:
                raise RuntimeError("No playable audio URL was returned")

            start_time = None
            timestamp = parse_qs(urlparse(url).query).get('t', [None])[0]
            if timestamp:
                parsed_timestamp = _parse_youtube_start_time(timestamp)
                if parsed_timestamp is not None:
                    start_time = int(parsed_timestamp)

            ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            vc.play(
                discord.FFmpegPCMAudio(
                    cast(str, url2),
                    executable=ffmpeg_path,
                    before_options=f"-ss {start_time}" if start_time else None,
                ),
                after=lambda error: print(f'Player error: {error}') if error else None,
            )

            await interaction.edit_original_response(
                content=f"Now playing: {info.get('title', 'YouTube audio')}"
            )
        except Exception as exc:
            await interaction.edit_original_response(
                content=f"Could not play that YouTube URL: {exc}"
            )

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