# Project context for Claude Code

## What this is
`sipd` is an industry-agnostic Python implementation of the Sector-integrated Portfolio
Decarbonisation (SIPD) framework from Thomas Fugger's dissertation (TU Braunschweig, 2026).
Goal of the repo: show how the method transfers to industries beyond automotive, using only
public data. Owner: Thomas Fugger. The repo is public; it is the author's further development of the dissertation.
No licence (all rights reserved): do not add a licence file or licence headers.

## Hard rules
- **No dissertation data in this repo.** No tables, numbers, figures or case data from the
  dissertation (the automotive exemplary application). Citing the method and its equations is fine.
- **Cases are anonymised.** No company names in code, docs or file names. Company inputs are rounded
  to two significant figures; in docs, use bands ("sales above CHF 40 bn", "≈ 5 Mt").
- **Type II factors only from public sources** (e.g. US EPA USEEIO v1.3 supply-chain factors),
  derived and documented in the case build script. Every non-public input is marked `ASSUMPTION`.
- Writing style for docs: plain English, verb-driven sentences, no em dashes, no filler phrases.

## Layout
- `src/sipd/` engine: `case.py` (loading/validation), `portfolio.py` (Phase 2, incl. activity
  elasticity), `accounting.py` (Phase 1, hotspots, targets incl. SBTi CNZS V2 `linear_residual`),
  `factors.py` (Type II/III/IV; region-specific pathways; relative and time-varying measures),
  `scenarios.py` (Phase 4, per-activity alpha blending and crossover), `evaluation.py` (Phase 5),
  `figures.py` (all figures in the dissertation's chart types and colour scheme, Figs. 5.4-5.14;
  use only these for case figures; `pareto_lines` is the one extension, in Fig. 5.6 line style),
  `optimise.py` (extension: robust LP over coverage plans, scipy/HiGHS), `plots.py` (standard set for `sipd run`), `cli.py`.
- `cases/_template/` runnable dummy case and file specification.
- `data/` shared input library for all cases: Type II (USEEIO factors and sector split, regional
  grid factors), Type III (pathways), Type IV (measure library), sector list, default elasticities.
  Read via `scripts/shared_inputs.py`. Rule: if a sector, region or commodity occurs in more than
  one case, its factor, pathway and measure definition come from here, so cases stay identical.
  Company data (sales, units, inventories, coverage, targets) stays in each case's build script.
- One folder per case, each with its own generated inputs, scripts and write-up:
  - case 1 pharma & diagnostics major: `cases/pharma_major/`, `scripts/pharma_major/`
    (`build_case.py`, `report_phase12.py`, `sensitivity_sbt.py`, `optimise.py`), `docs/cases/pharma_major.md`
  - case 2 consumer electronics major: `cases/electronics_major/`, `scripts/electronics_major/`
    (`build_case.py`, `report_phase12.py`, `report_phase345.py`, `optimise.py`), `docs/cases/electronics_major.md`
- `scripts/optimise_common.py`: shared runner for the optimisation; each case's `optimise.py` is a config.
- Case CSVs are generated; do not edit them by hand, edit the build script or `data/` and rebuild
  every case that uses the changed input.

## Commands
```bash
pip install -e ".[dev]"
python scripts/pharma_major/build_case.py && python scripts/pharma_major/report_phase12.py
python scripts/electronics_major/build_case.py && python scripts/electronics_major/report_phase12.py
python scripts/electronics_major/report_phase345.py   # phases 3-5 figures, measure contributions, sensitivities
python scripts/electronics_major/optimise.py          # robust measure planning (extension), figures opt1-opt3
python scripts/pharma_major/optimise.py               # same model on case 1
sipd run cases/pharma_major
sipd run cases/electronics_major
pytest
```

## Status (5 Dec 2026)
Case 1 pharma:
- Phases 1-2 done and written up (baseline, hotspots, targets, portfolio, spend elasticity).
- Phases 3-5 implemented and running: public-anchored pathways (IEA WEO 2025 scenarios NZE/STEPS/CPS
  as "Net-Zero", "Stated policies", "Current policies"), Type IV measures incl. supplier SBT coverage
  as alpha (decided with Thomas), feasibility, decomposition, priority matrix.
- First results (reference portfolio, stated policies): 2030 active ≈ 4.4 Mt vs CNZS V2 target
  ≈ 4.0-4.2 Mt (category 3); OEM attribution ratio rho ≈ 0.6 in 2030, i.e. the supplier SBT
  programme carries most of the reduction. Under Net-Zero pathways rho ≈ 0.16.
