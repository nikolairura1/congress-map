# The Republic — design baseline (v0.01)

## Product
A single-player, offline-capable, character-driven political grand strategy game. Texas is the first playable jurisdiction; the national world is initially abstract. Historical bookmarks initialize the world; afterwards outcomes are emergent, not scripted. First proposed bookmark: 1902-11-05, with sitting and incoming officials separate. No fixed D&D skill scores.

## Core mechanics
- Daily UTC game calendar; pause and five speeds; meaningful events can pause time.
- Permanent modern Texas VTD geometry, historical county crosswalk by overlap, historical population allocated using historical settlement patterns where possible. Independent district assignments per chamber. Never mutate source geography. Population growth and migration affect district populations, not boundaries automatically.
- Districtr-style map painting, plan drafts, undo/redo, adjacency, population summaries; enactment through applicable institutional procedures. AI plan objectives depend on party rules, incumbents, legal constraints and political costs. Keep editor separate from enactment.
- Characters: education, profession, employment/office history, affiliations, issue positions, reputation and obligations. Task competence and request acceptance derive from these facts. Distinguish affinity, respect, trust and self-interest; diminishing returns.
- Parties are independent institutions with offices, conventions, platforms, nomination rules, discipline, eligibility for simultaneous public office and redistricting philosophy. Rules constrain actions and influence AI rather than guarantee obedience.
- Public laws and chamber rules change available actions, electorate, procedure and authority; jurisdiction and effective dates are explicit. Federal constitutional amendments cannot be enacted by Texas alone.
- Personal staff persist across office changes; official posts unlock with authority. Independently elected officials can refuse. Tasks have target, duration, costs, outcomes and experience.
- Interest groups have resources and policy preferences; support creates expectations and commitments, with lawful finance constraints and potential sanctions for broken promises.
- Frequent conditional branching events, imperfect adviser assessments and persistent consequences. Historical situations (e.g. WWI) generate role-specific events; political developments need not occur on their historical dates.
- On retirement or death, play an eligible member of the organization. Offices do not transfer automatically; staff, networks and resources transfer only when appropriate.
- Seeded utility-based AI, inspectable factor breakdowns, headless simulation tests; no runtime LLM requirement.

## Engineering
Immutable source snapshots -> normalized scenario -> mutable world -> UI. Stable IDs, schema-versioned saves, explicit calendar transitions, sparse relationships, separate content definitions. Browser-first; static deployment. Avoid repeated scraping.

## First vertical slice
Load Texas bookmark, choose character, advance clock, inspect legislators and parties, ask for a committee appointment, assign staff, receive a political event, save/reload. Then implement elections and lawful district-plan enactment. Prototype fixtures must be clearly labeled; do not present generated data as history.

## Source audit / gaps
Congress-map README identifies congressional geometry from Lewis et al. (MIT per upstream), membership from unitedstates/congress-legislators (CC0), portraits with varying rights, and Bioguide. Verify exact files, schemas and upstream terms before import.
- https://github.com/nikolairura1/congress-map
- https://github.com/districtr/districtr and https://github.com/districtr/districtr-v2 (audit licenses and architecture before copying code)
- https://data.capitol.texas.gov/dataset/vtds
- https://publications.newberry.org/ahcb/
- https://www.nhgis.org/
- https://www.tsl.texas.gov/ref/historicalelections
- https://lrl.texas.gov/
Historical Texas rosters, 1902 election results, county demographics and legal rules are not yet imported.

## Acceptance tests
Clock advances deterministically; saved state reloads identically; request scores explain their sources; office eligibility is enforced; official duties and personal staff remain distinct; event effects persist. District plans must conserve population and assign every unit exactly once per layer. Historical data and procedural fixtures must remain distinguishable.
