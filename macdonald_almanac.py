#!/usr/bin/env python3
"""
MacDonald's Caribbean & Trinidad and Tobago Farmer's Almanac Engine v3.0
=========================================================================
Calculates exact Moon Phase, Lunar Quarter, Ecliptic Zodiac Sign, Fertility Class,
Moon Declination (Ascending/Descending), Perigee/Apogee, Tidal Regime,
Void-of-Course (VoC) status, Monthly Caribbean Seasonal Notes, and Full Best Days Matrix.
"""

import json
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

ZODIAC_SIGNS = [
    ("Aries", "Fire", "Barren / Dry", "Head", "None (Weeding/Clearing)", "Cut bush in Aries, and it won't grow back."),
    ("Taurus", "Earth", "Semi-Fertile / Root", "Neck", "Root crops, fruit trees, cocoa", "Plant in Taurus for strong, steady, deep-rooted growth."),
    ("Gemini", "Air", "Barren / Dry", "Arms", "None (Cultivating)", "Good for turning soil and breaking crust, bad for planting."),
    ("Cancer", "Water", "Most Fertile / Leaf & Fruit", "Breast", "Leafy greens, pigeon peas, melongene", "Sow peas in Cancer for a heavy, bursting pod."),
    ("Leo", "Fire", "Most Barren / Curing", "Heart", "None (Harvest/Curing/Timber)", "Cut timber in Leo to defeat the wood borer and prevent rot."),
    ("Virgo", "Earth", "Moist / Root & Cultivating", "Bowels", "Root crops, transplanting, composting", "Good for weeding, applying compost, and pest control."),
    ("Libra", "Air", "Semi-Fertile / Flowers & Seed", "Reins", "Flowers, beans, sweet pepper", "Plant flowers and beans in Libra for beautiful, balanced yields."),
    ("Scorpio", "Water", "Most Fertile / Vine & Fruit", "Secrets", "Cocoa, pumpkin, cucumber, watermelon", "Scorpio brings the rain; plant thirsty, heavy-feeding crops."),
    ("Sagittarius", "Fire", "Barren / Harvest & Storage", "Thighs", "None (Harvest/Storage)", "Harvest in Sagittarius for maximum dry weight and long shelf life."),
    ("Capricorn", "Earth", "Fertile / Tubers & Timber", "Knees", "Yam, cassava, timber, bananas", "Plant yam when the moon is in the knees for solid, heavy tubers."),
    ("Aquarius", "Air", "Barren / Weeding & Clearing", "Legs", "None (Weeding/Clearing)", "Clear land in Aquarius to keep stubborn weeds away."),
    ("Pisces", "Water", "Most Fertile / Roots & Grafting", "Feet", "Dasheen, eddoes, grafting, rice", "Plant yam and dasheen when the moon is in the feet for massive yields."),
]

