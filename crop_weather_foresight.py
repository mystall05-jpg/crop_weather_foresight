#!/usr/bin/env python3
"""Tropical Microclimate, Evapotranspiration, and Pest/Blight Foresight Engine."""
from dataclasses import dataclass, field
from datetime import datetime
import heapq
import math
import time
from typing import Dict, List, Optional, Tuple


CROP_BASE_TEMP_C: Dict[str, float] = {
    "cocoa": 15.0,
    "dasheen": 14.0,
    "sweet_pepper": 12.0,
    "tomato": 10.0,
    "plantain": 14.0,
}

CROP_KC: Dict[str, float] = {
    "cocoa": 1.05,
    "dasheen": 1.15,
    "sweet_pepper": 1.00,
    "tomato": 1.05,
    "plantain": 1.10,
}


@dataclass(frozen=True)
class WeatherWindow:
    """Daily meteorological observation or forecast window."""
    date_iso: str
    tmin_c: float
    tmax_c: float
    humidity_pct: float
    rainfall_mm: float
    solar_rad_mj: float = 18.5

    def tmean_c(self) -> float:
        return (self.tmin_c + self.tmax_c) / 2.0

    def et0_mm(self) -> float:
        """Hargreaves-Samani reference evapotranspiration (mm/day)."""
        td = max(0.5, self.tmax_c - self.tmin_c)
        tmean = self.tmean_c()
        et0 = 0.0023 * (tmean + 17.8) * math.sqrt(td) * max(1.0, self.solar_rad_mj * 0.408)
        return round(max(0.0, et0), 4)


@dataclass
class FieldPlot:
    """Stateful agricultural plot tracking soil moisture, GDD, and pest observations."""
    field_id: str
    crop: str = "cocoa"
    soil_moisture_mm: float = 55.0
    field_capacity_mm: float = 90.0
    cumulative_gdd: float = 0.0
    pest_count: int = 0
    leaf_wetness_hours: float = 0.0


@dataclass(order=True)
class FieldAlertEvent:
    """Priority-ranked agronomic intervention event (lower priority score = more urgent)."""
    urgency_rank: float
    field_id: str = field(compare=False)
    action: str = field(compare=False)
    risk_index: float = field(compare=False)


class MicroclimateEngine:
    """Stateful multi-plot water balance, GDD, and pest/blight simulation engine."""

    def __init__(self) -> None:
        self.plots: Dict[str, FieldPlot] = {}
        self.history: Dict[str, List[dict]] = {}

    def get_or_create_plot(self, field_id: str, crop: str = "cocoa") -> FieldPlot:
        if field_id not in self.plots:
            self.plots[field_id] = FieldPlot(field_id=field_id, crop=crop)
        return self.plots[field_id]

    def step_day(self, field_id: str, weather: WeatherWindow, crop: str = "cocoa") -> dict:
        plot = self.get_or_create_plot(field_id, crop)
        kc = CROP_KC.get(plot.crop, 1.0)
        base_t = CROP_BASE_TEMP_C.get(plot.crop, 12.0)

        etc = round(weather.et0_mm() * kc, 4)
        infiltration = min(weather.rainfall_mm, max(0.0, plot.field_capacity_mm - plot.soil_moisture_mm + etc))
        runoff_mm = round(max(0.0, weather.rainfall_mm - infiltration), 4)
        plot.soil_moisture_mm = round(max(0.0, min(plot.field_capacity_mm, plot.soil_moisture_mm + infiltration - etc)), 4)

        gdd = max(0.0, weather.tmean_c() - base_t)
        plot.cumulative_gdd = round(plot.cumulative_gdd + gdd, 2)

        wet_hrs = max(0.0, (weather.humidity_pct - 75.0) * 0.45) + (2.5 if weather.rainfall_mm > 2.0 else 0.0)
        plot.leaf_wetness_hours = round(min(24.0, wet_hrs), 2)

        summary = {
            "field_id": field_id,
            "date": weather.date_iso,
            "crop": plot.crop,
            "et0_mm": weather.et0_mm(),
            "etc_mm": etc,
            "soil_moisture_mm": plot.soil_moisture_mm,
            "runoff_mm": runoff_mm,
            "gdd_added": round(gdd, 2),
            "cumulative_gdd": plot.cumulative_gdd,
            "leaf_wetness_hours": plot.leaf_wetness_hours,
        }
        self.history.setdefault(field_id, []).append(summary)
        return summary

    def compute_pest_risk(self, field_id: str, humidity_norm: float) -> float:
        plot = self.get_or_create_plot(field_id)
        h = max(0.0, min(1.0, float(humidity_norm)))
        scout_factor = min(1.0, plot.pest_count / 25.0)
        wet_factor = min(1.0, plot.leaf_wetness_hours / 16.0)
        logit = -2.2 + 3.1 * h + 1.4 * scout_factor + 0.9 * wet_factor
        prob = 1.0 / (1.0 + math.exp(-logit))
        return round(max(0.0, min(1.0, prob)), 4)


