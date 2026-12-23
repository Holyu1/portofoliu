import asyncio
import audioop
import importlib
import importlib.metadata
import logging
import os
import re
import shutil
import tempfile
import time
import urllib.parse
from pathlib import Path
from typing import Any, cast

import discord
import yt_dlp as youtube_dl
from discord import app_commands
from discord.ext import commands
from yt_dlp.utils import DownloadError


logger = logging.getLogger(__name__)


# Suppress noise about console usage from errors
youtube_dl.utils.bug_reports_message = lambda *args, **kwargs: ''


try:
    import imageio_ffmpeg
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    imageio_ffmpeg = None
    ffmpeg_path = "ffmpeg"

PROJECT_DIR = Path(__file__).resolve().parents[1]
DOWNLOADS_DIR = PROJECT_DIR / "downloads"
TEMP_AUDIO_DIR = Path(tempfile.gettempdir()) / "discord_bot_audio"
TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
SEARCH_RESULT_LIMIT = 10
FFMPEG_STDERR_LOG_PATH = PROJECT_DIR / "ffmpeg_stderr.log"


def safe_delete_file(file_path: str, retries: int = 3, delay: float = 0.25) -> None:
    """Safely removes a local file, retrying briefly if locked by FFmpeg on Windows."""
    if not file_path or not os.path.exists(file_path):
        return
    for attempt in range(retries):
        try:
            os.remove(file_path)
            return
        except OSError:
            if attempt < retries - 1:
                time.sleep(delay)


def _delete_audio_files(directory: Path) -> None:
    """Remove stale transient audio files from a bot-owned directory."""
    if not directory.is_dir():
        return
    for path in directory.iterdir():
        if path.is_file() and path.suffix.lower() in {".mp3", ".webm", ".m4a", ".part", ".part-frag"}:
            safe_delete_file(str(path))


_delete_audio_files(TEMP_AUDIO_DIR)
_delete_audio_files(DOWNLOADS_DIR)


ytdl_format_options = {
    'format': 'bestaudio/best',
    'outtmpl': str(TEMP_AUDIO_DIR / '%(id)s.%(ext)s'),
    'ffmpeg_location': ffmpeg_path,
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch1',
    'source_address': '0.0.0.0',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
}
ffmpeg_options = {'options': '-vn', 'executable': ffmpeg_path}

ytdl = youtube_dl.YoutubeDL(cast(Any, ytdl_format_options))
_startup_diagnostics_logged = False


def _extract_search_info(search_query: str):
    search_options = dict(ytdl_format_options)
    search_options["extract_flat"] = "in_playlist"
    with youtube_dl.YoutubeDL(cast(Any, search_options)) as search_ytdl:
        return search_ytdl.extract_info(search_query, download=False)


def _log_startup_diagnostics():
    global _startup_diagnostics_logged
    if _startup_diagnostics_logged:
        return
    _startup_diagnostics_logged = True

    try:
        logger.info("Voice diagnostics: discord.py version=%s", discord.__version__)

        try:
            opus_loaded = discord.opus.is_loaded()
            if not opus_loaded:
                try:
                    discord.opus._load_default()
                except Exception:
                    logger.exception("Voice diagnostics: loading the default Opus library failed")
                opus_loaded = discord.opus.is_loaded()
            logger.info("Voice diagnostics: Opus loaded=%s", opus_loaded)
        except Exception:
            logger.exception("Voice diagnostics: checking/loading Opus failed")

        for module_name, distribution_name in (("nacl", "PyNaCl"), ("davey", "davey")):
            try:
                importlib.import_module(module_name)
                try:
                    version = importlib.metadata.version(distribution_name)
                except importlib.metadata.PackageNotFoundError:
                    version = "unknown"
                logger.info(
                    "Voice diagnostics: %s import=available version=%s",
                    module_name,
                    version,
                )
            except Exception as exc:
                logger.info("Voice diagnostics: %s import=unavailable error=%s", module_name, exc)

        try:
            resolved_ffmpeg_path = shutil.which(os.fspath(ffmpeg_path))
            if resolved_ffmpeg_path is not None:
                resolved_ffmpeg_path = str(Path(resolved_ffmpeg_path).resolve())
            else:
                candidate = Path(ffmpeg_path).resolve()
                if candidate.is_file():
                    resolved_ffmpeg_path = str(candidate)
            ffmpeg_exists = resolved_ffmpeg_path is not None
            if resolved_ffmpeg_path is None:
                resolved_ffmpeg_path = ffmpeg_path
        except Exception:
            resolved_ffmpeg_path = ffmpeg_path
            ffmpeg_exists = False
        logger.info(
            "Voice diagnostics: ffmpeg_path=%s exists=%s downloads_dir=%s",
            resolved_ffmpeg_path,
            ffmpeg_exists,
            DOWNLOADS_DIR.resolve(),
        )
    except Exception:
        try:
            logger.exception("Voice diagnostics could not be completed; continuing startup")
        except Exception:
            pass


