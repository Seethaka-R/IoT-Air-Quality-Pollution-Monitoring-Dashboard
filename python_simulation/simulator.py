"""
simulator.py
═════════════════════════════════════════════════════════════
Virtual IoT Sensor Simulator
Generates realistic air quality, temperature, and humidity
readings without physical hardware.

Simulation Scenarios:
  1. Normal / Clean Air
  2. Moderate Pollution (traffic, cooking)
  3. Smoke / Gas Leak
  4. Hazardous (industrial event, wildfire)
  5. Full Cycle (auto-cycles through all scenarios)
═════════════════════════════════════════════════════════════
"""

import random
import math
import time
from dataclasses import dataclass
from typing import Generator
from datetime import datetime

from aqi_calculator import calculate_aqi_from_sensor, AQIResult, health_risk_score


# ── Sensor Reading Dataclass ──────────────────────────────────
@dataclass
class SensorReading:
    timestamp:    str
    epoch:        float
    raw_mq135:    int
    raw_mq2:      int
    temperature:  float
    humidity:     float
    aqi_result:   AQIResult
    gas_ppm:      float
    smoke_ppm:    float
    health_score: float
    scenario:     str


# ── Scenario Profiles ────────────────────────────────────────
SCENARIOS = {
    "clean": {
        "label":      "🟢 Clean Air",
        "mq135_base": 100,
        "mq135_noise": 30,
        "mq2_base":   80,
        "mq2_noise":  20,
        "temp_base":  24.0,
        "temp_noise": 2.0,
        "hum_base":   55.0,
        "hum_noise":  5.0,
    },
    "moderate": {
        "label":      "🟡 Moderate Pollution",
        "mq135_base": 380,
        "mq135_noise": 60,
        "mq2_base":   200,
        "mq2_noise":  40,
        "temp_base":  28.0,
        "temp_noise": 2.5,
        "hum_base":   65.0,
        "hum_noise":  8.0,
    },
    "smoke": {
        "label":      "🟠 Smoke / Gas Leak",
        "mq135_base": 650,
        "mq135_noise": 80,
        "mq2_base":   700,
        "mq2_noise":  100,
        "temp_base":  35.0,
        "temp_noise": 3.0,
        "hum_base":   75.0,
        "hum_noise":  10.0,
    },
    "hazardous": {
        "label":      "⛔ Hazardous / Industrial",
        "mq135_base": 900,
        "mq135_noise": 60,
        "mq2_base":   950,
        "mq2_noise":  50,
        "temp_base":  42.0,
        "temp_noise": 2.0,
        "hum_base":   85.0,
        "hum_noise":  5.0,
    },
}


