#!/usr/bin/env python3
"""Checks for the 2026-12-03-v5 live conformance index."""

from __future__ import annotations

import hashlib
import importlib.util
import ipaddress
import json
import re
import unittest
from unittest import mock
from urllib.parse import urlsplit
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
    "evidence",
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
    "input_url_in_v4",
    "final_url_id",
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

    def test_snapshot_url_identities_and_cohorts(self):
        evidence = self.index["evidence"]
        self.assertEqual(evidence["kind"], "historical_snapshot")
        self.assertEqual(evidence["public_projection_version"], 1)
        self.assertEqual(evidence["distinct_input_urls"], 905)
        self.assertEqual(evidence["distinct_final_urls"], 902)
        self.assertEqual(len(self.results), 905)
        self.assertEqual(len({row["id"] for row in self.results}), 905)
        self.assertEqual({row["final_url_id"] for row in self.results}, set(range(1, 903)))
        self.assertEqual(len({row["url"] for row in self.results}), 900)
        self.assertEqual(len({row["final_url"] for row in self.results}), 897)
        self.assertEqual(evidence["distinct_public_input_urls"], 900)
        self.assertEqual(evidence["distinct_public_final_urls"], 897)
        self.assertEqual(self.index["counts"]["http_status_observed"], 905)
        self.assertEqual([self.index["counts"][key] for key in ("PASS", "WARN", "FAIL")], [392, 165, 348])
        self.assertEqual(evidence["browser_readable_402"], "response_header_screen")
        self.assertEqual(evidence["webmcp_detected"], "lexical_script_and_markup_screen")
        for row in self.results:
            self.assertIsInstance(row["status"], int, row["id"])
            self.assertFalse(row.get("dead_host"), row["id"])
            self.assertTrue(row["url"].startswith("https://"), row["id"])
        self.assertEqual(sum(row["input_url_in_v4"] for row in self.results), 384)
        self.assertEqual(self.index["new_live_targets"], 521)
        self.assertEqual(self.index["inherited_targets"], 384)
        self.assertEqual(self.index["prior_artifact"], "2026-12-03-v4")
        cohorts = [
            [row["id"], row["commercial_cors"], row["retained_from_v4"], row["input_url_in_v4"]]
            for row in self.results
        ]
        self.assertEqual(
            hashlib.sha256(json.dumps(cohorts, separators=(",", ":")).encode()).hexdigest(),
            "41f2fd23da6aef9132200ae865d3c4e5e8512f57b714fe16a37fdf5449e6df76",
        )

    def test_commercial_rows_are_folded_in(self):
        urls = {row["url"] for row in self.results if row["commercial_cors"]}
        self.assertEqual(urls, {self.runner.public_url(url) for url in self.commercial_urls})
        self.assertEqual(sum(row["commercial_cors"] for row in self.results), 60)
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
        self.assertEqual(summary["attempted"], 194)
        self.assertEqual(summary["parsed_offered_version_matches"], 73)
        self.assertNotIn("verified_initialize_results", summary)
        self.assertNotIn("accepted", summary["outcomes"])
        matched = [row["mcp_initialize"] for row in self.results
                   if row["mcp_initialize"].get("outcome") == self.runner.HISTORICAL_INIT_MATCH]
        self.assertEqual(len(matched), 73)
        self.assertTrue(all(init["status"] == 200 for init in matched))
        self.assertEqual(summary["tools_call_sent"], 0)
        self.assertIs(summary["paid"], False)
        self.assertEqual(summary["offered_protocol_version"], "2025-03-26")
        self.assertEqual(summary["response_protocol_version"].get("2025-03-26"), summary["parsed_offered_version_matches"])

    def test_initialize_requires_a_same_origin_eligible_get(self):
        r = self.runner
        url = "https://endpoint.example/mcp"
        spec = {"protocol": "mcp", "url": url, "force_initialize": True}
        base = {"status": 200, "final_url": url}
        self.assertEqual(r.initialize_trigger(spec, base), "registry_streamable_http")
        self.assertEqual(
            r.initialize_trigger(spec, {**base, "status": 405, "allow": "POST"}),
            "get_405_allow_post",
        )
        for changes in (
            {"status": 401}, {"status": 403}, {"status": 405}, {"status": 502},
            {"final_url": "https://other.example/mcp"}, {"error": "redirect limit"},
        ):
            with self.subTest(changes=changes):
                self.assertIsNone(r.initialize_trigger(spec, {**base, **changes}))
        self.assertIsNone(r.initialize_trigger({**spec, "force_initialize": False},
            {**base, "content_type": "text/event-stream"}))
        self.assertIn(r.INIT_BODY, r.build_request("POST", urlsplit(url), r.INIT_BODY))
        with self.assertRaises(r.UsageError):
            r.build_request("POST", urlsplit(url))

    def test_initialize_acceptance_and_public_error_projection(self):
        r = self.runner
        wire = {"headers": {}}
        result = {"protocolVersion": r.INIT_PROTOCOL, "capabilities": {},
                  "serverInfo": {"name": "fixture", "version": "1"}}
        envelope = {"jsonrpc": "2.0", "id": r.INIT_ID, "result": result}
        with mock.patch.object(r, "fetch", return_value=wire) as fetch, mock.patch.object(r, "measure") as measure:
            cases = (
                (200, envelope, "accepted"),
                (401, envelope, "http_error"),
                (200, {"result": result}, "http_error"),
                (200, {**envelope, "id": 99}, "http_error"),
                (200, {**envelope, "id": True}, "http_error"),
                (200, {**envelope, "error": {}}, "http_error"),
                (200, {**envelope, "result": {"protocolVersion": r.INIT_PROTOCOL}}, "http_error"),
                (200, {"jsonrpc": "2.0", "id": r.INIT_ID, "error": {"code": -32600,
                   "message": "producer detail"}}, "jsonrpc_error"),
            )
            for status, body, expected in cases:
                with self.subTest(status=status, expected=expected):
                    measure.return_value = {"status": status, "body": json.dumps(body).encode()}
                    observed = r.post_initialize("https://endpoint.example/mcp", 1)
                    self.assertEqual(observed["outcome"], expected)
                    self.assertEqual(fetch.call_args.kwargs["attempts"], 1)
                    self.assertEqual(fetch.call_args.kwargs["follow"], 0)
                    self.assertEqual(fetch.call_args.kwargs["body"], r.INIT_BODY)
                    self.assertNotIn("producer detail", json.dumps(observed))
        self.assertIsNone(r.challenge_view({"resource": {"url": "https://fixture.example/path"}},
                                           {}, [])["resource_url"])

    def test_wire_dials_vetted_addresses_and_keeps_tls_hostname(self):
        r = self.runner
        address = ipaddress.ip_address("93.184.216.34")
        url = "https://endpoint.example/mcp"
        with mock.patch.object(r, "lookup_ips", return_value=[address]), \
             mock.patch.object(r.socket, "create_connection") as connect, \
             mock.patch.object(r.ssl, "create_default_context") as tls:
            sock = connect.return_value
            tls.return_value.wrap_socket.return_value = sock
            sock.recv.return_value = b"HTTP/1.1 204 No Content\r\nContent-Length: 0\r\n\r\n"
            self.assertEqual(r.fetch_once("GET", url, 1, 0)["status"], 204)
            connect.assert_called_once_with((str(address), 443), timeout=1)
            tls.return_value.wrap_socket.assert_called_once_with(sock, server_hostname="endpoint.example")
        with mock.patch.object(r, "lookup_ips", return_value=[ipaddress.ip_address("224.0.0.1")]), \
             mock.patch.object(r.socket, "create_connection") as connect:
            self.assertIn("non-public", r.fetch_once("GET", url, 1, 0)["error"])
            connect.assert_not_called()

    def test_public_url_strips_secrets_refuses_malformed_input_and_recovers(self):
        public = self.runner.public_url
        target = "https://example.test:8443/mcp"
        authority = "fixture:fake" + chr(64) + "example.test:8443"
        self.assertEqual(public(f"https://{authority}/mcp?a=fake#fake"), target)
        for url in (
            "http://example.test/mcp", "https://example.test:bad/mcp", "https://[bad/mcp",
            "https://example.test/\\@example.test/mcp", "https://example.test/%0amcp",
            "https://example.test/fixture%40example.test/mcp",
        ):
            with self.subTest(url=url):
                self.assertIsNone(public(url))
        self.assertEqual(public(target), target)

    def test_projection_drops_remote_text_and_preserves_meaningful_shapes(self):
        r = self.runner
        marker = "fixture-private-marker"
        authority = f"{marker}:fake" + chr(64) + "example.test"
        raw_url = f"https://{authority}/mcp?opaque={marker}#{marker}"
        other_url = f"https://example.test/mcp?opaque=another&value={marker}"
        row = {
            "id": "mcp-001", "url": raw_url, "final_url": raw_url, "protocol": "mcp",
            "status": 200, "verdict": "PASS", "reason": marker, "error": marker,
            "content_type": marker, "allow": f"POST, {marker}", "access_control_allow_origin": raw_url,
            "registry_name": marker, "registry_version": marker, "source_detail": marker,
            "challenge": {"resource_url": f"https://{marker}.test/", "accepts_count": 1,
                          "amount": marker, "bazaar_input_method": marker},
            "documents": [{"path": "/AUTH.md", "url": raw_url, "error": marker, "status": None}],
            "findings": [{"code": "initialize_rejected", "severity": "warning", "message": marker,
                          "unit_code": marker}],
            "mcp_initialize": {"attempted": True, "outcome": "accepted", "post_url": raw_url,
                               "server_name": marker, "error": marker,
                               "response_protocol_version": r.INIT_PROTOCOL},
        }
        survey = {**self.index["webmcp_survey"][0], "url": raw_url, "final_url": raw_url, "error": marker}
        original = {
            **self.index, "results": [row, {**row, "id": "mcp-002", "url": other_url, "final_url": other_url}],
            "commercial_cors": {"urls": [raw_url], "source_rows": 1, "folded": 1},
            "units_catalog": {"url": raw_url, "error": marker},
            "filtered_not_live": [{"url": raw_url, "detail": marker}],
            "filtered_dead_hosts": [{"url": raw_url, "detail": marker}],
            "webmcp_survey": [survey],
            "failure_modes": [{"code": "initialize_rejected", "count": 2, "example_url": raw_url,
                               "example_protocol": "mcp", "message": marker, "fix_command": marker}],
        }
        historical = r.project_public_document(original, {raw_url}, historical=True)
        projected = historical["results"][0]
        self.assertEqual(projected["url"], "https://example.test/mcp")
        self.assertEqual(projected["url"], historical["results"][1]["url"])
        self.assertNotEqual(projected["final_url_id"], historical["results"][1]["final_url_id"])
        self.assertEqual(projected["documents"][0]["url"], projected["url"])
        self.assertTrue(projected["documents"][0]["transport_error_observed"])
        self.assertEqual(projected["mcp_initialize"]["post_url"], projected["url"])
        self.assertEqual(projected["challenge"]["accepts_count"], 1)
        self.assertIs(projected["challenge"]["amount_present"], True)
        self.assertEqual(projected["findings"], [{"code": "initialize_rejected", "severity": "warning"}])
        self.assertEqual(projected["allow"], "POST")
        self.assertEqual(projected["content_type"], "other")
        self.assertEqual(historical["mcp_initialize_summary"]["parsed_offered_version_matches"], 2)
        self.assertNotIn(marker, json.dumps(historical))
        self.assertNotIn(marker, r.render_report(historical))
        clean = {**original, "results": [{**row, "url": "https://example.test/mcp"}]}
        current = r.project_public_document(clean, set())
        self.assertEqual(current["mcp_initialize_summary"]["verified_initialize_results"], 1)
        self.assertIn("Verified correlated initialize results: 1.", r.render_report(current))

    def test_stored_projection_scrubs_every_url_carrier_and_omits_raw_fields(self):
        banned_keys = {"error", "server_name", "resource_url", "registry_name", "registry_version",
                       "example_registry_name", "source_detail", "message", "detail", "fix_command"}
        url_keys = {"url", "final_url", "post_url", "example_url"}

        def check_url(value):
            if value is not None:
                self.assertEqual(self.runner.public_url(value), value)

        def check(value):
            if isinstance(value, dict):
                self.assertFalse(value.keys() & banned_keys)
                for key, child in value.items():
                    if key in url_keys:
                        check_url(child)
                    if key == "urls":
                        for url in child:
                            check_url(url)
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)

        check(self.index)
        self.assertIn("905 unique input URLs and 902 distinct final URLs", self.report)
        self.assertIn("73 historical records contain a parsed offered-version match", self.report)
        self.assertIn("response-header screen", self.report)
        self.assertIn("These labels do not establish registration or runtime behavior.", self.report)
        self.assertNotIn("Rows with a verified initialize result", self.report)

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
            f"Input URLs absent from artifact 2026-12-03-v4: {self.index['new_live_targets']}.",
            self.report,
        )


if __name__ == "__main__":
    unittest.main()
