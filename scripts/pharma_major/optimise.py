"""Robust measure planning for the pharma & diagnostics case (extension beyond the dissertation method).

Usage:  python scripts/pharma_major/optimise.py
Writes tables to results/pharma_major/opt_*.csv and figures opt1 to opt3 to docs/cases/pharma_major/.
Same model, measure library and cost library as case 2: scripts/optimise_common.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from optimise_common import run  # noqa: E402

SBT = ["SBT-E", "SBT-H", "SBT-P", "SBT-F", "SBT-M", "SBT-O"]
OWN = ["MODAL", "LCC", "CIRC", "EFF"]
EXISTING = SBT + OWN
# candidates from the shared library, the same definitions and costs as in case 2
CANDIDATES = ["CEP-RE", "CHEM-LC", "HEAT-EL", "FRT-LC", "UPS-LC"]
ALL = EXISTING + CANDIDATES

CONFIG = {
    "case_dir": ROOT / "cases" / "pharma_major",
    "out": ROOT / "docs" / "cases" / "pharma_major",
    "tab": ROOT / "results" / "pharma_major",
    "existing": EXISTING,
    "candidates": CANDIDATES,
    "targets": {"CNZS V2 2030 (NZ 2045)": "CNZS V2 overarching, NZ 2045",
                "CNZS V2 2030 (NZ 2050)": "CNZS V2 overarching, NZ 2050",
                "Company 2045": "Company 2045 (-90% vs 2022)"},
    "v1": [
        ("existing measures, CNZS V2 NZ2045", EXISTING, 2030, "CNZS V2 2030 (NZ 2045)", None),
        ("existing measures, CNZS V2 NZ2050", EXISTING, 2030, "CNZS V2 2030 (NZ 2050)", None),
        ("with candidates, CNZS V2 NZ2045", ALL, 2030, "CNZS V2 2030 (NZ 2045)", None),
        ("with candidates, CNZS V2 NZ2050", ALL, 2030, "CNZS V2 2030 (NZ 2050)", None),
        ("without SBT programme, CNZS V2 NZ2045", OWN, 2030, "CNZS V2 2030 (NZ 2045)", None),
        ("without SBT programme + candidates, CNZS V2 NZ2045", OWN + CANDIDATES, 2030, "CNZS V2 2030 (NZ 2045)", None),
        ("existing measures, company 2045", EXISTING, 2045, "Company 2045", None),
        ("with candidates, company 2045", ALL, 2045, "Company 2045", None),
        ("with candidates, company 2045, only Net-Zero pathways", ALL, 2045, "Company 2045", "Net-Zero"),
        ("with candidates, company 2045, only Stated policies pathways", ALL, 2045, "Company 2045", "Stated policies"),
    ],
    "fronts": [(2030, "Existing measures", EXISTING), (2030, "With candidate measures", ALL),
               (2030, "Without SBT programme, with candidates", OWN + CANDIDATES),
               (2045, "Existing measures", EXISTING), (2045, "With candidate measures", ALL)],
    "pareto_targets": {2030: ["CNZS V2 2030 (NZ 2045)"], 2045: ["Company 2045"]},
    "robust": "with candidates, CNZS V2 NZ2045",
    "fan_targets": [("CNZS V2 2030 (NZ 2045)", 2030), ("Company 2045", 2045)],
    "short_labels": {"Chemical process & feedstock": "Chemicals", "Industrial heat & fuels": "Industrial heat",
                     "Use-phase electricity": "Use-phase electricity"},
}

if __name__ == "__main__":
    run(CONFIG)
