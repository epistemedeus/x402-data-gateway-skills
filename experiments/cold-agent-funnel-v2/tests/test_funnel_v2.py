"""Local mock-server tests for the wave 13 cold-agent funnel harness.

No public host is contacted. The suite checks vetted origins, the ten
persona paths, the 6500 byte pass line, partial-report rejection, and
the skills.sh seed flag.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT))

import run_funnel_v2 as bench  # noqa: E402

EXAMPLE = (
    "https://agents.samedaydesk.com/commerce/seller-integrity-audit"
    "?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com"
)
ASSET = "0x0000000000000000000000000000000000000002"
PAY_TO = "0x0000000000000000000000000000000000000001"
SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" role="img">'
    "<title>doctor</title></svg>"
)


def payment_token(pad: str = "") -> str:
    payload = {
        "x402Version": 2,
        "resource": {"url": EXAMPLE, "tags": ["fixture"]},
        "accepts": [{
            "amount": "1",
            "asset": ASSET,
            "payTo": PAY_TO,
            "network": "eip155:8453",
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

    def do_PUT(self):
        self._serve("PUT")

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
    data = body if isinstance(body, bytes) else str(body).encode("utf-8")
    return 200, [("Content-Type", content_type)], data


def units_body(count=280):
    records = [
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
    while len(records) < count:
        records.append({
            "id": f"ku_{len(records):032x}",
            "insight": {"summary": "unrelated record", "detail": "", "action": ""},
        })
    return json.dumps({"data": records[:count]}).encode("utf-8")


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


def ready_server():
    return json.dumps({
        "$schema": bench.SERVER_SCHEMA,
        "name": "io.github.fixture/fixture",
        "description": "Fixture MCP server for the cold agent harness.",
        "version": "0.1.0",
        "packages": [{"registryType": "npm", "identifier": "fixture", "transport": {"type": "stdio"}}],
    })


def ready_glama():
    return json.dumps({
        "$schema": bench.GLAMA_SCHEMA,
        "maintainers": ["fixture-user"],
    })


class Fixture:
    def __init__(self, **flags):
        self.qa = 0
        self.flags = {
            "knowledge": "ok",
            "sha": None,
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
            "primary_404": False,
            "lab_404": False,
            "units": 280,
            "lab_docs": True,
            "acp": "ok",
            "registry": "ready",
            "skills": "listed",
            "telemetry": "ok",
            "flap_403": False,
        }
        self.flags.update(flags)
        self.flap_seen = 0

    def shim_text(self):
        primary = "https://neomorphic.io/api/v1/knowledge" if self.flags["primary_404"] else bench.URL["knowledge"]
        return (
            "print('cold agent fixture')\n"
            f'KNOWLEDGE_URL = "{primary}"\n'
            f'KNOWLEDGE_TWIN_URL = "{bench.URL["knowledge"]}"\n'
        )

    def router(self, method, host, path, query):
        if method == "POST":
            return 500, [("Content-Type", "text/plain")], b"post refused"
        if self.flags["flap_403"] and host == "neomorphic.io" and path == "/lab/doctor/" and self.flap_seen == 0:
            self.flap_seen += 1
            return 403, [("Content-Type", "text/html")], b"blocked"
        if host == "agents.samedaydesk.com" and path.startswith("/commerce/seller-integrity-audit"):
            return self._seller(method)
        if host == "api.neomorphic.io" and path == "/api/v1/knowledge":
            return self._knowledge(query)
        if host == "neomorphic.io" and path == "/api/v1/knowledge":
            return 404, [("Content-Type", "text/plain")], b"missing knowledge"
        if host == "skills.sh" and path == "/api/search":
            return self._search()
        if host == "skills.sh" and path.startswith("/api/download/epistemedeus/x402-data-gateway-skills/"):
            skill = path.rsplit("/", 1)[-1]
            return self._download(skill)
        if host == "api.neomorphic.io" and path == "/api/lab/v1/telemetry/summary":
            return self._telemetry()
        if host == "api.neomorphic.io" and path == "/api/lab/v1/badge.svg":
            return self._badge()
        if self.flags["docs_redirect"] and host == "github.com" and path.endswith("/README.md") and method == "GET":
            return 302, [(
                "Location",
                "https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/main/README.md",
            )], b""
        if host == "raw.githubusercontent.com" and method == "GET":
            return text("# Repository\n" + "\n".join(bench.REMEDIATION_URLS) + "\n")
        special = self._ein(host, path)
        if special is not None:
            return special
        if method != "GET":
            return 405, [("Allow", "GET")], b"method"
        found = self._routes().get((host, path))
        if found is None:
            return 404, [("Content-Type", "text/plain")], f"missing {host}{path}".encode("utf-8")
        return found

    def _routes(self):
        shim = self.shim_text()
        sha = self.flags["sha"] or hashlib.sha256(shim.encode("utf-8")).hexdigest()
        shim_line = bench.URL["shim"] if self.flags["show_shim"] else "shim withheld"
        doctor = (
            "<!doctype html><title>doctor</title>"
            f"<p>SHA-256: <code>{sha}</code></p>"
            f"<p>{shim_line}</p>"
            "<p>Fail a line over 8190 bytes when Access-Control-Expose-Headers is absent.</p>"
            '<a href="/lab/doctor/index.md">markdown</a>'
            f'<a href="{bench.URL["escalation"]}">escalation</a>'
        )
        index = (
            "# Doctor\n"
            f"SHA-256: `{sha}`\n"
            "Fail a line over 8190 bytes when Access-Control-Expose-Headers is absent.\n"
            f"{shim_line}\n"
            f"{bench.URL['escalation']}\n"
        )
        if self.flags["lab_404"]:
            index += (
                "API endpoint: https://neomorphic.io/api/lab/v1/doctor\n"
                "Status badge (SVG): https://neomorphic.io/api/lab/v1/doctor/badge.svg\n"
            )
        skill = "MCP wire check.\nFollow nextCursor.\n"
        if self.flags["remediation"]:
            skill += "\n".join(bench.REMEDIATION_URLS) + "\n"
        start = "# Start\n" + bench.URL["x402"] + "\n"
        if self.flags["name_audit"]:
            start += "seller-integrity-audit\n"
        ein_skill = (
            "# EIN skill\n"
            "299 USD. assess, prepare, and status.\n"
            f"{bench.URL['ein_catalog']}\n"
            f"{bench.URL['ein_mcp']}\n"
        )
        if self.flags["post_probe"]:
            ein_skill += "POST https://ein.llc/api/agent/v1/assessments\n"
        lab = "Lab index\n" + ("a2a-card-lint\n" if self.flags["a2a"] else "no checker name\n")
        lab_html = lab + '<a href="/lab/index.md">markdown</a>'
        acp_readme = "# ACP action\n" + bench.ACP_COMMAND + "\n" + bench.URL["escalation"] + "\n"
        acp_skill = "# ACP skill\n" + bench.ACP_COMMAND + "\n" + bench.URL["escalation"] + "\n"
        if self.flags["acp"] == "no_command":
            acp_readme = "# ACP action\n" + bench.URL["escalation"] + "\n"
            acp_skill = "# ACP skill\n" + bench.URL["escalation"] + "\n"
        if self.flags["acp"] == "no_escalation":
            acp_readme = "# ACP action\n" + bench.ACP_COMMAND + "\n"
            acp_skill = "# ACP skill\n" + bench.ACP_COMMAND + "\n"
        registry_text = "# Registry\n" + bench.REGISTRY_COMMAND + " --json\n"
        server_json = ready_server()
        glama_json = ready_glama()
        if self.flags["registry"] == "placeholder":
            server_json = ready_server().replace("io.github.fixture/fixture", "io.github.YOUR-GITHUB-USERNAME/YOUR-SERVER")
            glama_json = ready_glama().replace("fixture-user", "YOUR-GITHUB-USERNAME")
        if self.flags["registry"] == "bad_schema":
            glama_json = json.dumps({"$schema": "https://example.invalid/schema", "maintainers": ["fixture-user"]})
        pages = {
            bench.URL["doctor"]: doctor,
            "https://neomorphic.io/lab/doctor/index.md": index,
            bench.URL["shim"]: shim,
            bench.URL["units"]: units_body(self.flags["units"]).decode("utf-8"),
            bench.URL["escalation"]: start,
            bench.URL["github_readme"]: "# Repository\n",
            bench.URL["github_action"]: "# MCP action\n",
            bench.URL["github_skill"]: skill,
            bench.URL["lab"]: lab_html,
            "https://neomorphic.io/lab/index.md": lab,
            bench.URL["ucp"]: "UCP page instructions\n",
            bench.URL["webmcp"]: "WebMCP page instructions\n",
            bench.URL["hooks"]: "Hook page instructions\n",
            bench.URL["spend"]: "Spend page instructions\n",
            bench.URL["lab_auth"]: "# Auth documents\nhttps://neomorphic.io/lab/\n",
            bench.URL["lab_billing"]: "# Billing documents\nhttps://neomorphic.io/commons/units.json\n",
            bench.URL["github_auth"]: "# AUTH\n{{ORIGIN}}\n" if self.flags["placeholders"] else "# AUTH\nhttps://neomorphic.io/lab/\n",
            bench.URL["github_billing"]: "# BILLING\n{{PAY_PER_CALL_TERMS}}\n" if self.flags["placeholders"] else "# BILLING\nprice stays unset.\n",
            bench.URL["acp_readme"]: acp_readme,
            bench.URL["acp_action"]: "name: acp-feed-lint\n",
            bench.URL["acp_skill"]: acp_skill,
            bench.URL["registry_readme"]: registry_text,
            bench.URL["registry_action"]: "name: mcp-registry-lint\n",
            bench.URL["registry_skill"]: registry_text,
            bench.URL["server_json"]: server_json,
            bench.URL["glama_json"]: glama_json,
            bench.URL["x402"]: json.dumps({
                "x402Version": 2,
                "items": [{
                    "identity": {"id": "commerce_seller-integrity-audit"},
                    "resource": {"routeTemplate": "/commerce/seller-integrity-audit", "url": EXAMPLE},
                    "request": {"exampleUrl": EXAMPLE},
                }] if self.flags["example"] else [],
            }),
            bench.URL["ein_skill"]: ein_skill,
            bench.URL["ein_start"]: "# EIN start\nassess, prepare, and status.\nhttps://ein.llc/start.md\n",
            bench.URL["ein_llms"]: "# EIN llms\n\n299 USD\nhttps://ein.llc/skill.md\n",
            bench.URL["ein_catalog"]: json.dumps({
                "offers": [{"price": {"currency": "USD", "amount": 299}}],
                "referenceData": {"state-comparison": {"states": [{}, {}]}},
            }),
        }
        if not self.flags["lab_docs"]:
            pages.pop(bench.URL["lab_auth"])
            pages.pop(bench.URL["lab_billing"])
        routes = {}
        for url, body in pages.items():
            parsed = urlsplit(url)
            content_type = "text/plain; charset=utf-8"
            if url.endswith(".json") or url.endswith("/x402") or url.endswith("service-catalog"):
                content_type = "application/json"
            routes[(parsed.netloc, parsed.path)] = text(body, content_type)
        if self.flags["cards"] == 200:
            card = json.dumps({
                "name": "Fixture",
                "version": "1",
                "capabilities": {},
                "skills": [{"id": "assess"}],
                "description": "299 USD at https://ein.llc/skill.md",
            })
            for url in (bench.URL["ein_card"], bench.URL["desk_card"]):
                parsed = urlsplit(url)
                routes[(parsed.netloc, parsed.path)] = text(card, "application/json")
        return routes

    def _knowledge(self, query):
        mode = self.flags["knowledge"]
        if mode == "404":
            return 404, [("Content-Type", "text/plain")], b"missing"
        cursor = (query.get("cursor") or [""])[0]
        body = knowledge_page(cursor, mismatch=mode == "mismatch", repeat=mode == "repeat")
        headers = [("Content-Type", "application/json")]
        if cursor == "" and mode != "one":
            headers.append((
                "Link",
                '<https://api.neomorphic.io/api/v1/knowledge?cursor=c1&limit=50>; rel="next"',
            ))
        if cursor not in ("", "c1"):
            return 404, [("Content-Type", "text/plain")], b"bad cursor"
        return 200, headers, body

    def _seller(self, method):
        mode = self.flags["seller"]
        expose = ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, PAYMENT-RESPONSE")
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
        if mode != "missing_expose":
            headers.append(expose)
        if token is not None:
            headers.append(("Payment-Required", token))
        return 402, headers, b'{"ok":false}'

    def _ein(self, host, path):
        if host == "ein.llc" and path == "/api/agent/v1/assessments":
            return 404, [("Content-Type", "text/html")], b"Cannot GET"
        if host == "ein.llc" and path == "/mcp":
            if self.flags["post_probe"]:
                return 405, [("Content-Type", "application/json"), ("Allow", "POST")], b'{"error":"Method not allowed"}'
            return text('{"tools":["assess"]}', "application/json")
        if host == "ein.llc" and path == "/.well-known/agent-card.json" and self.flags["cards"] != 200:
            return self.flags["cards"], [("Content-Type", "text/plain")], b"no card"
        if host == "samedaydesk.com" and path == "/.well-known/agent-card.json" and self.flags["cards"] != 200:
            return self.flags["cards"], [("Content-Type", "text/plain")], b"no card"
        if path == "/.well-known/agent.json":
            return 404, [("Content-Type", "text/plain")], b"no legacy"
        return None

    def _listed(self):
        mode = self.flags["skills"]
        if mode == "empty":
            return []
        if mode == "partial":
            return list(bench.MERGED_SKILLS[:2])
        return list(bench.MERGED_SKILLS)

    def _search(self):
        if self.flags["skills"] == "empty":
            body = json.dumps({"error": "Query must be at least 2 characters"})
            return 400, [("Content-Type", "application/json")], body.encode("utf-8")
        listed = self._listed()
        body = json.dumps({
            "skills": [{"skillId": skill, "source": bench.SOURCE_REPO, "installs": 1} for skill in listed],
            "count": len(listed),
        })
        return 200, [("Content-Type", "application/json")], body.encode("utf-8")

    def _download(self, skill):
        if skill in self._listed():
            body = json.dumps({"skill": skill, "files": [{"path": "SKILL.md"}]})
            return 200, [("Content-Type", "application/json")], body.encode("utf-8")
        return 404, [("Content-Type", "application/json")], b'{"error":"not_found"}'

    def _telemetry(self):
        mode = self.flags["telemetry"]
        if mode == "down":
            return 404, [("Content-Type", "application/json")], b'{"error":"missing"}'
        self.qa += 1
        count = 5 if mode == "flat" else self.qa
        pii = True if mode == "pii" else False
        body = json.dumps({
            "schema": bench.TELEMETRY_SCHEMA,
            "qaExcludedCount": count,
            "privacy": {"piiStored": pii, "rawIpStored": False},
        })
        return 200, [("Content-Type", "application/json")], body.encode("utf-8")

    def _badge(self):
        mode = self.flags["telemetry"]
        if mode == "not_svg":
            return 200, [("Content-Type", "text/plain")], b"no"
        if mode == "down":
            return 200, [("Content-Type", "image/svg+xml")], SVG.encode("utf-8")
        return 200, [("Content-Type", "image/svg+xml; charset=utf-8")], SVG.encode("utf-8")


class HarnessTest(unittest.TestCase):
    def setUp(self):
        self.servers = []

    def tearDown(self):
        for server in self.servers:
            server.close()

    def serve(self, fixture):
        server = Server(fixture.router)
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
        self.assertTrue(methods <= {"GET", "HEAD", "OPTIONS"})
        for call in server.calls:
            self.assertEqual(call["headers"].get("x-pilot-qa"), "1")
            self.assertEqual(call["headers"].get("user-agent"), bench.USER_AGENT)
            self.assertNotIn("payment-signature", call["headers"])
            self.assertNotIn("authorization", call["headers"])
            self.assertNotIn("content-length", call["headers"])

    def test_payment_line_is_the_6500_pass_line(self):
        self.assertEqual(bench.payment_line_bytes("abc"), 23)
        self.assertEqual(bench.payment_line_bytes("a" * 6480), 6500)
        self.assertGreater(bench.payment_line_bytes("a" * 6481), 6500)
        self.assertEqual(bench.payment_line_bytes("a" * 8170), 8190)
        self.assertGreater(bench.payment_line_bytes("a" * 8171), 8190)
        self.assertEqual(bench.TARGET_FRICTION, 15)
        self.assertEqual(bench.UNITS_FLOOR, 280)
        self.assertEqual(len(bench.MERGED_SKILLS), 7)

    def test_expose_decode_and_seed_constant(self):
        self.assertEqual(bench.missing_expose("*"), ["PAYMENT-REQUIRED", "PAYMENT-RESPONSE"])
        self.assertEqual(bench.missing_expose("PAYMENT-REQUIRED, PAYMENT-RESPONSE"), [])
        self.assertTrue(bench.allows_payment_signature("X-Other, Payment-Signature"))
        decoded = bench.decode_payment_required(payment_token())
        self.assertEqual(decoded["accepts"][0]["amount"], "1")
        self.assertEqual(
            bench.SEED_ACTION,
            "npx skills add epistemedeus/x402-data-gateway-skills --all --yes",
        )
        self.assertIn("skills.sh", bench.VETTED_HOSTS)
        self.assertIn("github.com", bench.VETTED_HOSTS)
        self.assertNotIn("example.com", bench.VETTED_HOSTS)

    def test_matching_units_ignores_id_digits(self):
        hits = bench.matching_units(json.loads(units_body(4))["data"])
        self.assertEqual([item["id"] for item in hits], ["ku_real"])

    def test_score_caps_at_100_and_weights_cover_every_code(self):
        defects = [bench.defect(code, "https://neomorphic.io/", "step", code) for code in bench.WEIGHTS]
        score, uncapped = bench.score_defects(defects)
        self.assertEqual(score, 100)
        self.assertGreater(uncapped, 100)
        many = [bench.defect("http_404", f"https://neomorphic.io/{index}", "step", "missing") for index in range(8)]
        score, _uncapped = bench.score_defects(many)
        self.assertEqual(score, 36)

    def test_client_rejects_post_and_put_and_bad_mock(self):
        client = bench.Client(timeout=2)
        with self.assertRaises(bench.MethodNotAllowed):
            client.fetch("POST", "https://neomorphic.io/", "nope")
        with self.assertRaises(bench.MethodNotAllowed):
            client.fetch("PUT", "https://neomorphic.io/", "nope")
        with self.assertRaises(ValueError):
            bench.Client(mock_origin="https://127.0.0.1:9")
        with self.assertRaises(ValueError):
            bench.Client(mock_origin="http://example.com:9")

    def test_vetted_origin_refuses_outside_hosts_and_credential_queries(self):
        fixture = Fixture()
        server = self.serve(fixture)
        client = bench.Client(mock_origin=server.origin, timeout=5)
        before = len(server.calls)
        hops = client.fetch("GET", "https://example.com/lab", "outside")
        self.assertIsNone(hops[0].status)
        self.assertIn("outside", hops[0].error)
        hops = client.fetch("GET", "https://github.com/next?token=fixture-secret", "secret")
        self.assertIsNone(hops[0].status)
        hops = client.fetch("GET", "http://neomorphic.io/lab/", "plain")
        self.assertIsNone(hops[0].status)
        self.assertEqual(len(server.calls), before)
        encoded = json.dumps(bench.report_safe([hop.to_public() for hop in hops]))
        self.assertNotIn("fixture-secret", encoded)

    def test_redirect_stays_inside_vetted_hosts_and_redacts_queries(self):
        fixture = Fixture(docs_redirect=True)
        server = self.serve(fixture)
        client = bench.Client(mock_origin=server.origin, timeout=5)
        hops = client.fetch("GET", bench.URL["github_readme"], "readme")
        self.assertEqual([hop.status for hop in hops], [302, 200])
        self.assertIn("raw.githubusercontent.com", hops[0].redirect_to)
        self.assert_methods(server)
        target = ["https://outside-fixture.invalid/next"]

        def routes(method, host, path, query):
            if path == "/redirect":
                return 302, [("Location", target[0])], ""
            return 200, [], "{}"

        extra = Server(routes)
        self.servers.append(extra)
        client = bench.Client(mock_origin=extra.origin, timeout=2)
        source = "https://neomorphic.io/redirect"
        target[0] = "https://outside-fixture.invalid/next"
        hops = client.fetch("HEAD", source, "redirect")
        self.assertEqual([hop.status for hop in hops], [302, None])
        self.assertEqual(sum(1 for call in extra.calls if call["path"] == "/redirect"), 1)
        target[0] = "https://github.com/next?token=fixture-secret"
        hops = client.fetch("HEAD", source, "redirect")
        self.assertNotIn("fixture-secret", json.dumps(bench.report_safe([hop.to_public() for hop in hops])))
        target[0] = "https://neomorphic.io/next?cursor=fixture-cursor"
        recovered = client.fetch("HEAD", source, "redirect")
        self.assertEqual([hop.status for hop in recovered], [302, 200])
        self.assertNotIn("fixture-cursor", json.dumps(bench.report_safe([hop.to_public() for hop in recovered])))

    def test_retry_recovers_403_and_does_not_retry_404(self):
        server = self.serve(Fixture(flap_403=True))
        client = bench.Client(mock_origin=server.origin, timeout=5)
        hops = client.fetch("GET", bench.URL["doctor"], "doctor")
        self.assertEqual([hop.status for hop in hops], [403, 200])
        self.assertTrue(hops[-1].retried)
        before = len(server.calls)
        missing = client.fetch("GET", "https://neomorphic.io/missing", "missing")
        self.assertEqual([hop.status for hop in missing], [404])
        self.assertEqual(len(server.calls) - before, 1)

    def test_truncated_body_is_not_parsed(self):
        server = Server(lambda *_args: (200, [], b'{}' + b' ' * 80))
        self.servers.append(server)
        client = bench.Client(mock_origin=server.origin)
        with patch.object(bench, "MAX_BODY", 16):
            hop = client.fetch("GET", "https://neomorphic.io/fixture", "body")[0]
        self.assertTrue(hop.truncated)
        self.assertEqual(hop.body, b"")
        self.assertIsNone(bench.loads_json(hop.body))

    def test_cli_requires_a_source(self):
        with self.assertRaises(SystemExit) as caught:
            bench.main([])
        self.assertEqual(caught.exception.code, 2)

    def test_clean_ten_personas_score_zero_and_meet_the_target(self):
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
        bench.assert_complete(report)
        self.assertEqual(report["payment_attempted"], False)
        self.assertEqual(report["network_write"], False)
        self.assertEqual(report["request_body_sent"], False)
        self.assertEqual(report["methods_used"], ["GET", "HEAD", "OPTIONS"])
        self.assertEqual([item["id"] for item in report["personas"]], [f"p{index}" for index in range(1, 11)])
        for persona in report["personas"]:
            self.assertEqual(persona["friction_score"], 0, persona["defects"])
            self.assertTrue(persona["under_15_target"])
            self.assertIsNotNone(persona["time_to_first_value_ms"])
        seller = report["personas"][0]
        self.assertTrue(seller["notes"]["sha256_match"])
        self.assertEqual(seller["notes"]["units_records"], 280)
        self.assertEqual([item["id"] for item in seller["notes"]["unit_hits"]], ["ku_real"])
        self.assertEqual(report["comparison"][0]["before"], 66)
        self.assertEqual(report["comparison"][0]["delta"], -66)
        buyer = report["personas"][4]
        self.assertEqual(buyer["notes"]["challenge"]["band"], "ok")
        self.assertTrue(buyer["notes"]["challenge"]["within_pass_line"])
        self.assertEqual(buyer["notes"]["challenge"]["amount"], "1")
        self.assertEqual(buyer["notes"]["challenge"]["pay_to"], PAY_TO)
        founder = report["personas"][5]
        self.assertIn("299 USD", founder["notes"]["usd_literals"])
        self.assertEqual(founder["notes"]["catalog_prices"][0]["amount"], 299)
        self.assertTrue(report["personas"][6]["notes"]["sample_command_found"])
        self.assertTrue(report["personas"][7]["notes"]["registry_ready"])
        skills = report["personas"][8]
        self.assertEqual(skills["notes"]["listed_count"], 7)
        self.assertEqual(skills["notes"]["search_visibility_gap"], 0)
        self.assertFalse(skills["notes"]["seed_flagged"])
        badge = report["personas"][9]
        self.assertTrue(badge["notes"]["svg"])
        self.assertIs(badge["notes"]["piiStored"], False)
        self.assertIs(badge["notes"]["rawIpStored"], False)
        self.assertTrue(badge["notes"]["qa_excluded_incremented"])
        markdown = bench.render_markdown(report)
        self.assertIn("| p1 | 66 | 0 | -66 | yes |", markdown)
        self.assertNotIn(bench.SEED_ACTION, markdown)
        self.assertNotIn("\u2014", markdown)
        self.assertNotIn("\u2013", markdown)
        bench.assert_public_copy(markdown)

    def test_v1_constants_match_the_published_baseline(self):
        text = (REPO / "experiments/cold-agent-funnel-v1/BASELINE-20261202.md").read_text(encoding="utf-8")
        scores = [int(item) for item in re.findall(r"^Friction score: (\d+)$", text, re.M)]
        self.assertEqual(scores, [66, 16, 12, 48, 6, 26])
        self.assertEqual(list(bench.V1_FRICTION.values()), scores)
        data = json.loads((REPO / "experiments/cold-agent-funnel-v1/baseline-20261202.json").read_text(encoding="utf-8"))
        self.assertEqual([item["friction_score"] for item in data["personas"]], scores)
        self.assertIn('"units_records": 260', text)

    def test_seller_header_bands_and_no_invented_example(self):
        _, overflow = self.run_ids(Fixture(seller="overflow"), only=["p5"])
        codes = [item["code"] for item in overflow["personas"][0]["defects"]]
        self.assertIn("header_overflow", codes)
        self.assertNotIn("header_warn", codes)
        self.assertFalse(overflow["personas"][0]["notes"]["challenge"]["within_pass_line"])
        _, warn = self.run_ids(Fixture(seller="warn"), only=["p5"])
        warn_persona = warn["personas"][0]
        warn_codes = [item["code"] for item in warn_persona["defects"]]
        self.assertIn("header_warn", warn_codes)
        self.assertGreater(warn_persona["notes"]["challenge"]["line_bytes"], 6500)
        self.assertLessEqual(warn_persona["notes"]["challenge"]["line_bytes"], 8190)
        _, missing = self.run_ids(Fixture(seller="missing_expose"), only=["p5"])
        self.assertIn("cors_expose_missing", [item["code"] for item in missing["personas"][0]["defects"]])
        _, undecodable = self.run_ids(Fixture(seller="undecodable"), only=["p5"])
        self.assertIn("payment_required_undecodable", [item["code"] for item in undecodable["personas"][0]["defects"]])
        self.assertIsNone(undecodable["personas"][0]["first_value"])
        _, absent = self.run_ids(Fixture(seller="missing_header"), only=["p5"])
        self.assertIn("payment_required_absent", [item["code"] for item in absent["personas"][0]["defects"]])
        _, wrong = self.run_ids(Fixture(seller="status_200"), only=["p5"])
        self.assertIn("expected_402_missing", [item["code"] for item in wrong["personas"][0]["defects"]])
        server, hidden = self.run_ids(Fixture(example=False, name_audit=False), only=["p5"])
        self.assertIn("example_url_absent", [item["code"] for item in hidden["personas"][0]["defects"]])
        self.assertFalse(any("seller-integrity-audit" in call["path"] for call in server.calls))
        _, unnamed = self.run_ids(Fixture(name_audit=False), only=["p5"])
        persona = unnamed["personas"][0]
        self.assertIn("audit_not_named_in_start", [item["code"] for item in persona["defects"]])
        self.assertEqual(persona["friction_delta"], persona["friction_score"] - 6)

    def test_knowledge_pagination_sha_cards_and_units_floor(self):
        _, fallback = self.run_ids(Fixture(knowledge="404", remediation=False), only=["p2"])
        self.assertEqual(fallback["personas"][0]["notes"]["knowledge"]["status"], 404)
        self.assertIn("knowledge_fallback", [item["code"] for item in fallback["personas"][0]["defects"]])
        self.assertNotIn("http_404", [item["code"] for item in fallback["personas"][0]["defects"]])
        _, repeated = self.run_ids(Fixture(knowledge="repeat"), only=["p2"])
        self.assertIn("pagination_broken", [item["code"] for item in repeated["personas"][0]["defects"]])
        _, mismatched = self.run_ids(Fixture(knowledge="mismatch"), only=["p2"])
        self.assertTrue(mismatched["personas"][0]["notes"]["knowledge"]["field_mismatch"])
        _, mismatch = self.run_ids(Fixture(sha="0" * 64), only=["p1"])
        self.assertIn("sha_mismatch", [item["code"] for item in mismatch["personas"][0]["defects"]])
        self.assertIsNone(mismatch["personas"][0]["first_value"])
        _, primary = self.run_ids(Fixture(primary_404=True), only=["p1"])
        self.assertIn("knowledge_primary_404", [item["code"] for item in primary["personas"][0]["defects"]])
        _, short = self.run_ids(Fixture(units=10), only=["p1"])
        self.assertEqual(short["personas"][0]["notes"]["units_records"], 10)
        self.assertIn("units_shortfall", [item["code"] for item in short["personas"][0]["defects"]])
        _, cards = self.run_ids(Fixture(cards=404), only=["p3"])
        self.assertFalse(cards["personas"][0]["notes"]["ein_card_live"])
        self.assertEqual([item["code"] for item in cards["personas"][0]["defects"]].count("card_not_live"), 2)
        _, lab = self.run_ids(Fixture(a2a=False), only=["p3"])
        self.assertIn("discovery_miss", [item["code"] for item in lab["personas"][0]["defects"]])
        _, advertised = self.run_ids(Fixture(lab_404=True), only=["p1"])
        self.assertIn("http_404", [item["code"] for item in advertised["personas"][0]["defects"]])

    def test_storefront_founder_merchant_and_registry(self):
        _, placeholders = self.run_ids(Fixture(placeholders=True), only=["p4"])
        self.assertIn("placeholder_template", [item["code"] for item in placeholders["personas"][0]["defects"]])
        _, missing_docs = self.run_ids(Fixture(lab_docs=False), only=["p4"])
        self.assertGreaterEqual(
            [item["code"] for item in missing_docs["personas"][0]["defects"]].count("live_storefront_missing"),
            2,
        )
        server, founder = self.run_ids(Fixture(post_probe=True), only=["p6"])
        codes = [item["code"] for item in founder["personas"][0]["defects"]]
        self.assertIn("post_route_get_404", codes)
        self.assertIn("post_route_get_405", codes)
        self.assert_methods(server)
        _, merchant = self.run_ids(Fixture(acp="no_command"), only=["p7"])
        self.assertIn("sample_command_missing", [item["code"] for item in merchant["personas"][0]["defects"]])
        _, unlinked = self.run_ids(Fixture(acp="no_escalation"), only=["p7"])
        self.assertIn("escalation_not_linked", [item["code"] for item in unlinked["personas"][0]["defects"]])
        _, registry = self.run_ids(Fixture(registry="placeholder"), only=["p8"])
        self.assertFalse(registry["personas"][0]["notes"]["registry_ready"])
        self.assertIn("registry_not_ready", [item["code"] for item in registry["personas"][0]["defects"]])
        _, bad = self.run_ids(Fixture(registry="bad_schema"), only=["p8"])
        self.assertIn("registry_not_ready", [item["code"] for item in bad["personas"][0]["defects"]])

    def test_zero_listed_skills_flag_the_seed_action(self):
        _, empty = self.run_ids(Fixture(skills="empty"), only=["p9"])
        persona = empty["personas"][0]
        codes = [item["code"] for item in persona["defects"]]
        self.assertIn("skills_sh_unseeded", codes)
        self.assertEqual(codes.count("skills_sh_download_missing"), 7)
        self.assertEqual(persona["notes"]["search_visibility_gap"], 7)
        self.assertTrue(persona["notes"]["seed_flagged"])
        self.assertEqual(persona["notes"]["seed_action"], bench.SEED_ACTION)
        detail = next(item["detail"] for item in persona["defects"] if item["code"] == "skills_sh_unseeded")
        self.assertIn("0 of 7", detail)
        self.assertIn(bench.SEED_ACTION, detail)
        self.assertFalse(persona["under_15_target"])
        self.assertGreaterEqual(persona["friction_score"], 28)
        fixes = bench.build_fixes(empty["personas"])
        self.assertEqual(fixes[0]["code"], "skills_sh_unseeded")
        self.assertIn(bench.SEED_ACTION, fixes[0]["detail"])
        self.assertNotIn("skills_sh_download_missing", [item["code"] for item in fixes])
        _, partial = self.run_ids(Fixture(skills="partial"), only=["p9"])
        partial_persona = partial["personas"][0]
        self.assertEqual(partial_persona["notes"]["listed_count"], 2)
        self.assertEqual(partial_persona["notes"]["search_visibility_gap"], 5)
        self.assertNotIn("skills_sh_unseeded", [item["code"] for item in partial_persona["defects"]])
        self.assertEqual(
            [item["code"] for item in partial_persona["defects"]].count("skills_sh_visibility_gap"),
            5,
        )

    def test_badge_privacy_and_counter(self):
        _, pii = self.run_ids(Fixture(telemetry="pii"), only=["p10"])
        self.assertIn("privacy_flag", [item["code"] for item in pii["personas"][0]["defects"]])
        self.assertIs(pii["personas"][0]["notes"]["piiStored"], True)
        _, flat = self.run_ids(Fixture(telemetry="flat"), only=["p10"])
        self.assertIn("qa_excluded_not_incrementing", [item["code"] for item in flat["personas"][0]["defects"]])
        self.assertEqual(flat["personas"][0]["notes"]["qa_excluded_before"], 5)
        self.assertEqual(flat["personas"][0]["notes"]["qa_excluded_after"], 5)
        _, plain = self.run_ids(Fixture(telemetry="not_svg"), only=["p10"])
        self.assertIn("badge_not_svg", [item["code"] for item in plain["personas"][0]["defects"]])
        _, down = self.run_ids(Fixture(telemetry="down"), only=["p10"])
        self.assertIn("http_404", [item["code"] for item in down["personas"][0]["defects"]])

    def test_partial_report_is_not_written(self):
        original = bench.PERSONAS

        def boom(_client):
            raise RuntimeError("persona aborted")

        bench.PERSONAS = tuple((pid, boom if pid == "p1" else fn) for pid, fn in original)
        server = self.serve(Fixture())
        try:
            report = bench.run_benchmark(lambda: bench.Client(mock_origin=server.origin, timeout=5))
        finally:
            bench.PERSONAS = original
        self.assertFalse(report["complete"])
        self.assertTrue(report["personas"][0]["aborted"])
        with tempfile.TemporaryDirectory() as tmp:
            json_out = os.path.join(tmp, "out.json")
            md_out = os.path.join(tmp, "out.md")
            with self.assertRaises(bench.PartialReport):
                bench.write_report(report, json_out, md_out)
            self.assertFalse(os.path.exists(json_out))
            self.assertFalse(os.path.exists(md_out))
            code = bench.main([
                "--mock-origin", server.origin,
                "--only", "p10",
                "--json-out", json_out,
                "--timeout", "5",
            ])
            self.assertEqual(code, 3)
            self.assertFalse(os.path.exists(json_out))

    def test_cli_writes_a_complete_report(self):
        server = self.serve(Fixture())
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
        self.assertEqual(len(report["personas"]), 10)
        bench.assert_public_copy(markdown)
        self.assertIn("Top 10 remaining high-ROI conversion and visibility fixes", markdown)
        self.assertIn("Under 15", markdown)
        self.assert_methods(server)

    def test_source_files_use_the_allowed_contact_and_hyphens(self):
        banned_mail = "abuse" + "@"
        for path in ROOT.rglob("*"):
            if path.suffix not in {".py", ".md", ".json"} and not path.name.startswith("BASELINE"):
                continue
            if "__pycache__" in path.parts or path.name.startswith(".partial-"):
                continue
            text_value = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text_value, str(path))
            self.assertNotIn("\u2013", text_value, str(path))
            self.assertNotIn(banned_mail, text_value.lower(), str(path))
            emails = {item.lower() for item in bench.EMAIL_RE.findall(text_value)}
            self.assertTrue(emails <= {bench.CONTACT}, (path, emails))
        source = (ROOT / "run_funnel_v2.py").read_text(encoding="utf-8")
        self.assertNotIn("subprocess", source)
        self.assertNotIn("os.system", source)


if __name__ == "__main__":
    unittest.main()
