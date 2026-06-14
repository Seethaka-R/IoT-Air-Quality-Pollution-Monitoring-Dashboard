"""
alert_system.py
═════════════════════════════════════════════════════════════
Alert Generation & Notification Engine

Features:
  - Console alert with severity formatting
  - Alert history log
  - De-duplication (no repeat alerts within cool-down)
  - Escalation: warn → danger → critical
  - Hook-based architecture (add email/SMS/webhook easily)
═════════════════════════════════════════════════════════════
"""

import time
from datetime import datetime
from typing import Callable, List, Optional
from dataclasses import dataclass, field


# ── Alert Levels ─────────────────────────────────────────────
ALERT_LEVELS = {
    "info":     {"color": "\033[94m",  "prefix": "ℹ️  INFO",     "beep": False},
    "warning":  {"color": "\033[93m",  "prefix": "⚠️  WARNING",  "beep": False},
    "danger":   {"color": "\033[91m",  "prefix": "🔴 DANGER",    "beep": True},
    "critical": {"color": "\033[1;91m","prefix": "☠️  CRITICAL", "beep": True},
}
RESET = "\033[0m"

# Alert thresholds (AQI values)
THRESHOLDS = {
    "info":     50,    # Good → Moderate transition
    "warning":  100,   # Moderate → Sensitive
    "danger":   150,   # Sensitive → Unhealthy
    "critical": 200,   # Unhealthy → Very Unhealthy / Hazardous
}

COOLDOWN_SECONDS = 30   # min seconds between same-level alerts


@dataclass
class Alert:
    """Represents a single alert event."""
    timestamp:  str
    epoch:      float
    level:      str
    aqi:        float
    category:   str
    temperature: float
    humidity:   float
    message:    str
    scenario:   str


class AlertSystem:
    """
    Manages alert generation, de-duplication, and dispatch.

    Usage
    -----
    >>> alerts = AlertSystem()
    >>> alerts.add_handler(lambda a: send_email(a))   # plug in your own handler
    >>> alerts.check(reading)
    """

    def __init__(self, cooldown: int = COOLDOWN_SECONDS, verbose: bool = True):
        self.cooldown      = cooldown
        self.verbose       = verbose
        self._history: List[Alert] = []
        self._last_fired:  dict    = {}   # level → epoch of last alert
        self._handlers:    List[Callable] = []

    # ── Public API ───────────────────────────────────────────

    def add_handler(self, fn: Callable[[Alert], None]):
        """Register a callback invoked every time an alert fires."""
        self._handlers.append(fn)

    def check(self, reading) -> Optional[Alert]:
        """
        Evaluate a SensorReading and fire an alert if thresholds are crossed.
        Returns the Alert object if one was generated, else None.
        """
        aqi = reading.aqi_result.aqi
        level = self._determine_level(aqi)

        if level is None:
            if self.verbose:
                self._print_ok(reading)
            return None

        # De-duplicate: skip if same level fired recently
        if self._is_cooled_down(level):
            alert = self._build_alert(level, reading)
            self._fire(alert)
            return alert

        return None

    def get_history(self) -> List[Alert]:
        return list(self._history)

    def summary(self):
        """Print a summary of all alerts raised so far."""
        if not self._history:
            print("\n[ALERTS] No alerts have fired.")
            return

        print(f"\n{'═' * 60}")
        print(f"  ALERT SUMMARY — {len(self._history)} events")
        print(f"{'═' * 60}")
        levels = {}
        for a in self._history:
            levels[a.level] = levels.get(a.level, 0) + 1

        for level, count in sorted(levels.items(), key=lambda x: list(THRESHOLDS).index(x[0])):
            cfg = ALERT_LEVELS[level]
            print(f"  {cfg['prefix']}: {count} events")

        print(f"\n  First alert : {self._history[0].timestamp}")
        print(f"  Last  alert : {self._history[-1].timestamp}")
        max_aqi = max(a.aqi for a in self._history)
        print(f"  Peak AQI    : {max_aqi:.1f}")
        print(f"{'═' * 60}\n")

    # ── Private Methods ──────────────────────────────────────

    def _determine_level(self, aqi: float) -> Optional[str]:
        """Map AQI to an alert level, or None if below info threshold."""
        if   aqi > THRESHOLDS["critical"]: return "critical"
        elif aqi > THRESHOLDS["danger"]:   return "danger"
        elif aqi > THRESHOLDS["warning"]:  return "warning"
        elif aqi > THRESHOLDS["info"]:     return "info"
        return None

    def _is_cooled_down(self, level: str) -> bool:
        """Return True if enough time has passed since this level last fired."""
        last = self._last_fired.get(level, 0)
        return (time.time() - last) >= self.cooldown

    def _build_alert(self, level: str, reading) -> Alert:
        aqi    = reading.aqi_result.aqi
        cat    = reading.aqi_result.category
        advice = reading.aqi_result.advice

        messages = {
            "info":     f"Air quality shifting — AQI {aqi:.0f}. {advice}",
            "warning":  f"Elevated pollution — AQI {aqi:.0f}. Sensitive groups take precaution. {advice}",
            "danger":   f"DANGEROUS air quality — AQI {aqi:.0f}. {advice}",
            "critical": f"CRITICAL ALERT — AQI {aqi:.0f}. {advice}",
        }

        return Alert(
            timestamp   = datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            epoch       = time.time(),
            level       = level,
            aqi         = aqi,
            category    = cat,
            temperature = reading.temperature,
            humidity    = reading.humidity,
            message     = messages[level],
            scenario    = reading.scenario,
        )

    def _fire(self, alert: Alert):
        """Record alert, print it, and dispatch to all handlers."""
        self._history.append(alert)
        self._last_fired[alert.level] = alert.epoch

        if self.verbose:
            self._print_alert(alert)

        for fn in self._handlers:
            try:
                fn(alert)
            except Exception as e:
                print(f"[ALERT] Handler error: {e}")

    def _print_alert(self, alert: Alert):
        cfg   = ALERT_LEVELS[alert.level]
        color = cfg["color"]
        pad   = "  " * list(ALERT_LEVELS).index(alert.level)

        print(f"\n{color}{'▓' * 60}")
        print(f"  {cfg['prefix']} — {alert.timestamp}")
        print(f"  AQI       : {alert.aqi:.1f}  [{alert.category}]")
        print(f"  Temp      : {alert.temperature}°C  Humidity: {alert.humidity}%")
        print(f"  Message   : {alert.message}")
        print(f"{'▓' * 60}{RESET}\n")

    def _print_ok(self, reading):
        aqi = reading.aqi_result.aqi
        print(f"  ✅ AQI={aqi:.1f} — {reading.aqi_result.category} — No alert.")