class AudioSourceMonitor(discord.AudioSource):
    """Measure the first five seconds of PCM without delaying audio reads."""

    def __init__(self, source):
        self.source = source
        self.frames_read = 0
        self.peak = 0
        self._reported = False

    def read(self):
        try:
            frame = self.source.read()
        except Exception as exc:
            try:
                logger.warning("Audio source read failed: %s", exc)
            except Exception:
                pass
            return b""

        try:
            if isinstance(frame, bytes) and frame:
                self.frames_read += 1
                if self.frames_read <= 250:
                    self.peak = max(self.peak, audioop.max(frame, 2))
                if self.frames_read == 250 and not self._reported:
                    self._reported = True
                    try:
                        logger.info(
                            "FFmpeg audio check: frames_read=%s peak_sample=%s",
                            self.frames_read,
                            self.peak,
                        )
                        if self.peak == 0:
                            logger.warning("FFmpeg produced only silence")
                    except Exception:
                        pass
        except Exception as exc:
            try:
                logger.warning("Could not inspect an audio frame: %s", exc)
            except Exception:
                pass
        return frame

    def cleanup(self):
        try:
            return self.source.cleanup()
        except Exception as exc:
            try:
                logger.warning("Audio source cleanup failed: %s", exc)
            except Exception:
                pass
            return None

    def is_opus(self):
        try:
            return self.source.is_opus()
        except Exception:
            return False


def parse_timestamp_seconds(url: str) -> int:
    parsed = urllib.parse.urlparse(url)
    values = urllib.parse.parse_qs(parsed.query)
    raw = values.get("t", [None])[0]

    if raw is None:
        fragment = urllib.parse.parse_qs(parsed.fragment)
        raw = fragment.get("t", [None])[0]

    if not raw:
        return 0

    raw = raw.strip().lower()
    if raw.isdigit():
        return int(raw)

    total = 0
    for amount, unit in re.findall(r"(\d+)\s*([hms])", raw):
        total += int(amount) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total


def is_url(value: str) -> bool:
    cleaned = value.strip()
    if not cleaned:
        return False
    parsed = urllib.parse.urlparse(cleaned)
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


def select_most_popular_entry(entries) -> dict | None:
    if not isinstance(entries, (list, tuple)) or not entries:
        return None

    valid_entries = [
        entry
        for entry in entries
        if isinstance(entry, dict)
        and any(
            isinstance(entry.get(key), str) and entry.get(key)
            for key in ("webpage_url", "url", "id")
        )
    ]
    if not valid_entries:
        return None

    def popularity_score(entry):
        raw_views = entry.get("view_count")
        if isinstance(raw_views, (int, float)) and not isinstance(raw_views, bool):
            return raw_views
        return -1

    return max(valid_entries, key=popularity_score)


