"""Standard figure set for ``sipd run``, in the visual language of the dissertation (see figures.py)."""
from __future__ import annotations

from pathlib import Path

from . import figures
from .model import Results

CODES = {"Europe": "EU", "North America": "NA", "Asia & RoW": "AS", "China": "CN", "USA": "US"}


def all_figures(res: Results, out: str | Path) -> list[Path]:
    out = Path(out)
    case = res.case
    P, S = case.portfolio_scenarios, case.pathway_scenarios
    ref = (P[0] if "reference" not in case.config.get("portfolio", {}) else case.config["portfolio"]["reference"],
           case.config.get("pathways", {}).get("reference", S[0]))
    tg = res.targets[res.targets["method"] != "aca"] if "method" in res.targets else res.targets
    years = sorted(tg["year"].unique())
    fan_targets = [(f"{r['ambition']}", int(r["year"]), float(r["target"])) for _, r in tg.iterrows()]
    hcfg = case.config["hotspot"]
    regions = list(case.config.get("regions", sorted(res.detail["region"].unique())))
    use = res.base.groupby("sector")["stage"].agg(lambda x: set(x) == {"use"})
    paths = [
        figures.baseline_bar(res.base.groupby("sector")["emissions"].sum(), use[use].index, out / "baseline.png"),
        figures.hotspot_bars(res.hotspots.table, hcfg["materiality_threshold"], hcfg["sensitivity_factor"],
                             out / "hotspots.png"),
        figures.pathway_panels(case.tables["pathways.csv"], res.dynamic_sectors, regions, S, out / "pathways.png",
                               ncols=3),
        figures.measure_assignment(res.alpha[(res.alpha["portfolio_scenario"] == ref[0])
                                             & (res.alpha["pathway_scenario"] == S[0])],
                                   case.tables["measures.csv"], out / "measures.png", case.end_year, regions),
        figures.scenario_fan(res.totals, "e_passive", P, S, ref, fan_targets, years, out / "passive_fan.png"),
        figures.scenario_fan(res.totals, "e_active", P, S, ref, fan_targets, years, out / "active_fan.png"),
        figures.oem_reduction_area(res.totals, S, list(range(years[0], case.end_year + 1, 5)),
                                   out / "oem_reduction.png"),
        figures.decomposition_bars(res.decomposition, years[0], res.base_total, P, S,
                                   [(r["ambition"], r["target"]) for _, r in tg[tg["year"] == years[0]].iterrows()],
                                   out / "decomposition.png", case.base_year),
        figures.priority_bubbles(res.priority, case.tables["measures.csv"]["sector"].unique(),
                                 out / "priority_matrix.png", {r: CODES.get(r, r[:2].upper()) for r in regions}),
    ]
    return paths
