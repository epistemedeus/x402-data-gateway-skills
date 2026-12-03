#!/usr/bin/env python3
"""Local checks for the unpaid MCP registry linter."""

from __future__ import annotations

import importlib.util
import io
import json
import os
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "actions" / "mcp-registry-lint"
TEMPLATE = ROOT / "templates" / "mcp-registry"


def load_checker():
    spec = importlib.util.spec_from_file_location("mcp_registry_lint", ACTION / "mcp_registry_lint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_checker()


def valid_server(**overrides):
    document = {
        "$schema": MOD.SCHEMA_URL,
        "name": "io.github.example/widget",
        "description": "Example MCP server for registry lint tests.",
        "version": "1.0.0",
        "packages": [
            {
                "registryType": "npm",
                "registryBaseUrl": "https://registry.npmjs.org",
                "identifier": "@example/widget",
                "version": "1.0.0",
                "transport": {"type": "stdio"},
            }
        ],
    }
    document.update(overrides)
    return document


def glama_server(**overrides):
    document = {"$schema": MOD.GLAMA_SERVER_SCHEMA, "maintainers": ["example-user"]}
    document.update(overrides)
    return document


def claim_token(char="a"):
    return "glama_claim_" + (char * 32)


def glama_connector(**overrides):
    document = {"$schema": MOD.GLAMA_CONNECTOR_SCHEMA, "claim": claim_token()}
    document.update(overrides)
    return document


def bazaar_body(**overrides):
    document = {
        "x402Version": 2,
        "accepts": [{"scheme": "exact", "maxAmountRequired": "12345000", "payTo": "0xDEADBEEFNOTAPAYEE"}],
        "extensions": {
            "bazaar": {
                "info": {"input": {"type": "http", "method": "GET", "queryParams": {"q": "example"}}},
                "schema": {
                    "$schema": MOD.DRAFT_2020,
                    "type": "object",
                    "properties": {"input": {"type": "object"}},
                    "required": ["input"],
                },
            }
        },
    }
    document.update(overrides)
    return document


def registry_row(name, version, latest, status="active"):
    return {
        "server": {"name": name, "description": "Example", "version": version},
        "_meta": {
            "io.modelcontextprotocol.registry/official": {
                "status": status,
                "isLatest": latest,
                "publishedAt": "2026-01-01T00:00:00Z",
                "updatedAt": "2026-01-01T00:00:00Z",
            }
        },
    }


def codes(report):
    return {item["code"] for item in report["findings"]}


def fresh(units=None):
    report = MOD.new_report()
    report["unitsCatalog"] = units or {}
    return report


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.server.calls.append(
            {
                "method": "GET",
                "path": self.path,
                "headers": {key.lower(): value for key, value in self.headers.items()},
            }
        )
        status, headers, payload, extra = self.server.routes(self.path, self)
        data = payload.encode() if isinstance(payload, str) else payload
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        for key, value in extra:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def do_POST(self):
        self.server.posts.append(self.path)
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length:
            self.rfile.read(length)
        self.send_response(500)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"no")

    def log_message(self, fmt, *args):
        return


def serve(routes):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.calls = []
    httpd.posts = []
    httpd.routes = routes
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    httpd.base = f"http://127.0.0.1:{httpd.server_address[1]}"
    return httpd


def stop(httpd):
    httpd.shutdown()
    httpd.server_close()


def json_response(status, payload, content_type="application/json"):
    body = payload if isinstance(payload, str) else json.dumps(payload)
    return status, [("Content-Type", content_type)], body, []


def assert_no_escalation(test, blob):
    for url in MOD.ESCALATION_URLS:
        test.assertNotIn(url, blob)


def assert_escalation(test, blob):
    for url in MOD.ESCALATION_URLS:
        test.assertIn(url, blob)


