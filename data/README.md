# Shared input library

Inputs that do not depend on the modelled company. Every case reads them through
`scripts/shared_inputs.py`, so a sector, region or commodity that occurs in more than one case gets
identical numbers. Company data (sales, units, inventories, coverage shares, targets) stays in the
build script of each case.

| File | Type | Content | Source |
|---|---|---|---|
| `sectors.csv` | | coupled-sector codes and names | |
| `elasticity.csv` | I | activity elasticity per spend or scope 3 category | ASSUMPTION, see case 1 write-up |
| `type2/useeio_v13.csv` | II | supply-chain factors, kg CO2e per 2022 USD, purchaser price | US EPA Supply Chain GHG Emission Factors v1.3 (USEEIO), public domain |
| `type2/useeio_sector_split.csv` | II | share of each commodity factor per coupled sector | ASSUMPTION; upgrade path: MRIO structural path decomposition |
| `type2/grid_2025.csv` | II | regional grid average 2025, kg CO2e/kWh, rounded | rounded regional averages (EU, US/Canada, Asia-Pacific/LatAm mix) |
| `type3/pathways.csv` | III | fraction of the 2025 factor per sector, scenario, region (`*` = all) and year | anchored on IEA WEO 2025 (NZE, STEPS, CPS) and IEA Electricity 2026; translation into fractions is an author construction, documented in `scripts/pharma_major/build_case.py`. Rows added with case 2: air freight (IEA NZE aviation efficiency and sustainable fuel shares, EU aviation fuel mandates), semiconductor and display process gases (sector abatement, F-gas phase-down rules), aluminium (IEA NZE aluminium intensity) |
| `type4/measures.csv` | IV | measure definitions: factor ratio or absolute value, annual decline, floor; rows marked "Candidate" are not committed in any case and serve the optimisation | ASSUMPTION per measure |
| `type4/measure_costs.csv` | IV | cost per t CO2e of covered base-year emissions, maximum share, ramp per year (optimisation only) | ASSUMPTION; public price anchors in the source column |

After changing a file here, rebuild every case (`python scripts/<case>/build_case.py`) and rerun
the tests.
