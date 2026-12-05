"""Figures and key numbers for Phase 1 and 2 of the pharma case.

Usage:  python scripts/pharma_major/report_phase12.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

import sipd  # noqa: E402
from sipd.portfolio import interpolate_years  # noqa: E402

OUT = ROOT / "docs" / "cases" / "pharma_major"
INK, MUTED, ACCENT, WARN = "#1f2933", "#7b8794", "#2f6f8f", "#c2410c"
SCEN_COL = {"Reference": "#2f6f8f", "Obesity breakthrough": "#c2410c", "Erosion": "#7b8794"}
PROD_COL = {"PH-BIO": "#2f6f8f", "PH-SM": "#7fb3c8", "PH-PEP": "#c2410c", "DX": "#9aa5b1"}
CAT_LABEL = {"Cat1": "1 Purchased goods & services", "Cat2": "2 Capital goods", "Cat3": "3 Fuel & energy",
             "Cat4": "4 Upstream transport", "Cat5": "5 Waste", "Cat6": "6 Business travel",
             "Cat7": "7 Commuting", "Cat9": "9 Downstream transport", "Cat11": "11 Use of sold products",
             "Cat12": "12 End of life", "Cat15": "15 Investments"}


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=INK, labelsize=8)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res = sipd.run(ROOT / "cases" / "pharma_major")
    b = res.base.copy()
    b["cat"] = b["activity"].str.split("|").str[0]

    # Figure 1: scope 3 by category and by coupled sector -----------------------------------
    by_cat = (b.groupby("cat")["emissions"].sum() / 1e9).sort_values()
    h = res.hotspots.table.set_index("sector")
    by_sec = (h["emissions"] / 1e9).sort_values()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    axes[0].barh([CAT_LABEL[c] for c in by_cat.index], by_cat.values, color=ACCENT)
    axes[0].set_title("By GHG Protocol category (reported)", fontsize=9, loc="left", color=INK)
    cols = [ACCENT if h.loc[s, "hotspot"] else "#c8d0d8" for s in by_sec.index]
    axes[1].barh(by_sec.index, by_sec.values, color=cols)
    axes[1].set_title("By coupled sector where emissions occur (modelled)", fontsize=9, loc="left", color=INK)
    for ax in axes:
        ax.set_xlabel("Mt CO$_2$e (2025)", fontsize=8, color=INK)
        style(ax)
    fig.suptitle("Scope 3 base year 2025: ≈ 5 Mt CO$_2$e", fontsize=11, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig1_baseline.png", dpi=200)
    plt.close(fig)

    # Figure 2: hotspot screening -----------------------------------------------------------
    t = res.hotspots.table.sort_values("share")
    theta = res.case.config["hotspot"]["materiality_threshold"]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.barh(t["sector"], t["share"] * 100, color=[ACCENT if r == "materiality" else "#7fb3c8" if r == "sensitivity"
                                                 else "#c8d0d8" for r in t["reason"]])
    ax.scatter(t["adjusted_share"] * 100, t["sector"], marker="|", color=INK, s=60, zorder=3,
               label="share x sensitivity factor 1.5")
    ax.axvline(theta * 100, color=WARN, ls="--", lw=1)
    ax.text(theta * 100 + 0.4, 0.2, f"θ = {theta:.0%}", color=WARN, fontsize=8)
    ax.set_xlabel("share of base-year scope 3 [%]", fontsize=8, color=INK)
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    ax.set_title("Dark: material. Light: material after sensitivity screening. Grey: simplified.",
                 fontsize=8, color=MUTED, loc="left")
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_hotspots.png", dpi=200)
    plt.close(fig)

    # Figure 3: portfolio scenarios ---------------------------------------------------------
    vol = res.volumes[res.volumes["product"] != "DX-IB"]
    g = vol.groupby(["portfolio_scenario", "year", "product"])["volume"].sum().reset_index()
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
    for ax, scen in zip(axes, res.case.portfolio_scenarios):
        w = g[g["portfolio_scenario"] == scen].pivot_table(index="year", columns="product", values="volume") / 1e3
        w = w[["PH-BIO", "PH-SM", "PH-PEP", "DX"]]
        ax.stackplot(w.index, w.T.values, colors=[PROD_COL[c] for c in w.columns], labels=w.columns, lw=0)
        ax.set_title(scen, fontsize=9, color=INK, loc="left")
        style(ax)
    axes[0].set_ylabel("sales, CHF bn (2025 prices)", fontsize=8, color=INK)
    axes[2].legend(["Biologics", "Small molecules", "Peptides & oligos", "Diagnostics"], frameon=False,
                   fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "fig3_portfolio.png", dpi=200)
    plt.close(fig)

    # Figure 4: emissions with frozen factors vs targets ------------------------------------
    tot = res.totals.copy()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for scen, c in SCEN_COL.items():
        s = tot[tot["portfolio_scenario"] == scen]
        ax.plot(s["year"], s["e_frozen"] / 1e9, color=c, lw=1.8, label=f"{scen} (frozen factors)")
    near = res.targets[(res.targets["method"] != "aca") & (res.targets["horizon"] == "near-term")]
    lowest = near["target"].min()
    for _, tg in res.targets.iterrows():
        if tg["method"] == "aca":
            continue
        ax.scatter(tg["year"], tg["target"] / 1e9, marker="_", s=320, color=INK, zorder=4)
        if tg["horizon"] == "long-term":
            off, label, ha = (-8, 6), tg["ambition"], "right"
        else:
            off = (8, -11) if tg["target"] == lowest else (8, 4)
            label, ha = f"{tg['ambition']} ({-tg['contraction']:.1%})", "left"
        ax.annotate(label, (tg["year"], tg["target"] / 1e9), textcoords="offset points",
                    xytext=off, fontsize=7, color=INK, ha=ha)
    ax.set_ylim(0, None)
    ax.set_ylabel("scope 3, Mt CO$_2$e", fontsize=8, color=INK)
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    ax.set_title("Before Phase 3: every emission factor frozen at its 2025 value", fontsize=8, color=MUTED, loc="left")
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig4_frozen_vs_targets.png", dpi=200)
    plt.close(fig)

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
