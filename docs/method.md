# Method: from equations to code

This repository is the author's further development of the method beyond the dissertation:
Fugger, T. (2026). *Sector-integrated Portfolio Decarbonisation for Automotive OEMs*. Dissertation,
Technische Universität Braunschweig. Vulkan Verlag, Essen. ISBN 978-3-8027-8423-1. The tables map
the dissertation's equations to the code; the last section lists what goes beyond them.

Equation numbers refer to the framework chapter of Fugger (2026). All emission factors in the
code are gross factors (specific factor x utilisation factor), i.e. per unit of activity in the
finished product.

## Phase 1: baseline assessment and target definition

| Equation | Meaning | Code |
|---|---|---|
| 4-1 to 4-9 | Supply-chain and use-phase emissions per product and region, aggregated to portfolio | `accounting.baseline` |
| 4-10 to 4-14 | Base-year reduction measures and α | handled by the same α logic as Phase 4 when commitments start in the base year |
| 4-15, 4-16 | Sector emissions and shares | `accounting.hotspots` |
| 4-17 | Materiality threshold θ | `hotspot.materiality_threshold` in `case.yaml` |
| 4-18, 4-19 | Sensitivity screening with factor IF | `hotspot.sensitivity_factor` |
| 4-20 to 4-23 | Near-term absolute contraction: rate x (target year - reference year), applied to base-year emissions | `accounting.targets` |
| 4-24, 4-25 | Long-term target: 90 % reduction | `targets.long_term_reduction` |

Sectors listed under `pathways.static_sectors` stay at Type II even if they are hotspots. In the
automotive OEM this would be fuel, which decarbonises through the powertrain shift in the portfolio.

## Phase 2: portfolio projection and activity data

`portfolio.project_volumes` builds annual volumes in one of two modes:

- `shares`: region total x variant share x product split
- `explicit`: one row per scenario, region, year and product

Waypoints are interpolated linearly. `portfolio.activity_data` multiplies volumes with the per-unit
bill of materials and with the use-phase amount `intensity x lifetime_service x utility_factor`.
Production region equals sales region.

## Phase 3: sector pathways and measures

| Equation | Meaning | Code |
|---|---|---|
| 4-26 | Linear interpolation between pathway waypoints | `portfolio.interpolate_years` |
| regional modifier | Regional modifier: frac_r = max(0, 1 - (1 - frac) x k_r) | `factors.regional_fractions` |
| floor | Physical floor (e.g. fully recycled aluminium) | `floor_specific_ef` in `pathway_regions.csv` |
| Fig. 4.11 | Type III factor = Type II x fraction | `factors.type3` |
| Fig. 4.12 | Type IV gross factor = specific x utilisation | `factors.measure_factors` |
| contracts | Contracted quantities per measure, region and year | `factors.commitment_schedule` |

Pathways can be supplied as relative fractions. Absolute trajectories can be
converted to fractions by dividing by the base-year value.

## Phase 4: scenario construction

| Equation | Meaning | Code |
|---|---|---|
| 4-27 to 4-29 | α = contracted quantity / total sector demand, capped at 1 | `scenarios.alpha_table` |
| section 4.5.3 | Crossover check: measure inactive where Type IV ≥ lowest Type III of the sector | `measures.deactivate_on_crossover` |
| 4-30 | Effective factor = α x EF_IV + (1 - α) x EF_III | `scenarios.project` |
| 4-31 | OEM-attributable reduction = passive - active | `scenarios.totals` (`e_committed`) |

The engine treats every measure as a sector-level contract per region. Product-specific measures (eq. 4-28) can be modelled by entering
the contracted quantity that the product volumes imply.

## Phase 5: strategic evaluation

| Equation | Meaning | Code |
|---|---|---|
| 4-32 | Gap = scenario emissions - target | `evaluation.feasibility` |
| Fig. 4.17 | Category 1 passive meets target, 2 only active meets, 3 neither | `evaluation.feasibility` |
| 4-33 | Reduction = market effect + company effect, relative to frozen Type II factors | `evaluation.decomposition` |
| 4-34 | OEM attribution ratio ρ | `evaluation.decomposition` |
| 4-35 | Max. sector potential with best-in-class measure | `evaluation.prioritisation` (`dE_max`) |
| 4-36 | Contribution score CS within region | `evaluation.prioritisation` |
| 4-37 | Priority score PS = CS x L x R | `evaluation.prioritisation` |
| 4-38 | Target intensity per unit = target / total volume | `evaluation.intensity` |

`evaluation.decomposition` additionally reports the portfolio effect (base year minus frozen-factor
emissions in the target year).

## Extensions beyond the dissertation

| Extension | Purpose | Code |
|---|---|---|
| Shared input library | same factors, pathways and measures for a sector in every case | `data/`, `scripts/shared_inputs.py` |
| CNZS V2 targets (`linear_residual`) | SBTi Corporate Net-Zero Standard V2 next to V1 | `accounting.targets` |
| Relative and time-varying Type IV measures | factor ratios and supplier trajectories with a floor | `factors.measure_values` |
| Hotspot screening on active emissions | base years that already contain measures | `hotspot.basis` in `case.yaml` |
| Split of ρ into measures before and after the base year | early movers | case report scripts |
| Robust measure planning (LP) | minimum worst-case cost under a target; Pareto front of budget against worst-case emissions | `optimise.py`, `scripts/optimise_common.py` |
