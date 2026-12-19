import asyncio
import logging
import sys
from pathlib import Path

import discord
from discord.ext import commands
import config

botlogger = logging.getLogger("bot")


class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        setattr(intents, "message_content", True)
        super().__init__(intents=intents, command_prefix=commands.when_mentioned)

    async def run_command_unittests(self, reason: str = ""):
        """Run the Discord command unittest suite from the bot directory."""
        bot_dir = Path(__file__).resolve().parent
        test_file = bot_dir / "test_discord_commands.py"

        command = [sys.executable, "-m", "unittest", "test_discord_commands.py"]
        botlogger.warning("Running command unittests: %s", reason or "command validation")

        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(bot_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            output = (stdout + stderr).decode("utf-8", errors="replace").strip()
            if output:
                botlogger.info("Command unittest output:\n%s", output)

            if process.returncode == 0:
                botlogger.info("Command unittests passed")
                return True

            botlogger.error("Command unittests failed with exit code %d", process.returncode)
            return False
        except Exception:
            botlogger.exception("Could not run command unittests")
            return False

    async def setup_hook(self):
        await self.load_extension("cogs.normal_user")
        if config.SERVER_ID:
            guild = discord.Object(id=config.SERVER_ID)
            synced = await self.tree.sync(guild=guild)
            botlogger.info("Synced %d application commands to guild %d", len(synced), config.SERVER_ID)

        synced = await self.tree.sync()
        botlogger.info("Synced %d application commands globally", len(synced))

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")
