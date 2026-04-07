from dotenv import load_dotenv
import os

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ALLOWED_USER_ID    = int(os.getenv("ALLOWED_USER_ID", "0"))
CLAUDE_CLI_PATH    = os.getenv("CLAUDE_CLI_PATH", "claude")
CLAUDE_TIMEOUT     = int(os.getenv("CLAUDE_TIMEOUT", "120"))
MAX_HISTORY        = int(os.getenv("MAX_HISTORY", "20"))

def validate():
    errors = []
    if not TELEGRAM_BOT_TOKEN:
        errors.append("TELEGRAM_BOT_TOKEN fehlt in .env")
    if not ALLOWED_USER_ID:
        errors.append("ALLOWED_USER_ID fehlt in .env")
    if errors:
        for e in errors:
            print(f"[CONFIG ERROR] {e}")
        raise SystemExit(1)
