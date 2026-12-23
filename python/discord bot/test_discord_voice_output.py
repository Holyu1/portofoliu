"""Opt-in end-to-end MP3 playback check through a real Discord voice connection.

Configure DISCORD_TOKEN in .env and DISCORD_TEST_VOICE_CHANNEL_ID, then run with
DISCORD_VOICE_TEST_INTERACTIVE=1. The test uses YOUTUBE_AUDIO_TEST_URL when set;
otherwise it converts the bundled WebM asset to MP3. Join the voice channel
before starting the test. It never runs during ordinary unittest discovery.
"""

import asyncio
import contextlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, cast

BOT_DIR = Path(__file__).resolve().parent
if str(BOT_DIR) not in sys.path:
    sys.path.insert(0, str(BOT_DIR))
LIVE_TEST_EXPLICITLY_SELECTED = any(
    "test_discord_voice_output" in argument for argument in sys.argv
)

import discord
import yt_dlp

import config
from cogs.normal_user import ffmpeg_path, ytdl_format_options


class DiscordVoiceOutputTest(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(
        LIVE_TEST_EXPLICITLY_SELECTED
        and os.getenv("DISCORD_VOICE_TEST_INTERACTIVE") == "1"
        and os.getenv("DISCORD_TEST_VOICE_CHANNEL_ID")
        and config.DISCORD_TOKEN,
        "Run this test module explicitly and set DISCORD_VOICE_TEST_INTERACTIVE=1, DISCORD_TOKEN, and DISCORD_TEST_VOICE_CHANNEL_ID",
    )
    async def test_downloaded_mp3_is_audible_in_discord_voice(self):
        url = os.getenv("YOUTUBE_AUDIO_TEST_URL")
        channel_id = int(os.environ["DISCORD_TEST_VOICE_CHANNEL_ID"])
        token = config.DISCORD_TOKEN
        self.assertIsNotNone(token)

        with tempfile.TemporaryDirectory(prefix="discord-voice-audio-") as temp_dir:
            options = dict(ytdl_format_options)
            options["outtmpl"] = str(Path(temp_dir) / "%(id)s.%(ext)s")

            def prepare_mp3():
                if url:
                    with yt_dlp.YoutubeDL(cast(Any, options)) as downloader:
                        result = downloader.extract_info(url, download=True)
                    if result and result.get("entries"):
                        result = next(
                            (entry for entry in result["entries"] if isinstance(entry, dict)),
                            None,
                        )
                    if not result or not result.get("id"):
                        raise ValueError("yt-dlp did not return a playable video")
                    return Path(temp_dir) / f"{result['id']}.mp3"

                bundled_audio = next(BOT_DIR.glob("youtube-dQw4w9WgXcQ-*.webm"), None)
                if bundled_audio is None:
                    raise FileNotFoundError(
                        "Set YOUTUBE_AUDIO_TEST_URL or provide the bundled WebM audio asset"
                    )
                mp3_file = Path(temp_dir) / "voice-test.mp3"
                subprocess.run(
                    [
                        ffmpeg_path,
                        "-y",
                        "-i",
                        str(bundled_audio),
                        "-vn",
                        "-codec:a",
                        "libmp3lame",
                        "-b:a",
                        "192k",
                        str(mp3_file),
                    ],
                    check=True,
                    capture_output=True,
                )
                return mp3_file

            mp3_path = await asyncio.to_thread(prepare_mp3)
            self.assertTrue(mp3_path.is_file(), f"Converted MP3 is missing: {mp3_path}")
            self.assertGreater(mp3_path.stat().st_size, 0, "Converted MP3 is empty")

            # discord.py's AudioSource.read() contract is PCM frames; FFmpegPCMAudio
            # performs the MP3-to-PCM conversion that VoiceClient.play() needs.
            probe = discord.FFmpegPCMAudio(
                str(mp3_path), executable=ffmpeg_path, options="-vn"
            )
            try:
                frames = [probe.read() for _ in range(10)]
            finally:
                probe.cleanup()
            self.assertTrue(
                frames
                and all(len(frame) == 3840 for frame in frames)
                and any(any(frame) for frame in frames),
                "FFmpeg did not produce non-silent 20 ms, 48 kHz stereo PCM frames for Discord",
            )

            intents = discord.Intents(guilds=True, voice_states=True)
            client = discord.Client(intents=intents)
            gateway_task = None
            voice_client = None
            try:
                await client.login(token)
                gateway_task = asyncio.create_task(client.connect())
                await asyncio.wait_for(client.wait_until_ready(), timeout=30)
                channel = await client.fetch_channel(channel_id)
                self.assertIsInstance(channel, discord.VoiceChannel)
                bot_member = await channel.guild.fetch_member(client.user.id)
                channel_permissions = channel.permissions_for(bot_member)
                self.assertTrue(channel_permissions.connect, "The bot lacks Connect permission")
                self.assertTrue(channel_permissions.speak, "The bot lacks Speak permission")

                await asyncio.to_thread(
                    input,
                    "Join the configured Discord voice channel, then press Enter to play the MP3...",
                )
                voice_client = await channel.connect(timeout=20.0, reconnect=True)
                playback_errors = []
                source = discord.FFmpegPCMAudio(
                    str(mp3_path), executable=ffmpeg_path, options="-vn"
                )
                voice_client.play(
                    discord.PCMVolumeTransformer(source, volume=1.0),
                    after=playback_errors.append,
                )

                deadline = asyncio.get_running_loop().time() + 5.0
                while not voice_client.is_playing() and asyncio.get_running_loop().time() < deadline:
                    await asyncio.sleep(0.1)
                self.assertTrue(voice_client.is_playing(), "Discord voice playback did not start")

                await asyncio.sleep(2.0)
                cached_guild = client.get_guild(channel.guild.id)
                current_bot_member = (
                    cached_guild.get_member(client.user.id) if cached_guild else None
                )
                bot_voice_state = current_bot_member.voice if current_bot_member else None
                logger_info = {
                    "voice_connected": voice_client.is_connected(),
                    "local_player_playing": voice_client.is_playing(),
                    "gateway_voice_channel_id": getattr(
                        getattr(bot_voice_state, "channel", None), "id", None
                    ),
                    "gateway_server_muted": getattr(bot_voice_state, "mute", None),
                    "gateway_server_deafened": getattr(bot_voice_state, "deaf", None),
                    "voice_gateway_heartbeat_ack_latency": voice_client.latency,
                    "average_heartbeat_ack_latency": voice_client.average_latency,
                    "audio_packet_receipt_ack_available": False,
                }
                print(f"Discord voice diagnostics: {logger_info}")

                heard_audio = await asyncio.to_thread(
                    input,
                    "Did you hear the bot play the MP3 in Discord? Enter y or n: ",
                )
                if heard_audio.strip().lower() != "y":
                    self.fail(
                        "No sound was confirmed. "
                        f"diagnostics={logger_info}, "
                        f"Speak permission={channel_permissions.speak}, "
                        f"playback_errors={playback_errors}"
                    )
            finally:
                if voice_client is not None:
                    if voice_client.is_playing() or voice_client.is_paused():
                        voice_client.stop()
                    if voice_client.is_connected():
                        await voice_client.disconnect(force=True)
                await client.close()
                if gateway_task is not None:
                    if not gateway_task.done():
                        gateway_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await gateway_task


if __name__ == "__main__":
    unittest.main()
