#!/usr/bin/env python3
"""
Complete MacDonald's Caribbean & Trinidad & Tobago Farmer's Almanac Engine.
Calculates exact Moon Phase, Lunar Quarter, Ecliptic Zodiac Sign, Fertility Class,
Tidal Regime, Monthly Caribbean Seasonal Notes, and Full 'Best Days' Activity Matrix.
"""
from datetime import datetime, timezone
import json
import math
from typing import Any, Dict, List


ZODIAC_SIGNS = [
    ("Aries", "Fire", "Barren / Dry", "Head"),
    ("Taurus", "Earth", "Semi-Fertile / Root", "Neck"),
    ("Gemini", "Air", "Barren / Dry", "Arms"),
    ("Cancer", "Water", "Most Fertile / Leaf & Fruit", "Breast"),
    ("Leo", "Fire", "Most Barren / Curing", "Heart"),
    ("Virgo", "Earth", "Moist / Root & Cultivating", "Bowels"),
    ("Libra", "Air", "Semi-Fertile / Flowers & Seed", "Reins"),
    ("Scorpio", "Water", "Most Fertile / Vine & Fruit", "Secrets"),
    ("Sagittarius", "Fire", "Barren / Harvest & Storage", "Thighs"),
    ("Capricorn", "Earth", "Fertile / Tubers & Timber", "Knees"),
    ("Aquarius", "Air", "Barren / Weeding & Clearing", "Legs"),
    ("Pisces", "Water", "Most Fertile / Roots & Grafting", "Feet"),
]

MONTHLY_CARIBBEAN_NOTES: Dict[int, Dict[str, str]] = {
    1: {"season": "Dry Season (Early)", "focus": "Harvest dry-season pigeon peas & sorrel; prepare irrigation lines and mulch beds."},
    2: {"season": "Dry Season (Peak)", "focus": "High evapotranspiration; plant irrigated sweet pepper, tomato & melongene on waxing water signs."},
    3: {"season": "Dry Season (Peak / Bushfire Watch)", "focus": "Cut fire traces around cocoa/citrus estates; conserve soil moisture with heavy mulching."},
    4: {"season": "Dry Season (Late)", "focus": "Clear drains and trenches ahead of May rains; plant yam & dasheen banks on waning earth signs."},
    5: {"season": "Dry-to-Wet Transition", "focus": "First rains arrive; transplant cocoa, plantain suckers, corn & pumpkin on waxing fertile signs."},
    6: {"season": "Wet Season (Early)", "focus": "Monitor leaf wetness for black pod in cocoa & early blight in tomato; maintain cambered beds."},
    7: {"season": "Wet Season", "focus": "Peak vegetative growth; stake tall crops, prune water shoots on waning barren signs."},
    8: {"season": "Wet Season", "focus": "Watch for high humidity fungal surges; apply biological controls during dry morning windows."},
    9: {"season": "Wet Season (Petit Carême Watch)", "focus": "Brief dry spell often occurs; plant short-cycle greens, ochro, bodie & cucumbers."},
    10: {"season": "Wet Season (Late)", "focus": "Heavy afternoon downpours; inspect hillside drainage and harvest mature dasheen/eddoes."},
    11: {"season": "Wet Season (Late)", "focus": "Plant Christmas pigeon peas, sorrel & cassava; avoid waterlogging in low clay soils."},
    12: {"season": "Wet-to-Dry Transition", "focus": "Harvest root crops & timber on waning dry signs for maximum shelf life and beetle resistance."},
}


