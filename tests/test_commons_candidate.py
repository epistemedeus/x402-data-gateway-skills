#!/usr/bin/env python3
"""Dry-run Commons candidate rules. No network."""

from __future__ import annotations

import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    path = ROOT / "tools" / "commons_candidate.py"
    spec = importlib.util.spec_from_file_location("commons_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CANDIDATE = load()
NOW = datetime(2026, 12, 3, 1, 2, 3, tzinfo=timezone.utc)


def finding(code, message, **extra):
    row = {"severity": "error", "code": code, "message": message, "url": "https://example.com/price"}
    row.update(extra)
    return row


class CommonsCandidateTest(unittest.TestCase):
    def test_dry_run_omits_untrusted_prose_and_url_credentials(self):
        report = {"findings": [finding("tags_over_cap", "arbitrary-fixture-token",
                                     url="https://example.com/price?token=private-fixture-query")]}
        envelope = CANDIDATE.build_envelope(report, "x402-wire-watch", "x402", [], now=NOW)
        self.assertEqual(CANDIDATE.validate_envelope(envelope), [])
        self.assertNotIn("arbitrary-fixture-token", str(envelope))
        self.assertNotIn("private-fixture-query", str(envelope))
        self.assertIn("https://example.com/price", str(envelope))

    def test_unmatched_error_is_a_publish_false_unit(self):
        report = {"findings": [finding("tags_over_cap", "resource.tags has 6 entries. The cap is 5.")]}
        envelope = CANDIDATE.attach_report(
            report,
            checker="x402-wire-watch",
            surface="x402",
            records=[],
            now=NOW,
            spec_urls=["https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md"],
        )
        self.assertIs(envelope["publish"], False)
        self.assertIs(envelope["network_write"], False)
        self.assertEqual(envelope["schema_source"], "https://neomorphic.io/commons/units.json")
        self.assertEqual(envelope["contact"], "contact@neomorphic.io")
        self.assertEqual(len(envelope["units"]), 1)
        unit = envelope["units"][0]
        key = "x402/example.com/tags_over_cap"
        self.assertEqual(unit["id"], CANDIDATE.candidate_id(key))
        self.assertNotIn("publish", unit)
        self.assertEqual(unit["extensions"]["neomorphic:author"], {"kind": "unsigned"})
        self.assertEqual(unit["extensions"]["neomorphic:status"], "open")
        self.assertEqual(unit["extensions"]["neomorphic:signature"]["key"], key)
        self.assertEqual(unit["extensions"]["neomorphic:observed_at"], "2026-12-03")
        self.assertEqual(unit["extensions"]["neomorphic:stale_after"], "2026-12-17")
        self.assertEqual(unit["created_by"], "dry-run:x402-wire-watch")
        self.assertEqual(CANDIDATE.validate_envelope(envelope), [])

    def test_passing_warning_and_matched_rows_create_no_unit(self):
        matched = finding(
            "cors_expose_headers_missing",
            "Expose PAYMENT-REQUIRED.",
            unit={"id": "ku_e31c883cc12e7fd084197e86774fed0e", "catalogMatch": True},
        )
        warning = finding("payment_required_line_near_limit", "Near the limit.", severity="warning")
        empty = CANDIDATE.build_envelope({"findings": []}, checker="x402-wire-watch", surface="x402", records=[], now=NOW)
        warned = CANDIDATE.build_envelope({"findings": [warning]}, checker="x402-wire-watch", surface="x402", records=[], now=NOW)
        known = CANDIDATE.build_envelope({"findings": [matched]}, checker="x402-wire-watch", surface="x402", records=[], now=NOW)
        self.assertEqual(empty["units"], [])
        self.assertEqual(warned["units"], [])
        self.assertEqual(known["units"], [])
        self.assertNotIn("skipped", known)

    def test_known_missing_and_catalog_key_are_skipped(self):
        pinned = finding(
            "card_missing",
            "Neither card was returned.",
            unit={"id": "ku_db1f945cd640b2906c441e6926835c70", "catalogMatch": False},
        )
        skipped = CANDIDATE.build_envelope(
            {"findings": [pinned]},
            checker="a2a-card-lint",
            surface="a2a",
            records=[],
            now=NOW,
        )
        self.assertEqual(skipped["units"], [])
        self.assertEqual(skipped["skipped"][0]["reason"], "known-unit-not-in-catalog")
        self.assertEqual(skipped["skipped"][0]["id"], "ku_db1f945cd640b2906c441e6926835c70")

        key = "mcp/example.com/missing_input_schema"
        records = [{
            "id": "ku_0123456789abcdef0123456789abcdef",
            "extensions": {"neomorphic:signature": {"key": key}},
        }]
        duplicate = CANDIDATE.build_envelope(
            {"findings": [finding("missing_input_schema", "Tool bare has no inputSchema.")]},
            checker="mcp-wire-check",
            surface="mcp",
            records=records,
            now=NOW,
        )
        self.assertEqual(duplicate["units"], [])
        self.assertEqual(duplicate["skipped"][0]["reason"], "signature-already-in-catalog")

    def test_non_protocol_failures_and_already_matched_notes_are_ignored(self):
        rows = [
            finding("probe_failed", "The probe did not complete."),
            finding("units_unavailable", "Catalog unread."),
            finding(
                "response_header_block_over_limit",
                "The block is large.",
                unitNote="A single header line in this response already matched a catalog record.",
            ),
        ]
        envelope = CANDIDATE.build_envelope(
            {"findings": rows},
            checker="x402-wire-watch",
            surface="x402",
            records=[],
            now=NOW,
        )
        self.assertEqual(envelope["units"], [])
        self.assertNotIn("skipped", envelope)

    def test_same_signature_groups_and_dashes_are_cleaned(self):
        message = "resource.tags has 6 entries \u2014 trim the list."
        report = {"findings": [finding("tags_over_cap", message), finding("tags_over_cap", message)]}
        envelope = CANDIDATE.build_envelope(report, checker="x402-wire-watch", surface="x402", records=[], now=NOW)
        self.assertEqual(len(envelope["units"]), 1)
        self.assertNotIn("\u2014", str(envelope))
        self.assertNotIn("\u2013", str(envelope))
        self.assertEqual(CANDIDATE.validate_envelope(envelope), [])

    def test_builder_does_not_open_a_socket(self):
        source = (ROOT / "tools" / "commons_candidate.py").read_text(encoding="utf-8")
        self.assertNotIn("urlopen", source)
        self.assertNotIn("urllib.request", source)
        self.assertNotIn("import socket", source)


if __name__ == "__main__":
    unittest.main()
