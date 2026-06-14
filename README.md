# IoT Air Quality and Pollution Monitoring Dashboard

## Project Report

### 1. Abstract

This project is an IoT-based air quality and pollution monitoring system that simulates, records, analyzes, and visualizes environmental sensor readings. It models an air quality device using virtual MQ135, MQ2, and DHT-style temperature/humidity readings, calculates AQI values, raises pollution alerts, stores readings in CSV/JSON/log formats, generates charts and reports, and displays the latest readings through a Flask web dashboard.

The system is useful for demonstrating how an embedded air quality monitoring device can collect sensor data, classify pollution levels, and present meaningful information to users through a software dashboard.

### 2. Problem Statement

Air pollution affects health, comfort, and safety in homes, classrooms, factories, and urban environments. Manual monitoring is slow and does not provide continuous visibility. A low-cost IoT monitoring system can help collect real-time air quality data, detect unhealthy conditions, and present alerts and reports for quick decision-making.

### 3. Objectives

- Simulate air quality readings for clean, moderate, smoke/gas leak, and hazardous scenarios.
- Calculate Air Quality Index values from sensor readings.
- Classify air quality into health categories such as Good, Moderate, Unhealthy, and Hazardous.
- Generate alerts when pollution crosses configured thresholds.
- Store readings in CSV, JSON, and plain text log files.
- Generate visual reports including AQI trends, temperature/humidity trends, category distribution, and health score trends.
- Provide a Flask dashboard for viewing recent readings and downloading reports.

### 4. Scope of the Project

The current project focuses on software simulation and dashboard reporting. The Arduino folder is included for hardware integration, but the provided `arduino_code/air_quality_monitor.ino` file is currently empty and should be completed before uploading to a physical board. The simulation layer allows the full pipeline to be tested without physical sensors.

### 5. System Components

#### Hardware Concept

- MQ135 gas sensor for air quality estimation.
- MQ2 gas/smoke sensor for smoke and combustible gas estimation.
- DHT11/DHT22-style sensor for temperature and humidity.
- Arduino or ESP32 board for sensor interfacing.
- Computer/server for data storage, dashboard, and report generation.

#### Software Components

- Python for simulation, AQI calculation, alert handling, and data logging.
- Flask for the web dashboard.
- Chart.js for browser-based AQI chart display.
- Matplotlib for report chart generation.
- Jinja2 for HTML report templates.
- WeasyPrint for optional PDF report export.

### 6. Project Structure

```text
IoT-Air-Quality-Pollution-Monitoring-Dashboard/
|-- arduino_code/
|   `-- air_quality_monitor.ino
|-- dashboard/
|   |-- app.py
|   |-- static/
|   |   `-- style.css
|   `-- templates/
|       |-- index.html
|       `-- report.html
|-- data/
|   |-- sample_readings_20260613.csv
|   |-- sample_readings_20260613.json
|   `-- sample_readings_log_20260613.log
|-- python_simulation/
|   |-- main.py
|   |-- simulator.py
|   |-- aqi_calculator.py
|   |-- alert_system.py
|   |-- data_logger.py
|   `-- report_generate.py
|-- reports/
|   |-- report_generator.py
|   `-- __init__.py
|-- outputs/
|-- requirements.txt
`-- README.md
```

### 7. Methodology

The project follows a complete monitoring pipeline:

1. Sensor readings are produced by the virtual simulator.
2. Raw MQ135 readings are converted into AQI values.
3. AQI values are mapped to health categories.
4. Temperature and humidity are combined with AQI to estimate a health risk score.
5. Alerts are generated if readings cross threshold levels.
6. Readings are saved to CSV, JSON, and log files.
7. Reports and charts are generated from stored readings.
8. The Flask dashboard reads the latest JSON file and displays the data in a web interface.

### 8. AQI Calculation

The simplified MQ135 AQI conversion is:

```text
AQI = (raw_mq135 / ADC_scale) * 500
```

For Arduino-style 10-bit analog readings, `ADC_scale` is `1024`. The calculated AQI is clamped between `0` and `500`.

AQI categories used by the system:

| AQI Range | Category |
|---|---|
| 0-50 | Good |
| 51-100 | Moderate |
| 101-150 | Unhealthy for Sensitive Groups |
| 151-200 | Unhealthy |
| 201-300 | Very Unhealthy |
| 301-500 | Hazardous |

### 9. Simulation Scenarios

The simulator supports these scenarios:

