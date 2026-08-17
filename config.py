import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# ADMIN_IDS can be comma-separated string e.g. "12345678,87654321"
admin_ids_raw = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in admin_ids_raw.split(",") if x.strip().isdigit()]

DB_PATH = os.getenv("DB_PATH", "fastfood.db")
BOT_USERNAME = os.getenv("BOT_USERNAME", "sinovzakaz_bot")
WEB_PORT = int(os.getenv("WEB_PORT", "8080"))
