#!/usr/bin/env python3
"""Fetch bounded MAST Table Access Protocol snapshots and build the browser index."""
import argparse
from pillar_page import publish
from fields import EXAMPLES, OBSERVATION_LIMIT, PILLARS, PILLAR_IDS, PRODUCT_LIMIT, SAMPLE_SIZE, TARGETS
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from itertools import islice
import math
from pathlib import Path
import shutil
from time import monotonic
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TAP = "https://mast.stsci.edu/vo-tap/api/v0.1/caom/sync"
PORTAL = "https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html"
POLICY = "https://archive.stsci.edu/publishing/data-use"
TAP_DOC = "https://archive.stsci.edu/contents/newsletters/may-2025/mast-vo-tap-changes-async-vao-stsci-edu-leaving-june-26"
SEED = ROOT / "data/snapshot.json"
UA = "CoolCode Sky Archive (https://coolcode.ca/skyarchive/)"
COLUMNS = (
    "obs_id, obs_collection, target_name, instrument_name, t_min, t_exptime, s_ra, s_dec, "
    "dataproduct_type, access_url, access_format, calib_level, em_min, em_max"
)
MJD_EPOCH = datetime(1858, 11, 17, tzinfo=timezone.utc)


def mast_rows(where):
    query = f"SELECT TOP {PRODUCT_LIMIT} {COLUMNS} FROM ivoa.obscore WHERE {where}"
    request = Request(TAP + "?" + urlencode({"LANG": "ADQL", "QUERY": query, "FORMAT": "json"}),
                      headers={"User-Agent": UA})
    with urlopen(request, timeout=35) as response:
        data = json.loads(response.read(2_000_000))
    header = [column["name"] for column in data["info"]]
    return [dict(zip(header, row, strict=True)) for row in data["data"]]


def source_url(value):
    url = urlsplit(value or "")
    host = url.hostname or ""
    return value if url.scheme == "https" and host in {"mast.stsci.edu", "hla.stsci.edu", "archive.stsci.edu"} else ""


def filename(url):
    params = parse_qs(urlsplit(url or "").query)
    return next(iter(params.get("uri", params.get("filename", params.get("dataset", [""]))))).rsplit("/", 1)[-1]


def public_preview(url):
    try:
        request = Request(url, headers={"User-Agent": UA}, method="HEAD")
        with urlopen(request, timeout=12) as response:
            return response.headers.get_content_type() in {"image/jpeg", "image/png", "image/gif"}
    except (OSError, URLError, ValueError):
        return False


def number(value, digits=3):
    return f"{float(value):,.{digits}f}" if isinstance(value, (int, float)) and math.isfinite(value) else ""


def group_records(target, rows):
    by_observation = {}
    for row in rows:
        if row.get("obs_collection") not in {"HLA", "HST", "JWST"}:
            continue
        product_id = row.get("obs_id")
        if product_id and source_url(row.get("access_url")):
            by_observation.setdefault(product_id, []).append(row)
    checked = []
    # Leave time for the other fields and the dated fallback during source outages.
    deadline = monotonic() + 125
    for obs_id, products in islice(by_observation.items(), OBSERVATION_LIMIT):
        if monotonic() >= deadline:
            break
        previews = [row for row in products if str(row.get("access_format", "")).startswith("image/")
                    and row.get("access_format") != "image/fits"]
        images = sorted(previews, key=lambda row: ("_thumb." not in filename(row["access_url"]), row["access_url"]))
        preview = next((row for row in images[:2] if public_preview(row["access_url"])), None)
        if not preview:
            continue
        fits_candidates = [row for row in products if "fits" in str(row.get("access_format", "")).lower()]
        science_suffixes = ("_i2d.fits", "_s2d.fits", "_s3d.fits", "_drz.fits", "_x1d.fits")
        downloads = sorted(fits_candidates, key=lambda row: (not filename(row["access_url"]).endswith(science_suffixes), row["access_url"]))
        checked.append(summarize(target, obs_id, preview, downloads[0] if downloads else None))
        if len(checked) == (len(PILLAR_IDS) if target == PILLARS else SAMPLE_SIZE):
            break
    return checked


def summarize(target, obs_id, row, fits):
    source = row["obs_collection"]
    mission = "Webb (JWST)" if source == "JWST" else "Hubble (HST)"
    collection = "Hubble Legacy Archive" if source == "HLA" else source
    kind = str(row.get("dataproduct_type") or "Observation").capitalize()
    instrument = row.get("instrument_name") or "Instrument unavailable"
    start = row.get("t_min")
    observed = ((MJD_EPOCH + timedelta(days=start)).date().isoformat()
                if isinstance(start, (float, int)) and 0 < start < 150_000 else "")
    ra, dec = number(row.get("s_ra")), number(row.get("s_dec"))
    low, high = row.get("em_min"), row.get("em_max")
    wavelengths = f"{low * 1e6:.3f}–{high * 1e6:.3f} µm" if isinstance(low, (float, int)) and isinstance(high, (float, int)) else ""
    file_label = filename(row["access_url"])
    links = [{"label": "Original MAST preview", "url": row["access_url"]}]
    if fits:
        links.append({"label": "MAST FITS data (size varies)", "url": fits["access_url"]})
    links.append({"label": "Search the full MAST portal", "url": PORTAL})
    display_piece = f"{instrument} · {kind}"
    return {
        "title": target, "date": observed, "kicker": f"{mission} / {collection}",
        "summary": display_piece + (f" · {wavelengths}" if wavelengths else ""),
        "highlight": instrument, "a": mission, "b": kind, "c": target,
        "keywords": f"{obs_id} {collection} {row.get('target_name') or ''} RA {ra} Dec {dec} {file_label}",
        "preview": row["access_url"],
        "fields": {
            "Observation ID": obs_id, "Target label at MAST": row.get("target_name"), "Collection": collection,
            "Telescope": mission, "Instrument": instrument, "Product type": kind, "Observation start (UTC)": observed,
            "Right ascension": f"{ra}°" if ra else "", "Declination": f"{dec}°" if dec else "",
            "Wavelength range": wavelengths, "Exposure": (number(row.get("t_exptime"), 1) + " s") if number(row.get("t_exptime")) else "",
            "Preview identifier": file_label,
        },
        "links": links,
    }


