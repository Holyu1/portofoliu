import os
from dotenv import load_dotenv
load_dotenv(override=True)
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID","0"))