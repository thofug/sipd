# Case 2: Consumer electronics major

**Status:** Phases 1 to 5 done. The checkpoint answers after Phase 2 changed the base-year
convention; the Phase 1 and 2 sections below reflect them. Company inputs are rounded to two
significant figures; numbers below are banded or rounded on purpose.

The modelled company is a large US group that sells smartphones, personal computers, tablets and
wearables, plus services (net sales above USD 400 bn, about half of it smartphones and a quarter
services). It is anonymised. Company figures come from its public annual report and environmental
reports for fiscal year 2025. Unit volumes are not disclosed; they come from public market-research
estimates. All emission factors are public. Every other input is an assumption, listed in
`scripts/electronics_major/build_case.py` and marked there.

This is an independent illustration of the SIPD method. It is not an assessment of any company's
climate performance.

## Why electronics is a good transfer case, and where it is hard

The structure is close to the original automotive application:

- The company sells **physical products in large numbers** and publishes a carbon footprint per
  device, split into production, transport, use and end of life. Type I can be devices, not spend.
- **Production sits in a few coupled sectors**: the grids of chip, display and assembly plants in
  East Asia, process gases in semiconductor and display fabs, chemicals, aluminium.
- **The use phase matters** (about a quarter of the footprint) and depends on customer grids.

Two things are harder than in the pharma case:

- **No bill of materials by sector.** The product reports give production totals and the share of
  production electricity, not the split into components. The component and sector split is an
  assumption informed by public LCA studies.
- **The company has already cut deep.** Its inventory reports a footprint more than 60 % below
  2015, mostly through supplier clean electricity and process-gas abatement. The base year
  therefore already contains large company measures (see the calibration below).

## Phase 1: baseline, hotspots, targets

### Carbon accounting (Type I and Type II)

| Input | Approach | Source |
|---|---|---|
| Activity (Type I) | Devices per product: smartphones (standard, pro, foldable), computers, tablets, watches, earbuds | Unit estimates from market research, fiscal-year shifted, rounded |
| Production factors (Type II) | kg CO2e per device from the product reports, split into seven components and then into coupled sectors | Product environmental reports; split is an assumption |
| Transport | kg CO2e per device, 85 % air freight, 15 % sea and road | Product reports; mode split is an assumption |
| Use phase | Lifetime kWh per device (3 or 4 years) x regional grid factor | kWh derived from the reports; **grid factors from the shared library `data/`**, identical to case 1 |
| Corporate operations | Intensity per USD m net sales, calibrated | Company inventory |
| Calibration | Each life-cycle stage scaled to the reported inventory | `cases/electronics_major/_calibration.csv` |

Supply-chain activities sit in the supplier region (93 % Asia & RoW); the use phase sits in the
sales region (North America 43 %, Europe 21 %, Asia & RoW 36 %, from segment sales with India,
Middle East and Africa moved out of "Europe").

**Base-year convention (checkpoint decision 1 and 2).** Type II describes the footprint *before*
the company's two clean-electricity programmes: renewable electricity at suppliers and
clean-energy matching for customer charging. Both programmes are Type IV measures. Their 2025
coverage α is set so that 2025 active emissions reproduce the reported inventory exactly.

| Life-cycle stage | Type II (before programmes) | Reported 2025 = active 2025 | Programme in Type IV |
|---|---:|---:|---|
| Manufacturing | ≈ 32 Mt | ≈ 8.2 Mt | supplier clean electricity (α ≈ 0.95) |
| Product use | ≈ 4.9 Mt | ≈ 4.1 Mt | clean-energy matching (α ≈ 0.17) |
| Transport | ≈ 2.4 Mt | ≈ 2.4 Mt | none yet |
| End of life, corporate | ≈ 0.6 Mt | ≈ 0.6 Mt | none |
| **Total** | **≈ 40 Mt** | **≈ 15.3 Mt** | |

Why this convention: SIPD separates what the market does (Type III) from what the company does
(Type IV). Calibrating to the net inventory would hide 25 Mt of company action inside a lower
base and leave nothing to analyse. The price is that the base no longer equals the reported
number; the active 2025 value does.

**How the 32 Mt is built (ASSUMPTION, documented in the build script).**

