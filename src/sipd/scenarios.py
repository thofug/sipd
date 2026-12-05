"""Phase 4: passive and active scenario construction (eq. 4-27 to 4-31)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .case import Case
from .factors import commitment_schedule, measure_values, type3

ACT_KEYS = ["portfolio_scenario", "pathway_scenario", "activity", "sector", "region", "year"]
SECTOR_KEYS = ["portfolio_scenario", "pathway_scenario", "sector", "region", "year"]


def measure_rows(case: Case, ad: pd.DataFrame) -> pd.DataFrame:
    """Committed measures with raw coverage share alpha per portfolio scenario.

    alpha = contracted quantity / total sector demand (eq. 4-27), or the share given
    directly in ``commitments.csv``.
    """
    sched = commitment_schedule(case)
    if sched.empty:
        return pd.DataFrame()
    mv = measure_values(case, case.years)
    m = sched.merge(mv, on=["measure", "region", "year"], how="left")
    if m["value"].isna().any():
        missing = m.loc[m["value"].isna(), ["measure", "region"]].drop_duplicates()
        raise ValueError(f"commitments without measure factor: {missing.values.tolist()}")
    demand = ad.groupby(["portfolio_scenario", "region", "year", "sector"], as_index=False)["amount"].sum()
    m = m.merge(demand, on=["region", "year", "sector"])
    with np.errstate(divide="ignore", invalid="ignore"):
        from_qty = np.where(m["amount"] > 0, m["quantity"] / m["amount"], 0.0)
    m["alpha_raw"] = np.where(m["share"].notna(), m["share"], from_qty)
    m["alpha_raw"] = m["alpha_raw"].astype(float).fillna(0.0).clip(lower=0)
    return m[["portfolio_scenario", "sector", "region", "year", "measure", "basis", "value", "alpha_raw"]]


def project(case: Case, ad: pd.DataFrame, dynamic_sectors: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Emissions for every portfolio x pathway combination and year.

    Returns (detail, alpha). Per activity row, detail holds frozen (Type II), passive
    (Type III) and active (alpha-blended Type III/IV) emissions. A measure is inactive for
    an activity where its factor is not below the Type III factor (crossover check).
    """
    ef3 = type3(case, dynamic_sectors)
    d = ad.merge(ef3, on=["activity", "sector", "region", "year"])
    mrows = measure_rows(case, ad)
    deactivate = bool(case.config.get("measures", {}).get("deactivate_on_crossover", True))

    if mrows.empty:
        d["alpha"] = 0.0
        d["ef_eff"] = d["ef3"]
        alpha = pd.DataFrame(columns=SECTOR_KEYS + ["measure", "alpha", "active"])
    else:
        acts = d[ACT_KEYS + ["ef2", "ef3"]].drop_duplicates(ACT_KEYS)
        m = acts.merge(mrows, on=["portfolio_scenario", "sector", "region", "year"])
        m["ef4"] = np.where(m["basis"] == "relative", m["ef2"] * m["value"], m["value"])
        m["active"] = ~(deactivate & (m["ef4"] >= m["ef3"]))
        m["alpha"] = np.where(m["active"], m["alpha_raw"], 0.0)
        tot = m.groupby(ACT_KEYS)["alpha"].transform("sum")
        m["alpha"] = np.where(tot > 1, m["alpha"] / tot, m["alpha"])
        m["a_ef4"] = m["alpha"] * m["ef4"]
        blend = m.groupby(ACT_KEYS, as_index=False)[["alpha", "a_ef4"]].sum()
        d = d.merge(blend, on=ACT_KEYS, how="left")
        d[["alpha", "a_ef4"]] = d[["alpha", "a_ef4"]].fillna(0.0)
        d["ef_eff"] = d["a_ef4"] + (1 - d["alpha"]) * d["ef3"]          # eq. 4-30
        d = d.drop(columns="a_ef4")
        alpha = (m.groupby(SECTOR_KEYS + ["measure"], as_index=False)
                 .agg(alpha_raw=("alpha_raw", "first"), active=("active", "any")))
        alpha["alpha"] = np.where(alpha["active"], np.minimum(alpha["alpha_raw"], 1.0), 0.0)
        alpha = alpha.drop(columns="alpha_raw")
    d["e_frozen"] = d["amount"] * d["ef2"]
    d["e_passive"] = d["amount"] * d["ef3"]
    d["e_active"] = d["amount"] * d["ef_eff"]
    return d, alpha


def totals(detail: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    keys = ["portfolio_scenario", "pathway_scenario", "year"] + (by or [])
    t = detail.groupby(keys, as_index=False)[["e_frozen", "e_passive", "e_active"]].sum()
    t["e_committed"] = t["e_passive"] - t["e_active"]                  # eq. 4-31
    return t
