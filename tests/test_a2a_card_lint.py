#!/usr/bin/env python3
"""Local mock checks for the unpaid A2A card linter."""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "actions" / "a2a-card-lint"


def load_checker():
    spec = importlib.util.spec_from_file_location("a2a_card_lint", ACTION / "a2a_card_lint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A2A = load_checker()


def card_v03(**overrides):
    card = {
        "name": "Example",
        "description": "Example agent",
        "url": "https://example.com/a2a",
        "version": "1.0.0",
        "protocolVersion": "0.3",
        "capabilities": {"streaming": False},
        "skills": [{"id": "echo", "name": "Echo", "description": "Echoes.", "tags": ["echo"]}],
    }
    card.update(overrides)
    return card


def card_v10(**overrides):
    card = {
        "name": "Example",
        "description": "Example agent",
        "version": "1.0.0",
        "supportedInterfaces": [
            {"url": "https://example.com/a2a/v1", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}
        ],
        "capabilities": {"streaming": False},
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": [{"id": "echo", "name": "Echo", "description": "Echoes.", "tags": ["echo"]}],
    }
    card.update(overrides)
    return card


def b64url(obj):
    raw = json.dumps(obj, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.server.calls.append({"method": "GET", "path": self.path})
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


class A2ACardLintTest(unittest.TestCase):
    def test_v03_and_v10_pass(self):
        def routes(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, card_v03())
            return json_response(404, "missing", "text/plain")

        httpd = serve(routes)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["generation"], "0.3")
        self.assertEqual(report["endpointUrls"], ["https://example.com/a2a"])
        self.assertEqual(len(httpd.calls), 1)
        self.assertEqual(httpd.posts, [])
        self.assertFalse(report["paid"])

        def routes_v10(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, card_v10())
            return json_response(404, "missing", "text/plain")

        httpd = serve(routes_v10)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["generation"], "1.0")
        self.assertEqual(report["endpointUrls"], ["https://example.com/a2a/v1"])

    def test_missing_fields_and_url_hygiene(self):
        def routes(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, {"version": "1", "capabilities": [], "skills": []})
            return json_response(404, "no", "text/plain")

        httpd = serve(routes)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        codes = {item["code"] for item in report["findings"]}
        self.assertIn("missing_field", codes)
        finding = next(item for item in report["findings"] if item["code"] == "missing_field")
        self.assertIn("https://neomorphic.io/commons/units.json", finding["remediation"])
        self.assertIn("https://neomorphic.io/lab/", finding["remediation"])
        self.assertIn("https://ein.llc/skill.md", finding["remediation"])

        def bad_url(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, card_v03(url="http://example.com/a2a"))
            return json_response(404, "no", "text/plain")

        httpd = serve(bad_url)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "url_hygiene" for item in report["findings"]))

        def userinfo(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, card_v03(url="https://user:pass@example.com/a2a"))
            return json_response(404, "no", "text/plain")

        httpd = serve(userinfo)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any("userinfo" in item["message"] for item in report["findings"]))

    def test_legacy_fallback_malformed_primary_and_both_missing(self):
        legacy = card_v03(name="Legacy")

        def malformed(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, "{not-json")
            if path.endswith("/agent.json"):
                return json_response(200, legacy)
            return json_response(404, "no", "text/plain")

        httpd = serve(malformed)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "malformed_json" for item in report["findings"]))
        self.assertEqual(report["name"], "Legacy")
        self.assertTrue(any(item["code"] == "legacy_agent_json" for item in report["recoveries"]))
        self.assertTrue(any(item["code"] == "legacy_agent_json" and item["severity"] == "warning" for item in report["findings"]))

        def missing_primary(path, handler):
            if path.endswith("/agent.json"):
                return json_response(200, legacy)
            return 404, [("Content-Type", "text/plain")], "missing", []

        loaded = {A2A.UNIT_LEGACY: {"id": A2A.UNIT_LEGACY, "insight": {"summary": "Use agent-card.json.", "action": "Fetch the new path first."}}}
        httpd = serve(missing_primary)
        try:
            report = A2A.check_endpoint(httpd.base, units=loaded, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        warning = next(item for item in report["findings"] if item["code"] == "legacy_agent_json")
        self.assertEqual(warning["unit"]["summary"], "Use agent-card.json.")
        stdout = io.StringIO()
        httpd = serve(missing_primary)
        try:
            with redirect_stdout(stdout), redirect_stderr(io.StringIO()):
                code = A2A.main(["--url", httpd.base, "--strict", "--no-units", "--timeout", "3"])
        finally:
            stop(httpd)
        self.assertEqual(code, 1)

        def neither(path, handler):
            return 404, [("Content-Type", "text/plain")], "missing", []

        httpd = serve(neither)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "card_missing" for item in report["findings"]))
        self.assertEqual(httpd.posts, [])

    def test_signature_structure(self):
        protected = b64url({"alg": "EdDSA", "kid": "key-1"})
        good = card_v03(signatures=[{"protected": protected, "signature": "abc"}])

        def routes(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, good)
            return json_response(404, "no", "text/plain")

        httpd = serve(routes)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["signatureVerification"], "structure-only")
        self.assertEqual(report["signaturesChecked"], 1)

        cases = [
            ([{"signature": "abc"}], "signature_protected"),
            ([{"protected": protected, "signature": "abc", "payload": "not-detached"}], "signature_not_detached"),
            ([{"protected": b64url({"alg": "none", "kid": "k"}), "signature": "abc"}], "signature_alg"),
            ([{"protected": protected, "signature": "abc", "header": "nope"}], "signature_header"),
            ([{"protected": "!!!", "signature": "abc"}], "signature_protected"),
        ]
        for signatures, code in cases:
            def routes(path, handler, signatures=signatures):
                if path.endswith("/agent-card.json"):
                    return json_response(200, card_v03(signatures=signatures))
                return json_response(404, "no", "text/plain")

            httpd = serve(routes)
            try:
                report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
            finally:
                stop(httpd)
            self.assertTrue(any(item["code"] == code for item in report["findings"]), code)

    def test_units_file_cli_and_non_scalar_jws_payloads(self):
        signature = {"protected": b64url({"alg": "EdDSA", "kid": "key-1"}), "signature": "abc"}
        selected = {"payload": None}

        def routes(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, card_v03(signatures=[{**signature, **selected}]))
            return json_response(404, "no", "text/plain")

        httpd = serve(routes)
        self.addCleanup(stop, httpd)
        with TemporaryDirectory() as workspace:
            units = Path(workspace) / "units.json"
            args = ["--url", httpd.base, "--json", "--units-file", str(units), "--timeout", "3"]
            units.write_text("[", encoding="utf-8")
            with redirect_stdout(io.StringIO()) as invalid_out, redirect_stderr(io.StringIO()) as invalid_err:
                self.assertEqual(A2A.main(args), 2)
            self.assertEqual(invalid_out.getvalue(), "")
            self.assertIn("units file:", invalid_err.getvalue())
            self.assertEqual(httpd.calls, [])

            units.write_text('{"data":[]}', encoding="utf-8")
            for value, expected_exit in ((None, 0), ({}, 1), ([], 1), ({"value": "fixture"}, 1), (["fixture"], 1), ("", 0)):
                with self.subTest(value=value):
                    selected["payload"] = value
                    with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
                        self.assertEqual(A2A.main(args), expected_exit)
                    result = json.loads(output.getvalue())
                    self.assertEqual(result["ok"], expected_exit == 0)
                    self.assertEqual(result["signatureVerification"], "structure-only")
                    findings = {row["code"] for row in result["findings"]}
                    self.assertEqual("signature_not_detached" in findings, expected_exit == 1)
                    self.assertNotIn("units_unavailable", findings)
                    self.assertEqual(errors.getvalue(), "")
        self.assertEqual(httpd.posts, [])

    def test_header_budget_boundary_and_live_response(self):
        under = A2A.header_block_size(200, "OK", [("X", "a" * 8166)])
        over = A2A.header_block_size(200, "OK", [("X", "a" * 8167)])
        self.assertEqual(under["block"], 8190)
        self.assertEqual(over["block"], 8191)
        self.assertLessEqual(under["maxLine"], A2A.HEADER_LIMIT)
        line = A2A.header_block_size(200, "OK", [("X", "b" * 8186)])
        self.assertEqual(line["maxLine"], 8191)
        report = A2A.new_report("http://127.0.0.1/")
        A2A.check_header_budget(report, {"status": 200, "reason": "OK", "headers": [("X", "a" * 8166)], "url": "u"}, "u")
        self.assertFalse(any(item["code"] == "response_header_too_large" for item in report["findings"]))
        A2A.check_header_budget(report, {"status": 200, "reason": "OK", "headers": [("X", "a" * 8167)], "url": "u"}, "u")
        finding = next(item for item in report["findings"] if item["code"] == "response_header_too_large")
        self.assertIn("8190", finding["message"])
        self.assertIn("https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers", " ".join(finding["spec"]))
        self.assertIn("was not attached", finding["message"])

        def routes(path, handler):
            if path.endswith("/agent-card.json"):
                return 200, [("Content-Type", "application/json")], json.dumps(card_v03()), [("X-Pad", "p" * 9000)]
            return json_response(404, "no", "text/plain")

        httpd = serve(routes)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "response_header_too_large" for item in report["findings"]))

    def test_grpc_content_type_recovery_and_cli(self):
        grpc = card_v10(
            supportedInterfaces=[{"url": "grpc.example.com:443", "protocolBinding": "GRPC", "protocolVersion": "1.0"}]
        )

        def routes(path, handler):
            if path.endswith("/agent-card.json"):
                return json_response(200, grpc, "text/html")
            return json_response(404, "no", "text/plain")

        httpd = serve(routes)
        try:
            report = A2A.check_endpoint(httpd.base, units={}, timeout=3)
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = A2A.main(["--url", httpd.base, "--json", "--annotations", "--no-units", "--timeout", "3"])
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["endpointUrls"], ["grpc.example.com:443"])
        self.assertTrue(any(item["code"] == "parsed_despite_content_type" for item in report["recoveries"]))
        self.assertEqual(code, 0)
        payload = json.loads(stdout.getvalue())
        self.assertTrue(payload["ok"])
        self.assertIn("::warning", stderr.getvalue())
        text = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", text)
        self.assertIn("a2a_card_lint.py", text)
        self.assertTrue((ACTION / "a2a_card_lint.py").stat().st_mode & 0o111)
        for path in list(ACTION.rglob("*")) + list((ROOT / "skills" / "a2a-card-lint").rglob("*")):
            if not path.is_file() or path.suffix not in {".py", ".md", ".yml", ""} or "__pycache__" in path.parts:
                continue
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", raw, path)
            self.assertNotIn("\u2013", raw, path)
            self.assertNotIn("abuse@", raw.lower(), path)
            self.assertNotIn("Neomorphic" + " LLC", raw, path)

    def test_action_contains_the_standalone_commons_helper(self):
        loaded = Path(A2A.load_commons_candidate().__file__).resolve()
        self.assertEqual(loaded, (ACTION / "commons_candidate.py").resolve())
        self.assertEqual(loaded.read_bytes(), (ROOT / "tools" / "commons_candidate.py").read_bytes())

    def test_report_to_commons_is_opt_in_and_skips_known_units(self):
        def incomplete(path, handler):
            if path.endswith("/agent-card.json"):
                card = card_v03()
                card.pop("name")
                return json_response(200, card)
            return json_response(404, "no", "text/plain")

        httpd = serve(incomplete)
        good = None
        gone = None
        try:
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                code = A2A.main([
                    "--url", httpd.base, "--no-units", "--json", "--timeout", "3", "--report-to-commons",
                ])
            report = json.loads(out.getvalue())
            self.assertEqual(code, 1)
            envelope = report["commonsCandidates"]
            self.assertIs(envelope["publish"], False)
            self.assertIs(envelope["network_write"], False)
            self.assertEqual(A2A.load_commons_candidate().validate_envelope(envelope), [])
            codes = {unit["extensions"]["neomorphic:signature"]["code"] for unit in envelope["units"]}
            self.assertIn("missing_field", codes)
            self.assertEqual(envelope["units"][0]["extensions"]["neomorphic:escalation"], "mcp-a2a")
            for unit in envelope["units"]:
                self.assertNotIn("publish", unit)
            quiet = io.StringIO()
            with redirect_stdout(quiet), redirect_stderr(io.StringIO()):
                A2A.main(["--url", httpd.base, "--no-units", "--json", "--timeout", "3"])
            self.assertNotIn("commonsCandidates", json.loads(quiet.getvalue()))

            gone = serve(lambda path, handler: json_response(404, "no", "text/plain"))
            gone_out = io.StringIO()
            with redirect_stdout(gone_out), redirect_stderr(io.StringIO()):
                gone_code = A2A.main([
                    "--url", gone.base, "--no-units", "--json", "--timeout", "3", "--report-to-commons",
                ])
            gone_report = json.loads(gone_out.getvalue())
            self.assertEqual(gone_code, 1)
            reasons = [row["reason"] for row in gone_report["commonsCandidates"].get("skipped", [])]
            self.assertIn("known-unit-not-in-catalog", reasons)
            emitted = {
                unit["extensions"]["neomorphic:signature"]["code"]
                for unit in gone_report["commonsCandidates"]["units"]
            }
            self.assertNotIn("card_missing", emitted)

            def ok(path, handler):
                if path.endswith("/agent-card.json"):
                    return json_response(200, card_v03())
                return json_response(404, "no", "text/plain")

            good = serve(ok)
            passed = io.StringIO()
            with redirect_stdout(passed), redirect_stderr(io.StringIO()):
                pass_code = A2A.main([
                    "--url", good.base, "--no-units", "--json", "--timeout", "3", "--report-to-commons",
                ])
            self.assertEqual(pass_code, 0)
            self.assertEqual(json.loads(passed.getvalue())["commonsCandidates"]["units"], [])
        finally:
            stop(httpd)
            if gone is not None:
                stop(gone)
            if good is not None:
                stop(good)


if __name__ == "__main__":
    unittest.main()