1. The company reports manufacturing emissions of about 8.2 Mt and avoided emissions from supplier
   clean electricity of about 24 Mt. Gross manufacturing = 8.2 + 24 ≈ 32 Mt.
2. The product reports state the share of production emissions that is electricity. Weighted
   over devices sold, electricity is about a third of net production. The case applies this
   share to the 8.2 Mt: net electricity ≈ 2.7 Mt, everything else ≈ 5.5 Mt.
3. Gross electricity = 2.7 + 24 ≈ 27 Mt. With renewable electricity at 6 % of the grid factor
   (life-cycle emissions of wind and solar, the same floor as in case 1), the implied 2025
   coverage is α = 24 / (27 × 0.94) ≈ 0.95.
4. Other reported programmes (process-gas abatement, recycled and low-carbon materials, supplier
   efficiency) appear only as avoided emissions against counterfactuals. The case leaves them in
   Type II and models only their expansion from 2025 onwards.

**Calibration check.** The sum of product footprints times units does not match the inventory:

| Life-cycle stage | Sum of product footprints x units | Inventory basis | Factor |
|---|---:|---:|---:|
| Manufacturing, electricity (gross) | ≈ 6.5 Mt | ≈ 27 Mt | 4.1 |
| Manufacturing, other | ≈ 13 Mt | ≈ 5.5 Mt | 0.42 |
| Product use (gross) | ≈ 5.0 Mt | ≈ 4.9 Mt | 0.97 |
| Transport | ≈ 1.2 Mt | ≈ 2.4 Mt | 2.0 |
| End of life | ≈ 0.13 Mt | ≈ 0.07 Mt | 0.55 |

- **Use phase reconciles** within 3 %. The company subtracts about 0.8 Mt for renewable
  electricity it buys to match customer charging; that is now the Type IV measure.
- **Transport is twice the product-level value**, which is plausible: the product reports cover
  finished goods only, the inventory also covers component transport.
- **Manufacturing reconciles in total only.** Electricity is four times the product-level value
  after adding back supplier clean energy; everything else is less than half. Two readings, and
  public data cannot settle which is right:
  - The product reports already net out supplier clean electricity and process-gas abatement
    (they report 35 to 55 % renewable manufacturing electricity per product), while the
    inventory attributes about 95 % coverage. The inventory then counts clean electricity that
    the product reports do not allocate to products.
  - The product reports are fixed at launch and the unit estimates are too high.
  The second factor (0.42) is the case's largest unexplained assumption. It matters for Phase 3:
  it decides how much of production follows market pathways (chemicals, process gases, heat)
  and how much depends on the clean-electricity lever. The sensitivity in Phase 5 tests it.

![Base-year emissions 2025 by sector, reported basis; supply chain in blue and grey, use stage in yellow](electronics_major/fig1_baseline.png)

### Hotspot analysis

Materiality threshold θ = 5 %, sensitivity factor 1.5, as in case 1. The screen runs on 2025
active emissions (the reported basis, engine option `hotspot.basis: active`). On the gross
Type II base, supplier electricity would show up at two thirds of the footprint, although 95 % of
it is already covered by a company measure.

| Coupled sector | Share of scope 3 | Treatment in Phase 3 |
|---|---:|---|
| Use-phase electricity | 26.8 % | pathway (customer grids, shared with case 1) |
| Supplier electricity | 17.9 % | pathway (East Asian grids, shared with case 1) |
| Air freight | 13.4 % | new pathway (aviation fuels) |
| Chemical process & feedstock | 10.3 % | pathway (shared with case 1) |
| Semiconductor & display process gases | 7.9 % | new pathway (F-GHG abatement in the sector) |
| Other upstream (metals mining and refining, paper) | 7.5 % | pathway (shared with case 1) |
| Industrial heat & fuels | 5.0 % | pathway (shared with case 1) |
| Freight (sea, road, component transport) | 3.7 % | pathway, via sensitivity screening |
| Aluminium | 3.7 % | new pathway, via sensitivity screening |
| Business travel, energy upstream, commuting, end of life | 3.8 % together | simplified |

![Hotspot screening](electronics_major/fig2_hotspots.png)

Within manufacturing, the component split puts integrated circuits at 44 %, displays at 17 %,
enclosures at 11 % and boards at 9 %. By sector, a third of manufacturing is supplier electricity
and 15 % is process gases.

