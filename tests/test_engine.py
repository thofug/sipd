"""Engine behaviour independent of the automotive numbers."""
from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
import pytest

import sipd
from sipd.case import CaseError
from sipd.factors import commitment_schedule
from sipd.portfolio import interpolate_years

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "cases" / "_template"


def test_template_case_runs():
    res = sipd.run(TEMPLATE)
    assert res.base_total > 0
    assert set(res.feasibility["category"]) <= {1, 2, 3}


def test_interpolation_holds_ends():
    df = pd.DataFrame({"k": ["a", "a"], "year": [2030, 2040], "v": [1.0, 3.0]})
    out = interpolate_years(df, ["k"], "v", [2025, 2030, 2035, 2040, 2045]).set_index("year")["v"]
    assert out[2025] == 1.0 and out[2035] == 2.0 and out[2045] == 3.0


def test_commitment_gaps_are_interpolated(tmp_path):
    case_dir = tmp_path / "c"
    shutil.copytree(TEMPLATE, case_dir)
    pd.DataFrame([("RM-GE", "USA", 2035, 2035, 22.0), ("RM-GE", "USA", 2040, 2040, 27.0),
                  ("RM-LS", "USA", 2030, 2034, 5.0)],
                 columns=["measure", "region", "year_start", "year_end", "quantity"]
                 ).to_csv(case_dir / "commitments.csv", index=False)
    s = commitment_schedule(sipd.load_case(case_dir)).set_index(["measure", "region", "year"])["quantity"]
    assert s[("RM-GE", "USA", 2037)] == pytest.approx(24.0)   # waypoint gap interpolated
    assert s[("RM-LS", "USA", 2032)] == pytest.approx(5.0)    # range expanded


def test_missing_type2_factor_is_reported(tmp_path):
    case_dir = tmp_path / "c"
    shutil.copytree(TEMPLATE, case_dir)
    t2 = pd.read_csv(case_dir / "type2_factors.csv")
    t2[t2["activity"] != "Copper_Tube"].to_csv(case_dir / "type2_factors.csv", index=False)
    with pytest.raises(CaseError, match="Copper_Tube"):
        sipd.load_case(case_dir)


def test_alpha_capped_at_one(tmp_path):
    case_dir = tmp_path / "c"
    shutil.copytree(TEMPLATE, case_dir)
    c = pd.read_csv(case_dir / "commitments.csv")
    c.loc[c["measure"] == "RM-GE", "quantity"] = 1e15
    c.to_csv(case_dir / "commitments.csv", index=False)
    res = sipd.run(case_dir)
    tot = res.alpha.groupby(["portfolio_scenario", "pathway_scenario", "sector", "region", "year"])["alpha"].sum()
    assert (tot <= 1 + 1e-9).all()


def test_pharma_case_matches_reported_inventory():
    res = sipd.run(ROOT / "cases" / "pharma_major")
    assert res.base_total / 1e9 == pytest.approx(5.15, rel=0.01)
    near = res.targets[res.targets["method"] == "linear_residual"].set_index("ambition")["contraction"]
    assert near["CNZS V2 overarching, NZ 2045"] == pytest.approx(0.225)
    assert near["CNZS V2 overarching, NZ 2050"] == pytest.approx(0.18)


def test_pharma_phases_3_to_5_run_and_active_below_passive():
    res = sipd.run(ROOT / "cases" / "pharma_major")
    assert set(res.case.pathway_scenarios) == {"Net-Zero", "Stated policies", "Current policies"}
    assert (res.totals["e_active"] <= res.totals["e_passive"] + 1e-6).all()
    assert res.priority["alpha"].max() <= 1.0


def test_electronics_case_matches_reported_inventory():
    """Type II = gross footprint before clean-electricity programmes; 2025 active = reported inventory."""
    res = sipd.run(ROOT / "cases" / "electronics_major")
    acts = res.case.tables["activities.csv"].set_index("activity")["scope3_category"]
    by_cat = res.base.groupby(res.base["activity"].map(acts))["emissions"].sum() / 1e9
    assert by_cat["Cat1"] == pytest.approx(32.2, rel=0.01)
    assert by_cat["Cat11"] == pytest.approx(4.9, rel=0.01)
    d = res.detail[(res.detail["year"] == 2025) & (res.detail["portfolio_scenario"] == "Reference")
                   & (res.detail["pathway_scenario"] == "Stated policies")]
    act = d.groupby(d["activity"].map(acts))["e_active"].sum() / 1e9
    assert act.sum() == pytest.approx(15.28, rel=0.01)
    assert act["Cat1"] == pytest.approx(8.2, rel=0.01)
    assert act["Cat11"] == pytest.approx(4.1, rel=0.01)


