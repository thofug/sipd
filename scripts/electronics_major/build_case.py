"""Build the consumer electronics case (all five phases).

Modelled company: a large US consumer electronics group (anonymised) selling smartphones,
personal computers, tablets and wearables, plus services. Company inputs come from public
disclosures for fiscal year 2025 (annual report: net sales by product line and region;
environmental report: footprint by life-cycle stage, supplier clean-energy reduction, use-phase
matching; product environmental reports: per-device footprints and their split into production,
transport, use and end of life). They are ROUNDED to two significant figures. Unit volumes are
not disclosed by the company; they come from public market-research estimates (rounded).
Everything else is an ASSUMPTION.

Base-year convention (decided at the Phase 1-2 checkpoint)
----------------------------------------------------------
The Type II baseline is the footprint BEFORE the company's two clean-electricity programmes:

* Manufacturing: reported net (≈ 8.2 Mt) + supplier clean-energy reduction (≈ 24 Mt) = ≈ 32 Mt.
  The company publishes this gross figure itself. The supplier clean-energy programme becomes a
  Type IV measure with a 2025 coverage alpha that reproduces the reported net figure.
* Use phase: gross (≈ 4.9 Mt, before matching customer charging with renewable electricity).
  The matching becomes a Type IV measure with its 2025 coverage.
* Other company programmes (process-gas abatement, recycled and low-carbon materials, supplier
  efficiency) are reported only as avoided emissions against counterfactuals, not as a gross
  figure. They stay inside the Type II factors; only their further expansion is Type IV.

So 2025 active emissions = reported inventory (≈ 15.3 Mt); 2025 Type II = ≈ 40 Mt.

How the 32 Mt splits into electricity and the rest (ASSUMPTION)
---------------------------------------------------------------
The company does not publish the split. The case takes the product reports' share of production
electricity in the net footprint (about a third) and applies it to the reported net figure. The
clean-energy reduction is added to the electricity part only. This implies that, in the company's
inventory accounting, about 95 % of supplier electricity for its production was already covered
by clean electricity in 2025. The product reports state 35-55 % for individual products; the two
accountings differ (see the write-up).

Usage:  python scripts/electronics_major/build_case.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared_inputs import ELASTICITY, GRID_2025, REGIONS, SECTOR, measures, pathways  # noqa: E402

CASE = Path(__file__).resolve().parents[2] / "cases" / "electronics_major"

# ----------------------------------------------------------------------------------------
# 1. Reported base-year data (fiscal 2025, public disclosures, rounded to 2 s.f.)
# ----------------------------------------------------------------------------------------
# Footprint by life-cycle stage [t CO2e], market-based, as reported (net of the company's
# clean-electricity programmes)
REPORTED_2025 = {
    "manufacturing": 8_200_000,   # product manufacturing (purchased goods, Cat 1)
    "transport": 2_400_000,       # product transport, upstream and downstream (Cat 4 + 9)
    "use": 4_100_000,             # use of sold products (Cat 11), net of clean-energy matching
    "eol": 70_000,                # end-of-life processing (Cat 12)
    "Cat6": 200_000,              # business travel
    "Cat7": 150_000,              # employee commute incl. work from home
    "Cat3": 160_000,              # fuel- and energy-related activities
}
SUPPLIER_CLEAN_ENERGY_REDUCTION = 24_000_000   # t, verified reduction of manufacturing emissions
USE_GROSS_2025 = 4_900_000        # t, use phase before clean-energy matching (verified)
BASE_2015 = 38_000_000_000        # kg, gross footprint 2015 (company target base year)

# Net sales fiscal 2025, USD m (rounded)
SALES_2025 = {"phones": 210_000, "computers": 34_000, "tablets": 28_000, "wearables": 36_000,
              "services": 110_000}
# Sales by region from segment reporting: Americas 43 %, Europe incl. India/Middle East/Africa
# 27 %, Greater China, Japan and Rest of Asia Pacific 30 %. ASSUMPTION: a fifth of the Europe
# segment (India, Middle East, Africa) is moved to Asia & RoW; Latin America stays in North America.
SALES_REGION = {"North America": 0.43, "Europe": 0.21, "Asia & RoW": 0.36}
# Supplier region: final assembly and most components in China, Taiwan, Korea, Japan, Vietnam,
# India. ASSUMPTION.
SUPPLY_REGION = {"Europe": 0.02, "North America": 0.05, "Asia & RoW": 0.93}

# Unit shipments fiscal 2025, million devices. Not disclosed by the company; public market
# research estimates for calendar 2025, shifted to the fiscal year (Oct-Sep), rounded. ASSUMPTION.
UNITS_2025 = {"phones": 240, "computers": 26, "tablets": 55, "watches": 35, "earbuds": 80}
PHONE_MIX_2025 = {"PHN-STD": 0.50, "PHN-PRO": 0.50, "PHN-FOLD": 0.0}   # ASSUMPTION

# Per-device footprint [kg CO2e] and life-cycle split, from the product environmental reports
# (typical configuration of current models, rounded): production, transport, use, end of life.
# Foldable: first model launched after the base year (public report, 2026).
# Watch and earbud splits: ASSUMPTION (reports give totals only for the configurations used).
DEVICES = {
    #            family       kg   prod   trans  use    eol   use years
    "PHN-STD":  ("phones",    55, .775, .040, .180, .005, 3),
    "PHN-PRO":  ("phones",    75, .795, .040, .160, .005, 3),
    "PHN-FOLD": ("phones",    95, .815, .040, .140, .005, 3),
    "CMP":      ("computers", 170, .705, .030, .260, .005, 4),
    "TAB":      ("tablets",   85, .740, .080, .175, .005, 4),
    "WCH":      ("watches",    9, .800, .080, .115, .005, 3),
    "EAR":      ("earbuds",    6, .780, .120, .095, .005, 3),
}
LABEL = {"PHN-STD": "Smartphone, standard", "PHN-PRO": "Smartphone, pro", "PHN-FOLD": "Smartphone, foldable",
         "CMP": "Personal computer (laptops and desktops)", "TAB": "Tablet", "WCH": "Smartwatch",
         "EAR": "Wireless earbuds", "CORP": "Corporate operations (per USD m net sales)",
         "MEM": "Additional memory and storage per device (per 100 GB-equivalent)"}
VARIANT = {"PHN-STD": "Smartphone", "PHN-PRO": "Smartphone", "PHN-FOLD": "Smartphone", "CMP": "Computer",
           "TAB": "Tablet", "WCH": "Wearable", "EAR": "Wearable", "CORP": "Corporate", "MEM": "Content"}
# The reports evaluate the US configuration; use-phase kWh are derived with the US grid factor.
GRID_PER = GRID_2025["North America"]

# ----------------------------------------------------------------------------------------
# 2. Production footprint: components and coupled sectors (ASSUMPTIONS)
# ----------------------------------------------------------------------------------------
# Share of production emissions per component. Informed by public LCA studies (integrated
# circuits 50-68 % of smartphone production in component-level studies; display and mainboard
# the next largest in laptop studies) and by the reports' split into production electricity
# (about a third of production) and materials and process emissions.
COMPONENTS = {
    "phones":    {"IC": .45, "DSP": .15, "PCB": .10, "BAT": .05, "ENC": .10, "MOD": .07, "ASM": .08},
    "computers": {"IC": .45, "DSP": .18, "PCB": .08, "BAT": .04, "ENC": .15, "MOD": .03, "ASM": .07},
    "tablets":   {"IC": .38, "DSP": .25, "PCB": .08, "BAT": .05, "ENC": .14, "MOD": .03, "ASM": .07},
    "watches":   {"IC": .45, "DSP": .10, "PCB": .12, "BAT": .05, "ENC": .10, "MOD": .08, "ASM": .10},
    "earbuds":   {"IC": .50, "DSP": .00, "PCB": .15, "BAT": .08, "ENC": .05, "MOD": .12, "ASM": .10},
}
COMPONENT_LABEL = {"IC": "Integrated circuits", "DSP": "Display", "PCB": "Boards and passives",
                   "BAT": "Battery", "ENC": "Enclosure", "MOD": "Camera and other modules",
                   "ASM": "Final assembly and packaging", "MEM": "Memory and storage (additional)"}
# Where the emissions of each component occur (codes as in data/sectors.csv):
# E supplier electricity, G semiconductor & display process gases (F-GHG, N2O), P chemical
# process & feedstock, H industrial heat & fuels, A aluminium, O other upstream (metals mining
# and refining, paper, residual), F upstream freight.
COMPONENT_SPLIT = {
    "IC":  dict(E=.38, G=.22, P=.25, H=.05, O=.08, F=.02),
    "DSP": dict(E=.32, G=.30, P=.18, H=.12, O=.06, F=.02),
    "PCB": dict(E=.28, P=.25, H=.12, O=.32, F=.03),
    "BAT": dict(E=.25, P=.28, H=.17, O=.27, F=.03),
    "ENC": dict(A=.60, E=.12, H=.15, O=.10, F=.03),
    "MOD": dict(E=.30, P=.25, H=.12, O=.30, F=.03),
    "ASM": dict(E=.55, H=.10, O=.30, F=.05),
}
COMPONENT_SPLIT["MEM"] = COMPONENT_SPLIT["IC"]
# Product transport: mostly air freight by emissions (ocean shipping is at least 95 % lower
# per unit according to the company). ASSUMPTION.
TRANSPORT_SPLIT = {"R": 0.85, "F": 0.15}

# Additional memory and storage: the reports show +6 to +10 kg CO2e per extra 256 GB between
# storage configurations of the same smartphone, i.e. about 3 kg per 100 GB (net, production).
MEM_KG_PER_100GB = 3.0

# Corporate operations: intensity per USD m net sales, calibrated to the reported values.
MINOR = {
    "Cat6": ("Business travel (Cat 6)", "Aviation"),
    "Cat7": ("Employee commuting and work from home (Cat 7)", "Commuting"),
    "Cat3": ("Fuel- and energy-related (Cat 3)", "Own-energy upstream"),
}

# ----------------------------------------------------------------------------------------
# 3. Portfolio scenarios (Phase 2). Annual unit growth per 5-year period from 2025 and the
#    smartphone tier mix at each waypoint. ASSUMPTIONS anchored on public market outlooks
#    (mature smartphone market with low single-digit growth, record premium share, memory
#    shortages in 2026, foldable launch in 2026; services growing faster than hardware).
# ----------------------------------------------------------------------------------------
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
_REF = {"phones": [.010, .005, .005, 0, 0], "computers": [.025, .015, .010, .010, .010],
        "tablets": [.005, 0, 0, 0, 0], "watches": [.010, .010, .005, .005, .005],
        "earbuds": [.010, .010, .005, .005, .005], "services": [.08, .05, .04, .03, .03]}
GROWTH = {
    "Reference": _REF,
    "Premium upgrade": {
        "phones": [.025, .010, .005, .005, .005], "computers": [.040, .020, .015, .010, .010],
        "tablets": [.010, .005, 0, 0, 0], "watches": [.020, .015, .010, .005, .005],
        "earbuds": [.020, .015, .010, .005, .005], "services": [.08, .05, .04, .03, .03]},
    "Longevity": {
        "phones": [-.015, -.010, -.005, 0, 0], "computers": [0, 0, 0, 0, 0],
        "tablets": [-.010, -.005, 0, 0, 0], "watches": [0, 0, 0, 0, 0],
        "earbuds": [0, 0, 0, 0, 0], "services": [.10, .06, .04, .03, .03]},
    "AI devices": _REF,   # same devices as Reference, more memory and storage per device
}
_REF_MIX = [(.50, .50, 0), (.45, .50, .05), (.40, .50, .10), (.40, .50, .10), (.40, .50, .10), (.40, .50, .10)]
PHONE_MIX = {  # (standard, pro, foldable) at each waypoint
    "Reference":       _REF_MIX,
    "Premium upgrade": [(.50, .50, 0), (.35, .50, .15), (.30, .45, .25), (.30, .45, .25), (.30, .45, .25), (.30, .45, .25)],
    "Longevity":       [(.50, .50, 0), (.50, .48, .02), (.50, .47, .03), (.50, .47, .03), (.50, .47, .03), (.50, .47, .03)],
    "AI devices":      _REF_MIX,
}
# AI devices: extra memory and storage per device vs 2025 configurations, GB-equivalent
# (NAND-equivalent; extra DRAM counted at its higher footprint per GB). ASSUMPTION.
EXTRA_GB = {"phones": [0, 256, 512, 768, 768, 768], "computers": [0, 512, 1024, 1536, 1536, 1536],
            "tablets": [0, 256, 512, 768, 768, 768], "watches": [0] * 6, "earbuds": [0] * 6}
# Relative price per smartphone tier (standard = 1), used only to project net sales for the
# corporate overhead driver. ASSUMPTION.
PHONE_PRICE = {"PHN-STD": 1.0, "PHN-PRO": 1.5, "PHN-FOLD": 2.6}

# ----------------------------------------------------------------------------------------
# 4. Phase 3: pathways from the shared library (data/type3/pathways.csv). Electricity,
#    chemicals, heat, freight, other upstream and waste are the same rows as in case 1; air
#    freight, process gases and aluminium were added for this case.
# ----------------------------------------------------------------------------------------
PW_SECTORS = ["Supplier electricity", "Use-phase electricity", "Industrial heat & fuels",
              "Chemical process & feedstock", "Freight", "Waste treatment", "Other upstream",
              "Air freight", "Semiconductor & display process gases", "Aluminium"]

# Type IV: measure definitions from data/type4/measures.csv; coverage alpha here (company).
MEASURES = ["CEP-RE", "UCE-RE", "FGAS-90", "ALU-LC", "AIR-SEA"]
RE_RATIO = float(measures(["CEP-RE"])["specific_ef"].iloc[0])   # renewable vs grid, life cycle
# CEP-RE: the supplier code requires 100 % renewable electricity for the company's production
# before 2030. 2025 coverage is derived in main(). UCE-RE: the company plans to match all
# customer charging with renewable electricity by 2030; 2025 coverage derived in main().
# Others: ASSUMPTIONS. Process gases: all display suppliers committed to >= 90 % abatement by
# 2030; semiconductor suppliers partly; the residual in the base already reflects past
# abatement. Aluminium: enclosures already mostly recycled; ramp for the remaining primary.
# Air-to-sea: limited by launch-time logistics.
RAMPS = {
    "FGAS-90": [(2025, 0.0), (2030, 0.60), (2035, 0.80), (2050, 0.80)],
    "ALU-LC":  [(2025, 0.0), (2030, 0.50), (2035, 0.80), (2050, 0.80)],
    "AIR-SEA": [(2025, 0.0), (2030, 0.30), (2035, 0.50), (2050, 0.50)],
}
# procurement leverage L and technology readiness R per sector (company with very high
# leverage over its direct suppliers, less over materials and logistics markets). ASSUMPTION.
PRIORITY = {
    "Supplier electricity": (0.9, 0.9), "Use-phase electricity": (0.8, 0.9),
    "Semiconductor & display process gases": (0.8, 0.7), "Aluminium": (0.8, 0.8),
    "Air freight": (0.7, 0.5), "Freight": (0.6, 0.6), "Chemical process & feedstock": (0.4, 0.4),
    "Industrial heat & fuels": (0.5, 0.5), "Other upstream": (0.3, 0.4), "Waste treatment": (0.5, 0.7),
}


def _path(rates: list[float], start: float) -> list[float]:
    vals = [start]
    for r in rates:
        vals.append(vals[-1] * (1 + r) ** 5)
    return vals


def units(scen: str) -> dict[str, list[float]]:
    """Million devices per product at each waypoint (MEM: million 100 GB-equivalents)."""
    out = {}
    ph = _path(GROWTH[scen]["phones"], UNITS_2025["phones"])
    for i, p in enumerate(["PHN-STD", "PHN-PRO", "PHN-FOLD"]):
        out[p] = [ph[k] * PHONE_MIX[scen][k][i] for k in range(len(YEARS))]
    for p, fam in [("CMP", "computers"), ("TAB", "tablets"), ("WCH", "watches"), ("EAR", "earbuds")]:
        out[p] = _path(GROWTH[scen][fam], UNITS_2025[fam])
    fam_units = {"phones": ph, "computers": out["CMP"], "tablets": out["TAB"], "watches": out["WCH"],
                 "earbuds": out["EAR"]}
    extra = EXTRA_GB if scen == "AI devices" else {f: [0] * len(YEARS) for f in EXTRA_GB}
    out["MEM"] = [sum(fam_units[f][k] * extra[f][k] / 100 for f in extra) for k in range(len(YEARS))]
    return out


def net_sales(scen: str, u: dict[str, list[float]]) -> list[float]:
    """Net sales in USD m at constant 2025 prices."""
    std_price = SALES_2025["phones"] / sum(UNITS_2025["phones"] * PHONE_MIX_2025[p] * PHONE_PRICE[p]
                                           for p in PHONE_PRICE)
    wear_price = SALES_2025["wearables"] / (UNITS_2025["watches"] + UNITS_2025["earbuds"])
    serv = _path(GROWTH[scen]["services"], SALES_2025["services"])
    out = []
    for k in range(len(YEARS)):
        s = sum(u[p][k] * std_price * PHONE_PRICE[p] for p in PHONE_PRICE)
        s += u["CMP"][k] * SALES_2025["computers"] / UNITS_2025["computers"]
        s += u["TAB"][k] * SALES_2025["tablets"] / UNITS_2025["tablets"]
        s += (u["WCH"][k] + u["EAR"][k]) * wear_price
        out.append(s + serv[k])
    return out


def main(out: Path = CASE, e_share: float | None = None, quiet: bool = False) -> None:
    """Write the case files to ``out``. ``e_share`` overrides the electricity share of net
    production (sensitivity runs); by default it comes from the product reports."""
    out.mkdir(parents=True, exist_ok=True)
    w = lambda df, name: df.to_csv(out / name, index=False)
    u25 = units("Reference")
    n0 = {p: v[0] * 1e6 for p, v in u25.items()}          # devices in the base year

    # ---- products ----------------------------------------------------------------------------
    prods = [(p, VARIANT[p], LABEL[p] + " (supply chain)") for p in DEVICES]
    prods += [(p + "-U", VARIANT[p], LABEL[p] + " (use phase and end of life, sales region)") for p in DEVICES]
    prods += [("MEM", VARIANT["MEM"], LABEL["MEM"]), ("CORP", "Corporate", LABEL["CORP"])]
    w(pd.DataFrame(prods, columns=["product", "variant", "description"]), "products.csv")

    # ---- activities and uncalibrated (product-report) Type II per unit -----------------------
    acts, bom, t2, stage_of = [], [], [], {}

    def production(p: str, comp: str, kg_comp: float) -> None:
        for code, s in COMPONENT_SPLIT[comp].items():
            a = f"Cat1|{p}|{comp}|{code}"
            acts.append((a, SECTOR[code], "device" if p != "MEM" else "100 GB-eq", "supply", "Cat1",
                         COMPONENT_LABEL[comp], 1.0))
            bom.append((p, a, 1.0))
            t2.append((a, kg_comp * s))
            stage_of[a] = "mfg_E" if code == "E" else "mfg_N"

    for p, (fam, kg, prod, trans, use, eol, _) in DEVICES.items():
        for comp, cs in COMPONENTS[fam].items():
            if cs > 0:
                production(p, comp, kg * prod * cs)
        for code, s in TRANSPORT_SPLIT.items():
            a = f"Cat4|{p}|{code}"
            acts.append((a, SECTOR[code], "device", "supply", "Cat4+9", "Product transport", 1.0))
            bom.append((p, a, 1.0))
            t2.append((a, kg * trans * s))
            stage_of[a] = "transport"
        a = f"Cat12|{p}"
        acts.append((a, "Waste treatment", "device", "use", "Cat12", "End-of-life processing", 1.0))
        bom.append((p + "-U", a, 1.0))
        t2.append((a, kg * eol))
        stage_of[a] = "eol"
    production("MEM", "MEM", MEM_KG_PER_100GB)
    acts.append(("Cat11|Device electricity", "Use-phase electricity", "kWh", "use", "Cat11",
                 "Electricity for charging and operation", 1.0))
    t2 = pd.DataFrame(t2, columns=["activity", "ef"])

    # ---- calibration -------------------------------------------------------------------------
    per_unit = pd.DataFrame(bom, columns=["product", "activity", "amount"]).merge(t2, on="activity")
    per_unit["n"] = per_unit["product"].str.replace("-U", "", regex=False).map(n0)
    per_unit["stage"] = per_unit["activity"].map(stage_of)
    raw = (per_unit["n"] * per_unit["amount"] * per_unit["ef"]).groupby(per_unit["stage"]).sum() / 1e3  # t
    if e_share is None:                                              # electricity share of net production
        e_share = raw["mfg_E"] / (raw["mfg_E"] + raw["mfg_N"])
    mfg_E_net = e_share * REPORTED_2025["manufacturing"]
    target = {"mfg_E": mfg_E_net + SUPPLIER_CLEAN_ENERGY_REDUCTION,   # gross: before clean energy
              "mfg_N": (1 - e_share) * REPORTED_2025["manufacturing"],
              "transport": REPORTED_2025["transport"], "eol": REPORTED_2025["eol"]}
    calib = {s: target[s] / raw[s] for s in target}
    t2["ef"] = t2["ef"] * t2["activity"].map(stage_of).map(calib)
    alpha_cep_2025 = SUPPLIER_CLEAN_ENERGY_REDUCTION / (target["mfg_E"] * (1 - RE_RATIO))

    # use phase: lifetime kWh per device from the reports, calibrated to the GROSS use phase
    kwh = {p: kg * use / GRID_PER / years for p, (_, kg, _, _, use, _, years) in DEVICES.items()}  # per year
    grid_avg = sum(SALES_REGION[r] * GRID_2025[r] for r in REGIONS)
    use_raw = sum(n0[p] * kwh[p] * DEVICES[p][6] * grid_avg for p in DEVICES) / 1e3      # t
    calib["use"] = USE_GROSS_2025 / use_raw
    alpha_uce_2025 = (USE_GROSS_2025 - REPORTED_2025["use"]) / (USE_GROSS_2025 * (1 - RE_RATIO))
    use = pd.DataFrame([(p + "-U", "Cat11|Device electricity", kwh[p] * calib["use"], DEVICES[p][6], 1.0)
                        for p in DEVICES],
                       columns=["product", "activity", "intensity", "lifetime_service", "utility_factor"])

    # ---- corporate operations per USD m of net sales ---------------------------------------------
    sales0 = net_sales("Reference", u25)[0]
    for cat, (label, sector) in MINOR.items():
        a = f"{cat}|{label}"
        acts.append((a, sector, "USD m net sales", "supply", cat, label, ELASTICITY[cat]))
        bom.append(("CORP", a, 1.0))
        t2 = pd.concat([t2, pd.DataFrame([(a, REPORTED_2025[cat] * 1e3 / sales0)], columns=t2.columns)],
                       ignore_index=True)

    acts = pd.DataFrame(acts, columns=["activity", "sector", "unit", "stage", "scope3_category", "component",
                                       "elasticity"]).drop_duplicates("activity")
    bom = pd.DataFrame(bom, columns=["product", "activity", "amount"])
    type2 = pd.DataFrame({"activity": t2["activity"], "region": "*", "specific_ef": t2["ef"],
                          "utilisation_factor": 1.0, "unit": "kg CO2e/device",
                          "source": "product environmental reports x component split x calibration"})
    type2.loc[type2["activity"].str.startswith("Cat1|MEM|"), "unit"] = "kg CO2e per 100 GB-eq"
    corp = type2["activity"].str.startswith(tuple(MINOR))
    type2.loc[corp, "unit"] = "kg CO2e per USD m net sales"
    type2.loc[corp, "source"] = "calibrated to reported category"
    grid = pd.DataFrame([("Cat11|Device electricity", r, GRID_2025[r], 1.0, "kg CO2e/kWh",
                          "data/type2/grid_2025.csv (shared)") for r in REGIONS], columns=type2.columns)
    type2 = pd.concat([type2, grid], ignore_index=True)

    w(acts, "activities.csv")
    w(bom, "bom.csv")
    w(use, "use_phase.csv")
    w(type2, "type2_factors.csv")

    # ---- volumes ---------------------------------------------------------------------------------
    rows = []
    for scen in GROWTH:
        u = units(scen)
        sales = net_sales(scen, u)
        for i, y in enumerate(YEARS):
            for p in list(DEVICES) + ["MEM"]:
                for r in REGIONS:
                    rows.append((scen, r, y, p, u[p][i] * 1e6 * SUPPLY_REGION[r]))
                    if p != "MEM":
                        rows.append((scen, r, y, p + "-U", u[p][i] * 1e6 * SALES_REGION[r]))
            for r in REGIONS:
                rows.append((scen, r, y, "CORP", sales[i] * SALES_REGION[r]))
    w(pd.DataFrame(rows, columns=["portfolio_scenario", "region", "year", "product", "volume"]), "volumes.csv")

    # ---- Phase 3: pathways, measures, coverage, priority inputs -----------------------------------
    w(pathways(PW_SECTORS), "pathways.csv")
    w(measures(MEASURES), "measures.csv")
    ramps = {"CEP-RE": [(2025, alpha_cep_2025), (2029, 1.0), (2040, 1.0), (2050, 1.0)],
             "UCE-RE": [(2025, alpha_uce_2025), (2030, 1.0), (2040, 1.0), (2050, 1.0)], **RAMPS}
    cm = [(m, r, y, y, None, s) for m in MEASURES for r in REGIONS for y, s in ramps[m]]
    w(pd.DataFrame(cm, columns=["measure", "region", "year_start", "year_end", "quantity", "share"]),
      "commitments.csv")
    pr = [(s, r, l, rd) for s, (l, rd) in PRIORITY.items() for r in REGIONS]
    w(pd.DataFrame(pr, columns=["sector", "region", "leverage", "readiness"]), "priority_inputs.csv")

    # ---- calibration report ----------------------------------------------------------------------
    rep = pd.DataFrame([(s, calib[s], raw[s] if s in raw else use_raw, target.get(s, USE_GROSS_2025))
                        for s in calib], columns=["stage", "factor", "product_level_t", "model_t"])
    rep.loc[len(rep)] = ("alpha CEP-RE 2025", alpha_cep_2025, None, None)
    rep.loc[len(rep)] = ("alpha UCE-RE 2025", alpha_uce_2025, None, None)
    rep.loc[len(rep)] = ("electricity share of net production", e_share, None, None)
    w(rep, "_calibration.csv")
    if quiet:
        return
    pd.set_option("display.width", 160)
    print(rep.round(3).to_string(index=False))
    print(f"net sales 2025 (model): USD {sales0 / 1e3:,.0f} bn; gross manufacturing "
          f"{(target['mfg_E'] + target['mfg_N']) / 1e6:.1f} Mt, of which electricity {target['mfg_E'] / 1e6:.1f} Mt")
    print("use phase, kWh per device and year: " + ", ".join(f"{p} {kwh[p] * calib['use']:.1f}" for p in DEVICES))


if __name__ == "__main__":
    main()