**Reading.** As in the pharma case, more than half of the footprint depends on electricity grids
the company does not own: its suppliers' in East Asia and its customers' worldwide. Unlike the
pharma case, the third block is air freight, a sector with one of the slowest public pathways.

### Target definition

| Target | Method | 2030 value | Change vs 2025 |
|---|---|---:|---:|
| Company goal, 2030 | −75 % vs 2015 (gross, all scopes) | ≈ 9.5 Mt | −38 % |
| Company long-term goal, 2050 | −90 % vs 2015 | ≈ 3.8 Mt (2050) | −75 % |
| **CNZS V2 overarching, net zero 2050 (main V2 reference)** | linear to 10 % residual | ≈ 12.5 Mt | −18 % |
| CNZS V2 overarching, net zero 2045 (comparison with case 1) | linear to 10 % residual | ≈ 11.8 Mt | −22.5 % |

All targets apply to active emissions on the reported basis. Choices (checkpoint decision 3):

- **Net zero 2050 as the main V2 reference.** The company states no net-zero year. Its long-term
  goal, −90 % by 2050, is the CNZS residual rule applied to 2050, so 2050 is the implied
  net-zero year. The 2045 variant stays in for comparison with case 1.
- **V2 base = reported 2025 inventory (≈ 15.3 Mt), not the 40 Mt Type II base.** A V2 target
  resets the base year to the latest inventory, and the inventory is market-based, i.e. after
  the clean-electricity programmes.
- **V1 cross-sector pathway dropped.** V2 replaces it; keeping both added a line without adding
  a finding.

The ordering is the reverse of case 1. In the pharma case the old base year flattered progress and
CNZS V2 made the target harder. Here the company's own goal on its 2015 base year is far stricter
than CNZS V2: it asks for −38 % in five years, against −18 to −22.5 % under V2. The early, deep
cuts since 2015 do not count under V2, whose base year resets to 2025.

![Target trajectories from the 2025 base year](electronics_major/fig3_targets.png)

## Phase 2: portfolio projection and activity data

Devices per year, 2025: about 240 million smartphones (half standard, half pro), 26 million
computers, 55 million tablets, 35 million watches, 80 million pairs of earbuds. Per-device
footprints from the product reports (rounded): standard smartphone 55 kg, pro 75 kg, foldable
95 kg, computer 170 kg, tablet 85 kg, watch 9 kg, earbuds 6 kg.

| Product | Share of base-year scope 3 |
|---|---:|
| Smartphones, pro | 33 % |
| Smartphones, standard | 24 % |
| Tablets | 19 % |
| Computers | 17 % |
| Corporate operations | 3 % |
| Earbuds and watches | 3 % |

Four portfolio scenarios, anchored on public market outlooks (mature smartphone market,
record premium share, foldable launch in 2026, services growing faster than hardware):

| Scenario | Smartphones p.a. 2025-30 / after | Computers p.a. | Smartphone mix 2035 (standard / pro / foldable) |
|---|---|---|---|
| Reference | +1.0 % / 0 to +0.5 % | +2.5 %, then +1 to +1.5 % | 40 / 50 / 10 |
| Premium upgrade | +2.5 % / +0.5 to +1 % | +4 %, then +1 to +2 % | 30 / 45 / 25 |
| Longevity (longer replacement cycles) | −1.5 % / −1 to 0 % | flat | 50 / 47 / 3 |
| AI devices (checkpoint decision 4) | as Reference | as Reference | 40 / 50 / 10 |

**AI devices** keeps the reference volumes and mix but adds memory and storage per device for
on-device AI models: smartphones and tablets +256 GB in 2030, rising to +768 GB from 2035;
computers +512 GB in 2030, rising to +1.5 TB. Each extra 100 GB carries about 3 kg CO2e of
production emissions (ASSUMPTION, from public LCA studies of memory chips), split like integrated
circuits. Memory production sits in the supplier region and follows the same pathways and
measures as other chips. The scenario isolates one question: what happens if the footprint per
device grows while the number of devices does not.

Corporate operations grow with net sales (constant prices), with the same elasticities as in case 1
(business travel 0.6, commuting and energy upstream 0.8, from `data/elasticity.csv`).

