import asyncio
import audioop
import importlib
import importlib.metadata
import itertools
import logging
import os
import re
import shutil
import tempfile
import threading
import time
import urllib.parse
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, cast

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
COOKIES_PATH = PROJECT_DIR / "cooki.txt"
if COOKIES_PATH.is_file():
    ytdl_format_options["cookiefile"] = str(COOKIES_PATH)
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
            except Exception:
                logger.info("Voice diagnostics: %s import=unavailable error=%s", module_name, Exception)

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
            "Voice diagnostics: ffmpeg_path=%s exists=%s temp_audio_dir=%s",
            resolved_ffmpeg_path,
            ffmpeg_exists,
            TEMP_AUDIO_DIR.resolve(),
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
        except Exception:
            try:
                logger.warning("Audio source read failed: %s", Exception)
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
        except Exception:
            try:
                logger.warning("Could not inspect an audio frame: %s", Exception)
            except Exception:
                pass
        return frame

    def cleanup(self):
        try:
            return self.source.cleanup()
        except Exception:
            try:
                logger.warning("Audio source cleanup failed: %s", Exception)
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


def after_playback(
    error,
    filepath=None,
    voice_client=None,
    title=None,
    stderr_file=None,
    *,
    on_finished: Callable[[Any], Any] | None = None,
    loop: asyncio.AbstractEventLoop | None = None,
    release_filepath: Callable[[str], bool] | None = None,
    register_future: Callable[[Any], None] | None = None,
    unregister_future: Callable[[Any], None] | None = None,
):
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
        should_delete = True
        if callable(release_filepath):
            try:
                should_delete = bool(release_filepath(str(filepath)))
            except Exception:
                logger.warning("Could not release tracked audio filepath", exc_info=True)
                should_delete = True
        if should_delete:
            safe_delete_file(str(filepath))

    if on_finished is not None and loop is not None:
        if loop.is_closed():
            logger.debug("Skipping global queue advancement because the event loop is closed")
            return

        coro = None
        try:
            coro = on_finished(error)
            future = asyncio.run_coroutine_threadsafe(coro, loop)
        except Exception:
            if coro is not None and asyncio.iscoroutine(coro):
                coro.close()
            logger.exception("Could not schedule global queue advancement")
            return

        if callable(register_future):
            register_future(future)

        def _finalize_future(completed_future):
            if callable(unregister_future):
                unregister_future(completed_future)
            if completed_future.cancelled():
                return
            exc = completed_future.exception()
            if exc is not None:
                logger.error("Global queue advancement failed: %s", exc, exc_info=exc)

        future.add_done_callback(_finalize_future)


@dataclass
class QueuedTrack:
    owner_id: int
    player: "YTDLSource"
    title: str
    guild: Any
    voice_channel: Any
    requester: Any
    interaction: Any