class AirQualitySensor:
    """
    Virtual MQ135 + MQ2 + DHT11 sensor array.
    Simulates time-correlated, noisy sensor readings with drift.
    """

    def __init__(self, scenario: str = "clean", adc_scale: int = 1024):
        """
        Parameters
        ----------
        scenario  : one of 'clean', 'moderate', 'smoke', 'hazardous'
        adc_scale : 1024 for 10-bit (Arduino), 4096 for 12-bit (ESP32)
        """
        if scenario not in SCENARIOS:
            raise ValueError(f"Unknown scenario: {scenario}. Choose from {list(SCENARIOS.keys())}")

        self.scenario   = scenario
        self.adc_scale  = adc_scale
        self._profile   = SCENARIOS[scenario]
        self._t         = 0.0          # internal time for drift modelling
        self._drift     = 0.0          # slow sensor drift
        self._spike_counter = 0        # occasional spike events

    def _noisy(self, base: float, noise: float) -> float:
        """Gaussian noise around a base value."""
        return base + random.gauss(0, noise)

    def _drift_factor(self) -> float:
        """Slow sinusoidal drift simulating environmental changes."""
        self._t += 0.05
        return math.sin(self._t * 0.3) * 15.0  # ±15 ADC counts drift

    def _occasional_spike(self, base: float) -> float:
        """1-in-20 chance of a brief pollution spike."""
        self._spike_counter += 1
        if self._spike_counter % 20 == 0:
            return base + random.uniform(50, 150)
        return 0.0

    def read(self) -> SensorReading:
        """Generate one complete sensor reading."""
        p = self._profile
        drift = self._drift_factor()

        # MQ135 — air quality gas sensor
        raw_mq135 = int(
            self._noisy(p["mq135_base"], p["mq135_noise"])
            + drift
            + self._occasional_spike(p["mq135_base"])
        )
        raw_mq135 = max(0, min(self.adc_scale - 1, raw_mq135))

        # MQ2 — smoke / combustible gas
        raw_mq2 = int(
            self._noisy(p["mq2_base"], p["mq2_noise"])
            + drift * 0.7
        )
        raw_mq2 = max(0, min(self.adc_scale - 1, raw_mq2))

        # DHT11 — temperature and humidity
        temperature = round(self._noisy(p["temp_base"], p["temp_noise"]), 1)
        humidity    = round(self._noisy(p["hum_base"],  p["hum_noise"]),  1)
        humidity    = max(0.0, min(100.0, humidity))  # clamp 0–100

        # AQI calculation
        aqi_result = calculate_aqi_from_sensor(raw_mq135, scale=self.adc_scale)

        # Gas ppm (rough conversion from MQ2)
        gas_ppm   = round((raw_mq2 / self.adc_scale) * 1000.0, 2)
        smoke_ppm = round((raw_mq2 / self.adc_scale) * 500.0,  2)

        # Compound health score
        h_score = health_risk_score(aqi_result.aqi, temperature, humidity)

        now = datetime.now()
        return SensorReading(
            timestamp    = now.strftime("%Y-%m-%d %H:%M:%S"),
            epoch        = now.timestamp(),
            raw_mq135    = raw_mq135,
            raw_mq2      = raw_mq2,
            temperature  = temperature,
            humidity     = humidity,
            aqi_result   = aqi_result,
            gas_ppm      = gas_ppm,
            smoke_ppm    = smoke_ppm,
            health_score = h_score,
            scenario     = p["label"],
        )

    def stream(self, interval_sec: float = 2.0, count: int = None) -> Generator[SensorReading, None, None]:
        """
        Continuously generate sensor readings.

        Parameters
        ----------
        interval_sec : seconds between readings
        count        : number of readings (None = infinite)
        """
        n = 0
        while count is None or n < count:
            yield self.read()
            n += 1
            time.sleep(interval_sec)

    def change_scenario(self, new_scenario: str):
        """Hot-swap the simulation scenario."""
        if new_scenario not in SCENARIOS:
            raise ValueError(f"Unknown scenario: {new_scenario}")
        self.scenario = new_scenario
        self._profile = SCENARIOS[new_scenario]
        print(f"\n[SIM] ⚡ Scenario changed → {SCENARIOS[new_scenario]['label']}\n")


class AutoCycleSimulator:
    """
    Cycles through all scenarios automatically to demonstrate
    the full range of the monitoring system.
    """
    CYCLE = ["clean", "moderate", "smoke", "hazardous", "moderate", "clean"]

    def __init__(self, readings_per_scenario: int = 10, adc_scale: int = 1024):
        self.readings_per = readings_per_scenario
        self.adc_scale    = adc_scale

    def run(self) -> Generator[SensorReading, None, None]:
        """Yield readings across all scenarios in sequence."""
        for scenario in self.CYCLE:
            sensor = AirQualitySensor(scenario=scenario, adc_scale=self.adc_scale)
            print(f"\n{'═' * 50}")
            print(f"  SCENARIO: {SCENARIOS[scenario]['label']}")
            print(f"{'═' * 50}")
            for _ in range(self.readings_per):
                yield sensor.read()


# ── Pretty Printer ────────────────────────────────────────────
def print_reading(r: SensorReading, idx: int = 0):
    """Format and print a sensor reading to stdout."""
    ar = r.aqi_result
    print(f"\n┌── Reading #{idx + 1:04d}  [{r.timestamp}] ─────────────────────────")
    print(f"│  Scenario    : {r.scenario}")
    print(f"│  Temperature : {r.temperature:5.1f} °C")
    print(f"│  Humidity    : {r.humidity:5.1f} %")
    print(f"│  MQ135 Raw   : {r.raw_mq135:5d}")
    print(f"│  MQ2  Raw    : {r.raw_mq2:5d}")
    print(f"│  AQI         : {ar.aqi:5.1f}  {ar.emoji}  {ar.category}")
    print(f"│  Gas ppm     : {r.gas_ppm:5.1f}")
    print(f"│  Smoke ppm   : {r.smoke_ppm:5.1f}")
    print(f"│  Health Score: {r.health_score:4.1f}/10")
    if ar.is_alert:
        print(f"│  ⚠️  ALERT: {ar.advice}")
    print(f"└─────────────────────────────────────────────────────")


if __name__ == "__main__":
    print("IoT Air Quality Simulator — Quick Demo")
    print("=" * 55)
    print("Running auto-cycle (5 readings per scenario)...\n")

    sim = AutoCycleSimulator(readings_per_scenario=5)
    for i, reading in enumerate(sim.run()):
        print_reading(reading, i)
        time.sleep(0.3)   # fast demo — no real delay

    print("\n✅ Simulation complete.")