| Devices per year, million | 2025 | Reference 2030 / 2050 | Premium upgrade 2030 / 2050 | Longevity 2030 / 2050 |
|---|---:|---:|---:|---:|
| Smartphones, standard | 120 | 114 / 106 | 95 / 92 | 111 / 103 |
| Smartphones, pro | 120 | 126 / 133 | 136 / 138 | 107 / 97 |
| Smartphones, foldable | 0 | 13 / 27 | 41 / 77 | 4 / 6 |
| Computers | 26 | 29 / 37 | 32 / 42 | 26 / 26 |
| Tablets | 55 | 56 / 56 | 58 / 59 | 52 / 51 |
| Watches | 35 | 37 / 42 | 39 / 46 | 35 / 35 |
| Earbuds | 80 | 84 / 95 | 88 / 105 | 80 / 80 |

AI devices uses the Reference volumes.

### What the portfolio alone does to emissions

With every emission factor and the coverage of both programmes frozen at 2025 values, scope 3
in 2030 reaches about 14.6 Mt (Longevity), 16.5 Mt (Reference), 17.7 Mt (AI devices) or 18.2 Mt
(Premium upgrade).

| Frozen factors, Mt | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|---:|
| Longevity | 15.3 | 14.6 | 14.2 | 14.0 | 14.1 |
| Reference | 15.3 | 16.5 | 17.3 | 17.8 | 18.2 |
| AI devices | 15.3 | 17.7 | 19.8 | 21.6 | 22.1 |
| Premium upgrade | 15.3 | 18.2 | 19.7 | 20.3 | 21.4 |

The gap to the company's 2030 goal (9.5 Mt) is therefore 5 to 9 Mt, or 35 to 48 % of
frozen-factor emissions. Against CNZS V2 (net zero 2050) it is 2 to 6 Mt. The premium scenario
adds emissions twice over, as the obesity scenario did in case 1: more devices, and a shift to
devices with a higher footprint per unit (a foldable carries about 70 % more than a standard
smartphone). Longer product lives are the only scenario in which the portfolio alone reduces
emissions. AI devices adds almost as much as the premium scenario without selling a single extra
device: by 2050 it ends 4 Mt above Reference on frozen factors.

## Phase 3: pathways and company measures

### Type III: sector pathways

The case reuses the electricity, chemicals, heat, freight and other-upstream pathways of case 1
unchanged from `data/type3/pathways.csv`. Three sectors are new and now sit in the shared library
for later cases. All pathways are fractions of the 2025 emission factor, anchored on the IEA World
Energy Outlook 2025 scenarios (Net-Zero = NZE, Stated policies = STEPS, Current policies = CPS);
the translation into fractions is an author construction.

| Sector | Net-Zero 2030 / 2050 | Stated policies 2030 / 2050 | Current policies 2030 / 2050 | Anchor |
|---|---:|---:|---:|---|
| Supplier electricity (Asia & RoW) | shared with case 1 | shared | shared | IEA WEO 2025 grid intensity |
| Use-phase electricity | shared with case 1 | shared | shared | IEA WEO 2025 grid intensity |
| Air freight | 0.88 / 0.15 | 0.96 / 0.72 | 0.98 / 0.86 | efficiency plus sustainable aviation fuel shares (IEA NZE aviation, EU fuel mandates) |
| Semiconductor & display process gases | 0.60 / 0.10 | 0.85 / 0.45 | 0.95 / 0.78 | sector-wide abatement, F-gas phase-down rules |
| Aluminium | 0.72 / 0.12 | 0.93 / 0.64 | 0.97 / 0.83 | IEA NZE aluminium intensity, smelter power mix |

![Type III trajectories of the hotspot sectors by region and scenario](electronics_major/fig4_pathways.png)

Air freight is the slowest pathway in the library: under stated policies its factor falls by only
4 % until 2030. Process gases move fastest, because abatement technology exists and regulation
already pushes it.

### Type IV: company measures

Five measures, all defined in the shared library `data/type4/measures.csv`. Coverage α per year is
an ASSUMPTION based on the company's published programmes; the two clean-electricity programmes
start at their implied 2025 coverage.

