import io
from pathlib import Path
import matplotlib
matplotlib.use("Agg")  # Use non-GUI backend
import matplotlib.pyplot as plt
import base64
from jinja2 import Template
try:
    from weasyprint import HTML
    HAVE_WEASY = True
except Exception:
    HAVE_WEASY = False


def _plot_aqi(times, aqis):
    plt.figure(figsize=(8,3))
    plt.plot(times, aqis, '-o', color='#ff7e00')
    plt.fill_between(times, aqis, color='#fde2b6', alpha=0.4)
    plt.xticks(rotation=45)
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('ascii')


def generate_pdf_report_html(json_data, to_pdf: bool=False):
    # Prepare data
    times = [r['timestamp'] for r in json_data]
    aqis  = [r.get('aqi', 0) for r in json_data]
    img_b64 = _plot_aqi(times[-30:], aqis[-30:]) if times else ''

    tpl = Template("""
    <html>
    <head><meta charset='utf-8'><title>Air Quality Report</title></head>
    <body>
      <h1>IoT Air Quality Report</h1>
      <p>Generated readings: {{count}}</p>
      {% if img %}
      <img src="data:image/png;base64,{{img}}" style="max-width:100%;height:auto;" />
      {% endif %}
      <h2>Recent Readings</h2>
      <table border="1" cellpadding="4" cellspacing="0">
        <tr><th>Time</th><th>AQI</th><th>Category</th><th>Temp</th><th>Hum</th></tr>
        {% for r in recent %}
        <tr>
          <td>{{r.timestamp}}</td>
          <td>{{r.aqi}}</td>
          <td>{{r.category}}</td>
          <td>{{r.temperature}}</td>
          <td>{{r.humidity}}</td>
        </tr>
        {% endfor %}
      </table>
    </body>
    </html>
    """)

    recent = json_data[-50:]
    html = tpl.render(count=len(json_data), img=img_b64, recent=recent)

    if to_pdf:
        if not HAVE_WEASY:
            raise RuntimeError('WeasyPrint not installed; install weasyprint to enable PDF generation')
        out = HTML(string=html).write_pdf()
        return out

    return html
