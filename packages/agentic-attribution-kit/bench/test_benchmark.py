#!/usr/bin/env python3
"""Checks for the synthetic agentic-attribution fixture suite."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark as bench

ROOT = Path(__file__).resolve().parents[1]
DASHES = ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2018", "\u2019", "\u201c", "\u201d")


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {doc["journey_id"]: doc for doc in bench.valid_documents()}
        cls.results = {row["journey_id"]: row for row in (bench.correlate(doc) for doc in cls.docs.values())}

    def test_files_match_generators(self):
        schema = json.loads(bench.SCHEMA_PATH.read_text(encoding="ascii"))
        self.assertEqual(schema, bench.schema_document())
        on_disk = {
            path.name: json.loads(path.read_text(encoding="ascii"))
            for path in bench.VALID_DIR.glob("*.json")
        }
        expected = {f"{doc['journey_id']}.json": doc for doc in bench.valid_documents()}
        self.assertEqual(on_disk, expected)
        invalid_disk = {
            path.name: json.loads(path.read_text(encoding="ascii"))
            for path in bench.INVALID_DIR.glob("*.json")
        }
        invalid_expected = {name: doc for name, doc, _code in bench.invalid_documents()}
        self.assertEqual(invalid_disk, invalid_expected)

    def test_valid_documents_have_zero_demand_and_revenue(self):
        for doc in self.docs.values():
            self.assertEqual(bench.validate(doc), [])
            self.assertEqual(doc["record_class"], "fixture")
            self.assertEqual(doc["demand_units"], 0)
            self.assertEqual(doc["revenue_units"], 0)
            self.assertIs(doc["settlement_event_observed"], False)

    def test_schema_accepts_valid_and_rejects_invalid(self):
        import jsonschema

        validator = jsonschema.Draft202012Validator(bench.schema_document())
        for doc in self.docs.values():
            self.assertEqual(list(validator.iter_errors(doc)), [])
        for _name, doc, _code in bench.invalid_documents():
            self.assertGreater(sum(1 for _ in validator.iter_errors(doc)), 0)

    def test_invalid_documents_name_the_rejected_field(self):
        for _name, doc, code in bench.invalid_documents():
            self.assertIn(code, bench.validate(doc))

    def test_five_hop_string_match_stays_open(self):
        row = self.results["fixture-five-hop-open"]
        self.assertEqual(row["touch_count"], 2)
        self.assertEqual(row["earliest_touch"], "hop-play-ok")
        self.assertEqual(row["latest_touch"], "hop-mcp-handle")
        self.assertEqual(row["equal_weight"], [
            {"hop_id": "hop-play-ok", "numerator": 1, "denominator": 2},
            {"hop_id": "hop-mcp-handle", "numerator": 1, "denominator": 2},
        ])
        self.assertIs(row["page_string_match"], True)
        self.assertIs(row["gsc_page_is_aggregate"], True)
        self.assertIs(row["click_id_string_match"], True)
        self.assertEqual(row["signature_agent_claims"], 1)
        self.assertEqual(row["session_headers_ignored"], 1)
        self.assertEqual(row["identity_attached"], 0)
        self.assertEqual(row["settlement_events"], 0)
        self.assertIs(row["closed_attribution"], False)

    def test_page_mismatch_and_ignored_sessions(self):
        mismatch = self.results["fixture-page-mismatch"]
        self.assertIs(mismatch["page_string_match"], False)
        self.assertEqual(mismatch["touch_count"], 1)
        self.assertEqual(mismatch["earliest_touch"], "hop-mcp-other")
        modern = self.results["fixture-mcp-modern-session-only"]
        draft = self.results["fixture-mcp-draft-session-only"]
        self.assertEqual(modern["touch_count"], 0)
        self.assertEqual(draft["touch_count"], 0)
        self.assertEqual(modern["session_headers_ignored"], 1)
        self.assertEqual(draft["session_headers_ignored"], 1)
        legacy = self.results["fixture-mcp-legacy-session"]
        self.assertEqual(legacy["touch_count"], 1)
        self.assertEqual(legacy["earliest_touch"], "hop-mcp-legacy")
        self.assertEqual(legacy["session_headers_ignored"], 0)

    def test_unverified_signature_and_absent_settlement_values(self):
        bare = self.results["fixture-signature-bare-string"]
        self.assertEqual(bare["signature_agent_claims"], 1)
        self.assertEqual(bare["signature_agent_bare_string"], 1)
        self.assertEqual(bare["identity_attached"], 0)
        shapes = self.docs["fixture-settlement-shapes"]
        self.assertEqual(
            [hop["public_fields"] for hop in shapes["hops"]],
            [
                bench.X402_FIELDS,
                bench.STRIPE_CHARGE_FIELDS,
                bench.STRIPE_PAYMENT_INTENT_FIELDS,
                [],
            ],
        )
        for hop in shapes["hops"]:
            self.assertIs(hop["values_included"], False)
            self.assertIs(hop["event_observed"], False)
        self.assertEqual(self.results["fixture-settlement-shapes"]["settlement_events"], 0)

    def test_non_ok_referrer_is_not_a_touch(self):
        self.assertEqual(self.results["fixture-play-service-unavailable"]["touch_count"], 0)
        self.assertEqual(self.results["fixture-play-service-disconnected"]["touch_count"], 0)
        for name in ("FEATURE_NOT_SUPPORTED", "DEVELOPER_ERROR"):
            doc = bench.journey(
                "fixture-play-code",
                [bench.play("hop-play-code", 1, name)],
                "Synthetic fixture for a non-success Install Referrer code.",
            )
            self.assertEqual(bench.validate(doc), [])
            self.assertEqual(bench.correlate(doc)["touch_count"], 0)

    def test_install_before_click_is_rejected(self):
        doc = bench.journey(
            "fixture-play-clock",
            [bench.play("hop-play-clock", 1, "OK", "fixture-click-9", 50, 40, False)],
            "Synthetic fixture with an install clock before the click clock.",
        )
        self.assertIn("install_begin_timestamp_seconds", bench.validate(doc))

    def test_research_tree_is_ascii_and_has_no_app_binaries(self):
        for path in ROOT.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            self.assertNotIn(path.suffix, {".apk", ".aab"})
            text = path.read_bytes()
            for dash in DASHES:
                self.assertNotIn(dash.encode("utf-8"), text, str(path))
            try:
                text.decode("ascii")
            except UnicodeDecodeError as exc:
                self.fail(f"{path} is not ASCII: {exc}")

    def test_committed_receipt_matches_logical_results(self):
        receipt = json.loads(bench.RECEIPT_PATH.read_text(encoding="ascii"))
        self.assertEqual(receipt["record_class"], "ci_receipt")
        self.assertEqual(receipt["demand_units"], 0)
        self.assertEqual(receipt["revenue_units"], 0)
        self.assertEqual(receipt["settlement_events"], 0)
        self.assertEqual(receipt["identity_attached"], 0)
        self.assertEqual(receipt["closed_attribution_journeys"], 0)
        self.assertEqual(receipt["validation_errors"], 0)
        self.assertGreater(receipt["elapsed_ms"], 0)
        ordered = sorted(bench.valid_documents(), key=lambda doc: doc["journey_id"])
        fresh, _elapsed = bench.run_benchmark(ordered, 1)
        self.assertEqual(receipt["cases"], fresh)
        evidence = (ROOT / "EVIDENCE.md").read_text(encoding="ascii")
        self.assertIn(str(receipt["elapsed_ms"]), evidence)
        self.assertIn(str(receipt["schema_validation"]["elapsed_ms"]), evidence)
        self.assertIn(receipt["base_commit"], evidence)
        for label in ("LIVE", "FILE_ON_MAIN", "PR-FILE", "ADMIT-ONLY", "source_claim", "DEMAND", "insufficient-evidence"):
            self.assertIn(label, evidence)


if __name__ == "__main__":
    unittest.main()
