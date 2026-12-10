#!/usr/bin/env python3
"""Unit tests for the unpaid SEP-2127 probe. No network."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import probe


class SelectionTests(unittest.TestCase):
    def test_templates_and_quotas(self):
        def row(protocol, ident, url):
            return {
                "protocol": protocol,
                "url": url,
                "source_id": ident,
                "source_file": "fixture",
                "source_label": "fixture",
                "url_evidence": "FILE_ON_MAIN",
            }

        pools = {
            "mcp": [row("mcp", "mcp-%03d" % n, "https://mcp-%d.example.net/mcp" % n) for n in range(1, 6)],
            "x402": [
                row("x402", "x402-001", "https://pay.example.net/v1/:id"),
                row("x402", "x402-002", "http://pay.example.net/v1"),
                row("x402", "x402-003", "https://user:pass@pay.example.net/v1"),
                row("x402", "x402-004", "https://pay.example.net/v1?token=abc"),
                row("x402", "x402-005", "https://pay.example.net/v1"),
            ],
            "mpp": [row("mpp", "mpp-001", "https://mpp.example.net/v1")],
        }
        selected, excluded, filled, available = probe.select_endpoints(pools, quotas=(("mcp", 3), ("x402", 3), ("mpp", 1)), target=5)
        self.assertEqual(len(selected), 5)
        self.assertEqual(filled["mcp"], 3)
        self.assertEqual(filled["x402"], 1)
        self.assertEqual(filled["mpp"], 1)
        self.assertEqual(available["x402"], 1)
        reasons = {item["reason"] for item in excluded}
        self.assertIn("non_concrete_path", reasons)
        self.assertIn("not_https", reasons)
        self.assertIn("credentials_or_fragment", reasons)
        self.assertIn("credential_query", reasons)
        self.assertTrue(all(probe.concrete_reason(item["url"])[0] for item in selected))

    def test_repo_files_yield_100_concrete_endpoints(self):
        pools = probe.load_targets(probe.REPO)
        pools["mpp"] = probe.load_mpp_index(probe.REPO)
        selected, _excluded, filled, available = probe.select_endpoints(pools)
        self.assertEqual(len(selected), 100)
        self.assertEqual(len({item["url"] for item in selected}), 100)
        self.assertGreaterEqual(available["mcp"], 45)
        self.assertGreaterEqual(available["x402"], 35)
        self.assertGreaterEqual(available["mpp"], 20)
        self.assertGreaterEqual(filled["mcp"], 45)
        self.assertGreaterEqual(filled["x402"], 35)
        self.assertGreaterEqual(filled["mpp"], 20)
        for item in selected:
            ok, why = probe.concrete_reason(item["url"])
            self.assertTrue(ok, item["url"] + " " + why)
            self.assertIn(item["protocol"], {"mcp", "x402", "mpp"})
            self.assertEqual(item["url_evidence"], "FILE_ON_MAIN")


class UrlTests(unittest.TestCase):
    def test_server_card_suffix(self):
        url, dropped = probe.server_card_url("https://host.example/mcp")
        self.assertEqual(url, "https://host.example/mcp/server-card")
        self.assertFalse(dropped)
        url, dropped = probe.server_card_url("https://host.example/mcp/")
        self.assertEqual(url, "https://host.example/mcp/server-card")
        url, dropped = probe.server_card_url("https://host.example/mcp/server-card?x=1")
        self.assertEqual(url, "https://host.example/mcp/server-card")
        self.assertTrue(dropped)
        url, _dropped = probe.server_card_url("https://host.example:8443/mcp")
        self.assertEqual(url, "https://host.example:8443/mcp/server-card")
        self.assertEqual(
            probe.origin_url("https://host.example:8443/mcp", probe.AI_CATALOG_PATH),
            "https://host.example:8443/.well-known/ai-catalog.json",
        )

    def test_jobs_skip_server_card_for_non_mcp(self):
        endpoints = [
            {
                "protocol": "x402",
                "url": "https://pay.example.net/v1",
                "source_id": "x402-001",
            },
            {
                "protocol": "mcp",
                "url": "https://mcp.example.net/mcp",
                "source_id": "mcp-001",
            },
        ]
        jobs = {job["url"]: job for job in probe.build_jobs(endpoints)}
        self.assertNotIn("https://pay.example.net/v1/server-card", jobs)
        self.assertIn("https://mcp.example.net/mcp/server-card", jobs)
        self.assertIn("https://pay.example.net/.well-known/ai-catalog.json", jobs)
        self.assertIn("https://pay.example.net/.well-known/mcp/server-card.json", jobs)
        self.assertIn("https://pay.example.net/.well-known/http-message-signatures-directory", jobs)
        card = jobs["https://mcp.example.net/mcp/server-card"]
        self.assertEqual(card["accept"], probe.ACCEPT_CARD)
        self.assertTrue(jobs["https://pay.example.net/v1"]["accept"].startswith("application/json"))


class HeaderTests(unittest.TestCase):
    def test_payment_value_is_hashed_not_stored(self):
        token = b"PAYEE_DO_NOT_COPY_12345"
        line = b"PAYMENT-REQUIRED: " + token + (b"B" * 8200)
        fields, _folding = probe.measure_fields([line])
        report = probe.payment_report(fields)
        blob = json.dumps(report)
        self.assertNotIn("PAYEE_DO_NOT_COPY_12345", blob)
        self.assertFalse(report["payment_required_value_stored"])
        self.assertGreater(report["payment_required_line_bytes"], 8192)
        self.assertGreater(report["payment_required_value_bytes"], 8192)
        self.assertEqual(report["payment_required_line_bytes"], len(line) + 2)

    def test_exact_8192_line_is_not_over(self):
        value = b"v" * 8172
        line = b"PAYMENT-REQUIRED: " + value
        self.assertEqual(len(line) + 2, 8192)
        report = probe.payment_report(probe.measure_fields([line])[0])
        self.assertEqual(report["payment_required_line_bytes"], 8192)
        self.assertFalse(report["payment_required_line_bytes"] > probe.TASK_LIMIT)
        longer = b"PAYMENT-REQUIRED: " + (b"v" * 8173)
        longer_report = probe.payment_report(probe.measure_fields([longer])[0])
        self.assertEqual(longer_report["payment_required_line_bytes"], 8193)
        self.assertEqual(probe.task_8192(402, False, False, True, False), "fail")
        self.assertEqual(probe.task_8192(200, False, False, False, False), "pass")
        self.assertIsNone(probe.task_8192(None, True, True, True, True))

    def test_authenticate_and_cookie_values_stay_out(self):
        token = "PAYEE_DO_NOT_COPY_99"
        lines = [
            ('WWW-Authenticate: Payment realm="r", amount="' + token + '"').encode(),
            b"Set-Cookie: session=SECRETCOOKIEVALUE",
            b"Access-Control-Expose-Headers: ETag, *",
            b"Access-Control-Allow-Origin: *",
        ]
        report = probe.header_report(probe.measure_fields(lines)[0], 402)
        blob = json.dumps(report)
        self.assertNotIn(token, blob)
        self.assertNotIn("SECRETCOOKIEVALUE", blob)
        self.assertFalse(report["selected_headers"]["www-authenticate"]["value_stored"])
        self.assertIn("Payment", report["www_authenticate_schemes"])
        self.assertIn("amount", report["selected_headers"]["www-authenticate"]["parameter_names"])
        self.assertTrue(report["expose_star"])
        self.assertTrue(report["expose_etag"])
        self.assertFalse(report["expose_payment_required"])
        self.assertTrue(report["set_cookie_present"])
        self.assertIsNone(probe.header_report([], None)["expose_present"])

    def test_request_is_get_without_signature_agent(self):
        raw = probe.build_request("https://host.example/mcp", probe.ACCEPT_RESOURCE)
        text = raw.decode("ascii")
        self.assertTrue(text.startswith("GET /mcp HTTP/1.1\r\n"))
        self.assertIn("User-Agent: " + probe.USER_AGENT, text)
        self.assertIn("X-Pilot-QA: 1", text)
        self.assertIn("Origin: https://example.com", text)
        self.assertNotIn("Signature-Agent:", text)
        self.assertNotIn("Authorization:", text)
        self.assertNotIn("PAYMENT-", text)
        self.assertNotIn("POST ", text)


class SpecNeedleTests(unittest.TestCase):
    def test_json_suffix_is_not_the_unsuffixed_path(self):
        body = b"see /.well-known/mcp/server-card.json and /.well-known/mcp/server-card next"
        hits = probe.needle_hits(body)
        self.assertEqual(hits["/.well-known/mcp/server-card.json"], 1)
        self.assertEqual(hits["/.well-known/mcp/server-card"], 1)
        self.assertEqual(hits["/.well-known/ai-catalog.json"], 0)


class FindingsTests(unittest.TestCase):
    def test_findings_stay_ascii(self):
        dataset = {
            "counts": {
                "endpoints": 1,
                "endpoints_resource_insufficient_evidence": 1,
                "role_resource": 1,
                "task_8192_pass": 0,
                "task_8192_fail": 0,
            },
            "selection": {"available_concrete": {"mcp": 1}, "filled": {"mcp": 1}, "excluded": []},
            "endpoint_target": 100,
            "run_gap": "insufficient-evidence",
            "source_files_commit": "abc",
            "started_at": "2026-12-10T00:00:00Z",
            "finished_at": "2026-12-10T00:01:00Z",
            "resource_status": {"None": 1},
            "protocol_resource_status": {"mcp:None": 1},
            "server_card_200": [],
            "ai_catalog_200": [],
            "deprecated_json_200": [],
            "legacy_card_200": [],
            "signature_agent_responses": [],
            "over_8192": [],
            "spec_fetches": [],
        }
        text = probe.render_findings(dataset)
        self.assertTrue(text.isascii())
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)
        self.assertIn("insufficient-evidence", text)
        self.assertIn("DEMAND", text)
        self.assertIn("FILE_ON_MAIN", text)
        self.assertIn("QA probes are demand: false", text)

    def test_sources_use_ascii_hyphens(self):
        root = Path(__file__).resolve().parent
        for name in ("probe.py", "test_probe.py", "README.md"):
            text = (root / name).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, name)
            self.assertNotIn("\u2013", text, name)
            self.assertTrue(text.isascii(), name)


class SummaryTests(unittest.TestCase):
    def test_catalog_summary_keeps_structure_only(self):
        body = json.dumps(
            {
                "specVersion": "1.0",
                "entries": [
                    {
                        "type": "application/mcp-server-card+json",
                        "url": "https://cards.example/mcp/server-card",
                        "data": {"payee": "DO_NOT_COPY_PAYEE"},
                    }
                ],
            }
        ).encode()
        summary = probe.summarize_json(body, ["ai_catalog"])
        blob = json.dumps(summary)
        self.assertNotIn("DO_NOT_COPY_PAYEE", blob)
        self.assertEqual(summary["entries_count"], 1)
        self.assertEqual(summary["mcp_server_card_entries"], 1)
        self.assertEqual(summary["sample_card_urls"], ["https://cards.example/mcp/server-card"])
        self.assertEqual(summary["json_schema_validation"], "not_run")


if __name__ == "__main__":
    unittest.main()
