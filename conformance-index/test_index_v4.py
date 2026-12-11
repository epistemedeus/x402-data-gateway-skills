#!/usr/bin/env python3
"""Checks for the 2026-12-03-v4 conformance index and cohort v3 packet."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
MARKDOWN = ROOT / "conformance-index" / "INDEX-2026-12-03-V4.md"
PRIOR = ROOT / "conformance-index" / "index-2026-12-03-v3.json"
REPORT = ROOT / "research" / "x-cohort-v3" / "REPORT.md"
CARDS = ROOT / "research" / "x-cohort-v3" / "cards.json"
REQUIRED_CARD_FIELDS = (
    "id",
    "lane",
    "evidence_tier",
    "observed_at_utc",
    "x_or_github_source",
    "primary_wire_check",
    "pilot_integration_target",
    "concrete_next_build",
    "tangible_72h_feedback_metric",
)
FORBIDDEN = ("\u2014", "\u2013", "abuse@", "Neomorphic" + " LLC")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class IndexV4Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = load(INDEX)
        cls.prior = load(PRIOR)
        cls.cards = load(CARDS)
        cls.markdown = MARKDOWN.read_text(encoding="utf-8")
        cls.report = REPORT.read_text(encoding="utf-8")
        cls.results = cls.index["results"]
        cls.prior_urls = {row["url"] for row in cls.prior["results"]}

    def test_public_copy_has_no_forbidden_strings(self):
        files = {
            "index": INDEX.read_text(encoding="utf-8"),
            "markdown": self.markdown,
            "report": self.report,
            "cards": CARDS.read_text(encoding="utf-8"),
        }
        for name, text in files.items():
            for token in FORBIDDEN:
                self.assertNotIn(token, text, f"{name} contains {token!r}")
            self.assertIn("contact@neomorphic.io", text)

    def test_scale_and_new_endpoints(self):
        urls = [row["url"] for row in self.results]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertGreaterEqual(len(urls), 325)
        observed = [row for row in self.results if row.get("status") is not None]
        self.assertGreaterEqual(len(observed), 325)
        self.assertEqual(self.index["counts"]["targets"], len(urls))
        self.assertEqual(self.index["counts"]["http_status_observed"], len(observed))
        new_urls = [url for url in urls if url not in self.prior_urls]
        self.assertGreaterEqual(len(new_urls), 75)
        self.assertEqual(self.index["new_live_targets"], len(new_urls))
        self.assertGreaterEqual(len(self.prior_urls & set(urls)), 250)

    def test_counts_match_rows(self):
        counts = self.index["counts"]
        self.assertEqual(counts["PASS"] + counts["WARN"] + counts["FAIL"], counts["targets"])
        protocol_total = 0
        for protocol, block in counts["by_protocol"].items():
            rows = [row for row in self.results if row["protocol"] == protocol]
            self.assertEqual(block["targets"], len(rows))
            self.assertEqual(block["PASS"], sum(1 for row in rows if row["verdict"] == "PASS"))
            self.assertEqual(block["WARN"], sum(1 for row in rows if row["verdict"] == "WARN"))
            self.assertEqual(block["FAIL"], sum(1 for row in rows if row["verdict"] == "FAIL"))
            protocol_total += block["targets"]
        self.assertEqual(protocol_total, counts["targets"])

    def test_probe_rules(self):
        probe = self.index["probe"]
        self.assertEqual(probe["research_method"], "x-twitter-agentic-research v1.5")
        self.assertEqual(probe["qa_header"], "X-Pilot-QA: 1")
        self.assertFalse(probe["paid"])
        self.assertFalse(probe["tools_call"])
        self.assertEqual(probe["verified_receipts_at_or_above_10_usd"], 0)
        self.assertEqual(probe["usdc_base"]["decimals"], 6)
        self.assertEqual(
            probe["dimensions"],
            ["x402", "mcp", "a2a", "storefront", "webmcp_detected"],
        )
        self.assertIn("raw_payment_required_line_bytes", probe["byte_accounting"])
        self.assertIn("payment_required_value_bytes", probe["byte_accounting"])
        self.assertIn("full_response_header_bytes", probe["byte_accounting"])
        self.assertIn("Lane A is Validated Core", probe["lane_frame"])

    def test_no_payment_or_tool_call_was_sent(self):
        for row in self.results:
            init = row.get("mcp_initialize") or {}
            self.assertFalse(init.get("tools_call_sent"))
            self.assertFalse(init.get("paid"))
            if init.get("attempted"):
                self.assertEqual(init.get("request_method"), "initialize")
                self.assertEqual(init.get("protocol_version_offered"), "2025-03-26")
                self.assertNotIn("tools/call", json.dumps(init))

    def test_initialize_scores_spec_servers(self):
        summary = self.index["mcp_initialize_summary"]
        self.assertGreaterEqual(summary["attempted"], 1)
        self.assertGreaterEqual(summary["accepted"], 1)
        self.assertEqual(summary["tools_call_sent"], 0)
        self.assertEqual(summary["response_protocol_version"].get("2025-03-26"), summary["accepted"])
        accepted = [
            row for row in self.results
            if (row.get("mcp_initialize") or {}).get("outcome") == "accepted"
        ]
        self.assertTrue(accepted)
        self.assertTrue(any(row["url"] == "https://0miss.ai/mcp" and row["verdict"] == "PASS" for row in accepted))

    def test_header_bytes_and_bazaar(self):
        challenges = [row for row in self.results if row["protocol"] == "x402" and row.get("status") == 402]
        self.assertGreaterEqual(len(challenges), 50)
        ready = 0
        with_line = 0
        for row in challenges:
            self.assertIn("raw_payment_required_line_bytes", row)
            self.assertIn("payment_required_value_bytes", row)
            self.assertIn("full_response_header_bytes", row)
            if row.get("raw_payment_required_line_bytes") is not None:
                with_line += 1
                self.assertIsInstance(row.get("payment_required_value_bytes"), int, row["url"])
                self.assertIsInstance(row.get("full_response_header_bytes"), int, row["url"])
            self.assertIn(row.get("bazaar_header_ready"), (True, False))
            if row.get("bazaar_header_ready") is True:
                ready += 1
                bazaar = row.get("extensions_bazaar") or {}
                self.assertTrue(bazaar.get("info"))
                self.assertTrue(bazaar.get("schema"))
        self.assertGreaterEqual(with_line, 100)
        self.assertEqual(self.index["counts"]["bazaar_header_ready"]["http_402"], len(challenges))
        self.assertEqual(self.index["counts"]["bazaar_header_ready"]["ready"], ready)
        manifests = self.index["x402_manifest_summary"]
        self.assertGreaterEqual(manifests["http_200"], 1)
        self.assertGreaterEqual(manifests["query_complete_urls_retained"], 1)
        self.assertEqual(
            manifests["query_complete_402_bazaar_ready"],
            manifests["query_complete_urls_retained"],
        )
        nansen = next(row for row in challenges if row["url"] == "https://api.nansen.ai/api/v1/smart-money/netflow")
        self.assertEqual(nansen["verdict"], "PASS")
        self.assertEqual(nansen["challenge"]["amount"], "50000")
        self.assertEqual(nansen["challenge"]["network"], "eip155:8453")
        self.assertTrue(nansen["bazaar_header_ready"])

    def test_webmcp_dimension(self):
        survey = self.index["webmcp_survey"]
        live = [item for item in survey if item.get("status") == 200 and not item.get("dead_host")]
        self.assertGreaterEqual(len(live), 60)
        kinds = set()
        document_only = 0
        both = 0
        navigator_only = 0
        for item in live:
            self.assertIn("document_model_context", item)
            self.assertIn("navigator_model_context", item)
            self.assertIn(item["webmcp_detected"], {"none", "canonical_document", "deprecated_navigator", "both"})
            kinds.add(item["webmcp_detected"])
            if item["document_model_context"] and not item["navigator_model_context"]:
                document_only += 1
                self.assertEqual(item["webmcp_detected"], "canonical_document")
            if item["navigator_model_context"] and not item["document_model_context"]:
                navigator_only += 1
                self.assertEqual(item["webmcp_detected"], "deprecated_navigator")
            if item["document_model_context"] and item["navigator_model_context"]:
                both += 1
                self.assertEqual(item["webmcp_detected"], "both")
        self.assertGreaterEqual(document_only, 1)
        self.assertGreaterEqual(both, 1)
        self.assertIn("canonical_document", kinds)
        self.assertIn("both", kinds)
        laso = next(item for item in live if item["url"] == "https://laso.finance/")
        self.assertEqual(laso["webmcp_detected"], "both")
        summary = self.index["webmcp_summary"]
        self.assertEqual(summary["live_http_200"], len(live))
        self.assertEqual(summary["canonical_document"], document_only)
        self.assertEqual(summary["both"], both)
        self.assertEqual(summary["deprecated_navigator"], navigator_only)
        self.assertIn("webmcp_detected", self.markdown)

    def test_filters(self):
        for row in self.results:
            self.assertFalse(row.get("dead_host"))
            lowered = row["url"].lower()
            self.assertNotIn("/photo/", lowered)
            self.assertNotIn("/video/", lowered)
            self.assertNotIn("pic.x.com", lowered)
            self.assertNotIn("twimg.com", lowered)
        self.assertEqual(self.index["verified_receipts_at_or_above_10_usd"] if "verified_receipts_at_or_above_10_usd" in self.index else self.index["probe"]["verified_receipts_at_or_above_10_usd"], 0)

    def test_markdown_matches_counts(self):
        counts = self.index["counts"]
        self.assertIn(f"Targets: {counts['targets']}.", self.markdown)
        self.assertIn(f"New unique live endpoints added beyond the 254 in artifact 2026-12-03-v3: {self.index['new_live_targets']}.", self.markdown)
        self.assertIn("Verified receipts at or above 10 USD: 0.", self.markdown)
        self.assertIn("x-twitter-agentic-research v1.5", self.markdown)
        self.assertIn("protocolVersion 2025-03-26", self.markdown)

    def test_cards(self):
        cards = self.cards["cards"]
        self.assertEqual(len(cards), 12)
        self.assertEqual(self.cards["verified_receipts_at_or_above_10_usd"], 0)
        self.assertEqual(self.cards["research_method"], "x-twitter-agentic-research v1.5")
        lanes = {card["lane"] for card in cards}
        self.assertEqual(lanes, {"A", "B"})
        self.assertEqual(sum(1 for card in cards if card["lane"] == "A"), 8)
        self.assertEqual(sum(1 for card in cards if card["lane"] == "B"), 4)
        ids = [card["id"] for card in cards]
        self.assertEqual(len(ids), len(set(ids)))
        for card in cards:
            for field in REQUIRED_CARD_FIELDS:
                self.assertTrue(card.get(field), f"{card.get('id')} missing {field}")
            self.assertIn(card["evidence_tier"], (1, 2, 3))
            self.assertTrue(card["observed_at_utc"].startswith("2026-12-03T"))
            self.assertTrue(card["primary_wire_check"].startswith("https://"))
            self.assertTrue(card["x_or_github_source"].startswith("https://"))
        self.assertIn("Verified receipts at or above 10 USD: 0.", self.report)
        self.assertIn("document.modelContext", self.report)
        self.assertIn("navigator.modelContext", self.report)


if __name__ == "__main__":
    unittest.main()
