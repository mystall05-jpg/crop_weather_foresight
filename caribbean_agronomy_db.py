#!/usr/bin/env python3
"""
Complete Caribbean Crop, Chemical/Biocontrol Treatment, and MacDonald's Almanac Database.
Covers 24 tropical crops, growth parameters (T_base, Kc, maturity days), lunar planting rules,
and pest/disease protocols with active ingredients and Pre-Harvest Intervals (PHI).
"""
import json
from typing import Any, Dict, List, Optional
from macdonald_almanac import FullMacDonaldAlmanac


CROP_CATALOG: Dict[str, Dict[str, Any]] = {
    "cocoa": {
        "category": "tree_fruiting",
        "t_base_c": 15.0,
        "kc": 1.05,
        "days_to_harvest": 180,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces", "Libra"],
        "major_pests_diseases": ["black_pod_rot", "witches_broom", "cocoa_beetle"],
        "notes": "Graft/transplant on waxing water signs; prune chupons on 4th quarter waning dry signs.",
    },
    "plantain": {
        "category": "perennial_fruiting",
        "t_base_c": 14.0,
        "kc": 1.10,
        "days_to_harvest": 270,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["black_sigatoka", "banana_weevil", "nematodes"],
        "notes": "Plant sword suckers during 1st/2nd quarter waxing moon for strong bunch weight.",
    },
    "banana": {
        "category": "perennial_fruiting",
        "t_base_c": 14.0,
        "kc": 1.10,
        "days_to_harvest": 250,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["black_sigatoka", "banana_weevil"],
        "notes": "De-leaf infected sigatoka leaves on waning barren signs; fertilize on waxing moon.",
    },
    "tomato": {
        "category": "above_ground_fruiting",
        "t_base_c": 10.0,
        "kc": 1.05,
        "days_to_harvest": 75,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["early_late_blight", "whitefly_geminivirus", "pinworm"],
        "notes": "Stake before flowering; avoid overhead watering during humid evenings.",
    },
    "sweet_pepper": {
        "category": "above_ground_fruiting",
        "t_base_c": 12.0,
        "kc": 1.00,
        "days_to_harvest": 80,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["anthracnose", "whitefly_geminivirus", "broad_mite"],
        "notes": "Transplant seedlings in Cancer/Pisces waxing moon; calcium foliar feed at flowering.",
    },
    "scotch_bonnet": {
        "category": "above_ground_fruiting",
        "t_base_c": 13.0,
        "kc": 1.00,
        "days_to_harvest": 90,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["anthracnose", "broad_mite", "aphids"],
        "notes": "Harvest ripe pods on dry fire/air signs for longer shelf life.",
    },
    "melongene": {
        "category": "above_ground_fruiting",
        "t_base_c": 12.0,
        "kc": 1.00,
        "days_to_harvest": 85,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["flea_beetle", "fruit_borer", "bacterial_wilt"],
        "notes": "Rotate away from tomato/pepper beds to prevent bacterial wilt.",
    },
    "ochro": {
        "category": "above_ground_fruiting",
        "t_base_c": 15.0,
        "kc": 0.95,
        "days_to_harvest": 55,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces", "Libra"],
        "major_pests_diseases": ["aphids", "powdery_mildew", "flea_beetle"],
        "notes": "Direct-seed on waxing fertile moon; harvest pods every 2–3 days before lignification.",
    },
    "pumpkin": {
        "category": "vine_fruiting",
        "t_base_c": 13.0,
        "kc": 0.95,
        "days_to_harvest": 95,
        "lunar_phase": "waxing",
        "preferred_signs": ["Scorpio", "Cancer", "Pisces"],
        "major_pests_diseases": ["powdery_mildew", "melon_worm", "aphids"],
        "notes": "Scorpio waxing moon strongly favored in MacDonald's Almanac for trailing vines.",
    },
    "cucumber": {
        "category": "vine_fruiting",
        "t_base_c": 13.0,
        "kc": 0.95,
        "days_to_harvest": 50,
        "lunar_phase": "waxing",
        "preferred_signs": ["Scorpio", "Cancer", "Pisces"],
        "major_pests_diseases": ["powdery_mildew", "downy_mildew", "melon_worm"],
        "notes": "Trellis during wet season to keep leaves dry and reduce mildew pressure.",
    },
    "watermelon": {
        "category": "vine_fruiting",
        "t_base_c": 15.0,
        "kc": 0.90,
        "days_to_harvest": 80,
        "lunar_phase": "waxing",
        "preferred_signs": ["Scorpio", "Cancer", "Pisces"],
        "major_pests_diseases": ["anthracnose", "powdery_mildew", "aphids"],
        "notes": "Best planted in dry season / Petit Carême with drip irrigation.",
    },
    "pigeon_peas": {
        "category": "legume",
        "t_base_c": 14.0,
        "kc": 0.85,
        "days_to_harvest": 150,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces", "Libra"],
        "major_pests_diseases": ["pod_borer", "rust"],
        "notes": "Fixes nitrogen; plant May–July for December/January green-pea harvest.",
    },
    "bodie": {
        "category": "legume",
        "t_base_c": 14.0,
        "kc": 0.95,
        "days_to_harvest": 60,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["aphids", "pod_borer", "rust"],
        "notes": "Trellis bean; plant on 1st/2nd quarter waxing water signs.",
    },
    "sweet_corn": {
        "category": "grain",
        "t_base_c": 10.0,
        "kc": 1.15,
        "days_to_harvest": 70,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Scorpio", "Pisces"],
        "major_pests_diseases": ["fall_armyworm", "corn_earworm"],
        "notes": "Plant in blocks (not single rows) on waxing moon for full ear pollination.",
    },
    "callaloo": {
        "category": "leafy",
        "t_base_c": 14.0,
        "kc": 1.00,
        "days_to_harvest": 35,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Pisces", "Taurus"],
        "major_pests_diseases": ["leaf_webber", "flea_beetle"],
        "notes": "Rapid leafy regrowth when cut on waxing water signs.",
    },
    "pak_choi": {
        "category": "leafy",
        "t_base_c": 10.0,
        "kc": 0.95,
        "days_to_harvest": 35,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Pisces", "Libra"],
        "major_pests_diseases": ["diamondback_moth", "black_rot"],
        "notes": "Use shade netting or Bt biocontrol early to prevent diamondback moth damage.",
    },
    "cabbage": {
        "category": "leafy",
        "t_base_c": 10.0,
        "kc": 1.00,
        "days_to_harvest": 75,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Pisces", "Capricorn"],
        "major_pests_diseases": ["diamondback_moth", "black_rot"],
        "notes": "Firmest heads form when transplanted in Cancer or Capricorn.",
    },
    "dasheen": {
        "category": "root_tuber",
        "t_base_c": 14.0,
        "kc": 1.15,
        "days_to_harvest": 240,
        "lunar_phase": "waning",
        "preferred_signs": ["Taurus", "Virgo", "Capricorn", "Pisces"],
        "major_pests_diseases": ["taro_leaf_blight", "root_rot"],
        "notes": "Plant corms on 3rd/4th quarter waning earth signs; thrives in moist, rich soils.",
    },
    "eddoes": {
        "category": "root_tuber",
        "t_base_c": 14.0,
        "kc": 1.10,
        "days_to_harvest": 210,
        "lunar_phase": "waning",
        "preferred_signs": ["Taurus", "Virgo", "Capricorn"],
        "major_pests_diseases": ["taro_leaf_blight", "root_rot"],
        "notes": "Plant on waning earth signs; harvest on dry fire/air signs for storage.",
    },
    "cassava": {
        "category": "root_tuber",
        "t_base_c": 15.0,
        "kc": 0.95,
        "days_to_harvest": 270,
        "lunar_phase": "waning",
        "preferred_signs": ["Taurus", "Virgo", "Capricorn"],
        "major_pests_diseases": ["cassava_mite", "bacterial_blight"],
        "notes": "Plant stem cuttings at 45° angle on 3rd/4th quarter waning earth signs.",
    },
    "yam": {
        "category": "root_tuber",
        "t_base_c": 15.0,
        "kc": 1.05,
        "days_to_harvest": 240,
        "lunar_phase": "waning",
        "preferred_signs": ["Taurus", "Virgo", "Capricorn"],
        "major_pests_diseases": ["anthracnose", "scale_insects"],
        "notes": "Prepare mounds/banks on waning moon; stake vines early.",
    },
    "sweet_potato": {
        "category": "root_tuber",
        "t_base_c": 15.0,
        "kc": 0.95,
        "days_to_harvest": 110,
        "lunar_phase": "waning",
        "preferred_signs": ["Taurus", "Virgo", "Capricorn"],
        "major_pests_diseases": ["sweet_potato_weevil", "scab"],
        "notes": "Plant vine slips on waning earth signs; avoid cracked dry soil where weevils enter.",
    },
    "ginger": {
        "category": "root_tuber",
        "t_base_c": 15.0,
        "kc": 1.00,
        "days_to_harvest": 240,
        "lunar_phase": "waning",
        "preferred_signs": ["Taurus", "Virgo", "Capricorn"],
        "major_pests_diseases": ["rhizome_rot", "shoot_borer"],
        "notes": "Requires well-drained cambered beds and partial shade during dry season.",
    },
    "citrus": {
        "category": "tree_fruiting",
        "t_base_c": 13.0,
        "kc": 0.85,
        "days_to_harvest": 240,
        "lunar_phase": "waxing",
        "preferred_signs": ["Cancer", "Pisces", "Libra"],
        "major_pests_diseases": ["citrus_greening_psyllid", "greasy_spot", "aphids"],
        "notes": "Bud/graft on waxing Cancer/Pisces; prune deadwood on 4th quarter waning Leo/Aries.",
    },
}


