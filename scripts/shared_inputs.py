"""Shared input library for all cases (data/).

Type II, III and IV inputs that do not depend on the company live in ``data/`` and are read
here, so every case uses identical numbers where the same sector, region or commodity occurs.
Company data (sales, volumes, inventories, coverage shares, targets) stays in each case's
build script.

data/
  sectors.csv                   coupled-sector codes and names
  elasticity.csv                activity elasticity per spend or scope 3 category (Type I default)
  type2/useeio_v13.csv          US EPA supply-chain factors, kg CO2e per 2022 USD
  type2/useeio_sector_split.csv share of each commodity factor per coupled sector (ASSUMPTION)
  type2/grid_2025.csv           regional grid average 2025, kg CO2e/kWh (rounded)
  type3/pathways.csv            pathway fractions per sector, scenario, region ('*' = all), year
  type4/measures.csv            measure library (relative or absolute factor, decline, floor)
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REGIONS = ["Europe", "North America", "Asia & RoW"]


def _csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / name, dtype={"naics": str})


SECTOR = dict(_csv("sectors.csv").itertuples(index=False, name=None))
ELASTICITY = dict(_csv("elasticity.csv").itertuples(index=False, name=None))
USEEIO = {r.naics: (r.commodity, r.kg_co2e_per_usd2022) for r in _csv("type2/useeio_v13.csv").itertuples()}
SECTOR_SPLIT: dict[str, dict[str, float]] = {}
for r in _csv("type2/useeio_sector_split.csv").itertuples():
    SECTOR_SPLIT.setdefault(r.naics, {})[r.sector_code] = r.share
GRID_2025 = dict(_csv("type2/grid_2025.csv").itertuples(index=False, name=None))


def pathways(sectors: list[str] | None = None) -> pd.DataFrame:
    """Pathway rows in case format (sector, pathway_scenario, year, fraction, region)."""
    pw = _csv("type3/pathways.csv")
    if sectors is not None:
        pw = pw[pw["sector"].isin(sectors)]
    return pw[["sector", "pathway_scenario", "year", "fraction", "region"]].reset_index(drop=True)


def measures(ids: list[str], regions: list[str] = REGIONS) -> pd.DataFrame:
    """Measure rows in case format, one per measure and region, in the order of ``ids``."""
    lib = _csv("type4/measures.csv").set_index("measure")
    missing = [m for m in ids if m not in lib.index]
    if missing:
        raise KeyError(f"measures not in data/type4/measures.csv: {missing}")
    rows = [(m, lib.at[m, "sector"], r, lib.at[m, "technology"], lib.at[m, "specific_ef"], lib.at[m, "basis"],
             lib.at[m, "annual_reduction"], lib.at[m, "reference_year"], lib.at[m, "floor_share"])
            for m in ids for r in regions]
    return pd.DataFrame(rows, columns=["measure", "sector", "region", "technology", "specific_ef", "basis",
                                       "annual_reduction", "reference_year", "floor_share"])


def measure_costs(ids: list[str]) -> pd.DataFrame:
    """Cost and ramp-up limits per measure for the optimisation (data/type4/measure_costs.csv)."""
    c = _csv("type4/measure_costs.csv").set_index("measure")
    missing = [m for m in ids if m not in c.index]
    if missing:
        raise KeyError(f"measures not in data/type4/measure_costs.csv: {missing}")
    return c.loc[ids].reset_index()
