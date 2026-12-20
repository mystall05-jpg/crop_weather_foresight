#!/usr/bin/env python3
"""
CropAlmanac T&T — Multi-Screen Farmer Application
Full MacDonald's Almanac 30-Day Calendar, 24-Crop Encyclopedia & PHI Safety Guide,
Hyper-Local 7-Day Field Weather & Irrigation Planner, and Persistent Farm Plot Log.
"""
import argparse
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sqlite3
from urllib.parse import parse_qs, urlparse
import urllib.request

from crop_weather_foresight import Invention, WeatherWindow
from macdonald_almanac import FullMacDonaldAlmanac, MONTHLY_CARIBBEAN_NOTES
from caribbean_agronomy_db import CROP_CATALOG, TREATMENT_PROTOCOLS, get_complete_crop_dossier

ENGINE = Invention()
DB_PATH = Path.home() / ".crop_almanac_farm.db"

TT_DISTRICTS = {
    "Chaguanas (Central)": (10.5167, -61.4114),
    "Arima / Northern Range": (10.6374, -61.2823),
    "Sangre Grande / East": (10.5870, -61.1300),
    "San Fernando / South": (10.2796, -61.4684),
    "Rio Claro / Mayaro": (10.3050, -61.1750),
    "Penal / Debe": (10.1667, -61.4667),
    "Point Fortin / SW": (10.1741, -61.6841),
    "Scarborough / Tobago": (11.1823, -60.7353),
}

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS farm_plots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plot_name TEXT NOT NULL,
                crop TEXT NOT NULL,
                district TEXT NOT NULL,
                planted_date TEXT NOT NULL,
                notes TEXT DEFAULT ''
            )
        """)

def fetch_7day_forecast(district: str, start_date: str):
    lat, lon = TT_DISTRICTS.get(district, (10.5167, -61.4114))
    try:
        url = (
            f"https://open-meteo.com{lat}&longitude={lon}"
            f"&daily=temperature_2m_min,temperature_2m_max,precipitation_sum,relative_humidity_2m_mean"
            f"&forecast_days=7&timezone=auto"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "CropAlmanacTT/3.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = json.loads(resp.read().decode("utf-8")).get("daily", {})
        days = []
        for i, d_str in enumerate(raw.get("time", [])):
            tmin = float(raw["temperature_2m_min"][i])
            tmax = float(raw["temperature_2m_max"][i])
            rain = float(raw["precipitation_sum"][i] or 0.0)
            hum = float(raw.get("relative_humidity_2m_mean", [80.0]*7)[i] or 80.0)
            win = WeatherWindow(d_str, tmin, tmax, hum, rain)
            alm = FullMacDonaldAlmanac.get_full_daily_almanac(d_str)
            days.append({
                "date": d_str, "tmin": round(tmin, 1), "tmax": round(tmax, 1),
                "rain_mm": round(rain, 1), "humidity": round(hum),
                "et0": round(win.et0_mm(), 2), "phase": alm["phase"], "sign": alm["zodiac_sign"],
                "source": "Live Satellite Forecast"
            })
        if days:
            return days
    except Exception:
        pass

    # Offline fallback using seasonal climatology
    base = datetime.strptime(start_date[:10], "%Y-%m-%d")
    days = []
    for i in range(7):
        dt = base + timedelta(days=i)
        d_str = dt.strftime("%Y-%m-%d")
        res = ENGINE.generate_microclimate_forecast("OFFLINE", d_str)["result"]
        alm = FullMacDonaldAlmanac.get_full_daily_almanac(d_str)
        days.append({
            "date": d_str, "tmin": 22.5, "tmax": 31.2,
            "rain_mm": round(res["et0_mm"] * 1.4, 1), "humidity": 81,
            "et0": round(res["et0_mm"], 2), "phase": alm["phase"], "sign": alm["zodiac_sign"],
            "source": "Offline Seasonal Almanac Model"
        })
    return days

HTML_APP = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no" />
  <meta name="theme-color" content="#0b141a" />
  <title>MacDonald's Farmer's Almanac & Crop Guide</title>
  <style>
    :root {
      --bg: #0b141a; --surface: #132029; --surface2: #1b2c38; --border: #283e4d;
      --text: #f3f7fa; --muted: #9bb0bf; --green: #22c55e; --amber: #f59e0b; --red: #ef4444; --sky: #38bdf8;
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); padding-bottom: 82px; }
    header { position: sticky; top: 0; z-index: 20; background: rgba(11,20,26,0.95); backdrop-filter: blur(8px); padding: 14px 16px; border-bottom: 1px solid var(--border); }
    .hdr-top { display: flex; justify-content: space-between; align-items: center; }
    .brand { font-size: 1.1rem; font-weight: 800; color: #fff; display: flex; align-items: center; gap: 8px; }
    .badge-season { font-size: 0.72rem; background: rgba(34,197,94,0.18); color: #86efac; padding: 4px 10px; border-radius: 999px; font-weight: 600; }
    .picker-bar { display: grid; grid-template-columns: 1.2fr 1fr; gap: 8px; margin-top: 10px; }
    select, input, button { width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border); background: var(--surface); color: var(--text); font-size: 0.92rem; font-weight: 600; }
    button.primary { background: #16a34a; border: none; color: #fff; cursor: pointer; margin-top: 10px; }
    .wrap { max-width: 600px; margin: 0 auto; padding: 14px; display: flex; flex-direction: column; gap: 14px; }
    .screen { display: none; flex-direction: column; gap: 14px; }
    .screen.active { display: flex; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 16px; }
    .sec-title { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); font-weight: 700; margin-bottom: 10px; }
    .hero-verdict { padding: 16px; border-radius: 16px; border: 1px solid rgba(34,197,94,0.4); background: linear-gradient(135deg, rgba(34,197,94,0.2), rgba(21,128,61,0.1)); }
    .hero-verdict.wait { border-color: rgba(245,158,11,0.45); background: linear-gradient(135deg, rgba(245,158,11,0.2), rgba(180,83,9,0.1)); }
    .hero-verdict.hold { border-color: rgba(239,68,68,0.45); background: linear-gradient(135deg, rgba(239,68,68,0.2), rgba(185,28,28,0.1)); }
    .hv-head { font-size: 1.15rem; font-weight: 800; margin-bottom: 4px; }
    .hv-sub { font-size: 0.9rem; line-height: 1.45; color: #e2e8f0; }
    .moon-row { display: flex; align-items: center; gap: 14px; }
    .moon-emoji { font-size: 2.8rem; }
    .stat-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .stat { background: var(--surface2); padding: 12px 8px; border-radius: 12px; text-align: center; }
    .stat-v { font-size: 1.1rem; font-weight: 800; color: var(--sky); }
    .stat-l { font-size: 0.72rem; color: var(--muted); margin-top: 3px; }
    .list-item { background: var(--surface2); padding: 12px 14px; border-radius: 12px; margin-bottom: 8px; }
    .list-item:last-child { margin-bottom: 0; }
    .pill-row { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip { padding: 5px 11px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; background: var(--surface2); border: 1px solid var(--border); }
    .chip.ok { background: rgba(34,197,94,0.16); border-color: rgba(34,197,94,0.4); color: #86efac; }
    .chip.no { background: rgba(239,68,68,0.12); border-color: rgba(239,68,68,0.3); color: #fca5a5; }
    .cal-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
    .cal-day { background: var(--surface2); border: 1px solid var(--border); border-radius: 12px; padding: 10px; cursor: pointer; }
    .cal-day.good { border-color: rgba(34,197,94,0.55); background: rgba(34,197,94,0.08); }
    .cal-day.selected { outline: 2px solid var(--sky); }
    .tx-card { background: var(--surface2); border-radius: 14px; padding: 14px; margin-bottom: 10px; border-left: 4px solid var(--amber); }
    .wait-tag { display: inline-block; background: rgba(239,68,68,0.2); color: #fca5a5; font-weight: 700; font-size: 0.75rem; padding: 3px 9px; border-radius: 999px; margin-top: 4px; }
    .nav { position: fixed; bottom: 0; left: 0; right: 0; background: #0e1820; border-top: 1px solid var(--border); display: grid; grid-template-columns: repeat(5, 1fr); padding: 7px 2px; z-index: 30; }
    .nav button { background: none; border: none; color: var(--muted); font-size: 0.68rem; font-weight: 600; padding: 4px 2px; display: flex; flex-direction: column; align-items: center; gap: 3px; cursor: pointer; }
    .nav button.active { color: var(--green); }
    .nav .ico { font-size: 1.2rem; }
  </style>
</head>
<body>
  <header>
    <div class="hdr-top">
      <div class="brand">🌱 MacDonald's Farmer Guide</div>
      <span class="badge-season" id="hdr-season">Caribbean Edition</span>
    </div>
    <div class="picker-bar">
      <select id="crop-select" onchange="refreshAll()"></select>
      <input id="date-select" type="date" onchange="refreshAll()" />
    </div>
  </header>

  <div class="wrap">
    <!-- SCREEN 1: TODAY'S ACTION -->
    <section id="scr-today" class="screen active">
      <div id="hero-box" class="hero-verdict">
        <div class="hv-head" id="hv-title">Checking Almanac...</div>
        <div class="hv-sub" id="hv-desc">Loading today's planting and field advice.</div>
      </div>

      <div class="card">
        <div class="sec-title">Moon &amp; Zodiac Sign Today</div>
        <div class="moon-row">
          <div class="moon-emoji" id="m-emoji">🌔</div>
          <div>
            <div style="font-size:1.1rem;font-weight:800;" id="m-title">--</div>
            <div style="font-size:0.84rem;color:var(--muted);margin-top:2px;" id="m-sub">--</div>
            <div style="font-size:0.8rem;color:var(--sky);margin-top:4px;" id="m-tide">--</div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="sec-title">Field Moisture &amp; Crop Health</div>
        <div class="stat-grid">
          <div class="stat"><div class="stat-v" id="st-moisture">--</div><div class="stat-l">Soil Moisture</div></div>
          <div class="stat"><div class="stat-v" id="st-blight">--</div><div class="stat-l">Fungal Risk</div></div>
          <div class="stat"><div class="stat-v" id="st-harvest">--</div><div class="stat-l">Days to Harvest</div></div>
        </div>
        <div style="margin-top:12px;font-size:0.88rem;line-height:1.45;color:#cbd5e1;" id="crop-tip">--</div>
      </div>

      <div class="card">
        <div class="sec-title">What To Do &amp; Avoid Today</div>
        <div class="pill-row" id="today-actions"></div>
      </div>
    </section>

    <!-- SCREEN 2: 30-DAY ALMANAC CALENDAR -->
    <section id="scr-calendar" class="screen">
      <div class="card">
        <div class="sec-title">30-Day MacDonald's Planting &amp; Moon Calendar</div>
        <div style="font-size:0.84rem;color:var(--muted);margin-bottom:10px;">
          Green cards show ideal lunar &amp; zodiac days for <b id="cal-crop-name" style="color:#fff;">your crop</b>. Tap any date to inspect it.
        </div>
        <div class="cal-grid" id="cal-grid"></div>
      </div>
    </section>

    <!-- SCREEN 3: 24-CROP & SPRAY SAFETY GUIDE -->
    <section id="scr-crops" class="screen">
      <div class="card">
        <div class="sec-title">Pest, Fungal &amp; Safe Harvest Waiting Guide</div>
        <div style="font-size:0.84rem;color:var(--muted);margin-bottom:10px;">
          Choose between natural organic remedies or chemical treatments. Always obey the <b>Safe Wait Before Picking</b> days.
        </div>
        <div id="tx-cards"></div>
      </div>
    </section>

    <!-- SCREEN 4: 7-DAY DISTRICT WEATHER & WATERING -->
    <section id="scr-weather" class="screen">
      <div class="card">
        <div class="sec-title">Trinidad &amp; Tobago District Forecast</div>
        <select id="district-select" onchange="loadWeather()"></select>
        <div style="font-size:0.78rem;color:var(--sky);margin-top:8px;" id="wx-source">Checking forecast...</div>
      </div>
      <div id="wx-days"></div>
    </section>

    <!-- SCREEN 5: MY FARM PLOTS -->
    <section id="scr-farm" class="screen">
      <div class="card">
        <div class="sec-title">Save a Plot to My Farm Log</div>
        <input id="plot-name" placeholder="Plot name (e.g., Back Hill Dasheen)" />
        <button class="primary" onclick="savePlot()">+ Track Selected Crop &amp; Date</button>
      </div>
      <div class="card">
        <div class="sec-title">My Active Plots</div>
        <div id="saved-plots">No plots saved yet.</div>
      </div>
    </section>
  </div>

  <nav class="nav">
    <button class="active" onclick="showScreen('today', this)"><span class="ico">🏡</span>Today</button>
    <button onclick="showScreen('calendar', this)"><span class="ico">📅</span>Almanac</button>
    <button onclick="showScreen('crops', this)"><span class="ico">🌿</span>Spray Guide</button>
    <button onclick="showScreen('weather', this)"><span class="ico">🌦️</span>Weather</button>
    <button onclick="showScreen('farm', this)"><span class="ico">🚜</span>My Farm</button>
  </nav>

  <script>
    const MOON_EMOJI = {
      "New Moon": "🌑", "Waxing Crescent": "🌒", "First Quarter": "🌓", "Waxing Gibbous": "🌔",
      "Full Moon": "🌕", "Waning Gibbous": "🌖", "Last Quarter": "🌗", "Waning Crescent": "🌘"
    };

    const HUMAN_LABELS = {
      "plant_above_ground_crops": "Plant Above-Ground Crops",
      "plant_root_and_tuber_crops": "Plant Root & Ground Provisions",
      "grafting_and_budding": "Graft & Bud Fruit Trees",
      "pruning_to_retard_growth": "Prune to Slow Regrowth",
      "pruning_to_stimulate_growth": "Prune to Boost New Shoots",
      "weeding_and_clearing_bush": "Cut Bush & Clear Weeds",
      "harvest_for_storage_and_seed": "Harvest for Storage & Seed",
      "harvest_for_immediate_market": "Pick for Fresh Market",
      "cut_timber_and_bamboo": "Cut Timber & Bamboo",
      "coastal_fishing_and_traps": "Good Coastal Fishing / Traps"
    };

    document.getElementById('date-select').value = new Date().toISOString().slice(0, 10);

    function showScreen(id, btn) {
      document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
      document.querySelectorAll('.nav button').forEach(b => b.classList.remove('active'));
      document.getElementById('scr-' + id).classList.add('active');
      btn.classList.add('active');
      if (id === 'weather') loadWeather();
      if (id === 'farm') loadPlots();
    }

    async function init() {
      const res = await fetch('/api/init');
      const data = await res.json();
      const cSel = document.getElementById('crop-select');
      data.crops.forEach(c => {
        const o = document.createElement('option');
        o.value = c; o.textContent = c.replaceAll('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
        cSel.appendChild(o);
      });
      cSel.value = 'cocoa';

      const dSel = document.getElementById('district-select');
      data.districts.forEach(d => {
        const o = document.createElement('option');
        o.value = d; o.textContent = d;
        dSel.appendChild(o);
      });
      refreshAll();
    }

    async function refreshAll() {
      const crop = document.getElementById('crop-select').value || 'cocoa';
      const date = document.getElementById('date-select').value;
      const prettyCrop = crop.replaceAll('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
      document.getElementById('cal-crop-name').textContent = prettyCrop;

      const res = await fetch(`/api/overview?crop=${encodeURIComponent(crop)}&date=${encodeURIComponent(date)}`);
      const { dossier, microclimate, calendar } = await res.json();
      const alm = dossier.almanac_alignment;
      const agro = dossier.agronomics;

      document.getElementById('hdr-season').textContent = alm.seasonal_advisory.season.split('(')[0].trim();

      // Hero plain-English verdict
      const hBox = document.getElementById('hero-box');
      if (alm.verdict === 'IDEAL_PLANTING_WINDOW') {
        hBox.className = 'hero-verdict';
        document.getElementById('hv-title').textContent = `✅ Great Day to Plant ${prettyCrop}`;
        document.getElementById('hv-desc').textContent = `Both the ${alm.phase} and the ${alm.zodiac_sign} moon sign match ${prettyCrop}.`;
      } else if (alm.verdict === 'FAVORABLE_PHASE') {
        hBox.className = 'hero-verdict wait';
        document.getElementById('hv-title').textContent = `👍 Good Moon Phase for ${prettyCrop}`;
        document.getElementById('hv-desc').textContent = `The ${alm.phase} supports ${prettyCrop}, though ${agro.preferred_signs.join(' or ')} gives the strongest root/fruit set.`;
      } else {
        hBox.className = 'hero-verdict hold';
        document.getElementById('hv-title').textContent = `⏳ Hold Off Planting ${prettyCrop}`;
        document.getElementById('hv-desc').textContent = `Today is a ${alm.phase} in ${alm.zodiac_sign}. Focus on field maintenance until the ${agro.lunar_phase} moon returns.`;
      }

      // Moon card
      document.getElementById('m-emoji').textContent = MOON_EMOJI[alm.phase] || '🌔';
      document.getElementById('m-title').textContent = `${alm.phase} • Moon in ${alm.zodiac_sign}`;
      document.getElementById('m-sub').textContent = `${alm.fertility_class} • ${alm.declination_trend} Moon (${alm.illumination_pct}%)`;
      document.getElementById('m-tide').textContent = `${alm.is_void_of_course ? '⚠️ VOID OF COURSE • ' : ''}🌊 ${alm.tide_regime || calendar[0].tide}`;

      // Stats
      document.getElementById('st-moisture').textContent = `${Math.round(microclimate.soil_moisture_mm)} mm`;
      const blightPct = Math.min(99, Math.round((microclimate.leaf_wetness_hours / 16) * 100));
      document.getElementById('st-blight').textContent = blightPct > 65 ? `High (${blightPct}%)` : (blightPct > 35 ? `Watch (${blightPct}%)` : `Low (${blightPct}%)`);
      document.getElementById('st-harvest').textContent = `${agro.days_to_harvest} days`;
      const prov = alm.zodiac_wisdom?.traditional_proverb ? `“${alm.zodiac_wisdom.traditional_proverb}”` : '';
      const pwatch = alm.seasonal_advisory?.pest_watch ? `<br><br><b>🐛 Monthly Pest Watch:</b> ${alm.seasonal_advisory.pest_watch}` : '';
      document.getElementById('crop-tip').innerHTML = `<b>Almanac Proverb:</b> <i>${prov}</i><br><br><b>Farmer Tip:</b> ${agro.notes}${pwatch}`;

      // Today actions
      const actDiv = document.getElementById('today-actions');
      const goodChips = alm.best_days_today.map(k => `<span class="chip ok">✓ ${HUMAN_LABELS[k] || k}</span>`);
      actDiv.innerHTML = goodChips.length ? goodChips.join('') : '<span class="chip">General mulching, drainage &amp; inspection</span>';

      // 30-day calendar
      document.getElementById('cal-grid').innerHTML = calendar.map(day => `
        <div class="cal-day ${day.ideal ? 'good' : ''} ${day.date === date ? 'selected' : ''}" onclick="pickDate('${day.date}')">
          <div style="display:flex;justify-content:space-between;font-weight:700;font-size:0.85rem;">
            <span>${day.date}</span>
            <span>${MOON_EMOJI[day.phase] || '🌔'}</span>
          </div>
          <div style="font-size:0.78rem;color:var(--muted);margin-top:3px;">${day.phase} • <b>${day.sign}</b></div>
          <div style="font-size:0.75rem;margin-top:5px;color:${day.ideal ? '#86efac' : '#cbd5e1'};">
            ${day.ideal ? '★ Ideal Planting Day' : day.top_activity}
          </div>
        </div>
      `).join('');

      // Spray & Treatment Guide
      const txs = Object.entries(dossier.pest_and_chemical_protocols);
      document.getElementById('tx-cards').innerHTML = txs.map(([k, p]) => `
        <div class="tx-card">
          <div style="font-weight:800;font-size:1rem;">${k.replaceAll('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}</div>
          <span class="wait-tag">⚠️ Wait ${p.phi_days} days after spraying before harvest</span>
          <div style="font-size:0.85rem;margin-top:8px;line-height:1.45;">
            <div><b>When it strikes:</b> ${p.trigger_condition}</div>
            <div style="margin-top:4px;color:#86efac;"><b>🌿 Natural / Organic Option:</b> ${p.organic_biocontrol}</div>
            <div style="margin-top:4px;color:#7dd3fc;"><b>🧪 Chemical Treatment:</b> ${p.chemical_active}</div>
            <div style="margin-top:4px;color:#fde68a;"><b>⏰ Best Time to Apply:</b> ${p.application_timing}</div>
          </div>
        </div>
      `).join('');
    }

    function pickDate(d) {
      document.getElementById('date-select').value = d;
      refreshAll();
      showScreen('today', document.querySelector('.nav button'));
    }

    async function loadWeather() {
      const dist = document.getElementById('district-select').value;
      const date = document.getElementById('date-select').value;
      const res = await fetch(`/api/weather?district=${encodeURIComponent(dist)}&date=${encodeURIComponent(date)}`);
      const data = await res.json();
      document.getElementById('wx-source').textContent = `Source: ${data.days[0].source}`;
      document.getElementById('wx-days').innerHTML = data.days.map(d => {
        const advice = d.rain_mm >= 8 ? '🌧️ Heavy rain expected — skip watering & check drains' :
                       (d.rain_mm >= 2 ? '🌦️ Light showers — hold irrigation' : '☀️ Dry day — water roots early morning');
        return `
          <div class="card" style="padding:12px 14px;">
            <div style="display:flex;justify-content:space-between;font-weight:800;">
              <span>${d.date} (${d.sign})</span>
              <span>${d.tmin}°C – ${d.tmax}°C</span>
            </div>
            <div style="font-size:0.82rem;color:var(--muted);margin-top:4px;">
              Rain: <b>${d.rain_mm} mm</b> • Humidity: <b>${d.humidity}%</b> • Evaporation: <b>${d.et0} mm</b>
            </div>
            <div style="font-size:0.84rem;color:#86efac;margin-top:6px;">${advice}</div>
          </div>
        `;
      }).join('');
    }

    async function savePlot() {
      const name = document.getElementById('plot-name').value.trim() || 'My Farm Plot';
      const crop = document.getElementById('crop-select').value;
      const district = document.getElementById('district-select').value || 'Chaguanas (Central)';
      const date = document.getElementById('date-select').value;
      await fetch('/api/plots', {
        method: 'POST',
        body: JSON.stringify({ plot_name: name, crop, district, planted_date: date })
      });
      document.getElementById('plot-name').value = '';
      loadPlots();
    }

    async function loadPlots() {
      const res = await fetch('/api/plots');
      const data = await res.json();
      const box = document.getElementById('saved-plots');
      if (!data.plots.length) {
        box.textContent = 'No plots saved yet. Add your first plot above.';
        return;
      }
      box.innerHTML = data.plots.map(p => `
        <div class="list-item">
          <div style="font-weight:800;">${p.plot_name} — ${p.crop.replaceAll('_', ' ').toUpperCase()}</div>
          <div style="font-size:0.8rem;color:var(--muted);margin-top:2px;">${p.district} • Planted: ${p.planted_date}</div>
          <div style="font-size:0.82rem;color:#86efac;margin-top:4px;">Est. Harvest Date: <b>${p.est_harvest}</b> (${p.days_remaining} days left)</div>
        </div>
      `).join('');
    }

    init();
  </script>
</body>
</html>
"""

