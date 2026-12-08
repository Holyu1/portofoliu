import os
from dotenv import load_dotenv
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
PREFIX = os.getenv("PREFIX","!");
OWNER_ID = int(os.getenv("OWNER_ID","0"))
SERVER_ID = int(os.getenv("SERVER_ID","0"))