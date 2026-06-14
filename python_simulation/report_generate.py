"""
report_generator.py
═════════════════════════════════════════════════════════════
Generate visual reports from logged CSV data.
Produces:
  - AQI timeline chart
  - Temperature & Humidity chart
  - Pollution category pie chart
  - Health score trend
  - Summary PDF report (optional, requires reportlab)
═════════════════════════════════════════════════════════════
"""

import csv
import os
from pathlib import Path
from datetime import datetime

try:
    import matplotlib
    matplotlib.use("Agg")   # non-interactive backend for server use
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.gridspec import GridSpec
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("[REPORT] matplotlib not found — install with: pip install matplotlib")


# ── AQI color bands ──────────────────────────────────────────
AQI_BANDS = [
    (0,   50,  "#00e400", "Good"),
    (50,  100, "#ffff00", "Moderate"),
    (100, 150, "#ff7e00", "Unhealthy/Sensitive"),
    (150, 200, "#ff0000", "Unhealthy"),
    (200, 300, "#8f3f97", "Very Unhealthy"),
    (300, 500, "#7e0023", "Hazardous"),
]


def load_csv(data_dir: str) -> list:
    """Load all CSV files from the data directory."""
    data_dir = Path(data_dir)
    rows = []
    for csv_file in sorted(data_dir.glob("*.csv")):
        with open(csv_file, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
    return rows


def _safe_float(val, default=0.0):
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def chart_aqi_timeline(rows: list, output_path: str) -> None:
    """Line chart of AQI over time with EPA colour bands."""
    if not HAS_MATPLOTLIB:
        return

    timestamps = list(range(len(rows)))
    aqis       = [_safe_float(r.get("aqi")) for r in rows]

    fig, ax = plt.subplots(figsize=(14, 5))
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")

    # Colour bands
    for lo, hi, colour, label in AQI_BANDS:
        ax.axhspan(lo, hi, alpha=0.15, color=colour)

    # AQI line
    ax.plot(timestamps, aqis, color="#58a6ff", linewidth=1.5,
            label="AQI", zorder=5)
    ax.fill_between(timestamps, aqis, alpha=0.2, color="#58a6ff")

    # Threshold lines
    ax.axhline(100, color="#ffff00", linestyle="--", linewidth=0.8, alpha=0.7)
    ax.axhline(150, color="#ff7e00", linestyle="--", linewidth=0.8, alpha=0.7)
    ax.axhline(200, color="#ff0000", linestyle="--", linewidth=0.8, alpha=0.7)

    ax.set_title("Air Quality Index (AQI) — Timeline", color="white",
                 fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Reading #", color="#8b949e", fontsize=10)
    ax.set_ylabel("AQI Value", color="#8b949e", fontsize=10)
    ax.tick_params(colors="#8b949e")
    for spine in ax.spines.values():
        spine.set_edgecolor("#30363d")
    ax.set_ylim(0, 500)

    legend_patches = [mpatches.Patch(color=c, label=l, alpha=0.7)
                      for _, _, c, l in AQI_BANDS]
    ax.legend(handles=legend_patches, loc="upper right",
              facecolor="#161b22", edgecolor="#30363d",
              labelcolor="white", fontsize=8)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight",
                facecolor="#0d1117")
    plt.close()
    print(f"[CHART] AQI timeline → {output_path}")


def chart_temp_humidity(rows: list, output_path: str) -> None:
    """Dual-axis chart of temperature and humidity."""
    if not HAS_MATPLOTLIB:
        return

    xs   = list(range(len(rows)))
    temp = [_safe_float(r.get("temperature")) for r in rows]
    hum  = [_safe_float(r.get("humidity"))    for r in rows]

    fig, ax1 = plt.subplots(figsize=(14, 4))
    fig.patch.set_facecolor("#0d1117")
    ax1.set_facecolor("#0d1117")

    ax1.plot(xs, temp, color="#ff7b54", linewidth=1.5, label="Temperature (°C)")
    ax1.set_ylabel("Temperature (°C)", color="#ff7b54", fontsize=10)
    ax1.tick_params(axis="y", colors="#ff7b54")
    ax1.tick_params(axis="x", colors="#8b949e")
    for spine in ax1.spines.values():
        spine.set_edgecolor("#30363d")

    ax2 = ax1.twinx()
    ax2.plot(xs, hum, color="#79c0ff", linewidth=1.5,
             linestyle="--", label="Humidity (%)")
    ax2.set_ylabel("Humidity (%)", color="#79c0ff", fontsize=10)
    ax2.tick_params(axis="y", colors="#79c0ff")

    ax1.set_title("Temperature & Humidity — Timeline",
                  color="white", fontsize=14, fontweight="bold", pad=12)
    ax1.set_xlabel("Reading #", color="#8b949e", fontsize=10)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2,
               facecolor="#161b22", edgecolor="#30363d", labelcolor="white")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight",
                facecolor="#0d1117")
    plt.close()
    print(f"[CHART] Temp/Humidity → {output_path}")


