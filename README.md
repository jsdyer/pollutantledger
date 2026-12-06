# Pollutant Ledger

Search NPRI facilities by community, company or substance, then inspect reported releases to air, water and land over time. [Open Pollutant Ledger](https://coolcode.ca/pollutantledger/) · [Saved results](https://coolcode.ca/pollutantledger/results/)

<!-- coolcode:guide -->
Open Familiar facilities for five-year histories at Toronto Pearson, Coca-Cola in Richmond or Tufts Cove. Follow any chart to the exact reporting ID and map the same release elsewhere. Try sulphur dioxide in air or ammonia in water on the annual map. Select a numbered group to zoom or browse its facilities. Choose one release category to rank comparable amounts. Open a facility’s history for its source quantities. The map uses the latest available location even for older reports. A missing report cannot establish zero releases.
<!-- /coolcode:guide -->

Open the [annual map](https://coolcode.ca/pollutantledger/map/). Try sulphur dioxide in air or ammonia in water, zoom into a group and open one facility’s history. Numbered circles count nearby reporting IDs. Choose one release category to rank quantities in the same unit. The main search maps matching facilities across all years. Amounts are facility-reported releases. Components are added only for the same facility, year, substance, medium and unit. All-media amounts below one tonne have their own source category. A missing report provides no zero reading. Facility release quantities do not measure personal exposure. The community and coordinates refer to the latest available facility location.
Choose the facility-reports search for disposal, recycling and treatment routes or a separately reported greenhouse gas history. Open a facility and select a substance, management route or greenhouse gas indicator.

## [Familiar facilities](https://coolcode.ca/pollutantledger/familiar/)

Edit web/familiar.json to add an anchor, NPRI ID, label, reader prompt and the exact substance, release category and unit. Keep the ID as text. The build selects that line from the same detail record used by search. It shows the last five calendar years in the edition, keeps missing values blank and omits examples with no values in that window. The first three available examples appear on the homepage. Follow the ordinary build, tests and publication steps below. Check the name and prompt again if a site changes operators.

## Data and interpretation

National Pollutant Release Inventory reported releases and latest facility locations. Each result identifies the edition. Published landing pages contain actual rows and summaries in HTML. The browser downloads the selected group and filters it locally. No search terms are sent to providers. Choosing an official source link opens the provider website.

- [NPRI releases and facility locations](https://open.canada.ca/data/en/dataset/40e01423-7728-429c-ac9d-2954385ccdfb)
- [Interpreting NPRI data](https://www.canada.ca/en/environment-climate-change/services/national-pollutant-release-inventory/using-interpreting-data.html)

## How the maps work

The offline build reads the existing detail files and writes a compact release index for each reporting year. Inclusion requires an actual reported quantity that year, including zero. A facility can skip years. Rankings use the exact source substance, medium and unit. The amount bars use the largest matching nonnegative quantity as the full width. A year, province, text search and selected release category travel in the shared URL. The map extent and optional street layer stay local.

The latest NPRI location and latest available release description are reused across years. Province comes from the release record. Community comes from the geolocation file. The map plots the supplied coordinates, never a town centroid inferred from the community name. Labels next to groups can represent several sites across a border. Zooming changes the groups. The site list remains available for missing or uncertain positions. The separate greenhouse gas and waste transfer series retain their own search.

The local map uses the public-domain Natural Earth 1:50m admin-1 boundaries with lakes from CoolCode’s Surplus Crown and the bundled Leaflet library (licence in `web/vendor/LICENSE`). At street scale the outlines can be misleading. Turning on the street layer requests visible tiles from OpenStreetMap, revealing the viewer’s IP address and map area to the tile provider. Street tiles are © OpenStreetMap contributors. No third-party map requests are made by default.

## Expand or customize

Edit `web/config.json` to set the default group, add a saved search to `pages`, or update a source under `inputs`. Edit `mapExamples` to add a shortcut for the latest year. For an amount comparison copy the exact substance, medium and unit from a working map URL. Review `withheld` against updated location files. Each key is an NPRI ID with a known location conflict and a public explanation. Remove it once the source resolves the conflict. Rebuild and run the browser tests below after any edit. Search accepts terms beyond the examples. A saved search must match a real record before publication. The source adapter in `scripts/refresh.py` defines units and reporting periods. The optional `COOLCODE_SOURCE_CACHE` directory can contain previously downloaded original inputs under the filenames used by the adapter.

## Refresh and publish

Use Python 3.12 and Node 22 or later. Run from the repository root.

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Install `tests/browser-requirements.txt` and Playwright Chromium to run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an installed Chromium. Enable GitHub Pages with **GitHub Actions** as the publishing source. The Pages workflow builds the checked-in capture on pushes to main. Scheduled and manual runs fetch the sources, validate the records, test the site, save the good capture and publish it. The refresh schedule is `27 8 8 * *` UTC. A failed fetch or validation stops publication. No API key is required.

## Disposal routes and greenhouse gas records

The [NPRI bulk files](https://open.canada.ca/data/en/dataset/40e01423-7728-429c-ac9d-2954385ccdfb) distinguish on-site/off-site disposal from treatment and recycling. Amounts are combined only for identical facility, year, substance, management group, route and source unit. The facility search includes facilities with a quantified disposal or transfer even if they have no release records. Its city is the latest available NPRI facility location. Blank source quantities are excluded; reported zeros are retained.

[Greenhouse Gas Reporting Program](https://www.canada.ca/en/environment-climate-change/services/climate-change/greenhouse-gas-emissions/facility-reporting/data.html) annual records form a separate series. Each facility-year keeps ECCC’s reported total (tonnes CO₂-equivalent), individual gas masses and source-reported CO₂-equivalent values. Blank values remain unreported. A positive NPRI ID in an annual greenhouse gas filing is the only link across programs and applies to that year. Report totals exclude CO₂ from biomass combustion. Historical coverage varies with reporting requirements.

Run `python3 scripts/refresh.py` to collect all five ECCC files in one staged snapshot, then `python3 scripts/build.py` to generate the application and child sitemap. The scheduled monthly Pages workflow runs both commands. For a local import set `COOLCODE_SOURCE_CACHE` to a directory containing `geos.csv`, `releases.csv`, `disposals.csv`, `transfers.csv` and `ghgrp.csv` downloaded from the URLs in `web/config.json`. No API key is needed.
