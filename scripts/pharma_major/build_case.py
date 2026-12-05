"""Build the pharma & diagnostics case (Phase 1 and Phase 2 inputs).

Modelled company: a large European pharmaceuticals and diagnostics group (anonymised).
Company inputs are derived from public disclosures for reporting year 2025 (sales by division,
procurement spend structure, scope 3 inventory by category) and deliberately ROUNDED to two
significant figures so that the case illustrates the method without reproducing one company's
accounts. Emission factors and pathways are public. Everything else is an explicit assumption,
marked ASSUMPTION.

Why the case looks different from a materials-heavy manufacturer
------------------------------------------------------------------
The company publishes no bill of materials. About three quarters of scope 3 sits in
purchased goods and services, a large part of it services. The physical activity data
SIPD normally uses (kg steel per product) does not exist here. The case therefore uses

* procurement spend per CHF of sales as Type I activity (hybrid physical/monetary),
* US EPA supply-chain factors (USEEIO v1.3, kg CO2e per 2022 USD) as Type II factors,
* a split of each factor into the coupled sector where the emission physically occurs
  (supplier electricity, industrial heat, chemical process, ...). This split is what
  links spend to sector pathways in Phase 3.

Usage:  python scripts/pharma_major/build_case.py
"""
from __future__ import annotations

from pathlib import Path

import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared_inputs import ELASTICITY, GRID_2025, REGIONS, SECTOR as SOURCE_SECTOR  # noqa: E402
from shared_inputs import SECTOR_SPLIT as SOURCE_SPLIT, USEEIO, measures, pathways  # noqa: E402

CASE = Path(__file__).resolve().parents[2] / "cases" / "pharma_major"

# ----------------------------------------------------------------------------------------
# 1. Reported base-year data (2025, public disclosures)
# ----------------------------------------------------------------------------------------
SALES_2025 = {"pharma": 48_000, "dx": 14_000}                 # CHF m, rounded
# Small-molecule share of pharma sales, estimated from product-level disclosures. ASSUMPTION.
SM_SHARE_2025 = 0.12
DX_SALES_REGION = {"Europe": 5_000, "North America": 4_500, "Asia & RoW": 4_500}   # rounded
# Procurement spend relative to sales and by region (rounded)
SPEND_RATIO = 0.33                                            # CHF spend per CHF sales
SPEND_REGION = {"Europe": 0.58, "North America": 0.34, "Asia & RoW": 0.08}
# Scope 3 inventory 2025 [t CO2e], rounded to two significant figures
SCOPE3_2025 = {
    "Cat1": 3_800_000, "Cat2": 470_000, "Cat3": 70_000, "Cat4": 230_000, "Cat5": 38_000,
    "Cat6": 110_000, "Cat7": 45_000, "Cat9": 2_400, "Cat11": 190_000, "Cat12": 170_000,
    "Cat15": 28_000,
}
SCOPE3_2022 = 6_400_000   # scope 3 in the target base year 2022, rounded

# ----------------------------------------------------------------------------------------
# 2. Spend structure (ASSUMPTIONS anchored on the reported category split)
# ----------------------------------------------------------------------------------------
# Disclosed group spend mix (rounded): R&D ~18 %, supply chain ~33 %, engineering & facilities
# ~13 %, G&A ~17 %, marketing & sales ~9 %, IT ~10 %; division split ~65/35.
# ASSUMPTION: division-specific category mix that reproduces the group mix
# (pharma more R&D, diagnostics more supply chain).
CATEGORY_MIX = {
    "pharma": {"RnD": 0.22, "SupplyChain": 0.27, "EngFac": 0.14, "GandA": 0.17, "MandS": 0.09, "IT": 0.11},
    "dx":     {"RnD": 0.09, "SupplyChain": 0.43, "EngFac": 0.13, "GandA": 0.17, "MandS": 0.08, "IT": 0.10},
}
DIVISION_SPEND_SHARE = {"pharma": 0.65, "dx": 0.35}
# ASSUMPTION: supply-chain spend intensity by modality relative to the pharma average.
# Small molecules and peptides rely on outsourced API synthesis with high material use.
SC_INTENSITY = {"PH-BIO": 0.90, "PH-SM": 1.60, "PH-PEP": 2.50}

