#!/usr/bin/env python3
"""Local checks for the unpaid x402 wire watch."""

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

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "actions" / "x402-wire-watch"
SKILL = ROOT / "skills" / "x402-wire-watch" / "SKILL.md"
TEMPLATES = ROOT / "templates" / "agent-storefront"
SELLER = "https://samedaydesk.com/start.md"
BUSINESS = "https://ein.llc/skill.md"


def load_checker():
    spec = importlib.util.spec_from_file_location(
        "x402_wire_watch",
        ACTION / "x402_wire_watch.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WATCH = load_checker()


def unit(unit_id, code, summary, extra=""):
    return {
        "id": unit_id,
        "extensions": {
            "neomorphic:signature": {"code": code},
            "neomorphic:title": summary,
            "neomorphic:fix": {"summary": summary, "steps": ["Apply the catalog fix."]},
        },
        "insight": {"summary": extra or summary, "action": summary},
    }


HEADER_UNIT = unit(
    "ku_fixture_header",
    "payment-required-header-too-large",
    "Keep the encoded PAYMENT-REQUIRED header under 8,190 bytes.",
    "aiohttp fails a header line over 8190 bytes.",
)
CORS_UNIT = unit(
    "ku_fixture_cors",
    "cors-payment-headers-not-exposed",
    "Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE.",
    "Access-Control-Expose-Headers must expose PAYMENT-REQUIRED.",
)
TAGS_UNIT = unit(
    "ku_fixture_tags",
    "resource-tags-over-cap",
    "Keep resource.tags to at most 5 entries.",
    "resource.tags has more than 5 entries in the bazaar extension.",
)
DRIFT_UNIT = unit(
    "ku_fixture_drift",
    "status-drift",
    "Restore the baseline HTTP status.",
    "This status drift is a baseline mismatch.",
)
UNRELATED_UNIT = unit(
    "ku_unrelated",
    "something-else",
    "This record is not a wire failure.",
)


def snapshot(**overrides):
    base = {
        "url": "https://example.com/x402",
        "finalUrl": "https://example.com/x402",
        "kind": "x402",
        "status": 402,
        "headerBlockBytes": 180,
        "headerLines": [{"name": "Content-Type", "lineBytes": 32, "valueBytes": 16}],
        "payment": {
            "present": True,
            "valueBytes": 40,
            "fieldBytes": 58,
            "lineBytes": 60,
        },
        "expose": "PAYMENT-REQUIRED, PAYMENT-RESPONSE",
        "tags": ["one"],
        "tagsChecked": True,
        "decodeError": None,
        "error": None,
    }
    base.update(overrides)
    return base


def codes(findings):
    return [item["code"] for item in findings]


def by_code(findings, code):
    matches = [item for item in findings if item["code"] == code]
    if len(matches) != 1:
        raise AssertionError(f"{code} count {len(matches)} in {codes(findings)}")
    return matches[0]


class QuietHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.server.calls.append({
            "path": self.path,
            "headers": {key.lower(): value for key, value in self.headers.items()},
        })
        status, headers, body = self.server.route()
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Type", "application/json")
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


def challenge(tags):
    return json.dumps({"x402Version": 2, "resource": {"tags": tags}}, separators=(",", ":"))


def sized_challenge(value_bytes, tags=None):
    tags = list(tags or ["one"])
    head = '{"x402Version":2,"resource":{"tags":' + json.dumps(tags, separators=(",", ":")) + ',"note":"'
    tail = '"}}'
    filler = value_bytes - len(head.encode("utf-8")) - len(tail.encode("utf-8"))
    if filler < 1:
        raise AssertionError(f"value_bytes {value_bytes} is too small for a JSON challenge")
    return head + ("n" * filler) + tail


def expose():
    return ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, PAYMENT-RESPONSE")


def run_cli(args):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = WATCH.main(args)
    return code, stdout.getvalue(), stderr.getvalue()


def write_units(directory, records):
    path = directory / "units.json"
    path.write_text(json.dumps({"data": records}), encoding="utf-8")
    return path


class EvaluateTests(unittest.TestCase):
    def test_pass_has_no_findings_and_no_escalation(self):
        findings = WATCH.evaluate(snapshot(), 402, False, [HEADER_UNIT, CORS_UNIT, TAGS_UNIT])
        self.assertEqual(findings, [])

    def test_line_at_6500_and_8190_does_not_fail(self):
        at_warn = WATCH.evaluate(snapshot(payment={
            "present": True, "valueBytes": 6480, "fieldBytes": 6498, "lineBytes": 6500,
        }, headerBlockBytes=6500), None, False, [HEADER_UNIT])
        self.assertNotIn("payment_required_line_near_limit", codes(at_warn))
        self.assertNotIn("payment_required_line_over_limit", codes(at_warn))
        at_limit = WATCH.evaluate(snapshot(payment={
            "present": True, "valueBytes": 8170, "fieldBytes": 8188, "lineBytes": 8190,
        }, headerBlockBytes=8190), None, False, [HEADER_UNIT])
        self.assertIn("payment_required_line_near_limit", codes(at_limit))
        self.assertNotIn("payment_required_line_over_limit", codes(at_limit))
        warning = by_code(at_limit, "payment_required_line_near_limit")
        self.assertIsNone(warning["unit"])
        self.assertEqual(warning["escalation"], [])

    def test_line_above_6500_warns_without_cta(self):
        findings = WATCH.evaluate(snapshot(payment={
            "present": True, "valueBytes": 6481, "fieldBytes": 6499, "lineBytes": 6501,
        }, headerBlockBytes=200), None, False, [HEADER_UNIT])
        warning = by_code(findings, "payment_required_line_near_limit")
        self.assertEqual(warning["severity"], "warning")
        self.assertIsNone(warning["unit"])
        self.assertEqual(warning["escalation"], [])
        self.assertNotIn(SELLER, WATCH.render_text({"findings": findings, "targets": [], "units": {}, "ok": True, "errorCount": 0, "warningCount": 1, "version": "0.1.0"}))

    def test_line_above_8190_matches_catalog_unit(self):
        findings = WATCH.evaluate(snapshot(payment={
            "present": True, "valueBytes": 8171, "fieldBytes": 8189, "lineBytes": 8191,
        }, headerBlockBytes=8191), None, False, [HEADER_UNIT, UNRELATED_UNIT])
        error = by_code(findings, "payment_required_line_over_limit")
        self.assertIn("8190-byte budget", error["message"])
        self.assertNotIn("aiohttp fails", error["message"])
        self.assertEqual(error["unit"]["id"], "ku_fixture_header")
        self.assertIn("8,190", error["unit"]["fix"])
        self.assertEqual([item["url"] for item in error["escalation"]], [SELLER, BUSINESS])
        block = by_code(findings, "response_header_block_over_limit")
        self.assertIsNone(block["unit"])
        self.assertEqual(block["escalation"], [])

    def test_overflow_without_a_matching_record_has_no_cta(self):
        findings = WATCH.evaluate(snapshot(payment={
            "present": True, "valueBytes": 9000, "fieldBytes": 9018, "lineBytes": 9020,
        }, headerBlockBytes=9100), None, False, [UNRELATED_UNIT])
        error = by_code(findings, "payment_required_line_over_limit")
        self.assertIsNone(error["unit"])
        self.assertEqual(error["escalation"], [])
        self.assertIn("No Commons unit", error["unitNote"])
        rendered = WATCH.render_text({
            "findings": findings,
            "targets": [],
            "units": {},
            "ok": False,
            "errorCount": 2,
            "warningCount": 0,
            "version": "0.1.0",
        })
        self.assertNotIn(SELLER, rendered)
        self.assertNotIn(BUSINESS, rendered)
        self.assertNotIn("ku_", rendered)

    def test_header_block_above_6500_warns_and_above_8190_fails(self):
        warned = WATCH.evaluate(snapshot(headerBlockBytes=6501), None, False, [])
        self.assertIn("response_header_block_near_limit", codes(warned))
        failed = WATCH.evaluate(snapshot(headerBlockBytes=8191, payment={
            "present": True, "valueBytes": 10, "fieldBytes": 28, "lineBytes": 30,
        }), None, False, [])
        self.assertIn("response_header_block_over_limit", codes(failed))

    def test_cors_missing_and_wildcard_fail_and_match_unit(self):
        missing = WATCH.evaluate(snapshot(expose=None), None, False, [CORS_UNIT])
        error = by_code(missing, "cors_expose_headers_missing")
        self.assertEqual(error["unit"]["id"], "ku_fixture_cors")
        self.assertEqual(error["escalation"][0]["url"], SELLER)
        wildcard = WATCH.evaluate(snapshot(expose="*"), None, False, [CORS_UNIT])
        self.assertIn("cors_expose_headers_missing", codes(wildcard))
        self.assertIn("*", by_code(wildcard, "cors_expose_headers_missing")["message"])

    def test_cors_is_not_applied_to_a_plain_200(self):
        findings = WATCH.evaluate(snapshot(
            kind="a2a",
            status=200,
            payment={"present": False, "valueBytes": 0, "fieldBytes": 0, "lineBytes": 0},
            expose=None,
            tags=None,
            tagsChecked=False,
        ), None, False, [CORS_UNIT])
        self.assertEqual(findings, [])

    def test_tags_at_5_pass_and_above_5_fail(self):
        passed = WATCH.evaluate(snapshot(tags=["a", "b", "c", "d", "e"]), None, False, [TAGS_UNIT])
        self.assertNotIn("tags_over_cap", codes(passed))
        failed = WATCH.evaluate(snapshot(tags=["a", "b", "c", "d", "e", "f"]), None, False, [TAGS_UNIT])
        error = by_code(failed, "tags_over_cap")
        self.assertEqual(error["count"], 6)
        self.assertEqual(error["unit"]["id"], "ku_fixture_tags")
        self.assertEqual(error["escalation"][1]["url"], BUSINESS)
        unmatched = WATCH.evaluate(
            snapshot(tags=["a", "b", "c", "d", "e", "f"]),
            None,
            False,
            [HEADER_UNIT],
        )
        plain = by_code(unmatched, "tags_over_cap")
        self.assertIsNone(plain["unit"])
        self.assertEqual(plain["escalation"], [])

    def test_tags_not_array(self):
        findings = WATCH.evaluate(snapshot(tags="weather"), None, False, [])
        self.assertIn("tags_not_array", codes(findings))

    def test_status_drift_402_200_and_recovery(self):
        drifted = WATCH.evaluate(snapshot(status=200), 402, False, [DRIFT_UNIT])
        error = by_code(drifted, "status_drift_402_200")
        self.assertEqual(error["unit"]["id"], "ku_fixture_drift")
        self.assertEqual(len(error["escalation"]), 2)
        recovered = WATCH.evaluate(snapshot(status=402), 402, True, [DRIFT_UNIT])
        info = by_code(recovered, "status_recovered")
        self.assertEqual(info["severity"], "info")
        self.assertEqual(info["escalation"], [])
        self.assertIsNone(info["unit"])
        stable = WATCH.evaluate(snapshot(status=402), 402, False, [DRIFT_UNIT])
        self.assertEqual(stable, [])

    def test_status_5xx_drift_and_no_drift_without_baseline(self):
        drifted = WATCH.evaluate(snapshot(status=503), 200, False, [])
        error = by_code(drifted, "status_drift_5xx")
        self.assertIsNone(error["unit"])
        self.assertEqual(error["escalation"], [])
        quiet = WATCH.evaluate(snapshot(status=503), None, False, [DRIFT_UNIT])
        self.assertNotIn("status_drift_5xx", codes(quiet))

    def test_badge_colors(self):
        passing = WATCH.build_badge({"errorCount": 0, "warningCount": 0})
        self.assertEqual(passing, {
            "schemaVersion": 1,
            "label": "x402 wire watch",
            "message": "passing",
            "color": "brightgreen",
        })
        warning = WATCH.build_badge({"errorCount": 0, "warningCount": 2})
        self.assertEqual(warning["message"], "2 warnings")
        self.assertEqual(warning["color"], "yellow")
        failing = WATCH.build_badge({"errorCount": 1, "warningCount": 4})
        self.assertEqual(failing["message"], "1 failing")
        self.assertEqual(failing["color"], "red")

    def test_decode_base64_and_json_payment_required(self):
        import base64
        payload = {"resource": {"tags": ["a", "b", "c", "d", "e", "f"]}}
        encoded = base64.b64encode(json.dumps(payload).encode()).decode()
        self.assertEqual(len(WATCH.decode_payment_required(encoded)), 6)
        self.assertEqual(WATCH.decode_payment_required(json.dumps(payload)), payload["resource"]["tags"])


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(self.id().replace(".", "_"))
        self.directory = Path(__file__).resolve().parent / "_tmp_wire_watch" / self._tmp.name
        self.directory.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        for path in self.directory.glob("*"):
            if path.is_file():
                path.unlink()
        self.directory.rmdir()
        parent = self.directory.parent
        if parent.exists() and not any(parent.iterdir()):
            parent.rmdir()

    def test_cli_pass_badge_and_unpaid_get(self):
        def route():
            return 402, [expose(), ("PAYMENT-REQUIRED", challenge(["one"]))], b"{}"

        with Server(route) as server:
            result = self.cli(server, ["--baseline", self._baseline(402)], [HEADER_UNIT, CORS_UNIT])
        self.assertEqual(result["code"], 0)
        self.assertTrue(result["report"]["ok"])
        self.assertFalse(result["report"]["paid"])
        self.assertTrue(result["report"]["readOnly"])
        self.assertEqual(result["report"]["errorCount"], 0)
        self.assertEqual(result["badge"]["message"], "passing")
        self.assertEqual(result["badge"]["color"], "brightgreen")
        self.assertNotIn(SELLER, result["stdout"])
        self.assertNotIn(BUSINESS, result["stdout"])
        self.assertNotIn(SELLER, result["summary"])
        self.assertNotIn("::error::", result["stderr"])
        sent = result["calls"][0]["headers"]
        self.assertNotIn("payment-signature", sent)
        self.assertNotIn("x-payment", sent)
        self.assertNotIn("authorization", sent)
        self.assertEqual(sent.get("origin"), "https://example.com")

    def test_malformed_challenge_reports_finding_then_recovers(self):
        data = ["[" * 1400 + "]" * 1400]

        def route():
            return 402, [expose(), ("PAYMENT-REQUIRED", data[0])], b"{}"

        encoded = base64.b64encode(challenge(["one"]).encode()).decode()
        data[0] = base64.b64encode(data[0].encode()).decode()
        with Server(route) as server:
            nested = self.cli(server, [])
            self.assertEqual(nested["code"], 1)
            self.assertIn("payment_required_undecodable", codes(nested["report"]["findings"]))
            data[0] = encoded[:4] + "!" + encoded[4:]
            malformed = self.cli(server, [])
            self.assertEqual(malformed["code"], 1)
            self.assertIn("payment_required_undecodable", codes(malformed["report"]["findings"]))
            data[0] = encoded
            recovered = self.cli(server, [])
            self.assertEqual(recovered["code"], 0, recovered["stdout"])

    def test_previous_report_rejects_malformed_input_without_traceback(self):
        with Server(lambda: (200, [], b"{}")) as server:
            previous = self.directory / "previous.json"
            previous.write_text('{"findings": 1}', encoding="utf-8")
            units = write_units(self.directory, [])
            args = [
                "--urls", server.url, "--allow-loopback", "--units-file", str(units),
                "--previous", str(previous), "--json",
            ]
            code, stdout, stderr = run_cli(args)
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            self.assertIn("findings", stderr)
            self.assertEqual(server.calls, [])
            previous.write_text('{"findings": []}', encoding="utf-8")
            code, stdout, _stderr = run_cli(args)
            self.assertEqual(code, 0, stdout)

    def test_header_octets_and_expose_redaction(self):
        def route():
            return 402, [
                ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, fixture-private-value"),
                ("PAYMENT-REQUIRED", '{"resource":{"note":"\u00e9"}}'),
            ], b"{}"

        with Server(route) as server:
            result = self.cli(server, [])
        self.assertEqual(result["code"], 1)
        target = result["report"]["targets"][0]
        self.assertEqual(target["paymentRequired"]["valueBytes"], len('{"resource":{"note":"\u00e9"}}'))
        self.assertEqual(target["exposeHeaders"], "PAYMENT-REQUIRED")
        self.assertNotIn("fixture-private-value", result["stdout"] + result["stderr"] + result["summary"])

    def test_cli_overflow_above_8190_and_cta_gate(self):
        def route():
            return 402, [expose(), ("PAYMENT-REQUIRED", sized_challenge(9000))], b"{}"

        with Server(route) as server:
            matched = self.cli(server, [], [HEADER_UNIT])
            empty = self.cli(server, [], [])
        error = by_code(matched["report"]["findings"], "payment_required_line_over_limit")
        self.assertGreater(error["lineBytes"], 8190)
        self.assertEqual(error["unit"]["id"], "ku_fixture_header")
        self.assertIn(SELLER, matched["stdout"])
        self.assertIn(BUSINESS, matched["stderr"])
        self.assertIn("::error title=payment_required_line_over_limit::", matched["stderr"])
        self.assertEqual(matched["badge"]["color"], "red")
        self.assertEqual(matched["code"], 1)
        plain = by_code(empty["report"]["findings"], "payment_required_line_over_limit")
        self.assertIsNone(plain["unit"])
        self.assertNotIn(SELLER, empty["stdout"])
        self.assertNotIn(BUSINESS, empty["stderr"])
        self.assertNotIn("seller-integrity-audit", empty["stdout"])

    def test_cli_warns_above_6500(self):
        def route():
            return 402, [expose(), ("PAYMENT-REQUIRED", sized_challenge(7000))], b"{}"

        with Server(route) as server:
            result = self.cli(server, [], [HEADER_UNIT])
            strict_units = write_units(self.directory, [HEADER_UNIT])
            strict_code, strict_stdout, _stderr = run_cli([
                "--urls", server.url,
                "--allow-loopback",
                "--units-file", str(strict_units),
                "--json",
                "--strict",
                "--badge", str(self.directory / "strict-badge.json"),
                "--timeout-seconds", "5",
            ])
        self.assertEqual(result["code"], 0)
        self.assertGreater(
            by_code(result["report"]["findings"], "payment_required_line_near_limit")["lineBytes"],
            6500,
        )
        self.assertLess(
            by_code(result["report"]["findings"], "payment_required_line_near_limit")["lineBytes"],
            8190,
        )
        self.assertEqual(result["report"]["errorCount"], 0)
        self.assertGreater(result["report"]["warningCount"], 0)
        self.assertEqual(result["badge"]["color"], "yellow")
        self.assertNotIn(SELLER, result["stdout"] + result["stderr"] + result["summary"])
        self.assertIn("::warning title=payment_required_line_near_limit::", result["stderr"])
        strict_report = json.loads(strict_stdout)
        self.assertEqual(strict_code, 1)
        self.assertFalse(strict_report["ok"])
        self.assertEqual(strict_report["errorCount"], 0)
        self.assertGreater(strict_report["warningCount"], 0)

    def test_cli_cors_fail(self):
        def route():
            return 402, [("PAYMENT-REQUIRED", challenge(["one"]))], b"{}"

        with Server(route) as server:
            result = self.cli(server, [], [CORS_UNIT])
        error = by_code(result["report"]["findings"], "cors_expose_headers_missing")
        self.assertEqual(error["unit"]["id"], "ku_fixture_cors")
        self.assertIn(SELLER, result["summary"])
        self.assertEqual(result["code"], 1)

    def test_cli_tags_over_5(self):
        def route():
            return 402, [expose(), ("PAYMENT-REQUIRED", challenge(["a", "b", "c", "d", "e", "f"]))], b"{}"

        with Server(route) as server:
            matched = self.cli(server, [], [TAGS_UNIT])
            unmatched = self.cli(server, [], [HEADER_UNIT])
        self.assertEqual(by_code(matched["report"]["findings"], "tags_over_cap")["unit"]["id"], "ku_fixture_tags")
        self.assertIn(BUSINESS, matched["stdout"])
        plain = by_code(unmatched["report"]["findings"], "tags_over_cap")
        self.assertIsNone(plain["unit"])
        self.assertNotIn(SELLER, unmatched["stdout"])
        self.assertEqual(unmatched["report"]["targets"][0]["tagCount"], 6)

    def test_cli_baseline_drift_and_recovery(self):
        state = {"status": 200}

        def route():
            if state["status"] == 200:
                return 200, [], b"{}"
            return 402, [expose(), ("PAYMENT-REQUIRED", challenge(["one"]))], b"{}"

        baseline = self._baseline(402)
        with Server(route) as server:
            drifted = self.cli(server, ["--baseline", baseline], [DRIFT_UNIT, HEADER_UNIT])
            state["status"] = 402
            recovered = self.cli(
                server,
                ["--baseline", baseline, "--previous", str(drifted["report_path"])],
                [DRIFT_UNIT, HEADER_UNIT],
            )
        self.assertEqual(drifted["code"], 1)
        drift = by_code(drifted["report"]["findings"], "status_drift_402_200")
        self.assertEqual(drift["unit"]["id"], "ku_fixture_drift")
        self.assertIn(SELLER, drifted["stdout"])
        self.assertEqual(recovered["code"], 0)
        info = by_code(recovered["report"]["findings"], "status_recovered")
        self.assertEqual(info["escalation"], [])
        self.assertNotIn(SELLER, recovered["stdout"])
        self.assertIn("::notice title=status_recovered::", recovered["stderr"])

    def test_cli_5xx_drift(self):
        def route():
            return 503, [], b"{}"

        with Server(route) as server:
            result = self.cli(server, ["--baseline", self._baseline(200)], [])
        self.assertIn("status_drift_5xx", codes(result["report"]["findings"]))
        self.assertEqual(result["code"], 1)
        self.assertNotIn(SELLER, result["stdout"])

    def test_usage_error_and_write_baseline(self):
        code, _stdout, stderr = run_cli(["--badge", str(self.directory / "unused.json")])
        self.assertEqual(code, 2)
        self.assertIn("at least one URL", stderr)
        self.assertFalse((self.directory / "unused.json").exists())

        def route():
            return 200, [], b"{}"

        with Server(route) as server:
            baseline = self.directory / "written.json"
            units = write_units(self.directory, [])
            exit_code, stdout, _stderr = run_cli([
                "--urls", server.url,
                "--allow-loopback",
                "--units-file", str(units),
                "--json",
                "--badge", str(self.directory / "badge.json"),
                "--write-baseline", str(baseline),
                "--timeout-seconds", "5",
            ])
        self.assertEqual(exit_code, 0, stdout)
        saved = json.loads(baseline.read_text(encoding="utf-8"))
        self.assertEqual(saved["targets"][server.url]["status"], 200)

    def _baseline(self, status):
        path = self.directory / f"baseline-{status}.json"
        path.write_text("{}\n", encoding="utf-8")
        self._baseline_status = status
        self._baseline_path = path
        return str(path)

    def cli(self, server, extra, records=None):
        if hasattr(self, "_baseline_path") and self._baseline_path.exists():
            text = self._baseline_path.read_text(encoding="utf-8")
            if text.strip() in {"", "{}"}:
                self._baseline_path.write_text(json.dumps({
                    "version": 1,
                    "targets": {server.url: {"status": self._baseline_status}},
                }), encoding="utf-8")
        return self._cli(server, extra, records)

    def _cli(self, server, extra, records=None):
        if hasattr(self, "_baseline_path"):
            self._baseline_path.write_text(json.dumps({
                "version": 1,
                "targets": {server.url: {"status": self._baseline_status}},
            }), encoding="utf-8")
        units = write_units(self.directory, [] if records is None else records)
        badge = self.directory / "badge.json"
        summary = self.directory / "summary.md"
        report_path = self.directory / "report.json"
        args = [
            "--urls", server.url,
            "--allow-loopback",
            "--units-file", str(units),
            "--json",
            "--github",
            "--badge", str(badge),
            "--summary", str(summary),
            "--timeout-seconds", "5",
        ] + extra
        code, stdout, stderr = run_cli(args)
        report = json.loads(stdout)
        report_path.write_text(stdout, encoding="utf-8")
        return {
            "code": code,
            "report": report,
            "stdout": stdout,
            "stderr": stderr,
            "badge": json.loads(badge.read_text(encoding="utf-8")),
            "summary": summary.read_text(encoding="utf-8"),
            "report_path": report_path,
            "calls": list(server.calls),
        }

    def test_report_to_commons_emits_only_unmatched_errors(self):
        def tags():
            return 402, [expose(), ("PAYMENT-REQUIRED", challenge(["a", "b", "c", "d", "e", "f"]))], b"{}"

        with Server(tags) as server:
            flagged = self.cli(server, ["--report-to-commons"], [])
            quiet = self.cli(server, [], [])
        self.assertEqual(flagged["code"], 1)
        self.assertIsNone(by_code(flagged["report"]["findings"], "tags_over_cap")["unit"])
        envelope = flagged["report"]["commonsCandidates"]
        self.assertIs(envelope["publish"], False)
        self.assertIs(envelope["network_write"], False)
        self.assertEqual(WATCH.load_commons_candidate().validate_envelope(envelope), [])
        codes = {unit["extensions"]["neomorphic:signature"]["code"] for unit in envelope["units"]}
        self.assertEqual(codes, {"tags_over_cap"})
        self.assertEqual(envelope["units"][0]["extensions"]["neomorphic:escalation"], "seller")
        self.assertNotIn("commonsCandidates", quiet["report"])

        def warn():
            return 402, [expose(), ("PAYMENT-REQUIRED", sized_challenge(7000))], b"{}"

        with Server(warn) as server:
            warned = self.cli(server, ["--report-to-commons"], [])
        self.assertEqual(warned["code"], 0)
        self.assertEqual(warned["report"]["commonsCandidates"]["units"], [])

        def overflow():
            return 402, [expose(), ("PAYMENT-REQUIRED", sized_challenge(9000))], b"{}"

        with Server(overflow) as server:
            matched = self.cli(server, ["--report-to-commons"], [HEADER_UNIT])
        self.assertEqual(matched["report"]["commonsCandidates"]["units"], [])

        def ok():
            return 200, [], b"{}"

        with Server(ok) as server:
            passed = self.cli(server, ["--report-to-commons"], [])
        self.assertEqual(passed["code"], 0)
        self.assertEqual(passed["report"]["commonsCandidates"]["units"], [])


class RepositoryTests(unittest.TestCase):
    def test_public_files_avoid_forbidden_marks(self):
        roots = [ACTION, SKILL.parent, TEMPLATES]
        files = []
        for root in roots:
            for path in root.rglob("*"):
                if path.is_file():
                    files.append(path)
        self.assertGreater(len(files), 8)
        for path in files:
            if path.suffix == ".pyc" or "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, str(path))
            self.assertNotIn("\u2013", text, str(path))
            self.assertNotIn("abuse@", text, str(path))
            self.assertNotIn("Neomorphic" + " LLC", text, str(path))
            self.assertNotIn("seller-integrity-audit", text, str(path))

    def test_action_skill_and_storefront_templates(self):
        action = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", action)
        self.assertIn("x402_wire_watch.py", action)
        self.assertIn("contact@neomorphic.io", (ACTION / "x402_wire_watch.py").read_text(encoding="utf-8"))
        self.assertIn("MIT License", (ACTION / "LICENSE").read_text(encoding="utf-8"))
        skill = SKILL.read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\n"))
        self.assertIn("\nname: x402-wire-watch\n", skill)
        self.assertIn("\ndescription: ", skill)
        self.assertNotIn("internal: true", skill)
        self.assertIn("https://neomorphic.io/commons/units.json", skill)
        self.assertIn("actions/x402-wire-watch/x402_wire_watch.py", skill)
        billing = (TEMPLATES / "BILLING.md").read_text(encoding="utf-8")
        auth = (TEMPLATES / "AUTH.md").read_text(encoding="utf-8")
        readme = (TEMPLATES / "README.md").read_text(encoding="utf-8")
        workflow = (TEMPLATES / ".github" / "workflows" / "x402-wire-watch.yml").read_text(encoding="utf-8")
        self.assertIn("{{ORIGIN}}", auth)
        self.assertIn("salesCall", auth)
        self.assertIn('"price": null', billing)
        self.assertIn('"payee": null', billing)
        self.assertIn("{{PAY_PER_CALL_TERMS}}", billing)
        self.assertIn("{{TOP_UP_PATH}}", billing)
        self.assertIn("x402-wire-watch", readme)
        self.assertIn("actions/x402-wire-watch", workflow)
        self.assertIn("schedule:", workflow)
        self.assertIn("pull_request:", workflow)
        for path in (ACTION / "examples" / "workflow.yml",
                     TEMPLATES / ".github" / "workflows" / "x402-wire-watch.yml"):
            source = path.read_text(encoding="utf-8")
            uses = next(line for line in source.splitlines() if "uses:" in line)
            self.assertRegex(uses, r"@(?:[0-9a-f]{40}|REPLACE_WITH_REVIEWED_COMMIT_SHA)$")
            self.assertIn("  contents: read", source)
            self.assertNotIn("baseline: baselines/", source)
        self.assertIn("MIT License", (TEMPLATES / "LICENSE").read_text(encoding="utf-8"))
        for text in (auth, billing, readme, workflow):
            self.assertNotRegex(text, r"\$\d")
            self.assertNotRegex(text, r"0x[0-9a-fA-F]{8}")


if __name__ == "__main__":
    unittest.main()
