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

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import build_case  # noqa: E402
import sipd  # noqa: E402
from sipd.plots import priority_matrix  # noqa: E402

CASE = ROOT / "cases" / "electronics_major"
OUT = ROOT / "docs" / "cases" / "electronics_major"
TAB = ROOT / "results" / "electronics_major"
INK, MUTED, ACCENT, WARN, GOOD = "#1f2933", "#7b8794", "#2f6f8f", "#c2410c", "#3f7d4e"
SCEN_COL = {"Reference": "#2f6f8f", "Premium upgrade": "#c2410c", "Longevity": "#7b8794", "AI devices": "#8a5a9e"}
NEAR, REF_P, REF_S = 2030, "Reference", "Stated policies"
MT = 1e9


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=INK, labelsize=8)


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
    res = run_with()
    existing = run_with(freeze_at_base())
    tg = res.targets.set_index("ambition")["target"]
    t_co, t_v2 = tg["Company 2030 (-75% vs 2015)"], tg["CNZS V2 overarching, NZ 2050"]

    # ---- Figure 5: pathways of the hotspot sectors ----------------------------------------------
    pw = res.case.tables["pathways.csv"]
    secs = ["Supplier electricity", "Use-phase electricity", "Air freight", "Chemical process & feedstock",
            "Semiconductor & display process gases", "Other upstream", "Industrial heat & fuels", "Aluminium"]
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.2), sharex=True, sharey=True)
    ls = {"Net-Zero": ":", "Stated policies": "-", "Current policies": "--"}
    for ax, sec in zip(axes.flat, secs):
        d = pw[pw["sector"] == sec]
        reg = "Asia & RoW" if sec == "Supplier electricity" else "North America" if sec == "Use-phase electricity" else "*"
        for scen, style_ in ls.items():
            q = d[(d["pathway_scenario"] == scen) & (d["region"] == reg)].sort_values("year")
            ax.plot(q["year"], q["fraction"], ls=style_, color=ACCENT, lw=1.6, label=scen)
        ax.set_title(sec + ("" if reg == "*" else f" ({reg})"), fontsize=8, color=INK, loc="left")
        ax.set_ylim(0, 1.05)
        style(ax)
    axes[0, 0].legend(frameon=False, fontsize=7)
    fig.supylabel("fraction of the 2025 emission factor", fontsize=8, color=INK)
    fig.tight_layout()
    fig.savefig(OUT / "fig5_pathways.png", dpi=200)
    plt.close(fig)

    # ---- Figure 6: active emissions per scenario combination vs targets ---------------------------
    t = res.totals
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), sharey=True)
    for ax, s in zip(axes, res.case.pathway_scenarios):
        for p, c in SCEN_COL.items():
            q = t[(t["portfolio_scenario"] == p) & (t["pathway_scenario"] == s)].sort_values("year")
            ax.plot(q["year"], q["e_active"] / MT, color=c, lw=1.6, label=p)
        ax.scatter([2030], [t_co / MT], marker="_", s=300, color=INK, zorder=4)
        ax.scatter([2030], [t_v2 / MT], marker="_", s=300, color=MUTED, zorder=4)
        ax.scatter([2050], [tg["Company 2050 (-90% vs 2015)"] / MT], marker="_", s=300, color=INK, zorder=4)
        ax.set_title(s, fontsize=9, color=INK, loc="left")
        ax.set_ylim(0, 17)
        style(ax)
    axes[0].annotate("company 2030", (2030, t_co / MT), xytext=(6, -10), textcoords="offset points", fontsize=7)
    axes[0].annotate("CNZS V2 (NZ 2050)", (2030, t_v2 / MT), xytext=(6, 3), textcoords="offset points",
                     fontsize=7, color=MUTED)
    axes[0].annotate("company 2050", (2050, tg["Company 2050 (-90% vs 2015)"] / MT), xytext=(-60, 6),
                     textcoords="offset points", fontsize=7)
    axes[0].set_ylabel("scope 3 active (reported basis), Mt CO$_2$e", fontsize=8, color=INK)
    axes[2].legend(frameon=False, fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / "fig6_scenarios_vs_targets.png", dpi=200)
    plt.close(fig)

    # ---- Figure 7: decomposition 2030, reference portfolio, stated policies -----------------------
    base = res.base_total
    fz, ps = val(res, "e_frozen"), val(res, "e_passive")
    ex, ac = val(existing), val(res)
    steps = [("Type II base 2025\n(before clean electricity)", base, None),
             ("Portfolio growth", fz - base, WARN), ("Market (sector pathways)", ps - fz, ACCENT),
             ("Company: programmes\nin place in 2025", ex - ps, GOOD),
             ("Company: additional\nmeasures 2025-30", ac - ex, "#7fb08a"), ("Active 2030", ac, None)]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    level = 0.0
    for i, (lab, v, col) in enumerate(steps):
        if col is None:
            ax.bar(i, v / MT, color=INK, width=0.6)
            ax.text(i, v / MT + 0.4, f"{v / MT:.1f}", ha="center", fontsize=8, color=INK)
            level = v
        else:
            lo = min(level, level + v)
            ax.bar(i, abs(v) / MT, bottom=lo / MT, color=col, width=0.6)
            ax.text(i, max(level, level + v) / MT + 0.4, f"{v / MT:+.1f}", ha="center", fontsize=8, color=INK)
            level += v
    for name, val_, c in [("company 2030", t_co, INK), ("CNZS V2, NZ 2050", t_v2, MUTED)]:
        ax.axhline(val_ / MT, color=c, ls="--", lw=0.8)
        ax.text(2.5, val_ / MT + 0.3, name, fontsize=7, color=c, ha="center")
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=7)
    ax.set_ylabel("Mt CO$_2$e", fontsize=8, color=INK)
    ax.set_title("2030, reference portfolio, stated-policies pathways", fontsize=8, color=MUTED, loc="left")
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig7_decomposition_2030.png", dpi=200)
    plt.close(fig)

    # ---- Figure 8: feasibility, gap to targets 2030 -----------------------------------------------
    f = res.feasibility[res.feasibility["year"] == NEAR]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for ax, amb in zip(axes, ["Company 2030 (-75% vs 2015)", "CNZS V2 overarching, NZ 2050"]):
        g = f[f["ambition"] == amb].pivot_table(index="portfolio_scenario", columns="pathway_scenario",
                                                values="gap_active") / MT
        g = g.loc[list(SCEN_COL), res.case.pathway_scenarios]
        lim = max(abs(g.values).max(), 0.5)
        ax.imshow(g.values, cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto")
        for i in range(g.shape[0]):
            for j in range(g.shape[1]):
                ax.text(j, i, f"{g.values[i, j]:+.1f}", ha="center", va="center", fontsize=8, color=INK)
        ax.set_xticks(range(g.shape[1]), g.columns, fontsize=7)
        ax.set_yticks(range(g.shape[0]), g.index, fontsize=7)
        ax.set_title(f"{amb}: active minus target, Mt", fontsize=8, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig8_feasibility_2030.png", dpi=200)
    plt.close(fig)

    # ---- Figure 9: what is left: active emissions by sector, 2025 vs 2030 -------------------------
    d = res.detail[(res.detail["portfolio_scenario"] == REF_P) & (res.detail["pathway_scenario"] == REF_S)]
    by = d[d["year"].isin([2025, NEAR])].groupby(["sector", "year"])["e_active"].sum().unstack() / MT
    has_measure = set(res.case.tables["measures.csv"]["sector"])
    by = by.sort_values(NEAR)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    y = np.arange(len(by))
    ax.barh(y + 0.2, by[2025], height=0.4, color="#c8d0d8", label="2025 (reported basis)")
    ax.barh(y - 0.2, by[NEAR], height=0.4, color=[GOOD if s in has_measure else WARN for s in by.index],
            label=f"{NEAR}: green = company measure, orange = market only")
    ax.set_yticks(y, by.index, fontsize=7)
    ax.set_xlabel("active emissions, Mt CO$_2$e (reference portfolio, stated policies)", fontsize=8, color=INK)
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig9_residual_by_sector.png", dpi=200)
    plt.close(fig)

    priority_matrix(res, OUT / "fig10_priority_matrix.png")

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


def res_e_share(res: sipd.Results) -> float:
    cal = pd.read_csv(CASE / "_calibration.csv").set_index("stage")["factor"]
    return float(cal["electricity share of net production"])


if __name__ == "__main__":
    main()
