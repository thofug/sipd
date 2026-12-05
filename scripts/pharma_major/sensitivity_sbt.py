"""Sensitivity of the pharma case to delivery of the supplier SBT programme.

Variants scale the annual reduction rate of every SBT-* measure (coverage alpha unchanged):
  full    suppliers deliver their trajectory (base case)
  half    suppliers deliver half of their trajectory
  none    suppliers deliver nothing beyond the sector pathway (bound)

Usage:  python scripts/pharma_major/sensitivity_sbt.py
Writes results/pharma_major/sensitivity_sbt_*.csv and prints the key numbers.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import sipd  # noqa: E402

CASE = ROOT / "cases" / "pharma_major"
OUT = ROOT / "results" / "pharma_major"
VARIANTS = {"full": 1.0, "half": 0.5, "none": 0.0}
MT = 1e9


def run_variant(delivery: float) -> sipd.Results:
    case = sipd.load_case(CASE)
    m = case.tables["measures.csv"].copy()
    sbt = m["measure"].str.startswith("SBT-")
    m.loc[sbt, "annual_reduction"] = m.loc[sbt, "annual_reduction"].astype(float) * delivery
    case.tables["measures.csv"] = m
    return sipd.run(case)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    feas, dec = [], []
    for name, k in VARIANTS.items():
        res = run_variant(k)
        feas.append(res.feasibility.assign(variant=name))
        dec.append(res.decomposition.assign(variant=name))
    feas = pd.concat(feas, ignore_index=True)
    dec = pd.concat(dec, ignore_index=True)
    for c in ["target", "e_passive", "e_active", "gap_passive", "gap_active"]:
        feas[c] = feas[c] / MT
    for c in ["e_frozen", "e_passive", "e_active", "portfolio_effect", "market_effect", "oem_effect"]:
        dec[c] = dec[c] / MT
    feas.to_csv(OUT / "sensitivity_sbt_feasibility_mt.csv", index=False)
    dec.to_csv(OUT / "sensitivity_sbt_decomposition_mt.csv", index=False)

    pd.set_option("display.width", 160)
    print("Category counts over 9 scenario combinations (cat1/cat2/cat3):")
    counts = (feas.groupby(["ambition", "variant", "category"]).size().unstack(fill_value=0)
              .reindex(columns=[1, 2, 3], fill_value=0))
    print(counts.unstack("variant").swaplevel(axis=1).sort_index(axis=1).to_string())

    ref = feas[feas["portfolio_scenario"] == "Reference"]
    print("\nReference portfolio, 2030: active emissions and gap to CNZS V2 (NZ 2045), Mt")
    t = ref[ref["ambition"].str.contains("NZ 2045")].pivot_table(
        index="pathway_scenario", columns="variant", values=["e_active", "gap_active"])
    print(t.round(2).to_string())

    print("\nReference portfolio: rho and company effect (Mt)")
    d = dec[dec["portfolio_scenario"] == "Reference"].pivot_table(
        index=["year", "pathway_scenario"], columns="variant", values=["oem_effect", "rho"])
    print(d.round(2).to_string())


if __name__ == "__main__":
    main()
