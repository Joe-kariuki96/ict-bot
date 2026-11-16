import asyncio
from telegram import Bot
from config import Cfg


def send(msg: str):
    async def _send():
        b = Bot(token=Cfg.TELEGRAM_BOT_TOKEN)
        await b.send_message(chat_id=Cfg.TELEGRAM_CHAT_ID,
                             text=msg, parse_mode="Markdown")
    try:
        asyncio.run(_send())
    except Exception as e:
        print("Telegram error:", e)


def format_signal(sym, sig, metrics):
    emoji = "🟢" if sig["side"] == "LONG" else "🔴"
    return (
        f"{emoji} *{sig['side']} {sym}*\n"
        f"Entry: `{sig['entry']:.4f}`\n"
        f"SL: `{sig['sl']:.4f}`\n"
        f"TP: `{sig['tp']:.4f}`\n"
        f"RR: `{sig['rr']}` | ML prob: `{sig['prob']}`\n"
        f"_Model OOS precision: {metrics.get('oos_precision_avg','?')}_\n"
        f"Confluence: {sig['confluence']}"
    )