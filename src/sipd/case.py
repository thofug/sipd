"""Loading and validating a SIPD case directory.

A case is a folder with one ``case.yaml`` and a set of CSV files. Nothing in this module
is specific to an industry: products, variants, activities and sectors are free labels.
See ``cases/_template`` for the full file specification.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

REQUIRED_FILES = {
    "activities.csv": ["activity", "sector", "unit", "stage"],
    "bom.csv": ["product", "activity", "amount"],
    "type2_factors.csv": ["activity", "region", "specific_ef", "utilisation_factor"],
}
OPTIONAL_FILES = {
    "products.csv": ["product", "variant"],
    "use_phase.csv": ["product", "activity", "intensity", "lifetime_service", "utility_factor"],
    "volumes.csv": ["portfolio_scenario", "region", "year", "product", "volume"],
    "region_volumes.csv": ["region", "year", "volume"],
    "variant_shares.csv": ["portfolio_scenario", "region", "variant", "year", "share"],
    "product_split.csv": ["variant", "product", "region", "share"],
    "pathways.csv": ["sector", "pathway_scenario", "year", "fraction"],
    "pathway_regions.csv": ["sector", "region", "modifier", "floor_specific_ef"],
    "measures.csv": ["measure", "sector", "region", "technology", "specific_ef"],
    "commitments.csv": ["measure", "region", "year_start", "year_end", "quantity"],
    "priority_inputs.csv": ["sector", "region", "leverage", "readiness"],
}


class CaseError(ValueError):
    """Raised when a case directory is incomplete or inconsistent."""


@dataclass
class Case:
    path: Path
    config: dict[str, Any]
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)

    # convenience accessors -------------------------------------------------------
    @property
    def name(self) -> str:
        return self.config.get("name", self.path.name)

    @property
    def regions(self) -> list[str]:
        return list(self.config["regions"])

    @property
    def base_year(self) -> int:
        return int(self.config["base_year"])

    @property
    def end_year(self) -> int:
        return int(self.config["end_year"])

    @property
    def years(self) -> list[int]:
        return list(range(self.base_year, self.end_year + 1))

    @property
    def portfolio_scenarios(self) -> list[str]:
        return list(self.config["portfolio"]["scenarios"])

    @property
    def pathway_scenarios(self) -> list[str]:
        return list(self.config["pathways"]["scenarios"])

    def table(self, name: str) -> pd.DataFrame | None:
        return self.tables.get(name)

    def has(self, name: str) -> bool:
        return name in self.tables


def load_case(path: str | Path) -> Case:
    """Read ``case.yaml`` and all CSV files of a case directory."""
    path = Path(path)
    cfg_file = path / "case.yaml"
    if not cfg_file.exists():
        raise CaseError(f"no case.yaml in {path}")
    config = yaml.safe_load(cfg_file.read_text(encoding="utf-8"))

    tables: dict[str, pd.DataFrame] = {}
    type2_name = config.get("type2_file", "type2_factors.csv")
    specs = dict(REQUIRED_FILES)
    if type2_name != "type2_factors.csv":
        specs[type2_name] = specs.pop("type2_factors.csv")
    for name, cols in {**specs, **OPTIONAL_FILES}.items():
        f = path / name
        if not f.exists():
            if name in specs:
                raise CaseError(f"missing required file {f}")
            continue
        df = pd.read_csv(f)
        missing = [c for c in cols if c not in df.columns]
        if missing:
            raise CaseError(f"{name}: missing columns {missing}")
        key = "type2_factors.csv" if name == type2_name else name
        tables[key] = df

    case = Case(path=path, config=config, tables=tables)
    validate(case)
    return case


def validate(case: Case) -> None:
    """Consistency checks that catch the usual transcription errors early."""
    acts = case.tables["activities.csv"]
    known = set(acts["activity"])
    bad_stage = set(acts["stage"]) - {"supply", "use"}
    if bad_stage:
        raise CaseError(f"activities.csv: stage must be 'supply' or 'use', got {bad_stage}")

    for name in ("bom.csv", "use_phase.csv", "type2_factors.csv"):
        df = case.table(name)
        if df is not None:
            unknown = set(df["activity"]) - known
            if unknown:
                raise CaseError(f"{name}: activities not declared in activities.csv: {sorted(unknown)}")

    t2 = case.tables["type2_factors.csv"]
    used = set(case.tables["bom.csv"]["activity"])
    if case.has("use_phase.csv"):
        used |= set(case.tables["use_phase.csv"]["activity"])
    regions = set(case.regions)
    have = set(zip(t2["activity"], t2["region"]))
    glob = set(t2.loc[t2["region"] == "*", "activity"])
    missing = sorted(
        f"{a}/{r}" for a in used for r in regions if (a, r) not in have and a not in glob
    )
    if missing:
        raise CaseError(f"type2_factors.csv: no emission factor for {missing[:10]}")

    mode = case.config.get("portfolio", {}).get("mode", "shares")
    if mode == "shares":
        for name in ("region_volumes.csv", "variant_shares.csv", "product_split.csv", "products.csv"):
            if not case.has(name):
                raise CaseError(f"portfolio mode 'shares' needs {name}")
    elif mode == "explicit":
        if not case.has("volumes.csv"):
            raise CaseError("portfolio mode 'explicit' needs volumes.csv")
    else:
        raise CaseError(f"unknown portfolio mode {mode!r}")
