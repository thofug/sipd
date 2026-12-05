# sipd: Sector-integrated Portfolio Decarbonisation

Most of a manufacturer's footprint sits in Scope 3, and most of that comes from a few coupled
sectors such as steel, aluminium, batteries and electricity. Those sectors decarbonise on their
own schedule. A company that only looks at its own reduction curve cannot tell whether it is on
track because its measures work, or because the grid and the steel mills are getting cleaner anyway.

`sipd` makes that difference explicit. It projects product-portfolio emissions under combinations of
portfolio scenarios and sector pathway scenarios, then separates three effects:

- **portfolio**: what the company changes in its product mix and volumes
- **market**: what the coupled sectors deliver without the company doing anything (Type III pathways)
- **company**: what contracted low-carbon sourcing adds on top (Type IV measures, weighted by coverage α)

It then checks the results against SBTi-style targets, classifies every scenario combination by
feasibility, and ranks sourcing measures by reduction potential, procurement leverage and
technology readiness.

The method comes from my dissertation (Fugger, 2026), where I developed it for automotive OEMs.
This repository is my further development of that work. It turns the method into an
industry-agnostic Python engine, tests how far it transfers to other industries using only public
data, and extends it where the transfer cases showed gaps:

- a shared input library, so the same sector, region or commodity gets the same factors, pathways
  and measures in every case
- SBTi Corporate Net-Zero Standard V2 targets next to the V1 approach
- time-varying and relative Type IV measures, e.g. suppliers on a science-based trajectory
- hotspot screening on active instead of frozen base-year emissions, for companies whose base year
  already contains measures
- a split of the attribution ratio ρ into measures in place before and after the base year
- robust measure planning: a linear programme that chooses coverage plans across all scenario
  combinations (minimum cost under a target, and a Pareto front of budget against worst-case
  emissions)

The extensions are mine and not part of the dissertation. Where the code follows the dissertation,
[docs/method.md](docs/method.md) maps each equation to the code.

## Quickstart

```bash
pip install -e ".[dev]"
sipd run cases/pharma_major                  # writes CSVs and figures to results/pharma_major
pytest
```

From Python:

```python
import sipd

res = sipd.run("cases/pharma_major")
res.feasibility          # gap and category per scenario combination and target
res.decomposition        # portfolio, market and company effect, OEM attribution ratio rho
res.priority             # sector-region ranking with CS, L, R, PS
```

## How it works

Five phases, four data types. Each phase maps to one module.

| Phase | What it does | Module |
|---|---|---|
| 1 Baseline and targets | Bottom-up base year, hotspot screening (θ, sensitivity factor), SBTi absolute contraction targets | `accounting.py` |
| 2 Portfolio projection | Volumes per scenario, region, year and product; activity data per product | `portfolio.py` |
| 3 Sector pathways | Type III factors from pathway fractions, regional modifiers and physical floors; Type IV measure catalogue and contract schedule | `factors.py` |
| 4 Scenario construction | Passive (Type III) and active (α-blended Type III/IV) emissions for every combination | `scenarios.py` |
| 5 Decision support | Target gaps and feasibility categories, attribution ratio ρ, priority scores, product intensity vs. threshold | `evaluation.py` |

| Type | Content | Typical source |
|---|---|---|
| I | Activity data: volumes, bill of materials, use-phase consumption | Product and portfolio planning |
| II | Baseline emission factors | LCA databases |
| III | Sector pathway emission factors | IEA, IAI, worldsteel, IAMs, own construction |
| IV | Reduction measure emission factors and contracted quantities | Procurement contracts, EPDs, PPAs |

The equation-by-equation mapping is in [docs/method.md](docs/method.md).

## Transfer cases

Each case is an anonymised large company in a different industry, rebuilt from public disclosures
and public emission factors. Company figures are used only as published; everything else is a
documented assumption.

| Case | Industry | Status | Write-up |
|---|---|---|---|
| `pharma_major` | Pharmaceuticals and diagnostics | Phases 1-2 written up, 3-5 running, robust measure optimisation | [docs/cases/pharma_major.md](docs/cases/pharma_major.md) |
| `electronics_major` | Consumer electronics (devices and services) | Phases 1-5 done and written up, plus robust measure optimisation | [docs/cases/electronics_major.md](docs/cases/electronics_major.md) |
| aviation | Aircraft manufacturing | planned | |

Inputs that are not company-specific (emission factors, grid factors, sector pathways, measure
definitions) live once in `data/` and are shared by all cases, so the same sector gets the same
numbers in every case.

The cases are illustrations of the method, not assessments of any company's climate performance.

## Using it for another industry

Copy `cases/_template`, replace the CSVs, run. The template is a small heating-equipment maker with
invented numbers, so you can see every file in a working state. Nothing in the engine refers to
vehicles: products, variants, activities, sectors and regions are free labels.

What to rethink per industry is in [docs/transfer_guide.md](docs/transfer_guide.md).

## Repository layout

```
src/sipd/                 engine
data/                     shared inputs: Type II factors, Type III pathways, Type IV measures
cases/pharma_major        transfer case 1 (generated inputs)
cases/electronics_major   transfer case 2 (generated inputs)
cases/_template           runnable template with dummy data
scripts/<case>/           case builder and report scripts, one folder per case
scripts/shared_inputs.py  reader for data/
tests/                    engine tests
docs/                     method, transfer guide, validation
```

## Citation

If you refer to the method or this repository, please cite the dissertation:

> Fugger, T. (2026). *Sector-integrated Portfolio Decarbonisation for Automotive OEMs*.
> Dissertation, Technische Universität Braunschweig. Vulkan Verlag, Essen. ISBN 978-3-8027-8423-1.

and, for the extensions and transfer cases, this repository:

> Fugger, T. (2026). *sipd: Sector-integrated Portfolio Decarbonisation, an industry-agnostic
> further development* (version 0.1.0). Software and case studies.

## Licence

No licence. © 2026 Thomas Fugger, all rights reserved. You may read the code and documentation
here, but you may not copy, modify, distribute or use them without my written permission. Please
get in touch if you want to use the work.

Case data are derived from public sources named in the build scripts; those sources keep their own
terms.
