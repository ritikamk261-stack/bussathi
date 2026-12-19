"""Generate clearly synthetic, reproducible arrival-delay examples for model experiments."""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)
out = Path(__file__).parent / "synthetic_delays.csv"
with out.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["route_id", "stop_sequence", "hour", "weekday", "rain", "delay_minutes", "data_kind"])
    start = datetime(2025, 1, 1)
    for i in range(6000):
        moment = start + timedelta(minutes=15 * i)
        peak = int(moment.hour in (8, 9, 17, 18, 19))
        rain = random.random() < 0.16
        delay = max(0, round(random.gauss(peak * 4 + rain * 3, 2)))
        writer.writerow([random.randint(1, 8), random.randint(1, 10), moment.hour, moment.weekday(), int(rain), delay, "synthetic"])
print(f"Wrote {out} (synthetic data only)")
