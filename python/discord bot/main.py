import asyncio
import logging
from bot import MyBot
import config as con


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s : %(levelname)s: %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("discord_log.txt", mode="w", encoding="utf-8"),
        ],
    )
    mainlogger = logging.getLogger('main')
    if not con.DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing from .env")

    async with MyBot() as bot:
        await bot.start(con.DISCORD_TOKEN)
if __name__ == "__main__":
    asyncio.run(main())