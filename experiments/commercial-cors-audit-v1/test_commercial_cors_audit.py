#!/usr/bin/env python3
"""Unit tests for the commercial x402 CORS audit. No network. No payments."""

from __future__ import annotations

import base64
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_commercial_cors_audit as audit

EM = chr(0x2014)
EN = chr(0x2013)
BANNED_KEYS = {
    "payto",
    "payee",
    "transactionhash",
    "txhash",
    "tx_hash",
    "settlementhash",
    "paid_receipt",
    "customer_revenue",
    "revenue_usd",
}


def header_wire(header, body=b""):
    status_line, field_lines = audit.split_header(header)
    code, reason = audit.parse_status(status_line)
    first, combined = audit.header_maps(field_lines)
    return {
        "url": "https://example.com/item",
        "final_url": "https://example.com/item",
        "method": "GET",
        "status": code,
        "reason": reason,
        "error": None,
        "status_line": status_line,
        "header_block": header,
        "field_lines": field_lines,
        "headers_first": first,
        "headers": combined,
        "body": body,
        "body_truncated": False,
        "body_incomplete": False,
        "redirect_hops": 0,
        "elapsed_ms": 3,
        "attempts": 1,
    }


def bazaar_document():
    return {
        "x402Version": 2,
        "accepts": [
            {
                "scheme": "exact",
                "network": "eip155:8453",
                "amount": "5000",
                "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
                "payTo": "0x0000000000000000000000000000000000000001",
            }
        ],
        "extensions": {
            "bazaar": {
                "info": {"input": {"type": "http"}},
                "schema": {"type": "object"},
            }
        },
    }


def row_from_get(vendor, url, measured, required=False, role="index_cohort"):
    kind = audit.classify_get(measured)
    return {
        "vendor": vendor,
        "role": role,
        "required_brand": required,
        "url": url,
        "browser_class": kind,
        "browser_silent_expose_fail": kind == "silent_expose_fail",
        "browser_can_read_payment_required": bool(
            kind == "expose_pass"
            and measured.get("exposes_payment_required")
            and measured.get("acao_covers_probe_origin")
        ),
        "in_headline_denominator": kind in {"silent_expose_fail", "expose_pass"},
        "get": measured,
        "options": {"status": 204, "attempts": 1},
        "manifest_url": "https://example.com/.well-known/x402",
    }


