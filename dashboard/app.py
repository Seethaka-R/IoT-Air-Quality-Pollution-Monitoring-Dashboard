from flask import Flask, render_template, jsonify, send_file, request
from pathlib import Path
import sys
import json

# Ensure project root is on sys.path so `reports` package is importable
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reports.report_generator import generate_pdf_report_html
from datetime import datetime

app = Flask(__name__, static_folder='static', template_folder='templates')


def get_latest_json(data_dir='data'):
    p = Path(data_dir)
    if not p.exists():
        return None
    files = sorted(p.glob('*.json'))
    if not files:
        return None
    return files[-1]


@app.route('/')
def index():
    js = get_latest_json()
    data = {}
    if js:
        with open(js, 'r', encoding='utf-8') as f:
            data = json.load(f)
    return render_template('index.html', readings=data[::-1])


@app.route('/api/readings')
def api_readings():
    js = get_latest_json()
    if not js:
        return jsonify([])
    with open(js, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return jsonify(data)


@app.route('/report')
def report():
    js = get_latest_json()
    if not js:
        return "No data available", 404
    with open(js, 'r', encoding='utf-8') as f:
        data = json.load(f)
    html = generate_pdf_report_html(data)
    return render_template('report.html', report_html=html)


@app.route('/report/pdf')
def report_pdf():
    js = get_latest_json()
    if not js:
        return "No data available", 404
    with open(js, 'r', encoding='utf-8') as f:
        data = json.load(f)
    pdf_path = Path('outputs')
    pdf_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    out_file = pdf_path / f'report_{timestamp}.pdf'
    # generate and return file
    try:
        pdf_bytes = generate_pdf_report_html(data, to_pdf=True)
    except Exception as e:
        return f"PDF generation unavailable: {e}", 500
    with open(out_file, 'wb') as f:
        f.write(pdf_bytes)
    return send_file(str(out_file), as_attachment=True)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
