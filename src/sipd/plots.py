"""Standard figures: passive/active scenario fan and reduction-measure priority matrix."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .model import Results  # noqa: E402

INK = "#1f2933"
MUTED = "#7b8794"
PASSIVE = "#9aa5b1"
ACTIVE = "#2f6f8f"
TARGET = "#c2410c"


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(MUTED)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=INK, labelsize=9)


def scenario_fan(res: Results, path: Path) -> Path:
    t = res.totals.copy()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, col, colour, title in [(axes[0], "e_passive", PASSIVE, "Passive (Type III)"),
                                   (axes[1], "e_active", ACTIVE, "Active (Type III + IV)")]:
        wide = t.pivot_table(index="year", columns=["portfolio_scenario", "pathway_scenario"], values=col) / 1e9
        ax.fill_between(wide.index, wide.min(axis=1), wide.max(axis=1), color=colour, alpha=0.18, lw=0)
        for c in wide.columns:
            ax.plot(wide.index, wide[c], color=colour, lw=0.8, alpha=0.7)
        pref = res.case.config["portfolio"].get("reference")
        sref = res.case.config["pathways"].get("reference")
        if (pref, sref) in wide.columns:
            ax.plot(wide.index, wide[(pref, sref)], color=INK, lw=1.8, label=f"{pref} / {sref}")
            ax.legend(frameon=False, fontsize=8, loc="upper right")
        for _, tg in res.targets.iterrows():
            ax.scatter([tg["year"]], [tg["target"] / 1e9], marker="_", s=300, color=TARGET, zorder=5)
            ax.annotate(f"{tg['ambition']} {tg['year']}", (tg["year"], tg["target"] / 1e9),
                        textcoords="offset points", xytext=(-4, 5), ha="right", fontsize=8, color=TARGET)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
        ax.set_ylim(bottom=0)
        _style(ax)
    axes[0].set_ylabel("Mt CO$_2$eq", color=INK)
    fig.suptitle(f"{res.case.name}: portfolio emission scenarios", fontsize=11, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def priority_matrix(res: Results, path: Path) -> Path:
    p = res.priority.dropna(subset=["leverage", "readiness"]).copy()
    fig, ax = plt.subplots(figsize=(6.6, 5.6))
    scale = 1300 / max(p["dE_max"].max(), 1)
    # spread points that share the same (L, R) horizontally so they stay readable
    p["x"] = p["leverage"].astype(float)
    for _, g in p.groupby(["leverage", "readiness"]):
        if len(g) > 1:
            offs = np.linspace(-0.045, 0.045, len(g)) * (len(g) - 1)
            p.loc[g.index, "x"] = g["leverage"] + offs
    for _, r in p.iterrows():
        x, y = r["x"], r["readiness"]
        ax.scatter(x, y, s=r["dE_max"] * scale, facecolor="white", edgecolor=ACTIVE, lw=1.2, zorder=2)
        ax.scatter(x, y, s=max(r["dE_committed"], 0) * scale, color=ACTIVE, alpha=0.6, lw=0, zorder=3)
        radius_pt = np.sqrt(r["dE_max"] * scale) / 2
        ax.annotate(f"{r['sector']}\n{r['region']}", (x, y), textcoords="offset points",
                    xytext=(0, -radius_pt - 3), ha="center", va="top", fontsize=7, color=INK,
                    linespacing=0.95, zorder=4,
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    ax.axhline(0.5, color=MUTED, lw=0.8, ls="--")
    ax.axvline(0.5, color=MUTED, lw=0.8, ls="--")
    for (x, y), lab in {(0.03, 0.97): "Selective engagement", (0.97, 0.97): "Quick wins",
                        (0.03, 0.03): "Monitor", (0.97, 0.03): "Strategic investment"}.items():
        ax.text(x, y, lab, transform=ax.transAxes, ha="left" if x < 0.5 else "right",
                va="top" if y > 0.5 else "bottom", fontsize=8, color=MUTED)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Procurement leverage L", color=INK)
    ax.set_ylabel("Technology readiness R", color=INK)
    ax.set_title("Outer ring: max. reduction potential. Filled: committed.", fontsize=9, color=MUTED, loc="left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def all_figures(res: Results, out: str | Path) -> list[Path]:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    return [scenario_fan(res, out / "scenario_fan.png"), priority_matrix(res, out / "priority_matrix.png")]