class FarmerAppHandler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)

        if parsed.path == "/api/init":
            self._send(200, json.dumps({
                "crops": sorted(CROP_CATALOG.keys()),
                "districts": list(TT_DISTRICTS.keys()),
            }).encode("utf-8"), "application/json")

        elif parsed.path == "/api/overview":
            crop = qs.get("crop", ["cocoa"])[0]
            date_str = qs.get("date", [datetime.now().strftime("%Y-%m-%d")])[0]
            dossier = get_complete_crop_dossier(crop, date_str)
            ENGINE.engine.get_or_create_plot(f"PLOT-{crop.upper()}", crop).crop = crop
            micro = ENGINE.generate_microclimate_forecast(f"PLOT-{crop.upper()}", date_str).get("result", {})

            base_dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
            info = CROP_CATALOG.get(crop, {})
            cal = []
            for offset in range(30):
                d_iso = (base_dt + timedelta(days=offset)).strftime("%Y-%m-%d")
                alm = FullMacDonaldAlmanac.get_full_daily_almanac(d_iso)
                lunar_ok = (alm["is_waxing"] and info.get("lunar_phase") == "waxing") or (
                    not alm["is_waxing"] and info.get("lunar_phase") == "waning"
                )
                sign_ok = alm["zodiac_sign"] in info.get("preferred_signs", [])
                top_act = alm["recommended_today"][0].replace("_", " ").title() if alm["recommended_today"] else "Mulching & Care"
                cal.append({
                    "date": d_iso,
                    "phase": alm["phase"],
                    "sign": alm["zodiac_sign"],
                    "tide": alm["tide_regime"],
                    "ideal": lunar_ok and sign_ok,
                    "top_activity": top_act,
                })

            self._send(200, json.dumps({
                "dossier": dossier,
                "microclimate": micro,
                "calendar": cal,
            }).encode("utf-8"), "application/json")

        elif parsed.path == "/api/weather":
            dist = qs.get("district", ["Chaguanas (Central)"])[0]
            d_str = qs.get("date", [datetime.now().strftime("%Y-%m-%d")])[0]
            self._send(200, json.dumps({"days": fetch_7day_forecast(dist, d_str)}).encode("utf-8"), "application/json")

        elif parsed.path == "/api/plots":
            with sqlite3.connect(DB_PATH) as conn:
                rows = conn.execute("SELECT id, plot_name, crop, district, planted_date FROM farm_plots ORDER BY id DESC").fetchall()
            plots = []
            now = datetime.now().date()
            for r in rows:
                maturity = CROP_CATALOG.get(r[2], {}).get("days_to_harvest", 90)
                planted = datetime.strptime(r[4][:10], "%Y-%m-%d").date()
                harv = planted + timedelta(days=maturity)
                plots.append({
                    "id": r[0], "plot_name": r[1], "crop": r[2], "district": r[3],
                    "planted_date": r[4], "est_harvest": harv.isoformat(),
                    "days_remaining": max(0, (harv - now).days),
                })
            self._send(200, json.dumps({"plots": plots}).encode("utf-8"), "application/json")

        else:
            self._send(200, HTML_APP.encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        if urlparse(self.path).path == "/api/plots":
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO farm_plots (plot_name, crop, district, planted_date) VALUES (?, ?, ?, ?)",
                    (data.get("plot_name", "Plot"), data.get("crop", "cocoa"), data.get("district", "Chaguanas (Central)"), data.get("planted_date", datetime.now().strftime("%Y-%m-%d")))
                )
            self._send(200, b'{"status":"ok"}', "application/json")

if __name__ == "__main__":
    init_db()
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()
    srv = HTTPServer(("127.0.0.1", args.port), FarmerAppHandler)
    print(f"MacDonald's Farmer Guide running at http://127.0.0.1:{args.port}")
    srv.serve_forever()
