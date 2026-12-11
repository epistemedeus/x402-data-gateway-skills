#!/usr/bin/env python3
"""Local checks for the unpaid MPP classifier and UCP discovery linter."""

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
from unittest.mock import patch

ACTION = Path(__file__).resolve().parent
ROOT = ACTION.parents[1]
SKILL = ROOT / "skills" / "mpp-and-ucp-check" / "SKILL.md"
FIXTURES = ACTION / "fixtures" / "ucp"
LAB = "https://neomorphic.io/lab/"
START = "https://samedaydesk.com/start.md"
USER_AGENT = "mpp-and-ucp-check/0.1.0 (contact@neomorphic.io)"


def load_checker():
    spec = importlib.util.spec_from_file_location("mpp_ucp_check", ACTION / "mpp_ucp_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_checker()


def codes(findings):
    return [item["code"] for item in findings]


def b64url(document):
    raw = json.dumps(document, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def raw_response(code, reason, headers):
    lines = [f"HTTP/1.1 {code} {reason}\r\n".encode("ascii")]
    for name, value in headers:
        lines.append(f"{name}: {value}\r\n".encode("ascii"))
    lines.append(b"\r\n")
    return lines


def payment_header(amount="0.00312", currency="USDC", realm="shop.example", method="inflow", intent="charge"):
    request = b64url({"amount": amount, "currency": currency, "methodDetails": {"rail": "balance"}})
    return (
        f'Payment id="challenge-1", realm="{realm}", method="{method}", intent="{intent}", '
        f'request="{request}", expires="2026-12-03T12:23:12Z"'
    )


def expose(*names):
    return ", ".join(names)


class QuietHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self._serve("GET")

    def do_HEAD(self):
        self._serve("HEAD")

    def do_OPTIONS(self):
        self._serve("OPTIONS")

    def do_POST(self):
        self._serve("POST")

    def do_PUT(self):
        self._serve("PUT")

    def do_DELETE(self):
        self._serve("DELETE")

    def do_PATCH(self):
        self._serve("PATCH")

    def _serve(self, method):
        self.server.calls.append({
            "method": method,
            "path": self.path.split("?", 1)[0],
            "requestline": self.requestline,
            "headers": {key.lower(): value for key, value in self.headers.items()},
        })
        status, headers, body = self.server.route(method, self.path.split("?", 1)[0])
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
        self.origin = f"http://{host}:{port}"
        self.url = self.origin + "/resource"
        return self

    def __exit__(self, exc_type, exc, tb):
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=5)

    @property
    def calls(self):
        return self._httpd.calls


def run_cli(args, env=None):
    stdout = io.StringIO()
    stderr = io.StringIO()
    previous = os.environ.copy()
    os.environ.clear()
    os.environ.update(previous)
    if env:
        os.environ.update(env)
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = MOD.main(args)
    finally:
        os.environ.clear()
        os.environ.update(previous)
    return code, stdout.getvalue(), stderr.getvalue()


def assert_safe_call(test, call):
    headers = call["headers"]
    test.assertEqual(headers.get("user-agent"), USER_AGENT)
    test.assertEqual(headers.get("x-pilot-qa"), "1")
    test.assertTrue(call["requestline"].endswith("HTTP/1.1"))
    test.assertNotIn("content-length", headers)
    for banned in (
        "authorization", "proxy-authorization", "cookie", "payment-signature",
        "payment-required", "payment-response", "payment-receipt", "x-payment",
    ):
        test.assertNotIn(banned, headers)
    test.assertNotIn("abuse" + "@", headers.get("user-agent", ""))


class RequestHeaderTests(unittest.TestCase):
    def test_request_headers_are_unpaid_and_exact(self):
        self.assertEqual(MOD.USER_AGENT, USER_AGENT)
        self.assertEqual(MOD.CONTACT, "contact@neomorphic.io")
        get_headers = MOD.request_headers("GET")
        options_headers = MOD.request_headers("OPTIONS")
        ucp_headers = MOD.request_headers("ucp")
        self.assertEqual(set(get_headers), {"User-Agent", "Accept", "X-Pilot-QA", "Connection", "Origin"})
        self.assertEqual(
            set(options_headers),
            {"User-Agent", "Accept", "X-Pilot-QA", "Connection", "Origin", "Access-Control-Request-Method"},
        )
        self.assertEqual(options_headers["Access-Control-Request-Method"], "GET")
        self.assertEqual(set(ucp_headers), {"User-Agent", "Accept", "X-Pilot-QA", "Connection"})
        for headers in (get_headers, options_headers, ucp_headers):
            self.assertEqual(headers["User-Agent"], USER_AGENT)
            self.assertEqual(headers["X-Pilot-QA"], "1")
            lowered = {name.lower() for name in headers}
            self.assertFalse(lowered & MOD.FORBIDDEN_REQUEST_HEADERS)


class ClassifierTests(unittest.TestCase):
    def test_x402_records_three_way_bytes_and_passes_explicit_cors(self):
        value = '{"x402Version":2,"accepts":[{"scheme":"exact"}]}'
        lines = raw_response(402, "Payment Required", [
            ("Content-Type", "application/json"),
            ("PAYMENT-REQUIRED", value),
            ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "x402")
        info = result["http11Bytes"]
        self.assertTrue(info["paymentRequiredPresent"])
        self.assertEqual(info["valueBytes"], len(value))
        self.assertEqual(info["rawLineBytes"], len(value) + 20)
        self.assertEqual(info["reconstructedLineBytes"], len(value) + 20)
        self.assertGreater(info["fullHeaderBytes"], info["rawLineBytes"])
        self.assertEqual(result["x402"]["x402Version"], 2)
        self.assertEqual(result["x402"]["accepts"], 1)
        self.assertEqual(codes(result["findings"]), [])
        self.assertEqual(result["mpp"]["challengeCount"], 0)

    def test_reconstructed_line_counts_a_missing_space(self):
        value = b"abc"
        lines = [
            b"HTTP/1.1 402 Payment Required\r\n",
            b"PAYMENT-REQUIRED:" + value + b"\r\n",
            b"\r\n",
        ]
        info = MOD.http11_bytes(lines)
        self.assertEqual(info["valueBytes"], 3)
        self.assertEqual(info["rawLineBytes"], len(b"PAYMENT-REQUIRED:abc\r\n"))
        self.assertEqual(info["reconstructedLineBytes"], info["rawLineBytes"] + 1)
        self.assertEqual(info["reconstructedLineBytes"], len(MOD.CANONICAL_PREFIX) + 3 + 2)

    def test_size_bands_use_8190_and_6500(self):
        def lines_for(value_len):
            value = b"a" * value_len
            return [
                b"HTTP/1.1 402 Payment Required\r\n",
                b"PAYMENT-REQUIRED: " + value + b"\r\n",
                b"\r\n",
            ]

        at_limit = MOD.http11_bytes(lines_for(8170))
        self.assertEqual(at_limit["rawLineBytes"], 8190)
        at_codes = codes(MOD.size_findings(at_limit))
        self.assertIn("payment_required_line_near_limit", at_codes)
        self.assertNotIn("payment_required_line_over_limit", at_codes)
        over = MOD.http11_bytes(lines_for(8171))
        self.assertEqual(over["rawLineBytes"], 8191)
        over_codes = codes(MOD.size_findings(over))
        self.assertIn("payment_required_line_over_limit", over_codes)
        self.assertIn("reconstructed_payment_required_line_over_limit", over_codes)
        near = MOD.http11_bytes(lines_for(6481))
        self.assertEqual(near["rawLineBytes"], 6501)
        self.assertIn("payment_required_line_near_limit", codes(MOD.size_findings(near)))
        quiet = MOD.http11_bytes(lines_for(100))
        self.assertEqual(codes(MOD.size_findings(quiet)), [])
        self.assertEqual(codes(MOD.size_findings(MOD.http11_bytes([b"HTTP/1.1 200 OK\r\n", b"\r\n"]))), [])

    def test_base64_payment_required_bytes_are_the_wire_value(self):
        encoded = base64.b64encode(b'{"x402Version":2}').decode("ascii")
        lines = raw_response(402, "Payment Required", [
            ("payment-required", encoded),
            ("Access-Control-Expose-Headers", "Payment-Required"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "x402")
        self.assertTrue(result["x402"]["decoded"])
        self.assertEqual(result["http11Bytes"]["valueBytes"], len(encoded))
        self.assertEqual(codes(result["findings"]), [])

    def test_undecodable_payment_required_stays_x402(self):
        lines = raw_response(402, "Payment Required", [
            ("PAYMENT-REQUIRED", "%%%"),
            ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "x402")
        self.assertIn("payment_required_undecodable", codes(result["findings"]))
        self.assertNotIn("unpayable_402", codes(result["findings"]))

    def test_mpp_402_parses_request_amount_and_is_not_rewritten(self):
        lines = raw_response(402, "Payment Required", [
            ("WWW-Authenticate", payment_header()),
            ("Access-Control-Expose-Headers", "WWW-Authenticate"),
            ("Content-Type", "application/problem+json"),
        ])
        body = json.dumps({"error": {"code": "payment_required", "message": "Payment required."}}).encode()
        result = MOD.classify_exchange(402, lines, body)
        self.assertEqual(result["protocol"], "mpp")
        self.assertEqual(result["problemCode"], "payment_required")
        self.assertIsNone(result["http11Bytes"]["rawLineBytes"])
        self.assertIsNone(result["http11Bytes"]["valueBytes"])
        self.assertIsNone(result["http11Bytes"]["reconstructedLineBytes"])
        self.assertGreater(result["http11Bytes"]["fullHeaderBytes"], 0)
        self.assertFalse(result["http11Bytes"]["paymentRequiredPresent"])
        challenge = result["mpp"]["challenges"][0]
        self.assertEqual(challenge["realm"], "shop.example")
        self.assertEqual(challenge["intent"], "charge")
        self.assertEqual(challenge["method"], "inflow")
        self.assertEqual(challenge["amount"], "0.00312")
        self.assertEqual(challenge["currency"], "USDC")
        self.assertEqual(codes(result["findings"]), [])
        blob = json.dumps(result)
        self.assertNotIn("broken", blob.lower())
        self.assertNotIn("payment_required_header_missing", blob)

    def test_two_payment_challenges_in_one_header(self):
        first = payment_header(currency="USDC")
        second = payment_header(currency="USDT", method="tempo")
        # The second scheme follows a comma, matching a combined WWW-Authenticate value.
        combined = first + ", " + second
        lines = raw_response(402, "Payment Required", [
            ("WWW-Authenticate", combined),
            ("Access-Control-Expose-Headers", "WWW-Authenticate"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "mpp")
        self.assertEqual(result["mpp"]["challengeCount"], 2)
        self.assertEqual(
            [item["currency"] for item in result["mpp"]["challenges"]],
            ["USDC", "USDT"],
        )
        self.assertEqual(result["mpp"]["challenges"][1]["method"], "tempo")
        self.assertEqual(codes(result["findings"]), [])

    def test_direct_amount_and_currency_win(self):
        request = b64url({"amount": "1", "currency": "EUR"})
        header = (
            f'Payment realm="shop.example", intent="charge", method="tempo", '
            f'amount="9", currency="USD", request="{request}"'
        )
        lines = raw_response(402, "Payment Required", [
            ("WWW-Authenticate", header),
            ("Access-Control-Expose-Headers", "WWW-Authenticate"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        challenge = result["mpp"]["challenges"][0]
        self.assertEqual(challenge["amount"], "9")
        self.assertEqual(challenge["currency"], "USD")
        self.assertEqual(codes(result["findings"]), [])

    def test_quoted_realm_keeps_an_internal_comma(self):
        header = 'Payment realm="a, b", intent="charge", method="tempo", amount="5", currency="usd"'
        parsed = MOD.payment_challenges(header)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["params"]["realm"], "a, b")
        self.assertEqual(parsed[0]["params"]["amount"], "5")

    def test_missing_mpp_parameter_stays_class_mpp(self):
        header = 'Payment realm="shop.example", intent="charge", method="tempo"'
        lines = raw_response(402, "Payment Required", [
            ("WWW-Authenticate", header),
            ("Access-Control-Expose-Headers", "WWW-Authenticate"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "mpp")
        self.assertIn("mpp_parameter_missing", codes(result["findings"]))

    def test_mpp_401_receipt_required(self):
        body = json.dumps({
            "type": "about:blank",
            "title": "Unauthorized",
            "status": 401,
            "code": "receipt_required",
        }).encode()
        lines = raw_response(401, "Unauthorized", [
            ("Content-Type", "application/problem+json"),
            ("Access-Control-Expose-Headers", "WWW-Authenticate, Payment-Receipt"),
        ])
        result = MOD.classify_exchange(401, lines, body)
        self.assertEqual(result["protocol"], "mpp")
        self.assertEqual(result["problemCode"], "receipt_required")
        self.assertEqual(result["mpp"]["challengeCount"], 0)
        self.assertIsNone(result["http11Bytes"]["rawLineBytes"])
        self.assertEqual(codes(result["findings"]), [])
        self.assertNotIn("x402", json.dumps(result["protocol"]))

    def test_401_without_receipt_required_is_not_402(self):
        body = json.dumps({"code": "unauthorized"}).encode()
        lines = raw_response(401, "Unauthorized", [("WWW-Authenticate", 'Bearer realm="api"')])
        result = MOD.classify_exchange(401, lines, body)
        self.assertEqual(result["protocol"], "not_402")
        self.assertEqual(codes(result["findings"]), [])

    def test_dual_requires_both_expose_names(self):
        value = '{"x402Version":2,"accepts":[]}'
        lines = raw_response(402, "Payment Required", [
            ("PAYMENT-REQUIRED", value),
            ("WWW-Authenticate", payment_header()),
            ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, WWW-Authenticate"),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "dual")
        self.assertEqual(result["mpp"]["challengeCount"], 1)
        self.assertEqual(result["http11Bytes"]["valueBytes"], len(value))
        self.assertEqual(codes(result["findings"]), [])
        partial = raw_response(402, "Payment Required", [
            ("PAYMENT-REQUIRED", value),
            ("WWW-Authenticate", payment_header()),
            ("Access-Control-Expose-Headers", "WWW-Authenticate"),
        ])
        missing = MOD.classify_exchange(402, partial, b"")
        self.assertEqual(missing["protocol"], "dual")
        self.assertIn("cors_expose_missing", codes(missing["findings"]))

    def test_wildcard_cors_fails_and_an_explicit_name_still_counts(self):
        star = raw_response(402, "Payment Required", [
            ("WWW-Authenticate", payment_header()),
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Expose-Headers", "*"),
        ])
        failed = MOD.classify_exchange(402, star, b"")
        self.assertEqual(failed["protocol"], "mpp")
        self.assertEqual(codes(failed["findings"]), ["cors_expose_wildcard"])
        self.assertTrue(failed["cors"]["wildcard"])
        both = raw_response(402, "Payment Required", [
            ("WWW-Authenticate", payment_header()),
            ("Access-Control-Expose-Headers", "*, WWW-Authenticate"),
        ])
        passed = MOD.classify_exchange(402, both, b"")
        self.assertEqual(passed["protocol"], "mpp")
        self.assertEqual(codes(passed["findings"]), [])

    def test_missing_expose_list_fails(self):
        lines = raw_response(402, "Payment Required", [
            ("PAYMENT-REQUIRED", '{"x402Version":2}'),
        ])
        result = MOD.classify_exchange(402, lines, b"")
        self.assertEqual(result["protocol"], "x402")
        self.assertIn("cors_expose_missing", codes(result["findings"]))

    def test_bearer_402_and_body_only_json_are_unpayable(self):
        bearer = raw_response(402, "Payment Required", [("WWW-Authenticate", 'Bearer realm="api"')])
        first = MOD.classify_exchange(402, bearer, b"")
        self.assertEqual(first["protocol"], "unpayable_402")
        self.assertIn("unpayable_402", codes(first["findings"]))
        body = json.dumps({"x402Version": 2, "accepts": []}).encode()
        second = MOD.classify_exchange(402, raw_response(402, "Payment Required", []), body)
        self.assertEqual(second["protocol"], "unpayable_402")
        self.assertNotIn("payment_required_header_missing", codes(second["findings"]))
        self.assertNotIn("broken", json.dumps(second).lower())

    def test_http_200_is_not_402(self):
        result = MOD.classify_exchange(200, raw_response(200, "OK", []), b"hello")
        self.assertEqual(result["protocol"], "not_402")
        self.assertEqual(codes(result["findings"]), [])

    def test_redirect_is_not_followed_in_classification(self):
        lines = raw_response(302, "Found", [("Location", "https://shop.example/checkout")])
        result = MOD.classify_exchange(302, lines, b"")
        self.assertEqual(result["protocol"], "not_402")
        self.assertEqual(codes(result["findings"]), ["redirect_not_followed"])
        self.assertNotIn("checkout", json.dumps(result["findings"]))


class UcpDocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
        cls.profiles = {}
        for item in cls.manifest["profiles"]:
            if item["file"]:
                path = FIXTURES / item["file"]
                raw = path.read_bytes()
                cls.profiles[item["name"]] = (item, raw, json.loads(raw.decode("utf-8")))

    def test_manifest_matches_the_captured_profile_bytes(self):
        names = [item["name"] for item in self.manifest["profiles"]]
        self.assertEqual(names, ["ikea", "chewy", "glossier", "allbirds", "sezane", "arhaus"])
        for item, raw, _document in self.profiles.values():
            self.assertEqual(len(raw), item["bytes"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), item["sha256"])
            self.assertTrue(item["profileJson"])
            self.assertEqual(item["status"], 200)
        arhaus = self.manifest["profiles"][-1]
        self.assertEqual(arhaus["name"], "arhaus")
        self.assertEqual(arhaus["status"], 430)
        self.assertEqual(arhaus["bytes"], 5248)
        self.assertEqual(arhaus["sha256"], "7dcdc6960b20ec6595f1e078ef4e2b460a09b764c37ad01fae77aa3b9f0053dd")
        self.assertFalse(arhaus["profileJson"])
        self.assertFalse(arhaus["bodyStored"])
        self.assertIsNone(arhaus["file"])
        self.assertFalse((FIXTURES / "arhaus.html").exists())
        self.assertFalse((FIXTURES / "arhaus.json").exists())

    def test_five_live_profiles_pass_including_embedded_transport(self):
        expected = {
            "ikea": ("2026-04-08", {"mcp", "rest"}),
            "chewy": ("2026-01-23", {"rest"}),
            "glossier": ("2026-08-25", {"mcp", "embedded"}),
            "allbirds": ("2026-08-25", {"mcp", "embedded"}),
            "sezane": ("2026-01-23", {"rest"}),
        }
        for name, (version, transports) in expected.items():
            _item, _raw, document = self.profiles[name]
            findings = MOD.lint_ucp_document(document)
            self.assertEqual(findings, [], name)
            summary = MOD.profile_summary(document)
            self.assertEqual(summary["version"], version, name)
            self.assertEqual(set(summary["transports"]), transports, name)
            self.assertTrue(summary["services"], name)
            self.assertTrue(summary["capabilities"], name)
            self.assertTrue(any("checkout" in item for item in summary["capabilities"]), name)

    def test_profile_binding_urls_omit_query_and_fragment(self):
        profile = {"ucp": {"services": {"dev.ucp.shopping": [
            {"transport": "rest", "endpoint": "https://shop.example/ucp?trace=fixture#section"}
        ]}}}
        summary = MOD.profile_summary(profile)
        self.assertEqual(summary["bindings"][0]["endpoint"], "https://shop.example/ucp")

    def test_invalid_profiles_fail_closed(self):
        _item, _raw, sezane = self.profiles["sezane"]
        missing_version = json.loads(json.dumps(sezane))
        del missing_version["ucp"]["version"]
        self.assertIn("ucp_version_missing", codes(MOD.lint_ucp_document(missing_version)))

        http_endpoint = json.loads(json.dumps(sezane))
        http_endpoint["ucp"]["services"]["dev.ucp.shopping"][0]["endpoint"] = "http://api.sezane.com/ucp/v1"
        http_codes = codes(MOD.lint_ucp_document(http_endpoint))
        self.assertIn("ucp_https_integrity", http_codes)

        unknown = json.loads(json.dumps(sezane))
        unknown["ucp"]["services"]["dev.ucp.shopping"][0]["transport"] = "websocket"
        self.assertIn("ucp_transport_unknown", codes(MOD.lint_ucp_document(unknown)))

        empty_caps = json.loads(json.dumps(sezane))
        empty_caps["ucp"]["capabilities"] = {}
        self.assertIn("ucp_capabilities_missing", codes(MOD.lint_ucp_document(empty_caps)))

        self.assertIn("ucp_not_object", codes(MOD.lint_ucp_document(["not", "a", "profile"])))
        self.assertIn("ucp_not_object", codes(MOD.lint_ucp_document({"version": "2026-01-23"})))

        relative = json.loads(json.dumps(sezane))
        relative["ucp"]["services"]["dev.ucp.shopping"][0]["endpoint"] = "/ucp/v1"
        self.assertIn("ucp_https_integrity", codes(MOD.lint_ucp_document(relative)))

    def test_assess_response_rejects_non_json_and_non_200(self):
        findings, document = MOD.assess_ucp_response(430, "text/html", b"<!DOCTYPE html><title>430</title>")
        self.assertIsNone(document)
        self.assertIn("ucp_http_status", codes(findings))
        self.assertIn("ucp_not_json", codes(findings))
        redirected, _doc = MOD.assess_ucp_response(301, "text/html", b"moved")
        self.assertIn("ucp_redirect", codes(redirected))
        self.assertNotIn("ucp_http_status", codes(redirected))


class ProbeTests(unittest.TestCase):
    def test_loopback_x402_sends_get_and_options_only(self):
        value = '{"x402Version":2,"accepts":[{"scheme":"exact"}]}'

        def route(method, path):
            if method == "OPTIONS":
                return 204, [("Allow", "GET, OPTIONS"), ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED")], b""
            if method != "GET":
                return 405, [], b""
            return 402, [
                ("Content-Type", "application/json"),
                ("PAYMENT-REQUIRED", value),
                ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED"),
            ], b""

        with Server(route) as server:
            report = MOD.check([server.url], timeout=5, allow_loopback=True)
        self.assertTrue(report["ok"], report)
        self.assertIsNone(report["nextStep"])
        self.assertFalse(report["paid"])
        self.assertEqual(report["checkoutCalls"], 0)
        self.assertEqual(report["toolsCallSent"], 0)
        self.assertEqual(report["paymentHeadersSent"], 0)
        self.assertEqual(report["pilotQa"], "1")
        self.assertEqual(report["userAgent"], USER_AGENT)
        target = report["targets"][0]
        self.assertEqual(target["protocol"], "x402")
        info = target["http11Bytes"]
        self.assertEqual(info["valueBytes"], len(value))
        self.assertEqual(info["rawLineBytes"], len(value) + 20)
        self.assertEqual(info["reconstructedLineBytes"], len(value) + 20)
        self.assertGreater(info["fullHeaderBytes"], info["rawLineBytes"])
        methods = [call["method"] for call in server.calls]
        self.assertEqual(methods, ["GET", "OPTIONS"])
        for call in server.calls:
            assert_safe_call(self, call)
            self.assertEqual(call["headers"].get("origin"), "https://example.com")

    def test_loopback_uses_one_resolution_per_request_and_redacts_query(self):
        with Server(lambda *_args: (200, [], b"")) as server:
            url = server.url + "?trace=fixture-only"
            with patch.object(MOD.socket, "getaddrinfo", wraps=MOD.socket.getaddrinfo) as resolve:
                report = MOD.check([url], timeout=5, allow_loopback=True)
            self.assertEqual(resolve.call_count, 2)
            self.assertEqual([call["method"] for call in server.calls], ["GET", "OPTIONS"])
        self.assertNotIn("fixture-only", json.dumps(report))

    def test_a_payment_header_does_not_make_http_200_a_challenge(self):
        headers = raw_response(200, "OK", [("WWW-Authenticate", 'Payment realm="fixture"')])
        self.assertEqual(MOD.classify_exchange(200, headers, b"")["protocol"], "not_402")

    def test_loopback_mpp_402_and_401(self):
        def route(method, path):
            if path.endswith("/poll"):
                if method == "OPTIONS":
                    return 204, [("Access-Control-Expose-Headers", "WWW-Authenticate")], b""
                body = json.dumps({"status": 401, "code": "receipt_required"}).encode()
                return 401, [
                    ("Content-Type", "application/problem+json"),
                    ("Access-Control-Expose-Headers", "WWW-Authenticate"),
                ], body
            if method == "OPTIONS":
                return 204, [("Access-Control-Expose-Headers", "WWW-Authenticate")], b""
            return 402, [
                ("WWW-Authenticate", payment_header()),
                ("Access-Control-Expose-Headers", "WWW-Authenticate"),
                ("Content-Type", "application/problem+json"),
            ], json.dumps({"error": {"code": "payment_required"}}).encode()

        with Server(route) as server:
            report = MOD.check([server.url, server.origin + "/poll"], timeout=5, allow_loopback=True)
        self.assertTrue(report["ok"], report)
        self.assertEqual([item["protocol"] for item in report["targets"]], ["mpp", "mpp"])
        first = report["targets"][0]
        self.assertEqual(first["mpp"]["challenges"][0]["amount"], "0.00312")
        self.assertEqual(first["mpp"]["challenges"][0]["currency"], "USDC")
        self.assertIsNone(first["http11Bytes"]["rawLineBytes"])
        self.assertIsNone(first["x402"])
        self.assertEqual(report["targets"][1]["problemCode"], "receipt_required")
        self.assertEqual({call["method"] for call in server.calls}, {"GET", "OPTIONS"})
        self.assertNotIn("POST", {call["method"] for call in server.calls})

    def test_loopback_dual_unpayable_and_wildcard(self):
        value = '{"x402Version":2,"accepts":[]}'

        def route(method, path):
            if path.endswith("/dual"):
                return 402, [
                    ("PAYMENT-REQUIRED", value),
                    ("WWW-Authenticate", payment_header(method="tempo")),
                    ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, WWW-Authenticate"),
                ], b""
            if path.endswith("/wild"):
                return 402, [
                    ("WWW-Authenticate", payment_header()),
                    ("Access-Control-Expose-Headers", "*"),
                ], b""
            return 402, [("Content-Type", "application/json")], b"{}"

        with Server(route) as server:
            report = MOD.check(
                [server.origin + "/dual", server.origin + "/open", server.origin + "/wild"],
                timeout=5,
                allow_loopback=True,
            )
        self.assertFalse(report["ok"])
        self.assertEqual([item["protocol"] for item in report["targets"]], ["dual", "unpayable_402", "mpp"])
        self.assertEqual(codes(report["targets"][0]["findings"]), [])
        self.assertIn("unpayable_402", codes(report["targets"][1]["findings"]))
        self.assertIn("cors_expose_wildcard", codes(report["targets"][2]["findings"]))
        self.assertEqual(report["nextStep"]["links"], [LAB, START])
        self.assertNotIn("HEAD", {call["method"] for call in server.calls})
        self.assertNotIn("POST", {call["method"] for call in server.calls})

    def test_ucp_fixtures_are_fetched_once_and_checkout_is_not_called(self):
        bodies = {
            name: (FIXTURES / f"{name}.json").read_bytes()
            for name in ("ikea", "chewy", "glossier", "allbirds", "sezane")
        }

        def route(method, path):
            if method != "GET" or path != "/.well-known/ucp":
                return 500, [], b"checkout was called"
            host = "sezane"
            return 200, [("Content-Type", "application/json")], bodies[host]

        with Server(route) as server:
            report = MOD.check(origins=[server.origin], timeout=5, allow_loopback=True)
        self.assertTrue(report["ok"], report)
        target = report["targets"][0]
        self.assertTrue(target["profileValid"])
        self.assertTrue(target["httpsIntegrity"])
        self.assertEqual(target["version"], "2026-01-23")
        self.assertEqual(target["checkoutCalls"], 0)
        self.assertEqual(report["checkoutCalls"], 0)
        self.assertEqual([(call["method"], call["path"]) for call in server.calls], [("GET", "/.well-known/ucp")])
        assert_safe_call(self, server.calls[0])
        self.assertNotIn("origin", server.calls[0]["headers"])

    def test_each_commercial_fixture_passes_over_loopback(self):
        for name in ("ikea", "chewy", "glossier", "allbirds", "sezane"):
            body = (FIXTURES / f"{name}.json").read_bytes()

            def route(method, path, payload=body):
                if method != "GET" or path != "/.well-known/ucp":
                    return 500, [], b"unexpected"
                return 200, [("Content-Type", "application/json")], payload

            with Server(route) as server:
                report = MOD.check(origins=[server.origin], timeout=5, allow_loopback=True)
            self.assertTrue(report["ok"], name)
            self.assertTrue(report["targets"][0]["profileValid"], name)
            self.assertEqual([call["path"] for call in server.calls], ["/.well-known/ucp"])

    def test_http_endpoint_inside_a_profile_is_not_fetched(self):
        document = json.loads((FIXTURES / "sezane.json").read_text(encoding="utf-8"))
        document["ucp"]["services"]["dev.ucp.shopping"][0]["endpoint"] = "http://127.0.0.1/checkout"
        payload = json.dumps(document).encode("utf-8")

        def route(method, path):
            if path == "/.well-known/ucp" and method == "GET":
                return 200, [("Content-Type", "application/json")], payload
            return 200, [], b"fetched an endpoint"

        with Server(route) as server:
            report = MOD.check(origins=[server.origin], timeout=5, allow_loopback=True)
        self.assertFalse(report["ok"])
        self.assertIn("ucp_https_integrity", codes(report["targets"][0]["findings"]))
        self.assertEqual([call["path"] for call in server.calls], ["/.well-known/ucp"])
        self.assertFalse(report["targets"][0]["httpsIntegrity"])
        self.assertFalse(report["targets"][0]["profileValid"])

    def test_arhaus_430_and_redirect_do_not_fetch_another_url(self):
        def route(method, path):
            if path == "/.well-known/ucp":
                return 430, [("Content-Type", "text/html")], b"<!DOCTYPE html><title>430</title>"
            return 200, [], b"followed"

        with Server(route) as server:
            report = MOD.check(origins=[server.origin], timeout=5, allow_loopback=True)
        self.assertFalse(report["ok"])
        self.assertEqual(report["targets"][0]["status"], 430)
        self.assertFalse(report["targets"][0]["profileValid"])
        self.assertIn("ucp_http_status", codes(report["targets"][0]["findings"]))
        self.assertIn("ucp_not_json", codes(report["targets"][0]["findings"]))
        self.assertEqual(len(server.calls), 1)

        def redirect(method, path):
            if path == "/.well-known/ucp":
                return 302, [("Location", "/checkout")], b""
            return 200, [], b"followed redirect"

        with Server(redirect) as server:
            report = MOD.check(origins=[server.origin], timeout=5, allow_loopback=True)
        self.assertIn("ucp_redirect", codes(report["targets"][0]["findings"]))
        self.assertEqual([call["path"] for call in server.calls], ["/.well-known/ucp"])

    def test_refuses_userinfo_private_and_public_http_without_a_bad_class(self):
        report = MOD.check(["https://user:pass@example.com/resource"], timeout=5)
        self.assertEqual(report["targets"][0]["protocol"], None)
        self.assertEqual(report["targets"][0]["findings"][0]["code"], "probe_refused")
        self.assertIn("userinfo", report["targets"][0]["findings"][0]["message"])
        private = MOD.check(["http://10.0.0.1/resource"], timeout=5, allow_loopback=True)
        self.assertIn("non-public", private["targets"][0]["findings"][0]["message"])
        plain = MOD.check(["http://example.com/resource"], timeout=5)
        self.assertIn("https", plain["targets"][0]["findings"][0]["message"])
        credential = MOD.check(["https://example.com/resource?token=secret"], timeout=5)
        self.assertIn("credential", credential["targets"][0]["findings"][0]["message"])
        other_path = MOD.check(origins=["https://shop.example/checkout"], timeout=5)
        self.assertEqual(other_path["targets"][0]["findings"][0]["code"], "ucp_origin_rejected")
        self.assertEqual(other_path["targets"][0]["probes"], [])


class CliTests(unittest.TestCase):
    def test_usage_exits_2(self):
        code, _stdout, stderr = run_cli([])
        self.assertEqual(code, 2)
        self.assertIn("--url", stderr)
        timeout, _out, err = run_cli(["--url", "https://example.com/resource", "--timeout", "0"])
        self.assertEqual(timeout, 2)
        self.assertIn("Timeout", err)

    def test_loopback_cli_pass_fail_and_strict_warning(self):
        body = (FIXTURES / "sezane.json").read_bytes()

        def route(method, path):
            if path == "/.well-known/ucp":
                return 200, [("Content-Type", "text/plain")], body
            if method == "OPTIONS":
                return 204, [("Access-Control-Expose-Headers", "WWW-Authenticate")], b""
            return 402, [
                ("WWW-Authenticate", payment_header()),
                ("Access-Control-Expose-Headers", "WWW-Authenticate"),
            ], b""

        with Server(route) as server:
            passed, stdout, _err = run_cli([
                "--url", server.url, "--allow-loopback", "--timeout", "5", "--json",
            ])
            warned, warning_out, _err = run_cli([
                "--ucp-origin", server.origin, "--allow-loopback", "--timeout", "5", "--json",
            ])
            strict, _strict_out, _err = run_cli([
                "--ucp-origin", server.origin, "--allow-loopback", "--timeout", "5", "--strict",
            ])
        self.assertEqual(passed, 0, stdout)
        report = json.loads(stdout)
        self.assertEqual(report["protocols"], ["mpp"])
        self.assertIsNone(report["nextStep"])
        self.assertNotIn(LAB, stdout)
        self.assertEqual(warned, 0, warning_out)
        warning_report = json.loads(warning_out)
        self.assertTrue(warning_report["ok"])
        self.assertGreater(warning_report["warningCount"], 0)
        self.assertIn("ucp_content_type", codes(warning_report["targets"][0]["findings"]))
        self.assertIsNone(warning_report["nextStep"])
        self.assertEqual(strict, 1)

    def test_from_env_writes_github_output(self):
        output = Path(os.environ.get("TMPDIR", "/tmp")) / "mpp-ucp-github-output.txt"
        summary = Path(os.environ.get("TMPDIR", "/tmp")) / "mpp-ucp-summary.md"
        if output.exists():
            output.unlink()
        if summary.exists():
            summary.unlink()

        def route(method, path):
            return 402, [("Access-Control-Expose-Headers", "*")], b""

        with Server(route) as server:
            code, stdout, _err = run_cli(
                ["--from-env", "--summary", str(summary)],
                env={
                    "INPUT_URL": server.url,
                    "INPUT_TIMEOUT_SECONDS": "5",
                    "INPUT_STRICT": "false",
                    "GITHUB_OUTPUT": str(output),
                    "GITHUB_ACTIONS": "true",
                },
            )
        self.assertEqual(code, 1, stdout)
        self.assertIn("probe_refused", stdout)
        text = output.read_text(encoding="utf-8")
        self.assertIn("ok=false", text)
        self.assertIn("error_count=1", text)
        self.assertIn("protocol=", text)
        summary_text = summary.read_text(encoding="utf-8")
        self.assertIn(LAB, summary_text)
        self.assertIn(START, summary_text)


class CopyTests(unittest.TestCase):
    def test_public_files_branding_and_hygiene(self):
        skill = SKILL.read_text(encoding="utf-8")
        readme = (ACTION / "README.md").read_text(encoding="utf-8")
        action = (ACTION / "action.yml").read_text(encoding="utf-8")
        license_text = (ACTION / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: mpp-and-ucp-check\n"))
        self.assertIn("icon: globe", action)
        self.assertIn("color: green", action)
        self.assertIn("using: composite", action)
        self.assertIn("mpp_ucp_check.py", action)
        self.assertIn("INPUT_URL:", action)
        self.assertIn("INPUT_UCP_ORIGIN:", action)
        self.assertIn("MIT", license_text)
        for text in (skill, readme):
            self.assertIn("contact@neomorphic.io", text)
            self.assertIn(LAB, text)
            self.assertIn(START, text)
            self.assertIn("--url", text)
            self.assertIn("--ucp-origin", text)
            self.assertIn(USER_AGENT, text)
            self.assertIn("exit", text.lower())
            for code in ("0", "1", "2"):
                self.assertIn(f"`{code}`" if text is skill else "Exit 0" if code == "0" else code, text)
            self.assertIn("epistemedeus/x402-data-gateway-skills/actions/mpp-and-ucp-check@", text)
            self.assertIn("receipt_required", text)
            self.assertIn("WWW-Authenticate", text)
            self.assertIn("agents.tomba.io", text)
            self.assertIn("www.arhaus.com", text)
        self.assertIn("QA marker header set to 1", readme)
        self.assertIn("X-Pilot-QA", (ACTION / "mpp_ucp_check.py").read_text(encoding="utf-8"))
        self.assertIn("Exit 0", readme)
        self.assertIn("Exit 1", readme)
        self.assertIn("Exit 2", readme)
        self.assertIn("`0`", skill)
        self.assertIn("`1`", skill)
        self.assertIn("`2`", skill)
        blob = []
        allowed = {".py", ".md", ".yml", ".yaml", ".json", ""}
        for directory in (ACTION, SKILL.parent):
            for path in directory.rglob("*"):
                if path.is_file() and path.suffix.lower() in allowed and "__pycache__" not in path.parts:
                    blob.append(path.read_text(encoding="utf-8"))
        text = "\n".join(blob)
        self.assertNotIn("\u2013", text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("abuse" + "@", text.lower())
        self.assertNotIn("Neomorphic " + "LLC", text)


if __name__ == "__main__":
    unittest.main()
