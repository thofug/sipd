"""Phase 1: baseline carbon accounting, hotspot analysis and target definition."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .case import Case
from .factors import type2


def baseline(case: Case, ad: pd.DataFrame) -> pd.DataFrame:
    """Base-year emissions per region, product and activity with Type II factors.

    Implements eq. 4-1 to 4-9. Volumes in the base year are identical across portfolio
    scenarios, so the reference portfolio scenario is used.
    """
    ref = case.config["portfolio"].get("reference", case.portfolio_scenarios[0])
    b = ad[(ad["year"] == case.base_year) & (ad["portfolio_scenario"] == ref)]
    b = b.merge(type2(case), on=["activity", "region"], how="left")
    b["emissions"] = b["amount"] * b["ef"]
    return b[["region", "product", "activity", "sector", "stage", "amount", "ef", "emissions"]]


@dataclass
class HotspotResult:
    table: pd.DataFrame          # sector, emissions, share, adjusted_share, hotspot, reason
    hotspots: list[str]


def hotspots(case: Case, base: pd.DataFrame) -> HotspotResult:
    """Materiality threshold and sensitivity screening (eq. 4-15 to 4-19)."""
    cfg = case.config.get("hotspot", {})
    theta = float(cfg.get("materiality_threshold", 0.05))
    factor = float(cfg.get("sensitivity_factor", 1.5))
    s = base.groupby("sector", as_index=False)["emissions"].sum()
    s["share"] = s["emissions"] / s["emissions"].sum()
    s["adjusted_share"] = s["share"] * factor
    s["hotspot"] = (s["share"] >= theta) | (s["adjusted_share"] >= theta)
    s["reason"] = ""
    s.loc[s["share"] >= theta, "reason"] = "materiality"
    s.loc[(s["share"] < theta) & (s["adjusted_share"] >= theta), "reason"] = "sensitivity"
    s = s.sort_values("share", ascending=False).reset_index(drop=True)
    return HotspotResult(table=s, hotspots=s.loc[s["hotspot"], "sector"].tolist())


def _target_from_definition(d: dict, base_total: float, base_year: int) -> tuple:
    """One explicit target definition. Supported methods:

    aca              E_BY x (1 - rate x (target_year - reference_year))   SBTi V1 absolute contraction
    linear_residual  E_BY x (1 - (1 - residual) x (TY - BY) / (NZ - BY)) SBTi CNZS V2 overarching target
    absolute         base_value x (1 - reduction)                          target on a historical base year
    reduction        E_BY x (1 - reduction)
    """
    m = d["method"]
    ty = int(d["target_year"])
    if m == "aca":
        c = float(d["rate"]) * (ty - int(d["reference_year"]))
        value = base_total * (1 - c)
    elif m == "linear_residual":
        nz = int(d["net_zero_year"])
        c = (1 - float(d.get("residual", 0.10))) * (ty - base_year) / (nz - base_year)
        value = base_total * (1 - c)
    elif m == "absolute":
        c = float(d["reduction"])
        value = float(d["base_value"]) * (1 - c)
    elif m == "reduction":
        c = float(d["reduction"])
        value = base_total * (1 - c)
    else:
        raise ValueError(f"unknown target method {m!r}")
    return (d["name"], d.get("horizon", ""), ty, d.get("rate"), c, value, m, d.get("note", ""))


def targets(case: Case, base_total: float) -> pd.DataFrame:
    """Target trajectories evaluated in Phase 5.

    Either a list ``targets.definitions`` (see ``_target_from_definition``) or the compact
    SBTi V1 form: near-term contraction = annual rate x (target year - pathway reference
    year) applied to base-year emissions (eq. 4-20 to 4-23), long-term fixed reduction.
    """
    cfg = case.config.get("targets", {})
    if "definitions" in cfg:
        rows = [_target_from_definition(d, base_total, case.base_year) for d in cfg["definitions"]]
        return pd.DataFrame(rows, columns=["ambition", "horizon", "year", "annual_rate", "contraction",
                                           "target", "method", "note"])
    ref_year = int(cfg.get("reference_year", case.base_year))
    tyears = sorted(int(y) for y in case.config.get("target_years", []))
    rows = []
    near = [y for y in tyears if y < max(tyears)] or tyears[:1]
    for y in near:
        for name, rate in cfg.get("near_term", {}).items():
            contraction = float(rate) * (y - ref_year)
            rows.append((name, "near-term", y, rate, contraction, base_total * (1 - contraction)))
    if "long_term_reduction" in cfg:
        red = float(cfg["long_term_reduction"])
        rows.append(("1.5C", "long-term", max(tyears), None, red, base_total * (1 - red)))
    return pd.DataFrame(rows, columns=["ambition", "horizon", "year", "annual_rate", "contraction", "target"])
