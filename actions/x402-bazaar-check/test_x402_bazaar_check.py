#!/usr/bin/env python3
"""Local checks for the unpaid x402 bazaar discoverability validator."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import json
import os
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACTION = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "x402-bazaar-check" / "SKILL.md"
CONFORMANCE = "https://neomorphic.io/lab/conformance-index/"
START = "https://samedaydesk.com/start.md"
DRAFT = "https://json-schema.org/draft/2020-12/schema"
SOLANA = "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp"
SOLANA_DEVNET = "solana:EtWTRABZaYq6iMfeYKouRu166VU2xqa1"


def load_checker():
    spec = importlib.util.spec_from_file_location("x402_bazaar_check", ACTION / "x402_bazaar_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_checker()


def valid_document(url="https://example.com/resource", method="GET"):
    if method in {"POST", "PUT", "PATCH"}:
        payload = {"type": "http", "method": method, "bodyType": "json", "body": {"city": "Paris"}}
        group = ["POST", "PUT", "PATCH"]
        required = ["type", "method", "bodyType", "body"]
        properties = {
            "type": {"type": "string", "const": "http"},
            "method": {"type": "string", "enum": group},
            "bodyType": {"type": "string", "enum": ["json", "form-data", "text"]},
            "body": {},
            "queryParams": {"type": "object"},
        }
    else:
        payload = {"type": "http", "method": method, "queryParams": {"city": "Paris"}}
        required = ["type", "method"]
        properties = {
            "type": {"type": "string", "const": "http"},
            "method": {"type": "string", "enum": ["GET", "HEAD", "DELETE"]},
            "queryParams": {"type": "object"},
            "headers": {"type": "object"},
        }
    return {
        "x402Version": 2,
        "error": "Payment required",
        "resource": {
            "url": url,
            "description": "Example resource",
            "mimeType": "application/json",
        },
        "accepts": [{
            "scheme": "exact",
            "network": "eip155:8453",
            "amount": "1000",
            "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
            "payTo": "0x1111111111111111111111111111111111111111",
            "maxTimeoutSeconds": 60,
        }],
        "extensions": {
            "bazaar": {
                "info": {
                    "input": payload,
                    "output": {"type": "json", "example": {"city": "Paris"}},
                },
                "schema": {
                    "$schema": DRAFT,
                    "type": "object",
                    "properties": {
                        "input": {
                            "type": "object",
                            "properties": properties,
                            "required": required,
                            "additionalProperties": False,
                        },
                        "output": {
                            "type": "object",
                            "properties": {
                                "type": {"type": "string"},
                                "example": {},
                            },
                            "required": ["type"],
                        },
                    },
                    "required": ["input"],
                },
            }
        },
    }


def mcp_document():
    doc = valid_document()
    doc["extensions"]["bazaar"] = {
        "info": {
            "input": {
                "type": "mcp",
                "toolName": "financial_analysis",
                "inputSchema": {"type": "object", "properties": {"ticker": {"type": "string"}}},
            },
            "output": {"type": "json", "example": {"score": 1}},
        },
        "schema": {
            "$schema": DRAFT,
            "type": "object",
            "properties": {
                "input": {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string", "const": "mcp"},
                        "toolName": {"type": "string"},
                        "inputSchema": {"type": "object"},
                    },
                    "required": ["type", "toolName", "inputSchema"],
                    "additionalProperties": False,
                },
                "output": {
                    "type": "object",
                    "properties": {"type": {"type": "string"}, "example": {}},
                    "required": ["type"],
                },
            },
            "required": ["input"],
        },
    }
    return doc


def codes(findings):
    return [item["code"] for item in findings]


def errors(findings):
    return [item for item in findings if item["severity"] == "error"]


class QuietHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self._serve("GET")

    def do_HEAD(self):
        self._serve("HEAD")

    def do_OPTIONS(self):
        self._serve("OPTIONS")

    def _serve(self, method):
        self.server.calls.append({
            "method": method,
            "path": self.path,
            "headers": {key.lower(): value for key, value in self.headers.items()},
        })
        status, headers, body = self.server.route(method, self.path)
        data = b"" if method == "HEAD" else body
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def log_message(self, fmt, *args):
        return


class Server:
    def __init__(self, route):
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self._httpd.route = route
        self._httpd.calls = []
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    def __enter__(self):
        self._thread.start()
        host, port = self._httpd.server_address
        self.url = f"http://{host}:{port}/resource"
        return self

    def __exit__(self, exc_type, exc, tb):
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=5)

    @property
    def calls(self):
        return self._httpd.calls


def encode(document):
    return base64.b64encode(json.dumps(document, separators=(",", ":")).encode("utf-8")).decode("ascii")


def run_cli(args, env=None):
    stdout = io.StringIO()
    stderr = io.StringIO()
    previous = os.environ.copy()
    if env:
        os.environ.update(env)
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = MOD.main(args)
    finally:
        os.environ.clear()
        os.environ.update(previous)
    return code, stdout.getvalue(), stderr.getvalue()


class DocumentTests(unittest.TestCase):
    def test_malformed_input_types_produce_findings_and_a_fix(self):
        for payload in (
            {"type": []},
            {"type": "http", "method": {}},
            {"type": "http", "method": "POST", "body": {}, "bodyType": []},
            {"type": "mcp", "toolName": "ok", "inputSchema": {}, "transport": {}},
        ):
            with self.subTest(payload=payload):
                document = valid_document()
                document["extensions"]["bazaar"]["info"]["input"] = payload
                findings = []
                MOD.lint_document(document, "https://example.com/resource", findings)
                self.assertTrue(any(row["severity"] == "error" for row in findings))
                self.assertIsInstance(MOD.document_summary(document), dict)
                self.assertIsInstance(MOD.build_fix_snippet(document, "https://example.com/resource"), dict)

    def test_credential_refusal_has_no_raw_query_or_userinfo(self):
        report = MOD.check_one("https://example.com/resource?token=fixture-secret", 2, False)
        self.assertFalse(report["ok"])
        self.assertFalse(report["probes"])
        self.assertNotIn("fixture-secret", json.dumps(report))

    def test_valid_http_get_has_no_findings(self):
        url = "https://example.com/resource"
        result = []
        MOD.lint_document(valid_document(url), url, result)
        self.assertEqual(result, [])

    def test_valid_post_and_mcp_have_no_findings(self):
        url = "https://example.com/resource"
        for document in (valid_document(url, "POST"), mcp_document()):
            result = []
            MOD.lint_document(document, url, result)
            self.assertEqual(result, [], codes(result))

    def test_spec_networks_match_caip2(self):
        for network in (
            "eip155:8453",
            "eip155:84532",
            "eip155:43113",
            "eip155:43114",
            SOLANA,
            SOLANA_DEVNET,
            "ach:us",
            "sepa:eu",
        ):
            self.assertTrue(MOD.caip2_network(network), network)
        self.assertEqual(len(SOLANA.split(":", 1)[1]), 32)
        self.assertEqual(len(SOLANA_DEVNET.split(":", 1)[1]), 32)
        for network in ("base", "base-sepolia", "eip155:*", "EIP155:8453", "eip155:8453 "):
            self.assertFalse(MOD.caip2_network(network), network)

    def test_amount_format_is_canonical_atomic_string(self):
        self.assertTrue(MOD.canonical_amount("0"))
        self.assertTrue(MOD.canonical_amount("1000"))
        for value in ("1.50", "010", "+5", "-1", "1e3", "", 1000, True):
            self.assertFalse(MOD.canonical_amount(value), value)

    def test_legacy_network_and_loose_amount_fail_without_inventing_terms(self):
        document = valid_document()
        document["accepts"][0]["network"] = "base"
        document["accepts"][0]["amount"] = "1.50"
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertIn("offer_network", codes(result))
        self.assertIn("offer_amount", codes(result))
        snippet = MOD.build_fix_snippet(document, document["resource"]["url"])
        text = json.dumps(snippet)
        self.assertIn("<caip-2-network>", text)
        self.assertIn("<atomic-units-decimal-string>", text)
        self.assertNotIn("eip155", text)
        self.assertNotIn("base", text)
        self.assertNotIn("1.50", text)
        self.assertNotIn("USD", text)
        self.assertNotRegex(text, r"\$[0-9]")
        self.assertIn(document["accepts"][0]["payTo"], text)
        self.assertIn(document["accepts"][0]["asset"], text)

    def test_missing_bazaar_snippet_keeps_observed_offer_and_adds_bazaar(self):
        document = valid_document()
        del document["extensions"]
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertIn("bazaar_missing", codes(result))
        snippet = MOD.build_fix_snippet(document, document["resource"]["url"])
        self.assertEqual(snippet["placeholders"], [])
        payment = snippet["paymentRequired"]
        self.assertEqual(payment["x402Version"], 2)
        self.assertEqual(payment["accepts"], document["accepts"])
        self.assertIn("bazaar", payment["extensions"])
        checked = []
        MOD.lint_document(payment, document["resource"]["url"], checked)
        self.assertEqual(errors(checked), [], codes(checked))

    def test_v1_amount_is_not_copied_into_the_snippet(self):
        document = {
            "x402Version": 1,
            "accepts": [{
                "scheme": "exact",
                "network": "base",
                "maxAmountRequired": "424242",
                "payTo": "merchant",
            }],
        }
        result = []
        MOD.lint_document(document, "https://example.com/resource", result)
        self.assertIn("bazaar_v1", codes(result))
        text = json.dumps(MOD.build_fix_snippet(document, "https://example.com/resource"))
        self.assertNotIn("424242", text)
        self.assertNotIn("base", text)
        self.assertIn("<atomic-units-decimal-string>", text)
        self.assertIn("<caip-2-network>", text)
        self.assertEqual(json.loads(text)["paymentRequired"]["x402Version"], 2)

    def test_empty_accepts_snippet_has_no_fabricated_price_or_payee(self):
        snippet = MOD.build_fix_snippet({"x402Version": 2, "resource": {"url": "https://example.com/resource"}}, "https://example.com/resource")
        text = json.dumps(snippet)
        self.assertIn("<payee>", text)
        self.assertIn("<asset>", text)
        self.assertIn("<scheme>", text)
        self.assertNotIn("0x", text)
        self.assertNotRegex(text, r'"amount":\s*"[0-9]')
        self.assertNotIn("USD", text)
        self.assertNotIn(CONFORMANCE, text)
        self.assertNotIn(START, text)

    def test_query_method_with_body_fails(self):
        document = valid_document()
        document["extensions"]["bazaar"]["info"]["input"]["body"] = {"q": "example"}
        document["extensions"]["bazaar"]["info"]["input"]["bodyType"] = "json"
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertIn("bazaar_query_body", codes(result))

    def test_post_without_body_fails(self):
        document = valid_document(method="POST")
        del document["extensions"]["bazaar"]["info"]["input"]["body"]
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertIn("bazaar_input", codes(result))

    def test_mcp_without_tool_name_fails(self):
        document = mcp_document()
        document["extensions"]["bazaar"]["info"]["input"]["toolName"] = "  "
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertIn("bazaar_input", codes(result))

    def test_external_ref_and_schema_mismatch(self):
        external = valid_document()
        external["extensions"]["bazaar"]["schema"]["properties"]["input"]["properties"]["method"] = {
            "$ref": "https://example.com/schema.json",
        }
        result = []
        MOD.lint_document(external, external["resource"]["url"], result)
        self.assertIn("bazaar_schema_ref", codes(result))

        mismatch = valid_document()
        mismatch["extensions"]["bazaar"]["info"]["input"]["method"] = "POST"
        mismatch["extensions"]["bazaar"]["info"]["input"]["bodyType"] = "json"
        mismatch["extensions"]["bazaar"]["info"]["input"]["body"] = {"q": "example"}
        result = []
        MOD.lint_document(mismatch, mismatch["resource"]["url"], result)
        self.assertIn("bazaar_schema_mismatch", codes(result))

    def test_local_ref_resolves_and_cycle_is_bounded(self):
        document = valid_document()
        schema = document["extensions"]["bazaar"]["schema"]
        schema["$defs"] = {"kind": {"const": "http"}}
        schema["properties"]["input"]["properties"]["type"] = {"$ref": "#/$defs/kind"}
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertEqual(errors(result), [], codes(result))

        schema["properties"]["input"] = {"$ref": "#/properties/input"}
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertIn("bazaar_schema_mismatch", codes(result))

    def test_missing_draft_is_a_warning_and_bad_template_is_a_warning(self):
        document = valid_document()
        del document["extensions"]["bazaar"]["schema"]["$schema"]
        document["extensions"]["bazaar"]["routeTemplate"] = "/users/%2e%2e/admin"
        document["resource"]["tags"] = ["one", "two", "three", "four", "five", "six"]
        result = []
        MOD.lint_document(document, document["resource"]["url"], result)
        self.assertEqual(errors(result), [])
        self.assertIn("bazaar_schema_draft", codes(result))
        self.assertIn("route_template", codes(result))
        self.assertIn("resource_meta", codes(result))
        self.assertIsNone(MOD.route_template_problem("/users/:userId"))

    def test_payment_required_decodes_json_and_base64(self):
        document = {"x402Version": 2, "resource": {"url": "https://example.com/resource"}}
        raw = json.dumps(document, separators=(",", ":"))
        self.assertEqual(MOD.decode_payment_required(raw), document)
        self.assertEqual(MOD.decode_payment_required(base64.b64encode(raw.encode()).decode()), document)
        encoded = base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
        self.assertEqual(MOD.decode_payment_required(encoded), document)
        self.assertEqual(MOD.decode_payment_required(json.dumps(raw)), document)
        with self.assertRaises(ValueError):
            MOD.decode_payment_required("not payment data")
        with self.assertRaises(ValueError):
            MOD.decode_payment_required("[]")


class AccountingTests(unittest.TestCase):
    def test_three_way_bytes_for_a_canonical_line(self):
        message = [
            b"HTTP/1.1 402 Payment Required\r\n",
            b"Content-Type: application/json\r\n",
            b"PAYMENT-REQUIRED: abc\r\n",
            b"\r\n",
        ]
        accounting = MOD.summarize_capture(message)
        self.assertEqual(accounting["valueBytes"], 3)
        self.assertEqual(accounting["rawLineBytes"], len(b"PAYMENT-REQUIRED: abc\r\n"))
        self.assertEqual(accounting["rawLineBytes"] - accounting["valueBytes"], 20)
        self.assertEqual(accounting["headerBlockBytes"], sum(len(line) for line in message))
        self.assertTrue(accounting["paymentRequiredPresent"])

    def test_limits_use_raw_line_and_header_block(self):
        def message(value_len):
            value = b"a" * value_len
            return [
                b"HTTP/1.1 402 Payment Required\r\n",
                b"PAYMENT-REQUIRED: " + value + b"\r\n",
                b"\r\n",
            ]

        at_limit = MOD.summarize_capture(message(8170))
        self.assertEqual(at_limit["rawLineBytes"], 8190)
        self.assertEqual(MOD.band(at_limit["rawLineBytes"]), "warning")
        self.assertNotEqual(MOD.band(at_limit["rawLineBytes"]), "error")
        over = MOD.summarize_capture(message(8171))
        self.assertEqual(over["rawLineBytes"], 8191)
        self.assertEqual(codes(MOD.size_findings(over, "https://example.com/resource")), [
            "payment_required_line_over_limit",
            "header_block_over_limit",
        ])
        near = MOD.summarize_capture(message(6481))
        self.assertEqual(near["rawLineBytes"], 6501)
        self.assertIn("payment_required_line_near_limit", codes(MOD.size_findings(near, "https://example.com/resource")))
        quiet = MOD.summarize_capture(message(6480))
        self.assertEqual(quiet["rawLineBytes"], 6500)
        self.assertNotIn("payment_required_line_near_limit", codes(MOD.size_findings(quiet, "https://example.com/resource")))


class ProbeTests(unittest.TestCase):
    def test_unpaid_probe_sends_three_methods_and_passes(self):
        holder = {"url": ""}

        def route(method, path):
            if path.startswith("/go"):
                return 302, [("Location", "/resource")], b""
            if method == "OPTIONS":
                return 204, [("Allow", "GET, HEAD, OPTIONS")], b""
            document = valid_document(holder["url"])
            return 402, [("PAYMENT-REQUIRED", encode(document)), ("Content-Type", "application/json")], b""

        with Server(route) as server:
            holder["url"] = server.url
            origin = server.url.rsplit("/", 1)[0]
            report = MOD.check([origin + "/go"], timeout=5, allow_loopback=True)
        self.assertTrue(report["ok"], report)
        self.assertFalse(report["paid"])
        self.assertFalse(report["settled"])
        self.assertFalse(report["catalogLookup"])
        self.assertIsNone(report["nextStep"])
        target = report["targets"][0]
        self.assertTrue(target["challengeReady"])
        self.assertIsNone(target["fixSnippet"])
        self.assertEqual(target["documentSource"], "header")
        methods = [item["method"] for item in target["probes"]]
        self.assertEqual(methods, ["GET", "HEAD", "OPTIONS"])
        get_probe = target["probes"][0]
        self.assertEqual(get_probe["status"], 402)
        self.assertEqual(get_probe["redirects"], 1)
        self.assertTrue(get_probe["finalUrl"].endswith("/resource"))
        self.assertEqual(get_probe["headerAccounting"]["rawLineBytes"] - get_probe["headerAccounting"]["valueBytes"], 20)
        self.assertGreater(get_probe["headerAccounting"]["headerBlockBytes"], get_probe["headerAccounting"]["rawLineBytes"])
        self.assertEqual(target["probes"][2]["status"], 204)
        self.assertIn("GET", target["probes"][2]["allow"])
        self.assertEqual({call["method"] for call in server.calls}, {"GET", "HEAD", "OPTIONS"})
        for call in server.calls:
            headers = call["headers"]
            self.assertEqual(headers.get("x-pilot-qa"), "1")
            self.assertIn("contact@neomorphic.io", headers.get("user-agent", ""))
            self.assertNotIn("abuse" + "@", headers.get("user-agent", ""))
            for banned in ("authorization", "payment-signature", "x-payment", "payment-required"):
                self.assertNotIn(banned, headers)
            self.assertNotIn("content-length", headers)
        summary = MOD.render_summary(report)
        self.assertEqual(summary.count(MOD.PRICE_COMPARISON), 1)
        self.assertIn("original limit", summary)
        self.assertNotIn(MOD.PRICE_COMPARISON, json.dumps(report))
        rendered = MOD.render_text(report)
        self.assertNotIn(CONFORMANCE, rendered)
        self.assertNotIn(START, json.dumps(report))

    def test_body_only_402_is_not_challenge_ready(self):
        document = valid_document("https://example.com/resource")

        def route(method, path):
            body = json.dumps(document).encode("utf-8") if method == "GET" else b""
            return 402, [("Content-Type", "application/json")], body

        with Server(route) as server:
            report = MOD.check([server.url], timeout=5, allow_loopback=True)
        self.assertFalse(report["ok"])
        self.assertIn("payment_required_header_missing", codes(report["targets"][0]["findings"]))
        self.assertEqual(report["nextStep"]["links"], [CONFORMANCE, START])
        self.assertIsNotNone(report["targets"][0]["fixSnippet"])

    def test_http_200_emits_snippet_without_loopback_payee(self):
        def route(method, path):
            return 200, [("Content-Type", "text/plain")], b"hello"

        with Server(route) as server:
            report = MOD.check([server.url], timeout=5, allow_loopback=True)
        self.assertIn("x402_status", codes(report["targets"][0]["findings"]))
        snippet = json.dumps(report["targets"][0]["fixSnippet"])
        self.assertNotIn("127.0.0.1", snippet)
        self.assertNotIn("0x", snippet)
        self.assertIn(CONFORMANCE, MOD.render_text(report))
        self.assertIn(START, MOD.render_summary(report))
        self.assertNotIn(MOD.PRICE_COMPARISON, MOD.render_summary(report))

    def test_refuses_userinfo_private_and_public_http_without_connecting(self):
        report = MOD.check(["https://user:pass@example.com/resource"], timeout=5)
        self.assertEqual(report["targets"][0]["findings"][0]["code"], "probe_refused")
        self.assertIn("userinfo", report["targets"][0]["findings"][0]["message"])
        self.assertEqual(report["targets"][0]["probes"], [])
        private = MOD.check(["http://10.0.0.1/resource"], timeout=5, allow_loopback=True)
        self.assertIn("non-public", private["targets"][0]["findings"][0]["message"])
        plain = MOD.check(["http://example.com/resource"], timeout=5)
        self.assertIn("https", plain["targets"][0]["findings"][0]["message"])


class CliTests(unittest.TestCase):
    def test_usage_and_from_env_and_github_output(self):
        code, _stdout, stderr = run_cli([])
        self.assertEqual(code, 2)
        self.assertIn("URL", stderr)

        def route(method, path):
            if method == "OPTIONS":
                return 204, [("Allow", "GET")], b""
            document = valid_document()
            document["resource"]["url"] = "https://example.com/resource"
            return 402, [("PAYMENT-REQUIRED", encode(document))], b""

        with Server(route) as server:
            output = Path(os.environ.get("TMPDIR", "/tmp")) / "bazaar-github-output.txt"
            if output.exists():
                output.unlink()
            summary = Path(os.environ.get("TMPDIR", "/tmp")) / "bazaar-summary.md"
            code, stdout, stderr = run_cli(
                ["--from-env", "--summary", str(summary)],
                env={
                    "INPUT_URLS": server.url,
                    "INPUT_TIMEOUT_SECONDS": "5",
                    "INPUT_STRICT": "false",
                    "GITHUB_OUTPUT": str(output),
                    "GITHUB_ACTIONS": "true",
                },
            )
        self.assertEqual(code, 1, stderr + stdout)
        self.assertIn("probe_refused", stdout)
        self.assertIn(CONFORMANCE, stdout)
        self.assertIn(START, stdout)
        text = output.read_text(encoding="utf-8")
        self.assertIn("ok=false", text)
        self.assertIn("error_count=1", text)

    def test_loopback_cli_pass_and_strict_warning(self):
        holder = {"url": ""}

        def route(method, path):
            if method == "OPTIONS":
                return 204, [], b""
            document = valid_document(holder["url"])
            del document["extensions"]["bazaar"]["schema"]["$schema"]
            return 402, [("PAYMENT-REQUIRED", encode(document))], b""

        with Server(route) as server:
            holder["url"] = server.url
            code, stdout, _stderr = run_cli(["--urls", server.url, "--allow-loopback", "--timeout", "5", "--json"])
            strict, _out, _err = run_cli(["--urls", server.url, "--allow-loopback", "--timeout", "5", "--strict"])
        self.assertEqual(code, 0, stdout)
        report = json.loads(stdout)
        self.assertTrue(report["ok"])
        self.assertGreater(report["warningCount"], 0)
        self.assertIsNone(report["nextStep"])
        self.assertNotIn(CONFORMANCE, stdout)
        self.assertEqual(strict, 1)


class CopyTests(unittest.TestCase):
    def test_installed_card_matches_distribution(self):
        manifest = json.loads((ROOT / "distribution/clawhub-verification-manifest.json").read_bytes())
        row, = (item for item in manifest["skills"] if item["skill"] == SKILL.parent.name)
        card = SKILL.with_name("verification-card.json").read_bytes()
        self.assertEqual(row["sha256"], hashlib.sha256(card).hexdigest())
        self.assertEqual(row["fingerprint"], json.loads(card)["fingerprint"])

    def test_public_files_and_branding(self):
        skill = SKILL.read_text(encoding="utf-8")
        readme = (ACTION / "README.md").read_text(encoding="utf-8")
        action = (ACTION / "action.yml").read_text(encoding="utf-8")
        license_text = (ACTION / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("compass", action)
        self.assertIn("purple", action)
        for banned in ("icon: search", "icon: shield", "icon: watch", "icon: activity", "icon: list"):
            self.assertNotIn(banned, action)
        self.assertIn("MIT", license_text)
        for text in (skill, readme):
            self.assertIn("contact@neomorphic.io", text)
            self.assertIn(CONFORMANCE, text)
            self.assertIn(START, text)
            self.assertIn("GET", text)
            self.assertIn("HEAD", text)
            self.assertIn("OPTIONS", text)
            self.assertIn("QA marker header set to 1", text)
            self.assertIn(MOD.PRICE_COMPARISON, text)
        self.assertIn("X-Pilot-QA", (ACTION / "x402_bazaar_check.py").read_text(encoding="utf-8"))
        blob = []
        allowed = {".py", ".md", ".yml", ".yaml", ""}
        for directory in (ACTION, SKILL.parent):
            for path in directory.rglob("*"):
                if path.is_file() and path.suffix.lower() in allowed and path.name != "LICENSE":
                    blob.append(path.read_text(encoding="utf-8"))
                elif path.name == "LICENSE":
                    blob.append(path.read_text(encoding="utf-8"))
        text = "\n".join(blob)
        self.assertNotIn("\u2013", text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("abuse" + "@", text.lower())
        self.assertNotIn("Neomorphic " + "LLC", text)


if __name__ == "__main__":
    unittest.main()
