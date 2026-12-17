import json
from pathlib import Path
from crop_weather_foresight import Invention

def _unwrap(got, exp_val):
    if isinstance(got, dict) and "status" in got and "result" in got:
        if exp_val in ("ok", "error") and not isinstance(got["result"], str):
            return got["status"]
        return got["result"]
    return got

def test_all_verified_cases():
    cases = json.loads(Path(__file__).with_name("crop_weather_foresight.cases.json").read_text())["cases"]
    inv = Invention()
    for c in cases:
        for s in c.get("setup", []):
            getattr(inv, s["call"])(*s.get("args", []))
        raw = getattr(inv, c["call"])(*c.get("args", []))
        exp = c["expect"]
        got = _unwrap(raw, exp.get("value"))
        if exp["type"] == "equals":
            assert got == exp["value"]
        elif exp["type"] == "approx":
            assert abs(float(got) - float(exp["value"])) <= exp.get("tol", 1e-3)
        elif exp["type"] == "in_range":
            val = next((v for v in got.values() if isinstance(v, (int, float)) and not isinstance(v, bool)), got) if isinstance(got, dict) else got
            assert exp["min"] <= float(val) <= exp["max"]
        elif exp["type"] == "contains":
            assert exp["value"] in got or (isinstance(raw, dict) and exp["value"] in raw)
