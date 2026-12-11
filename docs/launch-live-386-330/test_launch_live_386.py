#!/usr/bin/env python3
"""Offline checks for recorded launch evidence and copy."""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
FORBIDDEN = (
    "outside agent traffic",
    "inside the customer revenue record",
    "excluded from demand",
    "abuse@",
    "Neomorphic" + " LLC",
    "254/305",
    "Open PR #74",
)
ACTIONS = (
    "a2a-card-lint",
    "mcp-wire-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
    "agent-storefront-lint",
    "acp-feed-lint",
    "mcp-registry-lint",
    "x402-bazaar-check",
    "webmcp-lint",
)
def markdown_files():
    files = sorted(ROOT.glob("*.md"))
    if len(files) != 2:
        raise AssertionError("expected 2 markdown files, found %s" % len(files))
    return files


class LaunchLive386Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brief = (ROOT / "OPERATOR-LAUNCH-BRIEF.md").read_text(encoding="utf-8")
        cls.posts = (ROOT / "SHOW-HN-AND-X-POSTS-LIVE-386.md").read_text(encoding="utf-8")
        match = re.search(r"```json\n(\{.*?\n\})\n```", cls.brief, re.DOTALL)
        if not match:
            raise AssertionError("missing live_measurements json")
        cls.measured = json.loads(match.group(1))

    def test_copy_rules(self):
        self.assertEqual(self.measured["label"], "live_measurements")
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            self.assertIn("posted: false", text)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)
            for phrase in FORBIDDEN:
                self.assertNotIn(phrase, text, path.name)
            emails = set(EMAIL.findall(text))
            self.assertEqual(emails, {"contact@neomorphic.io"}, path.name)
            self.assertIn("marks synthetic QA traffic", text)
            self.assertIn("establish availability only", text)
            self.assertIn("no revenue total", text)
        self.assertEqual(self.measured["action_skill_download_http_200"], 9)
        self.assertIn("2026-12-03-v4", self.posts)
        self.assertIn("42 of 60", self.posts)
        self.assertIn("114 of 139", self.posts)
        self.assertIn("330", self.posts)
        self.assertIn("v0.2.0", self.posts)
        self.assertIn("isPrerelease false", self.posts)
        self.assertIn("1.2.0", self.posts)
        self.assertIn("x_thread_posted: false", self.posts)
        self.assertIn("show_hn_posted: false", self.posts)
        self.assertNotIn("lab_status", self.posts)
        for name in ACTIONS:
            self.assertIn(name, self.brief)

    def test_recorded_live_catalog_and_conformance_are_distinct(self):
        index = json.loads((ROOT.parents[1] / "conformance-index" / "index-2026-12-03-v5.json").read_bytes())
        batch = json.loads((ROOT.parents[1] / "research" / "commons-batch-19" / "batch-19-units.json").read_bytes())
        for captured, key in (("records", "records_checked"), ("bytes", "bytes"), ("sha256", "sha256")):
            self.assertEqual(self.measured["catalog_" + captured], batch["catalog_" + key])
            self.assertEqual(self.measured["catalog_" + captured], index["units_catalog"][captured])
        self.assertEqual(self.measured["catalog_records"], 330)
        self.assertEqual(self.measured["index_measured"], 386)
        self.assertEqual(sum(self.measured["index_" + result] for result in ("pass", "warn", "fail")), 386)
        self.assertEqual(self.measured["full_330_seed_id_disjointness"], "UNVERIFIED")

    def test_historical_public_v4_summary_matches_source_counts(self):
        raw = (ROOT.parents[1] / "conformance-index" / "index-2026-12-03-v4.json").read_bytes()
        source = json.loads(raw)
        counts = source["counts"]
        self.assertEqual(self.measured["index_artifact"], source["artifact"])
        self.assertEqual(self.measured["index_measured"], counts["targets"])
        self.assertEqual(self.measured["x402_fail"], counts["by_protocol"]["x402"]["FAIL"])
        self.assertEqual(self.measured["bazaar_ready"], counts["bazaar_header_ready"]["ready"])
        self.assertRegex(self.measured["index_sha256"], r"^[a-f0-9]{64}$")
        self.assertNotEqual(hashlib.sha256(raw).hexdigest(), self.measured["index_sha256"])


if __name__ == "__main__":
    unittest.main()
