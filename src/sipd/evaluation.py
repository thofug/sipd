"""Phase 5: target feasibility, reduction-measure prioritisation, portfolio intensity."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .case import Case
from .factors import measure_values


def feasibility(tot: pd.DataFrame, targets: pd.DataFrame) -> pd.DataFrame:
    """Emission gap and feasibility category per scenario combination (eq. 4-32, Fig. 4.17).

    Category 1: passive below target. Category 2: only active below target.
    Category 3: active above target.
    """
    rows = []
    for _, t in targets.iterrows():
        sub = tot[tot["year"] == t["year"]].copy()
        sub["ambition"] = t["ambition"]
        sub["target"] = t["target"]
        sub["gap_passive"] = sub["e_passive"] - t["target"]
        sub["gap_active"] = sub["e_active"] - t["target"]
        sub["category"] = np.select(
            [sub["gap_passive"] <= 0, sub["gap_active"] <= 0], [1, 2], default=3)
        rows.append(sub)
    out = pd.concat(rows, ignore_index=True)
    return out[["ambition", "year", "target", "portfolio_scenario", "pathway_scenario",
                "e_passive", "e_active", "gap_passive", "gap_active", "category"]]


def decomposition(tot: pd.DataFrame, base_total: float, years: list[int]) -> pd.DataFrame:
    """Split the reduction from base year into portfolio, market and OEM contributions.

    portfolio = E_base - E_frozen(t)      (product mix and volume, Type II factors)
    market    = E_frozen(t) - E_passive(t) (sector pathways, eq. 4-33 first term)
    oem       = E_passive(t) - E_active(t) (Type IV measures, eq. 4-33 second term)
    rho       = oem / (E_frozen(t) - E_active(t))   (OEM attribution ratio, eq. 4-34)
    """
    d = tot[tot["year"].isin(years)].copy()
    d["portfolio_effect"] = base_total - d["e_frozen"]
    d["market_effect"] = d["e_frozen"] - d["e_passive"]
    d["oem_effect"] = d["e_passive"] - d["e_active"]
    denom = (d["e_frozen"] - d["e_active"]).astype(float).to_numpy()
    oem = d["oem_effect"].astype(float).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        d["rho"] = np.where(np.abs(denom) > 1e-9, oem / np.where(denom == 0, 1, denom), np.nan)
    return d[["portfolio_scenario", "pathway_scenario", "year", "e_frozen", "e_passive", "e_active",
              "portfolio_effect", "market_effect", "oem_effect", "rho"]]


QUADRANTS = {(True, True): "Quick wins", (False, True): "Selective engagement",
             (True, False): "Strategic investment", (False, False): "Monitor"}


def prioritisation(case: Case, detail: pd.DataFrame, alpha: pd.DataFrame, dynamic_sectors: list[str],
                   year: int, portfolio_scenario: str, pathway_scenario: str) -> pd.DataFrame:
    """Sector-region priority scores (eq. 4-35 to 4-37) for one scenario combination.

    dE_max: demand x best-in-class factor gap (Type III - best Type IV), floored at 0.
    dE_committed: alpha-weighted gap of the measures actually contracted.
    CS: share of dE_max within the region. PS = CS x L x R.
    """
    d = detail[(detail["year"] == year) & (detail["portfolio_scenario"] == portfolio_scenario)
               & (detail["pathway_scenario"] == pathway_scenario) & (detail["sector"].isin(dynamic_sectors))]
    mv = measure_values(case, [year])
    acts = d[["activity", "sector", "region", "ef2"]].drop_duplicates(["activity", "region"])
    cand = acts.merge(mv, on=["sector", "region"])
    cand["ef4"] = np.where(cand["basis"] == "relative", cand["ef2"] * cand["value"], cand["value"])
    best = cand.groupby(["activity", "region"], as_index=False)["ef4"].min().rename(columns={"ef4": "ef4_best"})
    d = d.merge(best, on=["activity", "region"], how="left")
    d["pot"] = d["amount"] * np.clip(d["ef3"] - d["ef4_best"].fillna(d["ef3"]), 0, None)
    d["committed"] = d["e_passive"] - d["e_active"]
    g = d.groupby(["sector", "region"], as_index=False).agg(
        amount=("amount", "sum"), dE_max=("pot", "sum"), dE_committed=("committed", "sum"))
    g["CS"] = g["dE_max"] / g.groupby("region")["dE_max"].transform("sum")
    a = alpha[(alpha["year"] == year) & (alpha["portfolio_scenario"] == portfolio_scenario)
              & (alpha["pathway_scenario"] == pathway_scenario)]
    g = g.merge(a.groupby(["sector", "region"], as_index=False)["alpha"].sum(), on=["sector", "region"], how="left")
    g["alpha"] = g["alpha"].fillna(0.0).clip(upper=1.0)
    if case.has("priority_inputs.csv"):
        g = g.merge(case.tables["priority_inputs.csv"], on=["sector", "region"], how="left")
    else:
        g["leverage"] = np.nan
        g["readiness"] = np.nan
    g["PS"] = g["CS"] * g["leverage"] * g["readiness"]
    g["gap"] = g["dE_max"] - g["dE_committed"]
    g["quadrant"] = [QUADRANTS.get((l >= 0.5, r >= 0.5), "n/a") if pd.notna(l) and pd.notna(r) else "n/a"
                     for l, r in zip(g["leverage"], g["readiness"])]
    g = g.sort_values("PS", ascending=False).reset_index(drop=True)
    g.insert(0, "rank", range(1, len(g) + 1))
    return g[["rank", "sector", "region", "CS", "leverage", "readiness", "PS", "alpha",
              "dE_max", "dE_committed", "gap", "quadrant"]]


def intensity(detail: pd.DataFrame, volumes: pd.DataFrame, targets: pd.DataFrame, year: int) -> pd.DataFrame:
    """Product-level emission intensity range across active scenarios vs. target (eq. 4-38)."""
    d = detail[detail["year"] == year]
    e = d.groupby(["portfolio_scenario", "pathway_scenario", "region", "product"], as_index=False)["e_active"].sum()
    v = volumes[volumes["year"] == year]
    e = e.merge(v, on=["portfolio_scenario", "region", "product"])
    e = e[e["volume"] > 0]
    e["intensity"] = e["e_active"] / e["volume"]
    r = e.groupby(["region", "product"], as_index=False).agg(
        intensity_min=("intensity", "min"), intensity_max=("intensity", "max"), volume_mean=("volume", "mean"))
    total_vol = v.groupby("portfolio_scenario")["volume"].sum()
    for _, t in targets[targets["year"] == year].iterrows():
        thr = t["target"] / total_vol.mean()
        r[f"threshold_{t['ambition']}"] = thr
        r[f"status_{t['ambition']}"] = np.select(
            [r["intensity_max"] <= thr, r["intensity_min"] > thr], ["below", "above"], default="crossing")
    return r
