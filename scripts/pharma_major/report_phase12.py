"""Figures and key numbers for Phase 1 and 2 of the pharma case.

Usage:  python scripts/pharma_major/report_phase12.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import sipd  # noqa: E402
from sipd import figures  # noqa: E402

OUT = ROOT / "docs" / "cases" / "pharma_major"
CAT_LABEL = {"Cat1": "1 Purchased goods & services", "Cat2": "2 Capital goods", "Cat3": "3 Fuel & energy",
             "Cat4": "4 Upstream transport", "Cat5": "5 Waste", "Cat6": "6 Business travel",
             "Cat7": "7 Commuting", "Cat9": "9 Downstream transport", "Cat11": "11 Use of sold products",
             "Cat12": "12 End of life", "Cat15": "15 Investments"}



def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res = sipd.run(ROOT / "cases" / "pharma_major")
    b = res.base.copy()
    b["cat"] = b["activity"].str.split("|").str[0]

    # Figure 1 (dissertation Fig. 5.4): base-year emissions by sector ----------------------
    by_cat = (b.groupby("cat")["emissions"].sum() / 1e9).sort_values()
    use_secs = b.groupby("sector")["stage"].agg(lambda x: set(x) == {"use"})
    figures.baseline_bar(b.groupby("sector")["emissions"].sum(), use_secs[use_secs].index,
                         OUT / "fig1_baseline.png")

    # Figure 2 (Fig. 5.5): hotspot screening ------------------------------------------------
    hcfg = res.case.config["hotspot"]
    figures.hotspot_bars(res.hotspots.table, hcfg["materiality_threshold"], hcfg["sensitivity_factor"],
                         OUT / "fig2_hotspots.png")

    # Figure 3 (Fig. 5.6): target trajectories ----------------------------------------------
    tg = res.targets.set_index("ambition")["target"]
    e25 = res.base_total
    figures.target_trajectories([
        ("Company long-term target (-90 % by 2045 vs 2022)", [(2025, e25), (2045, tg["Company 2045 (-90% vs 2022)"])]),
        ("CNZS V2, net zero 2045", [(2025, e25), (2030, tg["CNZS V2 overarching, NZ 2045"]), (2045, 0.1 * e25)]),
        ("CNZS V2, net zero 2050", [(2025, e25), (2030, tg["CNZS V2 overarching, NZ 2050"]), (2050, 0.1 * e25)]),
        ("V1 ACA 1.5 °C (ref. 2020)", [(2025, e25), (2030, tg["V1 ACA 1.5C (ref. 2020)"])]),
    ], OUT / "fig3_targets.png", annotations={2025: "Base year", 2030: "Near-term\ntarget year",
                                               2045: "Long-term\ntarget year"})
    for old in ("fig3_portfolio.png", "fig4_frozen_vs_targets.png"):
        (OUT / old).unlink(missing_ok=True)
    tot = res.totals[res.totals["pathway_scenario"] == res.case.pathway_scenarios[0]]
    vol = res.volumes[res.volumes["product"] != "DX-IB"]
    g = vol.groupby(["portfolio_scenario", "year", "product"])["volume"].sum().reset_index()

    # key numbers ----------------------------------------------------------------------------
    print((by_cat / by_cat.sum()).round(3).sort_values(ascending=False).to_string())
    print(res.hotspots.table[["sector", "share", "adjusted_share", "reason"]].round(3).to_string())
    print(res.targets[["ambition", "year", "contraction"]].assign(Mt=res.targets["target"] / 1e9).round(3).to_string())
    f = tot[tot["year"].isin([2025, 2030, 2035, 2045, 2050])].pivot_table(index="year", columns="portfolio_scenario",
                                                                      values="e_frozen") / 1e9
    print(f.round(2).to_string())
    s = g[g["year"].isin([2025, 2030, 2035, 2050])].pivot_table(index=["portfolio_scenario", "year"],
                                                               columns="product", values="volume") / 1e3
    print(s.round(1).to_string())
    print(f"figures written to {OUT}")


if __name__ == "__main__":
    main()