TREATMENT_PROTOCOLS: Dict[str, Dict[str, Any]] = {
    "black_pod_rot": {
        "pathogen_type": "fungal (Phytophthora palmivora)",
        "trigger_condition": "Humidity > 85% and leaf wetness > 10 hrs",
        "organic_biocontrol": "Trichoderma harzianum bio-fungicide + frequent removal of infected pods",
        "chemical_active": "Copper Hydroxide or Metalaxyl-M + Mancozeb",
        "phi_days": 14,
        "application_timing": "Early dry morning; never spray within 4 hours of expected rain.",
    },
    "early_late_blight": {
        "pathogen_type": "fungal (Alternaria / Phytophthora)",
        "trigger_condition": "High humidity + cool/wet nights",
        "organic_biocontrol": "Bacillus subtilis + Copper Octanoate soap",
        "chemical_active": "Mancozeb or Azoxystrobin (rotate FRAC groups)",
        "phi_days": 7,
        "application_timing": "Apply preventatively before rain events; prune lower leaves on waning dry sign.",
    },
    "black_sigatoka": {
        "pathogen_type": "fungal (Mycosphaerella fijiensis)",
        "trigger_condition": "Leaf wetness > 8 hrs + warm tropical temperatures",
        "organic_biocontrol": "Horticultural mineral oil + sanitation de-leafing",
        "chemical_active": "Propiconazole or Mancozeb in oil-water emulsion",
        "phi_days": 14,
        "application_timing": "De-leaf spotted leaves on waning dry sign before spraying.",
    },
    "powdery_mildew": {
        "pathogen_type": "fungal (Podosphaera xanthii)",
        "trigger_condition": "Warm days + humid nights without heavy rain wash-off",
        "organic_biocontrol": "Potassium Bicarbonate + Neem Oil (Azadirachtin)",
        "chemical_active": "Sulfur (wettable) or Myclobutanil",
        "phi_days": 3,
        "application_timing": "Late afternoon to avoid leaf scorch from oil/sulfur in midday sun.",
    },
    "anthracnose": {
        "pathogen_type": "fungal (Colletotrichum spp.)",
        "trigger_condition": "Rain splash + warm humid fruit ripening",
        "organic_biocontrol": "Copper Soap + Bacillus amyloliquefaciens",
        "chemical_active": "Azoxystrobin or Chlorothalonil",
        "phi_days": 7,
        "application_timing": "Spray at fruit set and repeat every 10–14 days in wet weather.",
    },
    "whitefly_geminivirus": {
        "pathogen_type": "insect vector (Bemisia tabaci)",
        "trigger_condition": "Hot, dry spells (high VPD)",
        "organic_biocontrol": "Yellow sticky traps + Beauveria bassiana + Neem Oil",
        "chemical_active": "Imidacloprid (soil drench early) or Acetamiprid / Spiromesifen",
        "phi_days": 7,
        "application_timing": "Target underside of leaves during waning moon insect-control window.",
    },
    "diamondback_moth": {
        "pathogen_type": "insect (Plutella xylostella)",
        "trigger_condition": "Warm dry-to-wet transition on brassicas",
        "organic_biocontrol": "Bacillus thuringiensis (Bt kurstaki) + Spinosad",
        "chemical_active": "Chlorantraniliprole or Emamectin Benzoate",
        "phi_days": 3,
        "application_timing": "Spray Bt in late afternoon (UV breaks down Bt in bright sun).",
    },
    "fall_armyworm": {
        "pathogen_type": "insect (Spodoptera frugiperda)",
        "trigger_condition": "Early whorl stage of sweet corn",
        "organic_biocontrol": "Bacillus thuringiensis (Bt) + Azadirachtin directed into whorl",
        "chemical_active": "Spinetoram or Chlorantraniliprole",
        "phi_days": 7,
        "application_timing": "Apply directly into leaf whorl at dawn or dusk when larvae feed.",
    },
    "broad_mite": {
        "pathogen_type": "arachnid (Polyphagotarsonemus latus)",
        "trigger_condition": "Warm humid conditions causing leaf curl on peppers",
        "organic_biocontrol": "Wettable Sulfur + predatory mites (Amblyseius)",
        "chemical_active": "Abamectin or Spiromesifen",
        "phi_days": 7,
        "application_timing": "Spray growing tips thoroughly; repeat in 7 days to break egg cycle.",
    },
    "banana_weevil": {
        "pathogen_type": "insect (Cosmopolites sordidus)",
        "trigger_condition": "Old corm residues and moist mulch around pseudostem base",
        "organic_biocontrol": "Pseudostem pheromone/split-corm traps + Beauveria bassiana",
        "chemical_active": "Fipronil or Oxamyl granular placement at planting",
        "phi_days": 30,
        "application_timing": "Set traps and sanitize old corms during waning moon.",
    },
    "taro_leaf_blight": {
        "pathogen_type": "oomycete (Phytophthora colocasiae)",
        "trigger_condition": "Night temps 20–22°C + >90% relative humidity",
        "organic_biocontrol": "Copper Hydroxide + removal of water-soaked lesions",
        "chemical_active": "Metalaxyl-M + Mancozeb",
        "phi_days": 14,
        "application_timing": "Spray preventatively at onset of heavy wet-season rains.",
    },
    "witches_broom": {
        "pathogen_type": "fungal (Moniliophthora perniciosa)",
        "trigger_condition": "Wet-season flush growth on susceptible cocoa clones",
        "organic_biocontrol": "Sanitation pruning 15–20 cm below brooms + Trichoderma stromaticum",
        "chemical_active": "Copper Oxide protective spray on young pods/flushes",
        "phi_days": 14,
        "application_timing": "Prune brooms on 4th quarter waning dry sign before basidiocarp spore release.",
    },
    "sweet_potato_weevil": {
        "pathogen_type": "insect (Cylas formicarius)",
        "trigger_condition": "Dry soil cracking exposing tubers",
        "organic_biocontrol": "Pheromone traps + Beauveria bassiana + hilling soil over cracks",
        "chemical_active": "Bifenthrin soil barrier at planting",
        "phi_days": 14,
        "application_timing": "Plant clean slips on waning earth sign and keep ridges hilled.",
    },
}


