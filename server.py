#!/usr/bin/env python3
"""Zero-dependency Farmer Foresight, MacDonald's Almanac & Agronomy Web Server."""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib.parse import parse_qs, urlparse

from crop_weather_foresight import Invention
from macdonald_almanac import FullMacDonaldAlmanac
from caribbean_agronomy_db import CROP_CATALOG, get_complete_crop_dossier

ENGINE = Invention()

HTML_UI = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Crop Weather Foresight & MacDonald's Almanac</title>
  <style>
    body { margin: 0; font-family: system-ui, sans-serif; background: #0b1320; color: #f1f5f9; }
    header { padding: 14px 18px; background: #132238; border-bottom: 1px solid #243b55; }
    h1 { margin: 0; font-size: 1.1rem; color: #4ade80; }
    .sub { font-size: 0.8rem; color: #94a3b8; margin-top: 2px; }
    .wrap { max-width: 960px; margin: 0 auto; padding: 14px; display: grid; gap: 14px; }
    .card { background: #132238; border: 1px solid #243b55; border-radius: 10px; padding: 14px; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    label { display: block; font-size: 0.78rem; color: #94a3b8; margin-bottom: 4px; }
    select, input, button { width: 100%; box-sizing: border-box; padding: 9px; border-radius: 6px; border: 1px solid #334e68; background: #0b1320; color: #f8fafc; }
    button { background: #16a34a; border: none; font-weight: 600; cursor: pointer; margin-top: 10px; }
    button:hover { background: #15803d; }
    pre { background: #070d17; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 0.78rem; color: #7dd3fc; }
  </style>
</head>
<body>
  <header>
    <h1>Crop Weather Foresight + MacDonald's Caribbean Almanac</h1>
    <div class="sub">Evapotranspiration (ET0), Fungal Blight Risk, Lunar Zodiac Windows & Chemical/Biocontrol PHI Protocols</div>
  </header>
  <div class="wrap">
    <div class="card">
      <div class="row">
        <div>
          <label>Select Caribbean Crop (24 Staples)</label>
          <select id="crop"></select>
        </div>
        <div>
          <label>Date</label>
          <input id="date" type="date" />
        </div>
      </div>
      <button onclick="loadDossier()">Generate Almanac + Microclimate & Treatment Plan</button>
    </div>
    <div class="card">
      <pre id="out">Loading almanac & crop dossier...</pre>
    </div>
  </div>
  <script>
    document.getElementById('date').value = new Date().toISOString().slice(0, 10);
    fetch('/api/crops').then(r => r.json()).then(d => {
      const sel = document.getElementById('crop');
      d.crops.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c.replaceAll('_', ' ').toUpperCase();
        sel.appendChild(opt);
      });
      loadDossier();
    });
    async function loadDossier() {
      const crop = document.getElementById('crop').value || 'cocoa';
      const date = document.getElementById('date').value;
      const res = await fetch(`/api/dossier?crop=${encodeURIComponent(crop)}&date=${encodeURIComponent(date)}`);
      const data = await res.json();
      document.getElementById('out').textContent = JSON.stringify(data, null, 2);
    }
  </script>
</body>
</html>
"""

class ForesightHandler(BaseHTTPRequestHandler):
    def _json(self, code: int, payload: dict):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/api/crops":
            self._json(200, {"crops": sorted(CROP_CATALOG.keys())})
        elif parsed.path == "/api/almanac":
            d = qs.get("date", [datetime.now().strftime("%Y-%m-%d")])[0]
            self._json(200, FullMacDonaldAlmanac.get_full_daily_almanac(d))
        elif parsed.path == "/api/dossier":
            crop = qs.get("crop", ["cocoa"])[0]
            d = qs.get("date", [datetime.now().strftime("%Y-%m-%d")])[0]
            dossier = get_complete_crop_dossier(crop, d)
            ENGINE.engine.get_or_create_plot(f"PLOT-{crop.upper()}", crop).crop = crop
            forecast = ENGINE.generate_microclimate_forecast(f"PLOT-{crop.upper()}", d)
            self._json(200, {"dossier": dossier, "microclimate": forecast.get("result")})
        else:
            body = HTML_UI.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()
    srv = HTTPServer(("127.0.0.1", args.port), ForesightHandler)
    print(f"Crop Weather Foresight + MacDonald's Almanac running at http://127.0.0.1:{args.port}")
    srv.serve_forever()