def entry_to_video_url(entry: dict) -> str:
    webpage_url = entry.get("webpage_url")
    if isinstance(webpage_url, str) and webpage_url:
        return webpage_url

    video_id = entry.get("id")
    if isinstance(video_id, str) and video_id:
        return f"https://www.youtube.com/watch?v={video_id}"

    url = entry.get("url")
    if isinstance(url, str) and url:
        return url

    raise ValueError("Selected YouTube video did not contain a playable URL.")


def _log_voice_telemetry(voice_client, stage):
    connected = getattr(voice_client, "is_connected", None)
    playing = getattr(voice_client, "is_playing", None)
    channel = getattr(voice_client, "channel", None)
    source = getattr(voice_client, "source", None)
    guild = getattr(voice_client, "guild", None)
    bot_member = getattr(guild, "me", None)
    voice_state = getattr(bot_member, "voice", None)
    permissions = None
    permission_lookup = getattr(channel, "permissions_for", None)
    if callable(permission_lookup) and bot_member is not None:
        try:
            permissions = permission_lookup(bot_member)
        except Exception as exc:
            logger.warning("Could not inspect voice channel permissions: %s", exc)

    logger.info(
        "Voice telemetry stage=%s connected=%s playing=%s channel_id=%s "
        "voice_gateway_heartbeat_ack_latency=%s average_heartbeat_ack_latency=%s "
        "effective_volume=%s server_muted=%s server_deafened=%s self_muted=%s "
        "self_deafened=%s suppressed=%s permission_connect=%s permission_speak=%s",
        stage,
        connected() if callable(connected) else None,
        playing() if callable(playing) else None,
        getattr(channel, "id", None),
        getattr(voice_client, "latency", None),
        getattr(voice_client, "average_latency", None),
        getattr(source, "volume", None),
        getattr(voice_state, "mute", None),
        getattr(voice_state, "deaf", None),
        getattr(voice_state, "self_mute", None),
        getattr(voice_state, "self_deaf", None),
        getattr(voice_state, "suppress", None),
        getattr(permissions, "connect", None),
        getattr(permissions, "speak", None),
    )


def after_playback(error, filepath=None, voice_client=None, title=None, stderr_file=None):
    if error:
        logger.error("Voice audio player failed for %r: %s", title, error)
    else:
        logger.info(
            "Local voice audio source completed for %r without a player error; "
            "Discord does not expose an audio-packet receipt acknowledgement.",
            title,
        )

    if voice_client is not None:
        _log_voice_telemetry(voice_client, "playback_finished")

    if stderr_file is None and voice_client is not None:
        try:
            stderr_file = getattr(getattr(voice_client, "source", None), "stderr_file", None)
        except Exception:
            stderr_file = None

    if stderr_file is not None:
        try:
            stderr_file.close()
        except Exception as exc:
            logger.warning("Could not close the FFmpeg stderr log: %s", exc)

    if filepath:
        safe_delete_file(str(filepath))