# ── Built-in Handlers (plug-and-play) ────────────────────────

def file_log_handler(log_path: str) -> Callable:
    """Returns a handler that appends alerts to a text file."""
    def handler(alert: Alert):
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(
                f"[{alert.timestamp}] [{alert.level.upper():8s}] "
                f"AQI={alert.aqi:.1f} | {alert.category} | "
                f"Temp={alert.temperature}°C | Hum={alert.humidity}% | "
                f"{alert.message}\n"
            )
    return handler


def webhook_handler(url: str) -> Callable:
    """
    Returns a handler that posts alert JSON to a webhook (e.g., Slack, Discord).
    Requires `requests` to be installed.
    """
    def handler(alert: Alert):
        try:
            import requests
            payload = {
                "text": (
                    f"*{ALERT_LEVELS[alert.level]['prefix']}* "
                    f"AQI={alert.aqi:.0f} [{alert.category}]\n"
                    f"{alert.message}"
                )
            }
            resp = requests.post(url, json=payload, timeout=5)
            if resp.status_code != 200:
                print(f"[WEBHOOK] Failed: {resp.status_code}")
        except ImportError:
            print("[WEBHOOK] `requests` not installed — skipping webhook.")
        except Exception as e:
            print(f"[WEBHOOK] Error: {e}")
    return handler


if __name__ == "__main__":
    # Self-test
    import sys
    sys.path.insert(0, ".")
    from simulator import AirQualitySensor

    print("Alert System — Self Test")
    print("=" * 55)

    alert_sys = AlertSystem(cooldown=0)   # no cooldown for demo
    alert_sys.add_handler(file_log_handler("/tmp/alert_test.log"))

    scenarios = ["clean", "moderate", "smoke", "hazardous"]
    for sc in scenarios:
        sensor  = AirQualitySensor(scenario=sc)
        reading = sensor.read()
        print(f"\nScenario: {sc} — AQI={reading.aqi_result.aqi:.1f}")
        alert_sys.check(reading)

    alert_sys.summary()
    print("✅ Alert system test complete. Check /tmp/alert_test.log")