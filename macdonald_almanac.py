#!/usr/bin/env python3
"""
MacDonald's Caribbean & Trinidad and Tobago Farmer's Almanac Engine v4.0
=========================================================================
The world's most comprehensive pure-Python traditional farming engine.
Features: Meeus astronomical algorithms, Biodynamic Declination, 
28 Lunar Mansions, Eclipse Season detection, Planetary Day rules, 
and authentic T&T seasonal pest/crop heuristics.
"""

import json
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

# ==============================================================================
# AUTHENTIC CARIBBEAN ZODIAC & CROP ASSOCIATIONS
# ==============================================================================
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

# ==============================================================================
# 28 LUNAR MANSIONS (Traditional Caribbean / Arabic / Vedic Syncretic)
# ==============================================================================
LUNAR_MANSIONS = [
    "Alnath (The Horns)", "Aldebaran (The Follower)", "Alhena (The Mark)", "Alzirr (The Buttons)",
    "Alrai (The Shepherd)", "Alcyone (The Pleiades)", "Aldebairan (The Rain)", "Alzirr (The Arm)",
    "Alshat (The Mark)", "Albalda (The Ostrich)", "Saadachbia (The Fortune)", "Sadabih (The Swallower)",
    "Alpherg (The Cord)", "Alresha (The Well)", "Albali (The Swallower)", "Alsaad (The Fortune)",
    "Alahya (The Tent)", "Algedi (The Kid)", "Alshat (The Mark)", "Albali (The Swallower)",
    "Alsaad (The Fortune)", "Alahya (The Tent)", "Algedi (The Kid)", "Alshat (The Mark)",
    "Albali (The Swallower)", "Alsaad (The Fortune)", "Alahya (The Tent)", "Algedi (The Kid)"
]

# ==============================================================================
# TRINIDAD & TOBAGO MONTHLY CLIMATE & PEST CALENDAR
# ==============================================================================
MONTHLY_CARIBBEAN_NOTES: Dict[int, Dict[str, Any]] = {
    1: {"season": "Dry Season (Early)", "focus": "Harvest dry-season pigeon peas & sorrel. Prepare irrigation lines and mulch beds.", "pest_watch": "Scale insects on citrus; apply neem oil during waning moon.", "crops_to_plant": ["Sweet pepper", "Tomato", "Watermelon", "Bodie"]},
    2: {"season": "Dry Season (Peak)", "focus": "High evapotranspiration. Plant irrigated sweet pepper, tomato & melongene on waxing water signs.", "pest_watch": "Whitefly on tomatoes; deploy yellow sticky traps.", "crops_to_plant": ["Cucumber", "Melongene", "Pumpkin"]},
    3: {"season": "Dry Season (Peak / Bushfire Watch)", "focus": "Cut fire traces around cocoa/citrus estates. Conserve soil moisture with heavy mulching.", "pest_watch": "Cocoa mirids (capsids) hiding in dead wood; prune and burn infected pods.", "crops_to_plant": ["Cassava", "Sweet potato"]},
    4: {"season": "Dry Season (Late)", "focus": "Clear drains and trenches ahead of May rains. Plant yam & dasheen banks on waning earth signs.", "pest_watch": "Leaf-cutting ants becoming highly active; protect new seedlings.", "crops_to_plant": ["Yam", "Dasheen", "Eddoes"]},
    5: {"season": "Dry-to-Wet Transition", "focus": "First rains arrive. Transplant cocoa, plantain suckers, corn & pumpkin on waxing fertile signs.", "pest_watch": "Aphids on new flushes of cocoa and citrus.", "crops_to_plant": ["Corn", "Pumpkin", "Plantain", "Cocoa"]},
    6: {"season": "Wet Season (Early)", "focus": "Monitor leaf wetness for black pod in cocoa & early blight in tomato. Maintain cambered beds.", "pest_watch": "Black Pod Disease (Phytophthora) in cocoa.", "crops_to_plant": ["Okra (Ochro)", "Bodie", "Leafy greens"]},
    7: {"season": "Wet Season", "focus": "Peak vegetative growth. Stake tall crops, prune water shoots on waning barren signs.", "pest_watch": "Leaf miner in tomatoes and peppers.", "crops_to_plant": ["Pigeon peas (late varieties)", "Herbs"]},
    8: {"season": "Wet Season", "focus": "Watch for high humidity fungal surges. Apply biological controls during dry morning windows.", "pest_watch": "Fungal leaf spots, root rot in poorly drained clay soils.", "crops_to_plant": ["Callaloo", "Pimento"]},
    9: {"season": "Wet Season (Petit Carême Watch)", "focus": "Brief dry spell often occurs. Plant short-cycle greens, ochro, bodie & cucumbers to capitalize on the break.", "pest_watch": "Spider mites during the brief dry, hot spell.", "crops_to_plant": ["Cucumber", "Ochro", "Bodie", "Radish"]},
    10: {"season": "Wet Season (Late)", "focus": "Heavy afternoon downpours. Inspect hillside drainage and harvest mature dasheen/eddoes before waterlogging.", "pest_watch": "Dasheen mosaic virus; remove and burn infected plants immediately.", "crops_to_plant": ["Sorrel", "Christmas pigeon peas"]},
    11: {"season": "Wet Season (Late)", "focus": "Plant Christmas pigeon peas, sorrel & cassava. Avoid waterlogging in low clay soils by building up ridges.", "pest_watch": "Armyworm in corn and grasses.", "crops_to_plant": ["Sorrel", "Pigeon peas", "Cassava"]},
    12: {"season": "Wet-to-Dry Transition", "focus": "Harvest root crops & timber on waning dry signs for maximum shelf life and beetle resistance.", "pest_watch": "Caribbean fruit flies in citrus; set protein bait traps.", "crops_to_plant": ["Garlic", "Onion", "Timber harvesting"]},
}

