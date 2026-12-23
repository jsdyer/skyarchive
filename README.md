# Sky Archive

<!-- coolcode:guide -->
Pick a shortcut such as Andromeda or Whirlpool, or browse all sky fields under Target. Open Details for the original preview and coordinates. Share a filtered search by copying its address, compare two observations or export the selection. Use Search all of MAST for arbitrary targets; the local selection is not the full archive and individual products can require additional attribution.
<!-- /coolcode:guide -->

Explore a selected index of observations from the James Webb Space Telescope and the Hubble Space Telescope, including Hubble Legacy Archive entries. Browse the Whirlpool Galaxy, Horsehead Nebula, Hercules Cluster, Webb deep field and other targets. Search by observed target, instrument, product type or observation ID. Inspect dates, coordinates, exposure and wavelength fields, preview source imagery, and export filtered metadata to CSV.

For an arbitrary target name or coordinate, select **Search all of MAST** and enter it in the official portal. This selected index fits a static site and uses no cross-origin API call while searching. Image previews are fetched from the source only when requested in a record. The linked FITS file may be large and follow its own access rules. Check the archive's required product attributions before reuse.

For exoplanet papers and measurements, [compare the published masses of TRAPPIST-1 e](https://coolcode.ca/planetpapers/?planet=TRAPPIST-1%20e).

## NEOSSat science observations

[Browse a separate Canadian selection](https://coolcode.ca/skyarchive/neossat/). Compare two Didymos exposures taken on September 19, 2022 under different proposal codes. Filter by target, observation ID, title or proposal code, then download the matches as CSV. The complete [metadata index](https://coolcode.ca/skyarchive/neossat/observations.json) covers 21 selected images, 20 target labels and 12 proposal codes. Counts in this selection cannot establish proposal outcomes, time allocations or total exposure. No files are downloaded from the external archive until a visitor follows a link.

This selection is independent of the weekly MAST sample. On 2026-12-23 we checked public science products in the [Canadian Astronomy Data Centre NEOSSat collection](https://www.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/neossat/) against the actual FITS primary headers. The [Canadian Space Agency record](https://open.canada.ca/data/en/dataset/9ae3e718-8b6d-40b7-8aa4-858f00e84b30) lists the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Credit the mission and participating institutions listed on the observation page.

To recheck the selection, download the `fits_url` files from the JSON to an empty directory outside the repository. Run `python3 scripts/neossat.py YYYY-MM-DD /path/to/fits` with the review date. Compare target, proposal ID and title, observation ID, actual exposure, UTC start time and size with CADC's CAOM records before committing. Use the science observations' `cord` products. The importer reads the mission's short primary-header fields only. No FITS images are published here.

## Comparing observations

Open Compare on any record or choose both observation IDs from the comparison table. The pair link retains the two IDs in the URL. The [Pillars of Creation study](https://coolcode.ca/skyarchive/pillars-of-creation/) lists six selected public Hubble programme 13926 and Webb programme 2739 products with dates, exposure times, wavelength ranges and original MAST links. The CSV export includes observation IDs, coordinates, metadata and product URLs for the filtered results.

## Find overlapping wavelengths

Choose the Pillars shortcut, select Hubble and enter **1.4** in Wavelength.
Press Enter to move to the results or choose **Compare first two matches**.
The WFC3/IR products overlap from 1.394 to 1.406 µm in the printed archive metadata.
The comparison bars use one linear scale for both records. Very narrow ranges appear as ticks.
A shared range does not establish that the pointings coincide or that a particular emission line was detected.

A wavelength search includes both ends of each listed range, rounded to 0.001 µm.
It skips missing ranges and reports how many were omitted.
Clear wavelength to keep the rest of the search. The `um` address parameter restores
a wavelength when a link is shared. CSV downloads follow the active filters.

## Build

- `python3 scripts/build.py` queries the MAST Table Access Protocol service for bounded results, checks anonymous preview URLs, and writes `dist/`. A failed or smaller sample retains that field’s dated records from the checked-in snapshot. Other fields can still refresh. The build logs a warning and the page lists saved fields. The watchdog reads the oldest check date in `updated`. The newest check date is `checkedThrough`.
- `python3 scripts/build.py --offline` builds from the checked-in snapshot.
- `python3 scripts/build.py --save-snapshot` refreshes the checked-in fallback if all target groups return public previews.

The Friday GitHub Pages build runs the default command. We choose the fields manually. Each query reads up to 85 MAST product rows, tests previews for up to 12 observation IDs and keeps up to six observations per field. The Pillars comparison pins six IDs. Samples can change between runs and do not cover every exposure. Coordinate windows can include nearby pointings. Check the MAST target label in Details. No API key or account is required. Search and CSV export run in the browser. Serve `dist/` to preview locally.

## Adding a field

Edit `scripts/fields.py`. Add a unique display name, pointing centre in decimal degrees and archive collection to `FIELDS`, or supply a custom ADQL condition in `TARGETS`. Update `EXAMPLES` for a shortcut. The same file sets the query and sample limits. Keep the six pinned comparison IDs intact.

Run `python3 scripts/build.py --save-snapshot`, review the returned labels and coordinates and run the regression checks below. Commit the configuration and verified snapshot to main. The Pages workflow tests and publishes the build. Update the CoolCode guide and catalogue if coverage changes.

## Sources

- [MAST Discovery Portal](https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html)
- [MAST Table Access Protocol documentation](https://archive.stsci.edu/contents/newsletters/may-2025/mast-vo-tap-changes-async-vao-stsci-edu-leaving-june-26)
- [MAST Data Use](https://archive.stsci.edu/publishing/data-use)

Credit NASA, ESA, CSA and STScI as appropriate. Product records, previews and data may require additional investigators or archive-specific credit.

## Regression checks

Pull requests that change code run logic tests and Chromium checks at this tool’s
Pages subpath, including a real control interaction and 320/390-pixel layouts.
Documentation-only pull requests skip this workflow. Publication waits for the
same checks. Test data stays in a separate job and is never packaged for Pages.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/build.py --offline
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [pages.yml](.github/workflows/pages.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/skyarchive/actions) with the [published freshness data](https://coolcode.ca/skyarchive/catalog.json).
<!-- /schedule-reliability -->