| Measure | Sector | Factor after measure | α 2025 | α 2030 | α 2035+ | Basis |
|---|---|---:|---:|---:|---:|---|
| Supplier clean electricity | Supplier electricity | 6 % of grid | 0.95 | 1.0 (from 2029) | 1.0 | supplier requirement: 100 % renewable for the company's production by 2030 |
| Clean-energy matching of customer charging | Use-phase electricity | 6 % of grid | 0.17 | 1.0 | 1.0 | company plan: match all customer charging by 2030 |
| Process-gas abatement | Process gases | 10 % | 0 | 0.6 | 0.8 | supplier commitments to ≥ 90 % abatement |
| Low-carbon aluminium | Aluminium | 25 % | 0 | 0.5 | 0.8 | recycled and low-carbon primary aluminium |
| Air-to-ocean shift | Air freight | 5 % | 0 | 0.3 | 0.5 | finished goods moved by sea instead of air |

Chemicals, heat, other upstream and freight have no company measure. Their emissions follow the
market. Every measure switches off once the pathway is cleaner than the measure (crossover),
as in case 1.

![Measure assignment per sector and region; hatched: deactivated at crossover under Net-Zero pathways](electronics_major/fig5_measures.png)

Under Net-Zero pathways the two renewable-electricity measures switch off first: in Europe from
2035, elsewhere from 2040, when the grid reaches the life-cycle footprint of renewables.
Low-carbon aluminium follows in 2043 and process-gas abatement in 2045. Air-to-ocean shift never
reaches crossover, because air freight decarbonises slowly even under Net-Zero.

## Phase 4: scenarios

Twelve combinations: four portfolios times three pathway scenarios.

![Passive scenarios: sector pathways only, no company measures beyond Type II](electronics_major/fig6_passive_fan.png)

The passive fan starts from the 40 Mt Type II base, because it removes the clean-electricity
programmes too. In 2030 it spans 24 to 45 Mt (reference 37.5 Mt); in 2050, 3 to 44 Mt. Without
company measures no combination comes near any target in 2030.

![Active scenarios with all company measures](electronics_major/fig7_active_fan.png)

| Active 2030, Mt | Net-Zero | Stated policies | Current policies |
|---|---:|---:|---:|
| Longevity | 7.4 | 8.2 | 8.4 |
| Reference | 8.3 | 9.3 | 9.5 |
| AI devices | 9.1 | 10.1 | 10.4 |
| Premium upgrade | 9.2 | 10.3 | 10.5 |

The pathway scenario moves 2030 by only about 1 Mt; the portfolio moves it by 2 Mt. By 2050 it
reverses: active emissions range from 3 to 5 Mt under Net-Zero and from 7 to 12 Mt under current
policies. The near term is the company's to decide, the long term is the market's.

**AI devices** behaves differently from every other scenario. Under stated and current
policies, active emissions rise again after 2030, because extra memory per device grows faster
than the chip pathways fall and the clean-electricity measures are already at full coverage.
In 2050 the scenario ends about 2 Mt above Reference under stated policies.

![Company-attributable reduction (passive minus active), averaged over portfolio scenarios](electronics_major/fig8_oem_reduction.png)

The company effect starts at 25 Mt in 2025: the programmes already in place. Under stated
policies it peaks at 29 Mt in 2030 and falls to 16 Mt by 2050; under current policies it stays
near 30 Mt until 2040. Under Net-Zero it shrinks from the start and has almost vanished by 2040,
because the measures switch off at crossover. The pattern matches the automotive application:
the company's lever is largest where the market is slowest.

## Phase 5: evaluation

### Feasibility

| Target | Category 1 (passive below) | Category 2 (only active below) | Category 3 (active above) |
|---|---:|---:|---:|
| CNZS V2, net zero 2050 (2030) | 0 | 12 | 0 |
| CNZS V2, net zero 2045 (2030) | 0 | 12 | 0 |
| Company goal 2030 | 0 | 7 | 5 |
| Company goal 2050 | 1 | 0 | 11 |

- **CNZS V2 is met in every combination**, with 1.3 to 5 Mt to spare, but never by the market
  alone. Without company measures no scenario gets below the target.