class FullMacDonaldAlmanac:
    """Comprehensive astronomical and traditional Caribbean almanac rules engine."""

    SYNODIC_MONTH = 29.530588853
    SIDEREAL_MONTH = 27.321661547
    EPOCH_UNIX = 947182440.0  # Known New Moon: 2000-01-06 18:14 UTC (Moon ~280 deg Capricorn)
    EPOCH_LON_DEG = 280.4

    @classmethod
    def get_astronomical_state(cls, date_str: str) -> Dict[str, Any]:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        days_since = (dt.timestamp() - cls.EPOCH_UNIX) / 86400.0

        # 1. Synodic Phase & Quarter
        age = days_since % cls.SYNODIC_MONTH
        cycle_frac = age / cls.SYNODIC_MONTH
        illumination = round(0.5 * (1.0 - math.cos(2.0 * math.pi * cycle_frac)) * 100.0, 1)

        if age < 1.85 or age >= 27.68:
            phase, quarter, is_waxing = "New Moon", 1, True
        elif age < 5.54:
            phase, quarter, is_waxing = "Waxing Crescent", 1, True
        elif age < 9.23:
            phase, quarter, is_waxing = "First Quarter", 2, True
        elif age < 12.92:
            phase, quarter, is_waxing = "Waxing Gibbous", 2, True
        elif age < 16.61:
            phase, quarter, is_waxing = "Full Moon", 3, False
        elif age < 20.30:
            phase, quarter, is_waxing = "Waning Gibbous", 3, False
        elif age < 23.99:
            phase, quarter, is_waxing = "Last Quarter", 4, False
        else:
            phase, quarter, is_waxing = "Waning Crescent", 4, False

        # 2. Lunar Zodiac Sign (ecliptic longitude)
        lon_deg = (cls.EPOCH_LON_DEG + (360.0 / cls.SIDEREAL_MONTH) * days_since) % 360.0
        sign_idx = int(lon_deg // 30.0) % 12
        sign_name, element, fertility, body_rule = ZODIAC_SIGNS[sign_idx]

        # 3. Tidal Regime (Spring vs. Neap)
        is_spring_tide = (age <= 2.5 or age >= 27.0) or (13.0 <= age <= 16.5)
        tide_regime = "Spring Tide (Strong currents, high highs & low lows)" if is_spring_tide else "Neap Tide (Moderate tidal range)"

        return {
            "date": date_str[:10],
            "month": dt.month,
            "lunar_age_days": round(age, 2),
            "phase": phase,
            "quarter": quarter,
            "illumination_pct": illumination,
            "is_waxing": is_waxing,
            "zodiac_sign": sign_name,
            "zodiac_element": element,
            "fertility_class": fertility,
            "traditional_body_sign": body_rule,
            "tide_regime": tide_regime,
        }

    @classmethod
    def get_full_daily_almanac(cls, date_str: str) -> Dict[str, Any]:
        astro = cls.get_astronomical_state(date_str)
        sign = astro["zodiac_sign"]
        waxing = astro["is_waxing"]
        quarter = astro["quarter"]

        water_fertile = sign in {"Cancer", "Scorpio", "Pisces"}
        earth_root = sign in {"Taurus", "Virgo", "Capricorn"}
        dry_barren = sign in {"Aries", "Gemini", "Leo", "Sagittarius", "Aquarius"}

        best_days = {
            "plant_above_ground_crops": waxing and (water_fertile or sign == "Libra"),
            "plant_root_and_tuber_crops": (not waxing) and (earth_root or sign == "Pisces"),
            "grafting_and_budding": waxing and sign in {"Cancer", "Pisces", "Libra", "Taurus"},
            "pruning_to_retard_growth": (quarter == 4) and dry_barren,
            "pruning_to_stimulate_growth": (quarter in (1, 2)) and water_fertile,
            "weeding_and_clearing_bush": (not waxing) and dry_barren,
            "harvest_for_storage_and_seed": (not waxing) and sign in {"Aries", "Leo", "Sagittarius", "Aquarius"},
            "harvest_for_immediate_market": waxing and water_fertile,
            "cut_timber_and_bamboo": (not waxing) and sign in {"Capricorn", "Aquarius", "Leo", "Sagittarius"},
            "coastal_fishing_and_traps": astro["phase"] in {"New Moon", "First Quarter", "Full Moon"} or water_fertile,
        }

        recommended = [k for k, v in best_days.items() if v]
        avoid = [k for k, v in best_days.items() if not v]

        return {
            **astro,
            "seasonal_advisory": MONTHLY_CARIBBEAN_NOTES[astro["month"]],
            "best_days_matrix": best_days,
            "recommended_today": recommended,
            "avoid_today": avoid,
        }


if __name__ == "__main__":
    print(json.dumps(FullMacDonaldAlmanac.get_full_daily_almanac("2026-12-20"), indent=2))
