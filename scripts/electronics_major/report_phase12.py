"""Figures and key numbers for Phase 1 and 2 of the consumer electronics case.

Usage:  python scripts/electronics_major/report_phase12.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import sipd  # noqa: E402
from sipd import figures  # noqa: E402

OUT = ROOT / "docs" / "cases" / "electronics_major"
PROD_ORDER = ["PHN-STD", "PHN-PRO", "PHN-FOLD", "CMP", "TAB", "WCH", "EAR"]
PROD_LABEL = {"PHN-STD": "Smartphone, standard", "PHN-PRO": "Smartphone, pro", "PHN-FOLD": "Smartphone, foldable",
              "CMP": "Computers", "TAB": "Tablets", "WCH": "Watches", "EAR": "Earbuds"}
STAGE = {"Cat1": "Manufacturing", "Cat4+9": "Product transport", "Cat11": "Product use",
         "Cat12": "End of life", "Cat6": "Business travel", "Cat7": "Commuting", "Cat3": "Fuel & energy upstream"}



def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res = sipd.run(ROOT / "cases" / "electronics_major")
    acts = res.case.tables["activities.csv"].set_index("activity")
    b = res.base.copy()
    b["stage3"] = b["activity"].map(acts["scope3_category"])
    b["component"] = b["activity"].map(acts["component"])
    b["family"] = b["product"].str.replace("-U", "", regex=False)

    # 2025 active (reported basis) per activity: Type II after the programmes in place in 2025
    d25 = res.detail[(res.detail["year"] == res.case.base_year)
                     & (res.detail["portfolio_scenario"] == res.case.portfolio_scenarios[0])
                     & (res.detail["pathway_scenario"] == res.case.pathway_scenarios[0])].copy()
    d25["stage3"] = d25["activity"].map(acts["scope3_category"])
    gross_stage = b.groupby("stage3")["emissions"].sum() / 1e9

    # Figure 1 (dissertation Fig. 5.4): base-year emissions by sector, reported basis -------------
    use_secs = d25.groupby("sector")["stage"].agg(lambda x: set(x) == {"use"})
    by_sector = d25.groupby("sector")["e_active"].sum()
    figures.baseline_bar(by_sector, use_secs[use_secs].index, OUT / "fig1_baseline.png")
    by_stage = (d25.groupby("stage3")["e_active"].sum() / 1e9).sort_values()

    # Figure 2 (Fig. 5.5): hotspot screening -----------------------------------------------------
    hcfg = res.case.config["hotspot"]
    figures.hotspot_bars(res.hotspots.table, hcfg["materiality_threshold"], hcfg["sensitivity_factor"],
                         OUT / "fig2_hotspots.png")

    # Figure 3 (Fig. 5.6): target trajectories ---------------------------------------------------
    tg = res.targets.set_index("ambition")["target"]
    e25 = d25["e_active"].sum()
    figures.target_trajectories([
        ("Company goal (-75 % by 2030, -90 % by 2050, vs 2015)",
         [(2025, e25), (2030, tg["Company 2030 (-75% vs 2015)"]), (2050, tg["Company 2050 (-90% vs 2015)"])]),
        ("CNZS V2, net zero 2050", [(2025, e25), (2030, tg["CNZS V2 overarching, NZ 2050"]), (2050, 0.1 * e25)]),
        ("CNZS V2, net zero 2045", [(2025, e25), (2030, tg["CNZS V2 overarching, NZ 2045"]), (2045, 0.1 * e25)]),
    ], OUT / "fig3_targets.png", annotations={2025: "Base year", 2030: "Near-term\ntarget year",
                                               2050: "Long-term\ntarget year"})

    # Frozen factors on the reported basis: every factor and every 2025 measure coverage held at 2025.
    # (the 2025 ratio active/frozen depends only on measure coverage per sector and region)
    key = ["region", "sector"]
    g25 = d25.groupby(key)[["e_active", "e_frozen"]].sum()
    k25 = (g25["e_active"] / g25["e_frozen"].where(g25["e_frozen"] > 0)).rename("r")
    det = res.detail[res.detail["pathway_scenario"] == res.case.pathway_scenarios[0]]
    det = det.join(k25, on=key)
    det["e_frozen"] = det["e_frozen"] * det["r"].fillna(1.0)
    tot = det.groupby(["portfolio_scenario", "pathway_scenario", "year"])["e_frozen"].sum().reset_index()
    vol = res.volumes[res.volumes["product"].isin(PROD_ORDER)]
    g = vol.groupby(["portfolio_scenario", "year", "product"])["volume"].sum().reset_index()

    # key numbers --------------------------------------------------------------------------------
    pd.set_option("display.width", 160)
    print(pd.DataFrame({"gross": gross_stage, "reported": by_stage}).round(2).to_string())
    print(res.hotspots.table[["sector", "share", "adjusted_share", "reason"]].round(3).to_string())
    mfg = b[b["stage3"] == "Cat1"]
    print((mfg.groupby("component")["emissions"].sum() / mfg["emissions"].sum()).round(3)
          .sort_values(ascending=False).to_string())
    print(by_stage.round(2).to_string())
    print((b.groupby("family")["emissions"].sum() / b["emissions"].sum()).round(3)
          .sort_values(ascending=False).to_string())
    print(res.targets[["ambition", "year", "contraction"]].assign(Mt=res.targets["target"] / 1e9).round(3).to_string())
    f = tot[tot["year"].isin([2025, 2030, 2035, 2040, 2050])].pivot_table(
        index="year", columns="portfolio_scenario", values="e_frozen") / 1e9
    print(f.round(2).to_string())
    s = g[g["year"].isin([2025, 2030, 2035, 2050])].pivot_table(index=["portfolio_scenario", "year"],
                                                               columns="product", values="volume") / 1e6
    print(s[PROD_ORDER].round(0).to_string())
    corp = res.volumes[res.volumes["product"] == "CORP"].groupby(["portfolio_scenario", "year"])["volume"].sum()
    print((corp.unstack(0).loc[[2025, 2030, 2050]] / 1e3).round(0).to_string())
    print(f"figures written to {OUT}")


if __name__ == "__main__":
    main()