def test_cases_share_grid_factors():
    """Shared library: the same region gets the same use-phase grid factor in every case."""
    grids = []
    for case in ("pharma_major", "electronics_major"):
        t2 = pd.read_csv(ROOT / "cases" / case / "type2_factors.csv")
        g = t2[t2["unit"] == "kg CO2e/kWh"].set_index("region")["specific_ef"]
        grids.append(g.sort_index())
    pd.testing.assert_series_equal(grids[0], grids[1], check_names=False)


def test_elasticity_dampens_growth(tmp_path):
    case_dir = tmp_path / "c"
    shutil.copytree(TEMPLATE, case_dir)
    acts = pd.read_csv(case_dir / "activities.csv")
    base = sipd.run(case_dir).totals
    acts["elasticity"] = 0.5
    acts.to_csv(case_dir / "activities.csv", index=False)
    damped = sipd.run(case_dir).totals
    key = (damped["year"] == 2050) & (damped["portfolio_scenario"] == "Fast")
    assert damped.loc[key, "e_frozen"].sum() < base.loc[key, "e_frozen"].sum()


def test_optimise_reproduces_engine_and_finds_robust_plan():
    """LP coefficients reproduce the engine for the company plan; the robust plan meets its target."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import shared_inputs as si
    from sipd import optimise as op
    case = sipd.load_case(ROOT / "cases" / "electronics_major")
    res = sipd.run(case)
    ids = ["CEP-RE", "UCE-RE", "FGAS-90", "ALU-LC", "AIR-SEA"]
    regions = ["Asia & RoW", "Europe", "North America"]
    sched = commitment_schedule(case)
    a0 = {(r.measure, r.region): r.share for r in sched[sched["year"] == 2025].itertuples()}
    pr = op.build(res.detail, si.measures(ids, regions).drop_duplicates("measure"), si.measure_costs(ids),
                  a0, regions, 2030)
    ev = op.evaluate(pr, op.plan_array(pr, sched.rename(columns={"share": "alpha"}), 2030), 2030)
    eng = res.totals[res.totals["year"] == 2030].set_index(op.OMEGA)["e_active"]
    assert (ev.set_index(op.OMEGA)["e_active"] - eng).abs().max() < 1e3
    x, ev = op.min_cost(pr, 2030, 12.5e9)
    assert ev["e_active"].max() <= 12.5e9 * (1 + 1e-6)
    assert op.min_cost(pr, 2030, 9.5e9) is None


def test_optimise_handles_time_varying_ratios_and_shared_sectors():
    """Pharma: SBT ratios fall over time, two measures share a sector; optimal plan meets the target in the engine."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import optimise_common as oc
    from sipd import optimise as op
    from sipd.factors import measure_values
    ids = ["SBT-E", "SBT-H", "SBT-P", "SBT-F", "SBT-M", "SBT-O", "MODAL", "LCC", "CIRC", "EFF", "CEP-RE"]
    case = oc.with_library_measures(sipd.load_case(ROOT / "cases" / "pharma_major"), ids)
    res = sipd.run(sipd.load_case(ROOT / "cases" / "pharma_major"))
    vals = measure_values(case, list(range(2026, 2031)))
    sched = commitment_schedule(case)
    a0 = {(r.measure, r.region): r.share for r in sched[sched["year"] == 2025].itertuples()}
    pr = op.build(res.detail, vals[vals["measure"].isin(ids)], oc.si.measure_costs(ids), a0, oc.REGIONS, 2030)
    ev = op.evaluate(pr, op.plan_array(pr, sched.rename(columns={"share": "alpha"}), 2030), 2030)
    eng = res.totals[res.totals["year"] == 2030].set_index(op.OMEGA)["e_active"]
    assert (ev.set_index(op.OMEGA)["e_active"] - eng).abs().max() < 1e3
    x, _ = op.min_cost(pr, 2030, 4.5e9)
    plan = op.plan_frame(pr, x, 2030)
    rr = oc.engine_with_plan(ROOT / "cases" / "pharma_major", plan)
    assert rr.totals[rr.totals["year"] == 2030]["e_active"].max() <= 4.5e9 * (1 + 1e-6)
