"""Shared runner for the robust measure optimisation (extension beyond the dissertation method).

Each case script defines a config dict and calls ``run(config)``. Both variants run on the same
engine, the same shared measure library (data/type4/measures.csv) and the same cost library
(data/type4/measure_costs.csv), so results are comparable across cases.

Variant 1: minimum worst-case cost such that every portfolio x pathway combination meets a target.
Variant 2: lowest worst-case emissions for a given worst-case budget (Pareto front).
Checks: the LP reproduces the engine for the published plan; optimal plans are fed back into the
engine as commitments.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import shared_inputs as si  # noqa: E402
import sipd  # noqa: E402
from sipd import figures  # noqa: E402
from sipd import optimise as op  # noqa: E402
from sipd.factors import commitment_schedule, measure_values  # noqa: E402

REGIONS = ["Asia & RoW", "Europe", "North America"]
BN = MT = 1e9


def with_library_measures(case: sipd.Case, ids: list[str]) -> sipd.Case:
    """Case with measures from the shared library appended where the case does not define them."""
    have = set(case.tables["measures.csv"]["measure"])
    add = [m for m in ids if m not in have]
    if add:
        case.tables["measures.csv"] = pd.concat([case.tables["measures.csv"], si.measures(add, REGIONS)],
                                                ignore_index=True)
    return case


def engine_with_plan(case_dir: Path, plan: pd.DataFrame) -> sipd.Results:
    """Rerun the engine with the plan as commitments; coverage after the plan horizon held (lock-in)."""
    case = with_library_measures(sipd.load_case(case_dir), sorted(plan["measure"].unique()))
    end = case.end_year
    rows = [(r.measure, r.region, r.year, r.year, np.nan, r.alpha) for r in plan.itertuples()]
    last = plan.sort_values("year").groupby(["measure", "region"]).last()
    rows += [(m, reg, int(r["year"]) + 1, end, np.nan, float(r["alpha"]))
             for (m, reg), r in last.iterrows() if r["year"] < end]
    keep = case.tables["commitments.csv"]
    keep = keep[~keep["measure"].isin(plan["measure"].unique())]
    case.tables["commitments.csv"] = pd.concat(
        [keep, pd.DataFrame(rows, columns=["measure", "region", "year_start", "year_end", "quantity", "share"])],
        ignore_index=True)
    return sipd.run(case)


def describe(name: str, pr: op.Problem, T: int, target: float, hold_cost: float) -> dict:
    r = op.min_cost(pr, T, target)
    row = {"run": name, "target_year": T, "target_mt": target / MT,
           "measures": " ".join(dict.fromkeys(k[0] for k in pr.keys)), "feasible": r is not None}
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


def run(cfg: dict) -> None:
    """cfg keys: case_dir, out, tab, existing, candidates, targets {label: ambition},
    v1 [(name, measure ids, year, target label, pathway filter or None)],
    fronts [(year, label, measure ids)], robust (v1 run name for figures), fan_targets [(label, year, ambition)],
    short_labels, pareto_targets {year: [labels]}."""
    tab, out = cfg["tab"], cfg["out"]
    tab.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    ids = cfg["existing"] + cfg["candidates"]
    case = with_library_measures(sipd.load_case(cfg["case_dir"]), ids)
    res = sipd.run(sipd.load_case(cfg["case_dir"]))
    tg = res.targets.set_index("ambition")["target"]
    T = {lab: float(tg[amb]) for lab, amb in cfg["targets"].items()}
    years = sorted({y for _, _, y, _, _ in cfg["v1"]} | {y for y, _, _ in cfg["fronts"]})

    values = measure_values(case, list(range(case.base_year + 1, case.end_year + 1)))
    values = values[values["measure"].isin(ids)]
    costs = si.measure_costs(ids)
    sched = commitment_schedule(case)
    a0 = {(r.measure, r.region): r.share for r in sched[sched["year"] == case.base_year].itertuples()}
    full = op.build(res.detail, values, costs, a0, REGIONS, case.end_year)

    # check 1: the LP reproduces the engine for the published plan
    company = sched[sched["measure"].isin(ids)].rename(columns={"share": "alpha"})
    comp = {}
    for y in years:
        ev = op.evaluate(full, op.plan_array(full, company, y), y).set_index(op.OMEGA)
        eng = res.totals[res.totals["year"] == y].set_index(op.OMEGA)["e_active"]
        dev = float((ev["e_active"] - eng).abs().max())
        comp[y] = ev
        print(f"check {y}: LP vs engine max deviation {dev / MT:.4f} Mt; published plan worst case "
              f"{ev['e_active'].max() / MT:.2f} Mt ({' / '.join(ev['e_active'].idxmax())}), "
              f"cost {ev['cost_usd'].max() / BN:.2f} bn")
        # exact unless the published plan covers a sector above 100 %: the engine then rescales after the
        # crossover check per activity, the LP before it (optimal plans keep the sum <= 1)
        assert dev < 0.02 * eng.max(), f"LP and engine differ by {dev / MT:.3f} Mt in {y}"
    hold = {y: op.budget_range(full, y)[0] for y in years}

    # variant 1
    v1 = []
    for name, ms, y, lab, pw in cfg["v1"]:
        pr = full.restrict(ms)
        if pw:
            pr = pr.only_scenarios(lambda w, pw=pw: w[1] == pw)
        v1.append(describe(name, pr, y, T[lab], hold[y]))
    plans = {r["run"]: r.pop("_plan") for r in v1 if "_plan" in r}
    v1 = pd.DataFrame(v1)
    v1.to_csv(tab / "opt_variant1.csv", index=False)
    pub = pd.DataFrame([{"run": "published plan", "target_year": y, "worst_e_active_mt": comp[y]["e_active"].max() / MT,
                         "worst_cost_bn": comp[y]["cost_usd"].max() / BN, "extra_vs_hold_bn": (comp[y]["cost_usd"].max()
                         - hold[y]) / BN, "hold_cost_bn": hold[y] / BN} for y in years])
    pub.to_csv(tab / "opt_published_plan.csv", index=False)
    print("\nVariant 1, robust minimum cost (worst case over scenarios, cumulative cost from base year + 1)")
    cols = ["run", "feasible", "target_mt", "worst_cost_bn", "extra_vs_hold_bn", "best_worst_case_mt", "worst_scenario"]
    print(v1[[c for c in cols if c in v1]].round(2).to_string(index=False))
    print(pub.round(2).to_string(index=False))

    # check 2: optimal plans in the engine
    for name, plan in plans.items():
        y = int(plan["year"].max())
        rr = engine_with_plan(cfg["case_dir"], plan)
        e = rr.totals[rr.totals["year"] == y]["e_active"].max()
        print(f"engine check '{name}': worst-case {y} active {e / MT:.3f} Mt")
        plan.to_csv(tab / f"opt_plan_{name.replace(', ', '_').replace(' ', '_').replace('/', '')}.csv", index=False)

    # variant 2
    fronts = {(y, lab): op.pareto(full.restrict(ms), y, 25) for y, lab, ms in cfg["fronts"]}
    pd.concat([f.assign(target_year=y, measure_set=k) for (y, k), f in fronts.items()]).to_csv(
        tab / "opt_pareto.csv", index=False)
    print("\nVariant 2, Pareto fronts (USD bn, Mt)")
    for (y, k), f in fronts.items():
        knee = f[f["worst_e_active"] <= f["worst_e_active"].min() * 1.01].iloc[0]
        print(f"  {y} {k:36s} hold {f['budget_usd'].iloc[0] / BN:6.2f} -> {f['worst_e_active'].iloc[0] / MT:5.2f} Mt;"
              f" floor {f['worst_e_active'].min() / MT:5.2f} Mt from {knee['budget_usd'] / BN:6.2f} bn "
              f"({f['worst_scenario'].iloc[-1]})")

    # figures: opt1 Pareto (Fig. 5.6 line style), opt2 measure assignment (Fig. 5.8), opt3 active fan (Fig. 5.10)
    panels = []
    for y in sorted({y for y, _ in fronts}):
        panels.append((f"{y} (cost {case.base_year + 1}-{y})", [(k, f) for (yy, k), f in fronts.items() if yy == y],
                       [(lab, T[lab]) for lab in cfg["pareto_targets"][y]],
                       [("Published plan", comp[y]["cost_usd"].max(), comp[y]["e_active"].max())]))
    figures.pareto_lines(panels, out / "opt1_pareto.png")
    robust = engine_with_plan(cfg["case_dir"], plans[cfg["robust"]])
    P, S = robust.case.portfolio_scenarios, robust.case.pathway_scenarios
    ref = (robust.case.config["portfolio"].get("reference", P[0]), robust.case.config["pathways"].get("reference", S[0]))
    al = robust.alpha[(robust.alpha["portfolio_scenario"] == ref[0]) & (robust.alpha["pathway_scenario"] == S[0])]
    al = al[al["measure"].isin(plans[cfg["robust"]]["measure"].unique())]
    figures.measure_assignment(al, robust.case.tables["measures.csv"], out / "opt2_robust_plan.png", case.end_year,
                               REGIONS, short_labels=cfg.get("short_labels"))
    figures.scenario_fan(robust.totals, "e_active", P, S, ref, [(lab, y, T[lab]) for lab, y in cfg["fan_targets"]],
                         sorted({y for _, y in cfg["fan_targets"]}), out / "opt3_robust_active_fan.png")

    # coverage table of the robust plan
    p = plans[cfg["robust"]]
    y = int(p["year"].max())
    tbl = p[p["year"].isin([case.base_year, case.base_year + 2, y])].groupby(["measure", "year"])["alpha"].mean().unstack()
    tbl[f"published plan {y}"] = company[company["year"] == y].groupby("measure")["alpha"].mean()
    tbl = tbl.round(2)
    tbl.to_csv(tab / "opt_robust_plan_alpha.csv")
    print(f"\nRobust plan '{cfg['robust']}', mean coverage over regions\n", tbl.fillna(0).to_string())