class Invention:
    """Facade exposing microclimate forecasting, pest/blight pressure, and field alerts."""

    def __init__(self) -> None:
        self.engine = MicroclimateEngine()

    def generate_microclimate_forecast(self, field_id: str, date_str: str) -> dict:
        """Synthesize deterministic microclimate evapotranspiration and soil balance for a field date."""
        if not isinstance(field_id, str) or not field_id or not isinstance(date_str, str) or not date_str:
            return {"status": "error", "result": "invalid_field_or_date"}
        try:
            dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        except ValueError:
            return {"status": "error", "result": "invalid_date_format"}

        doy = dt.timetuple().tm_yday
        seasonal_phase = math.sin(2.0 * math.pi * doy / 365.0)
        tmin = round(22.5 + 1.5 * seasonal_phase, 2)
        tmax = round(31.0 + 2.0 * seasonal_phase, 2)
        humidity = round(82.0 - 6.0 * seasonal_phase, 2)
        rain = round(max(0.0, 6.5 - 4.5 * seasonal_phase), 2)

        win = WeatherWindow(dt.strftime("%Y-%m-%d"), tmin, tmax, humidity, rain)
        forecast = self.engine.step_day(field_id, win)
        return {"status": "ok", "result": forecast}

    def predict_pest_pressure(self, field_id: str, humidity: float) -> float:
        """Compute calibrated [0, 1] fungal blight and insect pest pressure probability."""
        if not isinstance(field_id, str) or not field_id:
            return 0.0
        h_val = float(humidity)
        if h_val > 1.0:
            h_val = h_val / 100.0
        return self.engine.compute_pest_risk(field_id, h_val)

    def issue_treatment_alert(self, field_id: str, trigger: bool) -> dict:
        """Generate prioritized agronomic intervention directive when threshold is triggered."""
        if not isinstance(field_id, str) or not field_id:
            return {"status": "error", "result": "invalid_field_id"}
        plot = self.engine.get_or_create_plot(field_id)
        active = bool(trigger)
        action = "apply_targeted_biocontrol_and_check_drainage" if active else "continue_standard_monitoring"
        return {
            "status": "ok",
            "result": {
                "field_id": field_id,
                "alert_active": active,
                "pest_count": plot.pest_count,
                "soil_moisture_mm": plot.soil_moisture_mm,
                "recommended_action": action,
            },
        }

    def update_field_observations(self, field_id: str, observations: dict) -> dict:
        """Ingest field scouting metrics (pest_count, crop, soil_moisture_mm) into plot state."""
        if not isinstance(field_id, str) or not field_id or not isinstance(observations, dict):
            return {"status": "error", "result": "invalid_observation_payload"}
        plot = self.engine.get_or_create_plot(field_id)
        if isinstance(observations.get("pest_count"), (int, float)):
            plot.pest_count = max(0, int(observations["pest_count"]))
        if isinstance(observations.get("crop"), str) and observations["crop"] in CROP_BASE_TEMP_C:
            plot.crop = observations["crop"]
        if isinstance(observations.get("soil_moisture_mm"), (int, float)):
            plot.soil_moisture_mm = max(0.0, min(plot.field_capacity_mm, float(observations["soil_moisture_mm"])))
        return {
            "status": "ok",
            "result": {
                "field_id": plot.field_id,
                "crop": plot.crop,
                "pest_count": plot.pest_count,
                "soil_moisture_mm": plot.soil_moisture_mm,
                "cumulative_gdd": plot.cumulative_gdd,
            },
        }


def benchmark() -> float:
    eng = MicroclimateEngine()
    crops = list(CROP_BASE_TEMP_C.keys())
    num_plots = 120
    days = 14
    alerts_pq: List[FieldAlertEvent] = []

    start_t = time.time()
    for p_idx in range(num_plots):
        fid = f"TT-AGRI-{p_idx:03d}"
        crop = crops[p_idx % len(crops)]
        plot = eng.get_or_create_plot(fid, crop)
        plot.pest_count = (p_idx * 3) % 28
        for d in range(days):
            win = WeatherWindow(
                date_iso=f"2026-12-{(d % 28) + 1:02d}",
                tmin_c=22.0 + (d % 3) * 0.5,
                tmax_c=31.5 + (d % 4) * 0.6,
                humidity_pct=78.0 + (d % 5) * 3.5,
                rainfall_mm=12.0 if d % 3 == 0 else 1.5,
            )
            eng.step_day(fid, win, crop=crop)
        risk = eng.compute_pest_risk(fid, 0.88)
        if risk >= 0.70:
            heapq.heappush(alerts_pq, FieldAlertEvent(-risk, fid, "SPRAY_AND_DRAIN", risk))

    elapsed = max(1e-6, time.time() - start_t)
    sim_steps = num_plots * days
    throughput = sim_steps / elapsed
    valid = len(eng.plots) == num_plots and len(alerts_pq) > 0
    score = min(10.0, (throughput / 10000.0) * (1.0 if valid else 0.0))
    top_alert = alerts_pq[0] if alerts_pq else None
    print(
        f"SCORE: {score:.2f} | Plots: {len(eng.plots)} | Sim Days: {sim_steps} "
        f"| High-Risk Alerts: {len(alerts_pq)} | Top Urgent: {top_alert.field_id if top_alert else 'none'} "
        f"(risk={top_alert.risk_index if top_alert else 0.0:.3f})"
    )
    return score


if __name__ == "__main__":
    benchmark()
