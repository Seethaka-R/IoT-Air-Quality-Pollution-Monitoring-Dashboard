#!/usr/bin/env python3
"""
main.py — IoT Air Quality & Pollution Monitoring Dashboard
══════════════════════════════════════════════════════════════
Entry point. Runs the full simulation pipeline:

  1. Sensor simulation (virtual or hardware via serial)
  2. AQI calculation & classification
  3. Alert generation
  4. Data logging (CSV + JSON)
  5. Chart/report generation
  6. Optional: real-time Matplotlib dashboard

Usage
-----
  python main.py                          # auto-cycle demo (200 readings)
  python main.py --scenario clean         # specific scenario, 50 readings
  python main.py --scenario hazardous --count 30 --dashboard
  python main.py --generate-sample-data   # create sample CSV only
  python main.py --report-only            # generate report from existing CSV

Author : IoT Air Quality Project
License: MIT
══════════════════════════════════════════════════════════════
"""

import sys
import os
import argparse
import time
from pathlib import Path

# ── Add simulation package to path ──────────────────────────
sys.path.insert(0, str(Path(__file__).parent / "python_simulation"))

from simulator     import AirQualitySensor, AutoCycleSimulator, print_reading
from aqi_calculator import calculate_aqi_from_sensor
from alert_system  import AlertSystem, file_log_handler
from data_logger   import DataLogger, generate_sample_data


# ─────────────────────────────────────────────────────────────
BANNER = """
╔══════════════════════════════════════════════════════════╗
║     IoT Air Quality & Pollution Monitoring Dashboard     ║
║                   Python Simulation v1.0                 ║
╚══════════════════════════════════════════════════════════╝
"""

VALID_SCENARIOS = ["clean", "moderate", "smoke", "hazardous", "auto"]


# ─────────────────────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(
        description="IoT Air Quality Monitoring — Virtual Simulation",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    p.add_argument(
        "--scenario", default="auto",
        choices=VALID_SCENARIOS,
        help="Simulation scenario (default: auto)"
    )
    p.add_argument(
        "--count", type=int, default=200,
        help="Number of readings to generate (default: 200)"
    )
    p.add_argument(
        "--interval", type=float, default=0.1,
        help="Seconds between readings in auto mode (default: 0.1)"
    )
    p.add_argument(
        "--output-dir", default="data",
        help="Directory for logs and CSV (default: data/)"
    )
    p.add_argument(
        "--dashboard", action="store_true",
        help="Open live Matplotlib dashboard"
    )
    p.add_argument(
        "--generate-sample-data", action="store_true",
        help="Generate sample CSV and exit"
    )
    p.add_argument(
        "--report-only", action="store_true",
        help="Generate report from existing CSV"
    )
    p.add_argument(
        "--no-alerts", action="store_true",
        help="Suppress alert messages"
    )
    return p.parse_args()


# ─────────────────────────────────────────────────────────────
def run_simulation(args):
    """Core simulation loop."""
    print(BANNER)

    # ── Setup components ─────────────────────────────────────
    logger    = DataLogger(output_dir=args.output_dir)
    alert_sys = AlertSystem(cooldown=5, verbose=not args.no_alerts)

    # Log alerts to file
    alert_log_path = os.path.join(args.output_dir, "alerts.log")
    alert_sys.add_handler(file_log_handler(alert_log_path))

    print(f"\n[CONFIG] Scenario : {args.scenario.upper()}")
    print(f"[CONFIG] Readings : {args.count}")
    print(f"[CONFIG] Output   : {args.output_dir}/")
    print(f"\n{'─' * 58}\n")

    # ── Choose sensor source ─────────────────────────────────
    if args.scenario == "auto":
        print("[SIM] Running AUTO-CYCLE through all scenarios...\n")
        source = AutoCycleSimulator(
            readings_per_scenario=max(1, args.count // 4)
        ).run()
    else:
        print(f"[SIM] Running scenario: {args.scenario.upper()}\n")
        sensor = AirQualitySensor(scenario=args.scenario)
        source = (sensor.read() for _ in range(args.count))

    # ── Main loop ────────────────────────────────────────────
    start_time = time.time()
    count = 0

    for i, reading in enumerate(source):
        if count >= args.count:
            break

        # Print reading
        print_reading(reading, i)

        # Check alerts
        alert_sys.check(reading)

        # Log data
        logger.log(reading)

        count += 1
        time.sleep(args.interval)

    # ── Wrap-up ──────────────────────────────────────────────
    elapsed = time.time() - start_time
    print(f"\n[DONE] Processed {count} readings in {elapsed:.1f}s")

    # Flush JSON
    logger.flush()

    # Stats
    logger.print_stats()
    alert_sys.summary()

    # Generate charts
    try:
        from reports.report_generator import generate_all_reports
        generate_all_reports(args.output_dir)
    except Exception as e:
        print(f"[REPORT] Skipped chart generation: {e}")
        print("[REPORT] Install matplotlib: pip install matplotlib")

    print(f"\n📁 All output saved to: {os.path.abspath(args.output_dir)}/")
    print("✅ Simulation complete.\n")


# ─────────────────────────────────────────────────────────────
def main():
    args = parse_args()

    # Fast paths
    if args.generate_sample_data:
        generate_sample_data(
            output_path=os.path.join(args.output_dir, "sample_readings.csv"),
            n_readings=args.count,
        )
        return

    if args.report_only:
        try:
            from reports.report_generator import generate_all_reports
            generate_all_reports(args.output_dir)
        except Exception as e:
            print(f"[ERROR] Report generation failed: {e}")
        return

    run_simulation(args)


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()