"""Robust measure planning on top of Phases 2 to 4 (extension, not part of the dissertation method).

The engine gives, per portfolio x pathway scenario omega, sector, region and year, the frozen
(Type II) and passive (Type III) emissions. For a relative Type IV measure with factor ratio q,
coverage alpha reduces active emissions by

    alpha * sum_activities max(e_passive - q * e_frozen, 0)

which is eq. 4-30 including the crossover switch-off. The decision is one coverage plan
alpha[measure, region, year] for all scenarios (here-and-now), so a plan is robust when it meets a
constraint in every omega. Cost is proportional to covered volume, expressed in tonnes the covered
activity would emit at the base-year factor: cost = c * alpha * e_frozen * (1 - q).

Two linear programmes (scipy / HiGHS):
- ``min_cost``: minimise the worst-case cumulative cost subject to active emissions <= target in the
  target year for every omega.
- ``min_gap``: minimise the worst-case active emissions in the target year subject to a budget on
  the worst-case cumulative cost. A sweep over budgets gives the Pareto front.

Constraints on the plan: coverage never falls (lock-in of contracts and capex), rises by at most
``ramp_per_year`` per year, stays at or below ``max_share``, and the measures of one sector and
region cover at most 100 % together. Base-year coverage is fixed.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog

OMEGA = ["portfolio_scenario", "pathway_scenario"]


@dataclass
class Problem:
    keys: list[tuple[str, str]]          # (measure, region)
    sector: dict[str, str]               # measure -> sector
    years: list[int]                     # decision years, base_year + 1 .. last year
    scenarios: list[tuple[str, str]]     # omega
    R: np.ndarray                        # [omega, key, year] reduction per unit alpha, kg
    V: np.ndarray                        # [omega, key, year] cost per unit alpha, USD
    P: np.ndarray                        # [omega, year] passive total, kg
    a0: np.ndarray                       # [key] base-year coverage
    ub: np.ndarray                       # [key] max share
    ramp: np.ndarray                     # [key] max increase per year
    base_year: int

    def restrict(self, measures: list[str]) -> "Problem":
        """Same problem with only the given measures (the others held at zero)."""
        idx = [i for i, (m, _) in enumerate(self.keys) if m in measures]
        return Problem([self.keys[i] for i in idx], {m: s for m, s in self.sector.items() if m in measures},
                       self.years, self.scenarios, self.R[:, idx], self.V[:, idx], self.P,
                       self.a0[idx], self.ub[idx], self.ramp[idx], self.base_year)

    def only_scenarios(self, keep) -> "Problem":
        """Same problem over a subset of scenarios, e.g. one pathway scenario across all portfolios."""
        idx = [i for i, w in enumerate(self.scenarios) if keep(w)]
        return Problem(self.keys, self.sector, self.years, [self.scenarios[i] for i in idx], self.R[idx],
                       self.V[idx], self.P[idx], self.a0, self.ub, self.ramp, self.base_year)


def build(detail: pd.DataFrame, measures: pd.DataFrame, costs: pd.DataFrame, base_alpha: dict,
          regions: list[str], last_year: int) -> Problem:
    """Coefficients from ``Results.detail``.

    ``measures``: relative measures, either one row per measure with a constant ratio
    (measure, sector, specific_ef, basis) or the long table of ``sipd.factors.measure_values``
    (measure, sector, region, year, basis, value) for ratios that change over time, e.g. a
    supplier on a science-based trajectory.
    ``costs``: measure, cost_usd_per_t, max_share, ramp_per_year.
    ``base_alpha``: {(measure, region): coverage in the base year}, missing = 0.
    """
    if (measures["basis"] != "relative").any():
        raise ValueError("optimise supports relative measures only")
    base_year = int(detail["year"].min())
    years = list(range(base_year + 1, last_year + 1))
    ids = list(dict.fromkeys(measures["measure"]))
    if "year" not in measures:
        measures = (measures.drop_duplicates("measure").drop(columns=["region", "year"], errors="ignore")
                    .merge(pd.DataFrame({"region": regions}), how="cross")
                    .merge(pd.DataFrame({"year": years}), how="cross")
                    .assign(value=lambda m: m["specific_ef"].astype(float)))
    ratio = measures.set_index(["measure", "region", "year"])["value"].astype(float).sort_index()
    d = detail[detail["year"].between(base_year + 1, last_year)]
    scen = sorted(d[OMEGA].drop_duplicates().itertuples(index=False, name=None))
    keys = [(m, r) for m in ids for r in regions]
    sector = dict(zip(measures["measure"], measures["sector"]))
    cost = costs.set_index("measure")
    R = np.zeros((len(scen), len(keys), len(years)))
    V = np.zeros_like(R)
    yi = {y: i for i, y in enumerate(years)}
    si = {s: i for i, s in enumerate(scen)}
    for k, (m, r) in enumerate(keys):
        q = d[(d["sector"] == sector[m]) & (d["region"] == r)]
        if q.empty:
            continue
        rt = ratio.loc[m, r].reindex(q["year"]).to_numpy()
        red = np.maximum(q["e_passive"].to_numpy() - rt * q["e_frozen"].to_numpy(), 0.0)
        vol = q["e_frozen"].to_numpy() * (1 - rt) / 1000 * float(cost.at[m, "cost_usd_per_t"])
        g = pd.DataFrame({"p": q[OMEGA[0]].to_numpy(), "s": q[OMEGA[1]].to_numpy(), "y": q["year"].to_numpy(),
                          "red": red, "vol": vol}).groupby(["p", "s", "y"])[["red", "vol"]].sum()
        for (p, s, y), row in g.iterrows():
            R[si[(p, s)], k, yi[y]] = row["red"]
            V[si[(p, s)], k, yi[y]] = row["vol"]
    P = np.zeros((len(scen), len(years)))
    for (p, s, y), v in d.groupby(OMEGA + ["year"])["e_passive"].sum().items():
        P[si[(p, s)], yi[y]] = v
    a0 = np.array([base_alpha.get(k, 0.0) for k in keys])
    ub = np.maximum(np.array([float(cost.at[m, "max_share"]) for m, _ in keys]), a0)
    ramp = np.array([float(cost.at[m, "ramp_per_year"]) for m, _ in keys])
    return Problem(keys, sector, years, scen, R, V, P, a0, ub, ramp, base_year)


# ---- LP assembly --------------------------------------------------------------------------------
def _plan_constraints(pr: Problem, T: int):
    """Lock-in, ramp and sector-sum rows for the plan variables x[k, t], t <= T."""
    nk, nt = len(pr.keys), T - pr.base_year
    var = lambda k, t: k * nt + t  # noqa: E731
    rows, cols, vals, rhs = [], [], [], []
    r = 0
    for k in range(nk):
        for t in range(nt):
            # lock-in: x[t-1] - x[t] <= 0 ; ramp: x[t] - x[t-1] <= ramp
            if t == 0:
                rows += [r, r + 1]; cols += [var(k, t), var(k, t)]; vals += [-1.0, 1.0]
                rhs += [-pr.a0[k], pr.a0[k] + pr.ramp[k]]
            else:
                rows += [r, r, r + 1, r + 1]
                cols += [var(k, t - 1), var(k, t), var(k, t), var(k, t - 1)]
                vals += [1.0, -1.0, 1.0, -1.0]
                rhs += [0.0, pr.ramp[k]]
            r += 2
    groups: dict[tuple[str, str], list[int]] = {}
    for k, (m, reg) in enumerate(pr.keys):
        groups.setdefault((pr.sector[m], reg), []).append(k)
    for ks in groups.values():
        if len(ks) < 2:
            continue
        for t in range(nt):
            for k in ks:
                rows.append(r); cols.append(var(k, t)); vals.append(1.0)
            rhs.append(1.0)
            r += 1
    return rows, cols, vals, rhs, r


def _solve(pr: Problem, T: int, mode: str, target: float | None = None, budget: float | None = None):
    nk, nt = len(pr.keys), T - pr.base_year
    nx = nk * nt
    z = nx                                   # epigraph variable
    rows, cols, vals, rhs, r = _plan_constraints(pr, T)
    tT = nt - 1
    S = 1e-9                                 # kg -> Mt, USD -> USD bn
    Vt = pr.V[:, :, :nt].reshape(len(pr.scenarios), nx) * S
    Rt = np.zeros((len(pr.scenarios), nx))
    Rt[:, [k * nt + tT for k in range(nk)]] = pr.R[:, :, tT] * S
    PT = pr.P[:, tT] * S
    target = None if target is None else target * S
    budget = None if budget is None else budget * S
    for w in range(len(pr.scenarios)):
        if mode == "min_cost":
            # cost_w - z <= 0 ;  P - R x <= target
            nz = np.nonzero(Vt[w])[0]
            rows += [r] * (len(nz) + 1); cols += list(nz) + [z]; vals += list(Vt[w, nz]) + [-1.0]
            rhs.append(0.0); r += 1
            nz = np.nonzero(Rt[w])[0]
            rows += [r] * len(nz); cols += list(nz); vals += list(-Rt[w, nz])
            rhs.append(target - PT[w]); r += 1
        else:
            # P - R x - z <= 0 ;  cost_w <= budget
            nz = np.nonzero(Rt[w])[0]
            rows += [r] * (len(nz) + 1); cols += list(nz) + [z]; vals += list(-Rt[w, nz]) + [-1.0]
            rhs.append(-PT[w]); r += 1
            nz = np.nonzero(Vt[w])[0]
            rows += [r] * len(nz); cols += list(nz); vals += list(Vt[w, nz])
            rhs.append(budget); r += 1
    A = sparse.csr_matrix((vals, (rows, cols)), shape=(r, nx + 1))
    c = np.zeros(nx + 1)
    c[z] = 1.0
    # tie-breaker: among optimal plans prefer the one with the lowest mean cost over scenarios
    c[:nx] = 1e-6 * Vt.mean(axis=0)
    bounds = [(0.0, float(pr.ub[k])) for k in range(nk) for _ in range(nt)] + [(None, None)]
    sol = linprog(c, A_ub=A, b_ub=np.array(rhs), bounds=bounds, method="highs")
    if sol.status != 0:
        return None
    x = sol.x[:nx].reshape(nk, nt)
    return x


def evaluate(pr: Problem, x: np.ndarray, T: int) -> pd.DataFrame:
    """Active emissions in year T and cumulative cost base_year+1..T per omega for plan x[key, year]."""
    nt = T - pr.base_year
    e = pr.P[:, nt - 1] - np.einsum("wk,k->w", pr.R[:, :, nt - 1], x[:, nt - 1])
    cost = np.einsum("wkt,kt->w", pr.V[:, :, :nt], x[:, :nt])
    return pd.DataFrame({"portfolio_scenario": [s[0] for s in pr.scenarios],
                         "pathway_scenario": [s[1] for s in pr.scenarios],
                         "e_active": e, "cost_usd": cost})


def plan_frame(pr: Problem, x: np.ndarray, T: int) -> pd.DataFrame:
    """Plan as long table measure, sector, region, year, alpha (base year included)."""
    nt = T - pr.base_year
    rows = []
    for k, (m, r) in enumerate(pr.keys):
        rows.append((m, pr.sector[m], r, pr.base_year, pr.a0[k]))
        rows += [(m, pr.sector[m], r, y, x[k, i]) for i, y in enumerate(pr.years[:nt])]
    return pd.DataFrame(rows, columns=["measure", "sector", "region", "year", "alpha"])


def plan_array(pr: Problem, alpha: pd.DataFrame, T: int) -> np.ndarray:
    """Plan x[key, year] from a long table with measure, region, year, alpha (missing = 0).

    Where the measures of one sector and region sum above 1, they are scaled down to 1 as in the
    engine (eq. 4-30 needs total coverage <= 1)."""
    nt = T - pr.base_year
    a = alpha.set_index(["measure", "region", "year"])["alpha"]
    x = np.array([[min(float(a.get((m, r, y), 0.0)), 1.0) for y in pr.years[:nt]] for m, r in pr.keys])
    groups: dict[tuple[str, str], list[int]] = {}
    for k, (m, r) in enumerate(pr.keys):
        groups.setdefault((pr.sector[m], r), []).append(k)
    for ks in groups.values():
        tot = x[ks].sum(axis=0)
        x[ks] = np.where(tot > 1, x[ks] / np.maximum(tot, 1e-12), x[ks])
    return x


def min_cost(pr: Problem, T: int, target: float):
    """Robust minimum-cost plan meeting ``target`` in year T in every scenario; None if infeasible."""
    x = _solve(pr, T, "min_cost", target=target)
    return None if x is None else (x, evaluate(pr, x, T))


def min_gap(pr: Problem, T: int, budget: float):
    """Plan with the lowest worst-case active emissions in year T within a worst-case budget."""
    x = _solve(pr, T, "min_gap", budget=budget)
    return None if x is None else (x, evaluate(pr, x, T))


def budget_range(pr: Problem, T: int) -> tuple[float, float]:
    """Worst-case cost of holding base-year coverage, and of the fastest possible ramp-up."""
    nt = T - pr.base_year
    hold = np.repeat(pr.a0[:, None], nt, axis=1)
    fast = np.minimum(pr.a0[:, None] + pr.ramp[:, None] * np.arange(1, nt + 1)[None, :], pr.ub[:, None])
    return evaluate(pr, hold, T)["cost_usd"].max(), evaluate(pr, fast, T)["cost_usd"].max()


def pareto(pr: Problem, T: int, n: int = 15) -> pd.DataFrame:
    """Budget sweep from the hold-coverage cost to the full ramp-up cost."""
    lo, hi = budget_range(pr, T)
    out = []
    for b in np.linspace(lo, hi, n):
        res = min_gap(pr, T, b * (1 + 1e-9))
        if res is None:
            continue
        ev = res[1]
        out.append({"budget_usd": b, "worst_e_active": ev["e_active"].max(),
                    "worst_cost_usd": ev["cost_usd"].max(),
                    "worst_scenario": " / ".join(ev.loc[ev["e_active"].idxmax(), OMEGA])})
    return pd.DataFrame(out)
