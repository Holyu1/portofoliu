import asyncio
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

from yt_dlp.utils import DownloadError
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

BOT_DIR = Path(__file__).resolve().parent
if str(BOT_DIR) not in sys.path:
    sys.path.insert(0, str(BOT_DIR))

import config
from bot import MyBot


class DummyResponse:
    def __init__(self):
        self.send_message = AsyncMock()
        self.defer = AsyncMock()


class DummyInteraction:
    def __init__(self):
        self.response = DummyResponse()
        self.user = SimpleNamespace(mention="<@123>", voice=None)
        self.guild = SimpleNamespace(voice_client=None)
        self.edit_original_response = AsyncMock()


class DiscordCommandTests(unittest.TestCase):
    def setUp(self):
        self.bot = MyBot()

    def tearDown(self):
        asyncio.run(self.bot.close())

    def test_cog_registers_hello_and_yt_commands(self):
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            commands = self.bot.tree.get_commands()
            names = {command.name for command in commands}

            self.assertIn("hello", names)
            self.assertIn("yt", names)

        asyncio.run(run_test())

    def test_setup_hook_loads_cog_and_syncs_guild_and_global(self):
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
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            interaction = DummyInteraction()
            hello_command = self.bot.tree.get_command("hello")

            await hello_command.callback(cast(Any, cog), cast(Any, interaction))

            interaction.response.send_message.assert_awaited_once_with("Hello, <@123>!")

        asyncio.run(run_test())

    def test_invalid_message_content_runs_command_unittests(self):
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

    def test_yt_responds_after_successful_voice_playback(self):
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            voice_channel = SimpleNamespace(connect=AsyncMock())
            vc = SimpleNamespace(
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel.connect.return_value = vc

            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)
            yt_command = self.bot.tree.get_command("yt")

            normal_user_module = cast(Any, importlib.import_module("cogs.normal_user"))
            original_extract = normal_user_module.ytdl.extract_info
            original_ffmpeg_audio = normal_user_module.discord.FFmpegPCMAudio
            original_volume_transformer = normal_user_module.discord.PCMVolumeTransformer
            original_ffmpeg_exe = normal_user_module.imageio_ffmpeg.get_ffmpeg_exe
            ffmpeg_source = MagicMock()
            volume_source = MagicMock()
            extract_mock = MagicMock(return_value={
                "title": "Test song",
                "url": "https://example.com/audio",
            })
            ffmpeg_mock = MagicMock(return_value=ffmpeg_source)
            volume_mock = MagicMock(return_value=volume_source)

            try:
                setattr(normal_user_module.ytdl, "extract_info", extract_mock)
                setattr(normal_user_module.discord, "FFmpegPCMAudio", ffmpeg_mock)
                setattr(normal_user_module.discord, "PCMVolumeTransformer", volume_mock)
                setattr(normal_user_module.imageio_ffmpeg, "get_ffmpeg_exe", MagicMock(return_value="ffmpeg.exe"))

                await yt_command.callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "https://www.youtube.com/watch?v=Jr6aQhnOOg4&t=3785s",
                )
            finally:
                setattr(normal_user_module.ytdl, "extract_info", original_extract)
                setattr(normal_user_module.discord, "FFmpegPCMAudio", original_ffmpeg_audio)
                setattr(normal_user_module.discord, "PCMVolumeTransformer", original_volume_transformer)
                setattr(normal_user_module.imageio_ffmpeg, "get_ffmpeg_exe", original_ffmpeg_exe)

            extract_mock.assert_called_once_with(
                "https://www.youtube.com/watch?v=Jr6aQhnOOg4&t=3785s",
                download=True,
            )
            ffmpeg_mock.assert_called_once_with(
                "https://example.com/audio",
                executable="ffmpeg.exe",
                before_options="-ss 3785",
                options="-vn",
            )
            volume_mock.assert_called_once_with(ffmpeg_source, volume=1.0)

            interaction.response.defer.assert_awaited_once_with(thinking=True)
            vc.play.assert_called_once()
            play_args, play_kwargs = vc.play.call_args
            self.assertIs(play_args[0], volume_source)
            self.assertIn("after", play_kwargs)
            interaction.edit_original_response.assert_awaited_once_with(
                content="Now playing: Test song"
            )

        asyncio.run(run_test())


    def test_yt_uses_existing_local_mp3_and_cleans_it_up(self):
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")
            voice_channel = SimpleNamespace(connect=AsyncMock())
            vc = SimpleNamespace(
                play=MagicMock(),
                is_connected=MagicMock(return_value=True),
                is_playing=MagicMock(return_value=False),
                is_paused=MagicMock(return_value=False),
            )
            voice_channel.connect.return_value = vc
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)
            yt_command = self.bot.tree.get_command("yt")

            module = cast(Any, importlib.import_module("cogs.normal_user"))
            original_extract = module.ytdl.extract_info
            original_ffmpeg = module.discord.FFmpegPCMAudio
            original_transformer = module.discord.PCMVolumeTransformer
            original_ffmpeg_exe = module.imageio_ffmpeg.get_ffmpeg_exe
            ffmpeg_source = MagicMock()
            volume_source = MagicMock()
            info = {
                "id": "video-id",
                "title": "Test song",
                "filepath": "downloads/video-id.webm",
                "url": "https://example.com/audio",
            }
            extract_mock = MagicMock(return_value=info)
            ffmpeg_mock = MagicMock(return_value=ffmpeg_source)
            transformer_mock = MagicMock(return_value=volume_source)
            previous_cwd = os.getcwd()

            try:
                with tempfile.TemporaryDirectory() as temporary_directory:
                    os.chdir(temporary_directory)
                    try:
                        local_mp3 = Path("downloads/video-id.mp3")
                        local_mp3.parent.mkdir(parents=True)
                        local_mp3.write_bytes(b"mock mp3")
                        module.ytdl.extract_info = extract_mock
                        module.discord.FFmpegPCMAudio = ffmpeg_mock
                        module.discord.PCMVolumeTransformer = transformer_mock
                        module.imageio_ffmpeg.get_ffmpeg_exe = MagicMock(return_value="ffmpeg.exe")

                        await yt_command.callback(
                            cast(Any, cog),
                            cast(Any, interaction),
                            "https://www.youtube.com/watch?v=video-id",
                        )

                        ffmpeg_mock.assert_called_once_with(
                            str(local_mp3),
                            executable="ffmpeg.exe",
                            before_options=None,
                            options="-vn",
                        )
                        transformer_mock.assert_called_once_with(ffmpeg_source, volume=1.0)
                        vc.play.call_args.kwargs["after"](None)
                        self.assertFalse(local_mp3.exists())
                    finally:
                        os.chdir(previous_cwd)
            finally:
                os.chdir(previous_cwd)
                module.ytdl.extract_info = original_extract
                module.discord.FFmpegPCMAudio = original_ffmpeg
                module.discord.PCMVolumeTransformer = original_transformer
                module.imageio_ffmpeg.get_ffmpeg_exe = original_ffmpeg_exe

        asyncio.run(run_test())


    def test_yt_reports_playback_error_as_application_response(self):
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            voice_channel = SimpleNamespace(connect=AsyncMock())
            voice_channel.connect.side_effect = RuntimeError("PyNaCl library needed")

            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)
            yt_command = self.bot.tree.get_command("yt")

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
        async def run_test():
            await self.bot.load_extension("cogs.normal_user")
            cog = self.bot.get_cog("normal_user")

            voice_channel = SimpleNamespace(connect=AsyncMock())
            voice_channel.connect.return_value = SimpleNamespace(play=MagicMock())
            interaction = DummyInteraction()
            interaction.user.voice = SimpleNamespace(channel=voice_channel)
            yt_command = self.bot.tree.get_command("yt")

            normal_user_module = cast(Any, importlib.import_module("cogs.normal_user"))
            original_extract = normal_user_module.ytdl.extract_info
            extract_mock = MagicMock(
                side_effect=DownloadError("HTTP Error 403: Forbidden")
            )

            try:
                setattr(normal_user_module.ytdl, "extract_info", extract_mock)
                await yt_command.callback(
                    cast(Any, cog),
                    cast(Any, interaction),
                    "https://www.youtube.com/watch?v=Jr6aQhnOOg4&t=3785s",
                )
            finally:
                setattr(normal_user_module.ytdl, "extract_info", original_extract)

            interaction.response.defer.assert_awaited_once_with(thinking=True)
            final_response = interaction.edit_original_response.await_args.kwargs["content"]
            self.assertIn("YouTube could not download this audio", final_response)
            self.assertIn("bot verification", final_response)
            self.assertIn("403", final_response)

        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
