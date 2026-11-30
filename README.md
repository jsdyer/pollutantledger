# Pollutant Ledger

Search NPRI facilities by community, company or substance, then inspect reported releases to air, water and land over time. [Open Pollutant Ledger](https://coolcode.ca/pollutantledger/) · [Saved results](https://coolcode.ca/pollutantledger/results/)

<!-- coolcode:guide -->
Amounts are facility-reported releases. Components are added only for the same facility, year, substance, medium and unit. All-media amounts below one tonne have their own source category. A missing report provides no zero reading. Facility release quantities do not measure personal exposure. The community and coordinates refer to the latest available facility location.
<!-- /coolcode:guide -->

## Data and interpretation

National Pollutant Release Inventory reported releases and latest facility locations. Each result identifies the edition. Published landing pages contain actual rows and summaries in HTML. The browser downloads the selected group and filters it locally. No search terms are sent to providers. Choosing an official source link opens the provider website.

- [NPRI releases and facility locations](https://open.canada.ca/data/en/dataset/40e01423-7728-429c-ac9d-2954385ccdfb)
- [Interpreting NPRI data](https://www.canada.ca/en/environment-climate-change/services/national-pollutant-release-inventory/using-interpreting-data.html)

## Expand or customize

Edit `web/config.json` to set the default group, add a saved search to `pages`, or update a source under `inputs`. Search accepts terms beyond the examples. A saved search must match a real record before publication. The source adapter in `scripts/refresh.py` defines units and reporting periods. The optional `COOLCODE_SOURCE_CACHE` directory can contain previously downloaded original inputs under the filenames used by the adapter.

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
