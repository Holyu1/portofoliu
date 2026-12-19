import asyncio
import unittest
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock

import config
from bot import MyBot


class DummyResponse:
    def __init__(self):
        self.send_message = AsyncMock()


class DummyInteraction:
    def __init__(self):
        self.response = DummyResponse()
        self.user = SimpleNamespace(mention="<@123>", voice=None)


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

                await self.bot.setup_hook()

                self.bot.load_extension.assert_awaited_once_with("cogs.normal_user")
                self.assertEqual(self.bot.tree.sync.await_count, 2)

                guild_call = self.bot.tree.sync.await_args_list[0]
                global_call = self.bot.tree.sync.await_args_list[1]
                self.assertEqual(guild_call.kwargs["guild"].id, 1513127626229678090)
                self.assertEqual(global_call.kwargs, {})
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


if __name__ == "__main__":
    unittest.main()
