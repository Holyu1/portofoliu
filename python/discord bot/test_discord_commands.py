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
import time
import unittest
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
    entry_to_video_url,
    is_url,
    select_most_popular_entry,
    ytdl_format_options,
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

        path = BOT_DIR / "downloads" / f"{video_id}.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"mock downloaded MP3")
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return path.resolve()

    def tearDown(self):
        asyncio.run(self.bot.close())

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
                BOT_DIR / "downloads" / "most-popular.mp3",
            )
            vc.play.assert_called_once()
            interaction.edit_original_response.assert_awaited_once_with(
                content="Now playing: Most popular track"
            )
            vc.play.call_args.kwargs["after"](None)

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

    def test_setup_hook_loads_cog_and_syncs_guild_and_global(self):
        """The setup hook loads the cog and synchronizes guild and global commands."""
        async def run_test():
            original_server_id = config.SERVER_ID
            config.SERVER_ID = 1513127626229678090
            try:
                self.bot.load_extension = AsyncMock()
                self.bot.tree.sync = AsyncMock(side_effect=[[], []])
                self.bot.tree.clear_commands = MagicMock()

                await self.bot.setup_hook()

                self.bot.load_extension.assert_awaited_once_with("cogs.normal_user")
                self.assertEqual(self.bot.tree.sync.await_count, 2)

                guild_call = self.bot.tree.sync.await_args_list[0]
                global_call = self.bot.tree.sync.await_args_list[1]
                self.assertEqual(guild_call.kwargs["guild"].id, 1513127626229678090)
                self.assertEqual(global_call.kwargs, {})

                self.bot.tree.clear_commands.assert_called_once_with(guild=None)
            finally:
                config.SERVER_ID = original_server_id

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

        asyncio.run(run_test())

    def test_yt_requires_local_mp3_instead_of_falling_back_to_remote_url(self):
        """The yt command requires a downloaded local MP3 instead of remote fallback."""
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            missing_id = "missing-local-file-contract-test"
            missing_path = BOT_DIR / "downloads" / f"{missing_id}.mp3"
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
        """A new yt request stops existing playback and moves to the user channel."""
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
            self.create_fake_download("replacement")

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

            vc.move_to.assert_awaited_once_with(voice_channel)
            vc.stop.assert_called_once()
            vc.play.assert_called_once()
            interaction.edit_original_response.assert_awaited_once_with(
                content="Now playing: Replacement track"
            )
            vc.play.call_args.kwargs["after"](None)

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

        asyncio.run(run_test())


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