class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        try:
            super().__init__(source, volume)
        except (TypeError, AttributeError, discord.ClientException):
            self.original = source
            self.volume = volume

        self.data = data
        self.title = data.get("title")
        self.url = data.get("url")
        self.filepath = None
        self.stderr_file: Any = None

    def cleanup(self):
        """Clean up FFmpeg resources and delete the transient local MP3."""
        try:
            super().cleanup()
        except Exception:
            try:
                self.original.cleanup()
            except Exception:
                pass
        if self.stderr_file is not None:
            try:
                self.stderr_file.close()
            except Exception:
                pass
        if self.filepath:
            safe_delete_file(str(self.filepath))


    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        del loop
        query = (url or "").strip()
        if not query:
            raise ValueError("Please provide a YouTube URL or search words.")

        if is_url(query):
            data = await asyncio.wait_for(
                asyncio.to_thread(ytdl.extract_info, query, download=not stream),
                timeout=50.0,
            )
        else:
            search_query = f"ytsearch{SEARCH_RESULT_LIMIT}:{query}"
            search_data = await asyncio.wait_for(
                asyncio.to_thread(_extract_search_info, search_query),
                timeout=50.0,
            )
            if not isinstance(search_data, dict):
                raise ValueError("YouTube did not return valid audio metadata")

            selected_entry = select_most_popular_entry(search_data.get("entries"))
            if selected_entry is None:
                raise ValueError("YouTube search did not return any playable videos.")

            selected_url = entry_to_video_url(selected_entry)
            data = await asyncio.wait_for(
                asyncio.to_thread(ytdl.extract_info, selected_url, download=not stream),
                timeout=50.0,
            )

        if not isinstance(data, dict):
            raise ValueError("YouTube did not return valid audio metadata")

        entries = data.get("entries")
        if isinstance(entries, list) and entries:
            data = next((entry for entry in entries if isinstance(entry, dict)), None)
            if data is None:
                raise ValueError("YouTube playlist did not contain any playable entries")

        if stream:
            filename = data.get("url")
            if not filename:
                raise ValueError("YouTube did not return a playable stream URL")
        else:
            video_id = data.get("id")
            mp3_path = DOWNLOADS_DIR / f"{video_id}.mp3" if video_id else None

            candidates = []
            if video_id:
                candidates.append(TEMP_AUDIO_DIR / f"{video_id}.mp3")
            if mp3_path is not None:
                candidates.append(mp3_path)

            prepared = ytdl.prepare_filename(cast(Any, data))
            if prepared:
                prepared_path = Path(prepared)
                candidates.append(prepared_path)
                candidates.append(prepared_path.with_suffix(".mp3"))

            found = next((
                candidate for candidate in candidates
                if candidate.is_file() and candidate.stat().st_size > 0
            ), None)

            if found is None:
                expected_path = mp3_path or DOWNLOADS_DIR / "<unknown-id>.mp3"
                raise FileNotFoundError(
                    f"Downloaded MP3 file was not found locally: {expected_path}"
                )
            filename = str(found.resolve())
            logger.info(
                "Verified local MP3 path=%s size_bytes=%s",
                filename,
                found.stat().st_size,
            )

        offset = parse_timestamp_seconds(query) if is_url(query) else 0
        source_options = dict(ffmpeg_options)
        if offset:
            source_options["before_options"] = f"-ss {offset}"

        if not stream:
            filepath = str(Path(filename).resolve())
        else:
            filepath = None

        stderr_file = open(FFMPEG_STDERR_LOG_PATH, "ab")
        try:
            audio_source = discord.FFmpegPCMAudio(
                filename,
                stderr=stderr_file,
                **source_options,
            )
        except Exception:
            stderr_file.close()
            if not stream:
                safe_delete_file(str(Path(filename).resolve()))
            raise

        try:
            player = cls(AudioSourceMonitor(audio_source), data=data, volume=0.5)
        except Exception:
            try:
                audio_source.cleanup()
            except Exception:
                pass
            stderr_file.close()
            if filepath:
                safe_delete_file(filepath)
            raise
        player.filepath = filepath
        player.stderr_file = stderr_file
        return player


