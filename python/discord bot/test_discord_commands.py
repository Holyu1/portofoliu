"""
Module Header
=============
Unified tests for Discord slash commands, voice playback, pygame audio output,
and safe opt-in YouTube playback verification.

Run the standard automated suite from the bot directory with:
    .venv\\Scripts\\python.exe -m unittest test_discord_commands.py -v

The interactive YouTube sound test is opt-in only. Set
YOUTUBE_AUDIO_TEST_URL and YOUTUBE_AUDIO_TEST_INTERACTIVE=1 to run it; ordinary
automated suites always skip it.

Section 1: Test Fixtures and Mocks
=================================
"""

import asyncio
import os
import sys
import tempfile
import threading
import time
import unittest
import warnings
from pathlib import Path

import yt_dlp

from yt_dlp.utils import DownloadError
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

try:
    import pygame
except ImportError:
    pygame = None

BOT_DIR = Path(__file__).resolve().parent
if str(BOT_DIR) not in sys.path:
    sys.path.insert(0, str(BOT_DIR))

import config
from bot import MyBot
from cogs.normal_user import (
    SEARCH_RESULT_LIMIT,
    AudioSourceMonitor,
    YTDLSource,
    _extract_search_info,
    after_playback,
    entry_to_video_url,
    is_url,
    select_most_popular_entry,
    ytdl_format_options,
    TEMP_AUDIO_DIR,
)


class DummyResponse:
    """Mock Discord interaction response methods."""

    def __init__(self):
        self.send_message = AsyncMock()
        self.defer = AsyncMock()


class DummyInteraction:
    """Small interaction fixture for slash-command callbacks."""

    def __init__(self):
        self.response = DummyResponse()
        self.user = SimpleNamespace(mention="<@123>", voice=None)
        self.guild = SimpleNamespace(voice_client=None)
        self.edit_original_response = AsyncMock()


# Section 2: Automated Tests (DiscordCommandTests)


