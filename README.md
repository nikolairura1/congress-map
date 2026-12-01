# Map of the United States Congress

A companion to the [Federal Judges Map](https://nikolairura1.github.io/fed-courts-map/). Focus: district geography, daily membership, House and Senate, party affiliation, portraits and biographical connections.

## Deployment
In Settings > Pages select GitHub Actions, then run Build and deploy atlas under Actions. The workflow downloads and prepares district boundaries before publishing. For local testing install geopandas, run `python scripts/build_data.py`, then `python -m http.server` and open localhost:8000.

## Data and limitations
Boundaries: Jeffrey B. Lewis, Brandon DeVine, Lincoln Pritcher and Kenneth C. Martis, Digital Boundary Definitions of U.S. Congressional Districts (https://cdmaps.polisci.ucla.edu/; MIT license in source repository). Membership: https://github.com/unitedstates/congress-legislators (CC0). Portraits: https://github.com/unitedstates/images; image rights vary. Official biographies: https://bioguide.congress.gov/.

Initial implementation is not yet end-to-end validated. District shapes are selected by Congress, not individual redistricting effective date. Senate currently uses House district outlines as a proxy; true historical state geometries, verified service end dates, vacancy distinctions, historical portrait coverage, and educational and professional enrichment are pending. The UI reports boundary match counts. No claim of exact daily historical accuracy is made.
