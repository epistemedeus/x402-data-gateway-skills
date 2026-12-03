"""Check the retained Wave 9 research without making new probes."""

import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit


RESEARCH = Path(__file__).resolve().parents[1] / "research" / "wave-9-commons-batch15"
WIRE_LIMIT = 8190


class Wave9EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet = json.loads((RESEARCH / "batch-15-candidates.json").read_text())
        cls.measurements = json.loads((RESEARCH / "measurements.json").read_text())
        cls.probes = {probe["url"]: probe for probe in cls.measurements["probes"]}

    def test_size_fields_and_convert_guru_verdict(self):
        for url, probe in self.probes.items():
            with self.subTest(url=url):
                self.assertEqual(probe["total_response_header_bytes"], probe["curl_size_header"])
                self.assertRegex(probe["body_sha256"], r"^[0-9a-f]{64}$")
                raw = probe["payment_required_raw_line_bytes_including_crlf"]
                if raw is not None:
                    self.assertEqual(raw, probe["payment_required_raw_line_bytes_without_crlf"] + 2)
                    self.assertEqual(raw, probe["payment_required_value_bytes"] + len("PAYMENT-REQUIRED: \r\n"))
                    self.assertEqual(raw, probe["reconstructed_line_bytes"])
                    self.assertLess(raw, probe["total_response_header_bytes"])

        probe = self.probes["https://convert.guru/api/x402/v1/detect-file-type"]
        value = probe["payment_required_value_bytes"]
        line = probe["payment_required_raw_line_bytes_including_crlf"]
        self.assertGreater(value, WIRE_LIMIT)
        self.assertGreater(line, WIRE_LIMIT)
        unit = next(unit for unit in self.packet["units"]
                    if unit["id"] == "ku_83d4263b1b9470dbc4ad12a82691ce4c")
        self.assertIn(f"Both measurements exceed {WIRE_LIMIT} bytes", unit["insight"]["summary"])
        self.assertIn(f"value and line both exceed {WIRE_LIMIT}", unit["extensions"]["neomorphic:title"])
        report = (RESEARCH / "REPORT.md").read_text()
        self.assertIn(f"exceeds {WIRE_LIMIT} bytes on both measurements", report)

    def test_all_twenty_unpublished_units_join_dated_probes(self):
        units = self.packet["units"]
        self.assertEqual(len(units), self.packet["count"])
        self.assertEqual(len(units), 20)
        self.assertFalse(self.packet["publish"])
        self.assertFalse(self.measurements["publish"])
        self.assertEqual(len(self.probes), len(self.measurements["probes"]))
        ids, keys = set(), set()
        for unit in units:
            with self.subTest(unit=unit["id"]):
                self.assertFalse(unit["publish"])
                self.assertNotIn(unit["id"], ids)
                ids.add(unit["id"])
                ext = unit["extensions"]
                signature = ext["neomorphic:signature"]
                key = "/".join(signature[field] for field in ("surface", "provider", "code"))
                self.assertEqual(signature["key"], key)
                self.assertNotIn(key, keys)
                keys.add(key)
                sources = [source for source in ext["neomorphic:sources"] if source["kind"] == "probe"]
                self.assertTrue(sources)
                self.assertIn(unit["evidence"]["first_observed"],
                              [self.probes[source["url"]]["probed_at"] for source in sources])
                for source in sources:
                    probe = self.probes[source["url"]]
                    url = urlsplit(source["url"])
                    self.assertIsNone(url.username)
                    self.assertFalse(url.query)
                    self.assertEqual(source["observed_at"], probe["probed_at"][:10])
                    self.assertIn(probe["probed_at"], source["note"])
                    self.assertIn(f"status {probe['status_code']}.", source["note"])
                    self.assertIn(probe["body_sha256"], source["note"])
        duplicates = self.packet["duplicate_check"]
        self.assertTrue(ids.isdisjoint(duplicates["batch14_ids_excluded"]))
        self.assertTrue(keys.isdisjoint(duplicates["batch14_signature_keys_excluded"]))


if __name__ == "__main__":
    unittest.main()