- **The company's own 2030 goal is tight.** The reference portfolio meets it by 0.2 Mt under
  stated policies and misses it by a rounding error under current policies. The premium and AI
  scenarios miss it by 0.6 to 1.0 Mt unless the market follows the Net-Zero pathway.
- **The 2050 goal (≈ 3.8 Mt) needs Net-Zero pathways.** Only Longevity under Net-Zero passes;
  Reference under Net-Zero lands just above at 3.9 Mt. Under stated policies the reference
  portfolio stays at 8 Mt, twice the goal.

### Decomposition: who delivers the reduction

![Decomposition of 2030 emissions for all combinations; label in the dark segment: ρ](electronics_major/fig9_decomposition_2030.png)

Except in Longevity, the portfolio adds emissions (hatched segment beyond the 40 Mt base).
Reference portfolio, stated policies, 2030, starting from the 40 Mt Type II base:

| Effect | Mt |
|---|---:|
| Portfolio growth | +3.2 |
| Market (sector pathways) | −5.9 |
| Company: programmes in place in 2025, held at 2025 coverage | −22.4 |
| Company: additional measures 2025 to 2030 | −5.8 |
| Active 2030 | 9.3 |

The company attribution ratio ρ is 0.83 in 2030 (0.91 under current policies, 0.53 under
Net-Zero). It looks far higher than in case 1 (≈ 0.6), but four fifths of it is the programmes
that already exist in 2025. Counting only what the company adds after 2025, ρ is 0.17 (0.11 to
0.19 across pathway scenarios). By 2050 ρ falls to 0.37 under stated policies and to zero under
Net-Zero: the grid becomes as clean as the renewable contracts, and the measures switch off at
crossover.

### Which measure does the work

Additional reduction in 2030 per measure (coverage of one measure frozen at its 2025 value,
reference portfolio, stated policies):

| Measure | Mt in 2030 | Share of additional reduction |
|---|---:|---:|
| Clean-energy matching of customer charging | 3.3 | 58 % |
| Supplier clean electricity (95 % → 100 %) | 1.0 | 18 % |
| Air-to-ocean shift | 0.6 | 10 % |
| Process-gas abatement | 0.6 | 10 % |
| Low-carbon aluminium | 0.2 | 4 % |
| **Total** | **5.8** | |

### What is left in 2030

| Active emissions, Mt (reference portfolio, stated policies) | 2025 | 2030 | Company measure |
|---|---:|---:|---|
| Supplier electricity | 2.7 | 1.7 | yes |
| Chemical process & feedstock | 1.6 | 1.7 | no |
| Air freight | 2.0 | 1.5 | yes |
| Other upstream | 1.2 | 1.2 | no |
| Industrial heat & fuels | 0.8 | 0.8 | no |
| Freight | 0.6 | 0.6 | no |
| Process gases | 1.2 | 0.5 | yes |
| Aluminium | 0.6 | 0.4 | yes |
| Use-phase electricity | 4.1 | 0.3 | yes |
| Corporate operations and end of life | 0.6 | 0.7 | no |

Of the 9.3 Mt left in 2030, about 4.9 Mt (52 %) sit in sectors without any company measure:
chemicals 1.7 Mt, other upstream 1.2 Mt, heat 0.8 Mt, freight 0.6 Mt, corporate operations
and end of life 0.7 Mt. These sectors grow with the portfolio and fall only with their pathways. Supplier
electricity keeps 1.7 Mt even at full renewable coverage: that is the life-cycle footprint of
renewables (6 % of the grid factor) on a gross base of almost 30 Mt.

### Priority matrix

![Priority matrix](electronics_major/fig10_priority_matrix.png)

Supplier and use-phase electricity rank first on priority score, because they are large and the
company controls them. That ranking is technically right and practically misleading: both
measures reach full coverage by 2030, so the remaining potential is small. The next ranks, air
freight and process gases, are where additional effort still changes the result.

### Product intensity

![Emission intensity per device in 2030 as % of the same device in 2025, scenario range](electronics_major/fig11_intensity_2030.png)

