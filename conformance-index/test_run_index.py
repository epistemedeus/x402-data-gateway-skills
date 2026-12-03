#!/usr/bin/env python3
"""Unit tests for the conformance index. Python 3 standard library only."""

from __future__ import annotations

import hashlib
import json
import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import run_index

ROOT = Path(__file__).resolve().parent
EXPOSE = "PAYMENT-REQUIRED, PAYMENT-RESPONSE"
SENTINEL = "SENTINEL_PAYEE_DO_NOT_LEAK"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        self.dispatch()

    def do_HEAD(self):
        self.dispatch()

    def do_OPTIONS(self):
        self.dispatch()

    def do_POST(self):
        self.dispatch()

    def dispatch(self):
        self.close_connection = True
        self.server.seen.append(
            {
                "method": self.command,
                "path": self.path,
                "qa": self.headers.get("X-Pilot-QA"),
                "user_agent": self.headers.get("User-Agent"),
                "origin": self.headers.get("Origin"),
            }
        )
        routes = self.server.routes
        route = routes(self) if callable(routes) else routes.get(self.path)
        if route is None:
            self.finish_response(404, [("Content-Type", "text/plain")], b"missing")
            return
        if callable(route):
            route(self)
            return
        status, headers, body = route
        self.finish_response(status, headers, body)

    def finish_response(self, status, headers, body):
        body = body or b""
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class Server:
    def __init__(self, routes):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.routes = routes
        self.httpd.seen = []
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def options():
    item = run_index.Options()
    item.timeout = 2
    item.concurrency = 4
    item.host_interval = 0
    item.allow_loopback = True
    item.allow_http = True
    item.max_body = 65536
    item.units_index = {}
    return item


def codes(result):
    return [item["code"] for item in result["findings"]]


def payment_value(tag_count, value_len):
    tags = ",".join('"t"' for _ in range(tag_count))
    prefix = '{"resource":{"tags":[' + tags + ']},"pad":"'
    suffix = '"}'
    pad = value_len - len(prefix.encode("ascii")) - len(suffix.encode("ascii"))
    if pad < 0:
        raise AssertionError("value length is shorter than the JSON frame")
    return prefix + ("x" * pad) + suffix


def x402_headers(value, expose=EXPOSE):
    headers = [
        ("Content-Type", "application/json"),
        ("PAYMENT-REQUIRED", value),
    ]
    if expose is not None:
        headers.append(("Access-Control-Expose-Headers", expose))
    return headers


def probe(protocol, url, routes, registry=None, units=None):
    server = Server(routes)
    try:
        opt = options()
        if units is not None:
            opt.units_index = run_index.index_units(units)
        if url.startswith("/"):
            full = server.base + url
        else:
            full = url
        target = {
            "id": "t",
            "protocol": protocol,
            "url": full,
            "source": "test",
            "source_detail": "local mock",
            "registry": registry,
        }
        result = run_index.probe_target(target, opt, run_index.HostPacer(0))
        return result, list(server.httpd.seen), server.base
    finally:
        server.close()


def mcp_registry(is_latest=True, status="active"):
    return {
        "name": "fixture/mcp",
        "version": "1.0.0",
        "is_latest": is_latest,
        "status": status,
        "remote_type": "streamable-http",
    }


CARD = {
    "name": "Fixture",
    "url": "http://127.0.0.1/agent",
    "version": "1.0.0",
    "capabilities": {"streaming": False},
    "skills": [{"id": "read", "name": "Read", "description": "Read a record"}],
}


