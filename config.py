"""
Config - saari settings environment variables se aati hain.
Railway pe deploy karte waqt ye sab "Variables" tab me daalni hain.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Bot ka token @BotFather se milega
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Admin(s) ki Telegram user id (comma separated agar multiple admin ho)
# Apni user id nikalne ke liye @userinfobot ko telegram pe message karo
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]

# Payment details
UPI_ID = os.getenv("UPI_ID", "yourupi@bank")
UPI_NAME = os.getenv("UPI_NAME", "Your Store Name")

# Support / branding
STORE_NAME = os.getenv("STORE_NAME", "UC & Diamond Store")
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "your_support_username")
CHANNEL_LINK = os.getenv("CHANNEL_LINK", "")  # optional, e.g. https://t.me/yourchannel

# Database file (SQLite). Railway ka filesystem ephemeral hota hai,
# isliye redeploy pe data reset ho sakta hai. README me detail hai.
DB_PATH = os.getenv("DB_PATH", "bot.db")