class MeasureTests(unittest.TestCase):
    def test_byte_counts_use_the_header_and_ignore_a_bazaar_body(self):
        payload = json.dumps(bazaar_document(), separators=(",", ":")).encode("utf-8")
        line = b"PAYMENT-REQUIRED: " + payload
        block = (
            b"HTTP/1.1 402 Payment Required\r\n"
            + line
            + b"\r\n"
            + b"Access-Control-Allow-Origin: *\r\n"
            + b"Access-Control-Expose-Headers: link, per-page, total\r\n"
            + b"\r\n"
        )
        body = json.dumps({"extensions": {"bazaar": {"info": {}, "schema": {}}}}).encode("utf-8")
        measured = audit.measure_wire(header_wire(block, body))
        self.assertEqual(measured["raw_payment_required_line_bytes"], len(line) + 2)
        self.assertEqual(measured["payment_required_value_bytes"], len(payload))
        self.assertEqual(measured["full_response_header_bytes"], len(block))
        self.assertEqual(measured["http_version"], "HTTP/1.1")
        self.assertEqual(measured["status"], 402)
        self.assertTrue(measured["bazaar_header_ready"])
        self.assertTrue(measured["extensions_bazaar"]["info"])
        self.assertTrue(measured["extensions_bazaar"]["schema"])
        self.assertEqual(measured["extensions_bazaar"]["header_source"], "payment-required")
        self.assertFalse(measured["exposes_payment_required"])
        self.assertFalse(measured["exposes_payment_response"])
        self.assertTrue(measured["acao_covers_probe_origin"])
        self.assertEqual(measured["listed_amount"], "5000")
        self.assertNotIn("payTo", measured)
        self.assertEqual(audit.classify_get(measured), "silent_expose_fail")

    def test_empty_header_object_is_not_bazaar_ready_when_the_body_is(self):
        block = (
            b"HTTP/1.1 402 Payment Required\r\n"
            b"PAYMENT-REQUIRED: {}\r\n"
            b"\r\n"
        )
        body = json.dumps(bazaar_document()).encode("utf-8")
        measured = audit.measure_wire(header_wire(block, body))
        self.assertFalse(measured["bazaar_header_ready"])
        self.assertEqual(measured["payment_required_value_bytes"], 2)
        self.assertEqual(audit.classify_get(measured), "bazaar_not_ready")

    def test_base64url_header_counts_as_bazaar_ready(self):
        raw = json.dumps(
            {"extensions": {"bazaar": {"info": {"ok": 1}, "schema": {"type": "object"}}}},
            separators=(",", ":"),
        ).encode("utf-8")
        token = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        line = b"PAYMENT-REQUIRED: " + token.encode("ascii")
        block = b"HTTP/1.1 402 Payment Required\r\n" + line + b"\r\n\r\n"
        measured = audit.measure_wire(header_wire(block))
        self.assertTrue(measured["bazaar_header_ready"])
        self.assertEqual(measured["payment_required_value_bytes"], len(token))
        self.assertEqual(measured["raw_payment_required_line_bytes"], len(line) + 2)

    def test_longest_payment_line_is_measured(self):
        short = b"PAYMENT-REQUIRED: {}"
        long = b"PAYMENT-REQUIRED: " + b"a" * 20
        block = b"HTTP/1.1 402 Payment Required\r\n" + short + b"\r\n" + long + b"\r\n\r\n"
        measured = audit.measure_wire(header_wire(block))
        self.assertEqual(measured["raw_payment_required_line_bytes"], len(long) + 2)
        self.assertFalse(measured["bazaar_header_ready"])

    def test_expose_names_are_case_insensitive_and_a_star_does_not_pass(self):
        ready = {"info": {"a": 1}, "schema": {"b": 2}}
        self.assertTrue(audit.bazaar_header_ready_value({"extensions": {"bazaar": ready}}))
        self.assertFalse(audit.bazaar_header_ready_value({"extensions": {"bazaar": {"info": [], "schema": {}}}}))
        named = audit.expose_info("Payment-Required, PAYMENT-RESPONSE")
        self.assertTrue(named["payment_required"])
        self.assertTrue(named["payment_response"])
        self.assertFalse(named["wildcard"])
        star = audit.expose_info("*")
        self.assertFalse(star["payment_required"])
        self.assertTrue(star["wildcard"])
        partial = audit.expose_info("link, per-page, total")
        self.assertFalse(partial["payment_required"])
        self.assertFalse(audit.allows_payment_signature("*"))
        self.assertTrue(audit.allows_payment_signature("content-type, payment-signature"))
        self.assertTrue(audit.acao_covers_probe("*"))
        self.assertTrue(audit.acao_covers_probe("https://example.com"))
        self.assertFalse(audit.acao_covers_probe("https://other.example"))
        self.assertFalse(audit.acao_covers_probe(None))

    def test_non_402_does_not_become_bazaar_ready(self):
        block = (
            b"HTTP/1.1 200 OK\r\n"
            b"PAYMENT-REQUIRED: {\"extensions\":{\"bazaar\":{\"info\":{},\"schema\":{}}}}\r\n"
            b"\r\n"
        )
        measured = audit.measure_wire(header_wire(block))
        self.assertIsNone(measured["bazaar_header_ready"])
        self.assertEqual(audit.classify_get(measured), "not_402")


