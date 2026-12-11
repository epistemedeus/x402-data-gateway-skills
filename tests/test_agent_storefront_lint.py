#!/usr/bin/env python3
"""Local mock checks for the unpaid agent storefront linter."""

from __future__ import annotations

import importlib.util
import io
import json
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "actions" / "agent-storefront-lint"
SKILL = ROOT / "skills" / "agent-storefront-lint" / "SKILL.md"

ESCALATION = (
    "https://neomorphic.io/commons/units.json",
    "https://neomorphic.io/lab/",
    "https://samedaydesk.com/start.md",
    "https://ein.llc/skill.md",
)


def load_checker():
    spec = importlib.util.spec_from_file_location("agent_storefront_lint", ACTION / "agent_storefront_lint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LINT = load_checker()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        names = [key.lower() for key in self.headers.keys()]
        self.server.calls.append({"method": "GET", "path": path, "headers": names})
        status, headers, payload = self.server.routes(path, self)
        data = payload.encode() if isinstance(payload, str) else payload
        self.send_response(status)
        for key, value in headers:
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


def run_cli(args):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = LINT.main(args)
    return code, stdout.getvalue(), stderr.getvalue()


def text(body, content_type="text/plain; charset=utf-8", extra=()):
    return 200, [("Content-Type", content_type), *extra], body


def missing():
    return 404, [("Content-Type", "text/plain")], "missing"


AUTH = "# Auth\n\nCredential flow. No free GET is listed.\n"
BILLING = "# Billing\n\nTerms stay with the live challenge.\n"
LLMS = "# Example\n\n> A short summary.\n"
CARD = json.dumps({"name": "Example"})
X402 = json.dumps({"version": 1, "resources": []})


def base_routes(extra):
    table = {
        "/auth.md": text(AUTH, "text/markdown"),
        "/AUTH.md": text(AUTH, "text/markdown"),
        "/billing.md": text(BILLING, "text/markdown"),
        "/BILLING.md": text(BILLING, "text/markdown"),
        "/llms.txt": text(LLMS),
        "/.well-known/agent-card.json": text(CARD, "application/json"),
        "/.well-known/x402": text(X402, "application/json"),
    }
    table.update(extra)

    def routes(path, _handler):
        return table.get(path, missing())

    return routes


class StorefrontLintTest(unittest.TestCase):
    def test_clean_origin_has_no_escalation_links(self):
        httpd = serve(base_routes({}))
        self.addCleanup(stop, httpd)
        code, stdout, stderr = run_cli(["--url", httpd.base, "--json", "--no-units", "--annotations"])
        report = json.loads(stdout)
        self.assertEqual(code, 0, stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["errorCount"], 0)
        self.assertEqual(report["warningCount"], 0)
        self.assertFalse(report["paid"])
        self.assertTrue(report["readOnly"])
        self.assertEqual(report["method"], "GET")
        self.assertEqual(report["contact"], "contact@neomorphic.io")
        blob = stdout + stderr
        for url in ESCALATION:
            self.assertNotIn(url, blob)
        self.assertEqual(httpd.posts, [])
        for call in httpd.calls:
            self.assertEqual(call["method"], "GET")
            self.assertNotIn("payment-signature", call["headers"])
            self.assertNotIn("x-payment", call["headers"])

    def test_auth_case_mismatch_cites_links_only_on_the_error(self):
        httpd = serve(base_routes({"/AUTH.md": missing()}))
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base + "/auth.md", "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        finding = next(item for item in report["findings"] if item["code"] == "auth_case_mismatch")
        self.assertEqual(finding["severity"], "error")
        self.assertIn("/auth.md returned HTTP 200", finding["message"])
        self.assertIn("/AUTH.md returned HTTP 404", finding["message"])
        for url in ESCALATION:
            self.assertIn(url, finding["remediation"])
        self.assertIsNone(finding["unit"])
        self.assertIn("No unit id was invented", finding["remediation"])

    def test_billing_uppercase_only_is_the_same_mismatch(self):
        httpd = serve(base_routes({"/billing.md": missing()}))
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        codes = [item["code"] for item in report["findings"]]
        self.assertIn("billing_case_mismatch", codes)

    def test_both_absent_is_a_warning_without_escalation(self):
        httpd = serve(base_routes({"/auth.md": missing(), "/AUTH.md": missing()}))
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 0)
        finding = next(item for item in report["findings"] if item["code"] == "auth_absent")
        self.assertEqual(finding["severity"], "warning")
        self.assertIsNone(finding["remediation"])
        self.assertNotIn("https://neomorphic.io/lab/", json.dumps(finding))
        strict, _out, _err = run_cli(["--url", httpd.base, "--json", "--no-units", "--strict"])
        self.assertEqual(strict, 1)

    def test_free_get_402_without_payment_required(self):
        auth = (
            "# Auth\n\n"
            "### Free discovery, no auth\n\n"
            "- GET {base}/api/free/demo\n\n"
            "### Paid routes\n\n"
            "- GET {base}/api/x402/paid\n"
        ).format(base="{base}")
        # format after the server exists
        holder = {}

        def routes(path, _handler):
            base = holder["base"]
            body = auth.format(base=base)
            table = {
                "/auth.md": text(body, "text/markdown"),
                "/AUTH.md": text(body, "text/markdown"),
                "/billing.md": text(BILLING, "text/markdown"),
                "/BILLING.md": text(BILLING, "text/markdown"),
                "/llms.txt": text(LLMS),
                "/.well-known/agent-card.json": text(CARD, "application/json"),
                "/.well-known/x402": text(X402, "application/json"),
                "/api/free/demo": (402, [("Content-Type", "application/json")], '{"error":"payment"}'),
                "/api/x402/paid": (500, [("Content-Type", "text/plain")], "should-not-run"),
            }
            return table.get(path, missing())

        httpd = serve(routes)
        holder["base"] = httpd.base
        self.addCleanup(stop, httpd)
        code, stdout, stderr = run_cli(["--url", httpd.base, "--json", "--no-units", "--annotations"])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        finding = next(item for item in report["findings"] if item["code"] == "free_get_402_missing_payment_required")
        self.assertIn("/api/free/demo", finding["message"])
        self.assertNotIn("payment", finding["message"].split("without", 1)[-1])
        self.assertNotIn("do-not-copy", stdout)
        paths = [call["path"] for call in httpd.calls]
        self.assertIn("/api/free/demo", paths)
        self.assertNotIn("/api/x402/paid", paths)
        self.assertIn("::error title=free_get_402_missing_payment_required::", stderr)
        for url in ESCALATION:
            self.assertIn(url, stderr)

    def test_free_get_402_with_header_does_not_copy_the_value(self):
        holder = {}

        def routes(path, _handler):
            body = "# Auth\n\n### Free, no payment\n\n- GET " + holder["base"] + "/api/free/listed\n"
            table = {
                "/auth.md": text(body, "text/markdown"),
                "/AUTH.md": text(body, "text/markdown"),
                "/billing.md": text(BILLING, "text/markdown"),
                "/BILLING.md": text(BILLING, "text/markdown"),
                "/llms.txt": text(LLMS),
                "/.well-known/agent-card.json": text(CARD, "application/json"),
                "/.well-known/x402": text(X402, "application/json"),
                "/api/free/listed": (
                    402,
                    [("Content-Type", "application/json"), ("PAYMENT-REQUIRED", "do-not-copy")],
                    "{}",
                ),
            }
            return table.get(path, missing())

        httpd = serve(routes)
        holder["base"] = httpd.base
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        finding = next(item for item in report["findings"] if item["code"] == "free_get_returns_402")
        self.assertIn("present (11 bytes)", finding["message"])
        self.assertNotIn("do-not-copy", stdout)
        probe = next(item for item in report["probes"] if item["url"].endswith("/api/free/listed"))
        self.assertTrue(probe["paymentRequired"])
        self.assertEqual(probe["paymentRequiredBytes"], 11)

    def test_index_routes_are_probed_and_paid_urls_are_not(self):
        holder = {}

        def routes(path, _handler):
            base = holder["base"]
            body = "# Auth\n\n### Free daily sample routes\n\n- GET " + base + "/api/free/x\n"
            index = json.dumps({
                "routes": ["/api/free/web-read"],
                "paid": base + "/api/x402/paid",
                "examples": [{"free": base + "/api/free/web-read", "paid": base + "/api/x402/paid"}],
            })
            table = {
                "/auth.md": text(body, "text/markdown"),
                "/AUTH.md": text(body, "text/markdown"),
                "/billing.md": text(BILLING, "text/markdown"),
                "/BILLING.md": text(BILLING, "text/markdown"),
                "/llms.txt": text(LLMS),
                "/.well-known/agent-card.json": text(CARD, "application/json"),
                "/.well-known/x402": text(X402, "application/json"),
                "/api/free/x": text(index, "application/json"),
                "/api/free/web-read": (402, [("Content-Type", "application/json")], "{}"),
                "/api/x402/paid": (500, [("Content-Type", "text/plain")], "no"),
            }
            return table.get(path, missing())

        httpd = serve(routes)
        holder["base"] = httpd.base
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        self.assertTrue(any(item["code"] == "free_get_402_missing_payment_required" for item in report["findings"]))
        paths = [call["path"] for call in httpd.calls]
        self.assertIn("/api/free/web-read", paths)
        self.assertNotIn("/api/x402/paid", paths)

    def test_template_and_off_host_urls_are_not_requested(self):
        holder = {}

        def routes(path, _handler):
            base = holder["base"]
            body = (
                "# Auth\n\n### Free discovery\n\n"
                "- GET " + base + "/search?q={query}\n"
                "- GET http://127.0.0.1:1/secret\n"
            )
            table = {
                "/auth.md": text(body, "text/markdown"),
                "/AUTH.md": text(body, "text/markdown"),
                "/billing.md": text(BILLING, "text/markdown"),
                "/BILLING.md": text(BILLING, "text/markdown"),
                "/llms.txt": text(LLMS),
                "/.well-known/agent-card.json": text(CARD, "application/json"),
                "/.well-known/x402": text(X402, "application/json"),
                "/secret": (200, [("Content-Type", "text/plain")], "secret"),
            }
            return table.get(path, missing())

        httpd = serve(routes)
        holder["base"] = httpd.base
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units", "--timeout", "2"])
        report = json.loads(stdout)
        paths = [call["path"] for call in httpd.calls]
        self.assertNotIn("/secret", paths)
        self.assertTrue(any(item["reason"] == "template" for item in report["skipped"]))
        self.assertTrue(any(item["reason"] == "off_host" for item in report["skipped"]))
        self.assertEqual(code, 0)
        self.assertNotIn("https://neomorphic.io/lab/", stdout)

    def test_llms_redirect_loop(self):
        def routes(path, handler):
            if path == "/llms.txt":
                target = handler.server.base + "/llms.txt"
                return 302, [("Location", target), ("Content-Type", "text/plain")], ""
            return base_routes({})(path, handler)

        httpd = serve(routes)
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        self.assertTrue(any(item["code"] == "llms_txt_redirect_loop" for item in report["findings"]))

    def test_llms_html_and_missing_h1(self):
        httpd = serve(base_routes({"/llms.txt": text("<!DOCTYPE html><html></html>", "text/html")}))
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        self.assertEqual(code, 1)
        self.assertIn("llms_txt_html", stdout)

        httpd2 = serve(base_routes({"/llms.txt": text("no heading\n")}))
        self.addCleanup(stop, httpd2)
        code, stdout, _stderr = run_cli(["--url", httpd2.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 0)
        self.assertTrue(any(item["code"] == "llms_txt_missing_h1" for item in report["findings"]))

    def test_x402_document_shape_and_private_url_refusal(self):
        httpd = serve(base_routes({"/.well-known/x402": text("{}", "application/json")}))
        self.addCleanup(stop, httpd)
        code, stdout, _stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        report = json.loads(stdout)
        self.assertEqual(code, 0)
        self.assertTrue(any(item["code"] == "x402_well_known_shape" for item in report["findings"]))
        code, _stdout, stderr = run_cli(["--url", "http://169.254.169.254/", "--no-units"])
        self.assertEqual(code, 2)
        self.assertIn("does not send", stderr)

    def test_malformed_x402_kind_is_a_finding_and_valid_shape_recovers(self):
        document = {"x402Version": 2, "kind": {"unexpected": True}}

        def routes(path, handler):
            if path == "/.well-known/x402":
                return text(json.dumps(document), "application/json")
            return base_routes({})(path, handler)

        httpd = serve(routes)
        self.addCleanup(stop, httpd)
        args = ["--url", httpd.base, "--json", "--no-units", "--strict"]
        code, stdout, stderr = run_cli(args)
        self.assertEqual(code, 1)
        self.assertIn("x402_well_known_shape", stdout)
        self.assertNotIn("Traceback", stderr)
        document["kind"] = "resource-server"
        code, stdout, _stderr = run_cli(args)
        self.assertEqual(code, 0, stdout)

    def test_discovery_skips_non_get_and_credential_urls(self):
        def routes(path, handler):
            base = httpd.base
            auth = (
                "# Auth\n\n## Free discovery\n"
                f"- POST {base}/submit; GET {base}/safe?q=example\n"
                f"- GET {base}/private?access_token=fixture-credential\n"
                f"- GET http://user:fixture-credential@{base.split('://')[1]}/private\n"
            )
            body = json.dumps({"examples": [{"method": "POST", "url": "/submit"}]})
            return base_routes({
                "/auth.md": text(auth), "/AUTH.md": text(auth),
                "/safe": text(body, "application/json"),
            })(path, handler)

        httpd = serve(routes)
        self.addCleanup(stop, httpd)
        code, stdout, stderr = run_cli(["--url", httpd.base, "--json", "--no-units"])
        self.assertEqual(code, 0, stdout)
        self.assertEqual([call["path"] for call in httpd.calls][-1], "/safe")
        self.assertNotIn("/submit", [call["path"] for call in httpd.calls])
        self.assertNotIn("/private", [call["path"] for call in httpd.calls])
        self.assertNotIn("fixture-credential", stdout + stderr)

    def test_matching_unit_is_copied_and_unmatched_catalog_invents_nothing(self):
        httpd = serve(base_routes({"/AUTH.md": missing()}))
        self.addCleanup(stop, httpd)
        units = {
            "data": [
                {
                    "id": "ku_test_case",
                    "extensions": {"neomorphic:code": "auth_case_mismatch"},
                    "insight": {"summary": "Publish both spellings.", "action": "Add the missing file."},
                },
                {
                    "id": "ku_other",
                    "extensions": {"neomorphic:title": "unrelated"},
                    "insight": {"summary": "Not this finding."},
                },
            ]
        }
        path = Path(httpd.base.replace("http://", "").replace(":", "_") + ".json")
        # write beside the test via a temp file in the action dir's parent tmp
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            units_path = Path(directory) / "units.json"
            units_path.write_text(json.dumps(units), encoding="utf-8")
            code, stdout, _stderr = run_cli([
                "--url", httpd.base, "--json", "--units-file", str(units_path),
            ])
        report = json.loads(stdout)
        self.assertEqual(code, 1)
        finding = next(item for item in report["findings"] if item["code"] == "auth_case_mismatch")
        self.assertEqual(finding["unit"]["id"], "ku_test_case")
        self.assertTrue(finding["unit"]["catalogMatch"])
        self.assertEqual(finding["unit"]["summary"], "Publish both spellings.")
        self.assertNotIn("ku_other", stdout)

    def test_usage_and_github_output(self):
        code, _stdout, stderr = run_cli([])
        self.assertEqual(code, 2)
        self.assertIn("contact@neomorphic.io", stderr)
        httpd = serve(base_routes({}))
        self.addCleanup(stop, httpd)
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            output = Path(directory) / "github.txt"
            import os
            previous = os.environ.get("GITHUB_OUTPUT")
            os.environ["GITHUB_OUTPUT"] = str(output)
            os.environ["INPUT_URL"] = httpd.base
            os.environ["INPUT_STRICT"] = "false"
            os.environ["INPUT_TIMEOUT_SECONDS"] = "5"
            os.environ["INPUT_MAX_PROBES"] = "4"
            os.environ["INPUT_UNITS_URL"] = "https://neomorphic.io/commons/units.json"
            try:
                code, stdout, _stderr = run_cli(["--from-env", "--no-units", "--json"])
            finally:
                if previous is None:
                    os.environ.pop("GITHUB_OUTPUT", None)
                else:
                    os.environ["GITHUB_OUTPUT"] = previous
                for key in ("INPUT_URL", "INPUT_STRICT", "INPUT_TIMEOUT_SECONDS", "INPUT_MAX_PROBES", "INPUT_UNITS_URL"):
                    os.environ.pop(key, None)
            self.assertEqual(code, 0, stdout)
            text_out = output.read_text(encoding="utf-8")
            self.assertIn("ok=true", text_out)
            self.assertIn("AGENT_STOREFRONT_JSON", text_out)

    def test_public_files_avoid_forbidden_marks(self):
        files = [
            path
            for path in ACTION.rglob("*")
            if path.is_file() and path.suffix != ".pyc" and "__pycache__" not in path.parts
        ]
        files.append(SKILL)
        self.assertGreater(len(files), 3)
        for path in files:
            text_value = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text_value, str(path))
            self.assertNotIn("\u2013", text_value, str(path))
            self.assertNotIn("abuse@", text_value, str(path))
            self.assertNotIn("seller-integrity-audit", text_value, str(path))
            self.assertNotIn("Neomorphic" + " LLC", text_value, str(path))
        action = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", action)
        self.assertIn("agent_storefront_lint.py", action)
        skill = SKILL.read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\n"))
        self.assertIn("\nname: agent-storefront-lint\n", skill)
        self.assertIn("\ndescription: ", skill)
        self.assertNotIn("internal: true", skill)
        self.assertIn("https://neomorphic.io/commons/units.json", skill)
        self.assertIn("actions/agent-storefront-lint/agent_storefront_lint.py", skill)
        self.assertIn("MIT License", (ACTION / "LICENSE").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