class IndexTests(unittest.TestCase):
    def test_post_method_rejected_before_connect(self):
        wire = run_index.fetch_once("POST", "https://example.com/pay", 2, 1000, False, False)
        self.assertIn("GET, HEAD, or OPTIONS", wire["error"])
        self.assertIsNone(wire["status"])

    def test_required_headers(self):
        routes = {"/x": (200, [("Content-Type", "text/plain")], b"ok")}
        _result, seen, _base = probe("x402", "/x", routes)
        self.assertEqual(seen[0]["qa"], "1")
        self.assertEqual(seen[0]["user_agent"], run_index.USER_AGENT)
        self.assertEqual(seen[0]["origin"], "https://example.com")
        self.assertEqual(seen[0]["method"], "GET")

    def test_x402_pass(self):
        value = payment_value(1, 80)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertEqual(result["status"], 402)
        self.assertEqual(result["payment_required_line_bytes"], 20 + len(value.encode("ascii")))
        self.assertEqual(result["tags_count"], 1)
        self.assertIs(result["bazaar_header_ready"], False)
        self.assertNotIn(SENTINEL, json.dumps(result))

    def test_x402_line_6500_pass(self):
        value = payment_value(1, 6480)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["payment_required_line_bytes"], 6500)
        self.assertEqual(result["verdict"], "PASS", codes(result))

    def test_x402_line_6501_warn(self):
        value = payment_value(1, 6481)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["payment_required_line_bytes"], 6501)
        self.assertEqual(result["verdict"], "WARN")
        self.assertIn("payment_required_line_near_limit", codes(result))

    def test_x402_line_8190_warn(self):
        value = payment_value(1, 8170)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["payment_required_line_bytes"], 8190)
        self.assertEqual(result["payment_required_reconstructed_line_bytes"], 8190)
        self.assertIn("payment_required_line_near_limit", codes(result))
        self.assertNotIn("payment_required_line_over_limit", codes(result))
        self.assertGreater(result["header_block_bytes"], 8190)
        self.assertIn("header_block_over_8190", codes(result))
        self.assertEqual(result["verdict"], "FAIL", codes(result))

    def test_x402_line_8191_fail(self):
        value = payment_value(1, 8171)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["payment_required_line_bytes"], 8191)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("payment_required_line_over_limit", codes(result))

    def test_x402_missing_expose(self):
        value = payment_value(1, 40)
        routes = {"/paid": (402, x402_headers(value, expose=None), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("cors_expose_headers_missing", codes(result))

    def test_x402_wildcard_expose(self):
        value = payment_value(1, 40)
        routes = {"/paid": (402, x402_headers(value, expose="*"), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("cors_expose_headers_missing", codes(result))

    def test_x402_tags_over_cap(self):
        value = payment_value(6, 120)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["tags_count"], 6)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("tags_over_cap", codes(result))

    def test_x402_tags_five_pass(self):
        value = payment_value(5, 120)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["tags_count"], 5)
        self.assertEqual(result["verdict"], "PASS", codes(result))

    def test_x402_header_absent_reads_body_tags(self):
        body = json.dumps({"resource": {"tags": ["a", "b", "c", "d", "e", "f"]}}).encode("ascii")
        routes = {"/paid": (402, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertIn("payment_required_absent", codes(result))
        self.assertIn("tags_over_cap", codes(result))
        self.assertEqual(result["tags_count"], 6)
        self.assertEqual(result["verdict"], "FAIL")

    def test_x402_status_not_402(self):
        routes = {"/paid": (200, [("Content-Type", "application/json")], b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("http_status", codes(result))
        self.assertIsNone(result["bazaar_header_ready"])

    def test_x402_base64_payment_header(self):
        import base64

        raw = json.dumps({"resource": {"tags": ["a", "b"]}}).encode("ascii")
        value = base64.b64encode(raw).decode("ascii")
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["tags_count"], 2)
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertIs(result["bazaar_header_ready"], False)

    def test_bazaar_header_ready_true_keeps_pass(self):
        payload = {
            "resource": {"tags": ["a"]},
            "extensions": {
                "bazaar": {
                    "info": {"input": {"type": "http", "method": "GET"}},
                    "schema": {"type": "object", "properties": {"input": {"type": "object"}}},
                }
            },
            "payTo": SENTINEL,
        }
        value = json.dumps(payload, separators=(",", ":"))
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertIs(result["bazaar_header_ready"], True)
        self.assertEqual(result["verdict"], "PASS", codes(result))
        dumped = json.dumps(result)
        self.assertNotIn(SENTINEL, dumped)
        self.assertNotIn("payTo", dumped)

    def test_bazaar_header_ready_false_without_schema(self):
        payload = {
            "resource": {"tags": ["a"]},
            "extensions": {"bazaar": {"info": {"input": {"type": "http", "method": "GET"}}}},
        }
        value = json.dumps(payload, separators=(",", ":"))
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertIs(result["bazaar_header_ready"], False)
        self.assertEqual(result["verdict"], "PASS", codes(result))

    def test_bazaar_header_ready_base64(self):
        import base64

        payload = {
            "resource": {"tags": ["a"]},
            "extensions": {
                "bazaar": {
                    "info": {"input": {"type": "http", "method": "GET"}},
                    "schema": {"type": "object"},
                }
            },
        }
        value = base64.b64encode(json.dumps(payload).encode("ascii")).decode("ascii")
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertIs(result["bazaar_header_ready"], True)
        self.assertEqual(result["verdict"], "PASS", codes(result))

    def test_bazaar_in_body_is_not_header_ready(self):
        body = json.dumps({
            "extensions": {"bazaar": {"info": {"input": {}}, "schema": {"type": "object"}}},
            "payTo": SENTINEL,
        }).encode("ascii")
        routes = {"/paid": (402, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertIs(result["bazaar_header_ready"], False)
        self.assertIn("payment_required_absent", codes(result))
        self.assertNotIn(SENTINEL, json.dumps(result))

    def test_bazaar_ready_requires_both_objects(self):
        ready = {
            "extensions": {
                "bazaar": {
                    "info": {"input": {"type": "http"}},
                    "schema": {"type": "object"},
                }
            }
        }
        self.assertTrue(run_index.bazaar_header_ready_value(ready))
        missing_schema = {"extensions": {"bazaar": {"info": {"input": {}}}}}
        self.assertFalse(run_index.bazaar_header_ready_value(missing_schema))
        string_info = {"extensions": {"bazaar": {"info": "text", "schema": {"type": "object"}}}}
        self.assertFalse(run_index.bazaar_header_ready_value(string_info))
        self.assertFalse(run_index.bazaar_header_ready_value({"outputSchema": {"input": {}}}))

    def test_bazaar_summary_counts_http_402_only(self):
        rows = [
            {"protocol": "x402", "status": 402, "bazaar_header_ready": True},
            {"protocol": "x402", "status": 402, "bazaar_header_ready": False},
            {"protocol": "x402", "status": 404, "bazaar_header_ready": None},
            {"protocol": "mcp", "status": 402, "bazaar_header_ready": True},
        ]
        summary = run_index.bazaar_summary(rows)
        self.assertEqual(summary["http_402"], 2)
        self.assertEqual(summary["ready"], 1)
        self.assertEqual(summary["not_ready"], 1)
        self.assertEqual(summary["percent"], 50.0)

    def test_x402_line_sha256_and_value_not_stored(self):
        value = '{"resource":{"tags":["a"]},"note":"' + SENTINEL + '"}'
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        line = b"PAYMENT-REQUIRED: " + value.encode("ascii") + b"\r\n"
        self.assertEqual(result["payment_required_line_bytes"], len(line))
        self.assertEqual(result["payment_required_value_bytes"], len(value.encode("ascii")))
        self.assertEqual(result["payment_required_reconstructed_line_bytes"], len(line))
        self.assertEqual(result["payment_required_line_sha256"], hashlib.sha256(line).hexdigest())
        dumped = json.dumps(result)
        self.assertNotIn(SENTINEL, dumped)
        self.assertNotIn("payTo", dumped)

    def test_mcp_jsonrpc_pass(self):
        body = b'{"jsonrpc":"2.0","id":1,"result":{"ok":true}}'
        routes = {"/mcp": (200, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("mcp", "/mcp", routes, registry=mcp_registry())
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertEqual(result["envelope"], "jsonrpc")
        self.assertIsNone(result["bazaar_header_ready"])
        self.assertEqual(result["body_sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(result["body_sha256_scope"], "full")

    def test_mcp_sse_pass(self):
        body = b"event: message\ndata: {}\n\n"
        routes = {"/mcp": (200, [("Content-Type", "text/event-stream")], body)}
        result, _seen, _base = probe("mcp", "/mcp", routes, registry=mcp_registry())
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertEqual(result["envelope"], "sse")

    def test_mcp_not_latest_warn(self):
        body = b'{"jsonrpc":"2.0","result":{}}'
        routes = {"/mcp": (200, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("mcp", "/mcp", routes, registry=mcp_registry(is_latest=False))
        self.assertEqual(result["verdict"], "WARN")
        self.assertIn("registry_not_latest", codes(result))

    def test_mcp_404(self):
        routes = {}
        result, _seen, _base = probe("mcp", "/mcp", routes, registry=mcp_registry())
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["status"], 404)
        self.assertIn("mcp_not_found", codes(result))

    def test_mcp_405_no_envelope_warn(self):
        routes = {"/mcp": (405, [("Allow", "POST"), ("Content-Type", "text/plain")], b"")}
        result, seen, _base = probe("mcp", "/mcp", routes, registry=mcp_registry())
        self.assertEqual(result["verdict"], "WARN")
        self.assertIn("method_not_allowed", codes(result))
        self.assertIn("no_envelope", codes(result))
        self.assertIn("OPTIONS", [item["method"] for item in seen])

    def test_mcp_chunked_jsonrpc(self):
        body = b'{"jsonrpc":"2.0","result":{"ok":true}}'
        size = format(len(body), "x").encode("ascii")
        payload = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: application/json\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"Connection: close\r\n"
            b"\r\n"
            + size
            + b"\r\n"
            + body
            + b"\r\n0\r\n\r\n"
        )
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        port = sock.getsockname()[1]

        def serve():
            conn, _addr = sock.accept()
            try:
                conn.recv(65536)
                conn.sendall(payload)
            finally:
                conn.close()
                sock.close()

        threading.Thread(target=serve, daemon=True).start()
        opt = options()
        target = {
            "id": "chunk",
            "protocol": "mcp",
            "url": f"http://127.0.0.1:{port}/mcp",
            "source": "test",
            "source_detail": "chunked",
            "registry": mcp_registry(),
        }
        result = run_index.probe_target(target, opt, run_index.HostPacer(0))
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertEqual(result["body_sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(result["body_sha256_scope"], "full")

    def test_a2a_pass(self):
        body = json.dumps(CARD).encode("utf-8")
        routes = {"/.well-known/agent-card.json": (200, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("a2a", "/.well-known/agent-card.json", routes)
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertLessEqual(result["header_block_bytes"], 6500)

    def test_a2a_missing_field(self):
        card = dict(CARD)
        card.pop("skills")
        body = json.dumps(card).encode("utf-8")
        routes = {"/.well-known/agent-card.json": (200, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("a2a", "/.well-known/agent-card.json", routes)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("missing_field", codes(result))

    def test_a2a_large_header_fail(self):
        body = json.dumps(CARD).encode("utf-8")
        pad = "p" * (9000 - 9)
        routes = {
            "/.well-known/agent-card.json": (
                200,
                [("Content-Type", "application/json"), ("X-Pad", pad)],
                body,
            )
        }
        result, _seen, _base = probe("a2a", "/.well-known/agent-card.json", routes)
        self.assertEqual(result["max_header_line_bytes"], 9000)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("header_line_over_limit", codes(result))

    def test_a2a_header_warn(self):
        body = json.dumps(CARD).encode("utf-8")
        pad = "p" * (7000 - 9)
        routes = {
            "/.well-known/agent-card.json": (
                200,
                [("Content-Type", "application/json"), ("X-Pad", pad)],
                body,
            )
        }
        result, _seen, _base = probe("a2a", "/.well-known/agent-card.json", routes)
        self.assertEqual(result["max_header_line_bytes"], 7000)
        self.assertEqual(result["verdict"], "WARN", codes(result))

    def test_a2a_legacy_path_warn(self):
        body = json.dumps(CARD).encode("utf-8")
        routes = {"/.well-known/agent.json": (200, [("Content-Type", "application/json")], body)}
        result, _seen, _base = probe("a2a", "/.well-known/agent.json", routes)
        self.assertEqual(result["verdict"], "WARN")
        self.assertIn("legacy_agent_json_served", codes(result))

    def test_storefront_pass(self):
        auth = b"# Auth\n\nUse the free GET.\n"
        billing = b"# Billing\n\nPlans are listed here.\n"
        llms = b"# Store\n\n- [Auth](auth.md)\n"
        routes = {
            "/auth.md": (200, [("Content-Type", "text/markdown")], auth),
            "/AUTH.md": (200, [("Content-Type", "text/markdown")], auth),
            "/billing.md": (200, [("Content-Type", "text/markdown")], billing),
            "/BILLING.md": (200, [("Content-Type", "text/markdown")], billing),
            "/llms.txt": (200, [("Content-Type", "text/plain")], llms),
        }
        result, seen, _base = probe("storefront", "/", routes)
        self.assertEqual(result["verdict"], "PASS", codes(result))
        self.assertEqual(len(seen), 5)
        docs = {item["path"]: item["status"] for item in result["documents"]}
        self.assertEqual(docs["/AUTH.md"], 200)
        self.assertEqual(docs["/llms.txt"], 200)

    def test_storefront_case_mismatch(self):
        auth = b"# Auth\n\nLower case only.\n"
        billing = b"# Billing\n\nPlans.\n"
        llms = b"# Store\n\nHello.\n"
        routes = {
            "/auth.md": (200, [("Content-Type", "text/markdown")], auth),
            "/billing.md": (200, [("Content-Type", "text/markdown")], billing),
            "/BILLING.md": (200, [("Content-Type", "text/markdown")], billing),
            "/llms.txt": (200, [("Content-Type", "text/plain")], llms),
        }
        result, _seen, _base = probe("storefront", "/", routes)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("auth_case_mismatch", codes(result))

    def test_storefront_partial_warn(self):
        billing = b"# Billing\n\nPlans.\n"
        llms = b"# Store\n\nHello.\n"
        routes = {
            "/billing.md": (200, [("Content-Type", "text/markdown")], billing),
            "/BILLING.md": (200, [("Content-Type", "text/markdown")], billing),
            "/llms.txt": (200, [("Content-Type", "text/plain")], llms),
        }
        result, _seen, _base = probe("storefront", "/", routes)
        self.assertEqual(result["verdict"], "WARN")
        self.assertIn("auth_absent", codes(result))

    def test_storefront_all_missing(self):
        result, _seen, _base = probe("storefront", "/", {})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("llms_txt_broken", codes(result))
        self.assertIn("auth_absent", codes(result))

    def test_storefront_html_is_fail(self):
        html = b"<!doctype html><html></html>"
        billing = b"# Billing\n\nPlans.\n"
        llms = b"# Store\n\nHello.\n"
        routes = {
            "/auth.md": (200, [("Content-Type", "text/html")], html),
            "/AUTH.md": (200, [("Content-Type", "text/html")], html),
            "/billing.md": (200, [("Content-Type", "text/markdown")], billing),
            "/BILLING.md": (200, [("Content-Type", "text/markdown")], billing),
            "/llms.txt": (200, [("Content-Type", "text/plain")], llms),
        }
        result, _seen, _base = probe("storefront", "/", routes)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("auth_html", codes(result))

    def test_blocks_non_public_address(self):
        wire = run_index.fetch_once("GET", "https://10.255.255.1/x", 2, 1000, False, False)
        self.assertIn("non-public", wire["error"])
        self.assertIsNone(wire["status"])

    def test_loopback_requires_flag(self):
        wire = run_index.fetch_once("GET", "http://127.0.0.1:9/x", 2, 1000, False, False)
        self.assertIsNotNone(wire["error"])
        self.assertIsNone(wire["status"])

    def test_head_does_not_require_body(self):
        body = b"abcdef"
        routes = {"/x": (200, [("Content-Type", "text/plain")], body)}
        server = Server(routes)
        try:
            wire = run_index.fetch_once("HEAD", server.base + "/x", 2, 1000, True, True)
        finally:
            server.close()
        self.assertEqual(wire["status"], 200)
        self.assertEqual(wire["body"], b"")

    def test_timeout_records_failure(self):
        def slow(handler):
            import time

            time.sleep(1.2)
            try:
                handler.finish_response(200, [("Content-Type", "text/plain")], b"late")
            except (BrokenPipeError, ConnectionResetError):
                return

        server = Server({"/slow": slow})
        try:
            opt = options()
            opt.timeout = 0.3
            target = {"id": "slow", "protocol": "x402", "url": server.base + "/slow", "source": "test", "source_detail": "slow"}
            result = run_index.probe_target(target, opt, run_index.HostPacer(0))
        finally:
            server.close()
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("probe_failed", codes(result))
        self.assertIn("timed out", result["error"] or "")

    def test_duplicate_targets_collapse(self):
        document = {
            "targets": [
                {"protocol": "x402", "url": "https://example.com/a"},
                {"protocol": "x402", "url": "https://example.com/a"},
                {"protocol": "mcp", "url": "https://example.com/a"},
            ]
        }
        rows, dropped = run_index.load_targets(document)
        self.assertEqual(dropped, 1)
        self.assertEqual(len(rows), 2)

    def test_value_over_8190_fails(self):
        value = payment_value(1, 8191)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        result, _seen, _base = probe("x402", "/paid", routes)
        self.assertEqual(result["payment_required_value_bytes"], 8191)
        self.assertGreater(result["payment_required_reconstructed_line_bytes"], 8190)
        self.assertIn("payment_required_value_over_limit", codes(result))
        self.assertEqual(result["verdict"], "FAIL")

    def test_deployment_disabled_is_filtered(self):
        value = payment_value(1, 40)
        headers = x402_headers(value) + [("X-Vercel-Error", "DEPLOYMENT_DISABLED")]
        routes = {"/paid": (402, headers, b"{}")}
        server = Server(routes)
        try:
            opt = options()
            target = {
                "id": "dead",
                "protocol": "x402",
                "url": server.base + "/paid",
                "source": "test",
                "source_detail": "dead",
            }
            results, _started = run_index.run_targets([target], opt)
        finally:
            server.close()
        self.assertEqual(results, [])
        self.assertEqual(len(opt.filtered_dead_hosts), 1)
        self.assertIn("DEPLOYMENT_DISABLED", opt.filtered_dead_hosts[0]["dead_host"])

    def test_parked_domain_reason(self):
        body = b"<!doctype html><title>This domain is parked</title>"
        self.assertEqual(run_index.dead_host_reason({}, body), "parked domain")
        self.assertIsNone(run_index.dead_host_reason({}, b'{"resource":{"tags":[]}}'))

    def test_sibling_card_added_for_flagged_host(self):
        body = json.dumps(CARD).encode("utf-8")
        value = payment_value(1, 40)
        routes = {
            "/paid": (402, x402_headers(value), b"{}"),
            "/.well-known/agent-card.json": (200, [("Content-Type", "application/json")], body),
        }
        server = Server(routes)
        try:
            opt = options()
            target = {
                "id": "paid",
                "protocol": "x402",
                "url": server.base + "/paid",
                "source": "test",
                "source_detail": "sibling",
                "check_sibling_card": True,
            }
            results, _started = run_index.run_targets([target], opt)
        finally:
            server.close()
        self.assertEqual(len(results), 2)
        self.assertEqual({row["protocol"] for row in results}, {"x402", "a2a"})
        self.assertEqual(opt.sibling_summary["live_cards"], 1)
        card = [row for row in results if row["protocol"] == "a2a"][0]
        self.assertEqual(card["verdict"], "PASS", codes(card))

    def test_fix_score_section(self):
        report = {
            "artifact": "2026-12-03",
            "contact": "contact@neomorphic.io",
            "counts": {"targets": 1, "PASS": 0, "WARN": 0, "FAIL": 1},
            "baseline": {
                "artifact": "2026-12-02",
                "counts": {
                    "targets": 140,
                    "PASS": 22,
                    "WARN": 60,
                    "FAIL": 58,
                    "by_protocol": {
                        protocol: {
                            "targets": 1,
                            "PASS": 0,
                            "WARN": 0,
                            "FAIL": 1,
                            "pass_percent": 0.0,
                            "warn_percent": 0.0,
                            "fail_percent": 100.0,
                        }
                        for protocol in run_index.PROTOCOLS
                    },
                },
                "removed_urls": ["https://ai-akari.ai/mcp"],
                "added_targets": 2,
            },
            "results": [
                {
                    "protocol": "x402",
                    "verdict": "FAIL",
                    "url": "https://example.com/paid",
                    "registry_name": None,
                }
            ],
            "units_catalog": {"url": run_index.UNITS_URL, "records": 280},
        }
        text = "\n".join(run_index.fix_score_lines(report) + run_index.comparison_lines(report))
        self.assertIn("Fix Your Score in 1 PR", text)
        self.assertIn("actions/acp-feed-lint/acp_feed_lint.py", text)
        self.assertIn("actions/mcp-wire-check/mcp_wire_check.py", text)
        self.assertIn("actions/x402-bazaar-check/x402_bazaar_check.py", text)
        self.assertIn("280-record", text)
        self.assertIn("Before vs After", text)
        self.assertIn("22", text)
        self.assertIn("60", text)
        self.assertIn("58", text)
        self.assertNotIn(chr(0x2014), text)
        self.assertNotIn(chr(0x2013), text)
        self.assertNotIn("abuse" + "@", text)

    def test_units_attached_from_catalog(self):
        value = payment_value(1, 8171)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        units = [
            {
                "id": "ku_test_header",
                "extensions": {
                    "neomorphic:title": "PAYMENT-REQUIRED header too large",
                    "neomorphic:signature": {"code": "payment-required-header-too-large"},
                },
            }
        ]
        result, _seen, _base = probe("x402", "/paid", routes, units=units)
        matched = [item for item in result["findings"] if item["code"] == "payment_required_line_over_limit"]
        self.assertEqual(matched[0]["unit_id"], "ku_test_header")

    def test_markdown_rates_and_badges(self):
        report = {
            "artifact": "2026-12-02",
            "title": "Live Public Agent Protocol Conformance Index",
            "contact": "contact@neomorphic.io",
            "probe": {
                "started_at": "2026-12-03T00:00:00Z",
                "finished_at": "2026-12-03T00:01:00Z",
                "user_agent": run_index.USER_AGENT,
                "qa_header": "X-Pilot-QA: 1",
                "line_pass_max_bytes": 6500,
                "line_warn_max_bytes": 8190,
            },
            "units_catalog": {"url": run_index.UNITS_URL, "records": 1, "sha256": "abc"},
            "counts": {
                "targets": 2,
                "PASS": 1,
                "WARN": 0,
                "FAIL": 1,
                "by_protocol": {
                    "x402": {"targets": 2, "PASS": 1, "WARN": 0, "FAIL": 1, "pass_percent": 50.0, "warn_percent": 0.0, "fail_percent": 50.0},
                    "mcp": {"targets": 0, "PASS": 0, "WARN": 0, "FAIL": 0, "pass_percent": 0.0, "warn_percent": 0.0, "fail_percent": 0.0},
                    "a2a": {"targets": 0, "PASS": 0, "WARN": 0, "FAIL": 0, "pass_percent": 0.0, "warn_percent": 0.0, "fail_percent": 0.0},
                    "storefront": {"targets": 0, "PASS": 0, "WARN": 0, "FAIL": 0, "pass_percent": 0.0, "warn_percent": 0.0, "fail_percent": 0.0},
                },
            },
            "failure_modes": [
                {
                    "code": "http_status",
                    "count": 1,
                    "unit_id": None,
                    "related_unit": None,
                    "example_url": "https://example.com/paid",
                    "example_protocol": "x402",
                    "example_registry_name": None,
                    "fix_command": "python3 actions/x402-wire-watch/x402_wire_watch.py --urls 'https://example.com/paid' --json",
                }
            ],
            "results": [
                {
                    "protocol": "x402",
                    "verdict": "PASS",
                    "status": 402,
                    "url": "https://example.com/ok",
                    "payment_required_line_bytes": 40,
                    "tags_count": 1,
                    "documents": None,
                    "envelope": None,
                    "registry_is_latest": None,
                    "header_block_bytes": 100,
                },
                {
                    "protocol": "x402",
                    "verdict": "FAIL",
                    "status": 200,
                    "url": "https://example.com/paid",
                    "payment_required_line_bytes": None,
                    "tags_count": None,
                    "documents": None,
                    "envelope": None,
                    "registry_is_latest": None,
                    "header_block_bytes": 80,
                },
            ],
        }
        text = run_index.render_markdown(report)
        self.assertIn("PASS 1 (50.0%)", text)
        self.assertIn("FAIL 1 (50.0%)", text)
        self.assertIn("no catalog unit", text)
        self.assertIn("x402-doctor.py", text)
        self.assertNotIn(chr(0x2014), text)
        self.assertNotIn(chr(0x2013), text)
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            written = run_index.write_badges(report, tmp)
            index = json.loads(Path(tmp, "index.json").read_text(encoding="utf-8"))
            self.assertEqual(index["schemaVersion"], 1)
            self.assertEqual(index["color"], "red")
            self.assertIn("pass", index["message"])
            self.assertEqual(len(written), 1)

    def test_cli_writes_outputs(self):
        value = payment_value(1, 60)
        routes = {"/paid": (402, x402_headers(value), b"{}")}
        server = Server(routes)
        try:
            import tempfile

            with tempfile.TemporaryDirectory() as tmp:
                target_path = Path(tmp, "targets.json")
                target_path.write_text(
                    json.dumps(
                        {
                            "targets": [
                                {
                                    "id": "x402-001",
                                    "protocol": "x402",
                                    "url": server.base + "/paid",
                                    "source": "test",
                                    "source_detail": "mock",
                                }
                            ]
                        }
                    ),
                    encoding="utf-8",
                )
                code = run_index.main(
                    [
                        "--targets",
                        str(target_path),
                        "--json-out",
                        str(Path(tmp, "out.json")),
                        "--markdown-out",
                        str(Path(tmp, "OUT.md")),
                        "--badges-dir",
                        str(Path(tmp, "badges")),
                        "--no-units",
                        "--allow-loopback",
                        "--allow-http",
                        "--host-interval",
                        "0",
                        "--timeout",
                        "2",
                        "--concurrency",
                        "1",
                    ]
                )
                self.assertEqual(code, 0)
                payload = json.loads(Path(tmp, "out.json").read_text(encoding="utf-8"))
                self.assertEqual(payload["results"][0]["verdict"], "PASS")
                self.assertTrue(Path(tmp, "badges", "index.json").is_file())
        finally:
            server.close()

    def test_concurrent_results(self):
        routes = {
            "/a": (200, [("Content-Type", "text/plain")], b"a"),
            "/b": (200, [("Content-Type", "text/plain")], b"b"),
            "/c": (200, [("Content-Type", "text/plain")], b"c"),
            "/d": (200, [("Content-Type", "text/plain")], b"d"),
        }
        server = Server(routes)
        try:
            opt = options()
            targets = [
                {"id": name, "protocol": "x402", "url": server.base + "/" + name, "source": "test", "source_detail": "mock"}
                for name in ("a", "b", "c", "d")
            ]
            results, _started = run_index.run_targets(targets, opt)
        finally:
            server.close()
        self.assertEqual(len(results), 4)
        self.assertEqual({row["status"] for row in results}, {200})

    def test_targets_file_contract(self):
        document = json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))
        rows, dropped = run_index.load_targets(document)
        self.assertEqual(dropped, 0)
        self.assertGreaterEqual(len(rows), 245)
        self.assertLessEqual(len(rows), 260)
        self.assertEqual(document["counts"]["total"], len(rows))
        counts = {protocol: 0 for protocol in run_index.PROTOCOLS}
        seen = set()
        for row in rows:
            self.assertTrue(row["url"].startswith("https://"), row["url"])
            self.assertTrue(row.get("source"))
            self.assertNotIn(row["url"], seen)
            seen.add(row["url"])
            counts[row["protocol"]] += 1
            self.assertNotIn("example.com", row["url"])
        for protocol, count in counts.items():
            self.assertGreaterEqual(count, 8, protocol)
        urls = {row["url"] for row in rows}
        self.assertIn("https://x402.klimalabs.com/api/catalog", urls)
        self.assertIn("https://compare.ac/api/mcp", urls)
        self.assertTrue(any(url.endswith("/agent-card.json") or url.endswith("/agent.json") for url in urls))
        self.assertIn("https://getlago.com", urls)
        self.assertIn("https://api.geoprimitives.dev/v1/marine/depth", urls)
        self.assertIn("https://4ai.ai/mcp", urls)
        self.assertIn("https://aplaceforagents.com/.well-known/agent-card.json", urls)
        self.assertIn("https://aptu.dev/auth.md", urls)
        for protocol in run_index.PROTOCOLS:
            self.assertEqual(document["counts"][protocol], counts[protocol])

    def test_saved_runs_and_progression_table(self):
        first = run_index.load_saved_run("2026-12-02")
        second = run_index.load_saved_run("2026-12-03")
        self.assertEqual(first["counts"]["targets"], 140)
        self.assertEqual(second["counts"]["targets"], 186)
        third = run_index.load_saved_run("2026-12-03-v3")
        self.assertEqual(third["counts"]["targets"], 254)
        self.assertEqual(third["counts"]["http_status_observed"], 253)
        report = {
            "artifact": "2026-12-03-v3",
            "contact": "contact@neomorphic.io",
            "counts": {
                "targets": 253,
                "PASS": 1,
                "WARN": 1,
                "FAIL": 1,
                "pass_percent": 0.4,
                "warn_percent": 0.4,
                "fail_percent": 0.4,
                "by_protocol": {
                    protocol: {
                        "targets": 1,
                        "PASS": 0,
                        "WARN": 0,
                        "FAIL": 1,
                        "pass_percent": 0.0,
                        "warn_percent": 0.0,
                        "fail_percent": 100.0,
                    }
                    for protocol in run_index.PROTOCOLS
                },
                "bazaar_header_ready": {"http_402": 4, "ready": 1, "not_ready": 3, "percent": 25.0},
            },
            "probe": {
                "started_at": "2026-12-03T06:00:00Z",
                "finished_at": "2026-12-03T06:01:00Z",
                "user_agent": run_index.USER_AGENT,
                "qa_header": "X-Pilot-QA: 1",
                "line_pass_max_bytes": 6500,
                "line_warn_max_bytes": 8190,
                "research_method": run_index.RESEARCH_METHOD,
                "tag_cap": 5,
            },
            "units_catalog": {"url": run_index.UNITS_URL, "records": 280, "sha256": "abc"},
            "progression": [
                {"artifact": first["artifact"], "counts": first["counts"]},
                {"artifact": second["artifact"], "counts": second["counts"]},
            ],
            "baseline": {
                "artifact": second["artifact"],
                "counts": second["counts"],
                "removed_urls": [],
                "added_targets": 67,
            },
            "results": [
                {
                    "protocol": "x402",
                    "verdict": "FAIL",
                    "status": 402,
                    "url": "https://example.com/paid",
                    "bazaar_header_ready": False,
                    "payment_required_line_bytes": 40,
                    "payment_required_value_bytes": 20,
                    "payment_required_reconstructed_line_bytes": 40,
                    "header_block_bytes": 80,
                    "tags_count": 1,
                }
            ],
            "failure_modes": [],
        }
        text = run_index.render_markdown(report)
        self.assertIn("## Progression", text)
        self.assertIn("2026-12-02", text)
        self.assertIn("2026-12-03", text)
        self.assertIn("2026-12-03-v3", text)
        self.assertIn("| 2026-12-02 | 140 |", text)
        self.assertIn("| 2026-12-03 | 186 |", text)
        self.assertIn("bazaar_header_ready", text)
        self.assertIn("1 (25.0%)", text)
        self.assertIn("x402-bazaar-check", text)
        self.assertIn("x-twitter-agentic-research v1.4", text)
        self.assertIn("| no |", text)
        self.assertNotIn(chr(0x2014), text)
        self.assertNotIn(chr(0x2013), text)
        self.assertNotIn("abuse" + "@", text)

    def test_public_copy_characters(self):
        banned_mail = "abuse" + "@"
        em = chr(0x2014)
        en = chr(0x2013)
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".py", ".md", ".json"} and path.name != "LICENSE":
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotIn(em, text, str(path))
            self.assertNotIn(en, text, str(path))
            self.assertNotIn(banned_mail, text, str(path))


if __name__ == "__main__":
    unittest.main()
