"""Opt-in, isolated live test for downloaded YouTube MP3 playback through pygame.

Run interactively from the bot directory with YOUTUBE_AUDIO_TEST_URL set and
YOUTUBE_AUDIO_TEST_INTERACTIVE=1. The test is skipped during normal unittest runs
and never connects to Discord voice.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any, cast

import pygame
import yt_dlp

from cogs.normal_user import ytdl_format_options


class AudioPlayer:
    """Small pygame player following the standalone AudioPlayer example."""

    def __init__(self, file_path: str):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
        self.file_path = file_path
        self.is_paused = False
        self._volume = 0.7
        pygame.mixer.music.load(self.file_path)
        pygame.mixer.music.set_volume(self._volume)

    def play(self):
        self.is_paused = False
        pygame.mixer.music.play()

    def is_playing(self) -> bool:
        return pygame.mixer.music.get_busy() and not self.is_paused

    def cleanup(self):
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        pygame.mixer.quit()


class YouTubeAudioOutputTest(unittest.TestCase):
    @unittest.skipUnless(
        os.getenv("YOUTUBE_AUDIO_TEST_URL") and os.getenv("YOUTUBE_AUDIO_TEST_INTERACTIVE") == "1",
        "Set YOUTUBE_AUDIO_TEST_URL and YOUTUBE_AUDIO_TEST_INTERACTIVE=1 to run this live audio test",
    )
    def test_downloaded_mp3_plays_through_pygame_output(self):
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