class normal_user(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def cog_unload(self):
        """Remove transient audio files when the cog is unloaded."""
        _delete_audio_files(TEMP_AUDIO_DIR)
        _delete_audio_files(DOWNLOADS_DIR)

    @app_commands.command(name="hello", description="Say hello to the bot")
    async def hello(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"Hello, {interaction.user.mention}!")

    @app_commands.command(name="yt", description="Play a YouTube video in a voice channel")
    async def yt(self, interaction: discord.Interaction, url: str):
        voice_state = getattr(interaction.user, "voice", None)
        if (
            interaction.guild is None
            or voice_state is None
            or voice_state.channel is None
        ):
            await interaction.response.send_message(
                "You must be in a voice channel to use this command.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(thinking=True)

        player = None
        playback_started = False
        try:
            loop = asyncio.get_running_loop()
            player = await asyncio.wait_for(
                YTDLSource.from_url(url, loop=loop, stream=False),
                timeout=55.0,
            )
            vc = await self._connect_voice(interaction)
            if vc is None:
                return

            vc.play(
                player,
                after=lambda error: after_playback(
                    error,
                    getattr(player, "filepath", None),
                    voice_client=vc,
                    title=player.title,
                    stderr_file=getattr(player, "stderr_file", None),
                ),
            )
            playback_started = True
            _log_voice_telemetry(vc, "playback_started")
            await interaction.edit_original_response(content=f"Now playing: {player.title}")
        except asyncio.TimeoutError:
            await interaction.edit_original_response(
                content="YouTube took too long to respond. Please try again."
            )
        except DownloadError as exc:
            lower_error = str(exc).lower()
            if "ffmpeg not found" in lower_error:
                message = "FFmpeg is missing or not configured correctly. Install FFmpeg or verify the imageio_ffmpeg executable."
            elif "drm protected" in lower_error:
                message = "This video is DRM-protected. Try an unofficial or lyric video instead."
            elif "sign in" in lower_error or "bot verification" in lower_error:
                message = "YouTube is requiring bot verification or cookies. Try again later or use another URL."
            elif "403" in lower_error:
                message = (
                    "YouTube could not download this audio; YouTube requested bot verification. "
                    "Try again later or try a different URL. "
                    f"Details: {exc}"
                )
            else:
                message = f"YouTube could not download this audio: {exc}"
            await interaction.edit_original_response(content=message)
        except Exception as exc:
            await interaction.edit_original_response(
                content=f"Could not play that YouTube URL: {exc}"
            )
        finally:
            if player is not None and not playback_started:
                try:
                    player.cleanup()
                except Exception:
                    logger.debug("Could not clean up an unstarted audio player", exc_info=True)
                stderr_file = getattr(player, "stderr_file", None)
                if stderr_file is not None:
                    try:
                        stderr_file.close()
                    except Exception:
                        logger.debug("Could not close the unstarted player's stderr log", exc_info=True)

    async def _connect_voice(self, interaction: discord.Interaction):
        voice_channel = interaction.user.voice.channel
        vc = getattr(interaction.guild, "voice_client", None)

        if vc is None:
            vc = await voice_channel.connect(reconnect=True, timeout=20.0)
        elif getattr(vc, "channel", None) is not None and vc.channel.id != voice_channel.id:
            await vc.move_to(voice_channel)

        is_connected = getattr(vc, "is_connected", None)
        if callable(is_connected) and not is_connected():
            vc = await voice_channel.connect(reconnect=True, timeout=20.0)


        is_playing = getattr(vc, "is_playing", None)
        is_paused = getattr(vc, "is_paused", None)
        if (callable(is_playing) and is_playing()) or (callable(is_paused) and is_paused()):
            source = getattr(vc, "source", None)
            if source is not None:
                cleanup = getattr(source, "cleanup", None)
                if callable(cleanup):
                    try:
                        cleanup()
                    except Exception:
                        logger.debug("Could not clean up replaced voice source", exc_info=True)
            stop = getattr(vc, "stop", None)
            if callable(stop):
                stop()

        return vc


    @app_commands.command(name="volume", description="Change the voice playback volume")
    @app_commands.describe(volume="Volume percentage")
    async def volume(self, interaction: discord.Interaction, volume: int):
        vc = getattr(interaction.guild, "voice_client", None)
        if vc is None:
            await interaction.response.send_message("Not connected to a voice channel.", ephemeral=True)
            return

        vc.source.volume = volume / 100

    @app_commands.command(name="stop", description="Stop the playback")
    async def stop(self, interaction: discord.Interaction):
        vc = getattr(interaction.guild, "voice_client", None)
        if vc is None:
            await interaction.response.send_message("Not connected to a voice channel.", ephemeral=True)
            return

        source = getattr(vc, "source", None)
        cleanup = getattr(source, "cleanup", None)
        if callable(cleanup):
            try:
                cleanup()
            except Exception:
                logger.debug("Could not clean up source on voice stop", exc_info=True)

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
    _log_startup_diagnostics()
    await bot.add_cog(normal_user(bot))