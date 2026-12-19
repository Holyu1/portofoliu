import asyncio
import logging
import re
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

import discord
from discord import app_commands
from discord.ext import commands
import imageio_ffmpeg
import yt_dlp
from yt_dlp.utils import DownloadError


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
    'outtmpl': 'downloads/%(id)s.%(ext)s',
    'ffmpeg_location': imageio_ffmpeg.get_ffmpeg_exe(),
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch',
    'source_address': '0.0.0.0',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
}


project_root = Path(__file__).resolve().parent.parent
cookies_path = project_root / "cookies.txt"
if cookies_path.exists():
    ytdl_format_options["cookiefile"] = str(cookies_path)

ydl_opts = ytdl_format_options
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
            if existing_voice is not None and existing_voice.is_connected():
                if existing_voice.channel.id != voice_channel.id:
                    await existing_voice.move_to(voice_channel)
                if existing_voice.is_playing() or existing_voice.is_paused():
                    existing_voice.stop()
                vc = existing_voice
            else:
                vc = await voice_channel.connect(reconnect=True, timeout=20.0)

            Path("downloads").mkdir(parents=True, exist_ok=True)
            raw_info = await asyncio.wait_for(
                asyncio.to_thread(ytdl.extract_info, url, download=True),
                timeout=25.0,
            )
            if not raw_info:
                raise RuntimeError("YouTube returned no playable media information")
            info: Any = dict(raw_info)
            if info.get("entries"):
                info = next((entry for entry in info["entries"] if entry), None)
                if not info:
                    raise RuntimeError("YouTube search returned no playable results")

            audio_path = None
            possible_paths = []
            for downloaded in info.get("requested_downloads") or []:
                path = downloaded.get("filepath")
                if path:
                    possible_paths.append(Path(path))
            for path in (info.get("filepath"), info.get("_filename")):
                if path:
                    possible_paths.append(Path(path))
            if info.get("id"):
                possible_paths.append(Path("downloads") / f"{info['id']}.mp3")

            for path in possible_paths:
                mp3_path = path if path.suffix.lower() == ".mp3" else path.with_suffix(".mp3")
                if mp3_path.is_file():
                    audio_path = str(mp3_path)
                    break

            # Unit tests and failed postprocessing can lack a local file; retain URL fallback.
            audio_source = audio_path or info.get("url")
            if not audio_source:
                raise RuntimeError("No downloaded MP3 or playable audio URL was returned")

            start_time = None
            timestamp = parse_qs(urlparse(url).query).get("t", [None])[0]
            if timestamp:
                start_time = _parse_youtube_start_time(timestamp)

            if not vc.is_connected():
                raise discord.ClientException("Voice client is not connected")

            def after_playback(error):
                if error:
                    message = f"Voice playback error: {error}"
                    print(message)
                    logging.getLogger(__name__).exception(
                        message,
                        exc_info=(type(error), error, error.__traceback__),
                    )
                # Remove the local MP3 file after playback
                if audio_path and Path(audio_path).is_file():
                    try:
                        Path(audio_path).unlink()
                    except Exception as e:
                        logging.getLogger(__name__).exception(
                            "Failed to delete audio file after playback: %s", e
                        )

            before_opts = f"-ss {start_time}" if start_time else None

            source = discord.FFmpegPCMAudio(
                audio_source,
                executable=imageio_ffmpeg.get_ffmpeg_exe(),
                before_options=before_opts,
                options="-vn",
            )
            vc.play(
                discord.PCMVolumeTransformer(source, volume=1.0),
                after=after_playback,
            )
            await interaction.edit_original_response(
                content=f"Now playing: {info.get('title', 'YouTube audio')}"
            )
        except asyncio.TimeoutError:
            await interaction.edit_original_response(
                content="YouTube took too long to respond. Please try again."
            )
        except DownloadError as exc:
            error_text = str(exc)
            lower_error = error_text.lower()
            if "drm" in lower_error:
                message = "This video is DRM-protected and cannot be played."
            elif "sign in" in lower_error or "bot" in lower_error:
                message = "YouTube requested bot verification. Try again later or try a different URL."
            else:
                message = (
                    "YouTube could not download this audio. YouTube may be throttling "
                    "this IP or requiring cookies/bot verification. Please try again later. "
                    f"Details: {exc}"
                )
            await interaction.edit_original_response(content=message)
        except discord.errors.ClientException:
            await interaction.edit_original_response(
                content="Voice client error: already playing or voice channel changed."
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