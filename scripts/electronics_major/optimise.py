"""Robust measure planning for the consumer electronics case (extension beyond the dissertation method).

Usage:  python scripts/electronics_major/optimise.py
Writes tables to results/electronics_major/opt_*.csv and figures opt1 to opt3 to
docs/cases/electronics_major/. Model and checks: scripts/optimise_common.py, src/sipd/optimise.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from optimise_common import run  # noqa: E402

EXISTING = ["CEP-RE", "UCE-RE", "FGAS-90", "ALU-LC", "AIR-SEA"]
CANDIDATES = ["CHEM-LC", "HEAT-EL", "FRT-LC", "UPS-LC"]
NO_UCE = [m for m in EXISTING if m != "UCE-RE"]
ALL = EXISTING + CANDIDATES

CONFIG = {
    "case_dir": ROOT / "cases" / "electronics_major",
    "out": ROOT / "docs" / "cases" / "electronics_major",
    "tab": ROOT / "results" / "electronics_major",
    "existing": EXISTING,
    "candidates": CANDIDATES,
    "targets": {"Company 2030": "Company 2030 (-75% vs 2015)", "CNZS V2 2030": "CNZS V2 overarching, NZ 2050",
                "Company 2050": "Company 2050 (-90% vs 2015)"},
    "v1": [
        ("existing measures, company 2030", EXISTING, 2030, "Company 2030", None),
        ("existing measures, CNZS V2 2030", EXISTING, 2030, "CNZS V2 2030", None),
        ("with candidates, company 2030", ALL, 2030, "Company 2030", None),
        ("with candidates, CNZS V2 2030", ALL, 2030, "CNZS V2 2030", None),
        ("without UCE-RE, CNZS V2 2030", NO_UCE, 2030, "CNZS V2 2030", None),
        ("without UCE-RE + candidates, CNZS V2 2030", NO_UCE + CANDIDATES, 2030, "CNZS V2 2030", None),
        ("without UCE-RE + candidates, company 2030", NO_UCE + CANDIDATES, 2030, "Company 2030", None),
        ("existing measures, company 2050", EXISTING, 2050, "Company 2050", None),
        ("with candidates, company 2050", ALL, 2050, "Company 2050", None),
        ("with candidates, company 2050, only Net-Zero pathways", ALL, 2050, "Company 2050", "Net-Zero"),
        ("with candidates, company 2050, only Stated policies pathways", ALL, 2050, "Company 2050", "Stated policies"),
    ],
    "fronts": [(2030, "Existing measures", EXISTING), (2030, "With candidate measures", ALL),
               (2030, "Without UCE-RE, with candidates", NO_UCE + CANDIDATES),
               (2050, "Existing measures", EXISTING), (2050, "With candidate measures", ALL)],
    "pareto_targets": {2030: ["Company 2030", "CNZS V2 2030"], 2050: ["Company 2050"]},
    "robust": "with candidates, company 2030",
    "fan_targets": [("Company 2030", 2030), ("CNZS V2 2030", 2030), ("Company 2050", 2050)],
    "short_labels": {"Semiconductor & display process gases": "Process gases",
                     "Chemical process & feedstock": "Chemicals", "Industrial heat & fuels": "Industrial heat"},
}

if __name__ == "__main__":
    run(CONFIG)
