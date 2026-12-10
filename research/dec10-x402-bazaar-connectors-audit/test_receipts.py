#!/usr/bin/env python3
"""Offline checks for the 2026-12-10 Bazaar and connector receipt."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECEIPT = HERE / "receipts" / "live-probe.json"
GAP = HERE / "GAP-LIST.md"
README = HERE / "README.md"
PROBE = HERE / "probe.py"
CLASSES = {"LIVE", "FILE_ON_MAIN", "PR-FILE", "ADMIT-ONLY", "source_claim", "DEMAND", "insufficient-evidence"}
ALLOW = {"search_resources", "validate_endpoint"}


class ReceiptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads(RECEIPT.read_text(encoding="ascii"))
        cls.gap = GAP.read_text(encoding="ascii")
        cls.readme = README.read_text(encoding="ascii")
        cls.files = [RECEIPT, GAP, README, PROBE]

    def test_ascii_and_contact(self):
        private_marker = "BEGIN " + "PRIVATE KEY"
        for path in self.files:
            text = path.read_text(encoding="ascii")
            self.assertNotIn("\u2013", text, path.name)
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn(private_marker, text, path.name)
            self.assertNotIn("sk_live", text, path.name)
        self.assertIn("contact@neomorphic.io", self.gap)
        self.assertEqual(self.receipt["contact"], "contact@neomorphic.io")

    def test_unpaid_boundary(self):
        self.assertIs(self.receipt["paid"], False)
        self.assertIs(self.receipt["proxy_tool_call_sent"], False)
        self.assertIs(self.receipt["demand_count"], False)
        self.assertIs(self.receipt["revenue_count"], False)
        self.assertEqual(self.receipt["tools_call_allowlist"], ["search_resources", "validate_endpoint"])
        for name in self.receipt["tools_call_sent"]:
            self.assertIn(name, ALLOW)
        for item in self.receipt["requests"]:
            self.assertIn(item["method"], {"GET", "HEAD", "OPTIONS", "POST"})
            if item["method"] == "POST":
                self.assertIn(item.get("rpc_method"), {"initialize", "notifications/initialized", "tools/list", "tools/call"})

    def test_gap_labels_and_locked_figures(self):
        sections = [block for block in self.gap.split("### G") if block[:1].isdigit()]
        self.assertGreaterEqual(len(sections), 12)
        for block in sections:
            self.assertIn("Evidence class:", block)
            first = block.split("Evidence class:", 1)[1].split("\n", 1)[0]
            self.assertTrue(any(name in first for name in CLASSES), first)
        self.assertIn(self.receipt["finished_at"], self.gap)
        self.assertIn(self.receipt["base"]["origin_main"]["stdout"], self.gap)
        http_page = next(
            item for item in self.receipt["discovery"]
            if item["original_url"].endswith("type=http&limit=20&offset=0")
        )
        self.assertEqual(http_page["discovery"]["pagination"]["total"], 48058)
        self.assertIn("48058", self.gap)
        payments = next(
            item for item in self.receipt["docs"]
            if item["original_url"] == "https://docs.cdp.coinbase.com/x402/buyer/mcp-payments.md"
        )
        self.assertEqual(payments["sha256"], "ba589a8cfa63a76ba9bd662df799f8893158443daa710c201153008c4c8b7bb5")
        self.assertIn(payments["sha256"], self.gap)
        self.assertIn("PR-FILE: none", self.gap)
        self.assertIn("insufficient-evidence", self.gap)

    def test_no_pull_request_instruction(self):
        self.assertIn("Do not open a pull request", self.readme)


if __name__ == "__main__":
    unittest.main()
