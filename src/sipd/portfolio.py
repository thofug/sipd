"""Phase 2: portfolio projection and activity data derivation (Type I).

Two ways to define the portfolio:

* ``shares``: volume = region total x variant share x product split within the variant.
  Fits industries that plan by product family or technology variant (powertrains,
  heat-pump vs. gas boiler, turbine classes).
* ``explicit``: a ``volumes.csv`` with one row per scenario, region, year and product.

Waypoint years are interpolated linearly to annual resolution (section 4.4.1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .case import Case


def interpolate_years(df: pd.DataFrame, keys: list[str], value: str, years: list[int]) -> pd.DataFrame:
    """Linear interpolation of ``value`` over ``years`` within each ``keys`` group.

    Values outside the waypoint range are held constant at the nearest waypoint.
    """
    out = []
    for k, g in df.groupby(keys, sort=False):
        g = g.sort_values("year")
        vals = np.interp(years, g["year"].to_numpy(), g[value].to_numpy())
        block = pd.DataFrame({"year": years, value: vals})
        for col, v in zip(keys, k if isinstance(k, tuple) else (k,)):
            block[col] = v
        out.append(block)
    return pd.concat(out, ignore_index=True)[keys + ["year", value]]


def project_volumes(case: Case) -> pd.DataFrame:
    """Annual production volumes per portfolio scenario, region and product."""
    years = case.years
    mode = case.config.get("portfolio", {}).get("mode", "shares")
    if mode == "explicit":
        vol = case.tables["volumes.csv"]
        return interpolate_years(vol, ["portfolio_scenario", "region", "product"], "volume", years)

    totals = interpolate_years(case.tables["region_volumes.csv"], ["region"], "volume", years)
    shares = interpolate_years(
        case.tables["variant_shares.csv"], ["portfolio_scenario", "region", "variant"], "share", years
    )
    split = case.tables["product_split.csv"]
    # normalise the product split so rounding in input tables does not leak volume
    split = split.assign(share=split["share"] / split.groupby(["variant", "region"])["share"].transform("sum"))

    v = shares.merge(totals, on=["region", "year"])
    v = v.merge(split.rename(columns={"share": "split"}), on=["variant", "region"])
    v["volume"] = v["volume"] * v["share"] * v["split"]
    return v[["portfolio_scenario", "region", "year", "product", "volume"]]


def unit_activities(case: Case) -> pd.DataFrame:
    """Activity amount per unit of product (supply chain and use phase)."""
    acts = case.tables["activities.csv"][["activity", "sector", "stage"]]
    bom = case.tables["bom.csv"][["product", "activity", "amount"]]
    parts = [bom]
    if case.has("use_phase.csv"):
        up = case.tables["use_phase.csv"].copy()
        up["amount"] = up["intensity"] * up["lifetime_service"] * up["utility_factor"]
        parts.append(up[["product", "activity", "amount"]])
    per_unit = pd.concat(parts, ignore_index=True)
    per_unit = per_unit.groupby(["product", "activity"], as_index=False)["amount"].sum()
    return per_unit.merge(acts, on="activity", how="left")


def activity_data(case: Case, volumes: pd.DataFrame | None = None) -> pd.DataFrame:
    """Type I activity database: amount per scenario, region, year, product and activity.

    Production region is assumed to equal sales region, so supply-chain and use-phase
    activities share one regional key.
    """
    if volumes is None:
        volumes = project_volumes(case)
    per_unit = unit_activities(case)
    ad = volumes.merge(per_unit, on="product")
    acts = case.tables["activities.csv"]
    if "elasticity" in acts.columns:
        # Activity grows with volume^elasticity relative to the base year, e.g. indirect spend
        # that does not scale one-to-one with sales. Products without base-year volume scale
        # linearly.
        eps = ad["activity"].map(acts.set_index("activity")["elasticity"]).fillna(1.0).astype(float)
        v0 = volumes[volumes["year"] == case.base_year].set_index(
            ["portfolio_scenario", "region", "product"])["volume"]
        base = pd.Series(list(zip(ad["portfolio_scenario"], ad["region"], ad["product"]))).map(v0).to_numpy()
        base = np.nan_to_num(base.astype(float))
        vol = ad["volume"].to_numpy(dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            scaled = np.where(base > 0, base * np.power(np.where(base > 0, vol / base, 1.0), eps), vol)
        ad["amount"] = ad["amount"] * scaled
    else:
        ad["amount"] = ad["amount"] * ad["volume"]
    return ad[["portfolio_scenario", "region", "year", "product", "activity", "sector", "stage", "amount"]]


def sector_demand(ad: pd.DataFrame) -> pd.DataFrame:
    """Aggregate Type I activity to sector level."""
    return ad.groupby(["portfolio_scenario", "region", "year", "sector"], as_index=False)["amount"].sum()