MONTHLY_CARIBBEAN_NOTES: Dict[int, Dict[str, Any]] = {
    1: {
        "season": "Dry Season (Early)",
        "focus": "Harvest dry-season pigeon peas & sorrel. Prepare irrigation lines and mulch beds (coconut husk/guinea grass) to conserve soil moisture.",
        "pest_watch": "Scale insects on citrus; apply neem oil during waning moon.",
        "crops_to_plant": ["Sweet pepper", "Tomato", "Watermelon", "Bodie"],
    },
    2: {
        "season": "Dry Season (Peak)",
        "focus": "High evapotranspiration. Plant irrigated sweet pepper, tomato & melongene on waxing water signs.",
        "pest_watch": "Whitefly on tomatoes; deploy yellow sticky traps.",
        "crops_to_plant": ["Cucumber", "Melongene", "Pumpkin"],
    },
    3: {
        "season": "Dry Season (Peak / Bushfire Watch)",
        "focus": "Cut fire traces around cocoa/citrus estates. Conserve soil moisture with heavy mulching.",
        "pest_watch": "Cocoa mirids (capsids) hiding in dead wood; prune and burn infected pods.",
        "crops_to_plant": ["Cassava", "Sweet potato"],
    },
    4: {
        "season": "Dry Season (Late)",
        "focus": "Clear drains and trenches ahead of May rains. Plant yam & dasheen banks on waning earth signs.",
        "pest_watch": "Leaf-cutting ants becoming highly active; protect new seedlings.",
        "crops_to_plant": ["Yam", "Dasheen", "Eddoes"],
    },
    5: {
        "season": "Dry-to-Wet Transition",
        "focus": "First rains arrive. Transplant cocoa, plantain suckers, corn & pumpkin on waxing fertile signs.",
        "pest_watch": "Aphids on new flushes of cocoa and citrus.",
        "crops_to_plant": ["Corn", "Pumpkin", "Plantain", "Cocoa"],
    },
    6: {
        "season": "Wet Season (Early)",
        "focus": "Monitor leaf wetness for black pod in cocoa & early blight in tomato. Maintain cambered beds for drainage.",
        "pest_watch": "Black Pod Disease (Phytophthora) in cocoa.",
        "crops_to_plant": ["Okra (Ochro)", "Bodie", "Leafy greens"],
    },
    7: {
        "season": "Wet Season",
        "focus": "Peak vegetative growth. Stake tall crops, prune water shoots on waning barren signs.",
        "pest_watch": "Leaf miner in tomatoes and peppers.",
        "crops_to_plant": ["Pigeon peas (late varieties)", "Herbs"],
    },
    8: {
        "season": "Wet Season",
        "focus": "Watch for high humidity fungal surges. Apply biological controls (e.g., Trichoderma) during dry morning windows.",
        "pest_watch": "Fungal leaf spots, root rot in poorly drained clay soils.",
        "crops_to_plant": ["Callaloo", "Pimento"],
    },
    9: {
        "season": "Wet Season (Petit Carême Watch)",
        "focus": "Brief dry spell often occurs (Petit Carême). Plant short-cycle greens, ochro, bodie & cucumbers to capitalize on the break.",
        "pest_watch": "Spider mites during the brief dry, hot spell.",
        "crops_to_plant": ["Cucumber", "Ochro", "Bodie", "Radish"],
    },
    10: {
        "season": "Wet Season (Late)",
        "focus": "Heavy afternoon downpours. Inspect hillside drainage and harvest mature dasheen/eddoes before waterlogging.",
        "pest_watch": "Dasheen mosaic virus; remove and burn infected plants immediately.",
        "crops_to_plant": ["Sorrel", "Christmas pigeon peas"],
    },
    11: {
        "season": "Wet Season (Late)",
        "focus": "Plant Christmas pigeon peas, sorrel & cassava. Avoid waterlogging in low clay soils by building up ridges.",
        "pest_watch": "Armyworm in corn and grasses.",
        "crops_to_plant": ["Sorrel", "Pigeon peas", "Cassava"],
    },
    12: {
        "season": "Wet-to-Dry Transition",
        "focus": "Harvest root crops & timber on waning dry signs for maximum shelf life and beetle resistance. Prepare for holiday harvests.",
        "pest_watch": "Caribbean fruit flies in citrus; set protein bait traps.",
        "crops_to_plant": ["Garlic", "Onion", "Timber harvesting"],
    },
}