def build_snapshot(fixture_dir=None, backup=None):
    def load(item):
        target, where = item
        try:
            if fixture_dir:
                ix = list(TARGETS).index(target)
                filenames = ["usable-andromeda", "usable-orion", "usable-southern-ring", "usable-cosmic-cliffs", "usable-tarantula", "usable-pillars"]
                filename = filenames[ix] if ix < len(filenames) else target.split(" ·")[0] + ".json"
                payload = json.loads((fixture_dir / filename).read_text())
                header = [column["name"] for column in payload["info"]]
                raw = [dict(zip(header, row, strict=True)) for row in payload["data"]]
            else:
                raw = mast_rows(where)
            rows = group_records(target, raw)
            if target == PILLARS and {r["fields"]["Observation ID"] for r in rows} != set(PILLAR_IDS):
                raise ValueError("Pillars comparison requires its six selected public records")
            print(f"{target}: {len(rows)} observations with public previews", flush=True)
            return rows
        except (OSError, KeyError, TypeError, ValueError) as error:
            print(f"Could not refresh {target}: {error}", flush=True)
            return []
    with ThreadPoolExecutor(max_workers=6) as executor:
        groups = list(executor.map(load, TARGETS.items()))
    today = datetime.now(timezone.utc).date().isoformat()
    records, retained = [], []
    for target, rows in zip(TARGETS, groups, strict=True):
        saved = [r for r in (backup or {}).get("records", []) if r["title"] == target]
        if not rows or len(rows) < len(saved):
            if not saved:
                raise ValueError(f"No verified observations for {target}")
            retained.append(target)
            records.extend(saved)
            print(f"::warning::Incomplete refresh for {target}. Keeping its dated sample.")
        else:
            for record in rows:
                record["fields"]["Sample checked (UTC)"] = today
            records.extend(rows)
    if len({r["fields"]["Observation ID"] for r in records}) != len(records):
        raise ValueError("Duplicate observation across sky fields")
    return {"updated": min(r["fields"]["Sample checked (UTC)"] for r in records),
            "retained": retained, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Use the checked-in snapshot.")
    mode.add_argument("--save-snapshot", action="store_true", help="Save a successfully refreshed source snapshot.")
    parser.add_argument("--captured-responses", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    seed = json.loads(SEED.read_text())
    seed_fields = sorted({r["title"] for r in seed["records"]})
    for record in seed["records"]:
        record["fields"].setdefault("Sample checked (UTC)", seed["updated"])
    if args.offline:
        snapshot = dict(seed, retained=seed_fields)
    else:
        snapshot = build_snapshot(args.captured_responses, backup=seed)
        if args.save_snapshot:
            if snapshot["retained"]:
                raise ValueError("Refusing to overwrite the snapshot after an incomplete refresh")
            SEED.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")) + "\n")
    count = len(snapshot["records"])
    field_count = len({r["title"] for r in snapshot["records"]})
    dates = sorted({r["fields"]["Sample checked (UTC)"] for r in snapshot["records"]})
    # The VPS freshness probe reads updated. A retained field must remain visible to it.
    snapshot["updated"], snapshot["checkedThrough"] = dates[0], dates[-1]
    retained = snapshot["retained"]
    note = ""
    if retained:
        names = "all fields" if len(retained) == field_count else ", ".join(retained)
        note = f"Saved samples are in use for {names}. See Details for each check date. "
    catalog = {
        "slug": "skyarchive", "coverage": f"{count} observations · {field_count} targets", **snapshot,
        "facets": ["Telescope", "Product type", "Target"], "examples": EXAMPLES,
        "method": note
                  + "Indexed metadata and original preview links credit NASA, ESA, CSA and STScI as appropriate. "
                  "The application checks anonymous preview access when refreshing. A linked FITS product may be "
                  "larger or follow its own release rules. Follow the full MAST record and product credits when reusing data.",
        "sources": [
            {"label": "Live MAST portal search", "url": PORTAL},
            {"label": "HST and JWST metadata service", "url": TAP_DOC},
            {"label": "MAST data-use policy", "url": POLICY},
        ],
    }
    dist = ROOT / "dist"
    shutil.copytree(ROOT / "web", dist, dirs_exist_ok=True)
    (dist / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")))
    publish(dist, snapshot["records"])
    print(f"Sky Archive: {count} verified observation entries")


if __name__ == "__main__":
    main()
