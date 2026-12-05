# Transferring SIPD to other industries

The dissertation names transferability as an open research direction (section 6.3): other industries
face the same pattern of supply-chain dominance and coupled-sector dependency, but need their own
hotspot analysis, pathway set and portfolio logic. This guide lists what carries over and what has to
be rebuilt.

## When the method fits

SIPD pays off where three conditions hold:

1. **Scope 3 dominates**, mainly purchased goods (Cat. 1) and/or use of sold products (Cat. 11).
2. **A few coupled sectors carry most of it**, and those sectors have published decarbonisation
   pathways (steel, aluminium, cement, electricity, batteries, basic chemicals, copper).
3. **The company plans a product portfolio** over 10 or more years and can contract low-carbon supply.

It fits poorly where emissions are spread thinly across many unrelated inputs, where land use and
agriculture dominate (no comparable sector pathways), or where the company has no product portfolio
to project (pure services).

## What transfers unchanged

- The five-phase structure and the four data types
- Hotspot screening with θ and the sensitivity factor
- Pathway fractions, regional modifiers, floors and scenario bundling
- α-blending, crossover deactivation and the passive/active split
- Feasibility categories, ρ, priority score and the bubble matrix
- SBTi absolute contraction targets (swap in sector-specific approaches where SBTi requires them)

## What has to be rebuilt per industry

| Element | Automotive | What to decide elsewhere |
|---|---|---|
| Product unit | vehicle | turbine, heat pump, tonne of packaging, building, aircraft |
| Variant dimension | powertrain (ICE, PHEV, BEV) | technology generation, product family, fuel type |
| Use phase | lifetime km x consumption, sold in region | lifetime operating hours, annual energy, often none (Cat. 11 small) |
| Hotspot sectors | aluminium, steel, battery, electricity | depends on bill of materials; run Phase 1 first |
| Pathways | IEA, IAI, WEF, literature | add cement, glass, copper, chemicals, hydrogen as needed |
| Measures | green steel, recycled aluminium, low-carbon cells, PPAs | e.g. low-clinker cement, recycled PET, green ammonia |
| Production vs. sales region | treated as equal | separate them where supply chain and use phase diverge (aviation, shipping) |

## Candidate industries

| Industry | Likely hotspot sectors | Use phase | Data availability |
|---|---|---|---|
| Wind turbines | steel, cement (foundations), glass and carbon fibre, copper | none | good: turbine-level LCAs are published |
| Heavy trucks and buses | steel, aluminium, battery, electricity, diesel | dominant | good: similar structure to cars |
| Heating and cooling equipment | steel, copper, aluminium, electricity, gas | dominant | medium |
| Construction and agricultural machinery | steel, cast iron, diesel | dominant | medium |
| Household appliances | steel, plastics, electricity | relevant | medium |
| Packaging | aluminium, plastics, paper, glass | none | good: per-tonne factors common |
| Buildings and real estate developers | cement, steel, glass, insulation | operational energy | good: EPD databases |
| Electronics | semiconductors, electricity, aluminium | relevant | weak: few semiconductor pathways |

## Suggested workflow for a new case

1. Copy `cases/_template` and describe products, variants and regions.
2. Enter the bill of materials and use-phase data (Type I) and baseline factors (Type II).
3. Run once with no pathways. Read `phase1_hotspots.csv`. Only the hotspot sectors need pathways.
4. Collect pathways for those sectors (Type III), classify them by ambition, technology, timeline and
   likelihood, and bundle them into consistent scenario sets.
5. Add measures and contract volumes (Type IV). Start with what the company has signed.
6. Set leverage and readiness per sector and region for the priority matrix.
7. Run, then check `phase5_feasibility_mt.csv` and `phase5_decomposition_mt.csv` first.

## Open extensions (from the dissertation outlook)

- Dynamic α that responds to contract renewals, prices and competition for low-carbon supply
- Consequential residual-mix effects when many buyers contract the same low-carbon volumes
- Marginal abatement costs per measure, to rank by cost as well as by potential
- Retrospective validation: compare realised sector intensities with the modelled corridors