class FullMacDonaldAlmanac:
    """Comprehensive astronomical and traditional Caribbean almanac rules engine."""

    SYNODIC_MONTH = 29.530588853

    @classmethod
    def get_astronomical_state(cls, date_str: str) -> Dict[str, Any]:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d").replace(hour=12, tzinfo=timezone(timedelta(hours=-4)))
        epoch = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        d = (dt - epoch).total_seconds() / 86400.0

        L = 218.3164477 + 13.17639648 * d
        M = 134.9633964 + 13.06499295 * d
        D = 297.8501921 + 12.19074912 * d
        F = 93.2720950 + 13.22935024 * d

        lon = (
            L
            + 6.289 * math.sin(math.radians(M % 360))
            + 1.274 * math.sin(math.radians((2 * D - M) % 360))
            + 0.658 * math.sin(math.radians((2 * D) % 360))
            + 0.214 * math.sin(math.radians((2 * M) % 360))
            + 0.186 * math.sin(math.radians((M - 2 * F) % 360))
        ) % 360

        phase_angle = D % 360
        illumination = round((1 - math.cos(math.radians(phase_angle))) / 2 * 100.0, 1)
        age = round((phase_angle / 360.0) * cls.SYNODIC_MONTH, 2)

        if phase_angle < 45 or phase_angle >= 315:
            phase, quarter, is_waxing = "New Moon", 1, True
        elif phase_angle < 90:
            phase, quarter, is_waxing = "Waxing Crescent", 1, True
        elif phase_angle < 135:
            phase, quarter, is_waxing = "First Quarter", 2, True
        elif phase_angle < 180:
            phase, quarter, is_waxing = "Waxing Gibbous", 2, True
        elif phase_angle < 225:
            phase, quarter, is_waxing = "Full Moon", 3, False
        elif phase_angle < 270:
            phase, quarter, is_waxing = "Waning Gibbous", 3, False
        elif phase_angle < 315:
            phase, quarter, is_waxing = "Last Quarter", 4, False
        else:
            phase, quarter, is_waxing = "Waning Crescent", 4, False

        sign_idx = int(lon // 30.0) % 12
        sign_name, element, fertility, body_rule, crop_focus, proverb = ZODIAC_SIGNS[sign_idx]

        obliquity = 23.44
        declination = math.degrees(math.asin(math.sin(math.radians(lon)) * math.sin(math.radians(obliquity))))

        d_yest = d - 1.0
        L_yest = 218.3164477 + 13.17639648 * d_yest
        M_yest = 134.9633964 + 13.06499295 * d_yest
        D_yest = 297.8501921 + 12.19074912 * d_yest
        lon_yest = (
            L_yest
            + 6.289 * math.sin(math.radians(M_yest % 360))
            + 1.274 * math.sin(math.radians((2 * D_yest - M_yest) % 360))
            + 0.658 * math.sin(math.radians((2 * D_yest) % 360))
        ) % 360
        declination_yest = math.degrees(math.asin(math.sin(math.radians(lon_yest)) * math.sin(math.radians(obliquity))))
        declination_trend = "Ascending" if declination > declination_yest else "Descending"

        m_norm = M % 360
        if m_norm < 30 or m_norm > 330:
            lunar_distance = "Perigee (Supermoon proximity: Stronger tides, high sap flow)"
        elif 150 < m_norm < 210:
            lunar_distance = "Apogee (Micromoon proximity: Weaker tides, moderate sap flow)"
        else:
            lunar_distance = "Mean Distance"

        is_spring_tide = (phase_angle <= 45 or phase_angle >= 315) or (135 <= phase_angle <= 225)
        tide_regime = "Spring Tide (Strong currents, high highs & low lows)" if is_spring_tide else "Neap Tide (Moderate tidal range)"
        if "Perigee" in lunar_distance and is_spring_tide:
            tide_regime += " [PERIGEAN SPRING TIDE: High coastal flooding risk]"

        is_void_of_course = (lon % 30.0) > 27.0

        return {
            "date": date_str[:10],
            "lunar_age_days": age,
            "phase": phase,
            "quarter": quarter,
            "illumination_pct": illumination,
            "is_waxing": is_waxing,
            "ecliptic_longitude_deg": round(lon, 2),
            "zodiac_sign": sign_name,
            "zodiac_element": element,
            "fertility_class": fertility,
            "traditional_body_sign": body_rule,
            "declination_trend": declination_trend,
            "declination_deg": round(declination, 2),
            "lunar_distance": lunar_distance,
            "tide_regime": tide_regime,
            "is_void_of_course": is_void_of_course,
        }

    @classmethod
    def get_full_daily_almanac(cls, date_str: str) -> Dict[str, Any]:
        astro = cls.get_astronomical_state(date_str)
        sign = astro["zodiac_sign"]
        waxing = astro["is_waxing"]
        ascending = astro["declination_trend"] == "Ascending"

        water_fertile = sign in {"Cancer", "Scorpio", "Pisces"}
        earth_root = sign in {"Taurus", "Virgo", "Capricorn"}
        air_semi = sign in {"Gemini", "Libra", "Aquarius"}
        fire_barren = sign in {"Aries", "Leo", "Sagittarius"}

        best_days = {
            "plant_above_ground_crops": waxing and ascending and (water_fertile or air_semi),
            "plant_root_and_tuber_crops": (not waxing) and (not ascending) and (earth_root or sign == "Pisces"),
            "grafting_and_budding": waxing and water_fertile and ascending,
            "pruning_to_retard_growth": (not waxing) and fire_barren,
            "pruning_to_stimulate_growth": waxing and water_fertile and ascending,
            "weeding_and_clearing_bush": (not waxing) and (fire_barren or air_semi),
            "harvest_for_storage_and_seed": (not waxing) and (not ascending) and fire_barren,
            "harvest_for_immediate_market": waxing and water_fertile and ascending,
            "cut_timber_and_bamboo": (not waxing) and (not ascending) and (sign in {"Capricorn", "Aquarius", "Leo", "Sagittarius"}),
            "coastal_fishing_and_traps": astro["phase"] in {"New Moon", "First Quarter", "Full Moon", "Last Quarter"} or water_fertile,
            "apply_fungicides_or_compost": (not waxing) and earth_root,
            "transplant_seedlings": waxing and (water_fertile or earth_root) and ascending,
        }

        recommended = [k.replace("_", " ").title() for k, v in best_days.items() if v]
        avoid = [k.replace("_", " ").title() for k, v in best_days.items() if not v]

        zodiac_data = next(z for z in ZODIAC_SIGNS if z[0] == sign)
        monthly_note = MONTHLY_CARIBBEAN_NOTES[datetime.strptime(date_str[:10], "%Y-%m-%d").month]

        return {
            **astro,
            "almanac_metadata": {
                "engine": "MacDonald's Caribbean & T&T Farmer's Almanac Engine v3.0",
                "generated_for": date_str[:10],
                "timezone": "America/Port_of_Spain (UTC-4)",
                "astronomical_accuracy": "High (Meeus Simplified Algorithms)",
            },
            "astronomical_state": astro,
            "seasonal_advisory": monthly_note,
            "zodiac_wisdom": {
                "sign": zodiac_data[0],
                "crop_focus": zodiac_data[4],
                "traditional_proverb": zodiac_data[5],
            },
            "best_days_matrix": {k.replace("_", " ").title(): v for k, v in best_days.items()},
            "recommended_today": recommended,
            "avoid_today": avoid,
            "caribbean_farming_tip": cls._generate_farming_tip(astro, monthly_note),
        }

    @classmethod
    def _generate_farming_tip(cls, astro: Dict, monthly_note: Dict) -> str:
        sign = astro["zodiac_sign"]
        waxing = astro["is_waxing"]
        ascending = astro["declination_trend"] == "Ascending"

        if astro["is_void_of_course"]:
            return "MOON VOID OF COURSE: The Moon is in the final degrees of its sign. Avoid starting new planting or grafting. Focus on maintenance, weeding, or rest."
        elif sign in {"Cancer", "Scorpio", "Pisces"} and waxing and ascending:
            return "PEAK FERTILITY: Excellent moisture retention and upward sap flow. Ideal for transplanting cocoa, pumpkin, or leafy greens. Ensure drains are clear if heavy rain is forecast."
        elif sign in {"Leo", "Aquarius", "Aries"} and not waxing:
            return "PRIME TIMBER WINDOW: Sap is at its lowest. Best time to cut timber, bamboo, or firewood to prevent wood borer (powderpost beetle) and fungal rot."
        elif sign in {"Taurus", "Virgo", "Capricorn"} and not waxing and not ascending:
            return "ROOT HARVEST & STORAGE: Perfect for harvesting root crops (yam, dasheen, cassava) for long-term storage. Descending energy pulls nutrients deep into the tubers."
        else:
            return f"{monthly_note['focus']} Pair this with the current {sign} energy for optimal results."
