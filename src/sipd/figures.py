"""Figures in the visual language of the SIPD dissertation (chapter 5, Figures 5.4 to 5.14).

Each function reproduces one figure type of the exemplary application, with its colour scheme,
for any case. Only the form is taken over; all numbers come from the case results.

    baseline_bar          Fig. 5.4   base-year emissions by sector, one stacked bar
    hotspot_bars          Fig. 5.5   hotspot screening with materiality threshold
    target_trajectories   Fig. 5.6   target trajectories
    pathway_panels        Fig. 5.7   Type III trajectories per sector, region and scenario
    measure_assignment    Fig. 5.8   Type IV measure assignment with crossover deactivation
    scenario_fan          Fig. 5.9 / 5.10   passive and active scenario fans
    oem_reduction_area    Fig. 5.11  company-attributable reduction per pathway scenario
    decomposition_bars    Fig. 5.12  decomposition of target-year emissions, with rho
    priority_bubbles      Fig. 5.13  reduction measure priority matrix
    intensity_diagram     Fig. 5.14  product emission intensity with scenario range
"""
from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

# ---- colour scheme, taken from the vector graphics of the dissertation ------------------------
NAVY = "#0e2b38"          # dark blue: hotspots, OEM measures, active scenarios, electricity
NAVY_2 = "#002a39"        # baseline supply-chain lead colour
SLATE = "#355862"
CRIMSON = "#bd213f"       # market-driven reduction, passive scenarios
RED = "#ae3242"           # steel / ICE
PLUM = "#552c3c"          # portfolio-driven reduction
PLUM_2 = "#5b293c"        # battery
YELLOW = "#f5c243"        # aluminium / PHEV
USE_1, USE_2 = "#fdcf20", "#f5b42b"   # use stage: fuel, electricity
TARGET_2 = "#fdcf22"      # second (less ambitious) target trajectory
LIGHT = "#e8eaed"         # remaining emissions
SCREEN = "#c0d1d4"        # non-material sectors in the hotspot screen
GRID = "#d9d9d9"
SUPPLY_SHADES = ["#002a39", "#355862", "#7f959b", "#82979d", "#84999e", "#899da3", "#8ba0a5",
                 "#c6ced3", "#edeef0"]
USE_SHADES = [USE_1, USE_2, "#f8c44a", "#fbd96b"]
PASSIVE = ["#7a1329", "#bd213f", "#d85e75"]   # per pathway scenario, most ambitious first
ACTIVE = ["#0e2b38", "#3d5761", "#7d93a0"]
AREA_FILL = ["#5d737b", "#809198", "#c0cacc"]
AREA_EDGE = ["#37494f", "#56666d", "#8c969a"]
REGION_LINE = ["#001827", "#496972", "#8e99a1"]
STAGE_COL = ["#708890", "#002b39", "#94a3a8"]
SINGLE_COL = "#274b56"
SECTOR_COL = [RED, YELLOW, PLUM_2, NAVY, "#7d93a0", "#d85e75", "#809198", "#c6ced3"]
GROUP_COL = [NAVY, YELLOW, RED]
PORTFOLIO_LS = ["-", (0, (4, 2)), (0, (1, 1)), (0, (5, 1.5, 1, 1.5))]
MT = 1e9

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 7,
    "axes.edgecolor": "#000000",
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "mathtext.default": "regular",
})
CO2 = "Mt CO$_2$eq"