def get_complete_crop_dossier(crop: str, date_str: str) -> Dict[str, Any]:
    """Return complete agronomic, chemical/organic treatment, and MacDonald's Almanac dossier."""
    c = crop.lower().strip().replace(" ", "_")
    info = CROP_CATALOG.get(c)
    if not info:
        return {"status": "error", "message": f"Unknown crop '{crop}'. Available: {sorted(CROP_CATALOG.keys())}"}

    almanac = FullMacDonaldAlmanac.get_full_daily_almanac(date_str)
    astro = almanac.get("astronomical_state", almanac)
    lunar_ok = (astro["is_waxing"] and info["lunar_phase"] == "waxing") or (
        not astro["is_waxing"] and info["lunar_phase"] == "waning"
    )
    sign_ok = astro["zodiac_sign"] in info["preferred_signs"]
    voc = bool(astro.get("is_void_of_course", False))

    treatments = {
        disease: TREATMENT_PROTOCOLS[disease]
        for disease in info["major_pests_diseases"]
        if disease in TREATMENT_PROTOCOLS
    }

    return {
        "status": "ok",
        "crop": c,
        "date": date_str[:10],
        "agronomics": info,
        "almanac_alignment": {
            "phase": astro["phase"],
            "quarter": astro["quarter"],
            "illumination_pct": astro["illumination_pct"],
            "lunar_age_days": astro["lunar_age_days"],
            "zodiac_sign": astro["zodiac_sign"],
            "fertility_class": astro["fertility_class"],
            "declination_trend": astro.get("declination_trend", "Ascending"),
            "lunar_distance": astro.get("lunar_distance", "Mean Distance"),
            "tide_regime": astro.get("tide_regime", ""),
            "is_void_of_course": voc,
            "zodiac_wisdom": almanac.get("zodiac_wisdom", {}),
            "caribbean_farming_tip": almanac.get("caribbean_farming_tip", ""),
            "lunar_phase_match": lunar_ok,
            "zodiac_sign_match": sign_ok,
            "verdict": "VOID_OF_COURSE_HOLD" if voc else ("IDEAL_PLANTING_WINDOW" if (lunar_ok and sign_ok) else ("FAVORABLE_PHASE" if lunar_ok else "WAIT_FOR_PREFERRED_PHASE")),
            "seasonal_advisory": almanac["seasonal_advisory"],
            "best_days_today": almanac["recommended_today"],
        },
        "pest_and_chemical_protocols": treatments,
    }


if __name__ == "__main__":
    print(json.dumps(get_complete_crop_dossier("sweet_pepper", "2026-12-20"), indent=2))
