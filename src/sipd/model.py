"""Run all five SIPD phases on a case and collect the results."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import accounting, evaluation, portfolio, scenarios
from .case import Case, load_case
from .factors import hotspot_sectors_with_pathways


@dataclass
class Results:
    case: Case
    volumes: pd.DataFrame
    activity: pd.DataFrame
    base: pd.DataFrame
    hotspots: accounting.HotspotResult
    dynamic_sectors: list[str]
    targets: pd.DataFrame
    detail: pd.DataFrame
    alpha: pd.DataFrame
    totals: pd.DataFrame
    feasibility: pd.DataFrame
    decomposition: pd.DataFrame
    priority: pd.DataFrame
    intensity: pd.DataFrame
    notes: list[str] = field(default_factory=list)

    @property
    def base_total(self) -> float:
        return float(self.base["emissions"].sum())

    def save(self, out: str | Path) -> Path:
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        mt = 1e9
        portfolio.sector_demand(self.activity).to_csv(out / "phase2_sector_demand.csv", index=False)
        self.hotspots.table.assign(emissions_mt=lambda d: d["emissions"] / mt).drop(columns="emissions").to_csv(
            out / "phase1_hotspots.csv", index=False)
        self.targets.assign(target_mt=lambda d: d["target"] / mt).drop(columns="target").to_csv(
            out / "phase1_targets.csv", index=False)
        t = self.totals.copy()
        for c in ["e_frozen", "e_passive", "e_active", "e_committed"]:
            t[c] = t[c] / mt
        t.to_csv(out / "phase4_totals_mt.csv", index=False)
        self.alpha.to_csv(out / "phase4_alpha.csv", index=False)
        f = self.feasibility.copy()
        for c in ["target", "e_passive", "e_active", "gap_passive", "gap_active"]:
            f[c] = f[c] / mt
        f.to_csv(out / "phase5_feasibility_mt.csv", index=False)
        d = self.decomposition.copy()
        for c in ["e_frozen", "e_passive", "e_active", "portfolio_effect", "market_effect", "oem_effect"]:
            d[c] = d[c] / mt
        d.to_csv(out / "phase5_decomposition_mt.csv", index=False)
        p = self.priority.copy()
        for c in ["dE_max", "dE_committed", "gap"]:
            p[c] = p[c] / mt
        p.to_csv(out / "phase5_priority.csv", index=False)
        i = self.intensity.copy()
        for c in [c for c in i.columns if c.startswith(("intensity", "threshold"))]:
            i[c] = i[c] / 1e3  # kg -> t per unit
        i.to_csv(out / "phase5_intensity_t_per_unit.csv", index=False)
        return out


def _screening_base(case: Case, ad: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """Emissions the hotspot screening runs on.

    ``hotspot.basis: type2`` (default) screens the Type II baseline. ``active`` screens
    base-year emissions after the measures already contracted in the base year (alpha-blended
    Type II/IV). Use it when existing company measures are large, so that a sector that is
    already mostly abated does not crowd out the sectors that still emit.
    """
    basis = case.config.get("hotspot", {}).get("basis", "type2")
    if basis == "type2":
        return base
    if basis != "active":
        raise ValueError(f"hotspot.basis must be 'type2' or 'active', got {basis!r}")
    ad0 = ad[ad["year"] == case.base_year]
    det, _ = scenarios.project(case, ad0, [])
    pref = case.config["portfolio"].get("reference", case.portfolio_scenarios[0])
    sref = case.config["pathways"].get("reference", case.pathway_scenarios[0])
    det = det[(det["portfolio_scenario"] == pref) & (det["pathway_scenario"] == sref)]
    return det.assign(emissions=det["e_active"])


def run(case: Case | str | Path) -> Results:
    if not isinstance(case, Case):
        case = load_case(case)
    notes: list[str] = []

    # Phase 2 first: the base-year portfolio is the first year of the projection
    vol = portfolio.project_volumes(case)
    ad = portfolio.activity_data(case, vol)

    # Phase 1
    base = accounting.baseline(case, ad)
    hs = accounting.hotspots(case, _screening_base(case, ad, base))
    base_total = float(base["emissions"].sum())
    tg = accounting.targets(case, base_total)

    # Phase 3: dynamic sectors = hotspots with a pathway, minus configured static sectors
    dyn = hotspot_sectors_with_pathways(case, hs.hotspots)
    static = set(case.config.get("pathways", {}).get("static_sectors", []))
    for s in hs.hotspots:
        if s not in dyn and s not in static:
            notes.append(f"hotspot sector {s!r} has no pathway in pathways.csv; kept at Type II")

    # Phase 4
    detail, alpha = scenarios.project(case, ad, dyn)
    tot = scenarios.totals(detail)

    # Phase 5
    feas = evaluation.feasibility(tot, tg)
    tyears = sorted(int(y) for y in case.config.get("target_years", []))
    dec = evaluation.decomposition(tot, base_total, tyears)
    near = tyears[0] if tyears else case.end_year
    pref = case.config["portfolio"].get("reference", case.portfolio_scenarios[0])
    sref = case.config["pathways"].get("reference", case.pathway_scenarios[0])
    prio = evaluation.prioritisation(case, detail, alpha, dyn, near, pref, sref)
    inten = evaluation.intensity(detail, vol, tg, near)

    return Results(case, vol, ad, base, hs, dyn, tg, detail, alpha, tot, feas, dec, prio, inten, notes)
