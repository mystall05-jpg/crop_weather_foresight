#!/usr/bin/env python3
"""Installable Android PWA & Farmer Foresight + MacDonald's Almanac Server."""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib.parse import parse_qs, urlparse

from crop_weather_foresight import Invention
from macdonald_almanac import FullMacDonaldAlmanac
from caribbean_agronomy_db import CROP_CATALOG, get_complete_crop_dossier

ENGINE = Invention()

MANIFEST_JSON = {
    "name": "Crop Foresight & MacDonald's Almanac",
    "short_name": "CropAlmanac",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#090d16",
    "theme_color": "#10b981",
    "icons": [
        {
            "src": "data:image/svg+xml,%3Csvg xmlns='http://w3.org' viewBox='0 0 128 128'%3E%3Crect width='128' height='128' rx='28' fill='%2310b981'/%3E%3Ctext x='64' y='84' font-size='68' text-anchor='middle'%3E%F0%9F%8C%B1%3C/text%3E%3C/svg%3E",
            "sizes": "128x128",
            "type": "image/svg+xml"
        }
    ]
}

SW_JS = """
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(clients.claim()));
self.addEventListener('fetch', e => {
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
"""

HTML_UI = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no" />
  <meta name="theme-color" content="#090d16" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <link rel="manifest" href="/manifest.json" />
  <title>CropAlmanac</title>
  <style>
    :root {
      --bg: #090d16; --card: #111827; --card2: #1f2937; --border: #283548;
      --text: #f8fafc; --muted: #94a3b8; --green: #10b981; --amber: #f59e0b; --red: #ef4444; --blue: #38bdf8;
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); padding-bottom: 76px; }
    .app-bar { position: sticky; top: 0; z-index: 20; background: rgba(9,13,22,0.92); backdrop-filter: blur(10px); padding: 14px 16px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; }
    .app-title { font-size: 1.05rem; font-weight: 700; display: flex; align-items: center; gap: 8px; }
    .pill { font-size: 0.72rem; padding: 3px 9px; border-radius: 999px; background: rgba(16,185,129,0.16); color: var(--green); font-weight: 600; }
    .container { max-width: 540px; margin: 0 auto; padding: 14px; display: flex; flex-direction: column; gap: 12px; }
    .controls { display: grid; grid-template-columns: 1.2fr 1fr; gap: 10px; background: var(--card); padding: 12px; border-radius: 14px; border: 1px solid var(--border); }
    label { display: block; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); margin-bottom: 4px; }
    select, input { width: 100%; padding: 10px; border-radius: 10px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 0.92rem; font-weight: 600; }
    .verdict-banner { padding: 14px 16px; border-radius: 14px; display: flex; justify-content: space-between; align-items: center; font-weight: 700; }
    .verdict-go { background: linear-gradient(135deg, rgba(16,185,129,0.22), rgba(5,150,105,0.12)); border: 1px solid rgba(16,185,129,0.45); color: #6ee7b7; }
    .verdict-wait { background: linear-gradient(135deg, rgba(245,158,11,0.22), rgba(217,119,6,0.12)); border: 1px solid rgba(245,158,11,0.45); color: #fcd34d; }
    .verdict-hold { background: linear-gradient(135deg, rgba(239,68,68,0.22), rgba(185,28,28,0.12)); border: 1px solid rgba(239,68,68,0.45); color: #fca5a5; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 15px; }
    .card-title { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin: 0 0 10px 0; font-weight: 700; }
    .moon-hero { display: flex; align-items: center; gap: 14px; }
    .moon-icon { font-size: 2.6rem; line-height: 1; }
    .moon-phase { font-size: 1.15rem; font-weight: 700; }
    .moon-sub { font-size: 0.82rem; color: var(--muted); margin-top: 2px; }
    .tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
    .tag { font-size: 0.74rem; padding: 4px 10px; border-radius: 999px; background: var(--card2); border: 1px solid var(--border); color: #e2e8f0; }
    .tag-good { background: rgba(16,185,129,0.15); border-color: rgba(16,185,129,0.4); color: #6ee7b7; }
    .kpi-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .kpi { background: var(--card2); border-radius: 12px; padding: 10px; text-align: center; }
    .kpi-val { font-size: 1.15rem; font-weight: 800; color: var(--blue); }
    .kpi-lbl { font-size: 0.7rem; color: var(--muted); margin-top: 2px; }
    .tx-item { background: var(--card2); border-radius: 12px; padding: 12px; margin-top: 8px; border-left: 3px solid var(--amber); }
    .tx-head { display: flex; justify-content: space-between; align-items: center; font-weight: 700; font-size: 0.92rem; }
    .phi-badge { font-size: 0.72rem; background: rgba(239,68,68,0.2); color: #fca5a5; padding: 2px 8px; border-radius: 999px; }
    .tx-row { font-size: 0.82rem; margin-top: 6px; line-height: 1.4; color: #cbd5e1; }
    .tx-row b { color: #f8fafc; }
    .note-box { margin-top: 10px; padding: 10px 12px; border-radius: 10px; background: rgba(56,189,248,0.08); border: 1px solid rgba(56,189,248,0.25); font-size: 0.83rem; line-height: 1.45; color: #bae6fd; }
    .tab-bar { position: fixed; bottom: 0; left: 0; right: 0; background: #0d1322; border-top: 1px solid var(--border); display: grid; grid-template-columns: repeat(3, 1fr); padding: 8px 0; z-index: 30; }
    .tab-btn { background: none; border: none; color: var(--muted); font-size: 0.74rem; font-weight: 600; display: flex; flex-direction: column; align-items: center; gap: 3px; cursor: pointer; }
    .tab-btn.active { color: var(--green); }
    .tab-ico { font-size: 1.2rem; }
    .hidden { display: none; }
  </style>
</head>
<body>
  <div class="app-bar">
    <div class="app-title">🌱 CropAlmanac <span style="font-weight:400;color:var(--muted);font-size:0.85rem;">T&amp;T</span></div>
    <span class="pill" id="season-pill">MacDonald's Edition</span>
  </div>

  <div class="container">
    <div class="controls">
      <div>
        <label>Crop (24 Staples)</label>
        <select id="crop" onchange="loadDossier()"></select>
      </div>
      <div>
        <label>Field Date</label>
        <input id="date" type="date" onchange="loadDossier()" />
      </div>
    </div>

    <div id="verdict-box" class="verdict-banner verdict-go">
      <span id="verdict-text">LOADING...</span>
      <span id="harvest-days" style="font-size:0.8rem;">-- days</span>
    </div>

    <!-- TAB 1: ALMANAC -->
    <div id="tab-almanac" class="tab-panel">
      <div class="card">
        <div class="card-title">MacDonald's Lunar &amp; Zodiac Window</div>
        <div class="moon-hero">
          <div class="moon-icon" id="moon-ico">🌔</div>
          <div>
            <div class="moon-phase" id="moon-phase">--</div>
            <div class="moon-sub" id="moon-meta">--</div>
          </div>
        </div>
        <div class="tags" id="moon-tags"></div>
        <div class="note-box" id="almanac-note">--</div>
      </div>

      <div class="card" style="margin-top:12px;">
        <div class="card-title">Best Days Matrix Today</div>
        <div class="tags" id="best-days"></div>
      </div>
    </div>

    <!-- TAB 2: MICROCLIMATE -->
    <div id="tab-climate" class="tab-panel hidden">
      <div class="card">
        <div class="card-title">Field Water Balance &amp; Heat Units</div>
        <div class="kpi-grid">
          <div class="kpi"><div class="kpi-val" id="kpi-et0">--</div><div class="kpi-lbl">ET₀ (mm/d)</div></div>
          <div class="kpi"><div class="kpi-val" id="kpi-soil">--</div><div class="kpi-lbl">Soil (mm)</div></div>
          <div class="kpi"><div class="kpi-val" id="kpi-gdd">--</div><div class="kpi-lbl">GDD Added</div></div>
        </div>
        <div class="kpi-grid" style="margin-top:8px;">
          <div class="kpi"><div class="kpi-val" id="kpi-etc">--</div><div class="kpi-lbl">Crop ETc</div></div>
          <div class="kpi"><div class="kpi-val" id="kpi-wet">--</div><div class="kpi-lbl">Leaf Wet (h)</div></div>
          <div class="kpi"><div class="kpi-val" id="kpi-blight" style="color:var(--amber);">--</div><div class="kpi-lbl">Blight Risk</div></div>
        </div>
        <div class="note-box" id="seasonal-note">--</div>
      </div>
    </div>

    <!-- TAB 3: TREATMENTS & PHI -->
    <div id="tab-treatments" class="tab-panel hidden">
      <div class="card">
        <div class="card-title">Pest, Fungal &amp; PHI Spray Protocols</div>
        <div id="tx-list"></div>
      </div>
    </div>
  </div>

  <nav class="tab-bar">
    <button class="tab-btn active" onclick="switchTab('almanac', this)"><span class="tab-ico">🌙</span>Almanac</button>
    <button class="tab-btn" onclick="switchTab('climate', this)"><span class="tab-ico">🌦️</span>Climate</button>
    <button class="tab-btn" onclick="switchTab('treatments', this)"><span class="tab-ico">🧪</span>Treatments</button>
  </nav>

  <script>
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(()=>{});
    document.getElementById('date').value = new Date().toISOString().slice(0, 10);

    const MOON_ICONS = {
      "New Moon": "🌑", "Waxing Crescent": "🌒", "First Quarter": "🌓", "Waxing Gibbous": "🌔",
      "Full Moon": "🌕", "Waning Gibbous": "🌖", "Last Quarter": "🌗", "Waning Crescent": "🌘"
    };

    function switchTab(name, btn) {
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('tab-' + name).classList.remove('hidden');
      btn.classList.add('active');
    }

    fetch('/api/crops').then(r => r.json()).then(d => {
      const sel = document.getElementById('crop');
      d.crops.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c.replaceAll('_', ' ').toUpperCase();
        sel.appendChild(opt);
      });
      sel.value = 'banana';
      loadDossier();
    });

    async function loadDossier() {
      const crop = document.getElementById('crop').value || 'banana';
      const date = document.getElementById('date').value;
      const res = await fetch(`/api/dossier?crop=${encodeURIComponent(crop)}&date=${encodeURIComponent(date)}`);
      const { dossier, microclimate } = await res.json();
      const alm = dossier.almanac_alignment;
      const agro = dossier.agronomics;

      document.getElementById('season-pill').textContent = alm.seasonal_advisory.season.split('(')[0].trim();
      document.getElementById('harvest-days').textContent = `${agro.days_to_harvest}d maturity`;

      const vbox = document.getElementById('verdict-box');
      vbox.className = 'verdict-banner ' + (alm.verdict.includes('IDEAL') ? 'verdict-go' : (alm.verdict.includes('FAVORABLE') ? 'verdict-wait' : 'verdict-hold'));
      document.getElementById('verdict-text').textContent = alm.verdict.replaceAll('_', ' ');

      document.getElementById('moon-ico').textContent = MOON_ICONS[alm.phase] || "🌔";
      document.getElementById('moon-phase').textContent = `${alm.phase} • ${alm.zodiac_sign}`;
      document.getElementById('moon-meta').textContent = `Quarter ${alm.quarter} • ${alm.fertility_class}`;

      document.getElementById('moon-tags').innerHTML = `
        <span class="tag ${alm.lunar_phase_match ? 'tag-good' : ''}">Phase: ${agro.lunar_phase.toUpperCase()} ${alm.lunar_phase_match ? '✓' : '✗'}</span>
        <span class="tag ${alm.zodiac_sign_match ? 'tag-good' : ''}">Best Signs: ${agro.preferred_signs.join(', ')}</span>
      `;
      document.getElementById('almanac-note').textContent = agro.notes;

      const best = alm.best_days_today.length ? alm.best_days_today : ['general_maintenance'];
      document.getElementById('best-days').innerHTML = best.map(b => `<span class="tag tag-good">✓ ${b.replaceAll('_', ' ')}</span>`).join('');

      document.getElementById('kpi-et0').textContent = microclimate.et0_mm.toFixed(2);
      document.getElementById('kpi-soil').textContent = microclimate.soil_moisture_mm.toFixed(1);
      document.getElementById('kpi-gdd').textContent = `+${microclimate.gdd_added.toFixed(1)}`;
      document.getElementById('kpi-etc').textContent = microclimate.etc_mm.toFixed(2);
      document.getElementById('kpi-wet').textContent = `${microclimate.leaf_wetness_hours}h`;
      const blightPct = Math.round((microclimate.leaf_wetness_hours / 16) * 100);
      document.getElementById('kpi-blight').textContent = `${Math.min(99, blightPct)}%`;
      document.getElementById('seasonal-note').textContent = `📅 ${alm.seasonal_advisory.season}: ${alm.seasonal_advisory.focus}`;

      const txs = Object.entries(dossier.pest_and_chemical_protocols);
      document.getElementById('tx-list').innerHTML = txs.length ? txs.map(([name, p]) => `
        <div class="tx-item">
          <div class="tx-head">
            <span>${name.replaceAll('_', ' ').toUpperCase()}</span>
            <span class="phi-badge">PHI: ${p.phi_days} days</span>
          </div>
          <div class="tx-row"><b>Trigger:</b> ${p.trigger_condition}</div>
          <div class="tx-row"><b>🌿 Organic/Bio:</b> ${p.organic_biocontrol}</div>
          <div class="tx-row"><b>🧪 Chemical:</b> ${p.chemical_active}</div>
          <div class="tx-row"><b>⏰ Timing:</b> ${p.application_timing}</div>
        </div>
      `).join('') : '<div class="tx-row">No high-risk protocols listed.</div>';
    }
  </script>
</body>
</html>
"""

class ForesightHandler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/manifest.json":
            self._send(200, json.dumps(MANIFEST_JSON).encode("utf-8"), "application/manifest+json")
        elif parsed.path == "/sw.js":
            self._send(200, SW_JS.encode("utf-8"), "application/javascript")
        elif parsed.path == "/api/crops":
            self._send(200, json.dumps({"crops": sorted(CROP_CATALOG.keys())}).encode("utf-8"), "application/json")
        elif parsed.path == "/api/almanac":
            d = qs.get("date", [datetime.now().strftime("%Y-%m-%d")])[0]
            self._send(200, json.dumps(FullMacDonaldAlmanac.get_full_daily_almanac(d)).encode("utf-8"), "application/json")
        elif parsed.path == "/api/dossier":
            crop = qs.get("crop", ["cocoa"])[0]
            d = qs.get("date", [datetime.now().strftime("%Y-%m-%d")])[0]
            dossier = get_complete_crop_dossier(crop, d)
            ENGINE.engine.get_or_create_plot(f"PLOT-{crop.upper()}", crop).crop = crop
            forecast = ENGINE.generate_microclimate_forecast(f"PLOT-{crop.upper()}", d)
            self._send(200, json.dumps({"dossier": dossier, "microclimate": forecast.get("result")}).encode("utf-8"), "application/json")
        else:
            self._send(200, HTML_UI.encode("utf-8"), "text/html; charset=utf-8")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()
    srv = HTTPServer(("127.0.0.1", args.port), ForesightHandler)
    print(f"CropAlmanac Android PWA running at http://127.0.0.1:{args.port}")
    srv.serve_forever()
