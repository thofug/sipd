"""Figures, key numbers and sensitivities for Phases 3 to 5 of the consumer electronics case.

Usage:  python scripts/electronics_major/report_phase345.py
Writes figures to docs/cases/electronics_major/ and tables to results/electronics_major/.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

import build_case  # noqa: E402
import sipd  # noqa: E402
from sipd import figures  # noqa: E402

CASE = ROOT / "cases" / "electronics_major"
OUT = ROOT / "docs" / "cases" / "electronics_major"
TAB = ROOT / "results" / "electronics_major"
REGIONS = ["Asia & RoW", "Europe", "North America"]
REGION_CODE = {"Asia & RoW": "AS", "Europe": "EU", "North America": "NA"}
DEVICE = {"PHN-STD": ("Smartphones", "Standard", "phones"), "PHN-PRO": ("Smartphones", "Pro", "phones"),
          "PHN-FOLD": ("Smartphones", "Foldable", "phones"), "CMP": ("Computers & tablets", "Computer", "computers"),
          "TAB": ("Computers & tablets", "Tablet", "tablets"), "WCH": ("Wearables", "Watch", None),
          "EAR": ("Wearables", "Earbuds", None)}
NEAR, REF_P, REF_S = 2030, "Reference", "Stated policies"
MT = 1e9


def run_with(commit_fn=None, case_dir: Path = CASE) -> sipd.Results:
    case = sipd.load_case(case_dir)
    if commit_fn is not None:
        case.tables["commitments.csv"] = commit_fn(case.tables["commitments.csv"].copy())
    return sipd.run(case)


def freeze_at_base(measures: list[str] | None = None):
    """Coverage of the given measures (all if None) held at its 2025 value."""
    def f(c: pd.DataFrame) -> pd.DataFrame:
        sel = c["measure"].isin(measures) if measures else pd.Series(True, index=c.index)
        base = c[c["year_start"] == 2025].set_index(["measure", "region"])["share"]
        key = list(zip(c["measure"], c["region"]))
        c.loc[sel, "share"] = [base.get(k, 0.0) for k, s in zip(key, sel) if s]
        return c
    return f


def drop(measure: str):
    def f(c: pd.DataFrame) -> pd.DataFrame:
        c.loc[c["measure"] == measure, "share"] = 0.0
        return c
    return f


def val(res: sipd.Results, col: str = "e_active", year: int = NEAR, p: str = REF_P, s: str = REF_S) -> float:
    t = res.totals
    return float(t.loc[(t["year"] == year) & (t["portfolio_scenario"] == p) & (t["pathway_scenario"] == s), col].iloc[0])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 180)
    for old in OUT.glob("fig*.png"):
        if old.name[:5] not in ("fig1_", "fig2_", "fig3_"):
            old.unlink()
    res = run_with()
    existing = run_with(freeze_at_base())
    tg = res.targets.set_index("ambition")["target"]
    t_co, t_v2 = tg["Company 2030 (-75% vs 2015)"], tg["CNZS V2 overarching, NZ 2050"]

    case = res.case
    P, S = case.portfolio_scenarios, case.pathway_scenarios
    fz, ps = val(res, "e_frozen"), val(res, "e_passive")
    ex, ac, base = val(existing), val(res), res.base_total
    tg_fan = [("Company 2030", NEAR, t_co), ("CNZS V2 2030 (NZ 2050)", NEAR, t_v2),
              ("Company 2050", 2050, tg["Company 2050 (-90% vs 2015)"])]

    # Fig. 4 (diss. Fig. 5.7): Type III trajectories of the hotspot sectors
    figures.pathway_panels(case.tables["pathways.csv"], res.dynamic_sectors, REGIONS, S,
                           OUT / "fig4_pathways.png", ncols=3)
    # Fig. 5 (Fig. 5.8): measure assignment, most ambitious pathway scenario (crossovers)
    al = res.alpha[(res.alpha["portfolio_scenario"] == REF_P) & (res.alpha["pathway_scenario"] == S[0])]
    figures.measure_assignment(al, case.tables["measures.csv"], OUT / "fig5_measures.png", case.end_year, REGIONS,
                               short_labels={"Semiconductor & display process gases": "Process gases",
                                             "Supplier electricity": "Supplier electricity",
                                             "Use-phase electricity": "Use-phase electricity"})
    # Fig. 6 and 7 (Fig. 5.9, 5.10): passive and active scenario fans
    for col, name in [("e_passive", "fig6_passive_fan.png"), ("e_active", "fig7_active_fan.png")]:
        figures.scenario_fan(res.totals, col, P, S, (REF_P, REF_S), tg_fan, [NEAR, 2050], OUT / name)
    # Fig. 8 (Fig. 5.11): company-attributable reduction per pathway scenario
    figures.oem_reduction_area(res.totals, S, [2030, 2035, 2040, 2045, 2050], OUT / "fig8_oem_reduction.png")
    # Fig. 9 (Fig. 5.12): decomposition of 2030 emissions
    figures.decomposition_bars(res.decomposition, NEAR, base, P, S,
                               [("Company 2030", t_co), ("CNZS V2 (NZ 2050)", t_v2)],
                               OUT / "fig9_decomposition_2030.png", case.base_year)
    # Fig. 10 (Fig. 5.13): priority matrix
    figures.priority_bubbles(res.priority, case.tables["measures.csv"]["sector"].unique(),
                             OUT / "fig10_priority_matrix.png", REGION_CODE, leverage_label="Leverage L")
    # Fig. 11 (Fig. 5.14): device emission intensity 2030, % of 2025
    figures.intensity_diagram(device_intensity(res), [("Company 2030\n" + f"{t_co / ac25(res):.0%}", t_co / ac25(res) * 100),
                                                      ("CNZS V2\n" + f"{t_v2 / ac25(res):.0%}", t_v2 / ac25(res) * 100)],
                              OUT / "fig11_intensity_2030.png",
                              f"Emission intensity per device in {NEAR}, % of 2025 (active, incl. use phase)")

    d = res.detail[(res.detail["portfolio_scenario"] == REF_P) & (res.detail["pathway_scenario"] == REF_S)]
    by = d[d["year"].isin([2025, NEAR])].groupby(["sector", "year"])["e_active"].sum().unstack() / MT
    by = by.sort_values(NEAR)
    f = res.feasibility[res.feasibility["year"] == NEAR]

    # ---- measure contributions 2030 (additional expansion beyond 2025 coverage) --------------------
    contrib = []
    for m in res.case.tables["measures.csv"]["measure"].unique():
        r_m = run_with(freeze_at_base([m]))
        contrib.append((m, (val(r_m) - ac) / MT))
    contrib = pd.DataFrame(contrib, columns=["measure", "additional_reduction_2030_Mt"])
    contrib.to_csv(TAB / "phase5_measure_contributions_2030.csv", index=False)

    # ---- sensitivities --------------------------------------------------------------------------------
    sens = [("Base case", ac, val(res, year=2050))]
    no_uce = run_with(drop("UCE-RE"))
    sens.append(("No credit for use-phase matching", val(no_uce), val(no_uce, year=2050)))
    sens.append(("Coverage frozen at 2025", ex, val(existing, year=2050)))
    tmp = Path(tempfile.mkdtemp())
    for e in (0.2, 0.5):
        d_ = tmp / f"e{e}"
        shutil.copy(CASE / "case.yaml", d_ / "case.yaml") if d_.exists() else None
        build_case.main(out=d_, e_share=e, quiet=True)
        shutil.copy(CASE / "case.yaml", d_ / "case.yaml")
        r_e = sipd.run(d_)
        sens.append((f"Electricity share of net production {e:.0%} (base {res_e_share(res):.0%})",
                     val(r_e), val(r_e, year=2050)))
    shutil.rmtree(tmp)
    sens = pd.DataFrame(sens, columns=["variant", "active_2030", "active_2050"])
    for c in ("active_2030", "active_2050"):
        sens[c] = sens[c] / MT
    sens["gap_company_2030"] = sens["active_2030"] - t_co / MT
    sens.to_csv(TAB / "phase5_sensitivities.csv", index=False)

    # ---- key numbers -------------------------------------------------------------------------------
    print("targets [Mt]:", (tg / MT).round(2).to_dict())
    print("\nactive 2030 [Mt]:")
    print((f.pivot_table(index=["ambition", "portfolio_scenario"], columns="pathway_scenario",
                         values="gap_active") / MT).round(2).to_string())
    print("\ncategories 2030:")
    print(f.groupby(["ambition", "category"]).size().unstack(fill_value=0).to_string())
    print("\nfeasibility 2050:")
    f50 = res.feasibility[res.feasibility["year"] == 2050]
    print((f50.pivot_table(index="portfolio_scenario", columns="pathway_scenario", values="e_active") / MT)
          .round(2).to_string())
    print(f"\ndecomposition 2030 ref/STEPS: base {base / MT:.1f}, frozen {fz / MT:.1f}, passive {ps / MT:.1f}, "
          f"existing {ex / MT:.1f}, active {ac / MT:.1f}")
    dec = res.decomposition.copy()
    for c in ["e_frozen", "e_passive", "e_active", "portfolio_effect", "market_effect", "oem_effect"]:
        dec[c] = dec[c] / MT
    print(dec[dec["portfolio_scenario"] == REF_P].round(2).to_string(index=False))
    dx = existing.decomposition.set_index(["portfolio_scenario", "pathway_scenario", "year"])
    dd = res.decomposition.set_index(["portfolio_scenario", "pathway_scenario", "year"])
    add = (dx["e_active"] - dd["e_active"])
    rho_add = add / (dd["e_frozen"] - dd["e_active"])
    print("\nrho split (ref): existing programmes vs additional measures")
    print(pd.DataFrame({"rho": dd["rho"], "rho_additional": rho_add}).loc[REF_P].round(2).to_string())
    print("\nmeasure contributions 2030 [Mt]:\n", contrib.round(2).to_string(index=False))
    print("\nsensitivities [Mt]:\n", sens.round(2).to_string(index=False))
    print("\nresidual by sector [Mt]:\n", by.round(2).to_string())
    print("\npriority top 8:\n", res.priority.head(8)[["rank", "sector", "region", "PS", "alpha", "quadrant"]]
          .round(3).to_string(index=False))
    print(f"figures written to {OUT}")


def ac25(res: sipd.Results) -> float:
    return val(res, year=res.case.base_year)


def device_intensity(res: sipd.Results, year: int = NEAR) -> pd.DataFrame:
    """Active emissions per device in ``year`` (supply chain, use phase and, in the AI scenario, the
    extra memory) for all scenario combinations, as % of the same device with 2025 factors and 2025
    measure coverage (works for devices not sold in 2025, e.g. foldables)."""
    det = res.detail[res.detail["year"] == year].copy()
    det["family"] = det["product"].str.replace("-U", "", regex=False)
    d25 = det[(det["year"] == year)]
    b25 = res.detail[res.detail["year"] == res.case.base_year]
    g = b25[(b25["portfolio_scenario"] == REF_P) & (b25["pathway_scenario"] == REF_S)].groupby(
        ["region", "sector"])[["e_active", "e_frozen"]].sum()
    r = (g["e_active"] / g["e_frozen"].where(g["e_frozen"] > 0)).rename("r")
    d25 = d25.join(r, on=["region", "sector"])
    d25["e_base"] = d25["e_frozen"] * d25["r"].fillna(1.0)
    key = ["portfolio_scenario", "pathway_scenario", "family"]
    e = d25.groupby(key)[["e_active", "e_base"]].sum()
    v = res.volumes[res.volumes["year"] == year].groupby(["portfolio_scenario", "product"])["volume"].sum()
    rows = []
    for fam, (grp, lab, gb_key) in DEVICE.items():
        vals = {}
        for (p, s_) in e.index.droplevel(2).unique():
            act = e.loc[(p, s_, fam), "e_active"] / v[(p, fam)]
            den = e.loc[(p, s_, fam), "e_base"] / v[(p, fam)]
            if p == "AI devices" and gb_key and v.get((p, "MEM"), 0) > 0:
                gb = build_case.EXTRA_GB[gb_key][build_case.YEARS.index(year)]
                act += e.loc[(p, s_, "MEM"), "e_active"] / v[(p, "MEM")] * gb / 100
            vals[(p, s_)] = act / den * 100
        ser = pd.Series(vals)
        rows.append({"group": grp, "label": lab, "ref": ser[(REF_P, REF_S)], "lo": ser.min(), "hi": ser.max(),
                     "volume": v[(REF_P, fam)]})
    out = pd.DataFrame(rows)
    out.to_csv(TAB / f"phase5_device_intensity_{year}.csv", index=False)
    return out


def res_e_share(res: sipd.Results) -> float:
    cal = pd.read_csv(CASE / "_calibration.csv").set_index("stage")["factor"]
    return float(cal["electricity share of net production"])


if __name__ == "__main__":
    main()
