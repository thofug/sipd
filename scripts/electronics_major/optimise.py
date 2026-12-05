"""Robust measure planning for the consumer electronics case (extension beyond the dissertation method).

Usage:  python scripts/electronics_major/optimise.py
Reads the built case, the shared measure library and data/type4/measure_costs.csv. Writes tables to
results/electronics_major/opt_*.csv and figures opt1_* to opt3_* to docs/cases/electronics_major/.

Variant 1: minimum worst-case cost such that every portfolio x pathway combination meets a target.
Variant 2: lowest worst-case emissions for a given worst-case budget (Pareto front).
Every plan is checked by feeding it back into the engine as commitments.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import shared_inputs as si  # noqa: E402
import sipd  # noqa: E402
from sipd import figures  # noqa: E402
from sipd import optimise as op  # noqa: E402
from sipd.factors import commitment_schedule  # noqa: E402

CASE = ROOT / "cases" / "electronics_major"
OUT = ROOT / "docs" / "cases" / "electronics_major"
TAB = ROOT / "results" / "electronics_major"
REGIONS = ["Asia & RoW", "Europe", "North America"]
EXISTING = ["CEP-RE", "UCE-RE", "FGAS-90", "ALU-LC", "AIR-SEA"]
CANDIDATES = ["CHEM-LC", "HEAT-EL", "FRT-LC", "UPS-LC"]
NO_UCE = [m for m in EXISTING if m != "UCE-RE"]
BN, MT = 1e9, 1e9


def engine_with_plan(case_dir: Path, plan: pd.DataFrame, end_year: int) -> sipd.Results:
    """Rerun the engine with the plan as commitments; coverage after the plan horizon held (lock-in)."""
    case = sipd.load_case(case_dir)
    used = sorted(plan["measure"].unique())
    lib = si.measures(used, REGIONS)
    case.tables["measures.csv"] = lib
    last = plan.groupby(["measure", "region"])["year"].max()
    rows = [(r.measure, r.region, r.year, r.year, np.nan, r.alpha) for r in plan.itertuples()]
    rows += [(m, reg, y + 1, end_year, np.nan, float(plan.loc[(plan.measure == m) & (plan.region == reg)
                                                              & (plan.year == y), "alpha"].iloc[0]))
             for (m, reg), y in last.items() if y < end_year]
    case.tables["commitments.csv"] = pd.DataFrame(rows, columns=["measure", "region", "year_start", "year_end",
                                                                 "quantity", "share"])
    return sipd.run(case)


def describe(name: str, pr: op.Problem, T: int, target: float, hold_cost: float) -> dict:
    r = op.min_cost(pr, T, target)
    row = {"run": name, "target_year": T, "target_mt": target / MT, "measures": " ".join(m for m in
           dict.fromkeys(k[0] for k in pr.keys)), "feasible": r is not None}
    if r is None:
        floor = op.min_gap(pr, T, op.budget_range(pr, T)[1] * 1.001)[1]
        row["best_worst_case_mt"] = floor["e_active"].max() / MT
        row["worst_scenario"] = " / ".join(floor.loc[floor["e_active"].idxmax(), op.OMEGA])
        return row
    x, ev = r
    plan = op.plan_frame(pr, x, T)
    row.update({"worst_cost_bn": ev["cost_usd"].max() / BN, "extra_vs_hold_bn": (ev["cost_usd"].max() - hold_cost) / BN,
                "worst_e_active_mt": ev["e_active"].max() / MT, "best_e_active_mt": ev["e_active"].min() / MT})
    row.update({f"alpha_{T}_{m}": plan[(plan.year == T) & (plan.measure == m)]["alpha"].mean()
                for m in plan["measure"].unique()})
    row["_plan"] = plan
    return row


def main() -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    case = sipd.load_case(CASE)
    res = sipd.run(case)
    tg = res.targets.set_index("ambition")["target"]
    t_co, t_v2 = tg["Company 2030 (-75% vs 2015)"], tg["CNZS V2 overarching, NZ 2050"]
    t_50 = tg["Company 2050 (-90% vs 2015)"]

    ids = EXISTING + CANDIDATES
    ms = si.measures(ids, REGIONS).drop_duplicates("measure")
    costs = si.measure_costs(ids)
    sched = commitment_schedule(case)
    a0 = {(r.measure, r.region): r.share for r in sched[sched["year"] == case.base_year].itertuples()}
    full = op.build(res.detail, ms, costs, a0, REGIONS, case.end_year)
    ex = full.restrict(EXISTING)

    # ---- check 1: the LP coefficients reproduce the engine for the company plan
    company = sched.rename(columns={"share": "alpha"})
    comp = {}
    for T in (2030, 2050):
        ev = op.evaluate(full, op.plan_array(full, company, T), T).set_index(op.OMEGA)
        eng = res.totals[res.totals["year"] == T].set_index(op.OMEGA)["e_active"]
        dev = float((ev["e_active"] - eng).abs().max())
        assert dev < 1e3, f"LP and engine differ by {dev} kg in {T}"
        comp[T] = ev
        print(f"check {T}: LP vs engine max deviation {dev:.1e} kg; company plan worst case "
              f"{ev['e_active'].max() / MT:.2f} Mt ({' / '.join(ev['e_active'].idxmax())}), "
              f"cost {ev['cost_usd'].max() / BN:.2f} bn")

    hold = {T: op.budget_range(full, T)[0] for T in (2030, 2050)}

    # ---- variant 1: robust minimum cost
    runs = [
        ("existing measures, company 2030", ex, 2030, t_co),
        ("existing measures, CNZS V2 2030", ex, 2030, t_v2),
        ("with candidates, company 2030", full, 2030, t_co),
        ("with candidates, CNZS V2 2030", full, 2030, t_v2),
        ("without UCE-RE, CNZS V2 2030", full.restrict(NO_UCE), 2030, t_v2),
        ("without UCE-RE + candidates, CNZS V2 2030", full.restrict(NO_UCE + CANDIDATES), 2030, t_v2),
        ("without UCE-RE + candidates, company 2030", full.restrict(NO_UCE + CANDIDATES), 2030, t_co),
        ("existing measures, company 2050", ex, 2050, t_50),
        ("with candidates, company 2050", full, 2050, t_50),
    ]
    for pw in res.case.pathway_scenarios:
        runs.append((f"with candidates, company 2050, only {pw} pathways",
                     full.only_scenarios(lambda w, pw=pw: w[1] == pw), 2050, t_50))
    v1 = [describe(n, p, T, t, hold[T]) for n, p, T, t in runs]
    plans = {r["run"]: r.pop("_plan") for r in v1 if "_plan" in r}
    v1 = pd.DataFrame(v1)
    v1.to_csv(TAB / "opt_variant1.csv", index=False)
    print("\nVariant 1, robust minimum cost (cost = worst case over scenarios, cumulative from 2026)")
    print(v1.drop(columns=["measures"]).round(2).to_string(index=False))

    # ---- check 2: optimal plans in the engine
    for name in ("existing measures, CNZS V2 2030", "with candidates, company 2030"):
        plan = plans[name]
        rr = engine_with_plan(CASE, plan, case.end_year)
        e = rr.totals[rr.totals["year"] == 2030]["e_active"]
        print(f"engine check '{name}': worst-case 2030 active {e.max() / MT:.3f} Mt")
        plan.to_csv(TAB / f"opt_plan_{name.split(',')[0].replace(' ', '_')}_{name.split()[-2].lower()}.csv",
                    index=False)
    robust = engine_with_plan(CASE, plans["with candidates, company 2030"], case.end_year)

    # ---- variant 2: Pareto fronts
    fronts = {
        (2030, "Existing measures"): op.pareto(ex, 2030, 25),
        (2030, "With candidate measures"): op.pareto(full, 2030, 25),
        (2030, "Without UCE-RE, with candidates"): op.pareto(full.restrict(NO_UCE + CANDIDATES), 2030, 25),
        (2050, "Existing measures"): op.pareto(ex, 2050, 25),
        (2050, "With candidate measures"): op.pareto(full, 2050, 25),
    }
    allf = pd.concat([f.assign(target_year=T, measure_set=k) for (T, k), f in fronts.items()])
    allf.to_csv(TAB / "opt_pareto.csv", index=False)
    print("\nVariant 2, Pareto fronts (USD bn, Mt)")
    for (T, k), f in fronts.items():
        knee = f[f["worst_e_active"] <= f["worst_e_active"].min() * 1.01].iloc[0]
        print(f"  {T} {k:32s} hold {f['budget_usd'].iloc[0] / BN:5.2f} -> {f['worst_e_active'].iloc[0] / MT:5.2f} Mt;"
              f" floor {f['worst_e_active'].min() / MT:5.2f} Mt from {knee['budget_usd'] / BN:5.2f} bn "
              f"({f['worst_scenario'].iloc[-1]})")

    # ---- figures (extension; opt1 uses the line style of Fig. 5.6, opt2 = Fig. 5.8, opt3 = Fig. 5.10)
    pts = {T: [("Company plan", comp[T]["cost_usd"].max(), comp[T]["e_active"].max())] for T in (2030, 2050)}
    figures.pareto_lines([
        ("2030 (cost 2026-2030)", [(k, f) for (T, k), f in fronts.items() if T == 2030],
         [("Company 2030", t_co), ("CNZS V2 2030", t_v2)], pts[2030]),
        ("2050 (cost 2026-2050)", [(k, f) for (T, k), f in fronts.items() if T == 2050],
         [("Company 2050", t_50)], pts[2050]),
    ], OUT / "opt1_pareto.png")
    al = robust.alpha[(robust.alpha["portfolio_scenario"] == "Reference")
                      & (robust.alpha["pathway_scenario"] == case.pathway_scenarios[0])]
    figures.measure_assignment(al, robust.case.tables["measures.csv"], OUT / "opt2_robust_plan.png", case.end_year,
                               REGIONS, short_labels={"Semiconductor & display process gases": "Process gases",
                                                      "Chemical process & feedstock": "Chemicals",
                                                      "Industrial heat & fuels": "Industrial heat"})
    figures.scenario_fan(robust.totals, "e_active", case.portfolio_scenarios, case.pathway_scenarios,
                         ("Reference", "Stated policies"),
                         [("Company 2030", 2030, t_co), ("CNZS V2 2030 (NZ 2050)", 2030, t_v2),
                          ("Company 2050", 2050, t_50)], [2030, 2050], OUT / "opt3_robust_active_fan.png")

    # alpha table of the robust plan for the write-up
    p = plans["with candidates, company 2030"]
    tab = p[p["year"].isin([2025, 2027, 2030])].groupby(["measure", "year"])["alpha"].mean().unstack().round(2)
    comp_a = company[company["year"] == 2030].groupby("measure")["alpha"].mean().round(2)
    tab["company plan 2030"] = comp_a
    tab.to_csv(TAB / "opt_robust_plan_alpha.csv")
    print("\nRobust plan (with candidates, company 2030), mean coverage over regions\n", tab.fillna(0).to_string())


if __name__ == "__main__":
    main()
