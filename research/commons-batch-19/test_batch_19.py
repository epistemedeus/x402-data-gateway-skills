#!/usr/bin/env python3
"""Offline contract, provenance, deduplication, and copy checks for Batch 19."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
COPY_DIRS = (HERE,)
ACCOUNTING = (
    "raw_payment_required_line_bytes",
    "payment_required_value_bytes",
    "full_response_header_bytes",
)
REQUIRED_CODES = (
    "mpp-challenge-not-exposed",
    "mpp-www-authenticate-payment-no-x402",
    "mpp-payment-challenge-cors-absent",
    "mpp-402-without-payment-required-header",
    "mpp-401-receipt-required",
    "mpp-x402-dual-challenge",
    "ucp-shopping-binding-empty",
    "ucp-profile-cors-absent",
    "ucp-well-known-html",
    "browser-exposable-bazaar-header",
    "initialize-not-jsonrpc",
    "initialize-origin-rejected",
    "initialize-auth-rejected",
    "agent-card-url-not-top-level",
)
FORBIDDEN = (
    "outside agent traffic",
    "inside the customer revenue record",
    "excluded from demand",
    "abuse@",
    "Neomorphic" + " LLC",
    "254/305",
    "Open PR #74",
)


def load_candidate():
    path = ROOT / "tools" / "commons_candidate.py"
    spec = importlib.util.spec_from_file_location("commons_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def primary_keys(unit):
    extensions = unit["extensions"]
    signature = extensions["neomorphic:signature"]
    observation = extensions["neomorphic:sources"][0]["url"]
    return unit["id"], signature["key"], signature["provider"], observation


def public_files():
    found = []
    for directory in COPY_DIRS:
        for path in sorted(directory.rglob("*")):
            if path.is_file() and path.suffix in {".md", ".json", ".py"}:
                found.append(path)
    return found


class Batch19Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.envelope = json.loads((HERE / "batch-19-units.json").read_text())
        cls.report = (HERE / "BATCH-19-REPORT.md").read_text()
        cls.candidate = load_candidate()

    def test_schema_uniqueness_and_copy_rules(self):
        self.assertEqual(self.candidate.validate_envelope(self.envelope), [])
        self.assertIs(self.envelope["publish"], False)
        self.assertIs(self.envelope["network_write"], False)
        self.assertIs(self.envelope["posted"], False)
        self.assertIs(self.envelope["paid"], False)
        self.assertEqual(self.envelope["tools_call_sent"], 0)
        self.assertEqual(self.envelope["x_posts_used_as_counts"], 0)
        self.assertEqual(self.envelope["verified_receipts_at_or_above_10_usd"], 0)
        self.assertEqual(self.envelope["contact"], "contact@neomorphic.io")
        self.assertIn("v1.8", self.envelope["research_method"])
        self.assertEqual(self.envelope["pipeline_if_batch_18_published"], {"from": 355, "to": 380})
        self.assertEqual(self.envelope["wildcard_star_402_count"], 0)
        units = self.envelope["units"]
        self.assertEqual(len(units), 25)
        ids = [unit["id"] for unit in units]
        providers = [unit["extensions"]["neomorphic:signature"]["provider"] for unit in units]
        keys = [unit["extensions"]["neomorphic:signature"]["key"] for unit in units]
        observations = [unit["extensions"]["neomorphic:sources"][0]["url"] for unit in units]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(providers), len(set(providers)))
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(observations), len(set(observations)))
        codes = {unit["extensions"]["neomorphic:signature"]["code"] for unit in units}
        for code in REQUIRED_CODES:
            self.assertIn(code, codes)
        for unit in units:
            signature = unit["extensions"]["neomorphic:signature"]
            self.assertEqual(unit["id"], self.candidate.candidate_id(signature["key"]))
            self.assertEqual(unit["created_by"], "research:commons-batch-19")
            note = unit["extensions"]["neomorphic:sources"][0]["note"]
            self.assertIn("dead_host none", note)
            self.assertRegex(note, r"body_sha256 [0-9a-f]{64}")
            self.assertRegex(note, r"status \d{3}")
            command = unit["extensions"]["neomorphic:fix"]["steps"][0]
            self.assertNotIn("\n", command)
            self.assertTrue(
                "x402-doctor.py" in command
                or command.startswith("python3 actions/")
                or command.startswith("node actions/"),
                command,
            )
            if signature["http"] == 402:
                for name in ACCOUNTING:
                    self.assertIn(name, note)
                    self.assertIn(name, unit["insight"]["detail"])
            self.assertNotIn("\u2014", unit["insight"]["detail"])
            self.assertNotIn("\u2013", unit["insight"]["detail"])
        self.assertIn("posted: false", self.report)
        self.assertIn("Full 330 seed ID disjointness: UNVERIFIED", self.report)
        self.assertIn("355", self.report)
        self.assertIn("380", self.report)
        self.assertIn("v1.8", self.report)

    def test_distinct_from_prior_batch_primary_observations(self):
        current = list(zip(*(primary_keys(unit) for unit in self.envelope["units"])))
        for number in (17, 18):
            path = ROOT / "research" / f"commons-batch-{number}" / f"batch-{number}-units.json"
            previous = json.loads(path.read_bytes())["units"]
            self.assertEqual(len(previous), 25)
            for offered, existing in zip(current, zip(*(primary_keys(unit) for unit in previous))):
                self.assertFalse(set(offered).intersection(existing))

    def test_dated_full_seed_id_set_if_archived(self):
        path = os.environ.get("COMMONS_330_ARCHIVE")
        if not path:
            self.skipTest("UNVERIFIED: pinned historical catalog body was not supplied")
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), self.envelope["catalog_bytes"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.envelope["catalog_sha256"])
        rows = json.loads(raw)["data"]
        ids = {row["id"] for row in rows}
        self.assertEqual(len(ids), len(rows))
        self.assertEqual(len(ids), self.envelope["catalog_records_checked"])
        self.assertFalse(ids.intersection(unit["id"] for unit in self.envelope["units"]))

    def test_public_copy(self):
        files = public_files()
        blob = "\n".join(path.read_text() for path in files)
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)
        published = "\n".join(
            path.read_text() for path in files if path.name != "test_batch_19.py"
        )
        for phrase in FORBIDDEN:
            self.assertNotIn(phrase, published)
        emails = set(EMAIL.findall(published))
        self.assertEqual(emails, {"contact@neomorphic.io"})
        self.assertIn("marks synthetic QA traffic", published)
        self.assertIn("establish availability only", published)


if __name__ == "__main__":
    unittest.main()