- SBT delivery sensitivity done (`scripts/pharma_major/sensitivity_sbt.py`): if SBT suppliers deliver half
  their trajectory, 2030 active rises to ≈ 5.2 Mt (stated policies, ref. portfolio), gap to CNZS V2
  ≈ 1.2 Mt instead of ≈ 0.4 Mt, rho drops to ≈ 0.33. CNZS V2 2030: 1 cat1, 0 cat2, 8 cat3 (was 1/3/5).
  Halving the rate removes about two thirds of the company effect, because a measure only counts
  where it beats the pathway (crossover); under Net-Zero the SBT measures switch off entirely.
- Robust optimisation (same model as case 2, time-varying SBT ratios, 9 scenarios): published plan worst
  case 2030 = 5.0 Mt (Obesity / current policies), not robust for CNZS V2. Existing measures: floor 4.65 Mt.
  With library candidates (CEP-RE from case 2 + 4 candidates): CNZS V2 NZ2045 robust at 0.24 bn (2026-30),
  CEP-RE ≈ 0.5 is the largest addition; optimiser shifts SBT coverage to chemicals/heat/other upstream.
  Without SBT programme but with candidates: floor 4.0 Mt. Company 2045 (0.6 Mt) not robust: floor 2.7 Mt,
  Net-Zero only 2.0 Mt. Comparison table in docs/cases/pharma_major.md.

Case 2 consumer electronics (anonymised US device maker, fiscal 2025): Phases 1-5 done and written up.
- Checkpoint decisions (Thomas): Type II = gross footprint BEFORE the clean-electricity programmes
  (manufacturing ≈ 32 Mt = 8.2 net + 24 supplier clean energy; use phase gross 4.9 Mt; base ≈ 40 Mt).
  Supplier clean electricity (CEP-RE, α2025 ≈ 0.95) and use-phase matching (UCE-RE, α2025 ≈ 0.17)
  are Type IV; 2025 active = reported 15.3 Mt. CNZS V2 NZ 2050 is the main V2 reference (on the
  15.3 Mt base); V1 ACA dropped. Fourth portfolio scenario "AI devices" (more memory per device).
- Hotspots screened on 2025 active (`hotspot.basis: active` in case.yaml, engine option).
- Results (ref. portfolio, stated policies): 2030 active 9.3 Mt vs company goal 9.5 and CNZS V2 12.5.
  CNZS V2: all 12 combinations cat 2. Company 2030: 7 cat 2, 5 cat 3. Company 2050 (3.8 Mt): only
  with Net-Zero pathways. rho 2030 = 0.83, but only 0.17 from measures added after 2025.
  Use-phase matching delivers ≈ 58 % of the additional 2030 reduction; without it 13.3 Mt (misses
  company goal and CNZS V2). Half of the 2030 residual sits in sectors without company measures.
- Robust optimisation (extension, `src/sipd/optimise.py`, costs in `data/type4/measure_costs.csv`, all ASSUMPTION):
  LP over alpha per measure/region/year, lock-in, ramp, max share; worst case over 12 scenarios; validated
  against the engine. Published plan worst case 2030 = 10.5 Mt (not robust). Existing measures: floor 10.0 Mt,
  CNZS V2 robust at 2.9 bn (2026-30). With 4 candidate measures (chemicals, heat, freight, other upstream):
  company 2030 robust at 3.3 bn (+0.1 bn vs published plan). Without UCE-RE even CNZS V2 is not robust
  (floor 14.1 Mt). 2050 goal not robust (floor 10.0 Mt; Net-Zero pathways only 4.9 Mt).
- Open: the 0.42 non-electricity calibration factor and implied α 0.95 vs 35-55 % in product reports.

## Next steps
1. Phase 3-5 write-up in `docs/cases/pharma_major.md`: pathway table with sources, measure table,
   feasibility matrix 2030, decomposition, priority matrix, product intensity.
2. Figures for phases 3-5 (new report script, built with `sipd.figures` like case 2): pathway fractions, scenario fan with targets,
   decomposition bars, priority matrix, feasibility heatmap.
3. Sensitivities: SBT half delivery done; still open: all elasticities = 1.
4. Known weak spot: the split of each USEEIO factor into emitting sectors is an assumption.
   Upgrade path: MRIO structural path decomposition (e.g. EXIOBASE via pymrio).
5. Case 2 electronics: review the Phase 3-5 write-up and the optimisation section with Thomas; optimisation
   next: multi-year milestones or cumulative budget, discounting, two-stage (adaptive) variant; possible additions: a measure for
   chemicals, sensitivity on renewables at zero factor.
6. Then case 3 (aircraft manufacturer), same phase-by-phase approach with a checkpoint after phases 1-2.
7. README: update the case table when cases progress.