| Scenario | Description |
|---|---|
| `clean` | Normal air quality with low MQ135 and MQ2 values. |
| `moderate` | Moderate pollution, such as traffic or cooking fumes. |
| `smoke` | Smoke or gas leak condition with high MQ2 readings. |
| `hazardous` | Severe pollution, industrial event, or wildfire-like condition. |
| `auto` | Automatically cycles through multiple scenarios. |

### 10. Installation

Install Python 3 and then install the project dependencies:

```powershell
pip install -r requirements.txt
```

If PDF generation fails, make sure WeasyPrint is installed correctly on your system. The dashboard and HTML reports still work without PDF export.

### 11. How to Run the Simulation

Run the default auto-cycle simulation:

```powershell
python python_simulation\main.py
```

Run a specific pollution scenario:

```powershell
python python_simulation\main.py --scenario smoke --count 50
```

Generate sample data only:

```powershell
python python_simulation\main.py --generate-sample-data --count 200
```

Generate reports from existing CSV data:

```powershell
python python_simulation\main.py --report-only
```

The generated data is stored in the `data/` directory.

### 12. How to Run the Web Dashboard

Start the Flask dashboard:

```powershell
python dashboard\app.py
```

Open the dashboard in a browser:

```text
http://localhost:5000
```

Dashboard routes:

| Route | Purpose |
|---|---|
| `/` | Shows recent AQI readings and chart. |
| `/api/readings` | Returns readings as JSON. |
| `/report` | Shows an HTML report preview. |
| `/report/pdf` | Downloads a PDF report when PDF generation is available. |

### 13. Data Logging

The `DataLogger` module writes each reading to:

- CSV file for tabular analysis.
- JSON file for dashboard consumption.
- Plain text log file for human-readable records.

Important fields include:

- `timestamp`
- `scenario`
- `raw_mq135`
- `raw_mq2`
- `temperature`
- `humidity`
- `aqi`
- `category`
- `gas_ppm`
- `smoke_ppm`
- `health_score`
- `is_alert`
- estimated pollutants such as `CO_ppm`, `NO2_ppb`, `O3_ppb`, `PM25_ugm3`, and `PM10_ugm3`

### 14. Alert System

The alert system checks every reading and raises alerts based on AQI thresholds:

| Alert Level | Trigger |
|---|---|
| Info | AQI greater than 50 |
| Warning | AQI greater than 100 |
| Danger | AQI greater than 150 |
| Critical | AQI greater than 200 |

The alert module also supports cooldown logic to prevent repeated alerts of the same level within a short time. Alerts can be printed to the console, written to a file, or extended through custom handlers such as webhooks.

### 15. Report Generation

The project can generate the following report outputs in the `outputs/` directory:

- `chart_aqi_timeline.png`
- `chart_temp_humidity.png`
- `chart_category_pie.png`
- `chart_health_score.png`
- `session_report.txt`
- Optional timestamped PDF reports from the dashboard.

The text report includes total readings, alert count, start/end time, AQI statistics, temperature statistics, humidity statistics, and category distribution.

### 16. Expected Output

After running the simulation, the user should get:

- Live console readings with AQI category and health advice.
- Logged data files in `data/`.
- Report charts and summary file in `outputs/`.
- A dashboard showing the latest readings and AQI trend.
- A report preview and optional PDF download from the Flask app.

### 17. Applications

- Indoor air quality monitoring for homes and classrooms.
- Pollution awareness demonstration project.
- IoT dashboard learning project.
- Prototype for smart city pollution monitoring.
- Safety monitoring for smoke or gas leak conditions.

### 18. Limitations

- The current system mainly uses simulated data.
- MQ sensor readings are converted with a simplified AQI formula and are not laboratory calibrated.
- The Arduino sketch is currently a placeholder and must be implemented for real hardware.
- PDF generation depends on WeasyPrint being installed and configured correctly.
- The dashboard reads the latest JSON file instead of using a real-time database or message broker.

### 19. Future Enhancements

- Complete Arduino/ESP32 sensor firmware.
- Add serial communication between hardware and Python.
- Store readings in SQLite, PostgreSQL, Firebase, or InfluxDB.
- Add login/authentication for dashboard access.
- Add real-time WebSocket updates.
- Send alerts through email, SMS, Telegram, or WhatsApp.
- Add calibration support for real MQ135 and MQ2 sensors.
- Deploy the dashboard to a local server or cloud platform.

### 20. Conclusion

This project demonstrates an end-to-end IoT air quality monitoring workflow. It starts from sensor-style data generation, processes the readings into AQI and health-risk values, logs the results, raises alerts, generates reports, and finally displays the information through a web dashboard. Even without physical hardware, the simulation provides a complete foundation for understanding and building a real air pollution monitoring system.

