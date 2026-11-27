import os
import sqlite3
import traceback
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler

from config import Cfg
from data.fetcher import fetch_mtf
from strategy.signals import build_context, generate_signal
from strategy.mtf import alignment as _align
from ml.model import train_predict
from notifications.telegram_bot import send, format_signal

os.makedirs("state", exist_ok=True)
conn = sqlite3.connect(Cfg.DB_PATH, check_same_thread=False)
conn.execute("""CREATE TABLE IF NOT EXISTS signals(
    ts TEXT, symbol TEXT, side TEXT, entry REAL, sl REAL, tp REAL, rr REAL, prob REAL)""")
conn.commit()

_last_signal = {}

# --- Tiny web server to keep Render awake ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b"ICT Bot is alive and scanning!")

def run_health_check():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    server.serve_forever()
# --------------------------------------------

def scan():
    # ... (your existing scan function code remains the same) ...
    for sym in Cfg.SYMBOLS:
        sym = sym.strip()
        try:
            mtf = fetch_mtf(sym)
            h1 = mtf["H1"]
            if len(h1) < 200:
                print(f"[{sym}] insufficient 1H bars: {len(h1)}")
                continue

            ctx = build_context(h1)
            p_long, p_short, metrics = train_predict(h1, mtf=mtf)
            sig = generate_signal(ctx, p_long, p_short, symbol=sym, mtf=mtf)
            a = _align(mtf)

            print(f"[{datetime.utcnow():%H:%M}] {sym}: "
                  f"W={a['weekly_bias']} D={a['daily_bias']} H4={a['h4_bias']} "
                  f"PD={a['pd_zone']}({a['pd_position']}) "
                  f"L={'Y' if a['long_allowed'] else 'n'} "
                  f"S={'Y' if a['short_allowed'] else 'n'} "
                  f"pL={p_long:.2f} pS={p_short:.2f} "
                  f"-> {'SIGNAL' if sig else '-'}")

            if not sig:
                continue
            if _last_signal.get(sym) == sig["side"]:
                continue
            _last_signal[sym] = sig["side"]

            send(format_signal(sym, sig, metrics))
            conn.execute("INSERT INTO signals VALUES(?,?,?,?,?,?,?,?)",
                (datetime.utcnow().isoformat(), sym, sig["side"],
                 sig["entry"], sig["sl"], sig["tp"], sig["rr"], sig["prob"]))
            conn.commit()
        except Exception:
            traceback.print_exc()

if __name__ == "__main__":
    # 1. Start the web server in a background thread
    threading.Thread(target=run_health_check, daemon=True).start()
    
    # 2. Send the startup message
    send("🤖 ICT bot online.")
    
    # 3. Start the scanning loop in ANOTHER background thread
    threading.Thread(target=scan, daemon=True).start()

    # 4. Keep the main thread alive with the scheduler
    sched = BlockingScheduler(timezone="UTC")
    sched.add_job(scan, "interval", minutes=5)
    sched.start()