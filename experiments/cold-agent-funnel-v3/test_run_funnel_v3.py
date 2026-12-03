#!/usr/bin/env python3
"""Local tests for the wave 16 cold-agent funnel harness.

No public host is contacted. The suite checks the unpaid method guard,
the static Lab versus House API split, the shard budget, and the v1.3
exact token rule.

Contact: contact@neomorphic.io
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
import sys

sys.path.insert(0, str(ROOT))

import run_funnel_v3 as bench  # noqa: E402


LISTED_SEED = (
    "agent-surface-budget-audit",
    "company-enrich",
    "deep-audit",
    "morpho-risk",
    "repo-security-scan",
    "schema-generate",
    "transaction-receipt",
    "wallet-enrich",
    "wallet-policy-safety",
    "web-extract",
)
SHIM = (
    'KNOWLEDGE_URL = "https://api.neomorphic.io/api/v1/knowledge"\n'
    'KNOWLEDGE_TWIN_URL = "https://api.neomorphic.io/api/v1/knowledge"\n'
).encode("utf-8")
SHIM_SHA = hashlib.sha256(SHIM).hexdigest()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><title>doctor</title></svg>'
CATALOG = {
    "items": [{
        "identity": {"id": "seller-integrity-audit"},
        "resource": {"routeTemplate": "/commerce/seller-integrity-audit"},
        "request": {
            "exampleUrl": (
                "https://agents.samedaydesk.com/commerce/seller-integrity-audit"
                "?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com"
            ),
        },
    }],
}


def payment_token() -> str:
    payload = {
        "x402Version": 2,
        "resource": {
            "url": "https://agents.samedaydesk.com/commerce/seller-integrity-audit",
            "tags": ["fixture"],
        },
        "accepts": [{
            "amount": "1",
            "asset": "0x" + "0" * 40,
            "payTo": "0x" + "0" * 39 + "1",
            "network": "eip155:8453",
        }],
    }
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")


def server_json() -> bytes:
    return json.dumps({
        "$schema": bench.SERVER_SCHEMA,
        "name": "io.example/fixture",
        "description": "Fixture MCP server for the cold agent harness.",
        "version": "0.1.0",
        "remotes": [{"url": "https://samedaydesk.com/mcp"}],
    }).encode("utf-8")


def glama_json() -> bytes:
    return json.dumps({
        "$schema": bench.GLAMA_SCHEMA,
        "maintainers": ["fixture-user"],
    }).encode("utf-8")


def shard_body(protocol: str) -> bytes:
    return json.dumps({"protocol": protocol, "source": "fixture", "data": [{"id": "ku_1"}]}).encode("utf-8")


def skill_payload(name: str) -> dict:
    exact = {
        "source": bench.SOURCE_REPO,
        "skillId": name,
        "name": name,
        "installs": 1,
    }
    if name == "web-extract":
        return {
            "query": name,
            "count": 2,
            "skills": [
                {
                    "source": "epistemedeus/samedaydesk-skill",
                    "skillId": "samedaydesk-machine-commerce",
                    "name": "samedaydesk-machine-commerce",
                    "installs": 50,
                },
                exact,
            ],
        }
    if name == "repo-security-scan":
        return {
            "query": name,
            "count": 3,
            "skills": [
                exact,
                {
                    "source": bench.SOURCE_REPO,
                    "skillId": "wallet-policy-safety",
                    "name": "wallet-policy-safety",
                    "installs": 9,
                },
                {"source": "trending/default", "skillId": "hot-skill", "name": "hot-skill", "installs": 1000},
            ],
        }
    if name in LISTED_SEED:
        return {"query": name, "count": 1, "skills": [exact]}
    if name in bench.ACTION_SKILLS:
        return {
            "query": name,
            "count": 0,
            "skills": [
                {"source": "trending/default", "skillId": "hot-skill", "name": "hot-skill", "installs": 1000},
            ],
        }
    return {"query": name, "count": 0, "skills": []}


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


def json_response(status, payload, content_type="application/json"):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    return status, [("Content-Type", content_type)], body


def text_response(body, content_type="text/plain; charset=utf-8", status=200):
    data = body if isinstance(body, bytes) else body.encode("utf-8")
    return status, [("Content-Type", content_type)], data


class State:
    qa = 0


def router(method, host, path, query):
    if host == "skills.sh" and path == "/api/search":
        asked = (query.get("q") or [None])[0]
        if not asked:
            payload = {
                "skills": [
                    {"source": bench.SOURCE_REPO, "skillId": "web-extract", "name": "web-extract", "installs": 99},
                    {"source": "trending/default", "skillId": "hot-skill", "name": "hot-skill", "installs": 1000},
                    {"source": "trending/default", "skillId": "other-hot", "name": "other-hot", "installs": 40},
                ],
            }
            return json_response(200, payload)
        return json_response(200, skill_payload(asked))
    if host == "api.neomorphic.io" and path in {
        "/api/lab/v1/conformance-index",
        "/api/lab/v1/receipt-verifier",
    }:
        return json_response(404, {"type": "about:blank", "title": "Experiment Not Found", "status": 404})
    if host == "api.neomorphic.io" and path == "/api/v1/knowledge":
        return json_response(200, {"data": [{"id": "ku_1"}]})
    if host == "api.neomorphic.io" and path == "/api/lab/v1/telemetry/summary":
        State.qa += 1
        return json_response(200, {
            "schema": bench.TELEMETRY_SCHEMA,
            "qaExcludedCount": State.qa,
            "privacy": {"piiStored": False, "rawIpStored": False},
        })
    if host == "api.neomorphic.io" and path == "/api/lab/v1/badge.svg":
        return text_response(SVG, "image/svg+xml")
    if host == "agents.samedaydesk.com" and path.startswith("/commerce/seller-integrity-audit"):
        if method == "OPTIONS":
            return 204, [
                ("Access-Control-Allow-Headers", "PAYMENT-SIGNATURE, Content-Type"),
                ("Allow", "GET, HEAD, OPTIONS"),
            ], b""
        return 402, [
            ("Content-Type", "application/json"),
            ("PAYMENT-REQUIRED", payment_token()),
            ("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, PAYMENT-RESPONSE"),
        ], b'{"ok":false}'
    if host == "agents.samedaydesk.com" and path == "/.well-known/x402":
        return json_response(200, CATALOG)
    if path.endswith("/agent-card.json") or path.endswith("/agent.json"):
        return json_response(200, {"name": "Fixture", "skills": [{"id": "assess"}]})
    if path.endswith("/mcp.json"):
        return json_response(200, {"name": "Fixture", "protocol": "mcp"})
    if host == "neomorphic.io" and path.startswith("/commons/units-"):
        protocol = path.rsplit("units-", 1)[-1].replace(".json", "")
        return json_response(200, shard_body(protocol))
    if host == "ein.llc" and path == "/mcp":
        return 405, [("Allow", "POST"), ("Content-Type", "application/problem+json")], b'{"status":405}'
    if host == "ein.llc" and path in {"/api/v1/service-catalog", "/api/agent/v1/openapi.json"}:
        return json_response(200, {"openapi": "3.0.0"})
    if host == "github.com" and path.endswith("server.json"):
        return json_response(200, server_json())
    if host == "github.com" and path.endswith("glama.json"):
        return json_response(200, glama_json())
    if host in {"github.com", "raw.githubusercontent.com"}:
        body = "\n".join((bench.ACP_COMMAND, bench.REGISTRY_COMMAND, bench.URL["start"], "fixture"))
        return text_response(body)
    if host == "neomorphic.io" and path in {"/lab/doctor/", "/lab/doctor"}:
        page = "\n".join((
            f"SHA-256: {SHIM_SHA}",
            "8190",
            "Access-Control-Expose-Headers",
            bench.URL["start"],
            bench.URL["shim"],
            '<a href="https://neomorphic.io/lab/doctor/index.md">md</a>',
        ))
        return text_response(page, "text/html; charset=utf-8")
    if host == "neomorphic.io" and path == "/lab/doctor/index.md":
        page = "\n".join((
            f"SHA-256: {SHIM_SHA}",
            "8190",
            "Access-Control-Expose-Headers",
            bench.URL["start"],
            bench.URL["shim"],
        ))
        return text_response(page, "text/markdown; charset=utf-8")
    if host == "neomorphic.io" and path == "/lab/shims/x402-doctor.py":
        return text_response(SHIM)
    if host == "neomorphic.io" and path in {"/lab/", "/lab", "/lab/index.md"}:
        page = '<html><a href="https://neomorphic.io/lab/index.md">md</a> a2a-card-lint</html>'
        return text_response(page, "text/html; charset=utf-8")
    if host == "samedaydesk.com" and path == "/start.md":
        return text_response(
            "seller-integrity-audit\nhttps://agents.samedaydesk.com/.well-known/x402\n",
            "text/markdown; charset=utf-8",
        )
    if host == "ein.llc" and (path.endswith(".md") or path.endswith(".txt")):
        return text_response("# EIN\n\nassess prepare status 10 USD\n\nhttps://ein.llc/start.md\n", "text/markdown")
    if host == "neomorphic.io" and path in {"/lab/conformance-index/", "/lab/receipt-verifier/"}:
        return text_response("<html>static lab</html>", "text/html; charset=utf-8")
    return text_response("ok")


def persona_map(report):
    return {persona["id"]: persona for persona in report["personas"]}


class PureTests(unittest.TestCase):
    def test_skill_directory_is_the_29_on_main(self):
        names = bench.skill_names()
        self.assertEqual(len(names), 29)
        self.assertEqual(len(names), len(set(names)))
        for action in bench.ACTION_SKILLS:
            self.assertIn(action, names)
        self.assertNotIn("samedaydesk-remote-mcp", names)
        root = bench.repo_root()
        found = sorted(
            path.name for path in (root / "actions").iterdir()
            if path.is_dir() and (root / "skills" / path.name / "SKILL.md").is_file()
        )
        self.assertEqual(found, sorted(bench.ACTION_SKILLS))
        self.assertEqual(len(found), 7)

    def test_exact_token_rule_discards_trending_and_partial_tokens(self):
        sibling = {
            "skills": [
                {"source": "other/repo", "skillId": "web-extract", "name": "web-extract", "installs": 50},
                {"source": bench.SOURCE_REPO, "skillId": "wallet-enrich", "name": "wallet-enrich", "installs": 9},
                {"source": bench.SOURCE_REPO, "skillId": "web-extract", "name": "web-extract", "installs": 1},
            ],
        }
        row = bench.select_exact_row("web-extract", sibling)
        self.assertEqual(row["installs"], 1)
        trending = {
            "count": 0,
            "skills": [{"source": "trending/default", "skillId": "hot-skill", "name": "hot-skill", "installs": 1000}],
        }
        self.assertIsNone(bench.select_exact_row("a2a-card-lint", trending))
        partial = {"skills": [{
            "source": bench.SOURCE_REPO,
            "skillId": "mcp-wire-check",
            "name": "mcp-wire-check",
            "installs": 1,
        }]}
        self.assertIsNone(bench.select_exact_row("mcp", partial))
        self.assertIsNone(bench.select_exact_row("wire-check", partial))
        self.assertEqual(bench.classify_skill("web-extract", row)["group"], "listed_seed")
        self.assertEqual(bench.classify_skill("a2a-card-lint", None)["group"], "unseeded_action")
        self.assertIsNone(bench.classify_skill("a2a-card-lint", None)["installs"])
        zero = {"source": bench.SOURCE_REPO, "skillId": "a2a-card-lint", "name": "a2a-card-lint", "installs": 0}
        self.assertEqual(bench.classify_skill("a2a-card-lint", zero)["group"], "unseeded_action")
        self.assertEqual(bench.classify_skill("a2a-card-lint", zero)["installs"], 0)

    def test_static_status_is_not_copied_onto_the_house_api(self):
        static = bench.Hop(
            step="static",
            method="GET",
            url=bench.URL["conformance_index"],
            requested_url=bench.URL["conformance_index"],
            status=200,
            body=b"static-lab",
            body_bytes=len(b"static-lab"),
            fetched_at="2026-12-03T00:00:00Z",
        )
        api = bench.Hop(
            step="api",
            method="GET",
            url=bench.URL["conformance_api"],
            requested_url=bench.URL["conformance_api"],
            status=404,
            body=b"missing-api",
            body_bytes=len(b"missing-api"),
            fetched_at="2026-12-03T00:00:01Z",
        )
        record = bench.measure_twin(static, api)
        self.assertEqual(record["static_status"], 200)
        self.assertEqual(record["api_status"], 404)
        self.assertFalse(record["status_copied_from_static"])
        self.assertNotEqual(record["static_sha256"], record["api_sha256"])
        self.assertNotEqual(record["static_url"], record["api_url"])

    def test_shard_budget_is_above_100000_only(self):
        self.assertFalse(bench.over_shard_budget(100000))
        self.assertTrue(bench.over_shard_budget(100001))
        small = bench.Hop(
            step="shard",
            method="GET",
            url=bench.URL["units_x402"],
            status=200,
            body=b'{"data":[]}',
            body_bytes=100000,
        )
        self.assertEqual(bench.shard_defect_list(small), [])
        large = bench.Hop(
            step="shard",
            method="GET",
            url=bench.URL["units_x402"],
            status=200,
            body=b"not-json",
            body_bytes=100001,
        )
        codes = [item["code"] for item in bench.shard_defect_list(large)]
        self.assertIn("shard_over_budget", codes)
        self.assertIn("shard_not_json", codes)

    def test_historical_baselines_keep_v1_and_v2_scores(self):
        historical = bench.load_historical()
        self.assertEqual(historical["v1"]["p1"], 66)
        self.assertEqual(historical["v1"]["p6"], 26)
        self.assertNotIn("p7", historical["v1"])
        self.assertNotIn("p9", historical["v1"])
        self.assertEqual(historical["v2"]["p1"], 66)
        self.assertEqual(historical["v2"]["p6"], 12)
        self.assertEqual(historical["v2"]["p7"], 0)
        self.assertEqual(historical["v2"]["p9"], 28)
        self.assertEqual(historical["v2"]["p10"], 0)
        self.assertEqual(historical["v1_fetched_at"], "2026-12-03T01:53:27Z")
        self.assertEqual(historical["v2_fetched_at"], "2026-12-03T03:30:16Z")

    def test_sources_have_no_banned_punctuation_or_mailbox(self):
        for path in (Path(bench.__file__), Path(__file__)):
            text = path.read_text(encoding="utf-8")
            bench.assert_public_copy(text)
            self.assertNotIn("abuse" + "@", text.lower())
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)


class ClientTests(unittest.TestCase):
    def test_post_and_outside_urls_are_not_sent(self):
        server = Server(router)
        try:
            client = bench.Client(mock_origin=server.origin, timeout=5)
            with self.assertRaises(bench.MethodNotAllowed):
                client.fetch("POST", bench.URL["lab"], "post")
            outside = client.fetch("GET", "https://example.com/lab", "outside")
            secret = client.fetch("GET", "https://neomorphic.io/lab/?token=secret", "secret")
            self.assertIsNone(outside[-1].status)
            self.assertIsNone(secret[-1].status)
            self.assertEqual(server.calls, [])
        finally:
            server.close()

    def test_redirect_stays_inside_vetted_hosts(self):
        def redirect_router(method, host, path, query):
            if host == "github.com":
                return 302, [("Location", "https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/README.md")], b""
            if host == "raw.githubusercontent.com":
                return text_response("readme")
            return text_response("no", status=404)

        server = Server(redirect_router)
        try:
            client = bench.Client(mock_origin=server.origin, timeout=5)
            hops = client.fetch("GET", bench.URL["github_readme"], "readme")
            final = bench.final_hop(hops)
            self.assertEqual(final.status, 200)
            self.assertEqual(final.body, b"readme")
            self.assertEqual([call["method"] for call in server.calls], ["GET", "GET"])
            self.assertEqual(server.calls[1]["host"], "raw.githubusercontent.com")
        finally:
            server.close()

    def test_mock_origin_must_be_loopback(self):
        with self.assertRaises(ValueError):
            bench.Client(mock_origin="https://example.com")


class FixtureRunTests(unittest.TestCase):
    def setUp(self):
        State.qa = 0
        self.server = Server(router)
        self.client = bench.Client(mock_origin=self.server.origin, timeout=5)

    def tearDown(self):
        self.server.close()

    def test_ten_personas_split_static_api_and_skill_groups(self):
        report = bench.run_benchmark(self.client)
        bench.assert_complete(report)
        personas = persona_map(report)
        self.assertEqual([persona["id"] for persona in report["personas"]], [f"p{i}" for i in range(1, 11)])
        self.assertEqual(personas["p1"]["friction_score"], 8)
        self.assertEqual(personas["p2"]["friction_score"], 0)
        self.assertEqual(personas["p3"]["friction_score"], 0)
        self.assertEqual(personas["p4"]["friction_score"], 0)
        self.assertEqual(personas["p5"]["friction_score"], 8)
        self.assertEqual(personas["p6"]["friction_score"], 6)
        self.assertEqual(personas["p7"]["friction_score"], 0)
        self.assertEqual(personas["p8"]["friction_score"], 0)
        self.assertEqual(personas["p9"]["friction_score"], 14)
        self.assertEqual(personas["p10"]["friction_score"], 8)

        p1_twin = personas["p1"]["notes"]["conformance_twin"]
        p10_twin = personas["p10"]["notes"]["conformance_twin"]
        receipt_twin = personas["p5"]["notes"]["receipt_twin"]
        for twin in (p1_twin, p10_twin, receipt_twin):
            self.assertEqual(twin["static_status"], 200)
            self.assertEqual(twin["api_status"], 404)
            self.assertFalse(twin["status_copied_from_static"])
            self.assertNotEqual(twin["static_url"], twin["api_url"])

        counts = personas["p9"]["notes"]["counts"]
        self.assertEqual(counts["directories"], 29)
        self.assertEqual(counts["listed_seed"], 10)
        self.assertEqual(counts["unseeded_action"], 7)
        self.assertEqual(counts["other"], 12)
        rows = {row["skillId"]: row for row in personas["p9"]["notes"]["skills"]}
        self.assertEqual(len(rows), 29)
        self.assertNotIn("hot-skill", rows)
        self.assertEqual(rows["web-extract"]["installs"], 1)
        self.assertNotEqual(rows["web-extract"]["installs"], 50)
        self.assertEqual(rows["repo-security-scan"]["installs"], 1)
        self.assertIn("wallet-policy-safety", rows["repo-security-scan"]["discarded_unrelated"])
        self.assertEqual(rows["wallet-policy-safety"]["installs"], 1)
        self.assertNotEqual(rows["wallet-policy-safety"]["installs"], 9)
        self.assertFalse(rows["a2a-card-lint"]["exact_match"])
        self.assertIsNone(rows["a2a-card-lint"]["installs"])
        self.assertEqual(rows["a2a-card-lint"]["group"], "unseeded_action")
        self.assertIn("hot-skill", rows["a2a-card-lint"]["discarded_unrelated"])
        self.assertEqual(personas["p9"]["notes"]["owner_search"]["rows_attached"], 0)
        self.assertEqual(personas["p9"]["notes"]["owner_search"]["discarded_rows"], 3)
        self.assertEqual(personas["p10"]["notes"]["svg"], True)
        self.assertEqual(personas["p10"]["notes"]["qa_excluded_before"], 1)
        self.assertEqual(personas["p10"]["notes"]["qa_excluded_after"], 2)

        self.assertEqual([row["id"] for row in report["comparison"]], [f"p{i}" for i in range(1, 11)])
        p9_row = next(row for row in report["comparison"] if row["id"] == "p9")
        self.assertIsNone(p9_row["v1_friction"])
        self.assertEqual(p9_row["v2_friction"], 28)
        self.assertEqual(p9_row["v3_friction"], 14)
        self.assertEqual(p9_row["delta_v2_to_v3"], -14)
        p1_row = next(row for row in report["comparison"] if row["id"] == "p1")
        self.assertEqual(p1_row["v1_friction"], 66)
        self.assertEqual(p1_row["v2_friction"], 66)

        shard = next(row for row in report["surfaces"] if row["url"].endswith("units-x402.json"))
        self.assertIsNone(shard["v1"]["status"])
        self.assertIsNone(shard["v2"]["status"])
        self.assertEqual(shard["v3"]["status"], 200)
        self.assertLessEqual(shard["v3"]["body_bytes"], 100000)
        self.assertEqual(len(shard["v3"]["sha256"]), 64)
        api = next(row for row in report["surfaces"] if row["url"] == bench.URL["conformance_api"])
        self.assertEqual(api["v3"]["status"], 404)
        static = next(row for row in report["surfaces"] if row["url"] == bench.URL["conformance_index"])
        self.assertEqual(static["v3"]["status"], 200)
        self.assertNotEqual(api["v3"]["sha256"], static["v3"]["sha256"])
        start = next(row for row in report["surfaces"] if row["url"] == bench.URL["start"])
        self.assertEqual(start["v2"]["status"], 200)
        self.assertEqual(start["v3"]["status"], 200)
        self.assertRegex(start["v3"]["fetched_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

        hosts = {call["host"] for call in self.server.calls}
        self.assertTrue(hosts <= bench.VETTED_HOSTS)
        methods = {call["method"] for call in self.server.calls}
        self.assertTrue(methods <= {"GET", "HEAD", "OPTIONS"})
        queries = []
        for call in self.server.calls:
            self.assertEqual(call["headers"].get("x-pilot-qa"), "1")
            self.assertIn(bench.CONTACT, call["headers"].get("user-agent", ""))
            self.assertNotIn("authorization", call["headers"])
            self.assertNotIn("payment-signature", call["headers"])
            self.assertNotIn("/api/download", call["path"])
            if call["host"] == "skills.sh" and call["path"] == "/api/search" and call["query"].get("q"):
                self.assertEqual(call["query"].get("owner"), ["epistemedeus"])
                queries.append(call["query"]["q"][0])
        self.assertEqual(sorted(queries), sorted(bench.skill_names()))
        paths = [call["path"] for call in self.server.calls if call["host"] == "neomorphic.io"]
        self.assertNotIn("/commons/units.json", paths)
        self.assertIn("/commons/units-x402.json", paths)

        encoded = json.dumps(report, indent=2, sort_keys=True)
        markdown = bench.render_markdown(report)
        bench.assert_public_copy(encoded)
        bench.assert_public_copy(markdown)
        self.assertIn("PR 572", markdown)
        self.assertIn("did not fetch that PR", markdown)
        self.assertIn("status copied from static", markdown)
        self.assertIn("v1.3", markdown)
        for persona_id in [f"p{i}" for i in range(1, 11)]:
            self.assertIn(persona_id, markdown)
        self.assertNotIn("\u2014", markdown)
        self.assertNotIn("\u2013", markdown)
        self.assertEqual(report["payments"], 0)
        self.assertEqual(report["external_posts"], 0)
        self.assertEqual(report["issues_opened"], 0)

        head = next(hop for hop in personas["p5"]["hops"] if hop["method"] == "HEAD")
        challenge = next(hop for hop in personas["p5"]["hops"] if hop["step"] == "unpaid seller-integrity-audit GET")
        self.assertIsNone(head["sha256"])
        self.assertEqual(len(challenge["sha256"]), 64)
        self.assertEqual(challenge["status"], 402)

    def test_partial_report_is_not_saved(self):
        report = bench.run_benchmark(self.client, only={"p9"})
        with tempfile.TemporaryDirectory() as tmp:
            json_out = os.path.join(tmp, "out.json")
            md_out = os.path.join(tmp, "out.md")
            with self.assertRaises(bench.PartialReport):
                bench.write_report(report, json_out, md_out)
            self.assertFalse(os.path.exists(json_out))
            self.assertFalse(os.path.exists(md_out))


if __name__ == "__main__":
    unittest.main()