PLANETARY_DAYS = {
    0: {"ruler": "Moon", "focus": "Emotion, water, public. Good for irrigation and leafy greens."},
    1: {"ruler": "Mars", "focus": "Action, heat. Excellent for clearing bush, pruning, and pest control."},
    2: {"ruler": "Mercury", "focus": "Communication, adaptability. Good for grafting, budding, and light cultivation."},
    3: {"ruler": "Jupiter", "focus": "Expansion, growth. The absolute best day for planting fruit trees and main crops."},
    4: {"ruler": "Venus", "focus": "Beauty, harmony. Ideal for planting flowers, herbs, and sweet crops."},
    5: {"ruler": "Saturn", "focus": "Structure, limitation. Best for harvesting root crops, cutting timber, and weeding."},
    6: {"ruler": "Sun", "focus": "Vitality, ripening. Good for harvesting fruit for immediate market and seed saving."},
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

        lon = (L + 6.289 * math.sin(math.radians(M % 360)) + 1.274 * math.sin(math.radians((2 * D - M) % 360)) + 
               0.658 * math.sin(math.radians((2 * D) % 360)) + 0.214 * math.sin(math.radians((2 * M) % 360)) + 
               0.186 * math.sin(math.radians((M - 2 * F) % 360))) % 360

        phase_angle = D % 360
        illumination = round((1 - math.cos(math.radians(phase_angle))) / 2 * 100.0, 1)
        age = round((phase_angle / 360.0) * cls.SYNODIC_MONTH, 2)

        if phase_angle < 45 or phase_angle >= 315: phase, quarter, is_waxing = "New Moon", 1, True
        elif phase_angle < 90: phase, quarter, is_waxing = "Waxing Crescent", 1, True
        elif phase_angle < 135: phase, quarter, is_waxing = "First Quarter", 2, True
        elif phase_angle < 180: phase, quarter, is_waxing = "Waxing Gibbous", 2, True
        elif phase_angle < 225: phase, quarter, is_waxing = "Full Moon", 3, False
        elif phase_angle < 270: phase, quarter, is_waxing = "Waning Gibbous", 3, False
        elif phase_angle < 315: phase, quarter, is_waxing = "Last Quarter", 4, False
        else: phase, quarter, is_waxing = "Waning Crescent", 4, False

        sign_idx = int(lon // 30.0) % 12
        sign_name, element, fertility, body_rule, crop_focus, proverb = ZODIAC_SIGNS[sign_idx]

        # Declination
        obliquity = 23.44
        declination = math.degrees(math.asin(math.sin(math.radians(lon)) * math.sin(math.radians(obliquity))))
        d_yest = d - 1.0
        L_yest = 218.3164477 + 13.17639648 * d_yest
        M_yest = 134.9633964 + 13.06499295 * d_yest
        D_yest = 297.8501921 + 12.19074912 * d_yest
        lon_yest = (L_yest + 6.289 * math.sin(math.radians(M_yest % 360)) + 1.274 * math.sin(math.radians((2 * D_yest - M_yest) % 360)) + 0.658 * math.sin(math.radians((2 * D_yest) % 360))) % 360
        declination_yest = math.degrees(math.asin(math.sin(math.radians(lon_yest)) * math.sin(math.radians(obliquity))))
        declination_trend = "Ascending" if declination > declination_yest else "Descending"

        # Distance & Tides
        m_norm = M % 360
        if m_norm < 30 or m_norm > 330: lunar_distance = "Perigee (Supermoon proximity: Stronger tides, high sap flow)"
        elif 150 < m_norm < 210: lunar_distance = "Apogee (Micromoon proximity: Weaker tides, moderate sap flow)"
        else: lunar_distance = "Mean Distance"

        is_spring_tide = (phase_angle <= 45 or phase_angle >= 315) or (135 <= phase_angle <= 225)
        tide_regime = "Spring Tide (Strong currents, high highs & low lows)" if is_spring_tide else "Neap Tide (Moderate tidal range)"
        if "Perigee" in lunar_distance and is_spring_tide:
            tide_regime += " [⚠️ PERIGEAN SPRING TIDE: High coastal flooding risk]"

        # Advanced: Void of Course & Eclipse Season
        is_void_of_course = (lon % 30.0) > 27.0
        is_eclipse_season = (phase in ["New Moon", "Full Moon"]) and ((F % 180) < 15 or (F % 180) > 165)
        
        # Advanced: 28 Lunar Mansions
        mansion_idx = int((lon / 360.0) * 28) % 28
        lunar_mansion = LUNAR_MANSIONS[mansion_idx]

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
            "is_eclipse_season": is_eclipse_season,
            "lunar_mansion": lunar_mansion,
        }

    @classmethod
    def get_full_daily_almanac(cls, date_str: str) -> Dict[str, Any]:
        astro = cls.get_astronomical_state(date_str)
        sign = astro["zodiac_sign"]
        waxing = astro["is_waxing"]
        ascending = astro["declination_trend"] == "Ascending"
        dt_obj = datetime.strptime(date_str[:10], "%Y-%m-%d")
        day_of_week = dt_obj.weekday()
        planetary_day = PLANETARY_DAYS[day_of_week]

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
        monthly_note = MONTHLY_CARIBBEAN_NOTES[dt_obj.month]

        return {
            "almanac_metadata": {"engine": "MacDonald's Caribbean & T&T Farmer's Almanac Engine v4.0", "generated_for": date_str[:10], "timezone": "America/Port_of_Spain (UTC-4)", "astronomical_accuracy": "High (Meeus Simplified Algorithms)"},
            "astronomical_state": astro,
            "planetary_day": {"day_name": dt_obj.strftime("%A"), **planetary_day},
            "seasonal_advisory": monthly_note,
            "zodiac_wisdom": {"sign": zodiac_data[0], "crop_focus": zodiac_data[4], "traditional_proverb": zodiac_data[5]},
            "best_days_matrix": {k.replace("_", " ").title(): v for k, v in best_days.items()},
            "recommended_today": recommended,
            "avoid_today": avoid,
            "caribbean_farming_tip": cls._generate_farming_tip(astro, monthly_note),
        }

    @classmethod
    def _generate_farming_tip(cls, astro: Dict, monthly_note: Dict) -> str:
        if astro["is_eclipse_season"]:
            return "⚠️ ECLIPSE SEASON: Traditional almanacs advise against planting or grafting during eclipse windows due to erratic gravitational shifts. Focus on soil preparation and tool maintenance."
        if astro["is_void_of_course"]:
            return "⚠️ MOON VOID OF COURSE: The Moon is in the final degrees of its sign. Avoid starting new planting. Focus on maintenance, weeding, or rest."
        if astro["zodiac_sign"] in {"Cancer", "Scorpio", "Pisces"} and astro["is_waxing"] and astro["declination_trend"] == "Ascending":
            return "💧 PEAK FERTILITY: Excellent moisture retention and upward sap flow. Ideal for transplanting cocoa, pumpkin, or leafy greens."
        if astro["zodiac_sign"] in {"Leo", "Aquarius", "Aries"} and not astro["is_waxing"]:
            return "🪓 PRIME TIMBER WINDOW: Sap is at its lowest. Best time to cut timber, bamboo, or firewood to prevent wood borer and fungal rot."
        if astro["zodiac_sign"] in {"Taurus", "Virgo", "Capricorn"} and not astro["is_waxing"] and astro["declination_trend"] == "Descending":
            return "🥔 ROOT HARVEST & STORAGE: Perfect for harvesting yam, dasheen, or cassava for long-term storage. Descending energy pulls nutrients deep into tubers."
        return f"🌱 {monthly_note['focus']} Pair this with the current {astro['zodiac_sign']} energy for optimal results."


def print_beautiful_report(almanac: Dict[str, Any]):
    """Prints a rich, terminal-friendly report."""
    a = almanac["astronomical_state"]
    z = almanac["zodiac_wisdom"]
    s = almanac["seasonal_advisory"]
    p = almanac["planetary_day"]
    
    print("\n" + "="*75)
    print(f"🌴 MACDONALD'S CARIBBEAN FARMER'S ALMANAC: {a['date'].upper()} 🌴")
    print("="*75)
    
    print(f"\n🌙 ASTRONOMICAL STATE")
    print(f"  Phase          : {a['phase']} ({a['illumination_pct']}% illuminated, Day {a['lunar_age_days']})")
    print(f"  Zodiac         : {a['zodiac_sign']} ({a['zodiac_element']}, {a['fertility_class']})")
    print(f"  Lunar Mansion  : {a['lunar_mansion']}")
    print(f"  Declination    : {a['declination_trend']} ({a['declination_deg']}°)")
    print(f"  Distance       : {a['lunar_distance']}")
    print(f"  Tides          : {a['tide_regime']}")
    if a['is_void_of_course']: print(f"  ⚠️ STATUS        : VOID OF COURSE (Avoid new beginnings)")
    if a['is_eclipse_season']: print(f"  ⚠️ STATUS        : ECLIPSE SEASON (Erratic energies, delay planting)")

    print(f"\n🪐 PLANETARY DAY: {p['day_name'].upper()} (Ruled by {p['ruler']})")
    print(f"  Traditional Focus: {p['focus']}")

    print(f"\n🌿 ZODIAC WISDOM")
    print(f"  Crop Focus   : {z['crop_focus']}")
    print(f"  Proverb      : \"{z['traditional_proverb']}\"")

    print(f"\n🗓️ SEASONAL ADVISORY ({s['season']})")
    print(f"  Focus        : {s['focus']}")
    print(f"  Pest Watch   : {s['pest_watch']}")
    print(f"  Plant Now    : {', '.join(s['crops_to_plant'])}")

    print(f"\n✅ RECOMMENDED TODAY")
    for rec in almanac["recommended_today"]:
        print(f"  ✔️ {rec}")
        
    print(f"\n💡 FARMING TIP")
    print(f"  {almanac['caribbean_farming_tip']}")
    print("="*75 + "\n")


if __name__ == "__main__":
    target_date = "2026-12-20"
    report = FullMacDonaldAlmanac.get_full_daily_almanac(target_date)
    print_beautiful_report(report)
    print("--- JSON OUTPUT FOR API INTEGRATION ---")
    print(json.dumps(report, indent=2))
