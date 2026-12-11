#!/usr/bin/env python3
"""Local tests for the wave 20 cold-agent funnel harness.

No public host is contacted. The suite checks the method guard, the
one initialize POST, the receipt/verify split, the shard budget, the
v1.4 skill scope, and the copied v1 to v3 scores.

Contact: contact@neomorphic.io
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import run_funnel_v4 as bench


ROOT = Path(__file__).resolve().parent
SHIM = (
    'KNOWLEDGE_URL = "https://api.neomorphic.io/api/v1/knowledge"\n'
    'KNOWLEDGE_TWIN_URL = "https://api.neomorphic.io/api/v1/knowledge"\n'
).encode("utf-8")
SHIM_SHA = hashlib.sha256(SHIM).hexdigest()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><title>doctor</title></svg>'
SENTINEL_AMOUNT = "amount-sentinel-9f3c"
SENTINEL_PAYEE = "payee-sentinel-9f3c"
V3_EIN_MCP_SHA = "a8fe9e243be08ab530902a1792bc97a2150e75092dcf3cea3cb950de79ab547d"


def payment_token() -> str:
    payload = {
        "x402Version": 2,
        "accepts": [{
            "scheme": "exact",
            "network": "eip155:8453",
            "amount": SENTINEL_AMOUNT,
            "payTo": SENTINEL_PAYEE,
        }],
    }
    if State.bazaar:
        payload["extensions"] = {
            "bazaar": {
                "info": {"input": {"type": "http"}},
                "schema": {"type": "object"},
            },
        }
    return base64_json(payload)


def base64_json(payload: dict) -> str:
    import base64
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")


class State:
    units = 305
    oversize = ""
    conformance_api = 200
    receipt_verify = 200
    receipt_verifier = 200
    bazaar = True
    example = True
    mcp_status = 405
    allow = "POST"
    init_status = 200
    telemetry_fields = True
    pii = False
    freeze_qa = False
    qa = 0
    download_status = 200


def reset_state() -> None:
    State.units = 305
    State.oversize = ""
    State.conformance_api = 200
    State.receipt_verify = 200
    State.receipt_verifier = 200
    State.bazaar = True
    State.example = True
    State.mcp_status = 405
    State.allow = "POST"
    State.init_status = 200
    State.telemetry_fields = True
    State.pii = False
    State.freeze_qa = False
    State.qa = 0
    State.download_status = 200


def json_response(status, payload, content_type="application/json"):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    return status, [("Content-Type", content_type)], body


def text_response(body, content_type="text/plain; charset=utf-8", status=200):
    data = body if isinstance(body, bytes) else body.encode("utf-8")
    return status, [("Content-Type", content_type)], data


def units_body(count: int) -> bytes:
    return json.dumps({
        "data": [
            {"id": f"ku_{index}", "insight": {"summary": "8190 byte line"}}
            for index in range(count)
        ],
    }).encode("utf-8")


def shard_body(protocol: str) -> bytes:
    if State.oversize == protocol:
        pad = "x" * 100200
        return json.dumps({"protocol": protocol, "data": [{"id": "ku_1", "pad": pad}]}).encode("utf-8")
    return json.dumps({"protocol": protocol, "data": [{"id": "ku_1"}]}).encode("utf-8")


def catalog_body() -> dict:
    request = {}
    if State.example:
        request["exampleUrl"] = (
            "https://agents.samedaydesk.com/commerce/seller-integrity-audit"
            "?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com"
        )
    return {
        "items": [{
            "identity": {"id": "seller-integrity-audit"},
            "resource": {"routeTemplate": "/commerce/seller-integrity-audit"},
            "request": request,
        }],
    }


def telemetry_body() -> dict:
    if not State.freeze_qa:
        State.qa += 1
    payload = {
        "schema": "fixture.telemetry",
        "qaExcludedCount": State.qa,
        "privacy": {"piiStored": State.pii, "rawIpStored": False},
    }
    if State.telemetry_fields:
        payload["storage"] = {"disk-daily-rollup": {"days": 1}}
        payload["continuousHistory"] = [{"day": "2026-12-03"}]
    return payload


def router(method, host, path, query):
    key = path.rstrip("/") or "/"
    if host == "skills.sh" and key.startswith("/api/download/epistemedeus/x402-data-gateway-skills/"):
        name = key.rsplit("/", 1)[-1]
        if State.download_status != 200:
            return json_response(State.download_status, {"error": "missing", "skill": name})
        return json_response(200, {"ok": True, "skill": name})
    if host == "api.neomorphic.io" and key == "/api/v1/knowledge":
        return json_response(200, {"data": [{"id": "ku_1"}], "next_cursor": "abc", "nextCursor": "abc"})
    if host == "api.neomorphic.io" and key == "/api/lab/v1/conformance-index":
        return json_response(State.conformance_api, {"surface": "conformance-index", "status": State.conformance_api})
    if host == "api.neomorphic.io" and key == "/api/lab/v1/receipt/verify":
        return json_response(State.receipt_verify, {"surface": "receipt/verify", "status": State.receipt_verify})
    if host == "api.neomorphic.io" and key == "/api/lab/v1/receipt-verifier":
        return json_response(State.receipt_verifier, {"surface": "receipt-verifier", "status": State.receipt_verifier})
    if host == "api.neomorphic.io" and key == "/api/lab/v1/telemetry/summary":
        return json_response(200, telemetry_body())
    if host == "api.neomorphic.io" and key == "/api/lab/v1/badge.svg":
        return text_response(SVG, "image/svg+xml")
    if host == "agents.samedaydesk.com" and key == "/.well-known/x402":
        return json_response(200, catalog_body())
    if host == "agents.samedaydesk.com" and key == "/commerce/seller-integrity-audit":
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
    if host == "ein.llc" and key == "/mcp":
        if method == "POST":
            if State.init_status != 200:
                return json_response(State.init_status, {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "error": {"code": -32600, "message": "fixture reject"},
                })
            return json_response(200, {
                "jsonrpc": "2.0",
                "id": 1,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "fixture", "version": "0"},
                },
            })
        headers = [("Content-Type", "application/json")]
        if State.allow is not None:
            headers.append(("Allow", State.allow))
        body = json.dumps({"title": "Method Not Allowed", "protocolVersion": "2025-03-26"}).encode("utf-8")
        return State.mcp_status, headers, body
    if host == "ein.llc" and key == "/.well-known/agent-card.json":
        return json_response(200, {"name": "Fixture EIN", "skills": [{"id": "form"}]})
    if host == "ein.llc" and key == "/.well-known/mcp.json":
        return json_response(200, {"name": "Fixture EIN MCP"})
    if host == "samedaydesk.com" and key == "/.well-known/agent-card.json":
        return json_response(200, {"name": "Fixture Desk", "skills": [{"id": "desk"}]})
    if host == "samedaydesk.com" and key == "/.well-known/mcp.json":
        return json_response(200, {"name": "Fixture Desk MCP"})
    if host == "samedaydesk.com" and key == "/start.md":
        return text_response(
            "seller-integrity-audit\n" + bench.URL["start"] + "\nhttps://ein.llc/start.md\n",
            "text/markdown",
        )
    if host == "ein.llc" and key in {"/skill.md", "/start.md", "/llms.txt"}:
        return text_response("EIN.LLC formation offer. Next: https://ein.llc/start.md\n", "text/markdown")
    if host == "ein.llc" and key in {"/api/v1/service-catalog", "/api/agent/v1/openapi.json"}:
        return json_response(200, {"openapi": "3.0.0"})
    if host == "neomorphic.io" and key == "/commons/units.json":
        return json_response(200, units_body(State.units))
    if host == "neomorphic.io" and key.startswith("/commons/units-") and key.endswith(".json"):
        protocol = key.rsplit("units-", 1)[-1][:-5]
        return json_response(200, shard_body(protocol))
    if host == "neomorphic.io" and key == "/lab/shims/x402-doctor.py":
        return text_response(SHIM, "text/plain; charset=utf-8")
    if host == "neomorphic.io" and key in {"/lab/doctor", "/lab/doctor/index.md"}:
        page = "\n".join((
            f"SHA-256: {SHIM_SHA}",
            "8190",
            "Access-Control-Expose-Headers",
            bench.URL["start"],
            bench.URL["shim"],
        ))
        kind = "text/markdown" if key.endswith(".md") else "text/html; charset=utf-8"
        return text_response(page, kind)
    if host == "neomorphic.io" and key in {"/lab", "/lab/index.md"}:
        return text_response("a2a-card-lint\n" + bench.URL["lab"], "text/html")
    if host == "github.com" and key.endswith("/server.json"):
        return json_response(200, {
            "name": "io.example/fixture",
            "description": "Fixture MCP server for the cold agent harness.",
            "version": "0.1.0",
        })
    if host == "github.com" and key.endswith("/glama.json"):
        return json_response(200, {"maintainers": ["fixture-user"]})
    if host == "github.com":
        body = "\n".join((
            bench.ACP_COMMAND,
            bench.REGISTRY_COMMAND,
            "a2a-card-lint",
            bench.URL["start"],
            "plain template text",
        ))
        return text_response(body)
    if host in {"neomorphic.io", "ein.llc", "samedaydesk.com", "api.neomorphic.io"}:
        return text_response(f"fixture page {key}", "text/html")
    return 599, [("Content-Type", "text/plain")], f"unexpected {host}{path}".encode("utf-8")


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
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        self.server.calls.append({
            "method": method,
            "host": host,
            "path": path,
            "query": query,
            "body": raw,
            "headers": {key.lower(): value for key, value in self.headers.items()},
        })
        status, headers, body = self.server.router(method, host, path, query)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body) if method != "HEAD" else 0))
        self.end_headers()
        if method != "HEAD":
            self.wfile.write(body)


class Server:
    def __init__(self, route):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.router = route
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


def write_skill(root: Path, name: str, frontmatter: str) -> None:
    folder = root / "skills" / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {frontmatter}\ndescription: fixture\n---\n\n# {name}\n",
        encoding="utf-8",
    )


class FunnelV4Tests(unittest.TestCase):
    def setUp(self):
        reset_state()
        self.server = Server(router)
        self.skill_root = tempfile.TemporaryDirectory()
        write_skill(Path(self.skill_root.name), "alpha", "alpha")
        write_skill(Path(self.skill_root.name), "beta", "beta")

    def tearDown(self):
        self.server.close()
        self.skill_root.cleanup()

    def client(self):
        return bench.Client(mock_origin=self.server.origin, timeout=5, pace=0)

    def run_report(self, historical: Path | None = None, skill_ref: str | None = None):
        return bench.run_benchmark(
            self.client(),
            Path(self.skill_root.name),
            skill_ref,
            historical or bench.repo_root(),
        )

    def test_read_methods_reject_writes_before_connect(self):
        client = self.client()
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.assertRaises(bench.MethodNotAllowed):
                client.fetch(method, bench.URL["ein_mcp"], "blocked")
        self.assertEqual(self.server.calls, [])
        self.assertEqual(client.post_count, 0)

    def test_one_initialize_post_and_second_is_refused(self):
        client = self.client()
        hop = client.post_initialize(bench.URL["ein_mcp"], "jsonrpc initialize", "2025-03-26")
        self.assertEqual(hop.status, 200)
        described = bench.describe_initialize_request(client.initialize_body)
        self.assertEqual(described["method"], "initialize")
        self.assertFalse(described["calls_tool"])
        self.assertFalse(described["has_payment_signature"])
        self.assertFalse(described["mutates_merch"])
        with self.assertRaises(bench.MethodNotAllowed):
            client.post_initialize(bench.URL["ein_mcp"], "jsonrpc initialize", "2025-03-26")
        posts = [call for call in self.server.calls if call["method"] == "POST"]
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0]["host"], "ein.llc")
        self.assertEqual(posts[0]["path"], "/mcp")
        body = json.loads(posts[0]["body"].decode("utf-8"))
        self.assertEqual(body["method"], "initialize")
        self.assertEqual(posts[0]["headers"].get("x-pilot-qa"), "1")
        self.assertIn("contact@neomorphic.io", posts[0]["headers"].get("user-agent", ""))
        self.assertNotIn("payment-signature", posts[0]["headers"])

    def test_initialize_refuses_other_urls(self):
        client = self.client()
        for url in (
            "https://example.com/mcp",
            "https://ein.llc/mcp?pay=1",
            "https://samedaydesk.com/mcp",
            "https://ein.llc/api/v1/service-catalog",
        ):
            with self.assertRaises(bench.MethodNotAllowed):
                client.post_initialize(url, "jsonrpc initialize", "2025-03-26")
        self.assertEqual(client.post_count, 0)
        self.assertEqual(self.server.calls, [])

    def test_seller_example_is_not_invented(self):
        payload = {
            "items": [{
                "identity": {"id": "seller-integrity-audit"},
                "resource": {"routeTemplate": "/commerce/seller-integrity-audit", "url": "https://agents.samedaydesk.com/commerce/seller-integrity-audit"},
                "request": {},
            }],
        }
        self.assertIsNone(bench.seller_example(payload))

    def test_bazaar_view_records_presence_without_prices(self):
        token = payment_token()
        hop = bench.Hop(
            step="audit",
            method="GET",
            url=bench.URL["x402"],
            status=402,
            pairs=[("PAYMENT-REQUIRED", token)],
        )
        view = bench.bazaar_view(hop)
        self.assertTrue(view["decoded"])
        self.assertTrue(view["extensions_bazaar_present"])
        self.assertTrue(view["accept_has_amount_key"])
        self.assertTrue(view["accept_has_pay_to_key"])
        blob = json.dumps(view)
        self.assertNotIn(SENTINEL_AMOUNT, blob)
        self.assertNotIn(SENTINEL_PAYEE, blob)
        State.bazaar = False
        bare = bench.Hop(
            step="audit",
            method="GET",
            url=bench.URL["x402"],
            status=402,
            pairs=[("PAYMENT-REQUIRED", payment_token())],
        )
        self.assertFalse(bench.bazaar_view(bare)["extensions_bazaar_present"])

    def test_telemetry_key_paths_and_protocol_choice(self):
        payload = {"storage": {"disk-daily-rollup": {"days": 2}}, "items": [{"continuousHistory": [1]}]}
        found = bench.find_key_paths(payload, "disk-daily-rollup")
        self.assertEqual(found[0]["path"], "$.storage.disk-daily-rollup")
        self.assertEqual(found[0]["match"], "key")
        history = bench.find_key_paths(payload, "continuousHistory")
        self.assertEqual(history[0]["path"], "$.items[0].continuousHistory")
        stored = bench.find_key_paths({"coverage": {"storage": "disk-daily-rollup", "continuousHistory": True}}, "disk-daily-rollup")
        self.assertEqual(stored[0]["path"], "$.coverage.storage")
        self.assertEqual(stored[0]["match"], "value")
        version, source = bench.choose_protocol_version("use protocolVersion 2024-11-05 please")
        self.assertEqual((version, source), ("2024-11-05", "get_body"))
        version, source = bench.choose_protocol_version("no version here")
        self.assertEqual(version, bench.DEFAULT_MCP_VERSION)
        self.assertTrue(source.startswith("default_"))

    def test_allow_parser(self):
        self.assertIsNone(bench.allow_methods(None))
        self.assertEqual(bench.allow_methods("get, POST"), ["GET", "POST"])
        self.assertNotIn("POST", bench.allow_methods("GET"))

    def test_missing_baseline_is_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = bench.load_historical(Path(tmp))
        self.assertFalse(loaded["v1"]["present"])
        self.assertIn("not in this checkout", loaded["v1"]["reason"])
        self.assertFalse(loaded["v3"]["present"])

    def test_real_baselines_are_copied(self):
        loaded = bench.load_historical(bench.repo_root())
        self.assertTrue(loaded["v1"]["present"])
        self.assertEqual(loaded["v1"]["by_id"]["p1"]["friction_score"], 66)
        self.assertNotIn("p7", loaded["v1"]["by_id"])
        self.assertEqual(loaded["v2"]["by_id"]["p1"]["friction_score"], 66)
        self.assertEqual(loaded["v2"]["by_id"]["p9"]["friction_score"], 28)
        self.assertEqual(loaded["v3"]["by_id"]["p1"]["friction_score"], 16)
        self.assertEqual(loaded["v3"]["by_id"]["p10"]["friction_score"], 8)
        nulls = [hop for hop in loaded["v1"]["by_id"]["p2"]["hops"] if hop.get("sha256") is None]
        self.assertTrue(nulls)
        self.assertTrue(nulls[0]["sha256_null_in_baseline"])

    def test_main_skill_list_is_repo_scoped(self):
        paths, source = bench.main_skill_paths(bench.repo_root(), "origin/main")
        names = [path.split("/")[1] for path in paths]
        listed = subprocess.check_output(
            ["git", "-C", str(bench.repo_root()), "ls-tree", "-r", "--name-only", "origin/main"],
            text=True,
        )
        expected = sorted(
            line for line in listed.splitlines()
            if line.count("/") == 2 and line.startswith("skills/") and line.endswith("/SKILL.md")
        )
        self.assertEqual(paths, expected)
        self.assertEqual(source, "origin/main")
        self.assertIn("x402-bazaar-check", names)
        self.assertIn("webmcp-lint", names)
        self.assertEqual(bench.ref_commit(bench.repo_root(), "origin/main"), subprocess.check_output(
            ["git", "-C", str(bench.repo_root()), "rev-parse", "origin/main"],
            text=True,
        ).strip())
        self.assertTrue(all(path.count("/") == 2 for path in paths))
        self.assertGreaterEqual(len(names), 31)

    def test_happy_path_copies_history_and_hides_prices(self):
        report = self.run_report()
        scores = {row["id"]: row["friction"]["v4"] for row in report["progression"]}
        if any(score != 0 for score in scores.values()):
            defects = {
                persona["id"]: persona["defects"]
                for persona in report["personas"]
                if persona["defects"]
            }
            self.fail(json.dumps(defects, indent=2)[:4000])
        p1 = next(row for row in report["progression"] if row["id"] == "p1")
        self.assertEqual(p1["friction"]["v1"], 66)
        self.assertEqual(p1["friction"]["v2"], 66)
        self.assertEqual(p1["friction"]["v3"], 16)
        self.assertEqual(p1["friction"]["v4"], 0)
        self.assertEqual(p1["delta_v2_to_v3"], -50)
        p9 = next(row for row in report["progression"] if row["id"] == "p9")
        self.assertIsNone(p9["friction"]["v1"])
        self.assertEqual(p9["runs"]["v1"]["reason"], "persona is not in this baseline")
        self.assertEqual(p9["friction"]["v2"], 28)
        self.assertEqual(p9["friction"]["v3"], 14)
        checks = report["claim_checks"]
        self.assertEqual(checks["units"]["measured_records"], 305)
        self.assertTrue(checks["units"]["claim_met"])
        self.assertTrue(checks["shard_claim"]["all_under_100000"])
        self.assertEqual(checks["conformance_twin"]["api_status"], 200)
        self.assertFalse(checks["conformance_twin"]["status_copied_from_static"])
        self.assertEqual(checks["receipt_verify"]["final_status"], 200)
        self.assertEqual(checks["receipt_verifier_api"]["final_status"], 200)
        self.assertNotEqual(checks["receipt_verify"]["sha256"], checks["receipt_verifier_api"]["sha256"])
        self.assertFalse(checks["receipt_status_copied"])
        self.assertTrue(checks["bazaar"]["extensions_bazaar_present"])
        self.assertTrue(checks["mcp_get"]["expected_status_met"])
        self.assertTrue(checks["mcp_get"]["allow_includes_post"])
        self.assertTrue(checks["initialize"]["ok"])
        self.assertFalse(checks["initialize"]["paid"])
        self.assertFalse(checks["initialize"]["tool_called"])
        self.assertEqual(checks["skills"]["directories"], 2)
        self.assertEqual(checks["skills"]["download_200"], 2)
        self.assertEqual(checks["telemetry_fields_present_after"]["disk-daily-rollup"], True)
        self.assertEqual(checks["telemetry_fields_present_after"]["continuousHistory"], True)
        surface = next(row for row in report["surfaces"] if row["method"] == "GET" and row["url"] == bench.URL["ein_mcp"])
        self.assertEqual(surface["v3"]["status"], 405)
        self.assertEqual(surface["v3"]["sha256"], V3_EIN_MCP_SHA)
        self.assertEqual(surface["v3"]["body_bytes"], 697)
        blob = json.dumps(report)
        self.assertNotIn(SENTINEL_AMOUNT, blob)
        self.assertNotIn(SENTINEL_PAYEE, blob)
        self.assertNotIn("Neomorphic" + " LLC", blob)
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)
        posts = [call for call in self.server.calls if call["method"] == "POST"]
        self.assertEqual(len(posts), 1)
        self.assertEqual(report["payments"], 0)
        self.assertFalse(report["demand_counted"])
        self.assertFalse(report["revenue_counted"])

    def test_claim_miss_does_not_copy_status_or_invent_audit(self):
        State.units = 3
        State.oversize = "x402"
        State.conformance_api = 404
        State.receipt_verify = 404
        State.receipt_verifier = 200
        State.bazaar = False
        State.mcp_status = 404
        State.allow = None
        State.init_status = 400
        State.telemetry_fields = False
        State.pii = True
        State.freeze_qa = True
        State.download_status = 404
        report = self.run_report()
        checks = report["claim_checks"]
        self.assertEqual(checks["units"]["measured_records"], 3)
        self.assertFalse(checks["units"]["claim_met"])
        self.assertFalse(checks["shard_claim"]["all_under_100000"])
        self.assertEqual(checks["conformance_twin"]["api_status"], 404)
        self.assertEqual(checks["conformance_twin"]["static_status"], 200)
        self.assertFalse(checks["conformance_twin"]["status_copied_from_static"])
        self.assertEqual(checks["receipt_verify"]["final_status"], 404)
        self.assertEqual(checks["receipt_verifier_api"]["final_status"], 200)
        self.assertFalse(checks["receipt_status_copied"])
        self.assertFalse(checks["bazaar"]["extensions_bazaar_present"])
        self.assertFalse(checks["mcp_get"]["expected_status_met"])
        self.assertIsNone(checks["mcp_get"]["allow_includes_post"])
        self.assertFalse(checks["initialize"]["ok"])
        self.assertFalse(checks["initialize"]["paid"])
        self.assertEqual(checks["telemetry_fields_present_after"]["continuousHistory"], False)
        self.assertEqual(checks["skills"]["download_200"], 0)
        codes = {item["code"] for persona in report["personas"] for item in persona["defects"]}
        self.assertIn("units_count_not_claim", codes)
        self.assertIn("shard_over_budget", codes)
        self.assertIn("api_not_200", codes)
        self.assertIn("bazaar_absent", codes)
        self.assertIn("mcp_get_unexpected", codes)
        self.assertIn("allow_post_missing", codes)
        self.assertIn("telemetry_field_missing", codes)
        self.assertEqual(len([call for call in self.server.calls if call["method"] == "POST"]), 1)

    def test_absent_example_url_is_not_fetched(self):
        State.example = False
        report = bench.run_benchmark(
            self.client(),
            Path(self.skill_root.name),
            None,
            bench.repo_root(),
            only={"p5"},
        )
        persona = report["personas"][0]
        urls = [hop["url"] for hop in persona["hops"]]
        self.assertFalse(any("seller-integrity-audit" in url for url in urls))
        self.assertFalse(persona["notes"]["example_url_fetched"])
        self.assertIsNone(persona["notes"]["example_url"])
        self.assertTrue(any(item["code"] == "example_url_absent" for item in persona["defects"]))
        self.assertFalse(any(call["method"] == "POST" for call in self.server.calls))

    def test_partial_and_outside_live_paths_are_not_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_out = str(Path(tmp) / "out.json")
            md_out = str(Path(tmp) / "out.md")
            code = bench.main([
                "--mock-origin", self.server.origin,
                "--only", "p1",
                "--skill-root", self.skill_root.name,
                "--json-out", json_out,
                "--md-out", md_out,
            ])
            self.assertEqual(code, 2)
            self.assertFalse(Path(json_out).exists())
        code = bench.main([
            "--live",
            "--json-out", "/tmp/funnel-v4-outside.json",
            "--md-out", "/tmp/funnel-v4-outside.md",
        ])
        self.assertEqual(code, 2)
        self.assertFalse(Path("/tmp/funnel-v4-outside.json").exists())

    def test_saved_report_has_progression_and_no_banned_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_out = str(Path(tmp) / "results.json")
            md_out = str(Path(tmp) / "BASELINE.md")
            code = bench.main([
                "--mock-origin", self.server.origin,
                "--skill-root", self.skill_root.name,
                "--historical-root", str(bench.repo_root()),
                "--json-out", json_out,
                "--md-out", md_out,
            ])
            self.assertEqual(code, 0, msg=f"main returned {code}")
            text = Path(md_out).read_text(encoding="utf-8")
            self.assertIn("synthetic QA", text)
            self.assertIn("excluded from demand and from revenue", text)
            self.assertIn("| p1 | 66 | 66 | 16 | 0 |", text)
            self.assertIn("https://api.neomorphic.io/api/lab/v1/receipt/verify", text)
            self.assertIn("https://ein.llc/mcp", text)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)
            self.assertNotIn(bench.BANNED_MAILBOX, text)
            self.assertNotIn("Neomorphic" + " LLC", text)
            self.assertNotIn(SENTINEL_AMOUNT, text)
            saved = json.loads(Path(json_out).read_text(encoding="utf-8"))
            self.assertEqual(saved["post_count"], 1)
            self.assertEqual(saved["payments"], 0)


if __name__ == "__main__":
    raise SystemExit(unittest.main(verbosity=2))