def chart_category_pie(rows: list, output_path: str) -> None:
    """Pie chart of pollution category distribution."""
    if not HAS_MATPLOTLIB:
        return

    counts = {}
    color_map = {
        "Good":                              "#00e400",
        "Moderate":                          "#ffff00",
        "Unhealthy for Sensitive Groups":    "#ff7e00",
        "Unhealthy":                         "#ff0000",
        "Very Unhealthy":                    "#8f3f97",
        "Hazardous":                         "#7e0023",
    }

    for r in rows:
        cat = r.get("category", "Unknown")
        counts[cat] = counts.get(cat, 0) + 1

    labels = list(counts.keys())
    values = list(counts.values())
    colors = [color_map.get(l, "#888888") for l in labels]

    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")

    wedges, texts, autotexts = ax.pie(
        values, labels=None, colors=colors, autopct="%1.1f%%",
        startangle=140, pctdistance=0.8,
        wedgeprops={"edgecolor": "#0d1117", "linewidth": 2}
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(9)

    ax.legend(wedges, labels, title="Category",
              facecolor="#161b22", edgecolor="#30363d",
              labelcolor="white", title_fontproperties={"weight": "bold"},
              loc="center left", bbox_to_anchor=(1, 0, 0.5, 1))
    ax.set_title("Pollution Category Distribution",
                 color="white", fontsize=14, fontweight="bold")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight",
                facecolor="#0d1117")
    plt.close()
    print(f"[CHART] Category pie → {output_path}")


def chart_health_score(rows: list, output_path: str) -> None:
    """Area chart of compound health risk score."""
    if not HAS_MATPLOTLIB:
        return

    xs     = list(range(len(rows)))
    scores = [_safe_float(r.get("health_score")) for r in rows]

    fig, ax = plt.subplots(figsize=(14, 4))
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")

    ax.plot(xs, scores, color="#f85149", linewidth=1.5)
    ax.fill_between(xs, scores, alpha=0.3, color="#f85149")

    ax.axhline(3, color="#ffff00", linestyle="--", linewidth=0.8,
               alpha=0.7, label="Moderate risk (3)")
    ax.axhline(6, color="#ff7e00", linestyle="--", linewidth=0.8,
               alpha=0.7, label="High risk (6)")
    ax.axhline(8, color="#ff0000", linestyle="--", linewidth=0.8,
               alpha=0.7, label="Critical risk (8)")

    ax.set_ylim(0, 10)
    ax.set_title("Compound Health Risk Score (0–10)",
                 color="white", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Reading #", color="#8b949e", fontsize=10)
    ax.set_ylabel("Health Score", color="#8b949e", fontsize=10)
    ax.tick_params(colors="#8b949e")
    for spine in ax.spines.values():
        spine.set_edgecolor("#30363d")

    ax.legend(facecolor="#161b22", edgecolor="#30363d",
              labelcolor="white", fontsize=8)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight",
                facecolor="#0d1117")
    plt.close()
    print(f"[CHART] Health score → {output_path}")


def generate_text_report(rows: list, output_path: str) -> None:
    """Generate a plain-text session report."""
    if not rows:
        print("[REPORT] No data to report.")
        return

    aqis  = [_safe_float(r.get("aqi"))         for r in rows]
    temps = [_safe_float(r.get("temperature"))  for r in rows]
    hums  = [_safe_float(r.get("humidity"))     for r in rows]
    alerts = sum(1 for r in rows if r.get("is_alert", "False") == "True")

    cats = {}
    for r in rows:
        c = r.get("category", "?")
        cats[c] = cats.get(c, 0) + 1

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("=" * 65 + "\n")
        f.write("   IoT AIR QUALITY MONITORING — SESSION REPORT\n")
        f.write(f"   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 65 + "\n\n")

        f.write(f"  Total Readings : {len(rows)}\n")
        f.write(f"  Alert Events   : {alerts}\n")
        f.write(f"  Time Start     : {rows[0].get('timestamp', 'N/A')}\n")
        f.write(f"  Time End       : {rows[-1].get('timestamp', 'N/A')}\n\n")

        f.write("AQI Statistics\n")
        f.write("-" * 40 + "\n")
        f.write(f"  Min : {min(aqis):.1f}\n")
        f.write(f"  Max : {max(aqis):.1f}\n")
        f.write(f"  Avg : {sum(aqis)/len(aqis):.1f}\n\n")

        f.write("Temperature Statistics\n")
        f.write("-" * 40 + "\n")
        f.write(f"  Min : {min(temps):.1f}°C\n")
        f.write(f"  Max : {max(temps):.1f}°C\n")
        f.write(f"  Avg : {sum(temps)/len(temps):.1f}°C\n\n")

        f.write("Humidity Statistics\n")
        f.write("-" * 40 + "\n")
        f.write(f"  Min : {min(hums):.1f}%\n")
        f.write(f"  Max : {max(hums):.1f}%\n")
        f.write(f"  Avg : {sum(hums)/len(hums):.1f}%\n\n")

        f.write("Category Distribution\n")
        f.write("-" * 40 + "\n")
        for cat, cnt in sorted(cats.items(), key=lambda x: -x[1]):
            pct = cnt / len(rows) * 100
            f.write(f"  {cat:<42s}: {cnt:4d} ({pct:.1f}%)\n")

        f.write("\n" + "=" * 65 + "\n")
        f.write("  [END OF REPORT]\n")
        f.write("=" * 65 + "\n")

    print(f"[REPORT] Text report → {output_path}")


def generate_all_reports(data_dir: str = "data") -> None:
    """Loads CSV data and generates all charts + text report."""
    rows = load_csv(data_dir)
    if not rows:
        print(f"[REPORT] No CSV files found in {data_dir}/")
        return

    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[REPORT] Generating reports from {len(rows)} readings...\n")

    chart_aqi_timeline (rows, str(output_dir / "chart_aqi_timeline.png"))
    chart_temp_humidity(rows, str(output_dir / "chart_temp_humidity.png"))
    chart_category_pie (rows, str(output_dir / "chart_category_pie.png"))
    chart_health_score (rows, str(output_dir / "chart_health_score.png"))
    generate_text_report(rows, str(output_dir / "session_report.txt"))

    print(f"\n✅ All reports saved to {output_dir.resolve()}/\n")


if __name__ == "__main__":
    import sys
    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    generate_all_reports(data_dir)