# Commodity mix within each spend category (USEEIO NAICS codes). ASSUMPTION.
COMMODITY_MIX = {
    ("SupplyChain", "PH-BIO"): {"325412": .25, "325414": .25, "325998": .15, "325199": .05,
                                "326199": .15, "327213": .10, "322212": .05},
    ("SupplyChain", "PH-SM"):  {"325412": .30, "325199": .35, "325998": .15, "326199": .05,
                                "327213": .05, "322212": .10},
    ("SupplyChain", "PH-PEP"): {"325412": .30, "325199": .50, "325998": .10, "327213": .05,
                                "326199": .05},
    ("SupplyChain", "DX"):     {"334516": .30, "325413": .25, "326199": .25, "334510": .05,
                                "322212": .05, "325998": .10},
    ("RnD", "*"):    {"541714": .60, "541380": .20, "621511": .10, "326199": .10},
    ("EngFac", "*"): {"236220": .50, "333249": .30, "333415": .10, "561210": .10},
    ("GandA", "*"):  {"541611": .40, "561110": .20, "561320": .15, "561210": .15, "721110": .10},
    ("MandS", "*"):  {"541810": .60, "541613": .40},
    ("IT", "*"):     {"541512": .30, "541511": .30, "518210": .40},
}
# Engineering & facilities: capital goods (Cat 2) except facility services (Cat 1)
CAT2_CODES = {"236220", "333249", "333415"}

# Type II factors (USEEIO v1.3, kg CO2e per 2022 USD) and their coupled-sector split come from
# the shared library: data/type2/useeio_v13.csv and data/type2/useeio_sector_split.csv.
CHF_TO_USD2022 = 1.09  # ASSUMPTION: 2025 CHF -> 2025 USD (~1.20) deflated to 2022 USD (~0.91)

# Grid intensity for the installed base of diagnostic instruments: data/type2/grid_2025.csv (shared).

# Smaller categories: intensity per CHF m of sales, calibrated to the reported values.
# ASSUMPTION: diagnostics ships heavier, temperature-controlled goods -> 2x freight intensity.
MINOR = {
    "Cat4":  ("Upstream freight (Cat 4)", "Freight", {"pharma": 1.0, "dx": 2.0}),
    "Cat9":  ("Downstream freight (Cat 9)", "Freight", {"pharma": 0.0, "dx": 1.0}),
    "Cat6":  ("Business travel (Cat 6)", "Aviation", {"pharma": 1.0, "dx": 1.0}),
    "Cat3":  ("Fuel- and energy-related (Cat 3)", "Own-energy upstream", {"pharma": 1.0, "dx": 1.0}),
    "Cat5":  ("Operational waste (Cat 5)", "Waste treatment", {"pharma": 1.0, "dx": 1.0}),
    "Cat12": ("End-of-life of sold products (Cat 12)", "Waste treatment", {"pharma": 1.0, "dx": 2.0}),
    "Cat7":  ("Employee commuting (Cat 7)", "Commuting", {"pharma": 1.0, "dx": 1.0}),
    "Cat15": ("Investments (Cat 15)", "Investments", {"pharma": 1.0, "dx": 1.0}),
}

