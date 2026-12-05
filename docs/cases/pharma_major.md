# Case 1: Pharma & diagnostics major (Phases 1 and 2)

**Status:** Phases 1 and 2 written up below. Phases 3 to 5 are implemented in the case files
(`pathways.csv`, `measures.csv`, `commitments.csv`) and run, but not yet written up here.
Company inputs are rounded to two significant figures; numbers below are banded on purpose.

The modelled company is a large European group with a pharmaceuticals division (sales above
CHF 40 bn, mostly biologics) and an in-vitro diagnostics division (sales above CHF 10 bn). It is anonymised. All
company figures come from its public disclosures for 2025. All emission factors are public. Every
other input is an assumption, listed in `scripts/pharma_major/build_case.py` and marked there.

This is an independent illustration of the SIPD method. It is not an assessment of any company's
climate performance.

## Why pharma is a hard transfer case

SIPD was built for manufacturers whose footprint sits in a few material sectors (steel, aluminium,
batteries) and in the use phase. A pharma and diagnostics group looks different:

- Scope 3 is 96 % of the footprint, and three quarters of scope 3 is purchased goods and services.
- A large part of that is **services**: R&D and clinical research, IT, marketing, consulting.
- There is **no published bill of materials**, and the company itself reports category 1 with a
  hybrid of supplier data and input-output factors.
- The use phase exists only for diagnostic instruments (3.6 % of scope 3).

So the coupled sectors are not materials. They are the **energy systems of the suppliers**: the grid
that powers a contract manufacturer, the gas boiler that makes steam for solvent recovery, the
chemical plant that makes the reagents. The case makes that link explicit.

## Phase 1: baseline, hotspots, targets

### Carbon accounting (Type I and Type II)

| Input | Approach | Source |
|---|---|---|
| Activity (Type I) | Procurement spend per CHF of sales, by product and spend category | Company spend disclosure (total, region, category), division split, sales by product |
| Baseline factors (Type II) | USEEIO v1.3 supply-chain factors, kg CO2e per USD, 26 commodities | US EPA (2024), public domain |
| Coupled sector split | Each commodity factor split into electricity, heat, chemical process, freight, steel & cement, other | Assumption per commodity, see build script |
| Minor categories | Intensity per CHF m sales, calibrated to the reported category | Company inventory |
| Use phase | Annual electricity of the installed instrument base x regional grid factor | Company method; grid factors rounded |

**Calibration check.** Mapping the disclosed spend structure to USEEIO factors reproduces the
reported category 1 within about 1 % before any fitting. The calibration factor is about 1.0 for
category 1 and 0.83 for category 2. A public, spend-based reconstruction gets the order of magnitude right, which
is the precondition for the rest of the case.

![Base-year emissions 2025 by coupled sector; supply chain in blue and grey, use stage in yellow](pharma_major/fig1_baseline.png)

### Hotspot analysis

Materiality threshold θ = 5 %, sensitivity factor 1.5 (same defaults as the original framework).

| Coupled sector | Share of scope 3 | Treatment in Phase 3 |
|---|---:|---|
| Supplier electricity | 31.7 % | pathway (regional grids) |
| Industrial heat & fuels | 21.1 % | pathway (industrial heat electrification, fuel switch) |
| Chemical process & feedstock | 12.4 % | pathway (chemical sector) |
| Other upstream | 9.7 % | no specific pathway; economy-wide or constant |
| Freight | 8.9 % | pathway (freight transport) |
| Waste treatment | 4.0 % | pathway, via sensitivity screening |
| Use-phase electricity | 3.6 % | pathway (customer grids), via sensitivity screening |
| Steel & cement | 3.6 % | pathway, via sensitivity screening |
| Aviation, own-energy upstream, commuting, investments | 4.8 % together | simplified |

![Hotspot screening](pharma_major/fig2_hotspots.png)

**Reading.** Half of the footprint depends on how fast suppliers' electricity and heat decarbonise.
That is a market variable the company does not control but can influence through supplier
engagement. This is exactly the dependency SIPD is designed to expose.

### Target definition

Two rule sets apply, and they produce different targets.

**Validated targets under SBTi V1 (2022 base year).** Long-term: scope 1 to 3 minus 90 % by 2045.
Near-term (2029): absolute targets only for categories 3, 5, 6 (4 % of scope 3) and 11, 12 (7 %).
Categories 1, 2 and 4, **87 % of scope 3**, are covered by a supplier engagement target (70 % of
supplier emissions with science-based targets by 2029; about half reached in 2025). There is no absolute
near-term target on the bulk of the footprint.

**CNZS V2.0** (published June 2026, usable from February 2027). The base year becomes the latest
year (2025), targets run five years, categories under 5 % may be excluded. The overarching scope 3
option requires a linear path to at most 10 % residual by the net-zero year:

| Target | Method | 2030 value | Change vs 2025 |
|---|---|---:|---:|
| V2 overarching, net zero 2045 | linear to 10 % residual | ≈ 4.0 Mt | −22.5 % |
| V2 overarching, net zero 2050 | linear to 10 % residual | ≈ 4.2 Mt | −18.0 % |
| Company long-term, 2045 | −90 % vs 2022 | ≈ 0.6 Mt (2045) | ≈ −88 % |
| V1 cross-sector 1.5 °C, for reference | 4.2 %/a from 2020 | ≈ 3.0 Mt | −42 % |

Two observations for the evaluation in Phase 5:

1. **The 2022 base year flatters progress.** Scope 3 fell by almost a fifth from 2022 to 2025. The company
   attributes recent declines to shifts in spend profile and lower capital spend; 2022 most likely
   also still carried pandemic-era diagnostics volumes (our inference). Under V2 the base year resets
   to 2025, and that headroom disappears.
