# Project context for Claude Code

## What this is
`sipd` is an industry-agnostic Python implementation of the Sector-integrated Portfolio
Decarbonisation (SIPD) framework from Thomas Fugger's dissertation (TU Braunschweig, 2026).
Goal of the repo: show how the method transfers to industries beyond automotive, using only
public data. Owner: Thomas Fugger. Repo is private until he decides otherwise.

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
  `plots.py`, `cli.py`.
- `cases/_template/` runnable dummy case and file specification.
- `data/` shared input library for all cases: Type II (USEEIO factors and sector split, regional
  grid factors), Type III (pathways), Type IV (measure library), sector list, default elasticities.
  Read via `scripts/shared_inputs.py`. Rule: if a sector, region or commodity occurs in more than
  one case, its factor, pathway and measure definition come from here, so cases stay identical.
  Company data (sales, units, inventories, coverage, targets) stays in each case's build script.
- One folder per case, each with its own generated inputs, scripts and write-up:
  - case 1 pharma & diagnostics major: `cases/pharma_major/`, `scripts/pharma_major/`
    (`build_case.py`, `report_phase12.py`, `sensitivity_sbt.py`), `docs/cases/pharma_major.md`
  - case 2 consumer electronics major: `cases/electronics_major/`, `scripts/electronics_major/`
    (`build_case.py`, `report_phase12.py`), `docs/cases/electronics_major.md`
- Case CSVs are generated; do not edit them by hand, edit the build script or `data/` and rebuild
  every case that uses the changed input.

## Commands
```bash
pip install -e ".[dev]"
python scripts/pharma_major/build_case.py && python scripts/pharma_major/report_phase12.py
python scripts/electronics_major/build_case.py && python scripts/electronics_major/report_phase12.py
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

Case 2 consumer electronics (anonymised US device maker, fiscal 2025):
- Phases 1-2 built and written up; WAITING at the checkpoint for Thomas's answers (questions at the
  end of `docs/cases/electronics_major.md`). Phase 3 not started; case.yaml has no pathways yet.
- Type I = devices (units from market research, not disclosed); Type II = per-device footprints from
  the product environmental reports, split into 7 components and then coupled sectors (ASSUMPTION),
  calibrated per life-cycle stage. Use phase: kWh x shared grid factors.
- Key finding: product-report sum ≈ 19 Mt vs reported manufacturing ≈ 8.2 Mt (factor 0.42, not
  explained by public data). Use phase reconciles with the reported gross figure within 3 %.
- Base 15.3 Mt; hotspots: use-phase electricity 27 %, supplier electricity 18 %, air freight 13 %,
  chemicals 10 %, process gases 8 %, other upstream 7.5 %, heat 5 %, freight and aluminium via
  sensitivity. Company 2030 goal (-75 % vs 2015) = 9.5 Mt = -38 % vs 2025, much stricter than
  CNZS V2 (-18/-22.5 %). Frozen 2030: 14.6 / 16.5 / 18.2 Mt (Longevity / Reference / Premium).

## Next steps
1. Phase 3-5 write-up in `docs/cases/pharma_major.md`: pathway table with sources, measure table,
   feasibility matrix 2030, decomposition, priority matrix, product intensity.
2. Figures for phases 3-5 (new report script): pathway fractions, scenario fan with targets,
   decomposition bars, priority matrix, feasibility heatmap.
3. Sensitivities: SBT half delivery done; still open: all elasticities = 1.
4. Known weak spot: the split of each USEEIO factor into emitting sectors is an assumption.
   Upgrade path: MRIO structural path decomposition (e.g. EXIOBASE via pymrio).
5. Case 2 electronics: answer checkpoint questions, then Phase 3-5. New pathways (air freight,
   semiconductor & display process gases, aluminium) go into `data/type3/pathways.csv`; reuse the
   existing ones unchanged. New measures go into `data/type4/measures.csv`.
6. Then case 3 (aircraft manufacturer), same phase-by-phase approach with a checkpoint after phases 1-2.
7. README: update the case table when cases progress.
