"""Local mock-server tests for the cold-agent funnel harness.

No public host is contacted. The suite checks the read-only client, the
six persona paths, header thresholds, and the friction score.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import run_funnel_bench as bench  # noqa: E402

SHIM = b"print('cold agent fixture')\n"
SHA = hashlib.sha256(SHIM).hexdigest()
EXAMPLE = (
    "https://agents.samedaydesk.com/commerce/seller-integrity-audit"
    "?method=GET&origin=https%3A%2F%2Ffixture.example"
)


def payment_token(pad: str = "") -> str:
    payload = {
        "x402Version": 2,
        "resource": {
            "url": EXAMPLE,
            "tags": ["fixture"],
        },
        "accepts": [{
            "amount": "1",
            "asset": "0x0000000000000000000000000000000000000002",
            "payTo": "0x0000000000000000000000000000000000000001",
            "network": "fixture",
        }],
    }
    if pad:
        payload["pad"] = pad
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")


def token_between(low: int, high: int) -> str:
    pad = "A" * 50
    while True:
        token = payment_token(pad)
        size = bench.payment_line_bytes(token)
        if low < size <= high and len(token) <= bench.LINE_LIMIT:
            return token
        if size > high:
            raise AssertionError(f"overshot at {size}")
        pad += "A" * 80


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        self._serve("GET")

    def do_HEAD(self):
        self._serve("HEAD")

    def do_OPTIONS(self):
        self._serve("OPTIONS")

    def do_POST(self):
        self._serve("POST")

    def _serve(self, method):
        parsed = urlsplit(self.path)
        rest = parsed.path[1:]
        host, _, tail = rest.partition("/")
        path = "/" + tail if tail else "/"
        query = parse_qs(parsed.query)
        self.server.calls.append({
            "method": method,
            "host": host,
            "path": path,
            "query": query,
            "headers": {key.lower(): value for key, value in self.headers.items()},
        })
        status, headers, body = self.server.router(method, host, path, query)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if method != "HEAD":
            self.wfile.write(body)


class Server:
    def __init__(self, router):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.router = router
        self.httpd.calls = []
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def origin(self):
        host, port = self.httpd.server_address
        return f"http://{host}:{port}"

    @property
    def calls(self):
        return self.httpd.calls

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def text(body, content_type="text/plain; charset=utf-8"):
    data = body if isinstance(body, bytes) else body.encode("utf-8")
    return 200, [("Content-Type", content_type)], data


def doctor_html(sha=SHA, shim=True):
    shim_line = bench.URL["shim"] if shim else "shim withheld"
    return (
        "<!doctype html><title>doctor</title>"
        f"<p>SHA-256: <code>{sha}</code></p>"
        f"<p>{shim_line}</p>"
        "<p>Fail a line over 8190 bytes when Access-Control-Expose-Headers is absent.</p>"
        '<a href="/lab/doctor/index.md">markdown</a>'
        f'<a href="{bench.URL["escalation"]}">escalation</a>'
    )


def doctor_index(sha=SHA, shim=True):
    shim_line = bench.URL["shim"] if shim else "shim withheld"
    return (
        "# Doctor\n"
        f"SHA-256: `{sha}`\n"
        "Fail a line over 8190 bytes when Access-Control-Expose-Headers is absent.\n"
        f"{shim_line}\n"
        f"{bench.URL['escalation']}\n"
    )


def units_body():
    return json.dumps({
        "data": [
            {
                "id": "ku_real",
                "insight": {
                    "summary": "Buyers fail above 8190 bytes when Access-Control-Expose-Headers is absent.",
                    "detail": "",
                    "action": "Expose the header.",
                },
            },
            {
                "id": "ku_8190only",
                "insight": {"summary": "unrelated record", "detail": "", "action": ""},
            },
        ]
    }).encode("utf-8")


def catalog_body(include_example=True):
    item = {
        "identity": {"id": "commerce_seller-integrity-audit"},
        "resource": {"routeTemplate": "/commerce/seller-integrity-audit", "url": EXAMPLE},
        "request": {"exampleUrl": EXAMPLE},
    }
    return json.dumps({"x402Version": 2, "items": [item] if include_example else []}).encode("utf-8")


def card_body():
    return json.dumps({
        "name": "Fixture",
        "version": "1",
        "capabilities": {},
        "skills": [{"id": "assess"}],
        "description": "299 USD at https://ein.llc/skill.md",
    }).encode("utf-8")


def knowledge_page(cursor, mismatch=False, repeat=False):
    if cursor == "c1":
        next_cursor = "c1" if repeat else None
        payload = {"data": [{"id": "ku_2"}], "next_cursor": next_cursor}
        if not mismatch:
            payload["nextCursor"] = next_cursor
        return json.dumps(payload).encode("utf-8")
    payload = {"data": [{"id": "ku_1"}], "next_cursor": "c1"}
    if not mismatch:
        payload["nextCursor"] = "c1"
    return json.dumps(payload).encode("utf-8")


class Fixture:
    def __init__(self, **flags):
        self.flags = {
            "knowledge": "ok",
            "sha": SHA,
            "show_shim": True,
            "remediation": True,
            "a2a": True,
            "cards": 200,
            "seller": "ok",
            "name_audit": True,
            "example": True,
            "placeholders": False,
            "post_probe": False,
            "docs_redirect": False,
        }
        self.flags.update(flags)

    def router(self, method, host, path, query):
        if method == "POST":
            return 500, [("Content-Type", "text/plain")], b"post refused"
        if host == "agents.samedaydesk.com" and path.startswith("/commerce/seller-integrity-audit"):
            return self._seller(method)
        if host == "api.neomorphic.io" and path == "/api/v1/knowledge":
            return self._knowledge(query)
        if method != "GET":
            return 405, [("Allow", "GET")], b"method"
        found = self._routes().get((host, path))
        if found is None:
            return 404, [("Content-Type", "text/plain")], f"missing {host}{path}".encode("utf-8")
        return found

    def _routes(self):
        skill = "MCP wire check.\nFollow nextCursor.\n"
        if self.flags["remediation"]:
            skill += "\n".join(bench.REMEDIATION_URLS) + "\n"
        readme = "# Repository\n"
        action = "# MCP action\n"
        if self.flags["docs_redirect"]:
            readme = "redirect me"
        start = "# Start\n" + bench.URL["x402"] + "\n"
        if self.flags["name_audit"]:
            start += "seller-integrity-audit\n"
        ein_skill = (
            "# EIN skill\n"
            "299 USD. assess, prepare, and status.\n"
            f"{bench.URL['ein_catalog']}\n"
        )
        if self.flags["post_probe"]:
            ein_skill += "POST https://ein.llc/api/agent/v1/assessments\n"
            ein_skill += "Use https://ein.llc/mcp for assess_formation.\n"
        lab = "Lab index\n" + ("a2a-card-lint\n" if self.flags["a2a"] else "no checker name\n")
        pages = {
            bench.URL["doctor"]: doctor_html(self.flags["sha"], self.flags["show_shim"]),
            "https://neomorphic.io/lab/doctor/index.md": doctor_index(self.flags["sha"], self.flags["show_shim"]),
            bench.URL["shim"]: SHIM.decode("utf-8"),
            bench.URL["units"]: units_body().decode("utf-8"),
            bench.URL["escalation"]: start,
            bench.URL["github_readme"]: readme,
            bench.URL["github_action"]: action,
            bench.URL["github_skill"]: skill,
            bench.URL["lab"]: lab,
            bench.URL["ucp"]: "UCP page https://neomorphic.io/lab/ucp-discovery/\n",
            bench.URL["webmcp"]: "WebMCP page https://developer.chrome.com/docs/ai/webmcp\n",
            bench.URL["hooks"]: "Hook page https://neomorphic.io/lab/agent-hook-packs/\n",
            bench.URL["spend"]: "Spend page https://docs.x402.org/core-concepts/http-402\n",
            bench.URL["github_auth"]: "# AUTH\n{{ORIGIN}}\n" if self.flags["placeholders"] else "# AUTH\nhttps://fixture.example/register\n",
            bench.URL["github_billing"]: "# BILLING\n{{PAY_PER_CALL_TERMS}}\n" if self.flags["placeholders"] else "# BILLING\nprice stays unset.\n",
            bench.URL["x402"]: catalog_body(self.flags["example"]).decode("utf-8"),
            bench.URL["ein_skill"]: ein_skill,
            bench.URL["ein_start"]: "# EIN start\nassess, prepare, and status.\nhttps://ein.llc/start.md\n",
            bench.URL["ein_llms"]: "# EIN llms\n\n299 USD\nhttps://ein.llc/skill.md\n",
            bench.URL["ein_catalog"]: json.dumps({
                "offers": [{"price": {"currency": "USD", "amount": 299}}],
                "referenceData": {"state-comparison": {"states": [{}, {}]}},
            }),
        }
        routes = {}
        for url, body in pages.items():
            parsed = urlsplit(url)
            content_type = "application/json" if url.endswith(".json") or url.endswith("/x402") or url.endswith("service-catalog") else "text/plain; charset=utf-8"
            routes[(parsed.netloc, parsed.path)] = text(body, content_type)
        if self.flags["cards"] == 200:
            for url in (bench.URL["ein_card"], bench.URL["desk_card"]):
                parsed = urlsplit(url)
                routes[(parsed.netloc, parsed.path)] = text(card_body().decode("utf-8"), "application/json")
        return routes

    def _knowledge(self, query):
        mode = self.flags["knowledge"]
        if mode == "404":
            return 404, [("Content-Type", "text/plain")], b"missing"
        cursor = (query.get("cursor") or [""])[0]
        mismatch = mode == "mismatch"
        repeat = mode == "repeat"
        body = knowledge_page(cursor, mismatch=mismatch, repeat=repeat)
        headers = [("Content-Type", "application/json")]
        if cursor == "" and mode != "one":
            headers.append((
                "Link",
                '<https://api.neomorphic.io/api/v1/knowledge?cursor=c1>; rel="next"',
            ))
        if cursor not in ("", "c1"):
            return 404, [("Content-Type", "text/plain")], b"bad cursor"
        return 200, headers, body

    def _seller(self, method):
        mode = self.flags["seller"]
        expose = ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, PAYMENT-RESPONSE")
        if mode == "missing_expose":
            expose = None
        if mode == "status_200" and method == "GET":
            return 200, [("Content-Type", "application/json")], b"{}"
        if method == "OPTIONS":
            return 204, [
                ("Access-Control-Allow-Headers", "payment-signature"),
                ("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS"),
            ], b""
        if mode == "undecodable":
            token = "%%%%"
        elif mode == "missing_header":
            token = None
        elif mode == "warn":
            token = token_between(bench.LINE_WARN, 7600)
        elif mode == "overflow":
            token = payment_token("A" * 9000)
        else:
            token = payment_token()
        headers = [("Content-Type", "application/json")]
        if expose and token is not None:
            headers.append(expose)
        elif expose and mode == "missing_header":
            headers.append(expose)
        if token is not None:
            headers.append(("Payment-Required", token))
        if mode == "missing_expose" and token is not None:
            headers = [item for item in headers if item[0].lower() != "access-control-expose-headers"]
        return 402, headers, b'{"ok":false}'

    def ein_overrides(self, method, host, path, query):
        if host == "ein.llc" and path == "/api/agent/v1/assessments":
            return 404, [("Content-Type", "text/html")], b"Cannot GET"
        if host == "ein.llc" and path == "/mcp":
            return 405, [("Content-Type", "application/json"), ("Allow", "POST")], b'{"error":"Method not allowed"}'
        if host == "ein.llc" and path == "/.well-known/agent-card.json" and self.flags["cards"] != 200:
            return self.flags["cards"], [("Content-Type", "text/plain")], b"no card"
        if host == "samedaydesk.com" and path == "/.well-known/agent-card.json" and self.flags["cards"] != 200:
            return self.flags["cards"], [("Content-Type", "text/plain")], b"no card"
        if host == "ein.llc" and path == "/.well-known/agent.json":
            return 404, [("Content-Type", "text/plain")], b"no legacy"
        if host == "samedaydesk.com" and path == "/.well-known/agent.json":
            return 404, [("Content-Type", "text/plain")], b"no legacy"
        return None


def router_for(fixture):
    def router(method, host, path, query):
        special = fixture.ein_overrides(method, host, path, query)
        if special is not None:
            return special
        if fixture.flags["docs_redirect"] and host == "github.com" and path.endswith("/README.md") and method == "GET":
            return 302, [(
                "Location",
                "https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/main/README.md",
            )], b""
        if host == "raw.githubusercontent.com" and method == "GET":
            return text("# Repository\n" + "\n".join(bench.REMEDIATION_URLS) + "\n")
        return fixture.router(method, host, path, query)
    return router


class HarnessTest(unittest.TestCase):
    def setUp(self):
        self.servers = []

    def tearDown(self):
        for server in self.servers:
            server.close()

    def serve(self, fixture):
        server = Server(router_for(fixture))
        self.servers.append(server)
        return server

    def run_ids(self, fixture, only=None):
        server = self.serve(fixture)
        report = bench.run_benchmark(
            lambda: bench.Client(mock_origin=server.origin, timeout=5),
            only=set(only) if only else None,
        )
        return server, report

    def assert_methods(self, server):
        methods = {call["method"] for call in server.calls}
        self.assertTrue(methods)
        self.assertTrue(methods <= {"GET", "HEAD", "OPTIONS"})
        for call in server.calls:
            self.assertEqual(call["headers"].get("x-pilot-qa"), "1")
            self.assertEqual(call["headers"].get("user-agent"), bench.USER_AGENT)
            self.assertNotIn("payment-signature", call["headers"])
            self.assertNotIn("authorization", call["headers"])

    def test_payment_line_thresholds(self):
        self.assertEqual(bench.payment_line_bytes("abc"), 23)
        self.assertEqual(bench.payment_line_bytes("a" * 6480), 6500)
        self.assertEqual(bench.payment_line_bytes("a" * 8170), 8190)
        self.assertGreater(bench.payment_line_bytes("a" * 8171), 8190)

    def test_expose_and_decode(self):
        self.assertEqual(bench.missing_expose("*"), ["PAYMENT-REQUIRED", "PAYMENT-RESPONSE"])
        self.assertEqual(bench.missing_expose("PAYMENT-REQUIRED, PAYMENT-RESPONSE"), [])
        self.assertEqual(bench.missing_expose("payment-required"), ["PAYMENT-RESPONSE"])
        self.assertTrue(bench.allows_payment_signature("X-Other, Payment-Signature"))
        decoded = bench.decode_payment_required(payment_token())
        self.assertEqual(decoded["accepts"][0]["amount"], "1")
        raw = json.dumps({"x402Version": 2, "accepts": []})
        self.assertEqual(bench.decode_payment_required(raw)["x402Version"], 2)
        self.assertEqual(
            bench.link_next('<https://example.test/next>; rel="next"'),
            "https://example.test/next",
        )

    def test_matching_units_ignores_id_digits(self):
        hits = bench.matching_units(json.loads(units_body())["data"])
        self.assertEqual([item["id"] for item in hits], ["ku_real"])
        self.assertEqual(hits[0]["reasons"], ["8190", "expose-headers"])

    def test_score_caps_at_100(self):
        defects = [bench.defect(code, "https://example.test/", "step", code) for code in bench.WEIGHTS]
        score, uncapped = bench.score_defects(defects)
        self.assertEqual(score, 100)
        self.assertGreater(uncapped, 100)
        many = [bench.defect("http_404", f"https://example.test/{index}", "step", "missing") for index in range(8)]
        score, uncapped = bench.score_defects(many)
        self.assertEqual(score, 36)
        self.assertEqual(uncapped, 36)

    def test_post_targets_strip_markdown_trailers(self):
        linked = "- [POST /api/agent/v1/assessments](https://ein.llc/api/agent/v1/assessments): assess\n"
        self.assertEqual(
            bench.post_targets(linked),
            ["https://ein.llc/api/agent/v1/assessments"],
        )
        send = "POST https://ein.llc/a2a/rest/message:send\n"
        self.assertEqual(bench.post_targets(send), ["https://ein.llc/a2a/rest/message:send"])
        templated = "POST https://ein.llc/api/agent/v1/applications/{applicationId}/claim\n"
        self.assertEqual(bench.post_targets(templated), [])

    def test_client_rejects_post(self):
        client = bench.Client(timeout=2)
        with self.assertRaises(bench.MethodNotAllowed):
            client.fetch("POST", "https://example.test/", "nope")

    def test_redirect_is_a_hop(self):
        fixture = Fixture(docs_redirect=True)
        server = self.serve(fixture)
        client = bench.Client(mock_origin=server.origin, timeout=5)
        hops = client.fetch("GET", bench.URL["github_readme"], "readme")
        self.assertEqual([hop.status for hop in hops], [302, 200])
        self.assertIn("raw.githubusercontent.com", hops[0].redirect_to)
        self.assertIn(b"Repository", hops[1].body)
        self.assert_methods(server)

    def test_refuses_redirects_before_contact_and_redacts_export(self):
        target = ["https://outside-fixture.invalid/next"]

        def routes(_method, _host, path, _query):
            if path == "/redirect":
                return 302, [("Location", target[0])], ""
            return 200, [], "{}"

        server = Server(routes)
        self.servers.append(server)
        client = bench.Client(mock_origin=server.origin, timeout=2)
        source = "https://neomorphic.io/redirect"
        for url in ("https://outside-fixture.invalid/next",
                    "https://name:fixture-secret" + "@" + "github.com/next",
                    "https://github.com/next?token=fixture-secret"):
            target[0] = url
            before = len(server.calls)
            hops = client.fetch("HEAD", source, "redirect")
            self.assertEqual([hop.status for hop in hops], [302, None])
            self.assertEqual(len(server.calls) - before, 1)
            self.assertNotIn("fixture-secret", json.dumps(bench.report_safe([hop.to_public() for hop in hops])))
        target[0] = "https://neomorphic.io/next?cursor=fixture-cursor"
        recovered = client.fetch("HEAD", source, "redirect")
        self.assertEqual([hop.status for hop in recovered], [302, 200])
        self.assertTrue(all(call["method"] == "HEAD" for call in server.calls))
        self.assertNotIn("fixture-cursor", json.dumps(bench.report_safe([hop.to_public() for hop in recovered])))

    def test_truncated_payload_stays_unreadable_and_default_is_offline(self):
        server = Server(lambda *_args: (200, [], b'{}' + b' ' * 80))
        self.servers.append(server)
        client = bench.Client(mock_origin=server.origin)
        with patch.object(bench, "MAX_BODY", 16):
            hop = client.fetch("GET", server.origin + "/fixture", "body")[0]
        self.assertTrue(hop.truncated)
        self.assertEqual(hop.body_bytes, 16)
        self.assertIsNone(bench.loads_json(hop.body))
        with patch.object(bench, "run_benchmark", side_effect=AssertionError("unexpected probe")):
            with self.assertRaises(SystemExit) as error:
                bench.main([])
            self.assertEqual(error.exception.code, 2)

    def test_clean_six_personas_have_zero_friction(self):
        real_https = http.client.HTTPSConnection
        real_http = http.client.HTTPConnection

        def guarded_https(*args, **kwargs):
            raise AssertionError(f"public TLS dial {args[:2]}")

        def guarded_http(host, *args, **kwargs):
            if host != "127.0.0.1":
                raise AssertionError(f"dialed {host}")
            return real_http(host, *args, **kwargs)

        http.client.HTTPSConnection = guarded_https
        http.client.HTTPConnection = guarded_http
        try:
            server, report = self.run_ids(Fixture())
        finally:
            http.client.HTTPSConnection = real_https
            http.client.HTTPConnection = real_http
        self.assert_methods(server)
        self.assertEqual(report["payment_attempted"], False)
        self.assertEqual(report["methods_used"], ["GET", "HEAD", "OPTIONS"])
        self.assertEqual([item["id"] for item in report["personas"]], ["p1", "p2", "p3", "p4", "p5", "p6"])
        for persona in report["personas"]:
            self.assertEqual(persona["friction_score"], 0, persona["defects"])
            self.assertIsNotNone(persona["time_to_first_value_ms"])
            self.assertGreater(persona["body_bytes"], 0)
            self.assertGreaterEqual(persona["friction_score"], 0)
            self.assertLessEqual(persona["friction_score"], 100)
        seller = report["personas"][0]
        self.assertTrue(seller["notes"]["sha256_match"])
        self.assertEqual(seller["notes"]["published_sha256"], SHA)
        self.assertEqual([item["id"] for item in seller["notes"]["unit_hits"]], ["ku_real"])
        buyer = report["personas"][4]
        self.assertEqual(buyer["notes"]["challenge"]["amount"], "1")
        self.assertEqual(buyer["notes"]["challenge"]["pay_to"], "0x0000000000000000000000000000000000000001")
        self.assertEqual(buyer["notes"]["challenge"]["band"], "ok")
        self.assertEqual(buyer["notes"]["challenge"]["status"], 402)
        self.assertEqual(buyer["notes"]["options_status"], 204)
        self.assertEqual(buyer["notes"]["head_status"], 402)
        founder = report["personas"][5]
        self.assertIn("299 USD", founder["notes"]["usd_literals"])
        self.assertEqual(founder["notes"]["catalog_prices"][0]["amount"], 299)
        self.assertEqual(founder["notes"]["state_comparison_count"], 2)
        self.assertTrue(report["personas"][2]["notes"]["ein_card_live"])
        self.assertTrue(report["personas"][2]["notes"]["samedaydesk_card_live"])
        encoded = json.dumps(report)
        bench.assert_public_copy(encoded)
        markdown = bench.render_markdown(report)
        self.assertIn("Friction score: 0", markdown)
        self.assertNotIn("\u2014", markdown)
        self.assertNotIn("\u2013", markdown)

    def test_knowledge_404_falls_back_without_inventing_a_route(self):
        server, report = self.run_ids(Fixture(knowledge="404", remediation=False), only=["p2"])
        persona = report["personas"][0]
        self.assertEqual(persona["notes"]["knowledge"]["status"], 404)
        self.assertEqual(persona["notes"]["knowledge"]["source"], bench.URL["units"])
        codes = [item["code"] for item in persona["defects"]]
        self.assertIn("knowledge_fallback", codes)
        self.assertNotIn("http_404", codes)
        self.assertIsNotNone(persona["first_value"])
        hosts = {call["host"] + call["path"] for call in server.calls}
        self.assertIn("api.neomorphic.io/api/v1/knowledge", hosts)
        self.assertIn("neomorphic.io/commons/units.json", hosts)
        self.assertFalse(any("invented" in call["path"] for call in server.calls))
        self.assert_methods(server)

    def test_pagination_repeat_and_field_mismatch(self):
        _, repeated = self.run_ids(Fixture(knowledge="repeat"), only=["p2"])
        self.assertIn("pagination_broken", [item["code"] for item in repeated["personas"][0]["defects"]])
        _, mismatched = self.run_ids(Fixture(knowledge="mismatch"), only=["p2"])
        persona = mismatched["personas"][0]
        self.assertTrue(persona["notes"]["knowledge"]["field_mismatch"])
        self.assertIn("pagination_field_mismatch", [item["code"] for item in persona["defects"]])
        self.assertGreater(persona["notes"]["knowledge"]["pages"], 1)

    def test_sha_mismatch_and_missing_shim_link(self):
        _, report = self.run_ids(Fixture(sha="0" * 64), only=["p1"])
        persona = report["personas"][0]
        self.assertFalse(persona["notes"]["sha256_match"])
        self.assertIn("sha_mismatch", [item["code"] for item in persona["defects"]])
        self.assertIsNone(persona["first_value"])
        _, hidden = self.run_ids(Fixture(show_shim=False), only=["p1"])
        hidden_persona = hidden["personas"][0]
        self.assertIn("shim_link_missing", [item["code"] for item in hidden_persona["defects"]])
        self.assertTrue(hidden_persona["notes"]["sha256_match"])

    def test_cards_are_not_called_live_on_404(self):
        server, report = self.run_ids(Fixture(cards=404), only=["p3"])
        persona = report["personas"][0]
        self.assertFalse(persona["notes"]["ein_card_live"])
        self.assertFalse(persona["notes"]["samedaydesk_card_live"])
        self.assertIsNone(persona["first_value"])
        codes = [item["code"] for item in persona["defects"]]
        self.assertEqual(codes.count("card_not_live"), 2)
        self.assertNotIn("http_404", codes)
        statuses = [hop["status"] for hop in persona["hops"] if hop["url"].endswith("agent-card.json")]
        self.assertEqual(statuses, [404, 404])
        self.assert_methods(server)

    def test_lab_misses_a2a_checker_name(self):
        _, report = self.run_ids(Fixture(a2a=False), only=["p3"])
        persona = report["personas"][0]
        self.assertFalse(persona["notes"]["a2a_card_lint_on_lab"])
        self.assertIn("discovery_miss", [item["code"] for item in persona["defects"]])
        self.assertTrue(persona["notes"]["ein_card_live"])
        self.assertIsNotNone(persona["first_value"])

    def test_seller_header_bands_and_no_invented_example(self):
        _, overflow = self.run_ids(Fixture(seller="overflow"), only=["p5"])
        persona = overflow["personas"][0]
        codes = [item["code"] for item in persona["defects"]]
        self.assertIn("header_overflow", codes)
        self.assertNotIn("header_warn", codes)
        self.assertGreater(persona["notes"]["challenge"]["line_bytes"], 8190)
        self.assertTrue(persona["notes"]["challenge"]["decoded"])
        self.assertIsNotNone(persona["first_value"])
        _, warn = self.run_ids(Fixture(seller="warn"), only=["p5"])
        warn_codes = [item["code"] for item in warn["personas"][0]["defects"]]
        self.assertIn("header_warn", warn_codes)
        self.assertNotIn("header_overflow", warn_codes)
        self.assertLessEqual(warn["personas"][0]["notes"]["challenge"]["line_bytes"], 8190)
        self.assertGreater(warn["personas"][0]["notes"]["challenge"]["line_bytes"], 6500)
        _, missing = self.run_ids(Fixture(seller="missing_expose"), only=["p5"])
        self.assertIn("cors_expose_missing", [item["code"] for item in missing["personas"][0]["defects"]])
        _, undecodable = self.run_ids(Fixture(seller="undecodable"), only=["p5"])
        undecodable_codes = [item["code"] for item in undecodable["personas"][0]["defects"]]
        self.assertIn("payment_required_undecodable", undecodable_codes)
        self.assertIsNone(undecodable["personas"][0]["first_value"])
        _, absent = self.run_ids(Fixture(seller="missing_header"), only=["p5"])
        self.assertIn("payment_required_absent", [item["code"] for item in absent["personas"][0]["defects"]])
        _, wrong = self.run_ids(Fixture(seller="status_200"), only=["p5"])
        self.assertIn("expected_402_missing", [item["code"] for item in wrong["personas"][0]["defects"]])
        server, hidden = self.run_ids(Fixture(example=False, name_audit=False), only=["p5"])
        self.assertIn("example_url_absent", [item["code"] for item in hidden["personas"][0]["defects"]])
        self.assertFalse(any("seller-integrity-audit" in call["path"] for call in server.calls))
        _, unnamed = self.run_ids(Fixture(name_audit=False), only=["p5"])
        self.assertIn("audit_not_named_in_start", [item["code"] for item in unnamed["personas"][0]["defects"]])
        self.assertIsNotNone(unnamed["personas"][0]["notes"]["seller_example_url"])

    def test_template_placeholders_and_post_probes(self):
        _, report = self.run_ids(Fixture(placeholders=True), only=["p4"])
        self.assertIn("placeholder_template", [item["code"] for item in report["personas"][0]["defects"]])
        server, founder = self.run_ids(Fixture(post_probe=True), only=["p6"])
        codes = [item["code"] for item in founder["personas"][0]["defects"]]
        self.assertIn("post_route_get_404", codes)
        self.assertIn("post_route_get_405", codes)
        self.assertNotIn("pricing_unclear", codes)
        self.assert_methods(server)
        paths = {call["path"] for call in server.calls}
        self.assertIn("/api/agent/v1/assessments", paths)
        self.assertIn("/mcp", paths)

    def test_cli_writes_clean_reports(self):
        fixture = Fixture()
        server = self.serve(fixture)
        with tempfile.TemporaryDirectory() as tmp:
            json_out = os.path.join(tmp, "out.json")
            md_out = os.path.join(tmp, "out.md")
            code = bench.main([
                "--mock-origin", server.origin,
                "--json-out", json_out,
                "--md-out", md_out,
                "--timeout", "5",
            ])
            self.assertEqual(code, 0)
            report = json.loads(Path(json_out).read_text(encoding="utf-8"))
            markdown = Path(md_out).read_text(encoding="utf-8")
        self.assertEqual(len(report["personas"]), 6)
        bench.assert_public_copy(markdown)
        self.assertIn("Top 10 fixes", markdown)

    def test_source_files_use_the_allowed_contact_and_hyphens(self):
        banned_mail = "abuse" + "@"
        for path in ROOT.rglob("*"):
            if path.suffix not in {".py", ".md", ".json"} and not path.name.startswith("BASELINE"):
                continue
            if "__pycache__" in path.parts:
                continue
            text_value = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text_value, path)
            self.assertNotIn("\u2013", text_value, path)
            self.assertNotIn(banned_mail, text_value.lower(), path)
            emails = {item.lower() for item in bench.EMAIL_RE.findall(text_value)}
            self.assertTrue(emails <= {bench.CONTACT}, (path, emails))


if __name__ == "__main__":
    unittest.main()