# ----------------------------------------------------------------------------------------
# 3. Portfolio scenarios (Phase 2), sales in CHF m at constant 2025 prices. ASSUMPTIONS
#    anchored on company guidance: pharma growth through 2030 with launches offsetting
#    generic erosion; diagnostics mid-to-high single-digit growth ambition; obesity
#    pipeline (injectable peptides and an oral small molecule) launching from ~2028.
# ----------------------------------------------------------------------------------------
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
PHARMA_GROWTH = {   # annual growth per 5-year period
    "Reference":            [0.04, 0.025, 0.02, 0.015, 0.015],
    "Obesity breakthrough": [0.06, 0.04, 0.02, 0.015, 0.015],
    "Erosion":              [0.01, 0.00, 0.00, 0.01, 0.01],
}
DX_GROWTH = {
    "Reference":            [0.05, 0.04, 0.03, 0.03, 0.03],
    "Obesity breakthrough": [0.05, 0.04, 0.03, 0.03, 0.03],
    "Erosion":              [0.02, 0.02, 0.02, 0.02, 0.02],
}
MODALITY_SHARE = {  # (small molecule, peptide) share of pharma sales at each waypoint
    "Reference":            [(.12, .00), (.14, .02), (.18, .05), (.18, .06), (.18, .07), (.18, .07)],
    "Obesity breakthrough": [(.12, .00), (.15, .05), (.20, .15), (.20, .16), (.20, .16), (.20, .16)],
    "Erosion":              [(.12, .00), (.13, .01), (.14, .02), (.14, .02), (.14, .02), (.14, .02)],
}

# Spend elasticity: activity grows with (sales_t / sales_2025)^elasticity. ASSUMPTION, shared
# defaults in data/elasticity.csv. Direct, volume-driven spend scales one-to-one with sales;
# overhead spend grows slower (operating leverage). Weighted over the spend mix about 0.85.

# ----------------------------------------------------------------------------------------
# 4. Phase 3: sector pathways (fraction of the 2025 factor), three bundled scenario sets
#    named after the IEA WEO 2025 scenarios they are anchored on:
#    "Net-Zero" (NZE), "Stated policies" (STEPS), "Current policies" (CPS).
#    Anchors (public): power sector net zero in advanced economies by 2035 and globally by
#    2040 (NZE); global grid intensity -3.7 %/a to 2030 (IEA Electricity 2026); renewables
#    share >50 % by 2035, two thirds by 2050 (STEPS); EU power emissions -11 %/a (near term);
#    light-industry emissions -6 %/a to 2030 in NZE vs -1.6 %/a in the past decade;
#    chemicals -18 % by 2030 vs 2022 and 93 % near-zero production by 2050 (NZE), intensity
#    flat at ~1.3 t/t in recent years; industry -95 % by 2050 (NZE); energy CO2 flat ~40 Gt
#    to 2050 (CPS), 35 Gt mid-2030s and <30 Gt 2050 (STEPS), halved by 2035 (NZE).
#    Translation of these anchors into regional fractions: ASSUMPTION (author construction).
# ----------------------------------------------------------------------------------------
# Pathway fractions (region-specific for electricity, global otherwise): data/type3/pathways.csv.
PW_SECTORS = ["Supplier electricity", "Use-phase electricity", "Industrial heat & fuels",
              "Chemical process & feedstock", "Freight", "Steel & cement", "Waste treatment", "Other upstream"]

# Type IV measures, relative to the 2025 (Type II) factor of each activity. ASSUMPTIONS.
# Supplier SBT programme: suppliers with science-based targets deliver 1.5 C-aligned scope 1
# reductions (-4.2 %/a), switch to renewable electricity fast, and cut their own scope 3 at
# the well-below-2 C rate (-2.5 %/a). Coverage alpha = share of supplier emissions with SBTs.
# Measure definitions: data/type4/measures.csv (shared library).
MEASURES = ["SBT-E", "SBT-H", "SBT-P", "SBT-F", "SBT-M", "SBT-O", "MODAL", "LCC", "CIRC", "EFF"]
SBT_COVERAGE = [(2025, .49), (2029, .70), (2035, .85), (2040, .90), (2050, .90)]  # 2025 and 2029 disclosed (rounded)
RAMPS = {  # coverage share of the other measures, waypoints
    "MODAL": [(2026, .05), (2030, .30), (2035, .50), (2050, .50)],
    "LCC":   [(2026, .05), (2030, .30), (2035, .60), (2050, .80)],
    "CIRC":  [(2026, .05), (2030, .30), (2035, .50), (2050, .70)],
    "EFF":   [(2026, .02), (2030, .25), (2035, .70), (2040, .90), (2050, .90)],
}
SBT_SECTORS = ["SBT-E", "SBT-H", "SBT-P", "SBT-F", "SBT-M", "SBT-O"]  # list: deterministic row order
# procurement leverage L and technology readiness R per sector (Asia & RoW: lower leverage)
PRIORITY = {
    "Supplier electricity": (0.6, 0.9), "Industrial heat & fuels": (0.5, 0.6),
    "Chemical process & feedstock": (0.3, 0.4), "Freight": (0.7, 0.7), "Steel & cement": (0.4, 0.5),
    "Waste treatment": (0.6, 0.7), "Use-phase electricity": (0.5, 0.8), "Other upstream": (0.2, 0.3),
}