The case has no per-device target, so the diagram shows each device's 2030 intensity relative
to the same device with 2025 factors and 2025 coverage. The dashed lines are the targets
expressed the same way: the company goal needs 62 %, CNZS V2 82 %. Every device clears CNZS V2
in every combination. Against the company goal, smartphones, computers and tablets clear it in
the reference combination (47 to 58 %), but the upper end of their range crosses it (up to 64 %).
Watches sit on it, earbuds above it (66 %). Wearables carry little electricity in the use phase,
so the matching measure helps them least.

### Sensitivities

| Variant (reference portfolio, stated policies) | Active 2030, Mt | Gap to company 2030 goal, Mt | Active 2050, Mt |
|---|---:|---:|---:|
| Base case | 9.3 | −0.2 | 8.0 |
| No credit for clean-energy matching of customer charging | 13.3 | +3.8 | 10.0 |
| All coverage frozen at 2025 | 15.0 | +5.5 | 11.5 |
| Electricity share of net production 20 % (base 33 %) | 10.2 | +0.7 | 8.7 |
| Electricity share of net production 50 % (base 33 %) | 8.2 | −1.3 | 7.2 |

Tables: `results/electronics_major/phase5_sensitivities.csv` and
`phase5_measure_contributions_2030.csv`.

## Insights

1. **The cheap reduction has been done.** About 22 Mt of the 40 Mt gross footprint is already
   covered by supplier clean electricity. The lever that built the company's track record is
   95 % used; it adds only 1 Mt more by 2030.
2. **The 2030 goal hangs on one contractual instrument.** Clean-energy matching of customer
   charging delivers almost 60 % of the additional reduction. Without it, the reference
   portfolio misses its own 2030 goal by 3.8 Mt and even misses CNZS V2 (13.3 Mt against
   12.5 Mt). Whether a standard accepts renewable purchases for electricity the company does not
   consume (customers charge on their own grid connection) is open. This is the single largest
   risk in the case, and it sits in accounting, not in physics.
3. **The residual is in the market's hands.** Half of the 2030 residual sits in chemicals, heat,
   other upstream and freight, where the company has no measure and the pathways are slow.
   After 2030 the company effect shrinks and the trajectory follows the pathway scenario: 3 to
   5 Mt under Net-Zero, 6 to 12 Mt otherwise. The 2050 goal is reachable only if the market
   decarbonises on a Net-Zero path or the company opens new levers in materials and chemicals.
4. **Portfolio beats pathway until 2030.** Longevity against Premium is a 2 Mt swing in 2030;
   Net-Zero against current policies is 1 Mt. Product strategy (lifetime, tier mix, memory per
   device) is a climate lever, and the AI-devices scenario shows that it can work against the
   targets without any change in units sold.
5. **ρ needs a split when the base year contains measures.** A headline ρ of 0.83 suggests a
   company that carries its own transition. The split shows that most of it was earned before
   the base year; the forward-looking share is 0.17, lower than in case 1. For companies with an
   early-mover record, SIPD should report both numbers.
6. **CNZS V2 is lenient for early movers.** Resetting the base year to 2025 turns a company that
   needs −38 % in five years under its own goal into one that needs −18 % under V2. Every
   scenario meets V2; only some meet the company goal. The comparison with case 1 runs the
   other way: there V2 made the target harder.

## Limitations

- **Manufacturing calibration.** The non-electricity factor of 0.42 is unexplained, and the
  electricity share decides how large the clean-electricity lever looks. The sensitivity moves
  2030 by −1.1 to +0.9 Mt and flips the company-goal verdict for the reference portfolio.
- **Implied coverage vs product reports.** The inventory implies 95 % renewable coverage of
  supplier electricity; the product reports state 35 to 55 % per product. The case follows the
  inventory. If the product reports are right, part of the 24 Mt is not attributable to the
  company's production, and the Type II base is too high.
- **Renewables at 6 % of the grid factor.** Market-based inventories often count contracted
  renewables at zero. With a zero factor the implied 2025 coverage would be 0.90 and the
  supplier-electricity residual would vanish at full coverage.
- **Unit volumes are estimates** from market research, shifted to the fiscal year.
- **The component and sector split is an assumption**, as in case 1.
- **Per-device footprints are frozen at today's models** apart from the AI-devices memory.
  Efficiency gains in new models are not credited, and their split into market and company
  share is not modelled.
- **Regions are coarse.** "North America" includes Latin America; supply is lumped into Asia & RoW.
