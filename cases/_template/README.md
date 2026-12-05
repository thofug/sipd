# Case file specification

**All numbers in this folder are invented.** They show the format and keep the template runnable.

A case is one folder with `case.yaml` and the CSV files below. Labels (products, variants,
activities, sectors, regions, scenarios) are free text but must match across files.

## Required

| File | Columns | Notes |
|---|---|---|
| `case.yaml` | see the commented example | regions, years, scenarios, thresholds, targets |
| `activities.csv` | activity, sector, unit, stage | stage is `supply` (Cat. 1) or `use` (Cat. 11) |
| `bom.csv` | product, activity, amount | net amount per unit of product, before yield losses |
| `type2_factors.csv` | activity, region, specific_ef, utilisation_factor | region `*` applies to all regions; gross factor = specific x utilisation |

## Portfolio (one of two modes)

`portfolio.mode: shares`

| File | Columns |
|---|---|
| `products.csv` | product, variant |
| `region_volumes.csv` | region, year, volume |
| `variant_shares.csv` | portfolio_scenario, region, variant, year, share |
| `product_split.csv` | variant, product, region, share |

`portfolio.mode: explicit`

| File | Columns |
|---|---|
| `volumes.csv` | portfolio_scenario, region, year, product, volume |

Years are waypoints and get interpolated linearly to annual values.

## Optional

| File | Columns | Notes |
|---|---|---|
| `use_phase.csv` | product, activity, intensity, lifetime_service, utility_factor | amount = intensity x lifetime_service x utility_factor |
| `pathways.csv` | sector, pathway_scenario, year, fraction | fraction of the base-year factor, 1.0 in the base year |
| `pathway_regions.csv` | sector, region, modifier, floor_specific_ef | modifier > 1 means faster than global |
| `measures.csv` | measure, sector, region, technology, specific_ef | Type IV catalogue |
| `commitments.csv` | measure, region, year_start, year_end, quantity | contracted quantity per year, in the activity unit |
| `priority_inputs.csv` | sector, region, leverage, readiness | 0 to 1, expert judgement |

Utilisation factors for measures are set per sector in `case.yaml` under `measure_utilisation`.
