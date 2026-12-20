from macdonald_almanac import FullMacDonaldAlmanac
from caribbean_agronomy_db import CROP_CATALOG, TREATMENT_PROTOCOLS, get_complete_crop_dossier

def test_full_macdonald_almanac():
    alm = FullMacDonaldAlmanac.get_full_daily_almanac("2026-12-20")
    assert alm["zodiac_sign"] in {
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    }
    assert "best_days_matrix" in alm and len(alm["best_days_matrix"]) >= 10
    assert "seasonal_advisory" in alm

def test_all_crops_and_treatments():
    assert len(CROP_CATALOG) >= 24
    for crop in CROP_CATALOG:
        dossier = get_complete_crop_dossier(crop, "2026-12-20")
        assert dossier["status"] == "ok"
        assert "almanac_alignment" in dossier
        for disease, proto in dossier["pest_and_chemical_protocols"].items():
            assert "phi_days" in proto and isinstance(proto["phi_days"], int)
            assert "organic_biocontrol" in proto and "chemical_active" in proto