2. **The supplier engagement target is an α in disguise.** The share of supplier emissions covered
   by science-based targets is exactly the coverage share α in SIPD. Phase 4 can therefore test
   whether 70 % coverage actually delivers the absolute reduction the long-term target needs.

![Target trajectories from the 2025 base year](pharma_major/fig3_targets.png)

## Phase 2: portfolio projection and activity data

Products are modelled as sales in CHF m at constant 2025 prices:

| Product | 2025 sales | Supply-chain spend intensity |
|---|---:|---|
| Biologics | ≈ 88 % of pharma sales | 0.9 x pharma average |
| Small molecules | ≈ 12 % of pharma sales | 1.6 x (outsourced API synthesis) |
| Peptides & oligonucleotides | 0 | 2.5 x (very high material use per kg API) |
| Diagnostics | > CHF 10 bn | division average (instruments, reagents, plastics) |
| Installed instrument base | proxy for use phase | annual kWh per CHF m diagnostics sales |

Supply-chain activities are allocated to the region where spend occurs (Europe 58 %, North America
34 %, Asia & RoW 9 %); the use phase to the region where instruments are installed.

### Spend elasticity

Spend does not grow one-to-one with sales. Direct, volume-driven purchases (API, media,
consumables, contract manufacturing) scale with output. Overhead categories (general and
administrative services, IT, marketing) grow more slowly as the company gets larger: the same
finance system or advertising agency serves more revenue. The case therefore lets each activity
grow with (sales ratio)^ε instead of linearly:

| Spend category | ε | Reasoning |
|---|---:|---|
| Supply chain, freight, waste | 1.0 | volume-driven |
| R&D | 0.9 | grows with the pipeline, partly platform costs |
| Engineering & facilities (capex) | 0.8 | capacity additions are lumpy, sites are shared |
| Marketing & sales, IT | 0.7 | partly fixed per market and per system |
| G&A, business travel | 0.6 | largely fixed overhead |

Weighted over the spend mix this gives an overall elasticity of about 0.85. Two caveats: the
company's own spend-to-sales ratio did not fall in recent years, so the data do not prove
economies of scale; and the elasticities are assumptions. Setting all ε to 1 raises
frozen-factor emissions in 2030 by about 2 % in the reference scenario.

Three portfolio scenarios, anchored on company guidance (pharma growth through 2030 with launches
offsetting generic erosion, diagnostics mid-to-high single-digit growth ambition, an obesity
pipeline of injectable peptides and an oral small molecule):

| Scenario | Pharma growth p.a. 2025-30 / 2030-35 / after | Diagnostics | Modality shift by 2035 |
|---|---|---|---|
| Reference | 4.0 % / 2.5 % / 1.5-2 % | 5 % then 3-4 % | small molecules 18 %, peptides 5 % |
| Obesity breakthrough | 6.0 % / 4.0 % / 1.5-2 % | as reference | small molecules 20 %, peptides 15 % |
| Erosion | 1 % / 0 % / 0-1 % | 2 % | small molecules 14 %, peptides 2 % |

| Sales, CHF bn (2025 prices) | 2025 | Reference 2030 / 2050 | Obesity breakthrough 2030 / 2050 | Erosion 2030 / 2050 |
|---|---:|---:|---:|---:|
| Biologics | 42 | 49 / 64 | 51 / 64 | 43 / 47 |
| Small molecules | 5.8 | 8.2 / 15 | 9.6 / 20 | 6.6 / 7.8 |
| Peptides & oligonucleotides | 0 | 1.2 / 5.9 | 3.2 / 16 | 0.5 / 1.1 |
| Diagnostics | 14 | 18 / 34 | 18 / 34 | 16 / 23 |

### What the portfolio alone does to emissions

With every emission factor frozen at 2025 values, scope 3 in 2030 reaches about 5.6 Mt (Erosion),
6.5 Mt (Reference) or 7.1 Mt (Obesity breakthrough). The V2 target for 2030 is 4.0 to 4.2 Mt.

| Frozen factors, Mt | 2025 | 2030 | 2035 | 2045 | 2050 |
|---|---:|---:|---:|---:|---:|
| Erosion | 5.2 | 5.6 | 5.9 | 6.5 | 6.9 |
| Reference | 5.2 | 6.5 | 7.8 | 9.8 | 10.7 |
| Obesity breakthrough | 5.2 | 7.1 | 9.8 | 12.0 | 13.2 |

The gap that sector pathways and supplier measures must close by 2030 is therefore 1.4 to 3.2 Mt,
or 24 to 44 % of frozen-factor emissions. Growth, not the base year, is the main problem.
The obesity scenario adds emissions twice over: more sales, and a shift to modalities with far
higher material and solvent use per unit of revenue.

## Limitations at this stage

- **Spend is not physical activity.** Constant spend per CHF of sales ignores scale effects and price
  changes. Price erosion (e.g. negotiated drug prices) would raise physical volume per CHF and
  therefore emissions per CHF.
- **USEEIO is a US model.** Supplier emissions in Europe and Asia differ. The regional split in
  Phase 3 corrects this for electricity, not for the full economic structure.
- **The coupled-sector split is an assumption**, not a structural path analysis. It drives which
  pathways matter most. Replacing it with a multi-regional input-output decomposition is the most
  valuable upgrade.
- **Modality intensities** (1.6x, 2.5x) are informed by the higher material use of synthetic
  routes, not measured.

## Next: Phase 3

Pathways for supplier and customer electricity (regional), industrial heat, chemicals, freight,
steel and cement, and waste; bundling into three consistent scenario sets; Type IV measures
(supplier renewable electricity, green steam at contract manufacturers, solvent recovery, low-carbon
logistics, instrument efficiency) with the supplier-SBT coverage as α.