def _save(fig, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return path


def _clean(ax, grid: str = "y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.6)
        ax.set_axisbelow(True)


def _halo(t, w: float = 2.0):
    t.set_path_effects([pe.withStroke(linewidth=w, foreground="white")])
    return t


# ---- Fig. 5.4 ----------------------------------------------------------------------------------
def baseline_bar(by_sector: pd.Series, use_sectors: Iterable[str], path: Path,
                 unit_label: str = CO2, labels: tuple[str, str] = ("supply chain", "use stage")) -> Path:
    """One horizontal bar, supply-chain sectors in blue-grey shades, use-stage sectors in yellow."""
    use_sectors = list(use_sectors)
    s = by_sector / MT
    sup = s[~s.index.isin(use_sectors)].sort_values(ascending=False)
    use = s[s.index.isin(use_sectors)].sort_values(ascending=False)
    cols = {k: SUPPLY_SHADES[min(i, len(SUPPLY_SHADES) - 1)] for i, k in enumerate(sup.index)}
    cols.update({k: USE_SHADES[i % len(USE_SHADES)] for i, k in enumerate(use.index)})
    order = list(sup.index) + list(use.index)
    total = s.sum()
    fig, ax = plt.subplots(figsize=(6.3, 1.9))
    left = 0.0
    for k in order:
        ax.barh(0, s[k], left=left, height=0.6, color=cols[k], lw=0)
        left += s[k]
    for lo, hi, col, share in [(0, sup.sum(), NAVY_2, sup.sum() / total),
                               (sup.sum(), total, "#ffc100", use.sum() / total)]:
        if hi - lo <= 0:
            continue
        y = 0.38
        ax.plot([lo, lo, hi, hi], [y, y + 0.04, y + 0.04, y], color=col, lw=0.9, clip_on=False)
        ax.plot([(lo + hi) / 2] * 2, [y + 0.04, y + 0.08], color=col, lw=0.9, clip_on=False)
        ax.text((lo + hi) / 2, y + 0.11, f"{share:.1%}", ha="center", va="bottom", color=col,
                fontsize=7, fontweight="bold")
    ax.text(total * 1.01, 0, f"{total:.1f}", rotation=270, va="center", ha="left", fontsize=8,
            fontweight="bold")
    ax.set_ylim(-0.4, 0.6)
    ax.set_xlim(0, total * 1.04)
    ax.set_yticks([])
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.set_xlabel(unit_label, loc="right", fontsize=6.5, labelpad=1)
    ax.legend([Patch(color=cols[k]) for k in order], order, loc="upper center", bbox_to_anchor=(0.45, -0.3),
              ncol=5, frameon=False, fontsize=6, handlelength=0.7, handleheight=0.7, columnspacing=1.2)
    return _save(fig, path)


# ---- Fig. 5.5 ----------------------------------------------------------------------------------
def hotspot_bars(table: pd.DataFrame, theta: float, factor: float, path: Path) -> Path:
    """Shares in descending order; hotspots dark, sensitivity-screened hatched with dashed box."""
    t = table.sort_values("share", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.3, 0.22 * len(t) + 0.8))
    y = np.arange(len(t))[::-1]
    for yi, (_, r) in zip(y, t.iterrows()):
        if r["reason"] == "materiality":
            ax.barh(yi, r["share"], height=0.8, color=NAVY_2, lw=0)
            ax.text(0.003, yi, f"{r['share']:.1%}", va="center", color="white", fontsize=6.5)
        elif r["reason"] == "sensitivity":
            ax.barh(yi, r["share"], height=0.8, color="#5d737b", hatch="////", edgecolor="#8ba0a5", lw=0)
            ax.barh(yi, r["adjusted_share"], height=0.8, fill=False, ls="--", edgecolor=NAVY, lw=0.7)
            ax.text(0.003, yi, f"{r['share']:.1%}", va="center", color="white", fontsize=6.5)
            ax.text(r["adjusted_share"] + 0.004, yi, f"{factor:g} * $E_s$ = {r['adjusted_share']:.1%}",
                    va="center", fontsize=6.5)
        else:
            ax.barh(yi, r["share"], height=0.8, color=SCREEN, lw=0)
    ax.axvline(theta, color="black", lw=1.0)
    ax.text(theta, len(t) - 0.2, f"$\\theta$ = {theta:.1%}", ha="left", va="bottom", fontsize=7,
            family="serif")
    ax.set_yticks(y, t["sector"], fontsize=7)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlim(0, max(t["share"].max(), t["adjusted_share"].max()) * 1.05)
    ax.set_ylim(-0.6, len(t) - 0.4)
    ax.set_xlabel("Share of base year portfolio emissions", fontsize=7)
    _clean(ax, "x")
    ax.spines["left"].set_visible(False)
    return _save(fig, path)


# ---- Fig. 5.6 ----------------------------------------------------------------------------------
def target_trajectories(lines: Sequence[tuple[str, list[tuple[int, float]]]], path: Path,
                        annotations: dict[int, str] | None = None) -> Path:
    """Target lines with diamond markers and value labels. First line navy, second yellow."""
    cols = [NAVY_2, TARGET_2, "#7d93a0", "#c6ced3"]
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    pts_all: dict[int, list[float]] = {}
    for i, (name, pts) in enumerate(lines):
        xs, ys = zip(*pts)
        ys = [v / MT for v in ys]
        ax.plot(xs, ys, color=cols[i], lw=1.3, marker="D", ms=4, label=name, zorder=3)
        for x, v in list(zip(xs, ys))[1:]:
            pts_all.setdefault(x, []).append(v)
    for x, vs in pts_all.items():   # highest label above, lowest below, others to the right
        vs = sorted(set(round(v, 2) for v in vs), reverse=True)
        for j, v in enumerate(vs):
            off, va, ha = ((0, 6), "bottom", "center") if j == 0 else \
                ((0, -7), "top", "center") if j == len(vs) - 1 else ((7, 0), "center", "left")
            ax.annotate(f"{v:.1f}", (x, v), xytext=off, textcoords="offset points", ha=ha, va=va,
                        fontsize=6.5, color="#595959")
    first = lines[0][1][0]
    ax.text(first[0], first[1] / MT * 1.04, f"{first[1] / MT:.1f}", ha="left", va="bottom", fontsize=6.5,
            color="#595959")
    ax.set_ylim(0, None)
    ax.set_ylabel(CO2, fontsize=6.5)
    _clean(ax, "y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    if annotations:
        for x, txt in annotations.items():
            ax.text(x, -0.16, txt, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=6.5)
    ax.legend(frameon=False, fontsize=6.5, loc="upper right")
    return _save(fig, path)


# ---- Fig. 5.7 ----------------------------------------------------------------------------------
def pathway_panels(pathways: pd.DataFrame, sectors: Sequence[str], regions: Sequence[str],
                   scenarios: Sequence[str], path: Path, ncols: int = 2,
                   region_labels: dict[str, str] | None = None) -> Path:
    """One panel per sector; colour = region, line style = scenario (solid, dashed, dotted).
    Rows with region '*' (global pathway) are drawn in the first region colour."""
    region_labels = region_labels or {}
    if "region" not in pathways:
        pathways = pathways.assign(region="*")
    styles = ["-", (0, (4, 2)), (0, (1, 1))]
    nrows = int(np.ceil(len(sectors) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(6.3, 1.85 * nrows + 0.5), squeeze=False)
    handles = {}
    for ax, sec in zip(axes.flat, sectors):
        d = pathways[pathways["sector"] == sec]
        regs = list(regions) if (d["region"] != "*").any() else ["*"]
        for ri, reg in enumerate(regs):
            for si, scen in enumerate(scenarios):
                q = d[(d["pathway_scenario"] == scen) & (d["region"] == reg)].sort_values("year")
                if q.empty:
                    continue
                lab = f"{scen} {region_labels.get(reg, 'global' if reg == '*' else reg)}"
                h, = ax.plot(q["year"], q["fraction"], color=REGION_LINE[ri], ls=styles[si], lw=1.1)
                handles.setdefault(lab, h)
        ax.set_title(sec, fontsize=7.5, fontweight="bold", loc="left")
        ax.set_ylim(0, 1.02)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
        ax.set_xlim(pathways["year"].min(), pathways["year"].max())
        _clean(ax, "y")
        for s in ("left",):
            ax.spines[s].set_visible(False)
        ax.tick_params(length=0, labelsize=6.5)
    for ax in list(axes.flat)[len(sectors):]:
        ax.axis("off")
    # legend: columns = regions, rows = scenarios (as in the dissertation)
    labs = list(handles)
    order = sorted(labs, key=lambda l: ([l.endswith(" " + region_labels.get(r, r)) for r in list(regions) + ["global"]]
                                        .index(True) if any(l.endswith(" " + region_labels.get(r, r))
                                                            for r in list(regions) + ["global"]) else 9,
                                        [l.startswith(s) for s in scenarios].index(True)))
    fig.legend([handles[l] for l in order], order, loc="lower center", ncol=len(regions) + 1, frameon=False,
               fontsize=6.3, bbox_to_anchor=(0.5, -0.02), handlelength=2.6)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    return _save(fig, path)


# ---- Fig. 5.8 ----------------------------------------------------------------------------------
def measure_assignment(alpha: pd.DataFrame, measures: pd.DataFrame, path: Path, end_year: int,
                       region_order: Sequence[str], short_labels: dict[str, str] | None = None) -> Path:
    """Bars per sector and region from the first year with coverage; hatched where the measure is
    switched off at crossover. ``alpha`` = Results.alpha filtered to one portfolio and one pathway
    scenario (the most ambitious one, where crossovers occur)."""
    a = alpha.sort_values("year").copy()
    started = a["alpha"].gt(0).groupby([a["sector"], a["region"], a["measure"]]).cummax()
    a = a[started & (a["alpha"].gt(0) | ~a["active"])]
    rows = []
    for sec in a["sector"].drop_duplicates():
        for reg in region_order:
            q = a[(a["sector"] == sec) & (a["region"] == reg)]
            if not q.empty:
                rows.append((sec, reg, q))
    sector_ms = {sec: list(a[a["sector"] == sec].groupby("measure")["year"].min().sort_values().index)
                 for sec in a["sector"].unique()}
    mcol = {}
    for sec, ms in sector_ms.items():
        for i, m in enumerate(ms):
            mcol[m] = SINGLE_COL if len(ms) == 1 else STAGE_COL[i % len(STAGE_COL)]
    n = len(rows)
    fig, ax = plt.subplots(figsize=(6.3, 0.2 * n + 1.3))
    y0 = a["year"].min()
    for i, (sec, reg, q) in enumerate(rows):
        y = n - 1 - i
        ms = list(q["measure"].drop_duplicates())
        h = 0.62 / len(ms)
        for j, m in enumerate(ms):
            qm = q[q["measure"] == m].sort_values("year")
            yy = y + 0.31 - h * (j + 0.5)
            start = qm["year"].min()
            on = qm[qm["active"]]
            off = qm[~qm["active"]]
            if not on.empty:
                ax.barh(yy, on["year"].max() + 1 - start, left=start, height=h * 0.95, color=mcol[m], lw=0)
                ax.text(start + (on["year"].max() + 1 - start) / 2, yy, m, ha="center", va="center",
                            color="white", fontsize=max(4.5, 6 * h / 0.62), fontweight="bold")
            if not off.empty:
                s0 = off["year"].min()
                ax.barh(yy, end_year + 1 - s0, left=s0, height=h * 0.95, color="white", hatch="//////",
                        edgecolor="#94a3a8", lw=0.4)
        ax.text(y0 - 0.3, y, reg, ha="right", va="center", fontsize=6.3)
        ax.axhline(y - 0.5, color="#d6dee1", lw=0.5)
    # sector label boxes on the left
    secs = [r[0] for r in rows]
    for sec in dict.fromkeys(secs):
        idx = [i for i, s in enumerate(secs) if s == sec]
        top, bot = n - 1 - idx[0] + 0.5, n - 1 - idx[-1] - 0.5
        x_box = y0 - (end_year - y0) * 0.27
        ax.add_patch(Rectangle((x_box, bot + 0.04), (end_year - y0) * 0.045, top - bot - 0.08, color=NAVY,
                               clip_on=False))
        lab = textwrap.fill((short_labels or {}).get(sec, sec), 13, break_long_words=False)
        ax.text(x_box + (end_year - y0) * 0.0225, (top + bot) / 2, lab, rotation=90, ha="center", va="center",
                color="white", fontsize=5.2 if "\n" in lab else 6.3, fontweight="bold", linespacing=0.95)
        ax.axhline(bot, color=NAVY, lw=0.8, xmin=-0.27, clip_on=False)
    ax.set_xlim(y0, end_year + 1)
    ax.set_ylim(-0.5, n - 0.5)
    ax.set_yticks([])
    ax.set_xlabel("Year", fontsize=7, fontweight="bold")
    ax.grid(axis="x", color="#94a3a8", ls=(0, (3, 3)), lw=0.4)
    ax.set_axisbelow(True)
    # legend per sector
    mdesc = measures.drop_duplicates("measure").set_index("measure")["technology"]
    hs = []
    for sec, ms in sector_ms.items():
        hs.append((Patch(visible=False), sec))
        hs += [(Patch(color=mcol[m]), f"{m} ({textwrap.shorten(str(mdesc.get(m, '')), 42, placeholder=' ...')})") for m in ms]
    hs.append((Patch(facecolor="white", hatch="//////", edgecolor="#94a3a8"), "Deactivated (crossover)"))
    leg = ax.legend([h for h, _ in hs], [l for _, l in hs], loc="upper left", bbox_to_anchor=(-0.27, -0.13),
                    ncol=3, frameon=False, fontsize=5.3, handlelength=0.9, handleheight=0.8)
    for txt in leg.get_texts():
        if txt.get_text() in sector_ms:
            txt.set_fontweight("bold")
            txt.set_fontsize(6)
    return _save(fig, path)


# ---- Fig. 5.9 / 5.10 ---------------------------------------------------------------------------
def scenario_fan(totals: pd.DataFrame, column: str, portfolios: Sequence[str], pathways: Sequence[str],
                 ref: tuple[str, str], targets: Sequence[tuple[str, int, float]], label_years: Sequence[int],
                 path: Path, sector_title: str = "Sector") -> Path:
    """All portfolio x pathway lines with the shaded envelope. column = e_passive (red) or e_active
    (blue). targets = (label, year, value): dotted black lines with label and value."""
    cols = PASSIVE if column == "e_passive" else ACTIVE
    band = cols[1]
    fig = plt.figure(figsize=(6.3, 3.7))
    ax = fig.add_axes((0.08, 0.36, 0.86, 0.6))
    t = totals.copy()
    t["v"] = t[column] / MT
    env = t.groupby("year")["v"].agg(["min", "max"])
    ax.fill_between(env.index, env["min"], env["max"], color=band, alpha=0.16, lw=0)
    ax.plot(env.index, env["max"], color=cols[2], lw=0.6, alpha=0.6)
    for pi, p in enumerate(portfolios):
        for si, s in enumerate(pathways):
            q = t[(t["portfolio_scenario"] == p) & (t["pathway_scenario"] == s)].sort_values("year")
            ax.plot(q["year"], q["v"], color=cols[si], ls=PORTFOLIO_LS[pi % 4], lw=0.9)
    for yr in label_years:
        e = t[t["year"] == yr]
        r = e[(e["portfolio_scenario"] == ref[0]) & (e["pathway_scenario"] == ref[1])]["v"].iloc[0]
        for v, c, dy in [(e["v"].max(), cols[2], 6), (r, cols[1], 0), (e["v"].min(), cols[0], -6)]:
            _halo(ax.annotate(f"{v:.1f}", (yr, v), xytext=(4, dy), textcoords="offset points", fontsize=6.5,
                              color=c, fontweight="bold", va="center"))
    x0 = t["year"].min()
    for lab, yr, val in targets:
        ax.plot([x0, yr], [val / MT] * 2, color="black", ls=(0, (2, 1.5)), lw=0.9)
        ax.plot([yr], [val / MT], marker="o", color="black", ms=2.5)
        _halo(ax.text(x0 + 0.4, val / MT, f"{lab}", fontsize=6.3, fontweight="bold", va="bottom"), 2.5)
        _halo(ax.text(x0 + 0.4, val / MT, f"{val / MT:.1f} {CO2}", fontsize=5.8, va="top"), 2.5)
    ax.set_xlim(x0, t["year"].max())
    ax.set_ylim(0, None)
    ax.set_ylabel(CO2, fontsize=6.5)
    _clean(ax, "y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    # legend matrix: rows = portfolios, columns = pathway scenarios
    lg = fig.add_axes((0.3, 0.02, 0.45, 0.22))
    lg.set_xlim(0, len(pathways) + 1.2)
    lg.set_ylim(-0.5, len(portfolios) + 1.2)
    lg.axis("off")
    lg.text(1.2 + len(pathways) / 2, len(portfolios) + 0.95, sector_title, ha="center", fontsize=6.3,
            fontweight="bold")
    for si, s in enumerate(pathways):
        lg.text(1.7 + si, len(portfolios) + 0.35, s, ha="center", fontsize=6, color=cols[si], fontweight="bold")
    for pi, p in enumerate(portfolios):
        y = len(portfolios) - 1 - pi + 0.4
        lg.text(1.0, y, p, ha="right", va="center", fontsize=6)
        for si in range(len(pathways)):
            lg.plot([1.35 + si, 2.05 + si], [y, y], color=cols[si], ls=PORTFOLIO_LS[pi % 4], lw=0.9)
    lg.text(-0.55, len(portfolios) / 2, "Portfolio", rotation=90, ha="center", va="center", fontsize=6.3,
            fontweight="bold")
    return _save(fig, path)


# ---- Fig. 5.11 ---------------------------------------------------------------------------------
def oem_reduction_area(totals: pd.DataFrame, pathways: Sequence[str], label_years: Sequence[int], path: Path,
                       ylabel: str = "$\\Delta E_{committed}$ [Mt CO$_2$eq]") -> Path:
    """Passive minus active, averaged over portfolio scenarios, one area per pathway scenario."""
    t = totals.assign(d=(totals["e_passive"] - totals["e_active"]) / MT)
    g = t.groupby(["pathway_scenario", "year"])["d"].mean().unstack(0)
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    for si in reversed(range(len(pathways))):
        s = pathways[si]
        ax.fill_between(g.index, 0, g[s], color=AREA_FILL[si], lw=0.8, edgecolor=AREA_EDGE[si], label=s)
    for si, s in enumerate(pathways):
        for yr in label_years:
            v = g.loc[yr, s]
            _halo(ax.text(yr, v + 0.3, f"{v:.1f}", ha="center", va="bottom", fontsize=6.3, fontweight="bold"))
        pk = g[s].idxmax()
        if pk not in label_years:
            _halo(ax.text(pk, g.loc[pk, s] + 0.3, f"{g.loc[pk, s]:.1f}", ha="center", va="bottom",
                          fontsize=6.3, fontweight="bold"))
    ax.set_xlim(g.index.min(), g.index.max())
    ax.set_ylim(0, g.max().max() * 1.15)
    ax.set_ylabel(ylabel, fontsize=6.5)
    _clean(ax, "y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    h, lab = ax.get_legend_handles_labels()
    ax.legend(h, lab, frameon=False, fontsize=6.3, loc="upper right", handlelength=1, handleheight=1)
    return _save(fig, path)


# ---- Fig. 5.12 ---------------------------------------------------------------------------------
def decomposition_bars(dec: pd.DataFrame, year: int, base_total: float, portfolios: Sequence[str],
                       pathways: Sequence[str], targets: Sequence[tuple[str, float]], path: Path,
                       base_year: int) -> Path:
    """Remaining (E_active), OEM measures (with rho), market-driven, portfolio-driven reduction.
    If the portfolio raises emissions (frozen > base), that part is shown hatched beyond the base."""
    d = dec[dec["year"] == year].set_index(["portfolio_scenario", "pathway_scenario"])
    rows = [(p, s) for p in portfolios for s in pathways]
    n = len(rows)
    fig, ax = plt.subplots(figsize=(6.3, 0.27 * n + 1.3))
    base = base_total / MT
    xmax = max(base, d["e_frozen"].max() / MT)
    growth = False
    for i, (p, s) in enumerate(rows):
        r = d.loc[(p, s)]
        y = n - 1 - i + (portfolios.index(p)) * 0  # grouped below
        act, ps, fz = r["e_active"] / MT, r["e_passive"] / MT, r["e_frozen"] / MT
        kw = dict(height=0.78, edgecolor="#cfd3d7", lw=0.4)
        ax.barh(y, act, color=LIGHT, **kw)
        ax.barh(y, ps - act, left=act, color=NAVY, **kw)
        ax.barh(y, fz - ps, left=ps, color=CRIMSON, **kw)
        if fz <= base:
            ax.barh(y, base - fz, left=fz, color=PLUM, **kw)
        else:
            growth = True
            ax.barh(y, fz - base, left=base, color="none", hatch="/////", edgecolor=PLUM, lw=0.4, height=0.78)
        ax.text(1.0, y, f"{act:.1f} {CO2}", va="center", fontsize=5.6, color="#1a1a1a")
        if ps - act > 0.03 * xmax:
            ax.text(act + (ps - act) / 2, y, f"{r['rho']:.1%}", ha="center", va="center", color="white",
                    fontsize=5.4, fontweight="bold")
        ax.text(-0.6, y, s, ha="right", va="center", fontsize=6)
    for gi, p in enumerate(portfolios):
        ys = [n - 1 - i for i, r in enumerate(rows) if r[0] == p]
        ax.text(-xmax * 0.2, np.mean(ys), p, rotation=90, ha="center", va="center", fontsize=6.3,
                fontweight="bold")
        if gi:
            ax.axhline(max(ys) + 0.5, color=GRID, lw=0.6)
    for k, (lab, v) in enumerate(sorted(targets, key=lambda x: x[1])):
        ax.axvline(v / MT, color="black", ls=(0, (3, 2)), lw=0.8)
        ax.text(v / MT, n - 0.1, f"{lab}\n{v / MT:.1f} {CO2}", ha="right" if k == 0 else "left",
                va="bottom", fontsize=5.6, fontweight="bold")
    ax.axvline(base, color="black", lw=0.6)
    ticks = [x for x in ax.get_xticks() if 0 <= x < base * 0.93] + [base]
    ax.set_xticks(ticks, [f"{x:g}" for x in ticks[:-1]] + [f"{base:.1f}"], fontsize=6.3)
    ax.set_xlim(0, xmax * 1.01)
    ax.set_ylim(-0.6, n - 0.3)
    ax.set_yticks([])
    ax.set_xlabel(CO2, fontsize=6.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    hs = [(Patch(facecolor=LIGHT, edgecolor="#cfd3d7"), "Remaining emissions (E_active)"),
          (Patch(color=NAVY), "OEM reduction measures (ΔE = E_passive − E_active), label: ρ"),
          (Patch(color=CRIMSON), f"Market-driven reduction (Baseline {year} − E_passive)"),
          (Patch(color=PLUM), f"Portfolio-driven reduction (Baseline {base_year} − Baseline {year})")]
    if growth:
        hs.append((Patch(facecolor="white", hatch="/////", edgecolor=PLUM),
                   f"Portfolio-driven increase (Baseline {year} − Baseline {base_year})"))
    ax.legend([h for h, _ in hs], [l for _, l in hs], loc="upper center", bbox_to_anchor=(0.45, -0.1 - 1.2 / n),
              ncol=2, frameon=False, fontsize=6, handlelength=1.6)
    return _save(fig, path)


# ---- Fig. 5.13 ---------------------------------------------------------------------------------
def priority_bubbles(priority: pd.DataFrame, sectors_with_measures: Iterable[str], path: Path,
                     region_codes: dict[str, str], leverage_label: str = "Procurement Leverage L") -> Path:
    """Outer circle = dE_max, inner circle = dE_committed, label = region code. A small filled
    circle marks a sector whose pathway already reaches the measure (no remaining potential)."""
    p = priority[priority["sector"].isin(list(sectors_with_measures))].copy()
    secs = list(dict.fromkeys(p.sort_values("PS", ascending=False)["sector"]))
    scol, free = {}, [RED, PLUM_2, "#7d93a0", "#d85e75", "#809198"]
    for s_ in secs:   # dissertation convention: electricity navy, aluminium yellow, steel red, battery plum
        low = s_.lower()
        if "alumin" in low and YELLOW not in scol.values():
            scol[s_] = YELLOW
        elif "electric" in low and NAVY not in scol.values():
            scol[s_] = NAVY
        elif "steel" in low and RED not in scol.values():
            scol[s_] = RED
        elif "batter" in low and PLUM_2 not in scol.values():
            scol[s_] = PLUM_2
    for s_ in secs:
        if s_ not in scol:
            left = [c for c in free + SECTOR_COL if c not in scol.values()]
            scol[s_] = left[0] if left else SECTOR_COL[len(scol) % len(SECTOR_COL)]
    vmax = max(p["dE_max"].max(), 1e-9)
    smax = 2600.0
    # offset overlapping bubbles slightly, as in the dissertation
    p["key"] = list(zip(p["leverage"].round(3), p["readiness"].round(3)))
    p["dx"] = 0.0
    p["dy"] = 0.0
    for _, g in p.groupby("key"):
        if len(g) > 1:
            ang = np.linspace(0, 2 * np.pi, len(g), endpoint=False) + np.pi / 4
            p.loc[g.index, "dx"] = 0.03 * np.cos(ang)
            p.loc[g.index, "dy"] = 0.03 * np.sin(ang)
    fig, ax = plt.subplots(figsize=(6.3, 4.4))
    for _, r in p.sort_values("dE_max", ascending=False).iterrows():
        x, y, c = r["leverage"] + r["dx"], r["readiness"] + r["dy"], scol[r["sector"]]
        if r["dE_max"] <= 0:
            ax.scatter(x, y, s=140, color=NAVY if c == NAVY else c, zorder=4)
            ax.text(x, y, region_codes.get(r["region"], r["region"]), ha="center", va="center", color="white",
                    fontsize=5, fontweight="bold", zorder=5)
            continue
        so = smax * r["dE_max"] / vmax
        si = smax * r["dE_committed"] / vmax
        ax.scatter(x, y, s=max(so, 40), facecolor=matplotlib.colors.to_rgba(c, 0.22), edgecolor=c, lw=0.8, zorder=3)
        ax.scatter(x, y, s=max(si, 12), color=c, zorder=4)
        txtc = "white" if si > 150 else c
        ax.text(x, y + (0 if si > 150 else 0.035), region_codes.get(r["region"], r["region"]), ha="center",
                va="center", color=txtc, fontsize=5, fontweight="bold", zorder=5)
    ax.axvline(0.5, color="black", ls=(0, (6, 4)), lw=0.8)
    ax.axhline(0.5, color="black", ls=(0, (6, 4)), lw=0.8)
    for x, y, txt in [(0.25, 0.97, "Selective Engagement"), (0.75, 0.97, "Quick Wins"),
                      (0.25, 0.02, "Monitor"), (0.75, 0.02, "Strategic Investment")]:
        ax.text(x, y, txt, ha="center", va="center", fontsize=6.5, style="italic")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0])
    ax.set_yticks([0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0])
    ax.grid(color=GRID, ls=(0, (4, 3)), lw=0.5)
    ax.set_xlabel(leverage_label, fontsize=8.5, fontweight="bold")
    ax.set_ylabel("Technology Readiness R", fontsize=8.5, fontweight="bold")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    hs = [(Patch(visible=False), "Sectors")]
    hs += [(plt.Line2D([], [], marker="o", ls="", color=scol[s], ms=6), s) for s in secs]
    hs += [(Patch(visible=False), ""), (Patch(visible=False), "Bubble size"),
           (plt.Line2D([], [], marker="o", ls="", ms=11, markerfacecolor=matplotlib.colors.to_rgba(PLUM_2, 0.22),
                       markeredgecolor=PLUM_2), "Outer: ΔE_max"),
           (plt.Line2D([], [], marker="o", ls="", ms=5, color=PLUM_2), "Inner: ΔE_committed"),
           (plt.Line2D([], [], marker="o", ls="", ms=6, color=NAVY),
            "Filled: sector pathway\nreaches the measure,\nno active sourcing required")]
    leg = ax.legend([h for h, _ in hs], [l for _, l in hs], loc="upper left", bbox_to_anchor=(1.02, 1.0),
                    frameon=False, fontsize=6, handletextpad=0.6, labelspacing=0.7)
    for txt in leg.get_texts():
        if txt.get_text() in ("Sectors", "Bubble size"):
            txt.set_fontweight("bold")
    return _save(fig, path)


# ---- Fig. 5.14 ---------------------------------------------------------------------------------
def intensity_diagram(rows: pd.DataFrame, thresholds: Sequence[tuple[str, float]], path: Path,
                      xlabel: str) -> Path:
    """rows: group, label, ref (bubble), lo, hi (scenario range), volume (bubble area).
    One band per group; diamond = volume-weighted group average; dashed lines = thresholds."""
    groups = list(dict.fromkeys(rows["group"]))
    gcol = {g: GROUP_COL[i % len(GROUP_COL)] for i, g in enumerate(groups)}
    n = len(rows)
    fig, ax = plt.subplots(figsize=(6.3, 0.32 * n + 1.4))
    vmax = rows["volume"].max()
    y = n - 1
    for g in groups:
        q = rows[rows["group"] == g]
        ys = []
        for _, r in q.iterrows():
            c = gcol[g]
            ax.plot([r["lo"], r["hi"]], [y, y], color=c, lw=0.8)
            ax.plot([r["lo"]] * 2, [y - 0.12, y + 0.12], color=c, lw=0.8)
            ax.plot([r["hi"]] * 2, [y - 0.12, y + 0.12], color=c, lw=0.8)
            ax.scatter(r["ref"], y, s=20 + 160 * r["volume"] / vmax, color=c, zorder=3, alpha=0.9)
            ax.text(r["hi"] + 0.8, y, r["label"], va="center", fontsize=5.8)
            ys.append(y)
            y -= 1
        avg = np.average(q["ref"], weights=q["volume"])
        ax.scatter(avg, np.mean(ys), marker="D", s=36, color=gcol[g], edgecolor="#666666", lw=0.8, zorder=4)
        ax.text(ax.get_xlim()[0], np.mean(ys), "", fontsize=1)
        ax.annotate(g, (0, np.mean(ys)), xycoords=("axes fraction", "data"), xytext=(-8, 0),
                    textcoords="offset points", ha="right", va="center", rotation=90, fontsize=6.5,
                    fontweight="bold", color=gcol[g])
        ax.axhline(y + 0.5, color="#bbbbbb", lw=0.6)
    for lab, v in thresholds:
        ax.axvline(v, color="black", ls=(0, (3, 2)), lw=0.9)
        ax.text(v, n - 0.35, lab, ha="center", va="bottom", fontsize=6, fontweight="bold")
    ax.set_ylim(y + 0.5, n - 0.4)
    ax.set_yticks([])
    ax.set_xlabel(xlabel, fontsize=6.5)
    ax.grid(axis="x", color="#e0e0e0", lw=0.6)
    ax.set_axisbelow(True)
    hs = [plt.Line2D([], [], marker="o", ls="", color="#888888", ms=3, label="Low volume"),
          plt.Line2D([], [], marker="o", ls="", color="#888888", ms=7, label="High volume"),
          plt.Line2D([], [], marker="|", ls="-", color="#666666", ms=5, lw=0.8, label="Scenario range"),
          plt.Line2D([], [], marker="D", ls="", markerfacecolor="#888888", markeredgecolor="#333333", ms=5,
                     label="Vol.-weighted average")]
    ax.legend(handles=hs, loc="upper right", frameon=True, fontsize=5.8, edgecolor="#dddddd", fancybox=False)
    return _save(fig, path)


# ---- Extension: Pareto front of the robust optimisation (line style of Fig. 5.6) ---------------
def pareto_lines(panels: Sequence[tuple[str, Sequence[tuple[str, pd.DataFrame]], Sequence[tuple[str, float]],
                                        Sequence[tuple[str, float, float]]]], path: Path) -> Path:
    """One panel per target year. Each panel: (title, curves, targets, points).

    curves: (label, frame with budget_usd and worst_e_active), drawn as Fig. 5.6 target lines
    (navy first, yellow second, grey after); targets: (label, kg) as dashed horizontal lines;
    points: (label, cost_usd, e_kg), e.g. the company plan, drawn as crimson diamonds."""
    cols = [NAVY_2, TARGET_2, "#7d93a0", "#c6ced3"]
    fig, axes = plt.subplots(1, len(panels), figsize=(6.3, 2.7), squeeze=False)
    for ax, (title, curves, targets, points) in zip(axes[0], panels):
        for i, (lab, c) in enumerate(curves):
            ax.plot(c["budget_usd"] / 1e9, c["worst_e_active"] / MT, color=cols[i], lw=1.3, marker="D", ms=2.8,
                    label=lab, zorder=3)
        for lab, v in targets:
            ax.axhline(v / MT, color=CRIMSON, lw=0.8, ls=(0, (4, 2)), zorder=2)
            _halo(ax.text(1.0, v / MT, lab, transform=ax.get_yaxis_transform(), ha="right", va="bottom",
                          fontsize=6, color=CRIMSON))
        for lab, x, v in points:
            ax.plot([x / 1e9], [v / MT], marker="D", ms=4.5, color=CRIMSON, mec="white", mew=0.5, zorder=4)
            _halo(ax.annotate(lab, (x / 1e9, v / MT), xytext=(5, 4), textcoords="offset points", fontsize=6,
                              color=CRIMSON))
        ax.set_title(title, fontsize=7, fontweight="bold", loc="left")
        ax.set_xlabel("Worst-case cumulative cost (USD bn)", fontsize=6.5)
        ax.set_ylabel(f"Worst-case active emissions ({CO2})", fontsize=6.5)
        ax.set_ylim(0, None)
        _clean(ax, "y")
        ax.legend(frameon=False, fontsize=6, loc="upper right")
    fig.tight_layout()
    return _save(fig, path)
