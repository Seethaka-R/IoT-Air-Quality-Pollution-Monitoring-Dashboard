"""
aqi_calculator.py
═════════════════════════════════════════════════════════════
AQI (Air Quality Index) Calculation Engine
Follows US EPA standard breakpoints for PM2.5, CO, NO2, and O3.
Also provides a simplified MQ135-based AQI estimate for IoT use.
═════════════════════════════════════════════════════════════
"""

from dataclasses import dataclass, field
from typing import Tuple


# ── AQI Category Definitions ─────────────────────────────────
AQI_CATEGORIES = [
    {"range": (0,   50),  "label": "Good",                           "color": "#00e400", "emoji": "🟢",
     "message": "Air quality is satisfactory. No health risk.",
     "advice": "Enjoy outdoor activities freely."},
    {"range": (51,  100), "label": "Moderate",                       "color": "#ffff00", "emoji": "🟡",
     "message": "Acceptable quality; sensitive individuals may experience minor issues.",
     "advice": "Unusually sensitive people should limit prolonged outdoor exertion."},
    {"range": (101, 150), "label": "Unhealthy for Sensitive Groups",  "color": "#ff7e00", "emoji": "🟠",
     "message": "Members of sensitive groups may experience health effects.",
     "advice": "Sensitive groups should limit outdoor exertion."},
    {"range": (151, 200), "label": "Unhealthy",                      "color": "#ff0000", "emoji": "🔴",
     "message": "Everyone may begin to experience health effects.",
     "advice": "Everyone should limit outdoor exertion."},
    {"range": (201, 300), "label": "Very Unhealthy",                  "color": "#8f3f97", "emoji": "🟣",
     "message": "Health warnings. Everyone may experience serious health effects.",
     "advice": "Avoid all outdoor activities."},
    {"range": (301, 500), "label": "Hazardous",                      "color": "#7e0023", "emoji": "⛔",
     "message": "Health alert: everyone may experience serious health effects.",
     "advice": "Stay indoors. Close windows. Use air purifier."},
]


@dataclass
class AQIResult:
    """Complete AQI calculation result."""
    raw_value:   float         # sensor raw value
    aqi:         float         # calculated AQI (0–500)
    category:    str           # EPA category label
    color:       str           # hex color for UI
    emoji:       str           # status emoji
    message:     str           # health message
    advice:      str           # action advice
    is_alert:    bool          # True if AQI > 100
    pollutants:  dict = field(default_factory=dict)


def get_category(aqi: float) -> dict:
    """Return the AQI category dict for a given AQI value."""
    for cat in AQI_CATEGORIES:
        lo, hi = cat["range"]
        if lo <= aqi <= hi:
            return cat
    # Clamp to hazardous if out of range
    return AQI_CATEGORIES[-1]


def calculate_aqi_from_sensor(raw_mq135: float, scale: int = 1024) -> AQIResult:
    """
    Convert a raw MQ135 analogue reading to an AQI value.

    Parameters
    ----------
    raw_mq135 : float
        Raw ADC reading (0–1023 for Arduino, 0–4095 for ESP32).
    scale : int
        ADC max value (1024 for 10-bit Arduino, 4096 for 12-bit ESP32).

    Returns
    -------
    AQIResult dataclass with full classification.
    """
    # Normalise to 0–500 AQI range
    aqi = (raw_mq135 / scale) * 500.0
    aqi = max(0.0, min(500.0, aqi))  # clamp

    cat = get_category(aqi)

    # Estimate rough pollutant breakdown (illustrative, not calibrated)
    pollutants = _estimate_pollutants(aqi)

    return AQIResult(
        raw_value  = raw_mq135,
        aqi        = round(aqi, 1),
        category   = cat["label"],
        color      = cat["color"],
        emoji      = cat["emoji"],
        message    = cat["message"],
        advice     = cat["advice"],
        is_alert   = aqi > 100,
        pollutants = pollutants,
    )


def calculate_aqi_from_pm25(pm25_ugm3: float) -> float:
    """
    EPA standard AQI calculation from PM2.5 concentration (µg/m³).
    Uses the 2024 EPA NowCast breakpoints.
    """
    # EPA PM2.5 breakpoints: (C_lo, C_hi, AQI_lo, AQI_hi)
    breakpoints = [
        (0.0,   9.0,    0,   50),
        (9.1,   35.4,  51,  100),
        (35.5,  55.4, 101,  150),
        (55.5, 125.4, 151,  200),
        (125.5, 225.4, 201, 300),
        (225.5, 325.4, 301, 400),
        (325.5, 500.4, 401, 500),
    ]
    for c_lo, c_hi, i_lo, i_hi in breakpoints:
        if c_lo <= pm25_ugm3 <= c_hi:
            aqi = ((i_hi - i_lo) / (c_hi - c_lo)) * (pm25_ugm3 - c_lo) + i_lo
            return round(aqi, 1)
    return 500.0  # beyond scale


def _estimate_pollutants(aqi: float) -> dict:
    """
    Rough proportional breakdown of pollutant concentrations
    from overall AQI. For display/demo purposes only.
    """
    factor = aqi / 500.0
    return {
        "CO_ppm":   round(factor * 35.0,  2),   # CO max ~35 ppm at AQI 500
        "NO2_ppb":  round(factor * 2049.0, 1),  # NO2 max ~2049 ppb
        "O3_ppb":   round(factor * 604.0,  1),  # O3 max ~604 ppb
        "PM25_ugm3": round(factor * 500.4, 1),  # PM2.5 max ~500 µg/m³
        "PM10_ugm3": round(factor * 604.0, 1),  # PM10
    }


def health_risk_score(aqi: float, temperature: float, humidity: float) -> float:
    """
    Compound health risk score (0–10) combining AQI with
    temperature and humidity stress factors.
    """
    aqi_score  = (aqi / 500.0) * 7.0          # 0–7 from AQI
    temp_score = max(0, (temperature - 35) / 10.0)   # extra stress above 35°C
    hum_score  = max(0, (humidity - 70) / 30.0)      # extra stress above 70%
    total = min(10.0, aqi_score + temp_score + hum_score)
    return round(total, 2)


if __name__ == "__main__":
    # Quick self-test
    test_cases = [200, 512, 800, 1000, 1023]
    print("AQI Calculator — Self Test (10-bit scale)")
    print("=" * 55)
    for raw in test_cases:
        r = calculate_aqi_from_sensor(raw, scale=1024)
        print(f"Raw={raw:4d} → AQI={r.aqi:6.1f} {r.emoji}  [{r.category}]")

    print("\nPM2.5 AQI Test")
    print("=" * 55)
    for pm in [5, 15, 40, 100, 200]:
        aqi = calculate_aqi_from_pm25(pm)
        cat = get_category(aqi)
        print(f"PM2.5={pm:5.1f} µg/m³ → AQI={aqi:6.1f} {cat['emoji']}  [{cat['label']}]")