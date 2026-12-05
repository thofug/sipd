# Case 2: Consumer electronics major (Phases 1 and 2)

**Status:** Phases 1 and 2 written up below. Checkpoint before Phase 3: the open questions are
listed at the end. Company inputs are rounded to two significant figures; numbers below are
banded or rounded on purpose.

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

**Calibration check.** This is the most important result of Phase 1:

| Life-cycle stage | Sum of product footprints x units | Reported inventory | Factor |
|---|---:|---:|---:|
| Manufacturing | ≈ 19 Mt | ≈ 8.2 Mt | 0.42 |
| Product use | ≈ 5.0 Mt | ≈ 4.1 Mt (≈ 4.9 Mt before clean-energy matching) | 0.81 |
| Transport | ≈ 1.2 Mt | ≈ 2.4 Mt | 2.0 |
| End of life | ≈ 0.13 Mt | ≈ 0.07 Mt | 0.55 |

- **Use phase reconciles.** The bottom-up estimate lands within 3 % of the reported gross figure.
  The company subtracts about 0.8 Mt for renewable electricity it buys to match customer
  charging. That is a company measure, not a lower grid factor.
- **Transport is twice the product-level value**, which is plausible: the product reports cover
  only finished goods to the customer, the inventory also covers component transport.
- **Manufacturing does not reconcile.** The product reports, summed over all devices sold, give
  more than twice the reported manufacturing figure. The company reports about 32 Mt for
  manufacturing before supplier clean energy and abatement, and about 24 Mt of reductions. The
  product reports show reductions of 40 to 50 % per device; the inventory implies about 75 %.
  Possible reasons: the inventory counts supplier clean energy that is not allocated to
  individual products, the product reports are fixed at launch, or the unit estimates are too
  high. Public data cannot settle this. The case follows case 1 and calibrates to the reported
  inventory, scaling all manufacturing factors by 0.42. This is open question 1 below.

![Scope 3 by life-cycle stage and by coupled sector](electronics_major/fig1_baseline.png)

### Hotspot analysis

Materiality threshold θ = 5 %, sensitivity factor 1.5, as in case 1.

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
| CNZS V2 overarching, net zero 2045 | linear to 10 % residual | ≈ 11.8 Mt | −22.5 % |
| CNZS V2 overarching, net zero 2050 | linear to 10 % residual | ≈ 12.5 Mt | −18 % |
| V1 cross-sector 1.5 °C, for reference | 4.2 %/a from 2020 | ≈ 8.9 Mt | −42 % |

The ordering is the reverse of case 1. In the pharma case the old base year flattered progress and
CNZS V2 made the target harder. Here the company's own goal on its 2015 base year is far stricter
than CNZS V2: it asks for −38 % in five years, against −18 to −22.5 % under V2. The early, deep
cuts since 2015 do not count under V2, whose base year resets to 2025.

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

Three portfolio scenarios, anchored on public market outlooks (mature smartphone market,
record premium share, foldable launch in 2026, services growing faster than hardware):

| Scenario | Smartphones p.a. 2025-30 / after | Computers p.a. | Smartphone mix 2035 (standard / pro / foldable) |
|---|---|---|---|
| Reference | +1.0 % / 0 to +0.5 % | +2.5 %, then +1 to +1.5 % | 40 / 50 / 10 |
| Premium upgrade | +2.5 % / +0.5 to +1 % | +4 %, then +1 to +2 % | 30 / 45 / 25 |
| Longevity (longer replacement cycles) | −1.5 % / −1 to 0 % | flat | 50 / 47 / 3 |

Corporate operations grow with net sales (constant prices), with the same elasticities as in case 1
(business travel 0.6, commuting and energy upstream 0.8, from `data/elasticity.csv`).

![Portfolio scenarios](electronics_major/fig3_portfolio.png)

### What the portfolio alone does to emissions

With every emission factor frozen at 2025 values, scope 3 in 2030 reaches about 14.6 Mt
(Longevity), 16.5 Mt (Reference) or 18.2 Mt (Premium upgrade).

![Frozen-factor emissions against targets](electronics_major/fig4_frozen_vs_targets.png)

The gap to the company's 2030 goal (9.5 Mt) is therefore 5 to 9 Mt, or 35 to 48 % of
frozen-factor emissions. Against CNZS V2 (net zero 2050) it is 2 to 6 Mt. The premium scenario
adds emissions twice over, as the obesity scenario did in case 1: more devices, and a shift to
devices with a higher footprint per unit (a foldable carries about 70 % more than a standard
smartphone). Longer product lives are the only scenario in which the portfolio alone reduces
emissions.

## Limitations at this stage

- **Manufacturing calibration** (factor 0.42) is large and unexplained; see question 1.
- **Unit volumes are estimates** from market research for calendar 2025, shifted to the fiscal
  year. The company does not publish them.
- **The component and sector split is an assumption**, as in case 1. It decides how much of
  production follows the grid pathway versus the chemicals, process-gas or aluminium pathways.
- **Per-device footprints are frozen at today's models.** New models have tended to carry lower
  footprints, which is partly a company measure (recycled materials, supplier renewables) and
  partly market. Phase 3 has to keep those apart. Rising memory and storage content per device
  would push the other way and is not modelled.
- **Regions are coarse.** "North America" includes Latin America; supply is lumped into Asia & RoW.

## Questions for the checkpoint

1. **Manufacturing base.** Keep the reported inventory (≈ 8 Mt, all manufacturing factors scaled
   by 0.42), switch to the product-report sum (≈ 19 Mt), or use the gross figure before supplier
   measures (≈ 32 Mt) and model the existing clean-energy and abatement programmes as Type IV
   with their 2025 coverage? The last option is the most faithful to SIPD, but puts most of the
   company effect into the base year and breaks the link to the reported numbers.
2. **Use phase.** Calibrate to the net figure (current choice), or model the gross use phase and
   treat clean-energy matching for customer charging (company plans full matching by 2030) as a
   Type IV measure? I lean towards the second option, because otherwise a company measure
   disappears into a lower base.
3. **Targets.** The company has no net-zero year; its long-term goal is −90 % by 2050. Use CNZS V2
   with net zero 2050 as the main V2 reference?
4. **Portfolio.** Are the three scenarios the right ones? An alternative is an "AI devices"
   scenario with more memory per device (a higher footprint per unit at the same volume).

## Next: Phase 3

Pathways for the three new sectors (air freight, semiconductor and display process gases,
aluminium) go into the shared library `data/type3/pathways.csv`, next to the pathways from case 1.
The existing electricity, chemicals, heat and other-upstream pathways are reused as they are.
Type IV: supplier renewable electricity (100 % for the company's production before 2030 is a
supplier requirement), process-gas abatement (≥ 90 % at display and semiconductor suppliers),
recycled aluminium, ocean instead of air freight, and clean-energy matching for product use.
