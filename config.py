import os
from dotenv import load_dotenv
load_dotenv()

class Cfg:
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")
    SYMBOLS    = [s.strip() for s in os.getenv("SYMBOLS", "XAUUSD,US30").split(",")]
    TIMEFRAME  = os.getenv("TIMEFRAME", "1h")
    LOOKBACK   = os.getenv("LOOKBACK", "730d")
    MIN_PROB   = 0.60
    RR_MIN     = 1.8
    USE_KILLZONES = True
    DB_PATH    = "state/signals.db"