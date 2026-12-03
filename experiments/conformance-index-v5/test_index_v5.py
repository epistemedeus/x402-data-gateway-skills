#!/usr/bin/env python3
"""Checks for the 2026-12-03-v5 live conformance index."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "conformance-index" / "index-2026-12-03-v5.json"
REPORT = ROOT / "conformance-index" / "REPORT-v5.md"
PRIOR = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
COMMERCIAL = ROOT / "experiments" / "commercial-cors-audit-v1" / "results-2026-12-03.json"
RUNNER = Path(__file__).resolve().parent / "run_index_v5.py"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SURFACES = ("document.modelContext", "navigator.modelContext", "window.toolManager")
TOP_KEYS = (
    "artifact",
    "title",
    "contact",
    "posted",
    "verified_receipts_at_or_above_10_usd",
    "probe",
    "source_claims",
    "counts",
    "results",
    "webmcp_summary",
    "webmcp_survey",
    "mcp_initialize_summary",
    "commercial_cors",
    "new_live_targets",
    "inherited_targets",
)
ROW_KEYS = (
    "id",
    "protocol",
    "url",
    "status",
    "verdict",
    "dead_host",
    "http_request_version",
    "raw_payment_required_line_bytes",
    "payment_required_value_bytes",
    "payment_required_reconstructed_line_bytes",
    "full_response_header_bytes",
    "header_block_bytes",
    "paid",
    "tools_call",
    "payment_header_sent",
    "posted",
    "mcp_initialize",
    "findings",
    "source",
    "source_detail",
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def runner():
    spec = importlib.util.spec_from_file_location("conformance_index_v5_runner", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class IndexV5Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = load(INDEX)
        cls.prior = load(PRIOR)
        cls.commercial = load(COMMERCIAL)
        cls.report = REPORT.read_text(encoding="utf-8")
        cls.runner = runner()
        cls.results = cls.index["results"]
        cls.prior_urls = {row["url"] for row in cls.prior["results"]}
        cls.commercial_urls = [row["url"] for row in cls.commercial["endpoints"]]

    def test_scale_unique_live_targets(self):
        urls = [row["url"] for row in self.results]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertGreaterEqual(len(urls), 460)
        self.assertEqual(self.index["counts"]["targets"], len(urls))
        self.assertEqual(self.index["counts"]["http_status_observed"], len(urls))
        for row in self.results:
            self.assertIsInstance(row["status"], int, row["url"])
            self.assertFalse(row.get("dead_host"), row["url"])
            self.assertTrue(row["url"].startswith("https://"), row["url"])
        new_urls = [url for url in urls if url not in self.prior_urls]
        inherited = [url for url in urls if url in self.prior_urls]
        self.assertGreaterEqual(len(new_urls), 75)
        self.assertGreaterEqual(len(inherited), 280)
        self.assertEqual(self.index["new_live_targets"], len(new_urls))
        self.assertEqual(self.index["inherited_targets"], len(inherited))
        self.assertEqual(self.index["prior_artifact"], "2026-12-03-v4")

    def test_commercial_rows_are_folded_in(self):
        urls = {row["url"] for row in self.results}
        missing = [url for url in self.commercial_urls if url not in urls]
        self.assertEqual(missing, [])
        self.assertEqual(len(self.commercial_urls), 60)
        self.assertEqual(self.index["commercial_cors"]["source_rows"], 60)
        self.assertEqual(self.index["commercial_cors"]["folded"], 60)

    def test_schema_counts_and_probe_rules(self):
        for key in TOP_KEYS:
            self.assertIn(key, self.index)
        self.assertEqual(self.index["artifact"], "2026-12-03-v5")
        self.assertEqual(self.index["contact"], "contact@neomorphic.io")
        self.assertIs(self.index["posted"], False)
        self.assertEqual(self.index["verified_receipts_at_or_above_10_usd"], 0)
        probe = self.index["probe"]
        self.assertEqual(probe["research_method"], "x-twitter-agentic-research v1.7")
        self.assertEqual(probe["user_agent"], "NeomorphicConformanceIndexV5/1.0 (contact@neomorphic.io)")
        self.assertEqual(probe["qa_header"], "X-Pilot-QA: 1")
        self.assertEqual(probe["http_request_version"], "HTTP/1.1")
        self.assertIs(probe["paid"], False)
        self.assertIs(probe["tools_call"], False)
        self.assertIs(probe["payment_header_sent"], False)
        self.assertIs(probe["posted"], False)
        self.assertEqual(probe["verified_receipts_at_or_above_10_usd"], 0)
        self.assertIs(probe["qa_probes_are_customer_revenue"], False)
        self.assertIs(probe["qa_probes_count_as_outside_demand"], False)
        self.assertIs(probe["qa_probes_count_as_agent_traffic"], True)
        self.assertEqual(
            probe["dimensions"],
            ["x402", "mcp", "a2a", "storefront", "webmcp_detected", "browser_readable_402"],
        )
        self.assertEqual(
            probe["byte_accounting"],
            [
                "raw_payment_required_line_bytes",
                "payment_required_value_bytes",
                "full_response_header_bytes",
            ],
        )
        counts = self.index["counts"]
        self.assertEqual(counts["PASS"] + counts["WARN"] + counts["FAIL"], counts["targets"])
        protocol_total = 0
        for protocol, block in counts["by_protocol"].items():
            rows = [row for row in self.results if row["protocol"] == protocol]
            self.assertEqual(block["targets"], len(rows), protocol)
            for verdict in ("PASS", "WARN", "FAIL"):
                self.assertEqual(block[verdict], sum(1 for row in rows if row["verdict"] == verdict))
            protocol_total += block["targets"]
        self.assertEqual(protocol_total, counts["targets"])
        ids = [row["id"] for row in self.results]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_row_has_the_public_shape(self):
        for row in self.results:
            for key in ROW_KEYS:
                self.assertIn(key, row, row.get("url"))
            self.assertIn(row["verdict"], {"PASS", "WARN", "FAIL"})
            self.assertEqual(row["http_request_version"], "HTTP/1.1")
            self.assertIs(row["paid"], False)
            self.assertIs(row["tools_call"], False)
            self.assertIs(row["payment_header_sent"], False)
            self.assertIs(row["posted"], False)
            init = row["mcp_initialize"]
            self.assertIs(init.get("tools_call_sent"), False)
            self.assertIs(init.get("paid"), False)
            if init.get("attempted"):
                self.assertEqual(init.get("request_method"), "initialize")
                self.assertEqual(init.get("protocol_version_offered"), "2025-03-26")
                self.assertNotIn("tools/call", json.dumps(init))
                self.assertNotIn("tools/list", json.dumps(init))

    def test_three_way_header_byte_invariants(self):
        challenges = [row for row in self.results if row["status"] == 402]
        self.assertGreaterEqual(len(challenges), 80)
        with_line = 0
        for row in challenges:
            raw = row["raw_payment_required_line_bytes"]
            value = row["payment_required_value_bytes"]
            reconstructed = row["payment_required_reconstructed_line_bytes"]
            full = row["full_response_header_bytes"]
            self.assertEqual(row["payment_required_line_bytes"], raw, row["url"])
            if raw is None:
                self.assertIsNone(value, row["url"])
                self.assertIsNone(reconstructed, row["url"])
                self.assertIsInstance(full, int, row["url"])
                self.assertGreater(full, 0, row["url"])
                continue
            with_line += 1
            self.assertEqual(reconstructed, value + 20, row["url"])
            self.assertGreaterEqual(raw - value, 19, row["url"])
            self.assertLessEqual(raw - value, 24, row["url"])
            self.assertEqual(full, row["header_block_bytes"], row["url"])
            self.assertGreater(full, raw, row["url"])
        self.assertGreaterEqual(with_line, 60)
        ready = sum(1 for row in challenges if row.get("protocol") == "x402" and row.get("bazaar_header_ready") is True)
        bazaar = self.index["counts"]["bazaar_header_ready"]
        x402_402 = [row for row in challenges if row["protocol"] == "x402"]
        self.assertEqual(bazaar["http_402"], len(x402_402))
        self.assertEqual(bazaar["ready"], ready)

    def test_browser_cors_expose_math_on_every_402(self):
        challenges = [row for row in self.results if row["status"] == 402]
        summary = self.index["counts"]["browser_402"]
        self.assertEqual(summary["http_402"], len(challenges))
        exposable = 0
        readable = 0
        wildcard = 0
        for row in challenges:
            for key in (
                "browser_exposable_bazaar_header",
                "browser_readable_402",
                "expose_wildcard",
                "exposes_payment_required",
                "acao_covers_probe_origin",
                "bazaar_header_ready",
            ):
                self.assertIn(row[key], (True, False), row["url"])
            named = row["exposes_payment_required"] is True
            if row["expose_wildcard"] is True:
                wildcard += 1
                self.assertFalse(named, row["url"])
                self.assertFalse(row["browser_exposable_bazaar_header"], row["url"])
                self.assertFalse(row["browser_readable_402"], row["url"])
            self.assertIs(
                row["browser_exposable_bazaar_header"],
                bool(row["bazaar_header_ready"] and named),
                row["url"],
            )
            self.assertIs(
                row["browser_readable_402"],
                bool(named and row["acao_covers_probe_origin"]),
                row["url"],
            )
            if row["browser_exposable_bazaar_header"]:
                exposable += 1
            if row["browser_readable_402"]:
                readable += 1
        self.assertEqual(summary["browser_exposable_bazaar_header"], exposable)
        self.assertEqual(summary["browser_readable_402"], readable)
        self.assertEqual(summary["expose_wildcard"], wildcard)

    def test_browser_dimension_flags_wildcard_as_false(self):
        dimension = self.runner.browser_dimension
        wildcard = dimension(402, True, "*", "*")
        self.assertTrue(wildcard["expose_wildcard"])
        self.assertFalse(wildcard["exposes_payment_required"])
        self.assertFalse(wildcard["browser_exposable_bazaar_header"])
        self.assertFalse(wildcard["browser_readable_402"])
        mixed = dimension(402, True, "*, PAYMENT-REQUIRED", "https://example.com")
        self.assertTrue(mixed["expose_wildcard"])
        self.assertFalse(mixed["browser_exposable_bazaar_header"])
        self.assertFalse(mixed["browser_readable_402"])
        named = dimension(402, True, "PAYMENT-REQUIRED, PAYMENT-RESPONSE", "https://example.com")
        self.assertTrue(named["browser_exposable_bazaar_header"])
        self.assertTrue(named["browser_readable_402"])
        no_origin = dimension(402, True, "payment-required", None)
        self.assertTrue(no_origin["browser_exposable_bazaar_header"])
        self.assertFalse(no_origin["browser_readable_402"])
        not_bazaar = dimension(402, False, "PAYMENT-REQUIRED", "*")
        self.assertFalse(not_bazaar["browser_exposable_bazaar_header"])
        self.assertTrue(not_bazaar["browser_readable_402"])
        credentials = dimension(402, True, "PAYMENT-REQUIRED", "*", credentials=True)
        self.assertFalse(credentials["acao_covers_probe_origin"])
        self.assertFalse(credentials["browser_readable_402"])
        absent = dimension(200, True, "PAYMENT-REQUIRED", "*")
        self.assertIsNone(absent["browser_readable_402"])
        self.assertIsNone(absent["browser_exposable_bazaar_header"])

    def test_reconstructed_line_is_value_plus_20(self):
        line = b"PAYMENT-REQUIRED: {'ok':true}"
        header = b"HTTP/1.1 402 Payment Required\r\n" + line + b"\r\nX-Pilot: 1\r\n\r\n"
        accounted = self.runner.account_bytes([line], header)
        value = accounted["payment_required_value_bytes"]
        self.assertEqual(accounted["payment_required_reconstructed_line_bytes"], value + 20)
        self.assertEqual(accounted["raw_payment_required_line_bytes"], len(line) + 2)
        self.assertEqual(accounted["full_response_header_bytes"], len(header))
        self.assertGreater(accounted["full_response_header_bytes"], accounted["raw_payment_required_line_bytes"])
        self.assertNotIn(b"tools/call", self.runner.INIT_BODY)
        self.assertNotIn(b"tools/list", self.runner.INIT_BODY)
        self.assertIn(b"2025-03-26", self.runner.INIT_BODY)

    def test_source_claims_are_not_measured_counts(self):
        claims = self.index["source_claims"]
        pagination = claims["cdp_bazaar_pagination_total"]
        self.assertEqual(pagination["label"], "source_claim")
        self.assertEqual(pagination["field"], "pagination.total")
        self.assertIsInstance(pagination["value"], int)
        self.assertNotEqual(pagination["value"], self.index["counts"]["targets"])
        self.assertGreater(pagination["value"], self.index["counts"]["targets"])
        quality = claims["quality_fields"]
        self.assertEqual(quality["label"], "source_claim")
        self.assertIn("quality.l30DaysTotalCalls", quality["field"])
        self.assertIn("quality.lastCalledAt", quality["field"])
        blob = json.dumps(self.results)
        self.assertNotIn("l30DaysTotalCalls", blob)
        self.assertNotIn("l30DaysUniquePayers", blob)
        self.assertNotIn("pagination.total", blob)

    def test_webmcp_three_surfaces_and_layers(self):
        survey = self.index["webmcp_survey"]
        summary = self.index["webmcp_summary"]
        live = [item for item in survey if item.get("status") == 200 and not item.get("dead_host")]
        self.assertGreaterEqual(len(live), 20)
        self.assertEqual(summary["live_http_200"], len(live))
        self.assertEqual(summary["fetched"], len(survey))
        for item in survey:
            self.assertFalse(item.get("dead_host"))
            self.assertEqual(set(item["layers"]), {"inline", "mjs", "chunks", "markup"})
            for layer in ("inline", "mjs", "chunks", "markup"):
                for surface in SURFACES:
                    self.assertIn(item["layers"][layer][surface], (True, False))
            for name in item["surfaces_real_script"] + item["surfaces_docs_mention"]:
                self.assertIn(name, SURFACES)
            real = []
            for layer in ("inline", "mjs", "chunks"):
                for name in SURFACES:
                    if item["layers"][layer][name] and name not in real:
                        real.append(name)
            self.assertEqual(item["surfaces_real_script"], real)
            self.assertEqual(item["real_script"], bool(real))
            self.assertEqual(item["docs_mention_only"], bool(item["docs_mention"] and not item["real_script"]))
            if item["real_script"]:
                self.assertEqual(item["webmcp_detected"], "real_script")
            elif item["docs_mention"]:
                self.assertEqual(item["webmcp_detected"], "docs_mention")
            else:
                self.assertEqual(item["webmcp_detected"], "none")
        self.assertGreaterEqual(summary["layers_fetched"]["inline"], 1)
        self.assertGreaterEqual(
            summary["layers_fetched"]["mjs"] + summary["layers_fetched"]["chunks"],
            1,
        )

    def test_initialize_was_read_only(self):
        summary = self.index["mcp_initialize_summary"]
        self.assertGreaterEqual(summary["attempted"], 1)
        self.assertGreaterEqual(summary["accepted"], 1)
        self.assertEqual(summary["tools_call_sent"], 0)
        self.assertIs(summary["paid"], False)
        self.assertEqual(summary["offered_protocol_version"], "2025-03-26")
        self.assertEqual(summary["response_protocol_version"].get("2025-03-26"), summary["accepted"])

    def test_public_copy_has_no_dashes_or_other_emails(self):
        files = {
            "index": INDEX.read_text(encoding="utf-8"),
            "report": self.report,
            "runner": RUNNER.read_text(encoding="utf-8"),
            "test": Path(__file__).read_text(encoding="utf-8"),
        }
        for name, text in files.items():
            self.assertNotIn("\u2014", text, name)
            self.assertNotIn("\u2013", text, name)
            emails = set(EMAIL_RE.findall(text))
            self.assertTrue(emails <= {"contact@neomorphic.io"}, f"{name} emails {emails}")
            self.assertIn("contact@neomorphic.io", text)
        self.assertIn("Posted: false", self.report)
        self.assertIn("Verified receipts at or above 10 USD: 0.", self.report)
        self.assertIn("x-twitter-agentic-research v1.7", self.report)
        self.assertIn("source_claim", self.report)
        self.assertIn("browser_readable_402", self.report)
        self.assertIn("window.toolManager", self.report)
        self.assertIn(f"Targets: {self.index['counts']['targets']}.", self.report)
        self.assertIn(
            f"New unique live endpoints added beyond artifact 2026-12-03-v4: {self.index['new_live_targets']}.",
            self.report,
        )


if __name__ == "__main__":
    unittest.main()
