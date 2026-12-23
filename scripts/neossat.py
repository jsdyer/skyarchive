"""Index a reviewed selection of publicly released CADC NEOSSAT *_cord.fits files."""
from datetime import date, datetime
import json
from math import isfinite
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/raven/files/cadc:NEOSSAT/"
FIELDS = {"SIMPLE", "TELESCOP", "TIMESYS", "OBS_ID", "INTENT", "DATE-OBS", "OBJECT",
          "PROP_ID", "TITLE", "EXPOSURE"}


def read_header(source):
    """Only read short scalar values from this mission's primary FITS header."""
    cards = {}
    for _ in range(8192):
        card = source.read(80).decode("ascii")
        if len(card) != 80:
            raise ValueError("Truncated FITS header")
        name = card[:8].strip()
        if name == "END":
            if cards.keys() != FIELDS:
                raise ValueError("Missing NEOSSat metadata")
            return cards
        if name not in FIELDS:
            continue
        if card[8:10] != "= " or name in cards:
            raise ValueError("Unexpected FITS card")
        token = card[10:].split("/", 1)[0].strip()
        if token.startswith("'"):
            if not token.endswith("'") or token.count("'") != 2:
                raise ValueError("Review quoted FITS field")
            token = token[1:-1].strip()
        cards[name] = token
    raise ValueError("Missing FITS END card")


def observation(path):
    with path.open("rb") as src:
        h = read_header(src)
    match = re.fullmatch(r"NEOS_SCI_([0-9]{13})", h["OBS_ID"])
    if (not match or path.name != h["OBS_ID"] + "_cord.fits"
            or (h["SIMPLE"], h["TELESCOP"], h["INTENT"], h["TIMESYS"]) != ("T", "NEOSSat", "SCIENCE", "UTC")
            or not re.fullmatch(r"C[0-9]+P[0-9]+", h["PROP_ID"])
            or not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. +()-]*", h[key]) for key in ("OBJECT", "TITLE"))):
        raise ValueError(f"Review NEOSSat product {path.name}")
    exposure = float(h["EXPOSURE"])
    start = datetime.fromisoformat(h["DATE-OBS"])
    if (start.tzinfo is not None or not isfinite(exposure) or exposure <= 0
            or match[1] != start.strftime("%Y%j%H%M%S")):
        raise ValueError("Review NEOSSat date or integration")
    return dict(observation_id=h["OBS_ID"], target=h["OBJECT"], proposal_id=h["PROP_ID"],
                proposal_title=h["TITLE"], start_utc=h["DATE-OBS"] + "Z", exposure_s=exposure,
                bytes=path.stat().st_size, fits_url=BASE + path.name)


def generate(paths, checked):
    records = sorted((observation(path) for path in paths), key=lambda row: row["start_utc"], reverse=True)
    if not records or len({row["observation_id"] for row in records}) != len(records):
        raise ValueError("Empty or duplicate NEOSSat selection")
    return dict(checked=date.fromisoformat(checked).isoformat(), records=records)


if __name__ == "__main__":
    checked, folder = sys.argv[1:]
    data = generate(Path(folder).glob("NEOS_SCI_*_cord.fits"), checked)
    output = ROOT / "web/neossat/observations.json"
    output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
