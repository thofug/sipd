"""Emission factor layers: Type II (baseline), Type III (sector pathways), Type IV (measures).

All factors handled here are *gross* factors, i.e. per unit of activity in the finished
product, including utilisation (yield) losses: gross = specific x utilisation factor.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .case import Case
from .portfolio import interpolate_years


def type2(case: Case) -> pd.DataFrame:
    """Gross Type II factor per activity and region. Region '*' means all regions."""
    t2 = case.tables["type2_factors.csv"].copy()
    t2["ef"] = t2["specific_ef"] * t2["utilisation_factor"]
    glob = t2[t2["region"] == "*"]
    reg = t2[t2["region"] != "*"]
    if not glob.empty:
        expanded = glob.drop(columns="region").merge(pd.DataFrame({"region": case.regions}), how="cross")
        have = set(zip(reg["activity"], reg["region"]))
        expanded = expanded[[(a, r) not in have for a, r in zip(expanded["activity"], expanded["region"])]]
        reg = pd.concat([reg, expanded], ignore_index=True)
    return reg[["activity", "region", "ef"]]


def hotspot_sectors_with_pathways(case: Case, hotspots: list[str]) -> list[str]:
    static = set(case.config.get("pathways", {}).get("static_sectors", []))
    have = set(case.tables["pathways.csv"]["sector"]) if case.has("pathways.csv") else set()
    return [s for s in hotspots if s not in static and s in have]


def regional_fractions(case: Case, sectors: list[str]) -> pd.DataFrame:
    """Annual trajectory fraction per sector, pathway scenario, region and year.

    Global waypoint fractions are interpolated linearly (eq. 4-26) and adjusted by the
    regional modifier k_r: frac_r = max(0, 1 - (1 - frac) * k_r). Rows of ``pathways.csv``
    with a ``region`` column filled in are region-specific trajectories; they are used as
    given and take precedence over the modified global trajectory.
    """
    cols = ["sector", "pathway_scenario", "region", "year", "fraction"]
    pw = case.table("pathways.csv")
    pw = pw[pw["sector"].isin(sectors)] if pw is not None else None
    if pw is None or pw.empty:
        return pd.DataFrame(columns=cols)
    if "region" not in pw.columns:
        pw = pw.assign(region=np.nan)
    is_global = pw["region"].isna() | (pw["region"] == "*")
    out = []
    glob = pw[is_global]
    if not glob.empty:
        frac = interpolate_years(glob.drop(columns="region"), ["sector", "pathway_scenario"], "fraction", case.years)
        if case.has("pathway_regions.csv"):
            mods = case.tables["pathway_regions.csv"][["sector", "region", "modifier"]]
        else:
            mods = pd.DataFrame([(s, r, 1.0) for s in sectors for r in case.regions],
                                columns=["sector", "region", "modifier"])
        frac = frac.merge(mods, on="sector")
        frac["fraction"] = np.clip(1 - (1 - frac["fraction"]) * frac["modifier"], 0.0, None)
        out.append(frac[cols])
    reg = pw[~is_global]
    if not reg.empty:
        rf = interpolate_years(reg, ["sector", "pathway_scenario", "region"], "fraction", case.years)
        out.append(rf[cols])
    frac = pd.concat(out, ignore_index=True)
    # region-specific rows win over modified global ones
    frac["_prio"] = 0
    if not reg.empty:
        keys = set(zip(reg["sector"], reg["pathway_scenario"], reg["region"]))
        frac["_prio"] = [int((s, p, r) in keys) for s, p, r in zip(frac["sector"], frac["pathway_scenario"], frac["region"])]
    frac = frac.sort_values("_prio").drop_duplicates(["sector", "pathway_scenario", "region", "year"], keep="last")
    return frac[cols]


def sector_utilisation(case: Case, sector: str) -> float:
    return float(case.config.get("measure_utilisation", {}).get(sector, 1.0))


def type3(case: Case, dynamic_sectors: list[str]) -> pd.DataFrame:
    """Gross Type III factor per pathway scenario, activity, region and year.

    Dynamic sectors follow their pathway relative to the Type II factor. All other
    sectors keep the Type II factor constant (simplified treatment, section 4.3.2).
    A physical floor (specific EF, e.g. fully recycled aluminium) bounds the decline.
    """
    t2 = type2(case)
    acts = case.tables["activities.csv"][["activity", "sector"]]
    t2 = t2.merge(acts, on="activity")
    years = pd.DataFrame({"year": case.years})
    scen = pd.DataFrame({"pathway_scenario": case.pathway_scenarios})
    grid = t2.merge(years, how="cross").merge(scen, how="cross")

    frac = regional_fractions(case, dynamic_sectors)
    grid = grid.merge(frac, on=["sector", "pathway_scenario", "region", "year"], how="left")
    grid["fraction"] = pd.to_numeric(grid["fraction"], errors="coerce").fillna(1.0).astype(float)
    grid["ef3"] = grid["ef"] * grid["fraction"]

    if case.has("pathway_regions.csv"):
        floors = case.tables["pathway_regions.csv"][["sector", "region", "floor_specific_ef"]]
        grid = grid.merge(floors, on=["sector", "region"], how="left")
        grid["floor"] = grid["floor_specific_ef"].fillna(0.0) * grid["sector"].map(
            lambda s: sector_utilisation(case, s))
        dyn = grid["sector"].isin(dynamic_sectors)
        grid.loc[dyn, "ef3"] = np.maximum(grid.loc[dyn, "ef3"], np.minimum(grid.loc[dyn, "floor"], grid.loc[dyn, "ef"]))
    return grid[["pathway_scenario", "activity", "sector", "region", "year", "ef", "ef3"]].rename(
        columns={"ef": "ef2"})


def measure_factors(case: Case) -> pd.DataFrame:
    """Gross Type IV factor per measure and region (time-invariant view, base year)."""
    mv = measure_values(case, [case.base_year])
    if mv.empty:
        return pd.DataFrame(columns=["measure", "sector", "region", "technology", "ef4"])
    mv = mv[mv["basis"] == "absolute"].rename(columns={"value": "ef4"})
    return mv[["measure", "sector", "region", "technology", "ef4"]]


def measure_values(case: Case, years: list[int]) -> pd.DataFrame:
    """Type IV value per measure, region and year.

    Optional columns in ``measures.csv``:

    * ``basis``: ``absolute`` (default; specific_ef in kg per activity unit, multiplied by the
      sector utilisation factor) or ``relative`` (specific_ef is a ratio to the activity's
      Type II factor, e.g. 0.6 = 40 % below the baseline factor).
    * ``annual_reduction`` and ``reference_year``: linear decline of the value, e.g. a
      supplier on a science-based trajectory (value x (1 - r x (t - ref))).
    * ``floor_share``: lower bound of that decline as a share of the starting value.
    """
    if not case.has("measures.csv"):
        return pd.DataFrame(columns=["measure", "sector", "region", "technology", "basis", "year", "value"])
    m = case.tables["measures.csv"].copy()
    for col, default in [("basis", "absolute"), ("annual_reduction", 0.0), ("reference_year", case.base_year),
                         ("floor_share", 0.0)]:
        if col not in m.columns:
            m[col] = default
        m[col] = m[col].fillna(default)
    m = m.merge(pd.DataFrame({"year": years}), how="cross")
    decline = 1 - m["annual_reduction"].astype(float) * (m["year"] - m["reference_year"].astype(float)).clip(lower=0)
    decline = np.maximum(decline, m["floor_share"].astype(float))
    scale = np.where(m["basis"] == "absolute", m["sector"].map(lambda s: sector_utilisation(case, s)), 1.0)
    m["value"] = m["specific_ef"].astype(float) * scale * decline
    return m[["measure", "sector", "region", "technology", "basis", "year", "value"]]


def commitment_schedule(case: Case) -> pd.DataFrame:
    """Annual contracted quantity (or direct coverage share) per measure and region.

    Ranges ``year_start..year_end`` are expanded. Gaps of up to
    ``measures.interpolate_gaps_up_to`` years between two entries of the same measure
    and region are filled by linear interpolation (waypoint style entries). An optional
    ``share`` column sets the coverage share alpha directly instead of a quantity, e.g.
    the share of supplier emissions covered by science-based targets.
    """
    cols = ["measure", "region", "year", "quantity", "share"]
    if not case.has("commitments.csv"):
        return pd.DataFrame(columns=cols)
    c = case.tables["commitments.csv"].copy()
    if "share" not in c.columns:
        c["share"] = np.nan
    max_gap = int(case.config.get("measures", {}).get("interpolate_gaps_up_to", 0))
    rows = []
    for (measure, region), g in c.groupby(["measure", "region"]):
        for field in ("quantity", "share"):
            gg = g[g[field].notna()]
            if gg.empty:
                continue
            pts: dict[int, float] = {}
            for _, r in gg.iterrows():
                for y in range(int(r["year_start"]), int(r["year_end"]) + 1):
                    pts[y] = float(r[field])
            ys = sorted(pts)
            for a, b in zip(ys, ys[1:]):
                if 1 < b - a <= max_gap + 1:
                    for y in range(a + 1, b):
                        pts[y] = pts[a] + (pts[b] - pts[a]) * (y - a) / (b - a)
            for y, v in pts.items():
                rows.append((measure, region, y, v if field == "quantity" else np.nan,
                             v if field == "share" else np.nan))
    return pd.DataFrame(rows, columns=cols)
