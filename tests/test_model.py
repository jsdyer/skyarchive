import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import build


class Sources(unittest.TestCase):
    def test_unapproved_source_hosts_are_rejected(self):
        for value in ['http://mast.stsci.edu/a', 'https://mast.stsci.edu.evil.test/a', 'javascript:alert(1)']:
            self.assertEqual(build.source_url(value), '')
        self.assertEqual(build.source_url('https://mast.stsci.edu/a'), 'https://mast.stsci.edu/a')

    def test_incomplete_refresh_is_not_a_complete_snapshot(self):
        with patch.object(build, 'TARGETS', {'missing': 'missing'}), patch.object(build, 'mast_rows', return_value=[]):
            with self.assertRaises(ValueError):
                build.build_snapshot()

    def test_snapshot_has_each_field_once_per_observation(self):
        records = json.loads(build.SEED.read_text())["records"]
        self.assertEqual({r["title"] for r in records}, set(build.TARGETS))
        self.assertEqual(len({r["fields"]["Observation ID"] for r in records}), len(records))
        self.assertTrue(all(build.source_url(r["preview"]) and r["fields"]["Sample checked (UTC)"] for r in records))

    def test_new_field_refreshes_while_a_failed_field_keeps_its_date(self):
        saved = {"title": "old", "fields": {"Observation ID": "old-id", "Sample checked (UTC)": "2020-01-01"}}
        fresh = {"title": "new", "fields": {"Observation ID": "new-id"}}
        with (patch.object(build, "TARGETS", {"old": "old", "new": "new"}),
              patch.object(build, "mast_rows", return_value=[]),
              patch.object(build, "group_records", side_effect=lambda target, rows: [] if target == "old" else [fresh])):
            snapshot = build.build_snapshot(backup={"records": [saved]})
        self.assertEqual(snapshot["retained"], ["old"])
        self.assertEqual(snapshot["updated"], "2020-01-01")
        self.assertEqual(snapshot["records"][0]["fields"]["Sample checked (UTC)"], "2020-01-01")
        self.assertGreater(snapshot["records"][1]["fields"]["Sample checked (UTC)"], "2020-01-01")
