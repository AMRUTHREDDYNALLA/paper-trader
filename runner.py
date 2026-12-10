"""Run one simulated market cycle only during NSE/BSE regular market hours."""
import os
from datetime import time as clock_time
from zoneinfo import ZoneInfo
from datetime import datetime

os.environ.setdefault("RUN_WORKER", "false")
from app import process_cycle

if __name__ == "__main__":
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    if now.weekday() < 5 and clock_time(9, 15) <= now.time().replace(tzinfo=None) <= clock_time(15, 30):
        process_cycle()
    else:
        print(f"Outside regular Indian market hours; skipping cycle at {now.isoformat()}.")
