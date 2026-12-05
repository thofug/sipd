"""Figures and key numbers for Phase 1 and 2 of the consumer electronics case.

Usage:  python scripts/electronics_major/report_phase12.py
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

OUT = ROOT / "docs" / "cases" / "electronics_major"
INK, MUTED, ACCENT, WARN = "#1f2933", "#7b8794", "#2f6f8f", "#c2410c"
SCEN_COL = {"Reference": "#2f6f8f", "Premium upgrade": "#c2410c", "Longevity": "#7b8794",
            "AI devices": "#8a5a9e"}
PROD_ORDER = ["PHN-STD", "PHN-PRO", "PHN-FOLD", "CMP", "TAB", "WCH", "EAR"]
PROD_COL = {"PHN-STD": "#7fb3c8", "PHN-PRO": "#2f6f8f", "PHN-FOLD": "#c2410c", "CMP": "#1f2933",
            "TAB": "#9aa5b1", "WCH": "#d9a07b", "EAR": "#e8d5c4"}
PROD_LABEL = {"PHN-STD": "Smartphone, standard", "PHN-PRO": "Smartphone, pro", "PHN-FOLD": "Smartphone, foldable",
              "CMP": "Computers", "TAB": "Tablets", "WCH": "Watches", "EAR": "Earbuds"}
STAGE = {"Cat1": "Manufacturing", "Cat4+9": "Product transport", "Cat11": "Product use",
         "Cat12": "End of life", "Cat6": "Business travel", "Cat7": "Commuting", "Cat3": "Fuel & energy upstream"}


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=INK, labelsize=8)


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

    # Figure 1: by life-cycle stage and by coupled sector -------------------------------------
    by_stage = (d25.groupby("stage3")["e_active"].sum() / 1e9).sort_values()
    h = res.hotspots.table.set_index("sector")
    by_sec = (h["emissions"] / 1e9).sort_values()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    labels = [STAGE[c] for c in by_stage.index]
    axes[0].barh(labels, gross_stage[by_stage.index].values, color="#c8d0d8",
                 label="before clean-electricity programmes (Type II)")
    axes[0].barh(labels, by_stage.values, color=ACCENT, height=0.5, label="reported 2025")
    axes[0].legend(frameon=False, fontsize=7, loc="lower right")
    axes[0].set_title("By life-cycle stage", fontsize=9, loc="left", color=INK)
    cols = [ACCENT if h.loc[s, "hotspot"] else "#c8d0d8" for s in by_sec.index]
    axes[1].barh(by_sec.index, by_sec.values, color=cols)
    axes[1].set_title("By coupled sector, reported basis (modelled)", fontsize=9, loc="left", color=INK)
    for ax in axes:
        ax.set_xlabel("Mt CO$_2$e (2025)", fontsize=8, color=INK)
        style(ax)
    fig.suptitle("Scope 3 base year 2025: ≈ 15 Mt reported, ≈ 40 Mt before clean electricity", fontsize=11, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig1_baseline.png", dpi=200)
    plt.close(fig)

    # Figure 2: hotspot screening ---------------------------------------------------------------
    t = res.hotspots.table.sort_values("share")
    theta = res.case.config["hotspot"]["materiality_threshold"]
    fig, ax = plt.subplots(figsize=(6.5, 4.4))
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

    # Figure 3: portfolio scenarios (devices) -----------------------------------------------------
    vol = res.volumes[res.volumes["product"].isin(PROD_ORDER)]
    g = vol.groupby(["portfolio_scenario", "year", "product"])["volume"].sum().reset_index()
    scens = [p for p in res.case.portfolio_scenarios if p != "AI devices"]  # same volumes as Reference
    fig, axes = plt.subplots(1, len(scens), figsize=(11, 3.6), sharey=True)
    for ax, scen in zip(axes, scens):
        wide = g[g["portfolio_scenario"] == scen].pivot_table(index="year", columns="product", values="volume") / 1e6
        wide = wide[PROD_ORDER]
        ax.stackplot(wide.index, wide.T.values, colors=[PROD_COL[c] for c in wide.columns], lw=0)
        ax.set_title(scen, fontsize=9, color=INK, loc="left")
        style(ax)
    axes[0].set_ylabel("devices per year, million", fontsize=8, color=INK)
    axes[-1].legend([PROD_LABEL[p] for p in PROD_ORDER], frameon=False, fontsize=7, loc="upper left", ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "fig3_portfolio.png", dpi=200)
    plt.close(fig)

    # Figure 4: frozen-factor emissions vs targets --------------------------------------------------
    # Frozen factors on the reported basis: every factor and every 2025 measure coverage held at 2025.
    # (the 2025 ratio active/frozen depends only on measure coverage per sector and region)
    key = ["region", "sector"]
    g25 = d25.groupby(key)[["e_active", "e_frozen"]].sum()
    k25 = (g25["e_active"] / g25["e_frozen"].where(g25["e_frozen"] > 0)).rename("r")
    det = res.detail[res.detail["pathway_scenario"] == res.case.pathway_scenarios[0]]
    det = det.join(k25, on=key)
    det["e_frozen"] = det["e_frozen"] * det["r"].fillna(1.0)
    tot = det.groupby(["portfolio_scenario", "pathway_scenario", "year"])["e_frozen"].sum().reset_index()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for scen, c in SCEN_COL.items():
        s = tot[(tot["portfolio_scenario"] == scen)
                & (tot["pathway_scenario"] == res.case.pathway_scenarios[0])].sort_values("year")
        ax.plot(s["year"], s["e_frozen"] / 1e9, color=c, lw=1.8, label=f"{scen} (frozen at 2025)")
    offsets = {"Company 2030 (-75% vs 2015)": (8, -11), "CNZS V2 overarching, NZ 2045": (14, -8),
               "CNZS V2 overarching, NZ 2050": (8, 5)}
    for _, tg in res.targets.iterrows():
        if tg["method"] == "aca":
            continue
        ax.scatter(tg["year"], tg["target"] / 1e9, marker="_", s=320, color=INK, zorder=4)
        off, ha = offsets.get(tg["ambition"], (-8, 6)), "left"
        if tg["horizon"] == "long-term":
            ha = "right"
        ax.annotate(f"{tg['ambition']} ({tg['target'] / 1e9:.1f} Mt)", (tg["year"], tg["target"] / 1e9),
                    textcoords="offset points", xytext=off, fontsize=7, color=INK, ha=ha)
    ax.set_ylim(0, None)
    ax.set_ylabel("scope 3, Mt CO$_2$e", fontsize=8, color=INK)
    ax.legend(frameon=False, fontsize=7, loc="lower left")
    ax.set_title("Before Phase 3: factors and programme coverage frozen at 2025 (reported basis)", fontsize=8, color=MUTED, loc="left")
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig4_frozen_vs_targets.png", dpi=200)
    plt.close(fig)

    # key numbers --------------------------------------------------------------------------------
    pd.set_option("display.width", 160)
    print(pd.DataFrame({"gross": gross_stage, "reported": by_stage}).round(2).to_string())
    print(res.hotspots.table[["sector", "share", "adjusted_share", "reason"]].round(3).to_string())
    mfg = b[b["stage3"] == "Cat1"]
    print((mfg.groupby("component")["emissions"].sum() / mfg["emissions"].sum()).round(3)
          .sort_values(ascending=False).to_string())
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