class ManifestTests(unittest.TestCase):
    def manifest(self):
        return {
            "x402Version": 2,
            "items": [
                {
                    "identity": {"id": "extract"},
                    "resource": {
                        "url": "https://agents.samedaydesk.com/extract?url=https%3A%2F%2Fexample.com",
                        "routeTemplate": "/extract",
                        "iconUrl": "https://example.com/icon.svg",
                    },
                    "request": {
                        "url": "https://agents.samedaydesk.com/extract",
                        "exampleUrl": "https://agents.samedaydesk.com/extract?url=https%3A%2F%2Fexample.com",
                    },
                },
                {
                    "identity": {"id": "commerce_settlement-proof"},
                    "resource": {
                        "url": "https://agents.samedaydesk.com/commerce/settlement-proof?transactionHash=0xabc",
                        "routeTemplate": "/commerce/settlement-proof",
                    },
                    "request": {
                        "exampleUrl": "https://agents.samedaydesk.com/commerce/settlement-proof?transactionHash=0xabc",
                    },
                },
                {
                    "identity": {"id": "commerce_seller-integrity-audit"},
                    "resource": {
                        "url": "https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com",
                        "routeTemplate": "/commerce/seller-integrity-audit",
                    },
                    "request": {
                        "exampleUrl": "https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com",
                    },
                },
            ],
        }

    def test_pass_reference_is_the_published_query_complete_audit_url(self):
        selected = audit.select_pass_reference(self.manifest())
        self.assertEqual(
            selected["url"],
            "https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com",
        )
        self.assertEqual(selected["identity_id"], "commerce_seller-integrity-audit")
        self.assertIn("?", selected["url"])
        self.assertNotIn("transactionHash", selected["url"])
        declared = audit.declared_resource_urls(self.manifest())
        self.assertIn(selected["url"], declared)
        self.assertNotIn("https://example.com/icon.svg", declared)
        self.assertNotIn("https://agents.samedaydesk.com/extract", declared)
        self.assertGreaterEqual(selected["query_complete_url_count"], 3)

    def test_examples_list_counts_published_query_urls(self):
        payload = {
            "resources": [
                {"url": "https://crypto.apitoll.cloud/v1/crypto/price", "summary": "price"}
            ],
            "examples": [
                {"url": "https://crypto.apitoll.cloud/v1/crypto/price?coins=BTC%2CETH%2CSOL"}
            ],
        }
        declared = audit.declared_resource_urls(payload)
        self.assertEqual(
            declared,
            [
                "https://crypto.apitoll.cloud/v1/crypto/price",
                "https://crypto.apitoll.cloud/v1/crypto/price?coins=BTC%2CETH%2CSOL",
            ],
        )
        self.assertEqual(sum(1 for url in declared if audit.is_query_complete(url)), 1)
        self.assertIsNone(audit.select_pass_reference(payload)["url"])

    def test_selector_does_not_invent_a_query_string(self):
        payload = {
            "items": [
                {
                    "identity": {"id": "commerce_seller-integrity-audit"},
                    "resource": {
                        "url": "https://agents.samedaydesk.com/commerce/seller-integrity-audit",
                        "routeTemplate": "/commerce/seller-integrity-audit",
                    },
                    "request": {
                        "exampleUrl": "https://agents.samedaydesk.com/commerce/seller-integrity-audit",
                    },
                }
            ]
        }
        selected = audit.select_pass_reference(payload)
        self.assertIsNone(selected["url"])
        self.assertIn("no query", selected["error"])
        self.assertEqual(selected["query_complete_url_count"], 0)
        self.assertEqual(selected["declared_url_count"], 1)

    def test_manifest_score_stays_out_of_the_headline_denominator(self):
        self.assertEqual(audit.manifest_score(200, 2, None, False, None, True), "PASS")
        self.assertEqual(audit.manifest_score(200, 0, None, False, None, True), "WARN")
        self.assertEqual(audit.manifest_score(404, 0, None, False, None, False), "FAIL")
        self.assertEqual(audit.manifest_score(200, 4, None, True, None, True), "FAIL")
        silent = row_from_get(
            "Massive",
            "https://agent.massive.com/v2/reference/news",
            {
                "status": 402,
                "error": None,
                "dead_host": None,
                "bazaar_header_ready": True,
                "exposes_payment_required": False,
                "acao_covers_probe_origin": True,
                "access_control_allow_origin": "*",
                "http_version": "HTTP/1.1",
                "raw_payment_required_line_bytes": 30,
                "payment_required_value_bytes": 8,
                "full_response_header_bytes": 90,
            },
            required=True,
        )
        passed = row_from_get(
            "SameDayDesk",
            "https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET",
            {
                "status": 402,
                "error": None,
                "dead_host": None,
                "bazaar_header_ready": True,
                "exposes_payment_required": True,
                "acao_covers_probe_origin": True,
                "access_control_allow_origin": "*",
                "http_version": "HTTP/1.1",
                "raw_payment_required_line_bytes": 40,
                "payment_required_value_bytes": 12,
                "full_response_header_bytes": 100,
            },
            role="pass_reference",
        )
        other = row_from_get(
            "Nansen",
            "https://api.nansen.ai/api/v1/smart-money/netflow",
            {
                "status": 200,
                "error": None,
                "dead_host": None,
                "bazaar_header_ready": None,
                "exposes_payment_required": False,
                "acao_covers_probe_origin": False,
                "access_control_allow_origin": None,
                "http_version": "HTTP/1.1",
                "raw_payment_required_line_bytes": None,
                "payment_required_value_bytes": None,
                "full_response_header_bytes": 20,
            },
        )
        counts = audit.summarize_endpoints([silent, passed, other])
        self.assertEqual(counts["bazaar_ready"], 2)
        self.assertEqual(counts["silent_expose_fail"], 1)
        self.assertEqual(counts["expose_pass"], 1)
        self.assertEqual(counts["not_402"], 1)
        self.assertEqual(counts["silent_expose_fail_percent"], "50.0")
        self.assertEqual(counts["required_brand_bazaar_ready"], 1)
        self.assertEqual(counts["required_brand_silent_expose_fail"], 1)
        self.assertEqual(counts["silent_fail_with_allow_origin"], 1)
        self.assertIn("50.0 percent", audit.headline_sentence(counts))
        self.assertIn("1 of 2", audit.headline_sentence(counts))