TARGETS = [
    # Company's validated SBTi V1 set (2022 base year), expressed for the modelled scope 3
    {"name": "Company 2045 (-90% vs 2022)", "horizon": "long-term", "method": "absolute",
     "base_value": SCOPE3_2022, "reduction": 0.90, "target_year": 2045,
     "note": "validated long-term target, scope 1-3, 2022 base year"},
    # CNZS V2.0 overarching scope 3 target: base year = latest year, 5-year target,
    # linear to <=10 % residual by the net-zero year
    {"name": "CNZS V2 overarching, NZ 2045", "horizon": "near-term", "method": "linear_residual",
     "residual": 0.10, "net_zero_year": 2045, "target_year": 2030,
     "note": "net-zero year of the company"},
    {"name": "CNZS V2 overarching, NZ 2050", "horizon": "near-term", "method": "linear_residual",
     "residual": 0.10, "net_zero_year": 2050, "target_year": 2030,
     "note": "latest net-zero year allowed"},
    # SBTi V1 cross-sector absolute contraction, 1.5 C (4.2 %/a) from 2020 reference year
    {"name": "V1 ACA 1.5C", "horizon": "near-term", "method": "aca", "rate": 0.042,
     "reference_year": 2020, "target_year": 2030, "note": "for comparison only"},
]


def _growth_path(g: list[float], start: float) -> list[float]:
    vals = [start]
    for rate in g:
        vals.append(vals[-1] * (1 + rate) ** 5)
    return vals