class DiscordCommandTests(unittest.TestCase):
    def setUp(self):
        self.bot = MyBot()

    def create_fake_download(self, video_id):
        """Create a temporary MP3 download fixture and schedule cleanup."""

        path = TEMP_AUDIO_DIR / f"{video_id}.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"mock downloaded MP3")
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return path.resolve()

    def tearDown(self):
        asyncio.run(self.bot.close())

    async def _drain_pending_futures(self, cog):
        """Wait for all thread-safe queue advancement futures scheduled by after_playback."""
        while True:
            with cog._file_lock:
                pending = list(cog._pending_futures)
            if not pending:
                await asyncio.sleep(0)
                with cog._file_lock:
                    if not cog._pending_futures:
                        return
                continue
            for future in pending:
                await asyncio.wrap_future(future)

    def _make_fake_vc(self, guild, channel, *, playing=False, paused=False, play_side_effect=None, disconnect_side_effect=None):
        """Create a stateful mock voice client matching discord.py's core voice interface."""
        state = {"playing": playing, "paused": paused, "connected": True, "after_callbacks": [], "sources": []}
        vc = SimpleNamespace(guild=guild, channel=channel)

        def _play(source, *, after=None):
            if play_side_effect is not None:
                play_side_effect(source, after)
            state["playing"] = True
            state["paused"] = False
            vc.source = source
            state["sources"].append(source)
            state["after_callbacks"].append(after)

        def _stop():
            state["playing"] = False
            state["paused"] = False

        async def _move_to(target_channel):
            vc.channel = target_channel

        async def _disconnect(*, force=False):
            del force
            if disconnect_side_effect is not None:
                disconnect_side_effect()
            state["connected"] = False
            state["playing"] = False
            state["paused"] = False
            if getattr(guild, "voice_client", None) is vc:
                guild.voice_client = None

        vc.source = None
        vc.play = MagicMock(side_effect=_play)
        vc.stop = MagicMock(side_effect=_stop)
        vc.move_to = AsyncMock(side_effect=_move_to)
        vc.disconnect = AsyncMock(side_effect=_disconnect)
        vc.is_connected = MagicMock(side_effect=lambda: state["connected"])
        vc.is_playing = MagicMock(side_effect=lambda: state["playing"])
        vc.is_paused = MagicMock(side_effect=lambda: state["paused"])
        vc._state = state
        return vc

    def _make_target(self, guild_id, channel_id, *, vc=None, connect_side_effect=None):
        """Create a guild, voice channel, and interaction wired to a fake voice client."""
        guild = SimpleNamespace(id=guild_id, voice_client=vc)

        async def _connect(*, reconnect=True, timeout=20.0):
            del reconnect, timeout
            if connect_side_effect is not None:
                raise connect_side_effect
            created = vc if vc is not None else self._make_fake_vc(guild, channel)
            created._state["connected"] = True
            created.channel = channel
            guild.voice_client = created
            return created

        channel = SimpleNamespace(id=channel_id, connect=AsyncMock(side_effect=_connect))
        interaction = DummyInteraction()
        interaction.guild = guild
        interaction.user = SimpleNamespace(mention=f"<@{guild_id}{channel_id}>", voice=SimpleNamespace(channel=channel))
        return guild, channel, interaction

    def _trigger_after_from_thread(self, callback, error=None):
        """Invoke Discord's after callback from a non-event-loop thread."""
        raised = []

        def _runner():
            try:
                callback(error)
            except BaseException as exc:  # pragma: no cover - surfaced by assertion below
                raised.append(exc)

        thread = threading.Thread(target=_runner, name="fake-discord-audio-player")
        thread.start()
        thread.join(timeout=5.0)
        self.assertFalse(thread.is_alive(), "after_playback thread did not terminate")
        self.assertEqual(raised, [], f"after_playback raised in worker thread: {raised}")

    def test_youtube_search_helpers(self):
        """URL parsing and search-result selection handle valid and invalid entries."""
        for value in (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ?t=45",
            "http://example.com/video",
        ):
            with self.subTest(value=value):
                self.assertTrue(is_url(value))

        for value in ("never gonna give you up", "lofi", "   ", "ftp://example.com/file"):
            with self.subTest(value=value):
                self.assertFalse(is_url(value))

        self.assertEqual(SEARCH_RESULT_LIMIT, 10)
        highest_view_entry = {"id": "popular", "view_count": 500}
        self.assertIs(
            select_most_popular_entry(
                [
                    {"view_count": 1000},
                    {"id": "less-popular", "view_count": 20},
                    highest_view_entry,
                ]
            ),
            highest_view_entry,
        )
        self.assertIsNone(select_most_popular_entry(None))
        self.assertIsNone(select_most_popular_entry([{}, None, {"id": ""}]))
        self.assertEqual(
            select_most_popular_entry(
                [{"id": "first", "view_count": 10}, {"id": "second", "view_count": 10}]
            )["id"],
            "first",
        )
        self.assertEqual(
            select_most_popular_entry(
                [{"id": "boolean", "view_count": True}, {"id": "missing-count"}]
            )["id"],
            "boolean",
        )
        self.assertEqual(
            entry_to_video_url({"webpage_url": "https://youtube.com/watch?v=abc", "id": "abc"}),
            "https://youtube.com/watch?v=abc",
        )
        self.assertEqual(
            entry_to_video_url({"id": "abc"}),
            "https://www.youtube.com/watch?v=abc",
        )
        self.assertEqual(entry_to_video_url({"url": "https://example.com/audio"}), "https://example.com/audio")
        with self.assertRaisesRegex(
            ValueError,
            "Selected YouTube video did not contain a playable URL\\.",
        ):
            entry_to_video_url({})

    def test_search_lookup_uses_flat_extraction(self):
        """Metadata lookup enables flat extraction without modifying global options."""
        with patch("cogs.normal_user.youtube_dl.YoutubeDL") as downloader_factory:
            downloader = downloader_factory.return_value.__enter__.return_value
            downloader.extract_info.return_value = {"entries": []}

            _extract_search_info("ytsearch10:sample query")

        options = downloader_factory.call_args.args[0]
        self.assertEqual(options["extract_flat"], "in_playlist")
        self.assertEqual(ytdl_format_options.get("extract_flat"), None)
        downloader.extract_info.assert_called_once_with(
            "ytsearch10:sample query",
            download=False,
        )

    def test_real_search_snapshots_choose_highest_view_count(self):
        """Snapshot searches select by views, including results ranked below first."""
        cases = [
            (
                "never gonna give you up",
                "dQw4w9WgXcQ",
                [
                    {"id": "dQw4w9WgXcQ", "view_count": 1_849_130_258},
                    {"id": "7FwDP17XPlk", "view_count": 1_412_593},
                ],
            ),
            (
                "bohemian rhapsody",
                "fJ9rUzIMcZQ",
                [
                    {"id": "fJ9rUzIMcZQ", "view_count": 2_127_931_174},
                    {"id": "vbvyNnw8Qjg", "view_count": 324_217_165},
                ],
            ),
            (
                "despacito",
                "kJQP7kiw5Fk",
                [
                    {"id": "kJQP7kiw5Fk", "view_count": 9_216_448_425},
                    {"id": "gm3-m2CFVWM", "view_count": 81_285_926},
                ],
            ),
            (
                "gangnam style",
                "9bZkp7q19f0",
                [
                    {"id": "9bZkp7q19f0", "view_count": 6_179_097_711},
                    {"id": "yyTtBgr-UJw", "view_count": 24_482_246},
                ],
            ),
            (
                "daft punk get lucky",
                "5NV6Rdv1a3I",
                [
                    {"id": "CCHdMIEGaaM", "view_count": 60_083_170},
                    {"id": "5NV6Rdv1a3I", "view_count": 890_153_003},
                ],
            ),
            (
                "believer",
                "7wtfhZwyrcc",
                [
                    {"id": "W0DM5lcj6mw", "view_count": 736_713_761},
                    {"id": "7wtfhZwyrcc", "view_count": 3_098_029_437},
                ],
            ),
            (
                "shape of you",
                "JGwWNGJdvx8",
                [
                    {"id": "liTfD88dbCo", "view_count": 191_794_942},
                    {"id": "JGwWNGJdvx8", "view_count": 6_869_394_968},
                ],
            ),
        ]

        for query, expected_id, entries in cases:
            with self.subTest(query=query):
                self.assertFalse(is_url(query))
                selected = select_most_popular_entry(entries)
                self.assertIsNotNone(selected)
                self.assertEqual(selected["id"], expected_id)
                self.assertEqual(
                    entry_to_video_url(selected),
                    f"https://www.youtube.com/watch?v={expected_id}",
                )

        empty_query = "zzzxqvkjhgfdsa999999999noresults"
        with self.subTest(query=empty_query):
            self.assertFalse(is_url(empty_query))
            self.assertIsNone(select_most_popular_entry([]))

        self.assertTrue(is_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ"))

    def test_youtube_no_results_search_raises_value_error(self):
        """An empty flat-search response is surfaced as a ValueError by from_url."""
        async def run_test():
            with patch("cogs.normal_user._extract_search_info", return_value={"entries": []}):
                with self.assertRaisesRegex(ValueError, "YouTube search did not return"):
                    await YTDLSource.from_url("zzzxqvkjhgfdsa999999999noresults")

        asyncio.run(run_test())

    def test_yt_searches_top_ten_and_downloads_most_popular_result(self):
        """Plain search words play the highest-view video from the top ten results."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            vc = SimpleNamespace(
                channel=SimpleNamespace(id=1),
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel = SimpleNamespace(id=1, connect=AsyncMock(return_value=vc))
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)

            search_data = {
                "entries": [
                    {
                        "id": "ranked-first",
                        "webpage_url": "https://www.youtube.com/watch?v=ranked-first",
                        "view_count": 100,
                    },
                    {
                        "id": "most-popular",
                        "webpage_url": "https://www.youtube.com/watch?v=most-popular",
                        "view_count": 9000,
                    },
                    {"view_count": 50000},
                ]
            }
            downloaded_metadata = {
                "title": "Most popular track",
                "url": "https://example.com/audio.mp3",
                "ext": "mp3",
                "id": "most-popular",
                "extractor": "youtube",
            }
            self.create_fake_download("most-popular")

            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[search_data, downloaded_metadata],
            ) as extract_mock, patch(
                "discord.FFmpegPCMAudio", return_value=MagicMock()
            ) as ffmpeg_source_mock:
                await self.bot.tree.get_command("yt").callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "  popular song  ",
                )

            self.assertEqual(extract_mock.call_count, 2)
            self.assertEqual(extract_mock.call_args_list[0].args[0], "ytsearch10:popular song")
            self.assertFalse(extract_mock.call_args_list[0].kwargs["download"])
            self.assertEqual(
                extract_mock.call_args_list[1].args[0],
                "https://www.youtube.com/watch?v=most-popular",
            )
            self.assertTrue(extract_mock.call_args_list[1].kwargs["download"])
            self.assertEqual(
                Path(ffmpeg_source_mock.call_args.args[0]).resolve(),
                TEMP_AUDIO_DIR / "most-popular.mp3",
            )
            vc.play.assert_called_once()
            interaction.edit_original_response.assert_awaited_once_with(
                content="Now playing: Most popular track"
            )
            vc.play.call_args.kwargs["after"](None)
            await self._drain_pending_futures(cog)

        asyncio.run(run_test())

    def test_audio_source_monitor_forwards_pcm_and_warns_on_silence(self):
        """PCM monitoring forwards audio and warns when FFmpeg produces silence."""
        source = MagicMock()
        silent_frame = b"\x00\x00" * 1920
        source.read.return_value = silent_frame
        source.is_opus.return_value = False
        monitor = AudioSourceMonitor(source)

        with self.assertLogs("cogs.normal_user", level="WARNING") as captured:
            for _ in range(250):
                self.assertEqual(monitor.read(), silent_frame)

        source.read.assert_called_with()
        source.cleanup.assert_not_called()
        self.assertFalse(monitor.is_opus())
        self.assertTrue(
            any("FFmpeg produced only silence" in message for message in captured.output)
        )

        monitor.cleanup()
        source.cleanup.assert_called_once_with()

    def test_cog_registers_hello_and_yt_commands(self):
        """The normal-user cog registers both hello and yt slash commands."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            commands = self.bot.tree.get_commands()
            names = {command.name for command in commands}

            self.assertIn("hello", names)
            self.assertIn("yt", names)

        asyncio.run(run_test())

    def test_setup_hook_loads_cog_and_syncs_globally(self):
        """The setup hook loads the cog and synchronizes global commands."""

        async def run_test():
            self.bot.load_extension = AsyncMock()
            self.bot.tree.sync = AsyncMock(return_value=[])

            await self.bot.setup_hook()

            self.bot.load_extension.assert_awaited_once_with("cogs.normal_user")
            self.bot.tree.sync.assert_awaited_once_with()

        asyncio.run(run_test())

    def test_hello_command_in_dummy_server(self):
        """The hello command sends a mention-based greeting."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            interaction = DummyInteraction()
            hello_command = self.bot.tree.get_command("hello")

            await hello_command.callback(cast(Any, cog), cast(Any, interaction))

            interaction.response.send_message.assert_awaited_once_with("Hello, <@123>!")

        asyncio.run(run_test())

    def test_invalid_message_content_runs_command_unittests(self):
        """Invalid message content triggers command-unittest diagnostics."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            self.bot.run_command_unittests = AsyncMock(return_value=True)

            message = SimpleNamespace(author=SimpleNamespace(), content=None)
            await cog.on_message(message)

            self.bot.run_command_unittests.assert_awaited_once()
            reason = self.bot.run_command_unittests.await_args.args[0]
            self.assertIn("message.content", reason)

        asyncio.run(run_test())

    def test_yt_command_requires_voice_channel_in_dummy_server(self):
        """The yt command rejects users outside a voice channel."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            interaction = DummyInteraction()
            yt_command = self.bot.tree.get_command("yt")

            await yt_command.callback(cast(Any, cog), cast(Any, interaction), "test song")

            interaction.response.send_message.assert_awaited_once_with(
                "You must be in a voice channel to use this command.",
                ephemeral=True,
            )

        asyncio.run(run_test())

    def test_voice_commands_reject_dm_interactions(self):
        """Voice commands reject direct-message interactions before deferring."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            for command_name in ("yt",):
                with self.subTest(command=command_name):
                    interaction = DummyInteraction()
                    interaction.guild = None
                    command = self.bot.tree.get_command(command_name)

                    await command.callback(
                        cast(Any, cog),
                        cast(Any, interaction),
                        "test song",
                    )

                    interaction.response.send_message.assert_awaited_once_with(
                        "You must be in a voice channel to use this command.",
                        ephemeral=True,
                    )
                    interaction.response.defer.assert_not_awaited()

        asyncio.run(run_test())

    def test_yt_responds_after_successful_voice_playback(self):
        """Successful yt playback uses the local MP3 and reports the track."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            vc = SimpleNamespace(
                channel=SimpleNamespace(id=1),
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel = SimpleNamespace(id=1, connect=AsyncMock(return_value=vc))
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)

            metadata = {
                "title": "Test song",
                "url": "https://example.com/audio.mp3",
                "ext": "mp3",
                "id": "test-id",
                "extractor": "youtube",
            }
            local_mp3 = self.create_fake_download("test-id")

            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", return_value=metadata
            ) as extract_mock, patch(
                "discord.FFmpegPCMAudio", return_value=MagicMock()
            ) as ffmpeg_source_mock:
                await self.bot.tree.get_command("yt").callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "https://www.youtube.com/watch?v=test",
                )

            self.assertTrue(extract_mock.called)
            self.assertEqual(Path(ffmpeg_source_mock.call_args.args[0]).resolve(), local_mp3)
            interaction.response.defer.assert_awaited_once_with(thinking=True)
            voice_channel.connect.assert_awaited_once()
            vc.play.assert_called_once()
            self.assertTrue(vc.play.call_args.args)
            self.assertIn("after", vc.play.call_args.kwargs)
            interaction.edit_original_response.assert_awaited_once_with(
                content="Now playing: Test song"
            )
            vc.play.call_args.kwargs["after"](None)
            await self._drain_pending_futures(cog)

        asyncio.run(run_test())

    def test_yt_requires_local_mp3_instead_of_falling_back_to_remote_url(self):
        """The yt command requires a downloaded local MP3 instead of remote fallback."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            missing_id = "missing-local-file-contract-test"
            missing_path = TEMP_AUDIO_DIR / f"{missing_id}.mp3"
            missing_path.unlink(missing_ok=True)

            vc = SimpleNamespace(
                channel=SimpleNamespace(id=1),
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel = SimpleNamespace(id=1, connect=AsyncMock(return_value=vc))
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)
            metadata = {
                "title": "Missing local audio",
                "url": "https://example.com/remote-audio.mp3",
                "ext": "mp3",
                "id": missing_id,
                "extractor": "youtube",
            }

            search_data = {"entries": [{"id": missing_id, "view_count": 100}]}
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[search_data, metadata],
            ), patch("discord.FFmpegPCMAudio") as ffmpeg_source_mock:
                await self.bot.tree.get_command("yt").callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "test local mp3 handling",
                )

            vc.play.assert_not_called()
            ffmpeg_source_mock.assert_not_called()
            response_text = interaction.edit_original_response.await_args.kwargs["content"]
            self.assertIn("Downloaded MP3 file was not found locally", response_text)

        asyncio.run(run_test())

    def test_yt_stops_and_moves_existing_playback(self):
        """A new yt request queues globally instead of stopping or moving active playback."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            vc = SimpleNamespace(
                channel=SimpleNamespace(id=2),
                move_to=AsyncMock(),
                stop=MagicMock(),
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=True),
                is_paused=MagicMock(return_value=False),
            )
            interaction = DummyInteraction()
            interaction.guild.voice_client = vc
            voice_channel = SimpleNamespace(id=1, connect=AsyncMock())
            interaction.user.voice = SimpleNamespace(channel=voice_channel)

            metadata = {
                "title": "Replacement track",
                "url": "https://example.com/replacement.mp3",
                "ext": "mp3",
                "id": "replacement",
                "extractor": "youtube",
            }
            local_mp3 = self.create_fake_download("replacement")

            search_data = {"entries": [{"id": "replacement", "view_count": 100}]}
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[search_data, metadata],
            ), patch(
                "discord.FFmpegPCMAudio", return_value=MagicMock()
            ):
                await self.bot.tree.get_command("yt").callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "replacement song",
                )

            vc.move_to.assert_not_awaited()
            vc.stop.assert_not_called()
            vc.play.assert_not_called()
            voice_channel.connect.assert_not_awaited()
            interaction.edit_original_response.assert_awaited_once_with(
                content="Added to queue (#1): Replacement track"
            )
            self.assertEqual(len(cog._queue), 1)
            queued = cog._queue[0]
            self.assertEqual(queued.title, "Replacement track")
            self.assertIs(queued.guild, interaction.guild)
            self.assertIs(queued.voice_channel, voice_channel)
            stderr_handle = queued.player.stderr_file
            self.assertTrue(local_mp3.exists())

            cog.cog_unload()
            self.assertEqual(len(cog._queue), 0)
            self.assertTrue(stderr_handle.closed)
            self.assertFalse(local_mp3.exists())

        asyncio.run(run_test())

    def test_yt_reports_playback_error_as_application_response(self):
        """Voice connection failures are reported through the application response."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            voice_channel = SimpleNamespace(connect=AsyncMock())
            voice_channel.connect.side_effect = RuntimeError("PyNaCl library needed")

            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)
            yt_command = self.bot.tree.get_command("yt")

            metadata = {
                "title": "Connection failure track",
                "url": "https://example.invalid/audio",
                "id": "connection-failure",
            }
            self.create_fake_download(metadata["id"])
            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", return_value=metadata
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "https://www.youtube.com/watch?v=Jr6aQhnOOg4&t=3785s",
                )

            interaction.response.defer.assert_awaited_once_with(thinking=True)
            final_response = interaction.edit_original_response.await_args.kwargs["content"]
            self.assertIn("Could not play that YouTube URL", final_response)
            self.assertIn("PyNaCl", final_response)

        asyncio.run(run_test())

    def test_yt_dlp_download_error_reports_as_application_response(self):
        """yt-dlp download failures are translated into a verification response."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            vc = SimpleNamespace(
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel = SimpleNamespace(id=1, connect=AsyncMock(return_value=vc))
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)

            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=DownloadError("HTTP Error 403: Forbidden"),
            ):
                await self.bot.tree.get_command("yt").callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "https://www.youtube.com/watch?v=Jr6aQhnOOg4&t=3785s",
                )

            interaction.response.defer.assert_awaited_once_with(thinking=True)
            final_response = interaction.edit_original_response.await_args.kwargs["content"]
            self.assertIn("YouTube could not download this audio", final_response)
            self.assertIn("bot verification", final_response)
            self.assertIn("403", final_response)

        asyncio.run(run_test())

    def test_yt_playlist_uses_first_entry(self):
        """A playlist yt request downloads and plays its first valid entry."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            vc = SimpleNamespace(
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel = SimpleNamespace(id=1, connect=AsyncMock(return_value=vc))
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)

            playlist = {
                "title": "Playlist",
                "entries": [
                    {
                        "title": "First playlist track",
                        "url": "https://example.com/first.mp3",
                        "ext": "mp3",
                        "id": "first",
                        "extractor": "youtube",
                    },
                    {
                        "title": "Second playlist track",
                        "url": "https://example.com/second.mp3",
                        "ext": "mp3",
                        "id": "second",
                        "extractor": "youtube",
                    },
                ],
            }
            self.create_fake_download("first")

            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", return_value=playlist
            ), patch(
                "discord.FFmpegPCMAudio", return_value=MagicMock()
            ):
                await self.bot.tree.get_command("yt").callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "https://youtube.com/playlist?list=test",
                )

            vc.play.assert_called_once()
            interaction.edit_original_response.assert_awaited_once_with(
                content="Now playing: First playlist track"
            )
            vc.play.call_args.kwargs["after"](None)
            await self._drain_pending_futures(cog)

        asyncio.run(run_test())

    def test_yt_queues_while_playing_and_paused_in_same_channel(self):
        """Calling /yt while playing or paused in the same channel appends in FIFO order."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, channel, interaction1 = self._make_target(100, 1)
            vc = self._make_fake_vc(guild, channel, playing=False, paused=False)
            guild.voice_client = vc
            interaction2 = DummyInteraction()
            interaction2.guild = guild
            interaction2.user = SimpleNamespace(mention="<@2>", voice=SimpleNamespace(channel=channel))
            interaction3 = DummyInteraction()
            interaction3.guild = guild
            interaction3.user = SimpleNamespace(mention="<@3>", voice=SimpleNamespace(channel=channel))

            mp3_1 = self.create_fake_download("same-ch-1")
            mp3_2 = self.create_fake_download("same-ch-2")
            mp3_3 = self.create_fake_download("same-ch-3")
            metadatas = [
                {"title": "Track One", "url": "https://example.com/1", "id": "same-ch-1"},
                {"title": "Track Two", "url": "https://example.com/2", "id": "same-ch-2"},
                {"title": "Track Three", "url": "https://example.com/3", "id": "same-ch-3"},
            ]

            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", side_effect=metadatas
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, interaction1), "https://youtube.com/watch?v=same-ch-1")
                await yt_command.callback(cast(Any, cog), cast(Any, interaction2), "https://youtube.com/watch?v=same-ch-2")
                # Simulate paused state on the active voice client before the 3rd request.
                vc._state["playing"] = False
                vc._state["paused"] = True
                await yt_command.callback(cast(Any, cog), cast(Any, interaction3), "https://youtube.com/watch?v=same-ch-3")

            interaction1.edit_original_response.assert_awaited_once_with(content="Now playing: Track One")
            interaction2.edit_original_response.assert_awaited_once_with(content="Added to queue (#1): Track Two")
            interaction3.edit_original_response.assert_awaited_once_with(content="Added to queue (#2): Track Three")
            vc.stop.assert_not_called()
            vc.move_to.assert_not_awaited()
            vc.play.assert_called_once()
            self.assertEqual([item.title for item in cog._queue], ["Track Two", "Track Three"])

            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            # Clean up all tracks by advancing from a worker thread.
            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertEqual(cog._active_item.title, "Track Two")
            self.assertFalse(mp3_1.exists())
            self.assertTrue(mp3_2.exists())
            self.assertTrue(mp3_3.exists())

            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertEqual(cog._active_item.title, "Track Three")
            self.assertFalse(mp3_2.exists())
            self.assertTrue(mp3_3.exists())

            self._trigger_after_from_thread(vc._state["after_callbacks"][2], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertIsNone(cog._active_vc)
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3_3.exists())
            for handle in stderr_files:
                self.assertTrue(handle.closed)

        asyncio.run(run_test())

    def test_yt_global_queue_across_channels_and_guilds_advances_fifo_thread_safely(self):
        """A single global queue spans channels and guilds and switches cleanly on after callbacks."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild_a, ch_a1, int_a1 = self._make_target(10, 101)
            vc_a = self._make_fake_vc(guild_a, ch_a1)
            ch_a1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_a, "voice_client", vc_a) or vc_a)
            ch_a2 = SimpleNamespace(id=102, connect=AsyncMock())
            int_a2 = DummyInteraction()
            int_a2.guild = guild_a
            int_a2.user = SimpleNamespace(mention="<@a2>", voice=SimpleNamespace(channel=ch_a2))

            guild_b, ch_b1, int_b1 = self._make_target(20, 201)
            vc_b = self._make_fake_vc(guild_b, ch_b1)
            ch_b1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_b, "voice_client", vc_b) or vc_b)

            mp3s = [self.create_fake_download(vid) for vid in ("g-1", "g-2", "g-3")]
            metadatas = [
                {"title": "Guild A Ch1", "url": "https://example.com/g1", "id": "g-1"},
                {"title": "Guild A Ch2", "url": "https://example.com/g2", "id": "g-2"},
                {"title": "Guild B Ch1", "url": "https://example.com/g3", "id": "g-3"},
            ]

            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", side_effect=metadatas
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_a1), "https://youtube.com/watch?v=g-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_a2), "https://youtube.com/watch?v=g-2")
                await yt_command.callback(cast(Any, cog), cast(Any, int_b1), "https://youtube.com/watch?v=g-3")

            int_a1.edit_original_response.assert_awaited_once_with(content="Now playing: Guild A Ch1")
            int_a2.edit_original_response.assert_awaited_once_with(content="Added to queue (#1): Guild A Ch2")
            int_b1.edit_original_response.assert_awaited_once_with(content="Added to queue (#2): Guild B Ch1")

            # Active playback must not be stopped, moved, or preempted by guild B mid-song.
            vc_a.stop.assert_not_called()
            vc_a.move_to.assert_not_awaited()
            vc_a.play.assert_called_once()
            ch_b1.connect.assert_not_awaited()
            vc_b.play.assert_not_called()

            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            # Track 1 finishes -> switches to Guild A Ch2 using move_to.
            self._trigger_after_from_thread(vc_a._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            vc_a.move_to.assert_awaited_once_with(ch_a2)
            vc_a.disconnect.assert_not_awaited()
            self.assertEqual(vc_a.play.call_count, 2)
            self.assertEqual(cog._active_item.title, "Guild A Ch2")
            self.assertIs(cog._active_guild, guild_a)
            self.assertIs(cog._active_channel, ch_a2)
            ch_b1.connect.assert_not_awaited()
            self.assertFalse(mp3s[0].exists())

            # Track 2 finishes -> disconnects Guild A cleanly, connects Guild B Ch1, and plays Track 3.
            self._trigger_after_from_thread(vc_a._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            vc_a.disconnect.assert_awaited_once_with(force=True)
            ch_b1.connect.assert_awaited_once()
            vc_b.play.assert_called_once()
            self.assertEqual(cog._active_item.title, "Guild B Ch1")
            self.assertIs(cog._active_guild, guild_b)
            self.assertIs(cog._active_channel, ch_b1)
            self.assertIs(cog._active_vc, vc_b)
            self.assertFalse(mp3s[1].exists())

            # Track 3 finishes -> global queue is empty and bot returns cleanly to idle state.
            self._trigger_after_from_thread(vc_b._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertIsNone(cog._active_vc)
            self.assertIsNone(cog._active_guild)
            self.assertIsNone(cog._active_channel)
            self.assertEqual(len(cog._queue), 0)
            self.assertEqual(len(cog._pending_futures), 0)
            for path in mp3s:
                self.assertFalse(path.exists())
            for handle in stderr_files:
                self.assertTrue(handle.closed)

            # Bot can start a fresh track immediately after returning to idle.
            mp3_4 = self.create_fake_download("g-4")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "After Idle Track", "url": "https://example.com/g4", "id": "g-4"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int_a1), "https://youtube.com/watch?v=g-4")
            int_a1.edit_original_response.assert_awaited_with(content="Now playing: After Idle Track")
            self._trigger_after_from_thread(vc_a._state["after_callbacks"][2], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertFalse(mp3_4.exists())

        asyncio.run(run_test())

    def test_playback_error_and_queued_track_failure_clean_up_and_advance(self):
        """Errors in playback, connect, or vc.play clean up resources and advance without stalling."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild_a, ch_a, int_a = self._make_target(1, 11)
            vc_a = self._make_fake_vc(guild_a, ch_a)
            ch_a.connect = AsyncMock(side_effect=lambda **_: setattr(guild_a, "voice_client", vc_a) or vc_a)

            guild_fail_conn, ch_fail_conn, int_fail_conn = self._make_target(
                2, 22, connect_side_effect=RuntimeError("connect exploded")
            )

            guild_fail_play, ch_fail_play, int_fail_play = self._make_target(3, 33)
            vc_fail_play = self._make_fake_vc(
                guild_fail_play,
                ch_fail_play,
                play_side_effect=lambda _s, _a: (_ for _ in ()).throw(RuntimeError("play exploded")),
            )
            ch_fail_play.connect = AsyncMock(
                side_effect=lambda **_: setattr(guild_fail_play, "voice_client", vc_fail_play) or vc_fail_play
            )

            guild_ok, ch_ok, int_ok = self._make_target(4, 44)
            vc_ok = self._make_fake_vc(guild_ok, ch_ok)
            ch_ok.connect = AsyncMock(side_effect=lambda **_: setattr(guild_ok, "voice_client", vc_ok) or vc_ok)

            mp3s = [self.create_fake_download(vid) for vid in ("err-1", "err-conn", "err-play", "err-ok")]
            metadatas = [
                {"title": "First Crashes", "url": "https://example.com/e1", "id": "err-1"},
                {"title": "Connect Fails", "url": "https://example.com/e2", "id": "err-conn"},
                {"title": "Play Fails", "url": "https://example.com/e3", "id": "err-play"},
                {"title": "Final Succeeds", "url": "https://example.com/e4", "id": "err-ok"},
            ]

            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", side_effect=metadatas
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock() for _ in range(4)]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_a), "https://youtube.com/watch?v=err-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_fail_conn), "https://youtube.com/watch?v=err-conn")
                await yt_command.callback(cast(Any, cog), cast(Any, int_fail_play), "https://youtube.com/watch?v=err-play")
                await yt_command.callback(cast(Any, cog), cast(Any, int_ok), "https://youtube.com/watch?v=err-ok")

            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            with self.assertLogs("cogs.normal_user", level="ERROR") as captured:
                self._trigger_after_from_thread(
                    vc_a._state["after_callbacks"][0],
                    RuntimeError("decoder failed"),
                )
                await self._drain_pending_futures(cog)

            logs = "\n".join(captured.output)
            self.assertIn("decoder failed", logs)
            self.assertIn("Connect Fails", logs)
            self.assertIn("Play Fails", logs)
            # Track 2 and Track 3 failed and were cleaned up; Track 4 must now be playing.
            vc_fail_play.disconnect.assert_awaited_once_with(force=True)
            vc_ok.play.assert_called_once()
            self.assertEqual(cog._active_item.title, "Final Succeeds")
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3s[0].exists())
            self.assertFalse(mp3s[1].exists())
            self.assertFalse(mp3s[2].exists())
            self.assertTrue(mp3s[3].exists())
            self.assertTrue(stderr_files[0].closed)
            self.assertTrue(stderr_files[1].closed)
            self.assertTrue(stderr_files[2].closed)

            self._trigger_after_from_thread(vc_ok._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertFalse(mp3s[3].exists())
            self.assertTrue(stderr_files[3].closed)

        asyncio.run(run_test())

    def test_concurrent_yt_calls_never_start_two_players_simultaneously(self):
        """Concurrent /yt calls across guilds serialize through the global lock."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            active_play_starts = 0
            max_concurrent_starts = 0

            def _make_guild_vc(gid, cid):
                guild, ch, interaction = self._make_target(gid, cid)
                vc = self._make_fake_vc(guild, ch)

                async def _delayed_connect(*, reconnect=True, timeout=20.0):
                    del reconnect, timeout
                    nonlocal active_play_starts, max_concurrent_starts
                    active_play_starts += 1
                    max_concurrent_starts = max(max_concurrent_starts, active_play_starts)
                    await asyncio.sleep(0.03)
                    guild.voice_client = vc
                    active_play_starts -= 1
                    return vc

                ch.connect = AsyncMock(side_effect=_delayed_connect)
                return guild, ch, vc, interaction

            _g1, _c1, vc1, int1 = _make_guild_vc(1, 10)
            _g2, _c2, vc2, int2 = _make_guild_vc(2, 20)
            _g3, _c3, vc3, int3 = _make_guild_vc(3, 30)
            all_interactions = [int1, int2, int3]
            all_vcs = [vc1, vc2, vc3]

            mp3s = [self.create_fake_download(f"conc-{i}") for i in range(1, 4)]
            by_url = {
                "https://youtube.com/watch?v=conc-1": {"title": "Conc One", "url": "https://example.com/c1", "id": "conc-1"},
                "https://youtube.com/watch?v=conc-2": {"title": "Conc Two", "url": "https://example.com/c2", "id": "conc-2"},
                "https://youtube.com/watch?v=conc-3": {"title": "Conc Three", "url": "https://example.com/c3", "id": "conc-3"},
            }

            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=lambda url, download=True: by_url[url],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await asyncio.gather(
                    yt_command.callback(cast(Any, cog), cast(Any, int1), "https://youtube.com/watch?v=conc-1"),
                    yt_command.callback(cast(Any, cog), cast(Any, int2), "https://youtube.com/watch?v=conc-2"),
                    yt_command.callback(cast(Any, cog), cast(Any, int3), "https://youtube.com/watch?v=conc-3"),
                )

            self.assertEqual(max_concurrent_starts, 1)
            self.assertEqual(sum(vc.play.call_count for vc in all_vcs), 1)
            replies = [i.edit_original_response.await_args.kwargs["content"] for i in all_interactions]
            now_playing = [r for r in replies if r.startswith("Now playing: ")]
            queued_1 = [r for r in replies if r.startswith("Added to queue (#1): ")]
            queued_2 = [r for r in replies if r.startswith("Added to queue (#2): ")]
            self.assertEqual(len(now_playing), 1)
            self.assertEqual(len(queued_1), 1)
            self.assertEqual(len(queued_2), 1)

            expected_order = [
                now_playing[0].removeprefix("Now playing: "),
                queued_1[0].removeprefix("Added to queue (#1): "),
                queued_2[0].removeprefix("Added to queue (#2): "),
            ]
            played_order = [cog._active_item.title]
            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            while cog._active_item is not None:
                active_vc = cog._active_vc
                self._trigger_after_from_thread(active_vc._state["after_callbacks"][-1], None)
                await self._drain_pending_futures(cog)
                if cog._active_item is not None:
                    played_order.append(cog._active_item.title)

            self.assertEqual(played_order, expected_order)
            for path in mp3s:
                self.assertFalse(path.exists())
            for handle in stderr_files:
                self.assertTrue(handle.closed)

        asyncio.run(run_test())

    def test_stop_clears_global_queue_and_ignores_stale_after_callback(self):
        """/stop stops active playback, clears the global queue, and prevents stale advancement."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            stop_command = self.bot.tree.get_command("stop")

            # Stopping when nothing is active responds ephemerally.
            idle_interaction = DummyInteraction()
            await stop_command.callback(cast(Any, cog), cast(Any, idle_interaction))
            idle_interaction.response.send_message.assert_awaited_once_with(
                "Not connected to a voice channel.",
                ephemeral=True,
            )

            guild_a, ch_a, int_a = self._make_target(1, 10)
            vc_a = self._make_fake_vc(guild_a, ch_a)
            ch_a.connect = AsyncMock(side_effect=lambda **_: setattr(guild_a, "voice_client", vc_a) or vc_a)
            guild_b, ch_b, int_b = self._make_target(2, 20)
            vc_b = self._make_fake_vc(guild_b, ch_b)
            ch_b.connect = AsyncMock(side_effect=lambda **_: setattr(guild_b, "voice_client", vc_b) or vc_b)

            mp3_1 = self.create_fake_download("stop-same")
            mp3_2 = self.create_fake_download("stop-queued")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Active Track", "url": "https://example.com/s1", "id": "stop-same"},
                    {"title": "Queued Track", "url": "https://example.com/s2", "id": "stop-queued"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_a), "https://youtube.com/watch?v=stop-same")
                await yt_command.callback(cast(Any, cog), cast(Any, int_b), "https://youtube.com/watch?v=stop-queued")

            stale_after = vc_a._state["after_callbacks"][0]
            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            stop_interaction = DummyInteraction()
            stop_interaction.guild = guild_a
            await stop_command.callback(cast(Any, cog), cast(Any, stop_interaction))

            vc_a.stop.assert_called_once()
            stop_interaction.response.send_message.assert_awaited_once_with(
                "Stopped playback and cleared 1 queued track(s).",
                ephemeral=False,
            )
            self.assertIsNone(cog._active_item)
            self.assertIsNone(cog._active_vc)
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3_1.exists())
            self.assertFalse(mp3_2.exists())
            for handle in stderr_files:
                self.assertTrue(handle.closed)

            # Start a brand new track reusing the same video ID, then fire the stale callback.
            reused_mp3 = self.create_fake_download("stop-same")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Fresh Track", "url": "https://example.com/fresh", "id": "stop-same"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int_a), "https://youtube.com/watch?v=stop-same")

            self._trigger_after_from_thread(stale_after, None)
            await self._drain_pending_futures(cog)
            self.assertEqual(cog._active_item.title, "Fresh Track")
            self.assertTrue(reused_mp3.exists(), "Stale after callback must not delete the new track's MP3")

            self._trigger_after_from_thread(vc_a._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertFalse(reused_mp3.exists())

        asyncio.run(run_test())

    def test_duplicate_video_id_keeps_mp3_until_last_copy_finishes(self):
        """Queueing the same video ID twice keeps its local MP3 alive until the second finishes."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, int1 = self._make_target(7, 70)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int2 = DummyInteraction()
            int2.guild = guild
            int2.user = SimpleNamespace(mention="<@dup>", voice=SimpleNamespace(channel=ch))

            shared_mp3 = self.create_fake_download("dup-id")
            metadata = {"title": "Repeated Song", "url": "https://example.com/dup", "id": "dup-id"}
            with patch.object(
                yt_dlp.YoutubeDL, "extract_info", side_effect=[metadata, metadata]
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int1), "https://youtube.com/watch?v=dup-id")
                await yt_command.callback(cast(Any, cog), cast(Any, int2), "https://youtube.com/watch?v=dup-id")

            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertEqual(cog._active_item.title, "Repeated Song")
            self.assertTrue(shared_mp3.exists())
            self.assertTrue(stderr_files[0].closed)

            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertFalse(shared_mp3.exists())
            self.assertTrue(stderr_files[1].closed)

        asyncio.run(run_test())

    def test_cog_unload_clears_global_queue_and_resources(self):
        """Unloading the cog cleans up active and queued tracks without leaking files or handles."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, int1 = self._make_target(8, 80)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int2 = DummyInteraction()
            int2.guild = guild
            int2.user = SimpleNamespace(mention="<@u2>", voice=SimpleNamespace(channel=ch))

            mp3_1 = self.create_fake_download("unload-1")
            mp3_2 = self.create_fake_download("unload-2")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Unload One", "url": "https://example.com/u1", "id": "unload-1"},
                    {"title": "Unload Two", "url": "https://example.com/u2", "id": "unload-2"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int1), "https://youtube.com/watch?v=unload-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int2), "https://youtube.com/watch?v=unload-2")

            late_after = vc._state["after_callbacks"][0]
            stderr_files = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            cog.cog_unload()

            self.assertIsNone(cog._active_item)
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3_1.exists())
            self.assertFalse(mp3_2.exists())
            for handle in stderr_files:
                self.assertTrue(handle.closed)

            # Late after callback after unload must be a safe no-op with no warnings.
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                self._trigger_after_from_thread(late_after, None)
                await self._drain_pending_futures(cog)
            unawaited = [w for w in caught if "was never awaited" in str(w.message)]
            self.assertEqual(unawaited, [])

        asyncio.run(run_test())

    def test_after_playback_on_closed_loop_cleans_up_without_runtime_warning(self):
        """after_playback closes stderr and deletes filepath even when the event loop is closed."""
        mp3_path = self.create_fake_download("closed-loop")
        stderr_mock = MagicMock()
        closed_loop = asyncio.new_event_loop()
        closed_loop.close()

        called = False

        async def _should_not_run(_error):
            nonlocal called
            called = True

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            after_playback(
                None,
                str(mp3_path),
                voice_client=None,
                title="Closed loop track",
                stderr_file=stderr_mock,
                on_finished=_should_not_run,
                loop=closed_loop,
            )

        stderr_mock.close.assert_called_once_with()
        self.assertFalse(mp3_path.exists())
        self.assertFalse(called)
        unawaited = [w for w in caught if "was never awaited" in str(w.message)]
        self.assertEqual(unawaited, [])

    def _run_with_strict_runtime_checks(self, coro_factory):
        """Run an async test while failing on unawaited-coroutine warnings or thread exceptions."""
        thread_errors = []
        original_excepthook = threading.excepthook

        def _capture_thread_exc(args):
            thread_errors.append(args.exc_value)

        threading.excepthook = _capture_thread_exc
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always", RuntimeWarning)
                asyncio.run(coro_factory())
        finally:
            threading.excepthook = original_excepthook

        self.assertEqual(thread_errors, [], f"Unhandled thread exceptions: {thread_errors}")
        unawaited = [
            f"{w.category.__name__}: {w.message}"
            for w in caught
            if issubclass(w.category, RuntimeWarning) and "was never awaited" in str(w.message)
        ]
        self.assertEqual(unawaited, [], f"Unexpected unawaited coroutine warnings: {unawaited}")

    def _snapshot_temp_mp3s(self):
        """Return the current set of resolved MP3 paths inside TEMP_AUDIO_DIR."""
        if not TEMP_AUDIO_DIR.is_dir():
            return set()
        return {p.resolve() for p in TEMP_AUDIO_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"}

    def test_queue_01_idle_start_plays_immediately(self):
        """1. Calling /yt while idle starts immediately, leaves queue empty, and cleans up."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, interaction = self._make_target(1001, 101)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)

            mp3 = self.create_fake_download("q01-idle")
            metadata = {"title": "Idle Start Song", "url": "https://example.com/q01", "id": "q01-idle"}

            with patch.object(yt_dlp.YoutubeDL, "extract_info", return_value=metadata), patch(
                "discord.FFmpegPCMAudio", return_value=MagicMock()
            ):
                await yt_command.callback(cast(Any, cog), cast(Any, interaction), "https://youtube.com/watch?v=q01-idle")

            vc.stop.assert_not_called()
            vc.play.assert_called_once()
            self.assertEqual(len(cog._queue), 0)
            self.assertEqual(cog._active_item.title, "Idle Start Song")
            interaction.edit_original_response.assert_awaited_once_with(content="Now playing: Idle Start Song")
            stderr_handle = cog._active_item.player.stderr_file

            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertTrue(stderr_handle.closed)
            self.assertFalse(mp3.exists())
            self.assertIsNone(cog._active_item)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_02_playing_in_same_channel_appends_without_interrupting(self):
        """2. Calling /yt while playing in the same channel queues #1 without stopping."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, int1 = self._make_target(1002, 201)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int2 = DummyInteraction()
            int2.guild = guild
            int2.user = SimpleNamespace(mention="<@u2>", voice=SimpleNamespace(channel=ch))

            mp3_1 = self.create_fake_download("q02-first")
            mp3_2 = self.create_fake_download("q02-second")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Playing First", "url": "https://example.com/1", "id": "q02-first"},
                    {"title": "Queued Second", "url": "https://example.com/2", "id": "q02-second"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int1), "https://youtube.com/watch?v=q02-first")
                await yt_command.callback(cast(Any, cog), cast(Any, int2), "https://youtube.com/watch?v=q02-second")

            vc.stop.assert_not_called()
            vc.move_to.assert_not_awaited()
            vc.play.assert_called_once()
            int1.edit_original_response.assert_awaited_once_with(content="Now playing: Playing First")
            int2.edit_original_response.assert_awaited_once_with(content="Added to queue (#1): Queued Second")
            self.assertEqual([i.title for i in cog._queue], ["Queued Second"])

            handles = [cog._active_item.player.stderr_file, cog._queue[0].player.stderr_file]
            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)

            self.assertFalse(mp3_1.exists())
            self.assertFalse(mp3_2.exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_03_paused_in_same_channel_appends_without_interrupting(self):
        """3. Calling /yt while paused (is_playing=False, is_paused=True) queues #1."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, interaction = self._make_target(1003, 301)
            vc = self._make_fake_vc(guild, ch, playing=False, paused=True)
            guild.voice_client = vc
            self.assertFalse(vc.is_playing())
            self.assertTrue(vc.is_paused())

            mp3 = self.create_fake_download("q03-paused")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Queued While Paused", "url": "https://example.com/p", "id": "q03-paused"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, interaction), "https://youtube.com/watch?v=q03-paused")

            vc.stop.assert_not_called()
            vc.move_to.assert_not_awaited()
            vc.play.assert_not_called()
            interaction.edit_original_response.assert_awaited_once_with(
                content="Added to queue (#1): Queued While Paused"
            )
            self.assertEqual([i.title for i in cog._queue], ["Queued While Paused"])
            stderr_handle = cog._queue[0].player.stderr_file

            cog.cog_unload()
            self.assertEqual(len(cog._queue), 0)
            self.assertTrue(stderr_handle.closed)
            self.assertFalse(mp3.exists())
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_04_global_sharing_across_channels_and_guilds(self):
        """4. Guild 1/Ch 2 and Guild 2/Ch 9 append to the same global queue behind Guild 1/Ch 1."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild_1, ch_1, int_1 = self._make_target(1, 1)
            vc_1 = self._make_fake_vc(guild_1, ch_1)
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)

            ch_2 = SimpleNamespace(id=2, connect=AsyncMock())
            int_2 = DummyInteraction()
            int_2.guild = guild_1
            int_2.user = SimpleNamespace(mention="<@g1c2>", voice=SimpleNamespace(channel=ch_2))

            guild_2, ch_9, int_9 = self._make_target(2, 9)
            vc_2 = self._make_fake_vc(guild_2, ch_9)
            ch_9.connect = AsyncMock(side_effect=lambda **_: setattr(guild_2, "voice_client", vc_2) or vc_2)

            mp3s = [self.create_fake_download(vid) for vid in ("q04-1", "q04-2", "q04-3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "G1C1 Track", "url": "https://example.com/1", "id": "q04-1"},
                    {"title": "G1C2 Track", "url": "https://example.com/2", "id": "q04-2"},
                    {"title": "G2C9 Track", "url": "https://example.com/3", "id": "q04-3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=q04-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=q04-2")
                await yt_command.callback(cast(Any, cog), cast(Any, int_9), "https://youtube.com/watch?v=q04-3")

            int_1.edit_original_response.assert_awaited_once_with(content="Now playing: G1C1 Track")
            int_2.edit_original_response.assert_awaited_once_with(content="Added to queue (#1): G1C2 Track")
            int_9.edit_original_response.assert_awaited_once_with(content="Added to queue (#2): G2C9 Track")
            vc_1.stop.assert_not_called()
            vc_1.move_to.assert_not_awaited()
            vc_1.play.assert_called_once()
            ch_2.connect.assert_not_awaited()
            ch_9.connect.assert_not_awaited()
            vc_2.play.assert_not_called()
            self.assertEqual([i.title for i in cog._queue], ["G1C2 Track", "G2C9 Track"])

            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]
            cog.cog_unload()
            for mp3 in mp3s:
                self.assertFalse(mp3.exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_05_fifo_auto_advance_and_thread_safety(self):
        """5. after(None) from a worker thread cleans up and advances FIFO across channel and guild."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            played_titles = []

            guild_1, ch_1, int_1 = self._make_target(11, 1)
            vc_1 = self._make_fake_vc(
                guild_1,
                ch_1,
                play_side_effect=lambda src, _after: played_titles.append(src.title),
            )
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)
            ch_2 = SimpleNamespace(id=2, connect=AsyncMock())
            int_2 = DummyInteraction()
            int_2.guild = guild_1
            int_2.user = SimpleNamespace(mention="<@c2>", voice=SimpleNamespace(channel=ch_2))

            guild_2, ch_9, int_9 = self._make_target(22, 9)
            vc_2 = self._make_fake_vc(
                guild_2,
                ch_9,
                play_side_effect=lambda src, _after: played_titles.append(src.title),
            )
            ch_9.connect = AsyncMock(side_effect=lambda **_: setattr(guild_2, "voice_client", vc_2) or vc_2)

            mp3s = [self.create_fake_download(vid) for vid in ("q05-1", "q05-2", "q05-3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "FIFO One", "url": "https://example.com/1", "id": "q05-1"},
                    {"title": "FIFO Two", "url": "https://example.com/2", "id": "q05-2"},
                    {"title": "FIFO Three", "url": "https://example.com/3", "id": "q05-3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=q05-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=q05-2")
                await yt_command.callback(cast(Any, cog), cast(Any, int_9), "https://youtube.com/watch?v=q05-3")

            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            self._trigger_after_from_thread(vc_1._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[0].exists())
            self.assertTrue(handles[0].closed)
            vc_1.move_to.assert_awaited_once_with(ch_2)
            self.assertEqual(cog._active_item.title, "FIFO Two")
            self.assertTrue(mp3s[1].exists())

            self._trigger_after_from_thread(vc_1._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[1].exists())
            self.assertTrue(handles[1].closed)
            vc_1.disconnect.assert_awaited_once_with(force=True)
            ch_9.connect.assert_awaited_once()
            self.assertEqual(cog._active_item.title, "FIFO Three")
            self.assertTrue(mp3s[2].exists())

            self._trigger_after_from_thread(vc_2._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[2].exists())
            self.assertTrue(handles[2].closed)
            self.assertEqual(played_titles, ["FIFO One", "FIFO Two", "FIFO Three"])
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_06_empty_queue_resets_to_idle_and_accepts_new_track(self):
        """6. After the last track ends, vc.play is not called again and the next /yt plays immediately."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, int1 = self._make_target(1006, 601)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int2 = DummyInteraction()
            int2.guild = guild
            int2.user = SimpleNamespace(mention="<@n2>", voice=SimpleNamespace(channel=ch))

            mp3_1 = self.create_fake_download("q06-1")
            mp3_2 = self.create_fake_download("q06-2")

            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "First Single", "url": "https://example.com/1", "id": "q06-1"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int1), "https://youtube.com/watch?v=q06-1")

            h1 = cog._active_item.player.stderr_file
            # Mirror discord.py AudioPlayer._do_run(), which stops the player before calling after().
            vc._state["playing"] = False
            vc._state["paused"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)

            self.assertEqual(vc.play.call_count, 1)
            self.assertFalse(vc.is_playing())
            self.assertFalse(vc.is_paused())
            self.assertIsNone(cog._active_item)
            self.assertIsNone(cog._active_vc)
            self.assertIsNone(cog._active_guild)
            self.assertIsNone(cog._active_channel)
            self.assertEqual(len(cog._queue), 0)
            self.assertTrue(h1.closed)
            self.assertFalse(mp3_1.exists())

            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Second After Idle", "url": "https://example.com/2", "id": "q06-2"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int2), "https://youtube.com/watch?v=q06-2")

            int2.edit_original_response.assert_awaited_once_with(content="Now playing: Second After Idle")
            self.assertEqual(vc.play.call_count, 2)
            self.assertEqual(cog._active_item.title, "Second After Idle")
            h2 = cog._active_item.player.stderr_file

            vc._state["playing"] = False
            vc._state["paused"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertTrue(h2.closed)
            self.assertFalse(mp3_2.exists())
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_07_error_recovery_cleans_up_and_advances(self):
        """7. RuntimeError in after and connect/play failures on queued items clean up and advance."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild_1, ch_1, int_1 = self._make_target(701, 1)
            vc_1 = self._make_fake_vc(guild_1, ch_1)
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)

            _g_conn, _c_conn, int_conn = self._make_target(
                702, 2, connect_side_effect=RuntimeError("queue connect failed")
            )

            guild_play, ch_play, int_play = self._make_target(703, 3)
            vc_play_fail = self._make_fake_vc(
                guild_play,
                ch_play,
                play_side_effect=lambda _s, _a: (_ for _ in ()).throw(RuntimeError("queue play failed")),
            )
            ch_play.connect = AsyncMock(
                side_effect=lambda **_: setattr(guild_play, "voice_client", vc_play_fail) or vc_play_fail
            )

            guild_ok, ch_ok, int_ok = self._make_target(704, 4)
            vc_ok = self._make_fake_vc(guild_ok, ch_ok)
            ch_ok.connect = AsyncMock(side_effect=lambda **_: setattr(guild_ok, "voice_client", vc_ok) or vc_ok)

            mp3s = [self.create_fake_download(vid) for vid in ("q07-1", "q07-conn", "q07-play", "q07-ok")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Errored Active", "url": "https://example.com/1", "id": "q07-1"},
                    {"title": "Broken Connect", "url": "https://example.com/2", "id": "q07-conn"},
                    {"title": "Broken Play", "url": "https://example.com/3", "id": "q07-play"},
                    {"title": "Recovered Track", "url": "https://example.com/4", "id": "q07-ok"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock() for _ in range(4)]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=q07-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_conn), "https://youtube.com/watch?v=q07-conn")
                await yt_command.callback(cast(Any, cog), cast(Any, int_play), "https://youtube.com/watch?v=q07-play")
                await yt_command.callback(cast(Any, cog), cast(Any, int_ok), "https://youtube.com/watch?v=q07-ok")

            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            with self.assertLogs("cogs.normal_user", level="ERROR") as captured:
                self._trigger_after_from_thread(
                    vc_1._state["after_callbacks"][0],
                    RuntimeError("stream crashed"),
                )
                await self._drain_pending_futures(cog)

            log_text = "\n".join(captured.output)
            self.assertIn("stream crashed", log_text)
            self.assertIn("Broken Connect", log_text)
            self.assertIn("Broken Play", log_text)
            self.assertEqual(cog._active_item.title, "Recovered Track")
            self.assertEqual(len(cog._queue), 0)
            vc_ok.play.assert_called_once()
            for idx in range(3):
                self.assertFalse(mp3s[idx].exists())
                self.assertTrue(handles[idx].closed)
            self.assertTrue(mp3s[3].exists())

            self._trigger_after_from_thread(vc_ok._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[3].exists())
            self.assertTrue(handles[3].closed)
            self.assertIsNone(cog._active_item)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_08_invalid_yt_does_not_pollute_queue(self):
        """8. Failed downloads, empty searches, missing MP3s, and no-VC calls leave queue unchanged."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, int_active = self._make_target(801, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)

            int_queued = DummyInteraction()
            int_queued.guild = guild
            int_queued.user = SimpleNamespace(mention="<@q>", voice=SimpleNamespace(channel=ch))

            mp3_1 = self.create_fake_download("q08-active")
            mp3_2 = self.create_fake_download("q08-queued")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Active Track", "url": "https://example.com/1", "id": "q08-active"},
                    {"title": "Queued Track", "url": "https://example.com/2", "id": "q08-queued"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_active), "https://youtube.com/watch?v=q08-active")
                await yt_command.callback(cast(Any, cog), cast(Any, int_queued), "https://youtube.com/watch?v=q08-queued")

            # (a) Caller outside a voice channel.
            int_no_vc = DummyInteraction()
            int_no_vc.guild = guild
            await yt_command.callback(cast(Any, cog), cast(Any, int_no_vc), "https://youtube.com/watch?v=ignored")
            int_no_vc.response.send_message.assert_awaited_once_with(
                "You must be in a voice channel to use this command.",
                ephemeral=True,
            )
            int_no_vc.response.defer.assert_not_awaited()

            # (b) yt-dlp DownloadError.
            int_dl_err = DummyInteraction()
            int_dl_err.guild = guild
            int_dl_err.user = SimpleNamespace(mention="<@e1>", voice=SimpleNamespace(channel=ch))
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=DownloadError("HTTP Error 403: Forbidden"),
            ):
                await yt_command.callback(cast(Any, cog), cast(Any, int_dl_err), "https://youtube.com/watch?v=bad403")
            self.assertIn("403", int_dl_err.edit_original_response.await_args.kwargs["content"])

            # (c) Empty search results.
            int_empty = DummyInteraction()
            int_empty.guild = guild
            int_empty.user = SimpleNamespace(mention="<@e2>", voice=SimpleNamespace(channel=ch))
            with patch("cogs.normal_user._extract_search_info", return_value={"entries": []}):
                await yt_command.callback(cast(Any, cog), cast(Any, int_empty), "no matching video xyz")
            self.assertIn(
                "YouTube search did not return any playable videos.",
                int_empty.edit_original_response.await_args.kwargs["content"],
            )

            # (d) Missing local MP3 file.
            int_missing = DummyInteraction()
            int_missing.guild = guild
            int_missing.user = SimpleNamespace(mention="<@e3>", voice=SimpleNamespace(channel=ch))
            missing_id = "q08-missing-mp3"
            (TEMP_AUDIO_DIR / f"{missing_id}.mp3").unlink(missing_ok=True)
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Missing", "url": "https://example.com/m", "id": missing_id},
            ):
                await yt_command.callback(cast(Any, cog), cast(Any, int_missing), f"https://youtube.com/watch?v={missing_id}")
            self.assertIn(
                "Downloaded MP3 file was not found locally",
                int_missing.edit_original_response.await_args.kwargs["content"],
            )

            # Active track and global queue must be completely untouched.
            vc.stop.assert_not_called()
            vc.move_to.assert_not_awaited()
            vc.play.assert_called_once()
            self.assertEqual(cog._active_item.title, "Active Track")
            self.assertEqual([i.title for i in cog._queue], ["Queued Track"])

            handles = [cog._active_item.player.stderr_file, cog._queue[0].player.stderr_file]
            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertEqual(cog._active_item.title, "Queued Track")
            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertFalse(mp3_1.exists())
            self.assertFalse(mp3_2.exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_09_stop_clears_global_queue_and_blocks_after_advance(self):
        """9. /stop clears global queue, cleans resources, and stopped after(None) starts nothing."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            stop_command = self.bot.tree.get_command("stop")

            guild_1, ch_1, int_1 = self._make_target(901, 1)
            vc_1 = self._make_fake_vc(guild_1, ch_1)
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)
            guild_2, ch_2, int_2 = self._make_target(902, 2)
            vc_2 = self._make_fake_vc(guild_2, ch_2)
            ch_2.connect = AsyncMock(side_effect=lambda **_: setattr(guild_2, "voice_client", vc_2) or vc_2)
            guild_3, ch_3, int_3 = self._make_target(903, 3)
            vc_3 = self._make_fake_vc(guild_3, ch_3)
            ch_3.connect = AsyncMock(side_effect=lambda **_: setattr(guild_3, "voice_client", vc_3) or vc_3)

            mp3s = [self.create_fake_download(vid) for vid in ("q09-1", "q09-2", "q09-3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Stop Active", "url": "https://example.com/1", "id": "q09-1"},
                    {"title": "Stop Queued 1", "url": "https://example.com/2", "id": "q09-2"},
                    {"title": "Stop Queued 2", "url": "https://example.com/3", "id": "q09-3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=q09-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=q09-2")
                await yt_command.callback(cast(Any, cog), cast(Any, int_3), "https://youtube.com/watch?v=q09-3")

            stopped_after = vc_1._state["after_callbacks"][0]
            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            stop_interaction = DummyInteraction()
            stop_interaction.guild = guild_1
            await stop_command.callback(cast(Any, cog), cast(Any, stop_interaction))

            vc_1.stop.assert_called_once()
            stop_interaction.response.send_message.assert_awaited_once_with(
                "Stopped playback and cleared 2 queued track(s).",
                ephemeral=False,
            )
            self.assertEqual(len(cog._queue), 0)
            self.assertIsNone(cog._active_item)
            for mp3 in mp3s:
                self.assertFalse(mp3.exists())
            for handle in handles:
                self.assertTrue(handle.closed)

            # Triggering the stopped track's after(None) must not start any queued track.
            self._trigger_after_from_thread(stopped_after, None)
            await self._drain_pending_futures(cog)
            vc_1.play.assert_called_once()
            vc_2.play.assert_not_called()
            vc_3.play.assert_not_called()
            self.assertIsNone(cog._active_item)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_10_cog_unload_clears_global_queue_and_resources(self):
        """10. cog.cog_unload() empties global queue and cleans up temp MP3s and stderr handles."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild_1, ch_1, int_1 = self._make_target(1010, 1)
            vc_1 = self._make_fake_vc(guild_1, ch_1)
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)
            guild_2, ch_2, int_2 = self._make_target(1020, 2)
            vc_2 = self._make_fake_vc(guild_2, ch_2)
            ch_2.connect = AsyncMock(side_effect=lambda **_: setattr(guild_2, "voice_client", vc_2) or vc_2)

            mp3_1 = self.create_fake_download("q10-1")
            mp3_2 = self.create_fake_download("q10-2")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Unload Active", "url": "https://example.com/1", "id": "q10-1"},
                    {"title": "Unload Queued", "url": "https://example.com/2", "id": "q10-2"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=q10-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=q10-2")

            handles = [cog._active_item.player.stderr_file, cog._queue[0].player.stderr_file]
            late_after = vc_1._state["after_callbacks"][0]

            cog.cog_unload()

            self.assertEqual(len(cog._queue), 0)
            self.assertIsNone(cog._active_item)
            self.assertFalse(mp3_1.exists())
            self.assertFalse(mp3_2.exists())
            for handle in handles:
                self.assertTrue(handle.closed)

            self._trigger_after_from_thread(late_after, None)
            await self._drain_pending_futures(cog)
            vc_2.play.assert_not_called()
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_queue_11_concurrent_yt_calls_race_check(self):
        """11. Two concurrent /yt calls while idle call vc.play once, queue the other, then advance."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")

            guild, ch, int_1 = self._make_target(1101, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int_2 = DummyInteraction()
            int_2.guild = guild
            int_2.user = SimpleNamespace(mention="<@r2>", voice=SimpleNamespace(channel=ch))

            mp3_a = self.create_fake_download("q11-a")
            mp3_b = self.create_fake_download("q11-b")
            created_players = []
            real_from_url = YTDLSource.from_url

            async def _interleaved_from_url(url, *, loop=None):
                await asyncio.sleep(0.02 if url.endswith("q11-a") else 0.03)
                player = await real_from_url(url, loop=loop)
                created_players.append(player)
                return player

            by_url = {
                "https://youtube.com/watch?v=q11-a": {"title": "Race Track A", "url": "https://example.com/a", "id": "q11-a"},
                "https://youtube.com/watch?v=q11-b": {"title": "Race Track B", "url": "https://example.com/b", "id": "q11-b"},
            }

            with patch.object(
                YTDLSource, "from_url", side_effect=_interleaved_from_url
            ), patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=lambda url, download=True: by_url[url],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await asyncio.gather(
                    yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=q11-a"),
                    yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=q11-b"),
                )

            vc.stop.assert_not_called()
            vc.play.assert_called_once()
            replies = [
                int_1.edit_original_response.await_args.kwargs["content"],
                int_2.edit_original_response.await_args.kwargs["content"],
            ]
            self.assertEqual(replies, ["Now playing: Race Track A", "Added to queue (#1): Race Track B"])
            self.assertEqual(cog._active_item.title, "Race Track A")
            self.assertEqual([i.title for i in cog._queue], ["Race Track B"])

            handles = [p.stderr_file for p in created_players]
            self._trigger_after_from_thread(vc._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertEqual(vc.play.call_count, 2)
            self.assertEqual(cog._active_item.title, "Race Track B")
            self.assertFalse(mp3_a.exists())
            self.assertTrue(mp3_b.exists())

            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3_b.exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s(), before_files)

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_command_registered_alongside_existing_commands(self):
        """The normal-user cog registers skip alongside hello, yt, and stop."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            names = {cmd.name for cmd in self.bot.tree.get_commands()}
            self.assertTrue({"hello", "yt", "stop", "skip"}.issubset(names))

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_rejects_dm_and_user_outside_voice_without_affecting_playback(self):
        """/skip rejects DMs and users not in a voice channel without disturbing playback."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild, ch, int_1 = self._make_target(2001, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int_2 = DummyInteraction()
            int_2.guild = guild
            int_2.user = SimpleNamespace(mention="<@u2>", voice=SimpleNamespace(channel=ch))

            mp3_1 = self.create_fake_download("skip-guard-1")
            mp3_2 = self.create_fake_download("skip-guard-2")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Guard Track 1", "url": "https://example.com/1", "id": "skip-guard-1"},
                    {"title": "Guard Track 2", "url": "https://example.com/2", "id": "skip-guard-2"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=skip-guard-1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=skip-guard-2")

            dm_interaction = DummyInteraction()
            dm_interaction.guild = None
            await skip_command.callback(cast(Any, cog), cast(Any, dm_interaction))
            dm_interaction.response.send_message.assert_awaited_once_with(
                "You must be in a voice channel to use this command.",
                ephemeral=True,
            )
            dm_interaction.response.defer.assert_not_awaited()

            no_vc_interaction = DummyInteraction()
            no_vc_interaction.guild = guild
            await skip_command.callback(cast(Any, cog), cast(Any, no_vc_interaction))
            no_vc_interaction.response.send_message.assert_awaited_once_with(
                "You must be in a voice channel to use this command.",
                ephemeral=True,
            )
            no_vc_interaction.response.defer.assert_not_awaited()

            vc.stop.assert_not_called()
            vc.play.assert_called_once()
            self.assertEqual(cog._active_item.title, "Guard Track 1")
            self.assertEqual([i.title for i in cog._queue], ["Guard Track 2"])

            handles = [cog._active_item.player.stderr_file, cog._queue[0].player.stderr_file]
            cog.cog_unload()
            self.assertFalse(mp3_1.exists())
            self.assertFalse(mp3_2.exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_when_nothing_playing_replies_ephemerally(self):
        """/skip replies ephemerally when nothing is playing or paused globally."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            skip_command = self.bot.tree.get_command("skip")

            guild, ch, interaction = self._make_target(2002, 1)
            vc = self._make_fake_vc(guild, ch, playing=False, paused=False)
            guild.voice_client = vc

            await skip_command.callback(cast(Any, cog), cast(Any, interaction))

            interaction.response.send_message.assert_awaited_once_with(
                "Nothing is currently playing.",
                ephemeral=True,
            )
            interaction.response.defer.assert_not_awaited()
            vc.stop.assert_not_called()
            vc.play.assert_not_called()
            self.assertEqual(len(cog._queue), 0)

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_multiple_queued_does_not_double_skip_on_delayed_after(self):
        """/skip plays song 2 (not song 3), keeps song 3 queued, and ignores song 1's delayed after."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild, ch, int_1 = self._make_target(2003, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)

            def _make_int(tag):
                it = DummyInteraction()
                it.guild = guild
                it.user = SimpleNamespace(mention=f"<@{tag}>", voice=SimpleNamespace(channel=ch))
                return it

            mp3s = [self.create_fake_download(vid) for vid in ("sk-m1", "sk-m2", "sk-m3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Song One", "url": "https://example.com/1", "id": "sk-m1"},
                    {"title": "Song Two", "url": "https://example.com/2", "id": "sk-m2"},
                    {"title": "Song Three", "url": "https://example.com/3", "id": "sk-m3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-m1")
                await yt_command.callback(cast(Any, cog), cast(Any, _make_int("2")), "https://youtube.com/watch?v=sk-m2")
                await yt_command.callback(cast(Any, cog), cast(Any, _make_int("3")), "https://youtube.com/watch?v=sk-m3")

            song1_after = vc._state["after_callbacks"][0]
            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            skip_int = _make_int("skip")
            await skip_command.callback(cast(Any, cog), cast(Any, skip_int))

            vc.stop.assert_called_once()
            self.assertEqual(vc.play.call_count, 2)
            skip_int.response.defer.assert_awaited_once_with(thinking=True)
            skip_int.edit_original_response.assert_awaited_once_with(
                content="Skipped: Song One. Now playing: Song Two"
            )
            self.assertEqual(cog._active_item.title, "Song Two")
            self.assertEqual([i.title for i in cog._queue], ["Song Three"])
            self.assertFalse(mp3s[0].exists())
            self.assertTrue(handles[0].closed)
            self.assertTrue(mp3s[1].exists())
            self.assertTrue(mp3s[2].exists())

            # Song 1's delayed after(None) must NOT double-skip Song 2.
            self._trigger_after_from_thread(song1_after, None)
            await self._drain_pending_futures(cog)
            self.assertEqual(vc.play.call_count, 2)
            self.assertEqual(cog._active_item.title, "Song Two")
            self.assertEqual([i.title for i in cog._queue], ["Song Three"])
            self.assertTrue(mp3s[1].exists())

            # Cleanly finish remaining tracks.
            vc._state["playing"] = False
            vc._state["paused"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertEqual(cog._active_item.title, "Song Three")
            vc._state["playing"] = False
            vc._state["paused"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][2], None)
            await self._drain_pending_futures(cog)
            self.assertIsNone(cog._active_item)
            for mp3 in mp3s:
                self.assertFalse(mp3.exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_while_paused_advances_to_next_track(self):
        """/skip cleanly skips a paused track and immediately starts the next queued track."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild, ch, int_1 = self._make_target(2004, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)
            int_2 = DummyInteraction()
            int_2.guild = guild
            int_2.user = SimpleNamespace(mention="<@2>", voice=SimpleNamespace(channel=ch))

            mp3_1 = self.create_fake_download("sk-p1")
            mp3_2 = self.create_fake_download("sk-p2")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Paused Song", "url": "https://example.com/1", "id": "sk-p1"},
                    {"title": "Next After Pause", "url": "https://example.com/2", "id": "sk-p2"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-p1")
                vc._state["playing"] = False
                vc._state["paused"] = True
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=sk-p2")

            handles = [cog._active_item.player.stderr_file, cog._queue[0].player.stderr_file]
            skip_int = DummyInteraction()
            skip_int.guild = guild
            skip_int.user = SimpleNamespace(mention="<@s>", voice=SimpleNamespace(channel=ch))
            await skip_command.callback(cast(Any, cog), cast(Any, skip_int))

            vc.stop.assert_called_once()
            self.assertEqual(vc.play.call_count, 2)
            self.assertTrue(vc.is_playing())
            self.assertFalse(vc.is_paused())
            skip_int.edit_original_response.assert_awaited_once_with(
                content="Skipped: Paused Song. Now playing: Next After Pause"
            )
            self.assertFalse(mp3_1.exists())
            self.assertTrue(handles[0].closed)

            vc._state["playing"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3_2.exists())
            self.assertTrue(handles[1].closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_transitions_across_channels_and_guilds(self):
        """/skip switches cleanly from Guild 1/Ch 1 to Guild 1/Ch 2 and then to Guild 2/Ch 9."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild_1, ch_1, int_1 = self._make_target(1, 1)
            vc_1 = self._make_fake_vc(guild_1, ch_1)
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)
            ch_2 = SimpleNamespace(id=2, connect=AsyncMock())
            int_2 = DummyInteraction()
            int_2.guild = guild_1
            int_2.user = SimpleNamespace(mention="<@g1c2>", voice=SimpleNamespace(channel=ch_2))

            guild_2, ch_9, int_9 = self._make_target(2, 9)
            vc_2 = self._make_fake_vc(guild_2, ch_9)
            ch_9.connect = AsyncMock(side_effect=lambda **_: setattr(guild_2, "voice_client", vc_2) or vc_2)

            mp3s = [self.create_fake_download(vid) for vid in ("sk-x1", "sk-x2", "sk-x3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "G1C1 Song", "url": "https://example.com/1", "id": "sk-x1"},
                    {"title": "G1C2 Song", "url": "https://example.com/2", "id": "sk-x2"},
                    {"title": "G2C9 Song", "url": "https://example.com/3", "id": "sk-x3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-x1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_2), "https://youtube.com/watch?v=sk-x2")
                await yt_command.callback(cast(Any, cog), cast(Any, int_9), "https://youtube.com/watch?v=sk-x3")

            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            skip_1 = DummyInteraction()
            skip_1.guild = guild_1
            skip_1.user = SimpleNamespace(mention="<@s1>", voice=SimpleNamespace(channel=ch_1))
            await skip_command.callback(cast(Any, cog), cast(Any, skip_1))
            skip_1.edit_original_response.assert_awaited_once_with(
                content="Skipped: G1C1 Song. Now playing: G1C2 Song"
            )
            vc_1.move_to.assert_awaited_once_with(ch_2)
            self.assertIs(cog._active_guild, guild_1)
            self.assertIs(cog._active_channel, ch_2)
            self.assertFalse(mp3s[0].exists())

            skip_2 = DummyInteraction()
            skip_2.guild = guild_1
            skip_2.user = SimpleNamespace(mention="<@s2>", voice=SimpleNamespace(channel=ch_2))
            await skip_command.callback(cast(Any, cog), cast(Any, skip_2))
            skip_2.edit_original_response.assert_awaited_once_with(
                content="Skipped: G1C2 Song. Now playing: G2C9 Song"
            )
            vc_1.disconnect.assert_awaited_once_with(force=True)
            ch_9.connect.assert_awaited_once()
            vc_2.play.assert_called_once()
            self.assertIs(cog._active_guild, guild_2)
            self.assertIs(cog._active_channel, ch_9)
            self.assertFalse(mp3s[1].exists())

            vc_2._state["playing"] = False
            self._trigger_after_from_thread(vc_2._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[2].exists())
            for handle in handles:
                self.assertTrue(handle.closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_last_song_empties_state_and_allows_immediate_yt(self):
        """/skip on the last track cleans up, resets active state, and lets /yt start immediately."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild, ch, int_1 = self._make_target(2005, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)

            mp3_1 = self.create_fake_download("sk-last-1")
            mp3_2 = self.create_fake_download("sk-last-2")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Last Song", "url": "https://example.com/1", "id": "sk-last-1"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-last-1")

            h1 = cog._active_item.player.stderr_file
            old_after = vc._state["after_callbacks"][0]

            skip_int = DummyInteraction()
            skip_int.guild = guild
            skip_int.user = SimpleNamespace(mention="<@s>", voice=SimpleNamespace(channel=ch))
            await skip_command.callback(cast(Any, cog), cast(Any, skip_int))

            vc.stop.assert_called_once()
            skip_int.edit_original_response.assert_awaited_once_with(
                content="Skipped: Last Song. Queue is now empty."
            )
            self.assertIsNone(cog._active_item)
            self.assertIsNone(cog._active_vc)
            self.assertIsNone(cog._active_guild)
            self.assertIsNone(cog._active_channel)
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3_1.exists())
            self.assertTrue(h1.closed)

            self._trigger_after_from_thread(old_after, None)
            await self._drain_pending_futures(cog)

            int_next = DummyInteraction()
            int_next.guild = guild
            int_next.user = SimpleNamespace(mention="<@n>", voice=SimpleNamespace(channel=ch))
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Fresh After Skip", "url": "https://example.com/2", "id": "sk-last-2"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int_next), "https://youtube.com/watch?v=sk-last-2")

            int_next.edit_original_response.assert_awaited_once_with(content="Now playing: Fresh After Skip")
            self.assertEqual(vc.play.call_count, 2)
            h2 = cog._active_item.player.stderr_file
            vc._state["playing"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][1], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3_2.exists())
            self.assertTrue(h2.closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_when_next_queued_track_fails_advances_to_third(self):
        """/skip logs and cleans up a failing queued track and immediately plays song 3."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild_1, ch_1, int_1 = self._make_target(2006, 1)
            vc_1 = self._make_fake_vc(guild_1, ch_1)
            ch_1.connect = AsyncMock(side_effect=lambda **_: setattr(guild_1, "voice_client", vc_1) or vc_1)

            _g_fail, _c_fail, int_fail = self._make_target(
                2007, 2, connect_side_effect=RuntimeError("skip target unreachable")
            )

            guild_3, ch_3, int_3 = self._make_target(2008, 3)
            vc_3 = self._make_fake_vc(guild_3, ch_3)
            ch_3.connect = AsyncMock(side_effect=lambda **_: setattr(guild_3, "voice_client", vc_3) or vc_3)

            mp3s = [self.create_fake_download(vid) for vid in ("sk-f1", "sk-f2", "sk-f3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Skip Source", "url": "https://example.com/1", "id": "sk-f1"},
                    {"title": "Broken Next", "url": "https://example.com/2", "id": "sk-f2"},
                    {"title": "Healthy Third", "url": "https://example.com/3", "id": "sk-f3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-f1")
                await yt_command.callback(cast(Any, cog), cast(Any, int_fail), "https://youtube.com/watch?v=sk-f2")
                await yt_command.callback(cast(Any, cog), cast(Any, int_3), "https://youtube.com/watch?v=sk-f3")

            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]

            skip_int = DummyInteraction()
            skip_int.guild = guild_1
            skip_int.user = SimpleNamespace(mention="<@s>", voice=SimpleNamespace(channel=ch_1))
            with self.assertLogs("cogs.normal_user", level="ERROR") as captured:
                await skip_command.callback(cast(Any, cog), cast(Any, skip_int))

            self.assertIn("Broken Next", "\n".join(captured.output))
            skip_int.edit_original_response.assert_awaited_once_with(
                content="Skipped: Skip Source. Now playing: Healthy Third"
            )
            self.assertEqual(cog._active_item.title, "Healthy Third")
            self.assertEqual(len(cog._queue), 0)
            vc_3.play.assert_called_once()
            self.assertFalse(mp3s[0].exists())
            self.assertFalse(mp3s[1].exists())
            self.assertTrue(handles[0].closed)
            self.assertTrue(handles[1].closed)
            self.assertTrue(mp3s[2].exists())

            vc_3._state["playing"] = False
            self._trigger_after_from_thread(vc_3._state["after_callbacks"][0], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[2].exists())
            self.assertTrue(handles[2].closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_rapid_double_skip_advances_strictly_one_per_call(self):
        """Two concurrent /skip calls serialize via the global lock and skip strictly one song each."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")

            guild, ch, int_1 = self._make_target(2009, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)

            def _make_int(tag):
                it = DummyInteraction()
                it.guild = guild
                it.user = SimpleNamespace(mention=f"<@{tag}>", voice=SimpleNamespace(channel=ch))
                return it

            mp3s = [self.create_fake_download(vid) for vid in ("sk-d1", "sk-d2", "sk-d3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Race 1", "url": "https://example.com/1", "id": "sk-d1"},
                    {"title": "Race 2", "url": "https://example.com/2", "id": "sk-d2"},
                    {"title": "Race 3", "url": "https://example.com/3", "id": "sk-d3"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-d1")
                await yt_command.callback(cast(Any, cog), cast(Any, _make_int("2")), "https://youtube.com/watch?v=sk-d2")
                await yt_command.callback(cast(Any, cog), cast(Any, _make_int("3")), "https://youtube.com/watch?v=sk-d3")

            handles = [cog._active_item.player.stderr_file] + [i.player.stderr_file for i in cog._queue]
            skip_1 = _make_int("skip1")
            skip_2 = _make_int("skip2")

            await asyncio.gather(
                skip_command.callback(cast(Any, cog), cast(Any, skip_1)),
                skip_command.callback(cast(Any, cog), cast(Any, skip_2)),
            )

            replies = [
                skip_1.edit_original_response.await_args.kwargs["content"],
                skip_2.edit_original_response.await_args.kwargs["content"],
            ]
            self.assertEqual(
                replies,
                [
                    "Skipped: Race 1. Now playing: Race 2",
                    "Skipped: Race 2. Now playing: Race 3",
                ],
            )
            self.assertEqual(vc.play.call_count, 3)
            self.assertEqual(cog._active_item.title, "Race 3")
            self.assertEqual(len(cog._queue), 0)
            self.assertFalse(mp3s[0].exists())
            self.assertFalse(mp3s[1].exists())
            self.assertTrue(handles[0].closed)
            self.assertTrue(handles[1].closed)

            vc._state["playing"] = False
            self._trigger_after_from_thread(vc._state["after_callbacks"][2], None)
            await self._drain_pending_futures(cog)
            self.assertFalse(mp3s[2].exists())
            self.assertTrue(handles[2].closed)
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)

    def test_skip_does_not_interfere_with_yt_stop_or_hello(self):
        """/yt queues onto skipped-to track, /stop clears remaining queue, and /hello still greets."""
        before_files = self._snapshot_temp_mp3s()

        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            yt_command = self.bot.tree.get_command("yt")
            skip_command = self.bot.tree.get_command("skip")
            stop_command = self.bot.tree.get_command("stop")
            hello_command = self.bot.tree.get_command("hello")

            guild, ch, int_1 = self._make_target(2010, 1)
            vc = self._make_fake_vc(guild, ch)
            ch.connect = AsyncMock(side_effect=lambda **_: setattr(guild, "voice_client", vc) or vc)

            def _make_int(tag):
                it = DummyInteraction()
                it.guild = guild
                it.user = SimpleNamespace(mention=f"<@{tag}>", voice=SimpleNamespace(channel=ch))
                return it

            mp3s = [self.create_fake_download(vid) for vid in ("sk-n1", "sk-n2", "sk-n3")]
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                side_effect=[
                    {"title": "Combo 1", "url": "https://example.com/1", "id": "sk-n1"},
                    {"title": "Combo 2", "url": "https://example.com/2", "id": "sk-n2"},
                ],
            ), patch("discord.FFmpegPCMAudio", side_effect=[MagicMock(), MagicMock()]):
                await yt_command.callback(cast(Any, cog), cast(Any, int_1), "https://youtube.com/watch?v=sk-n1")
                await yt_command.callback(cast(Any, cog), cast(Any, _make_int("2")), "https://youtube.com/watch?v=sk-n2")

            h1 = cog._active_item.player.stderr_file
            h2 = cog._queue[0].player.stderr_file

            skip_int = _make_int("skip")
            await skip_command.callback(cast(Any, cog), cast(Any, skip_int))
            skip_int.edit_original_response.assert_awaited_once_with(
                content="Skipped: Combo 1. Now playing: Combo 2"
            )

            # /yt after /skip queues onto Combo 2.
            int_3 = _make_int("3")
            with patch.object(
                yt_dlp.YoutubeDL,
                "extract_info",
                return_value={"title": "Combo 3", "url": "https://example.com/3", "id": "sk-n3"},
            ), patch("discord.FFmpegPCMAudio", return_value=MagicMock()):
                await yt_command.callback(cast(Any, cog), cast(Any, int_3), "https://youtube.com/watch?v=sk-n3")
            int_3.edit_original_response.assert_awaited_once_with(
                content="Added to queue (#1): Combo 3"
            )
            h3 = cog._queue[0].player.stderr_file

            # /stop after /skip stops Combo 2 and clears Combo 3.
            stop_int = _make_int("stop")
            await stop_command.callback(cast(Any, cog), cast(Any, stop_int))
            stop_int.response.send_message.assert_awaited_once_with(
                "Stopped playback and cleared 1 queued track(s).",
                ephemeral=False,
            )
            self.assertIsNone(cog._active_item)
            self.assertEqual(len(cog._queue), 0)
            for mp3 in mp3s:
                self.assertFalse(mp3.exists())
            for handle in (h1, h2, h3):
                self.assertTrue(handle.closed)

            # /hello still responds identically.
            hello_int = DummyInteraction()
            await hello_command.callback(cast(Any, cog), cast(Any, hello_int))
            hello_int.response.send_message.assert_awaited_once_with("Hello, <@123>!")
            self.assertEqual(self._snapshot_temp_mp3s() - before_files, set())

        self._run_with_strict_runtime_checks(run_test)


# Section 3: Opt-in Interactive Test (YouTubeAudioOutputTest)


class AudioPlayer:
    """Small pygame player following the standalone AudioPlayer example."""

    def __init__(self, file_path: str):
        if pygame is None:
            raise RuntimeError("pygame is not installed")
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
        self.file_path = file_path
        self.is_paused = False
        self._volume = 0.7
        pygame.mixer.music.load(self.file_path)
        pygame.mixer.music.set_volume(self._volume)

    def play(self):
        """Start pygame music playback."""
        self.is_paused = False
        pygame.mixer.music.play()

    def is_playing(self) -> bool:
        """Return whether pygame is currently playing audibly."""
        return pygame.mixer.music.get_busy() and not self.is_paused

    def cleanup(self):
        """Stop and unload pygame music resources."""
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        pygame.mixer.quit()


class YouTubeAudioOutputTest(unittest.TestCase):
    """Opt-in end-to-end check for downloaded YouTube MP3 playback through pygame."""

    @unittest.skipUnless(
        os.getenv("YOUTUBE_AUDIO_TEST_URL")
        and os.getenv("YOUTUBE_AUDIO_TEST_INTERACTIVE") == "1",
        "Interactive test",
    )
    def test_downloaded_mp3_plays_through_pygame_output(self):
        """A downloaded YouTube MP3 is decoded and audibly confirmed through pygame."""
        if pygame is None:
            self.skipTest("pygame is not installed")

        url = os.environ["YOUTUBE_AUDIO_TEST_URL"]
        player = None

        with tempfile.TemporaryDirectory(prefix="youtube-audio-check-") as temp_dir:
            output_template = str(Path(temp_dir) / "%(id)s.%(ext)s")
            options = dict(ytdl_format_options)
            options["outtmpl"] = output_template

            with yt_dlp.YoutubeDL(cast(Any, options)) as downloader:
                info = downloader.extract_info(url, download=True)

            if info and info.get("entries"):
                info = next((entry for entry in info["entries"] if entry), None)
            self.assertIsNotNone(info, "yt-dlp did not return video metadata")
            self.assertTrue(info.get("id"), "yt-dlp returned no video ID")

            mp3_path = Path(temp_dir) / f"{info['id']}.mp3"
            self.assertTrue(mp3_path.is_file(), f"Converted MP3 is missing: {mp3_path}")
            self.assertGreater(mp3_path.stat().st_size, 0, "Converted MP3 is empty")

            try:
                player = AudioPlayer(str(mp3_path))
                decoded_audio = pygame.mixer.Sound(str(mp3_path))
                self.assertTrue(
                    any(decoded_audio.get_raw()),
                    "pygame decoded only silent audio samples from the MP3.",
                )
                player.play()
                deadline = time.monotonic() + 4.0
                playback_started = False
                while time.monotonic() < deadline:
                    if player.is_playing():
                        playback_started = True
                        break
                    time.sleep(0.1)

                self.assertTrue(
                    playback_started,
                    "pygame did not start playing the downloaded MP3; check the audio device/output.",
                )
                print("Playing the downloaded MP3 through this computer's pygame audio output.")
                heard_audio = input("Did you hear the audio? Enter y or n: ").strip().lower()
                self.assertEqual(
                    heard_audio,
                    "y",
                    "pygame playback started but no audible sound was confirmed; check the output device/volume.",
                )
            finally:
                if player is not None:
                    player.cleanup()
                elif pygame.mixer.get_init():
                    pygame.mixer.quit()


if __name__ == "__main__":
    unittest.main()