class CohortAndRequestTests(unittest.TestCase):
    def test_percent_rounds_half_up(self):
        self.assertEqual(audit.percent_text(2, 3), "66.7")
        self.assertEqual(audit.percent_text(1, 3), "33.3")
        self.assertEqual(audit.percent_text(1, 6), "16.7")
        self.assertEqual(audit.percent_text(1, 8), "12.5")
        self.assertEqual(audit.percent_text(0, 4), "0.0")
        self.assertIsNone(audit.percent_text(1, 0))

    def test_cohort_keeps_index_402_commercial_urls_only(self):
        document = {
            "results": [
                {"protocol": "x402", "status": 402, "id": "m1", "url": "https://agent.massive.com/v2/reference/news"},
                {"protocol": "x402", "status": 200, "id": "m2", "url": "https://agent.massive.com/health"},
                {"protocol": "mcp", "status": 402, "id": "m3", "url": "https://agent.massive.com/mcp"},
                {"protocol": "x402", "status": 402, "id": "e", "url": "https://example.com/not-commercial"},
                {"protocol": "x402", "status": 402, "id": "b", "url": "https://search.agent.s.brave.app/res/v1/web/search?q=rust"},
            ]
        }
        rows = audit.cohort_from_index(document)
        urls = [row["url"] for row in rows]
        self.assertEqual(
            urls,
            [
                "https://search.agent.s.brave.app/res/v1/web/search?q=rust",
                "https://agent.massive.com/v2/reference/news",
            ],
        )
        self.assertTrue(all(row["index_status"] == 402 for row in rows))
        self.assertTrue(all(row["role"] == "index_cohort" for row in rows))
        vendors = {row["vendor"] for row in rows}
        self.assertEqual(vendors, {"Brave Search", "Massive"})

    def test_real_index_cohort_has_the_required_brands(self):
        document = json.loads(audit.default_index_path().read_text(encoding="utf-8"))
        rows = audit.cohort_from_index(document)
        self.assertGreaterEqual(len(rows), 25)
        vendors = {row["vendor"] for row in rows}
        for vendor in audit.REQUIRED_VENDORS:
            self.assertIn(vendor, vendors)
        seen = {(row.get("protocol"), row.get("status"), row.get("url")) for row in document["results"]}
        for row in rows:
            self.assertIn(("x402", 402, row["url"]), seen)
            host = urlsplit(row["url"]).hostname.lower()
            self.assertEqual(audit.VENDOR_BY_HOST[host], row["vendor"])

    def test_requests_are_http11_qa_and_unpaid(self):
        parsed = urlsplit("https://example.com/v1/search?q=rust")
        get_raw = audit.build_request("GET", parsed, False).decode("ascii")
        self.assertTrue(get_raw.startswith("GET /v1/search?q=rust HTTP/1.1\r\n"))
        self.assertIn("User-Agent: NeomorphicCommercialCorsAudit/1.0 (contact@neomorphic.io)\r\n", get_raw)
        self.assertIn("X-Pilot-QA: 1\r\n", get_raw)
        self.assertIn("Origin: https://example.com\r\n", get_raw)
        self.assertIn("Accept-Encoding: identity\r\n", get_raw)
        self.assertNotIn("payment-signature", get_raw.lower())
        self.assertNotIn("tools/call", get_raw)
        options = audit.build_request("OPTIONS", parsed, True).decode("ascii")
        self.assertTrue(options.startswith("OPTIONS /v1/search?q=rust HTTP/1.1\r\n"))
        self.assertIn("Access-Control-Request-Method: GET\r\n", options)
        self.assertIn("Access-Control-Request-Headers: payment-signature\r\n", options)
        self.assertNotIn("\r\nPayment-Signature:", options)
        self.assertNotIn("\r\nPAYMENT-SIGNATURE:", options)
        self.assertNotIn("\r\nX-PAYMENT:", options)
        self.assertNotIn("tools/call", options)

    def test_guard_rejects_non_public_targets_and_secrets(self):
        with self.assertRaises(audit.UsageError):
            audit.guard_url("http://example.com/item")
        with self.assertRaises(audit.UsageError):
            audit.guard_url("https://127.0.0.1/item")
        with self.assertRaises(audit.UsageError):
            audit.guard_url("https://10.1.2.3/item")
        with self.assertRaises(audit.UsageError):
            audit.guard_url("https://192.168.1.9/item")
        with self.assertRaises(audit.UsageError):
            audit.guard_url("https://user:secret@example.com/item")
        with self.assertRaises(audit.UsageError):
            audit.guard_url("https://example.com/item?token=abc")

    def test_public_copy_scrub(self):
        cleaned = audit.scrub_text("alpha " + EM + " beta " + EN + " " + "abuse" + "@" + "example.com")
        self.assertNotIn(EM, cleaned)
        self.assertNotIn(EN, cleaned)
        self.assertNotIn("abuse" + "@", cleaned.lower())
        self.assertIn("contact@neomorphic.io", cleaned)
        problems = audit.public_copy_problems("posted: false contact@neomorphic.io")
        self.assertEqual(problems, [])