def main() -> None:
    CASE.mkdir(parents=True, exist_ok=True)
    w = lambda df, name: df.to_csv(CASE / name, index=False)

    products = [("PH-BIO", "Pharma", "biologics"), ("PH-SM", "Pharma", "small molecules"),
                ("PH-PEP", "Pharma", "peptides & oligonucleotides"), ("DX", "Diagnostics", "all customer areas"),
                ("DX-IB", "Diagnostics", "installed instrument base (use phase proxy)")]
    w(pd.DataFrame(products, columns=["product", "variant", "description"]), "products.csv")

    # ---- spend per CHF m sales, by product and procurement category ---------------------
    spend_total = SPEND_RATIO * sum(SALES_2025.values())     # CHF m spend 2025 (scaled with sales)
    div_spend = {d: spend_total * s for d, s in DIVISION_SPEND_SHARE.items()}
    sales_sm = SALES_2025["pharma"] * SM_SHARE_2025
    sales_bio = SALES_2025["pharma"] - sales_sm
    # normalise modality supply-chain intensity so that the pharma total is preserved
    sc_pharma = div_spend["pharma"] * CATEGORY_MIX["pharma"]["SupplyChain"]
    k = sc_pharma / (sales_bio * SC_INTENSITY["PH-BIO"] + sales_sm * SC_INTENSITY["PH-SM"])
    per_unit: dict[str, dict[str, float]] = {}
    for p in ["PH-BIO", "PH-SM", "PH-PEP", "DX"]:
        div = "dx" if p == "DX" else "pharma"
        sales = SALES_2025[div]
        cat_spend = {c: div_spend[div] * s / sales for c, s in CATEGORY_MIX[div].items()}  # per CHF m sales
        if div == "pharma":
            cat_spend["SupplyChain"] = k * SC_INTENSITY[p]
        per_unit[p] = cat_spend

    # ---- activities: (spend category x commodity x emitting sector) -----------------------
    acts, bom, t2 = [], [], []
    for p, cats in per_unit.items():
        for cat, spend in cats.items():
            mix = COMMODITY_MIX.get((cat, p)) or COMMODITY_MIX[(cat, "*")]
            for code, share in mix.items():
                scope_cat = "Cat2" if (cat == "EngFac" and code in CAT2_CODES) else "Cat1"
                for src, s in SOURCE_SPLIT[code].items():
                    act = f"{scope_cat}|{cat}|{code}|{src}"
                    bom.append((p, act, spend * share * 1e6))                 # CHF per CHF m sales
                    acts.append((act, SOURCE_SECTOR[src], "CHF", "supply", scope_cat, cat, code,
                                 USEEIO[code][0], ELASTICITY[cat]))
                    t2.append((act, USEEIO[code][1] * s * CHF_TO_USD2022))
    acts = pd.DataFrame(acts, columns=["activity", "sector", "unit", "stage", "scope3_category",
                                       "spend_category", "naics", "commodity", "elasticity"]).drop_duplicates("activity")
    bom = pd.DataFrame(bom, columns=["product", "activity", "amount"]).groupby(
        ["product", "activity"], as_index=False)["amount"].sum()
    t2 = pd.DataFrame(t2, columns=["activity", "ef"]).drop_duplicates("activity")

    # ---- calibrate Cat 1 and Cat 2 to the reported inventory ------------------------------
    sales_unit = {"PH-BIO": sales_bio, "PH-SM": sales_sm, "PH-PEP": 0.0, "DX": SALES_2025["dx"]}
    est = bom.merge(t2, on="activity").merge(acts[["activity", "scope3_category"]], on="activity")
    est["e"] = est["amount"] * est["ef"] * est["product"].map(sales_unit)
    raw = est.groupby("scope3_category")["e"].sum()
    calib = {c: SCOPE3_2025[c] * 1e3 / raw[c] for c in ("Cat1", "Cat2")}
    t2 = t2.merge(acts[["activity", "scope3_category"]], on="activity")
    t2["ef"] = t2["ef"] * t2["scope3_category"].map(calib)

    # ---- minor categories: intensity per CHF m sales, calibrated -------------------------
    extra_acts, extra_bom, extra_t2 = [], [], []
    for cat, (label, sector, weight) in MINOR.items():
        act = f"{cat}|{label}"
        extra_acts.append((act, sector, "CHF m sales", "supply", cat, "", "", label, ELASTICITY[cat]))
        denom = sum(weight["dx" if p == "DX" else "pharma"] * sales_unit[p] for p in sales_unit)
        ef = SCOPE3_2025[cat] * 1e3 / denom
        for p in sales_unit:
            wgt = weight["dx" if p == "DX" else "pharma"]
            if wgt:
                extra_bom.append((p, act, wgt))
        extra_t2.append((act, ef, cat))

    # ---- use phase: annual electricity of installed diagnostic instruments (Cat 11) -------
    kwh_per_chfm = SCOPE3_2025["Cat11"] * 1e3 / sum(DX_SALES_REGION[r] * GRID_2025[r] for r in REGIONS)
    extra_acts.append(("Cat11|Instrument electricity", "Use-phase electricity", "kWh", "use", "Cat11", "", "",
                       "Electricity of installed diagnostic instruments", 1.0))
    use = pd.DataFrame([("DX-IB", "Cat11|Instrument electricity", kwh_per_chfm, 1, 1.0)],
                       columns=["product", "activity", "intensity", "lifetime_service", "utility_factor"])

    acts = pd.concat([acts, pd.DataFrame(extra_acts, columns=acts.columns)], ignore_index=True)
    bom = pd.concat([bom, pd.DataFrame(extra_bom, columns=bom.columns)], ignore_index=True)
    t2 = pd.concat([t2, pd.DataFrame(extra_t2, columns=t2.columns)], ignore_index=True)

    type2 = [(a, "*", ef, 1.0, "kg CO2e/CHF" if "|" in a and not a.startswith(("Cat11",)) else "", "")
             for a, ef in zip(t2["activity"], t2["ef"])]
    type2 = pd.DataFrame(type2, columns=["activity", "region", "specific_ef", "utilisation_factor", "unit", "source"])
    type2.loc[type2["activity"].str.contains(r"\|\d{6}\|"), "source"] = "USEEIO v1.3 x source split x calibration"
    type2.loc[type2["activity"].str.startswith(tuple(MINOR)), "unit"] = "kg CO2e per CHF m sales"
    type2.loc[type2["activity"].str.startswith(tuple(MINOR)), "source"] = "calibrated to reported category"
    grid = pd.DataFrame([("Cat11|Instrument electricity", r, GRID_2025[r], 1.0, "kg CO2e/kWh",
                          "regional grid average 2025 (rounded)") for r in REGIONS], columns=type2.columns)
    type2 = pd.concat([type2, grid], ignore_index=True)

    w(acts, "activities.csv")
    w(bom, "bom.csv")
    w(use, "use_phase.csv")
    w(type2, "type2_factors.csv")

    # ---- volumes: sales per product, split to regions ------------------------------------
    rows = []
    spend_share = {r: v / sum(SPEND_REGION.values()) for r, v in SPEND_REGION.items()}
    dx_share = {r: v / sum(DX_SALES_REGION.values()) for r, v in DX_SALES_REGION.items()}
    for scen in PHARMA_GROWTH:
        ph = _growth_path(PHARMA_GROWTH[scen], SALES_2025["pharma"])
        dx = _growth_path(DX_GROWTH[scen], SALES_2025["dx"])
        for i, y in enumerate(YEARS):
            sm, pep = MODALITY_SHARE[scen][i]
            sales = {"PH-BIO": ph[i] * (1 - sm - pep), "PH-SM": ph[i] * sm, "PH-PEP": ph[i] * pep, "DX": dx[i]}
            for p, s in sales.items():
                for r in REGIONS:          # supply-chain activities: supplier (spend) region
                    rows.append((scen, r, y, p, s * spend_share[r]))
            for r in REGIONS:              # use phase: where the instruments are installed
                rows.append((scen, r, y, "DX-IB", dx[i] * dx_share[r]))
    w(pd.DataFrame(rows, columns=["portfolio_scenario", "region", "year", "product", "volume"]), "volumes.csv")

    # ---- Phase 3: pathways, measures, commitments, priority inputs --------------------------
    w(pathways(PW_SECTORS), "pathways.csv")
    w(measures(MEASURES), "measures.csv")

    cm = []
    for m in SBT_SECTORS:
        for r in REGIONS:
            cm += [(m, r, y, y, None, s) for y, s in SBT_COVERAGE]
    for m, pts in RAMPS.items():
        for r in REGIONS:
            cm += [(m, r, y, y, None, s) for y, s in pts]
    w(pd.DataFrame(cm, columns=["measure", "region", "year_start", "year_end", "quantity", "share"]), "commitments.csv")

    pr = [(s, r, l * (0.6 if r == "Asia & RoW" else 1.0), rd) for s, (l, rd) in PRIORITY.items() for r in REGIONS]
    w(pd.DataFrame(pr, columns=["sector", "region", "leverage", "readiness"]), "priority_inputs.csv")

    # calibration report
    rep = pd.DataFrame({"category": list(calib), "factor": list(calib.values()),
                        "uncalibrated_t": [raw[c] / 1e3 for c in calib]})
    w(rep, "_calibration.csv")
    print(f"spend 2025 est.: CHF {spend_total / 1e3:.1f} bn; calibration factors: "
          + ", ".join(f"{c} {v:.2f}" for c, v in calib.items()))
    print(f"instrument electricity: {kwh_per_chfm:,.0f} kWh per CHF m Dx sales per year")


if __name__ == "__main__":
    main()