class McpRegistryLintTest(unittest.TestCase):
    def test_malformed_bazaar_values_are_findings(self):
        for input_shape in (
            {"type": []},
            {"type": "http", "method": {}},
            {"type": "http", "method": "POST", "bodyType": [], "body": {}},
            {"type": "mcp", "transport": {}, "toolName": "demo", "inputSchema": {}},
        ):
            with self.subTest(input_shape=input_shape):
                doc = bazaar_body()
                doc["extensions"]["bazaar"]["info"]["input"] = input_shape
                report = fresh()
                MOD.lint_x402(report, 402, json.dumps(doc).encode(), [], "https://example.com/test")
                self.assertIn("bazaar_input", codes(report))

    def test_redirect_credentials_are_refused_then_plain_route_recovers(self):
        target = [""]

        def routes(path, _handler):
            if path == "/redirect":
                return 302, [], "", [("Location", target[0])]
            return json_response(402, bazaar_body())

        httpd = serve(routes)
        self.addCleanup(stop, httpd)
        target[0] = httpd.base + "/resource?access_token=fixture-private-token"
        options = {"x402_url": httpd.base + "/redirect", "registry": False}
        report = MOD.check(**options)
        self.assertIn("transport", codes(report))
        self.assertEqual([call["path"] for call in httpd.calls], ["/redirect"])
        self.assertNotIn("fixture-private-token", json.dumps(report))
        target[0] = httpd.base + "/resource"
        self.assertTrue(MOD.check(**options)["x402"]["ready"])
        self.assertFalse(httpd.posts)

    def test_stdio_server_passes_without_escalation_or_payment(self):
        report = fresh()
        MOD.lint_server_json(report, valid_server(), "server.json")
        MOD.close_report(report)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["warningCount"], 0)
        self.assertFalse(report["paid"])
        self.assertEqual(report["method"], "GET")
        self.assertFalse(report["publishCalled"])
        self.assertEqual(report["publishMethod"], "POST")
        blob = json.dumps(report) + MOD.format_human(report)
        assert_no_escalation(self, blob)
        self.assertNotIn("seller-integrity-audit", blob)

    def test_missing_fields_cite_escalation_urls(self):
        report = fresh()
        MOD.lint_server_json(report, {"version": "1.0.0"}, "server.json")
        MOD.close_report(report)
        self.assertFalse(report["ok"])
        self.assertIn("name_pattern", codes(report))
        self.assertIn("missing_field", codes(report))
        self.assertIn("missing_transport", codes(report))
        blob = json.dumps(report)
        assert_escalation(self, blob)
        self.assertIn("No commons unit id was matched", blob)
        self.assertIn("No id was invented", blob)

    def test_description_length_name_and_version_rules(self):
        short = fresh()
        document = valid_server(description="x" * 100)
        MOD.lint_server_json(short, document, "server.json")
        MOD.close_report(short)
        self.assertTrue(short["ok"], short["findings"])

        long = fresh({MOD.UNIT_DESCRIPTION_LENGTH: {"id": MOD.UNIT_DESCRIPTION_LENGTH, "insight": {"summary": "Keep the description at 100 characters.", "action": "Check it before you tag."}}})
        MOD.lint_server_json(long, valid_server(description="x" * 101), "server.json")
        MOD.close_report(long)
        finding = next(item for item in long["findings"] if item["code"] == "description_length")
        self.assertEqual(finding["unit"]["catalogMatch"], True)
        self.assertEqual(finding["unit"]["id"], MOD.UNIT_DESCRIPTION_LENGTH)
        self.assertIn("100 characters", finding["unit"]["summary"])

        missing_catalog = fresh()
        MOD.lint_server_json(missing_catalog, valid_server(description="x" * 101), "server.json")
        MOD.close_report(missing_catalog)
        finding = next(item for item in missing_catalog["findings"] if item["code"] == "description_length")
        self.assertEqual(finding["unit"]["catalogMatch"], False)
        self.assertIn("No fix text was invented", finding["remediation"])

        non_ascii = fresh()
        MOD.lint_server_json(non_ascii, valid_server(description="Weather " + "\u2014" + " forecasts"), "server.json")
        MOD.close_report(non_ascii)
        self.assertIn("description_non_ascii", codes(non_ascii))
        self.assertTrue(non_ascii["ok"])

        bad_name = fresh()
        MOD.lint_server_json(bad_name, valid_server(name="not a name"), "server.json")
        MOD.close_report(bad_name)
        self.assertIn("name_pattern", codes(bad_name))

        for value in ("^1.2.3", "1.x", "1.*", ">=1.2.3"):
            report = fresh()
            MOD.lint_server_json(report, valid_server(version=value), "server.json")
            MOD.close_report(report)
            self.assertIn("version_range", codes(report), value)

        latest = fresh()
        document = valid_server()
        document["packages"][0]["version"] = "latest"
        MOD.lint_server_json(latest, document, "server.json")
        MOD.close_report(latest)
        self.assertIn("package_version", codes(latest))

        skew = fresh()
        document = valid_server()
        document["packages"][0]["version"] = "1.2.3"
        MOD.lint_server_json(skew, document, "server.json")
        MOD.close_report(skew)
        self.assertIn("package_version_skew", codes(skew))
        self.assertEqual(
            next(item for item in skew["findings"] if item["code"] == "package_version_skew")["unit"]["id"],
            MOD.UNIT_PACKAGE_VERSION,
        )

    def test_remote_transport_urls_and_registry_bases(self):
        remote = fresh()
        MOD.lint_server_json(
            remote,
            valid_server(
                packages=[],
                remotes=[{"type": "streamable-http", "url": "https://example.com/mcp"}],
            ),
            "server.json",
        )
        MOD.close_report(remote)
        self.assertTrue(remote["ok"], remote["findings"])

        http_url = fresh()
        MOD.lint_server_json(
            http_url,
            valid_server(packages=[], remotes=[{"type": "sse", "url": "http://example.com/sse"}]),
            "server.json",
        )
        MOD.close_report(http_url)
        self.assertTrue(http_url["ok"], http_url["findings"])
        self.assertNotIn("transport_url", codes(http_url))

        missing_url = fresh()
        MOD.lint_server_json(
            missing_url,
            valid_server(packages=[], remotes=[{"type": "streamable-http"}]),
            "server.json",
        )
        MOD.close_report(missing_url)
        self.assertIn("transport_url", codes(missing_url))

        bad_scheme = fresh()
        MOD.lint_server_json(
            bad_scheme,
            valid_server(packages=[], remotes=[{"type": "sse", "url": "ftp://example.com/sse"}]),
            "server.json",
        )
        MOD.close_report(bad_scheme)
        self.assertIn("transport_url", codes(bad_scheme))

        userinfo = fresh()
        MOD.lint_server_json(
            userinfo,
            valid_server(packages=[], remotes=[{"type": "sse", "url": "https://user:pass@example.com/sse"}]),
            "server.json",
        )
        MOD.close_report(userinfo)
        self.assertIn("url_userinfo", codes(userinfo))
        self.assertTrue(userinfo["ok"])

        variable = fresh()
        MOD.lint_server_json(
            variable,
            valid_server(
                packages=[],
                remotes=[{"type": "sse", "url": "https://example.com/{tenant}/sse", "variables": {}}],
            ),
            "server.json",
        )
        MOD.close_report(variable)
        self.assertIn("url_variable", codes(variable))

        declared = fresh()
        MOD.lint_server_json(
            declared,
            valid_server(
                packages=[],
                remotes=[{"type": "sse", "url": "https://example.com/{tenant}/sse", "variables": {"tenant": {"description": "Tenant"}}}],
            ),
            "server.json",
        )
        MOD.close_report(declared)
        self.assertNotIn("url_variable", codes(declared))
        self.assertTrue(declared["ok"], declared["findings"])

        bad_base = fresh()
        document = valid_server()
        document["packages"][0]["registryBaseUrl"] = "https://example.invalid"
        MOD.lint_server_json(bad_base, document, "server.json")
        MOD.close_report(bad_base)
        self.assertIn("registry_base_url", codes(bad_base))

        oci = fresh()
        MOD.lint_server_json(
            oci,
            valid_server(
                packages=[
                    {
                        "registryType": "oci",
                        "registryBaseUrl": "https://ghcr.io",
                        "identifier": "example/widget",
                        "version": "1.0.0",
                        "transport": {"type": "stdio"},
                    }
                ]
            ),
            "server.json",
        )
        MOD.close_report(oci)
        self.assertTrue(oci["ok"], oci["findings"])

        mcpb = fresh()
        MOD.lint_server_json(
            mcpb,
            valid_server(
                packages=[
                    {
                        "registryType": "mcpb",
                        "registryBaseUrl": "https://github.com",
                        "identifier": "example/widget",
                        "version": "1.0.0",
                        "transport": {"type": "stdio"},
                    }
                ]
            ),
            "server.json",
        )
        MOD.close_report(mcpb)
        self.assertIn("mcpb_hash", codes(mcpb))

        huge = fresh()
        MOD.lint_server_json(huge, valid_server(description="y" * 140000), "server.json")
        MOD.close_report(huge)
        self.assertIn("document_too_large", codes(huge))
        self.assertIn("description_length", codes(huge))

        long_string = fresh()
        document = valid_server()
        document["packages"][0]["identifier"] = "a" * 4097
        MOD.lint_server_json(long_string, document, "server.json")
        MOD.close_report(long_string)
        self.assertIn("string_too_long", codes(long_string))

        wrapper = fresh()
        MOD.lint_server_json(wrapper, {"server": valid_server(), "_meta": {"isLatest": True}}, "response.json")
        MOD.close_report(wrapper)
        self.assertIn("registry_response_wrapper", codes(wrapper))
        self.assertEqual(wrapper["errorCount"], 0)

    def test_registry_flags_stale_islatest_rows_for_the_exact_name(self):
        pages = [
            {
                "servers": [
                    registry_row("io.github.example/widget", "1.0.0", False),
                    registry_row("io.github.example/widget", "1.1.0", True),
                    registry_row("io.github.other/widget", "9.9.9", False),
                ],
                "metadata": {"count": 3},
            }
        ]
        report = fresh()
        MOD.lint_registry(report, "io.github.example/widget", pages, "1.1.0")
        MOD.close_report(report)
        self.assertEqual(report["registry"]["matched"], 2)
        self.assertEqual(report["registry"]["isLatestFalse"], 1)
        self.assertEqual(report["registry"]["isLatestTrue"], 1)
        self.assertIn("stale_registry_duplicate", codes(report))
        self.assertTrue(report["ok"])
        blob = json.dumps(report)
        self.assertNotIn("io.github.other/widget", blob)
        assert_escalation(self, blob)
        self.assertIn("unless version=latest is set", blob)

    def test_registry_pagination_status_and_version_skew(self):
        def routes(path, handler):
            parsed = urlsplit(path)
            query = parse_qs(parsed.query)
            self.assertNotIn("version", query)
            self.assertEqual(query.get("search"), ["io.github.example/widget"])
            self.assertIn("%2F", path)
            if query.get("cursor") == ["page-2"]:
                body = {
                    "servers": [registry_row("io.github.example/widget", "1.0.0", False, "deprecated")],
                    "metadata": {"count": 1},
                }
            else:
                body = {
                    "servers": [registry_row("io.github.example/widget", "0.9.0", True)],
                    "metadata": {"nextCursor": "page-2", "count": 1},
                }
            return json_response(200, body)

        httpd = serve(routes)
        try:
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "server.json"
                path.write_text(json.dumps(valid_server(version="2.0.0")), encoding="utf-8")
                document = json.loads(path.read_text(encoding="utf-8"))
                document["packages"][0]["version"] = "2.0.0"
                path.write_text(json.dumps(document), encoding="utf-8")
                report = MOD.check(
                    server_json=str(path),
                    registry_url=httpd.base + "/v0/servers",
                    units={},
                    timeout=3,
                    max_pages=5,
                    limit=30,
                )
        finally:
            stop(httpd)
        self.assertEqual(len(httpd.calls), 2)
        self.assertEqual(httpd.posts, [])
        self.assertEqual(report["registry"]["matched"], 2)
        self.assertEqual(report["registry"]["pages"], 2)
        self.assertIn("stale_registry_duplicate", codes(report))
        self.assertIn("registry_status", codes(report))
        self.assertIn("registry_version_skew", codes(report))
        self.assertTrue(all(call["method"] == "GET" for call in httpd.calls))
        self.assertFalse(any("authorization" in call["headers"] for call in httpd.calls))

        deleted = fresh()
        MOD.lint_registry(
            deleted,
            "io.github.example/widget",
            [{"servers": [registry_row("io.github.example/widget", "1.0.0", True, "deleted")], "metadata": {}}],
            None,
        )
        MOD.close_report(deleted)
        self.assertIn("registry_status", codes(deleted))
        self.assertFalse(deleted["ok"])

        many = fresh()
        MOD.lint_registry(
            many,
            "io.github.example/widget",
            [{
                "servers": [
                    registry_row("io.github.example/widget", "1.0.0", True),
                    registry_row("io.github.example/widget", "1.0.1", True),
                ],
                "metadata": {},
            }],
            "1.0.0",
        )
        MOD.close_report(many)
        self.assertIn("registry_multiple_latest", codes(many))

        stale_only = fresh()
        MOD.lint_registry(
            stale_only,
            "io.github.example/widget",
            [{"servers": [registry_row("io.github.example/widget", "1.0.0", False)], "metadata": {}}],
            None,
        )
        MOD.close_report(stale_only)
        self.assertIn("registry_latest_missing", codes(stale_only))
        self.assertIn("stale_registry_duplicate", codes(stale_only))

        absent = fresh()
        MOD.lint_registry(absent, "io.github.example/widget", [{"servers": [], "metadata": {"count": 0}}], None)
        MOD.close_report(absent)
        self.assertIn("registry_name_absent", codes(absent))
        self.assertTrue(absent["ok"])

        shaped = fresh()
        MOD.lint_registry(shaped, "io.github.example/widget", [{"items": []}], None)
        MOD.close_report(shaped)
        self.assertIn("registry_shape", codes(shaped))

    def test_registry_page_cap_and_missing_meta(self):
        def routes(path, handler):
            return json_response(
                200,
                {
                    "servers": [{
                        "server": {"name": "io.github.example/widget", "version": "1.0.0"},
                        "_meta": {},
                    }],
                    "metadata": {"nextCursor": "again"},
                },
            )

        httpd = serve(routes)
        try:
            report = MOD.check(name="io.github.example/widget", registry_url=httpd.base + "/v0/servers", units={}, timeout=3, max_pages=1)
        finally:
            stop(httpd)
        self.assertEqual(len(httpd.calls), 1)
        self.assertIn("registry_truncated", codes(report))
        self.assertIn("registry_meta_missing", codes(report))
        self.assertIn("registry_latest_missing", codes(report))

    def test_glama_server_and_connector_schemas(self):
        ok = fresh()
        MOD.lint_glama(ok, glama_server(), "glama.json", "auto")
        MOD.close_report(ok)
        self.assertTrue(ok["ok"], ok["findings"])
        self.assertEqual(ok["glama"]["mode"], "server")
        self.assertEqual(ok["glama"]["maintainerCount"], 1)
        assert_no_escalation(self, json.dumps(ok))

        missing = fresh()
        MOD.lint_glama(missing, {"maintainers": []}, "glama.json", "server")
        MOD.close_report(missing)
        self.assertIn("glama_schema", codes(missing))
        self.assertIn("glama_maintainers", codes(missing))
        assert_escalation(self, json.dumps(missing))

        duplicate = fresh()
        MOD.lint_glama(duplicate, glama_server(maintainers=["example-user", "example-user"]), "glama.json", "server")
        MOD.close_report(duplicate)
        self.assertIn("glama_maintainers", codes(duplicate))

        odd = fresh()
        MOD.lint_glama(odd, glama_server(maintainers=["bad_name"]), "glama.json", "server")
        MOD.close_report(odd)
        self.assertIn("glama_username", codes(odd))
        self.assertNotIn("glama_maintainers", codes(odd))
        self.assertTrue(odd["ok"])

        spaced = fresh()
        MOD.lint_glama(spaced, glama_server(maintainers=["not a name"]), "glama.json", "server")
        MOD.close_report(spaced)
        self.assertIn("glama_maintainers", codes(spaced))

        connector = fresh()
        token = claim_token("b")
        MOD.lint_glama(connector, glama_connector(claim=token), "https://example.com/.well-known/glama.json", "connector")
        MOD.close_report(connector)
        self.assertTrue(connector["ok"], connector["findings"])
        self.assertTrue(connector["glama"]["claimPresent"])
        self.assertNotIn(token, json.dumps(connector))

        legacy = fresh()
        MOD.lint_glama(
            legacy,
            {"$schema": MOD.GLAMA_CONNECTOR_SCHEMA, "maintainers": [{"email": "owner@example.com"}]},
            "https://example.com/.well-known/glama.json",
            "connector",
        )
        MOD.close_report(legacy)
        self.assertIn("glama_legacy_maintainers", codes(legacy))
        self.assertTrue(legacy["ok"], legacy["findings"])
        self.assertNotIn("owner@example.com", json.dumps(legacy))

        neither = fresh()
        MOD.lint_glama(neither, {"$schema": MOD.GLAMA_CONNECTOR_SCHEMA}, "well-known", "connector")
        MOD.close_report(neither)
        self.assertIn("glama_claim", codes(neither))

        wrong_well_known = fresh()
        MOD.lint_glama(wrong_well_known, glama_server(), "https://example.com/.well-known/glama.json", "connector")
        MOD.close_report(wrong_well_known)
        self.assertIn("glama_schema", codes(wrong_well_known))
        self.assertIn("glama_maintainers", codes(wrong_well_known))

        tokens = [claim_token("c"), claim_token("d")]
        many = fresh()
        MOD.lint_glama(many, glama_connector(claim=tokens), "well-known", "connector")
        MOD.close_report(many)
        self.assertTrue(many["ok"], many["findings"])
        for token in tokens:
            self.assertNotIn(token, json.dumps(many))

    def test_x402_bazaar_ready_does_not_echo_price_or_payee(self):
        report = fresh()
        body = json.dumps(bazaar_body()).encode()
        MOD.lint_x402(report, 402, body, [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(report)
        self.assertTrue(report["ok"], report["findings"])
        self.assertTrue(report["x402"]["ready"])
        self.assertTrue(report["x402"]["bazaar"])
        self.assertEqual(report["x402"]["inputType"], "http")
        self.assertEqual(report["x402"]["inputMethod"], "GET")
        blob = json.dumps(report) + MOD.format_human(report)
        self.assertNotIn("12345000", blob)
        self.assertNotIn("0xDEADBEEFNOTAPAYEE", blob)
        self.assertNotIn("maxAmountRequired", blob)
        self.assertNotIn("payTo", blob)
        assert_no_escalation(self, blob)

        post = fresh()
        payload = bazaar_body()
        payload["extensions"]["bazaar"]["info"]["input"] = {
            "type": "http",
            "method": "POST",
            "bodyType": "json",
            "body": {"q": "example"},
        }
        MOD.lint_x402(post, 402, json.dumps(payload).encode(), [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(post)
        self.assertTrue(post["x402"]["ready"], post["findings"])

        mcp = fresh()
        payload = bazaar_body()
        payload["extensions"]["bazaar"]["info"]["input"] = {
            "type": "mcp",
            "toolName": "lookup",
            "inputSchema": {"type": "object"},
        }
        MOD.lint_x402(mcp, 402, json.dumps(payload).encode(), [("Content-Type", "application/json")], "https://example.com/mcp")
        MOD.close_report(mcp)
        self.assertTrue(mcp["x402"]["ready"], mcp["findings"])
        self.assertEqual(mcp["x402"]["toolName"], "lookup")

    def test_x402_missing_v1_and_query_body(self):
        missing = fresh()
        MOD.lint_x402(missing, 402, b'{"x402Version": 2, "accepts": []}', [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(missing)
        self.assertIn("bazaar_missing", codes(missing))
        self.assertEqual(
            next(item for item in missing["findings"] if item["code"] == "bazaar_missing")["unit"]["id"],
            MOD.UNIT_BAZAAR_MISSING,
        )
        self.assertFalse(missing["x402"]["ready"])
        assert_escalation(self, json.dumps(missing))

        v1 = fresh()
        MOD.lint_x402(
            v1,
            402,
            json.dumps({"x402Version": 1, "accepts": [{"outputSchema": {"type": "object"}}]}).encode(),
            [("Content-Type", "application/json")],
            "https://example.com/resource",
        )
        MOD.close_report(v1)
        self.assertIn("bazaar_v1", codes(v1))
        self.assertEqual(next(item for item in v1["findings"] if item["code"] == "bazaar_v1")["unit"]["id"], MOD.UNIT_BAZAAR_V1)

        mixed = fresh()
        payload = bazaar_body(x402Version=1)
        MOD.lint_x402(mixed, 402, json.dumps(payload).encode(), [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(mixed)
        self.assertIn("bazaar_v1", codes(mixed))
        self.assertFalse(mixed["x402"]["ready"])

        query_body = fresh()
        payload = bazaar_body()
        payload["extensions"]["bazaar"]["info"]["input"] = {
            "type": "http",
            "method": "GET",
            "bodyType": "json",
            "body": {"q": "example"},
        }
        MOD.lint_x402(query_body, 402, json.dumps(payload).encode(), [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(query_body)
        self.assertIn("bazaar_query_body", codes(query_body))
        self.assertEqual(
            next(item for item in query_body["findings"] if item["code"] == "bazaar_query_body")["unit"]["id"],
            MOD.UNIT_BAZAAR_QUERY_BODY,
        )

        status = fresh()
        MOD.lint_x402(status, 200, json.dumps(bazaar_body()).encode(), [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(status)
        self.assertIn("x402_status", codes(status))
        self.assertNotIn("12345000", json.dumps(status))
        self.assertFalse(status["x402"]["ready"])

        draft = fresh()
        payload = bazaar_body()
        del payload["extensions"]["bazaar"]["schema"]["$schema"]
        MOD.lint_x402(draft, 402, json.dumps(payload).encode(), [("Content-Type", "application/json")], "https://example.com/resource")
        MOD.close_report(draft)
        self.assertIn("bazaar_schema_draft", codes(draft))
        self.assertTrue(draft["x402"]["ready"])
        self.assertTrue(draft["ok"])

    def test_remote_documents_are_get_only(self):
        token = claim_token("e")

        def routes(path, handler):
            parsed = urlsplit(path)
            if parsed.path == "/server.json":
                return json_response(200, valid_server())
            if parsed.path == "/.well-known/glama.json":
                return json_response(200, glama_connector(claim=token))
            if parsed.path == "/resource":
                return json_response(402, bazaar_body())
            if parsed.path == "/v0/servers":
                query = parse_qs(parsed.query)
                self.assertEqual(query.get("search"), ["io.github.example/widget"])
                self.assertNotIn("version", query)
                return json_response(
                    200,
                    {"servers": [registry_row("io.github.example/widget", "1.0.0", True)], "metadata": {"count": 1}},
                )
            return json_response(404, {"error": "missing"})

        httpd = serve(routes)
        try:
            report = MOD.check(
                server_json=httpd.base + "/server.json",
                glama=httpd.base,
                x402_url=httpd.base + "/resource",
                registry_url=httpd.base + "/v0/servers",
                units={},
                timeout=3,
            )
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(httpd.posts, [])
        self.assertTrue(all(call["method"] == "GET" for call in httpd.calls))
        paths = [urlsplit(call["path"]).path for call in httpd.calls]
        self.assertIn("/server.json", paths)
        self.assertIn("/.well-known/glama.json", paths)
        self.assertIn("/resource", paths)
        self.assertIn("/v0/servers", paths)
        for call in httpd.calls:
            self.assertNotIn("payment-signature", call["headers"])
            self.assertNotIn("x-payment", call["headers"])
            self.assertNotIn("authorization", call["headers"])
        blob = json.dumps(report)
        self.assertNotIn(token, blob)
        self.assertNotIn("12345000", blob)
        assert_no_escalation(self, blob)
        self.assertEqual(report["glama"]["mode"], "connector")
        self.assertTrue(report["x402"]["ready"])

    def test_cli_json_annotations_strict_and_github_output(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "server.json"
            path.write_text(json.dumps(valid_server()), encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MOD.main(["--server-json", str(path), "--no-registry", "--no-units", "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["ok"])
            assert_no_escalation(self, stdout.getvalue())
            self.assertEqual(stderr.getvalue(), "")

            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps({"description": "only"}), encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MOD.main(["--server-json", str(bad), "--no-registry", "--no-units", "--annotations"])
            self.assertEqual(code, 1)
            self.assertIn("[error] name_pattern", stdout.getvalue())
            self.assertIn("::error title=name_pattern::", stderr.getvalue())
            assert_escalation(self, stdout.getvalue())

            warning = Path(tmp) / "warn.json"
            warning.write_text(json.dumps(valid_server(description="Cafe " + "\u2014" + " menu")), encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MOD.main(["--server-json", str(warning), "--no-registry", "--no-units", "--strict"])
            self.assertEqual(code, 1)
            self.assertIn("description_non_ascii", stdout.getvalue())

            github = Path(tmp) / "github.txt"
            previous_output = os.environ.get("GITHUB_OUTPUT")
            previous_actions = os.environ.get("GITHUB_ACTIONS")
            os.environ["GITHUB_OUTPUT"] = str(github)
            os.environ["GITHUB_ACTIONS"] = "true"
            try:
                stdout = io.StringIO()
                stderr = io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = MOD.main(["--server-json", str(path), "--no-registry", "--no-units", "--json"])
            finally:
                if previous_output is None:
                    os.environ.pop("GITHUB_OUTPUT", None)
                else:
                    os.environ["GITHUB_OUTPUT"] = previous_output
                if previous_actions is None:
                    os.environ.pop("GITHUB_ACTIONS", None)
                else:
                    os.environ["GITHUB_ACTIONS"] = previous_actions
            self.assertEqual(code, 0)
            text = github.read_text(encoding="utf-8")
            self.assertIn("ok=true", text)
            self.assertIn("error_count=0", text)
            self.assertIn("MCP_REGISTRY_JSON", text)

            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MOD.main([])
            self.assertEqual(code, 2)

            missing = Path(tmp) / "missing.json"
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MOD.main(["--server-json", str(missing), "--no-registry", "--no-units"])
            self.assertEqual(code, 2)

            malformed = Path(tmp) / "malformed.json"
            malformed.write_text("{not-json", encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MOD.main(["--server-json", str(malformed), "--no-registry", "--no-units", "--json"])
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(stdout.getvalue())["ok"])

    def test_from_env_and_annotation_escaping(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "server.json"
            path.write_text(json.dumps(valid_server()), encoding="utf-8")
            github = Path(tmp) / "github.txt"
            keys = [
                "INPUT_SERVER_JSON",
                "INPUT_REGISTRY",
                "INPUT_TIMEOUT_SECONDS",
                "INPUT_STRICT",
                "GITHUB_OUTPUT",
                "GITHUB_ACTIONS",
            ]
            previous = {key: os.environ.get(key) for key in keys}
            os.environ["INPUT_SERVER_JSON"] = str(path)
            os.environ["INPUT_REGISTRY"] = "false"
            os.environ["INPUT_TIMEOUT_SECONDS"] = "3"
            os.environ["INPUT_STRICT"] = "false"
            os.environ["GITHUB_OUTPUT"] = str(github)
            os.environ["GITHUB_ACTIONS"] = "true"
            try:
                stdout = io.StringIO()
                stderr = io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = MOD.main(["--from-env", "--no-units", "--json"])
            finally:
                for key, value in previous.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
            self.assertEqual(code, 0, stderr.getvalue())
            self.assertIn("ok=true", github.read_text(encoding="utf-8"))
        line = MOD.format_annotation(
            {"severity": "warning", "code": "a,b", "message": "line\npercent %", "remediation": "next", "unit": None}
        )
        self.assertTrue(line.startswith("::warning title=a%2Cb::"))
        self.assertNotIn("\n", line)
        self.assertIn("%0A", line)
        self.assertIn("%25", line)

    def test_public_http_and_loopback_guard(self):
        with self.assertRaises(MOD.UsageError):
            MOD.guard_url("http://1.1.1.1/server.json", allow_http=False)
        MOD.guard_url("http://127.0.0.1:9/server.json", allow_http=False)
        with self.assertRaises(MOD.UsageError):
            MOD.guard_url("https://user:pass@example.com/server.json", allow_http=False)
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = MOD.main(["--server-json", "http://1.1.1.1/server.json", "--no-registry", "--no-units"])
        self.assertEqual(code, 2)
        self.assertIn("https", stderr.getvalue())

    def test_templates_skill_and_source_guardrails(self):
        report = MOD.check(
            server_json=str(TEMPLATE / "server.json"),
            glama=str(TEMPLATE / "glama.json"),
            registry=False,
            units={},
        )
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["warningCount"], 0)
        self.assertEqual(report["calls"], [])
        assert_no_escalation(self, json.dumps(report) + MOD.format_human(report))

        skill = (ROOT / "skills" / "mcp-registry-lint" / "SKILL.md").read_text(encoding="utf-8")
        front = skill.split("---", 2)[1]
        self.assertIn("\nname: mcp-registry-lint\n", "\n" + front + "\n")
        self.assertIn("\ndescription: ", "\n" + front)
        self.assertIn("\nlicense: MIT\n", "\n" + front)
        self.assertIn("author: neomorphic", front)
        self.assertNotIn("internal", front)
        self.assertIn("actions/mcp-registry-lint/mcp_registry_lint.py", skill)
        self.assertIn("https://neomorphic.io/commons/units.json", skill)

        workflow = (TEMPLATE / ".github" / "workflows" / "publish-mcp-registry.yml").read_text(encoding="utf-8")
        self.assertIn("id-token: write", workflow)
        self.assertIn("mcp-publisher login github-oidc", workflow)
        self.assertIn("./mcp-publisher publish", workflow)
        self.assertIn("MCP_PUBLISHER_VERSION: v1.8.1", workflow)
        self.assertIn("actions/checkout@v5", workflow)
        self.assertNotIn("NPM_TOKEN", workflow)
        self.assertNotIn("npm publish", workflow)

        action = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("mcp_registry_lint.py", action)
        self.assertIn("https://registry.modelcontextprotocol.io/v0/servers", action)

        needles = ["\u2014", "\u2013", "abuse@", "seller-integrity-audit", "AgentCash", "PayAI"]
        paths = [
            ACTION / "mcp_registry_lint.py",
            ACTION / "README.md",
            ACTION / "action.yml",
            ACTION / "LICENSE",
            ROOT / "skills" / "mcp-registry-lint" / "SKILL.md",
            TEMPLATE / "README.md",
            TEMPLATE / "server.json",
            TEMPLATE / "glama.json",
            TEMPLATE / ".github" / "workflows" / "publish-mcp-registry.yml",
        ]
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for needle in needles:
                self.assertNotIn(needle, text, f"{needle} in {path}")
        self.assertTrue(os.access(ACTION / "mcp_registry_lint.py", os.X_OK))


if __name__ == "__main__":
    unittest.main()
