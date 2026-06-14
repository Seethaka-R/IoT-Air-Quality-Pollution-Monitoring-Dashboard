"""
data_logger.py
═════════════════════════════════════════════════════════════
Data Logging Engine
Writes sensor readings to CSV, JSON, and plain-text log files.
Includes automatic daily file rotation and stat summaries.
═════════════════════════════════════════════════════════════
"""

import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from simulator import SensorReading


# ── Column Schema ─────────────────────────────────────────────
CSV_COLUMNS = [
    "timestamp", "epoch", "scenario",
    "raw_mq135", "raw_mq2",
    "temperature", "humidity",
    "aqi", "category", "color",
    "gas_ppm", "smoke_ppm", "health_score",
    "is_alert",
    # pollutant breakdown
    "CO_ppm", "NO2_ppb", "O3_ppb", "PM25_ugm3", "PM10_ugm3",
]


class DataLogger:
    """
    Logs SensorReading objects to CSV, JSON, and a human-readable log.

    Parameters
    ----------
    output_dir : path to directory where log files will be stored
    prefix     : filename prefix (e.g., "air_quality")
    rotate_daily : if True, creates a new file each calendar day
    """

    def __init__(
        self,
        output_dir: str  = "data",
        prefix:     str  = "air_quality",
        rotate_daily: bool = False,
    ):
        self.output_dir   = Path(output_dir)
        self.prefix       = prefix
        self.rotate_daily = rotate_daily
        self._reading_count = 0

        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Open initial files
        self._csv_path  = self._get_path("csv")
        self._json_path = self._get_path("json")
        self._log_path  = self._get_path("log", suffix="_log")

        self._init_csv()
        self._json_data: List[dict] = []

        print(f"[LOGGER] Logging to:\n"
              f"         CSV  → {self._csv_path}\n"
              f"         JSON → {self._json_path}\n"
              f"         LOG  → {self._log_path}")

    # ── Public API ────────────────────────────────────────────

    def log(self, reading: SensorReading) -> None:
        """Write one SensorReading to all log files."""
        if self.rotate_daily:
            self._rotate_if_needed()

        row = self._to_dict(reading)
        self._write_csv_row(row)
        self._append_json(row)
        self._write_log_line(reading)
        self._reading_count += 1

    def flush(self) -> None:
        """Flush in-memory JSON to disk."""
        with open(self._json_path, "w", encoding="utf-8") as f:
            json.dump(self._json_data, f, indent=2)
        print(f"[LOGGER] JSON flushed ({len(self._json_data)} records) → {self._json_path}")

    def stats(self) -> dict:
        """Compute summary statistics from all logged readings."""
        if not self._json_data:
            return {}

        aqis  = [r["aqi"]         for r in self._json_data]
        temps = [r["temperature"]  for r in self._json_data]
        hums  = [r["humidity"]     for r in self._json_data]

        alerts = [r for r in self._json_data if r["is_alert"]]
        cats   = {}
        for r in self._json_data:
            cats[r["category"]] = cats.get(r["category"], 0) + 1

        return {
            "total_readings":  self._reading_count,
            "total_alerts":    len(alerts),
            "aqi": {
                "min":  round(min(aqis), 1),
                "max":  round(max(aqis), 1),
                "avg":  round(sum(aqis) / len(aqis), 1),
            },
            "temperature": {
                "min":  round(min(temps), 1),
                "max":  round(max(temps), 1),
                "avg":  round(sum(temps) / len(temps), 1),
            },
            "humidity": {
                "min":  round(min(hums), 1),
                "max":  round(max(hums), 1),
                "avg":  round(sum(hums) / len(hums), 1),
            },
            "category_counts": cats,
        }

    def print_stats(self) -> None:
        s = self.stats()
        if not s:
            print("[LOGGER] No data logged yet.")
            return

        print(f"\n{'═' * 55}")
        print(f"  SESSION STATISTICS")
        print(f"{'═' * 55}")
        print(f"  Total Readings : {s['total_readings']}")
        print(f"  Total Alerts   : {s['total_alerts']}")
        print(f"\n  AQI   → Min: {s['aqi']['min']:5.1f}  Max: {s['aqi']['max']:5.1f}  Avg: {s['aqi']['avg']:5.1f}")
        print(f"  Temp  → Min: {s['temperature']['min']:4.1f}°C Max: {s['temperature']['max']:4.1f}°C Avg: {s['temperature']['avg']:4.1f}°C")
        print(f"  Humid → Min: {s['humidity']['min']:4.1f}%  Max: {s['humidity']['max']:4.1f}%  Avg: {s['humidity']['avg']:4.1f}%")
        print(f"\n  Category Distribution:")
        for cat, cnt in sorted(s["category_counts"].items(), key=lambda x: -x[1]):
            pct = cnt / s["total_readings"] * 100
            bar = "█" * int(pct / 5)
            print(f"    {cat:<40s} {cnt:4d} ({pct:5.1f}%) {bar}")
        print(f"{'═' * 55}\n")

    # ── Private Helpers ──────────────────────────────────────

    def _get_path(self, ext: str, suffix: str = "") -> Path:
        date_str = datetime.now().strftime("%Y%m%d")
        filename = f"{self.prefix}{suffix}_{date_str}.{ext}"
        return self.output_dir / filename

    def _init_csv(self) -> None:
        """Write CSV header row if file is new."""
        if not self._csv_path.exists():
            with open(self._csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
                writer.writeheader()

    def _to_dict(self, r: SensorReading) -> dict:
        ar = r.aqi_result
        return {
            "timestamp":   r.timestamp,
            "epoch":       round(r.epoch, 2),
            "scenario":    r.scenario,
            "raw_mq135":   r.raw_mq135,
            "raw_mq2":     r.raw_mq2,
            "temperature": r.temperature,
            "humidity":    r.humidity,
            "aqi":         ar.aqi,
            "category":    ar.category,
            "color":       ar.color,
            "gas_ppm":     r.gas_ppm,
            "smoke_ppm":   r.smoke_ppm,
            "health_score": r.health_score,
            "is_alert":    ar.is_alert,
            **ar.pollutants,   # CO_ppm, NO2_ppb, O3_ppb, PM25_ugm3, PM10_ugm3
        }

    def _write_csv_row(self, row: dict) -> None:
        with open(self._csv_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            writer.writerow({k: row.get(k, "") for k in CSV_COLUMNS})

    def _append_json(self, row: dict) -> None:
        self._json_data.append(row)

    def _write_log_line(self, r: SensorReading) -> None:
        ar = r.aqi_result
        alert_flag = "⚠️ ALERT" if ar.is_alert else "✅ OK   "
        line = (
            f"[{r.timestamp}] {alert_flag} | "
            f"AQI={ar.aqi:5.1f} | {ar.category:<40s} | "
            f"T={r.temperature:4.1f}°C H={r.humidity:4.1f}% | "
            f"MQ135={r.raw_mq135:4d} MQ2={r.raw_mq2:4d}\n"
        )
        with open(self._log_path, "a", encoding="utf-8") as f:
            f.write(line)

    def _rotate_if_needed(self) -> None:
        new_csv = self._get_path("csv")
        if new_csv != self._csv_path:
            self.flush()
            self._csv_path  = new_csv
            self._json_path = self._get_path("json")
            self._log_path  = self._get_path("log", suffix="_log")
            self._json_data = []
            self._init_csv()
            print(f"[LOGGER] Daily rotation → {self._csv_path}")


# ── Sample CSV Generator ──────────────────────────────────────

def generate_sample_data(output_path: str = "data/sample_readings.csv",
                         n_readings: int = 200) -> None:
    """
    Generate a sample CSV file with realistic readings across all scenarios.
    Useful for testing the dashboard without running the simulator.
    """
    import sys
    sys.path.insert(0, ".")
    from simulator import AutoCycleSimulator

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    logger = DataLogger(output_dir=str(Path(output_path).parent),
                        prefix="sample_readings")

    sim = AutoCycleSimulator(readings_per_scenario=n_readings // 4)
    count = 0
    for reading in sim.run():
        logger.log(reading)
        count += 1
        if count >= n_readings:
            break

    logger.flush()
    logger.print_stats()
    print(f"[DATA] Generated {count} sample readings → {output_path}")


if __name__ == "__main__":
    generate_sample_data(n_readings=200)