def _same_guild(guild_a: Any, guild_b: Any) -> bool:
    if guild_a is None or guild_b is None:
        return False
    id_a = getattr(guild_a, "id", None)
    id_b = getattr(guild_b, "id", None)
    if id_a is not None and id_b is not None:
        return id_a == id_b
    return guild_a is guild_b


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

    def cleanup(self, *, delete_file: bool = True):
        """Clean up FFmpeg resources and optionally delete the transient local MP3."""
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
        if delete_file and self.filepath:
            safe_delete_file(str(self.filepath))


    @classmethod
    async def from_url(cls, url, *, loop=None):
        del loop
        query = (url or "").strip()
        if not query:
            raise ValueError("Please provide a YouTube URL or search words.")

        if is_url(query):
            data = await asyncio.wait_for(
                asyncio.to_thread(ytdl.extract_info, query, download=True),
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
                asyncio.to_thread(ytdl.extract_info, selected_url, download=True),
                timeout=50.0,
            )

        if not isinstance(data, dict):
            raise ValueError("YouTube did not return valid audio metadata")

        entries = data.get("entries")
        if isinstance(entries, list) and entries:
            data = next((entry for entry in entries if isinstance(entry, dict)), None)
            if data is None:
                raise ValueError("YouTube playlist did not contain any playable entries")

        video_id = data.get("id")
        mp3_path = TEMP_AUDIO_DIR / f"{video_id}.mp3" if video_id else None
        candidates = []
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
            expected_path = mp3_path or TEMP_AUDIO_DIR / "<unknown-id>.mp3"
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
        filepath = str(Path(filename).resolve())
        stderr_file = open(FFMPEG_STDERR_LOG_PATH, "ab")
        try:
            audio_source = discord.FFmpegPCMAudio(
                filename,
                stderr=stderr_file,
                **source_options,
            )
        except Exception:
            stderr_file.close()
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
        self._queue: deque[QueuedTrack] = deque()
        self._queue_lock = asyncio.Lock()
        self._queue_lock_loop: asyncio.AbstractEventLoop | None = None
        self._active_item: QueuedTrack | None = None
        self._active_vc: Any = None
        self._active_guild: Any = None
        self._active_channel: Any = None
        self._playback_generation = 0
        self._owner_ids = itertools.count(1)
        self._file_lock = threading.Lock()
        self._file_owners: dict[str, set[int]] = {}
        self._pending_futures: set[Any] = set()
        self._unloading = False

    def _get_queue_lock(self) -> asyncio.Lock:
        """Return the global queue lock bound to the currently running event loop."""
        current_loop = asyncio.get_running_loop()
        if self._queue_lock_loop is not current_loop:
            self._queue_lock = asyncio.Lock()
            self._queue_lock_loop = current_loop
        return self._queue_lock

    def _reserve_filepath(self, filepath: str | None, owner_id: int) -> None:
        if not filepath:
            return
        resolved = str(Path(filepath).resolve())
        with self._file_lock:
            self._file_owners.setdefault(resolved, set()).add(owner_id)

    def _release_filepath(self, filepath: str | None, owner_id: int) -> bool:
        if not filepath:
            return False
        resolved = str(Path(filepath).resolve())
        with self._file_lock:
            owners = self._file_owners.get(resolved)
            if not owners or owner_id not in owners:
                return False
            owners.discard(owner_id)
            if not owners:
                self._file_owners.pop(resolved, None)
                return True
            return False

    def _register_future(self, future: Any) -> None:
        with self._file_lock:
            self._pending_futures.add(future)

    def _unregister_future(self, future: Any) -> None:
        with self._file_lock:
            self._pending_futures.discard(future)

    def _is_vc_busy(self, vc: Any) -> bool:
        if vc is None:
            return False
        is_playing = getattr(vc, "is_playing", None)
        is_paused = getattr(vc, "is_paused", None)
        return bool(
            (callable(is_playing) and is_playing())
            or (callable(is_paused) and is_paused())
        )

    def _cleanup_player(self, player: Any, owner_id: int) -> None:
        if player is None:
            return
        filepath = getattr(player, "filepath", None)
        delete_file = self._release_filepath(filepath, owner_id) if filepath else False
        try:
            player.cleanup(delete_file=delete_file)
        except TypeError:
            try:
                player.cleanup()
            except Exception:
                logger.debug("Could not clean up audio player", exc_info=True)
        except Exception:
            logger.debug("Could not clean up audio player", exc_info=True)
        stderr_file = getattr(player, "stderr_file", None)
        if stderr_file is not None:
            try:
                stderr_file.close()
            except Exception:
                logger.debug("Could not close audio player stderr log", exc_info=True)
        if delete_file and filepath:
            safe_delete_file(str(filepath))

    def _cleanup_track(self, item: QueuedTrack | None) -> None:
        if item is None:
            return
        self._cleanup_player(item.player, item.owner_id)

    def _clear_active_state(self) -> tuple[QueuedTrack | None, Any, Any, Any]:
        active = (
            self._active_item,
            self._active_vc,
            self._active_guild,
            self._active_channel,
        )
        self._active_item = None
        self._active_vc = None
        self._active_guild = None
        self._active_channel = None
        return active

    def cog_unload(self):
        """Clear global queue, cancel pending transitions, and remove transient audio files."""
        self._unloading = True
        self._playback_generation += 1

        with self._file_lock:
            pending = list(self._pending_futures)
            self._pending_futures.clear()
        for future in pending:
            if not future.done():
                future.cancel()

        active_item, _active_vc, _active_guild, _active_channel = self._clear_active_state()
        queued_items = list(self._queue)
        self._queue.clear()

        self._cleanup_track(active_item)
        for item in queued_items:
            self._cleanup_track(item)

        with self._file_lock:
            self._file_owners.clear()

        _delete_audio_files(TEMP_AUDIO_DIR)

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
        owner_id = next(self._owner_ids)
        ownership_transferred = False
        try:
            loop = asyncio.get_running_loop()
            player = await asyncio.wait_for(
                YTDLSource.from_url(url, loop=loop),
                timeout=55.0,
            )
            self._reserve_filepath(getattr(player, "filepath", None), owner_id)
            item = QueuedTrack(
                owner_id=owner_id,
                player=player,
                title=player.title or url,
                guild=interaction.guild,
                voice_channel=voice_state.channel,
                requester=interaction.user,
                interaction=interaction,
            )

            lock = self._get_queue_lock()
            async with lock:
                if self._unloading:
                    await interaction.edit_original_response(
                        content="Bot is shutting down; could not queue this track."
                    )
                    return

                caller_guild_vc = getattr(interaction.guild, "voice_client", None)
                busy = (
                    self._active_item is not None
                    or self._is_vc_busy(self._active_vc)
                    or self._is_vc_busy(caller_guild_vc)
                )
                if busy:
                    if self._active_vc is None and self._is_vc_busy(caller_guild_vc):
                        self._active_vc = caller_guild_vc
                        self._active_guild = interaction.guild
                        self._active_channel = getattr(caller_guild_vc, "channel", None)
                    self._queue.append(item)
                    position = len(self._queue)
                    ownership_transferred = True
                    reply = f"Added to queue (#{position}): {item.title}"
                else:
                    self._active_item = item
                    self._active_guild = item.guild
                    self._active_channel = item.voice_channel
                    try:
                        vc = await self._connect_voice_for_target(
                            item.guild,
                            item.voice_channel,
                            previous_vc=None,
                            previous_guild=None,
                        )
                        if vc is None:
                            raise RuntimeError("Could not connect to the voice channel.")
                        self._start_playback_locked(vc, item, loop)
                        ownership_transferred = True
                        reply = f"Now playing: {item.title}"
                    except Exception:
                        self._clear_active_state()
                        raise

            await interaction.edit_original_response(content=reply)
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
            if player is not None and not ownership_transferred:
                self._cleanup_player(player, owner_id)

    def _start_playback_locked(
        self,
        vc: Any,
        item: QueuedTrack,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        """Begin playback on vc for item while holding the global queue lock."""
        self._playback_generation += 1
        generation = self._playback_generation
        filepath = getattr(item.player, "filepath", None)
        stderr_file = getattr(item.player, "stderr_file", None)
        owner_id = item.owner_id
        title = item.title

        def _after_callback(error):
            after_playback(
                error,
                filepath,
                voice_client=vc,
                title=title,
                stderr_file=stderr_file,
                on_finished=lambda err, gen=generation: self._advance_after_playback(gen, err),
                loop=loop,
                release_filepath=lambda fp, oid=owner_id: self._release_filepath(fp, oid),
                register_future=self._register_future,
                unregister_future=self._unregister_future,
            )

        vc.play(item.player, after=_after_callback)
        self._active_item = item
        self._active_vc = vc
        self._active_guild = item.guild
        self._active_channel = item.voice_channel
        _log_voice_telemetry(vc, "playback_started")

    async def _play_next_locked(
        self,
        loop: asyncio.AbstractEventLoop,
        *,
        previous_vc: Any = None,
        previous_guild: Any = None,
    ) -> QueuedTrack | None:
        """Pop and start the next valid track in the global queue while holding the queue lock."""
        while self._queue and not self._unloading:
            next_item = self._queue.popleft()
            self._active_item = next_item
            self._active_guild = next_item.guild
            self._active_channel = next_item.voice_channel

            vc = None
            try:
                vc = await self._connect_voice_for_target(
                    next_item.guild,
                    next_item.voice_channel,
                    previous_vc=previous_vc,
                    previous_guild=previous_guild,
                )
                if vc is None:
                    raise RuntimeError("Could not connect to the target voice channel.")
                previous_vc = vc
                previous_guild = next_item.guild
                self._start_playback_locked(vc, next_item, loop)
                return next_item
            except Exception:
                logger.exception(
                    "Failed to play queued track %r; cleaning up and advancing",
                    next_item.title,
                )
                self._cleanup_track(next_item)
                if vc is not None:
                    previous_vc = vc
                    previous_guild = next_item.guild
                self._clear_active_state()

        return None

    async def _advance_after_playback(self, generation: int, error: Any = None) -> None:
        """Pop and play the next globally queued track after the active track finishes."""
        del error
        loop = asyncio.get_running_loop()
        lock = self._get_queue_lock()
        async with lock:
            if self._unloading or generation != self._playback_generation:
                return

            previous_item, previous_vc, previous_guild, _previous_channel = (
                self._clear_active_state()
            )
            if previous_item is not None:
                self._cleanup_track(previous_item)

            await self._play_next_locked(
                loop,
                previous_vc=previous_vc,
                previous_guild=previous_guild,
            )

    async def _disconnect_voice_client(self, vc: Any) -> None:
        if vc is None:
            return
        if self._is_vc_busy(vc):
            stop = getattr(vc, "stop", None)
            if callable(stop):
                try:
                    stop()
                except Exception:
                    logger.debug("Could not stop previous guild voice client", exc_info=True)
        is_connected = getattr(vc, "is_connected", None)
        if callable(is_connected) and not is_connected():
            return
        disconnect = getattr(vc, "disconnect", None)
        if not callable(disconnect):
            return
        try:
            await asyncio.wait_for(disconnect(force=True), timeout=5.0)
        except TypeError:
            try:
                await asyncio.wait_for(disconnect(), timeout=5.0)
            except Exception:
                logger.warning("Could not disconnect previous guild voice client", exc_info=True)
        except Exception:
            logger.warning("Could not disconnect previous guild voice client", exc_info=True)

    async def _connect_voice_for_target(
        self,
        guild: Any,
        voice_channel: Any,
        *,
        previous_vc: Any = None,
        previous_guild: Any = None,
    ):
        vc = getattr(guild, "voice_client", None)

        if previous_vc is not None and previous_vc is not vc:
            prev_guild = previous_guild if previous_guild is not None else getattr(previous_vc, "guild", None)
            if prev_guild is None or not _same_guild(prev_guild, guild):
                await self._disconnect_voice_client(previous_vc)

        if vc is None:
            vc = await voice_channel.connect(reconnect=True, timeout=20.0)
        elif getattr(vc, "channel", None) is not None and vc.channel.id != voice_channel.id:
            await vc.move_to(voice_channel)

        is_connected = getattr(vc, "is_connected", None)
        if callable(is_connected) and not is_connected():
            vc = await voice_channel.connect(reconnect=True, timeout=20.0)

        return vc

    async def _connect_voice(self, interaction: discord.Interaction):
        return await self._connect_voice_for_target(
            interaction.guild,
            interaction.user.voice.channel,
        )

    @app_commands.command(
        name="skip",
        description="Skip the current song and play the next one in queue",
    )
    async def skip(self, interaction: discord.Interaction):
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

        lock = self._get_queue_lock()
        async with lock:
            caller_guild_vc = getattr(interaction.guild, "voice_client", None)
            active_vc = self._active_vc if self._active_vc is not None else caller_guild_vc
            is_busy = self._active_item is not None or self._is_vc_busy(active_vc)
            if not is_busy:
                await interaction.response.send_message(
                    "Nothing is currently playing.",
                    ephemeral=True,
                )
                return

            await interaction.response.defer(thinking=True)

            # Invalidate the skipped track's generation so its delayed after callback
            # only cleans up its own resources and never advances the queue a second time.
            self._playback_generation += 1
            previous_item, previous_vc, previous_guild, _previous_channel = (
                self._clear_active_state()
            )
            vc = previous_vc if previous_vc is not None else caller_guild_vc
            if previous_guild is None and vc is not None:
                previous_guild = getattr(vc, "guild", interaction.guild)

            skipped_title = (
                previous_item.title
                if previous_item is not None
                else getattr(getattr(vc, "source", None), "title", None) or "current track"
            )

            if vc is not None:
                stop_fn = getattr(vc, "stop", None)
                if callable(stop_fn):
                    try:
                        stop_fn()
                    except Exception:
                        logger.debug("Could not stop voice client on skip", exc_info=True)

            if previous_item is not None:
                self._cleanup_track(previous_item)
            elif vc is not None:
                source = getattr(vc, "source", None)
                cleanup = getattr(source, "cleanup", None)
                if callable(cleanup):
                    try:
                        cleanup()
                    except Exception:
                        logger.debug("Could not clean up source on skip", exc_info=True)

            loop = asyncio.get_running_loop()
            next_item = await self._play_next_locked(
                loop,
                previous_vc=vc,
                previous_guild=previous_guild,
            )

            if next_item is not None:
                reply = f"Skipped: {skipped_title}. Now playing: {next_item.title}"
            else:
                reply = f"Skipped: {skipped_title}. Queue is now empty."

        await interaction.edit_original_response(content=reply)

    @app_commands.command(name="stop", description="Stop the playback")
    async def stop(self, interaction: discord.Interaction):
        lock = self._get_queue_lock()
        async with lock:
            guild_vc = (
                getattr(interaction.guild, "voice_client", None)
                if interaction.guild is not None
                else None
            )
            vc = self._active_vc if self._active_vc is not None else guild_vc
            if vc is None and self._active_item is None and not self._queue:
                reply = "Not connected to a voice channel."
                ephemeral = True
            else:
                self._playback_generation += 1
                active_item, _active_vc, _active_guild, _active_channel = (
                    self._clear_active_state()
                )
                queued_items = list(self._queue)
                self._queue.clear()
                cleared_count = len(queued_items)

                if vc is not None:
                    stop_fn = getattr(vc, "stop", None)
                    if callable(stop_fn):
                        try:
                            stop_fn()
                        except Exception:
                            logger.debug("Could not stop voice client", exc_info=True)

                if active_item is not None:
                    self._cleanup_track(active_item)
                elif vc is not None:
                    source = getattr(vc, "source", None)
                    cleanup = getattr(source, "cleanup", None)
                    if callable(cleanup):
                        try:
                            cleanup()
                        except Exception:
                            logger.debug("Could not clean up source on voice stop", exc_info=True)

                for item in queued_items:
                    self._cleanup_track(item)

                if cleared_count:
                    reply = f"Stopped playback and cleared {cleared_count} queued track(s)."
                else:
                    reply = "Stopped playback."
                ephemeral = False

        await interaction.response.send_message(reply, ephemeral=ephemeral)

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