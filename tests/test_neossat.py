from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest

from scripts.neossat import BASE, generate, read_header


def cards(**fields):
    return "".join(f"{key:8}= {value!r}".ljust(80) for key, value in fields.items()).encode() + b"END".ljust(80)


class Neossat(unittest.TestCase):
    def test_headers_preserve_exposure_and_proposal(self):
        fields = dict(SIMPLE="T", TELESCOP="NEOSSat ", TIMESYS="UTC", OBS_ID="NEOS_SCI_2022262053604",
                      INTENT="SCIENCE ", **{"DATE-OBS": "2022-09-19T05:36:04.105"}, OBJECT="Didymos",
                      PROP_ID="C4P005", TITLE="SAMPLE", EXPOSURE=15.0049)
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "NEOS_SCI_2022262053604_cord.fits"
            path.write_bytes(cards(**fields))
            record = generate([path], "2026-12-23")["records"][0]
            self.assertEqual(record["exposure_s"], 15.0049)
            self.assertEqual(record["proposal_id"], "C4P005")
            self.assertEqual(record["fits_url"], BASE + path.name)
            for key, value in [("INTENT", "CALIBRATION"), ("TIMESYS", "LOCAL"), ("EXPOSURE", -10),
                               ("PROP_ID", "unknown"), ("OBJECT", "=FORMULA"), ("OBS_ID", "invalid")]:
                path.write_bytes(cards(**{**fields, key: value}))
                with self.assertRaises(ValueError):
                    generate([path], "2026-12-23")
        with self.assertRaises(ValueError):
            read_header(BytesIO(b"END"))
        with self.assertRaises(ValueError):
            read_header(BytesIO(cards(SIMPLE="T")))

    def test_public_selection_and_didymos_pair(self):
        path = Path(__file__).resolve().parents[1] / "web/neossat/observations.json"
        records = json.loads(path.read_text())["records"]
        self.assertEqual(21, len({r["observation_id"] for r in records}))
        self.assertEqual(12, len({r["proposal_id"] for r in records}))
        self.assertEqual(20, len({r["target"] for r in records}))
        for row in records:
            self.assertRegex(row["observation_id"], r"^NEOS_SCI_\d{13}$")
            self.assertEqual(row["fits_url"], BASE + row["observation_id"] + "_cord.fits")
            self.assertGreater(row["exposure_s"], 0)
        self.assertEqual({r["proposal_id"]: r["exposure_s"] for r in records if r["target"] == "Didymos"},
                         {"C4P001": 120.0293, "C4P005": 15.0049})
