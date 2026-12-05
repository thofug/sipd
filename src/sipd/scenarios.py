"""Phase 4: passive and active scenario construction (eq. 4-27 to 4-31)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .case import Case
from .factors import commitment_schedule, measure_factors, type3


def alpha_table(case: Case, ad: pd.DataFrame, ef3: pd.DataFrame) -> pd.DataFrame:
    """Coverage share alpha per portfolio scenario, pathway scenario, sector, region and year.

    alpha = contracted quantity / total sector demand (eq. 4-27), capped at 1. With
    ``deactivate_on_crossover`` a measure drops out where its gross factor is not below
    the lowest Type III factor of its sector (quality check in section 4.5.3).
    Returns one row per active measure with alpha, ef4 and the committed quantity.
    """
    sched = commitment_schedule(case)
    if sched.empty:
        return pd.DataFrame(columns=["portfolio_scenario", "pathway_scenario", "sector", "region", "year",
                                     "measure", "alpha", "ef4", "quantity", "active"])
    mf = measure_factors(case)
    sched = sched.merge(mf, on=["measure", "region"], how="left")
    if sched["ef4"].isna().any():
        missing = sched.loc[sched["ef4"].isna(), ["measure", "region"]].drop_duplicates()
        raise ValueError(f"commitments without measure factor: {missing.values.tolist()}")

    demand = ad.groupby(["portfolio_scenario", "region", "year", "sector"], as_index=False)["amount"].sum()
    a = sched.merge(demand, on=["region", "year", "sector"])
    a["alpha"] = np.where(a["amount"] > 0, a["quantity"] / a["amount"], 0.0)

    min3 = ef3.groupby(["pathway_scenario", "sector", "region", "year"], as_index=False)["ef3"].min()
    a = a.merge(min3, on=["sector", "region", "year"])
    deactivate = bool(case.config.get("measures", {}).get("deactivate_on_crossover", True))
    a["active"] = ~(deactivate & (a["ef4"] >= a["ef3"]))
    a.loc[~a["active"], "alpha"] = 0.0

    # cap total coverage per sector at 1, scaling measures proportionally
    keys = ["portfolio_scenario", "pathway_scenario", "sector", "region", "year"]
    tot = a.groupby(keys)["alpha"].transform("sum")
    a["alpha"] = np.where(tot > 1, a["alpha"] / tot, a["alpha"])
    return a[keys + ["measure", "alpha", "ef4", "quantity", "active"]]


def project(case: Case, ad: pd.DataFrame, dynamic_sectors: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Emissions for every portfolio x pathway combination and year.

    Returns (detail, alpha) where detail holds per row: frozen (Type II), passive
    (Type III) and active (alpha-blended Type III/IV) emissions.
    """
    ef3 = type3(case, dynamic_sectors)
    alpha = alpha_table(case, ad, ef3)

    d = ad.merge(ef3, on=["activity", "sector", "region", "year"])
    if not alpha.empty:
        keys = ["portfolio_scenario", "pathway_scenario", "sector", "region", "year"]
        blend = alpha.assign(a_ef4=alpha["alpha"] * alpha["ef4"]).groupby(keys, as_index=False)[["alpha", "a_ef4"]].sum()
        d = d.merge(blend, on=keys, how="left")
        d[["alpha", "a_ef4"]] = d[["alpha", "a_ef4"]].fillna(0.0)
    else:
        d["alpha"] = 0.0
        d["a_ef4"] = 0.0
    d["ef_eff"] = d["a_ef4"] + (1 - d["alpha"]) * d["ef3"]          # eq. 4-30
    d["e_frozen"] = d["amount"] * d["ef2"]
    d["e_passive"] = d["amount"] * d["ef3"]
    d["e_active"] = d["amount"] * d["ef_eff"]
    return d.drop(columns=["a_ef4"]), alpha


def totals(detail: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    keys = ["portfolio_scenario", "pathway_scenario", "year"] + (by or [])
    t = detail.groupby(keys, as_index=False)[["e_frozen", "e_passive", "e_active"]].sum()
    t["e_committed"] = t["e_passive"] - t["e_active"]                  # eq. 4-31
    return t