class ReportAndSnapshotTests(unittest.TestCase):
    def test_report_links_the_action_and_states_posted_false(self):
        measured = {
            "status": 402,
            "error": None,
            "dead_host": None,
            "bazaar_header_ready": True,
            "exposes_payment_required": False,
            "acao_covers_probe_origin": True,
            "access_control_allow_origin": "*",
            "http_version": "HTTP/1.1",
            "raw_payment_required_line_bytes": 12,
            "payment_required_value_bytes": 4,
            "full_response_header_bytes": 40,
        }
        silent = row_from_get("Massive", "https://agent.massive.com/a", measured, required=True)
        ready = dict(measured)
        ready["exposes_payment_required"] = True
        passed = row_from_get(
            "SameDayDesk",
            "https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET",
            ready,
            role="pass_reference",
        )
        missed = dict(measured)
        missed["exposes_payment_required"] = False
        third = row_from_get("Apify", "https://agi.apify.com/a", missed, required=True)
        rows = [passed, silent, third]
        counts = audit.summarize_endpoints(rows)
        counts.update({"manifests": 1, "manifest_pass": 1, "manifest_warn": 0, "manifest_fail": 0})
        document = {
            "observed_on": "2026-12-03",
            "counts": counts,
            "headline": {"sentence": audit.headline_sentence(counts)},
            "index_input": {"path": "conformance-index/index-2026-12-03-v4.json", "sha256": "abc"},
            "probe": {"requests_sent": 3},
            "pass_reference_row": passed,
            "endpoints": rows,
            "manifests": [
                {
                    "host": "agents.samedaydesk.com",
                    "status": 200,
                    "http_version": "HTTP/1.1",
                    "declared_url_count": 2,
                    "query_complete_url_count": 2,
                    "manifest_score": "PASS",
                    "exposes_payment_required": True,
                    "url": "https://agents.samedaydesk.com/.well-known/x402",
                    "counts_toward_silent_fail_percent": False,
                }
            ],
        }
        report = audit.render_report(document)
        self.assertIn("posted: false", report)
        self.assertIn(audit.ACTION_URL, report)
        self.assertIn(audit.START_URL, report)
        self.assertIn("66.7 percent of Bazaar-ready commercial x402 APIs (2 of 3)", report)
        self.assertIn("x-twitter-agentic-research v1.6", report)
        self.assertIn("contact@neomorphic.io", report)
        self.assertIn("Manifest scores do not change the silent-fail percent.", report)
        self.assertIn("Verified receipts at or above 10 USD: 0.", report)
        self.assertEqual(audit.public_copy_problems(report), [])
        self.assertNotIn(EM, report)
        self.assertNotIn(EN, report)

    def test_snapshot_matches_the_live_contract(self):
        results_path = HERE / audit.RESULTS_NAME
        report_path = HERE / audit.REPORT_NAME
        self.assertTrue(results_path.is_file(), results_path)
        self.assertTrue(report_path.is_file(), report_path)
        raw = results_path.read_text(encoding="utf-8")
        report = report_path.read_text(encoding="utf-8")
        for label, text in ((results_path.name, raw), (report_path.name, report)):
            self.assertNotIn(EM, text, label)
            self.assertNotIn(EN, text, label)
            self.assertNotIn("\\" + "u2014", text, label)
            self.assertNotIn("\\" + "u2013", text, label)
            self.assertNotIn("abuse" + "@", text.lower(), label)
            emails = {item.lower() for item in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)}
            self.assertEqual(emails, {"contact@neomorphic.io"}, label)
        document = json.loads(raw)
        self.assertFalse(document["posted"])
        self.assertFalse(document["paid"])
        self.assertFalse(document["tools_call"])
        self.assertEqual(document["external_posts"], 0)
        self.assertEqual(document["verified_receipts_at_or_above_10_usd"], 0)
        self.assertFalse(document["qa_probes_are_customer_revenue"])
        self.assertTrue(document["qa_probes_count_as_agent_traffic"])
        self.assertEqual(document["research_method"], "x-twitter-agentic-research v1.6")
        self.assertEqual(document["probe"]["http_request_version"], "HTTP/1.1")
        self.assertEqual(document["probe"]["origin"], "https://example.com")
        self.assertEqual(document["probe"]["qa_header"], "X-Pilot-QA: 1")
        self.assertIn("contact@neomorphic.io", document["probe"]["user_agent"])
        self.assertFalse(document["probe"]["payment_header_sent"])
        self.assertTrue(document["probe"]["started_at"].startswith("2026-12-03"))
        self.assertGreaterEqual(len(document["endpoints"]), 26)
        keys = set()

        def walk(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    keys.add(str(key).lower())
                    walk(item)
            elif isinstance(value, list):
                for item in value:
                    walk(item)

        walk(document)
        self.assertTrue(keys.isdisjoint(BANNED_KEYS))
        counts = audit.summarize_endpoints(document["endpoints"])
        self.assertEqual(document["headline"]["bazaar_ready"], counts["bazaar_ready"])
        self.assertEqual(document["headline"]["silent_expose_fail"], counts["silent_expose_fail"])
        self.assertEqual(document["headline"]["silent_expose_fail_percent"], counts["silent_expose_fail_percent"])
        self.assertGreaterEqual(counts["bazaar_ready"], 25)
        self.assertGreaterEqual(document["counts"]["http_402"], 25)
        self.assertIn(document["headline"]["sentence"], report)
        self.assertIn("posted: false", report)
        self.assertIn(audit.ACTION_URL, report)
        self.assertIn(audit.START_URL, report)
        self.assertTrue(all(item["counts_toward_silent_fail_percent"] is False for item in document["manifests"]))
        vendors = {row["vendor"] for row in document["endpoints"]}
        for vendor in audit.REQUIRED_VENDORS:
            self.assertIn(vendor, vendors)
        reference = document["pass_reference"]
        self.assertIsNotNone(reference)
        self.assertTrue(reference["verified_pass"])
        self.assertEqual(reference["http_status"], 402)
        self.assertTrue(reference["bazaar_header_ready"])
        self.assertTrue(reference["exposes_payment_required"])
        self.assertFalse(reference["browser_silent_expose_fail"])
        self.assertIn("seller-integrity-audit", reference["url"])
        self.assertIn("?", reference["url"])
        self.assertTrue(reference["url"].startswith("https://agents.samedaydesk.com/"))
        matched = [
            row for row in document["endpoints"]
            if row["role"] == "pass_reference"
        ]
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["url"], reference["url"])
        self.assertFalse(matched[0]["paid"])
        self.assertFalse(matched[0]["tools_call"])
        self.assertFalse(matched[0]["payment_header_sent"])
        live_402 = 0
        for row in document["endpoints"]:
            self.assertFalse(row["paid"])
            self.assertFalse(row["tools_call"])
            self.assertFalse(row["payment_header_sent"])
            self.assertTrue(row["url"].startswith("https://"))
            measured = row["get"]
            if measured.get("status") is not None:
                self.assertTrue(str(measured.get("http_version") or "").startswith("HTTP/"))
            raw_line = measured.get("raw_payment_required_line_bytes")
            if raw_line is not None:
                self.assertIsInstance(measured.get("payment_required_value_bytes"), int)
                self.assertGreaterEqual(measured.get("full_response_header_bytes"), raw_line)
                self.assertLessEqual(measured.get("payment_required_value_bytes"), raw_line)
            if measured.get("bazaar_header_ready") is True:
                self.assertTrue(measured["extensions_bazaar"]["info"])
                self.assertTrue(measured["extensions_bazaar"]["schema"])
            self.assertEqual(row["browser_silent_expose_fail"], row["browser_class"] == "silent_expose_fail")
            if measured.get("status") == 402 and not measured.get("error") and not measured.get("dead_host"):
                live_402 += 1
        self.assertGreaterEqual(live_402, 25)
        self.assertEqual(document["counts"]["http_402"], live_402)


class SourceCopyTests(unittest.TestCase):
    def test_experiment_files_have_no_em_or_en_dash(self):
        paths = [path for path in HERE.iterdir() if path.suffix in {".py", ".md", ".json"}]
        self.assertGreaterEqual(len(paths), 2)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn(EM, text, path.name)
            self.assertNotIn(EN, text, path.name)
            self.assertNotIn("\\" + "u2014", text, path.name)
            self.assertNotIn("\\" + "u2013", text, path.name)
            self.assertNotIn("abuse" + "@", text.lower(), path.name)


if __name__ == "__main__":
    unittest.main()
