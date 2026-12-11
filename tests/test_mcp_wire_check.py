#!/usr/bin/env python3
"""Local mock checks for the unpaid MCP wire checker."""

from __future__ import annotations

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
ACTION = ROOT / "actions" / "mcp-wire-check"


def load_checker():
    spec = importlib.util.spec_from_file_location("mcp_wire_check", ACTION / "mcp_wire_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MCP = load_checker()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length)
        body = json.loads(raw.decode()) if raw else {}
        self.server.calls.append(
            {
                "rpc": body.get("method"),
                "body": body,
                "headers": {key.lower(): value for key, value in self.headers.items()},
            }
        )
        status, headers, payload = self.server.script(body, self)
        data = payload.encode() if isinstance(payload, str) else payload
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def do_GET(self):
        self.server.calls.append({"rpc": "GET", "headers": {key.lower(): value for key, value in self.headers.items()}})
        status, headers, payload = self.server.get_script(self)
        data = payload.encode() if isinstance(payload, str) else payload
        self.send_response(status)
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def log_message(self, fmt, *args):
        return


def serve(script, get_script=None):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.calls = []
    httpd.script = script
    httpd.get_script = get_script or (lambda handler: (404, [("Content-Type", "text/plain")], "no"))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    httpd.base = f"http://127.0.0.1:{httpd.server_address[1]}/mcp"
    return httpd


def stop(httpd):
    httpd.shutdown()
    httpd.server_close()


def init_result(body, version="2025-06-18", session="sess-1"):
    payload = {
        "jsonrpc": "2.0",
        "id": body["id"],
        "result": {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fixture", "version": "1"},
        },
    }
    headers = [("Content-Type", "application/json")]
    if session is not None:
        headers.append(("Mcp-Session-Id", session))
    return 200, headers, json.dumps(payload)


def tools_result(body, tools, cursor=None):
    result = {"tools": tools}
    if cursor is not None:
        result["nextCursor"] = cursor
    payload = {"jsonrpc": "2.0", "id": body["id"], "result": result}
    return 200, [("Content-Type", "application/json")], json.dumps(payload)


def tool(name="echo"):
    return {"name": name, "inputSchema": {"type": "object", "properties": {}}}


class McpWireCheckTest(unittest.TestCase):
    def test_pass_echoes_session_and_protocol_header(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            if body.get("method") == "tools/list":
                return tools_result(body, [tool()])
            return 500, [("Content-Type", "text/plain")], "no"

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["errorCount"], 0)
        self.assertEqual(report["toolCount"], 1)
        self.assertEqual(report["negotiatedVersion"], "2025-06-18")
        self.assertFalse(report["toolsCallSent"])
        self.assertFalse(report["paid"])
        methods = [item["rpc"] for item in httpd.calls]
        self.assertEqual(methods, ["initialize", "notifications/initialized", "tools/list"])
        listed = httpd.calls[2]["headers"]
        self.assertEqual(listed.get("mcp-session-id"), "sess-1")
        self.assertEqual(listed.get("mcp-protocol-version"), "2025-06-18")
        self.assertNotIn("mcp-protocol-version", httpd.calls[0]["headers"])
        self.assertIn("application/json", httpd.calls[0]["headers"].get("accept", ""))
        self.assertIn("text/event-stream", httpd.calls[0]["headers"].get("accept", ""))
        self.assertEqual(httpd.calls[0]["headers"].get("content-type"), "application/json")

    def test_missing_input_schema_cites_remediation_urls(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [{"name": "bare"}])

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertFalse(report["ok"])
        finding = next(item for item in report["findings"] if item["code"] == "missing_input_schema")
        self.assertIn("https://neomorphic.io/commons/units.json", finding["remediation"])
        self.assertIn("https://neomorphic.io/lab/doctor/", finding["remediation"])
        self.assertIn("https://samedaydesk.com/start.md", finding["remediation"])
        self.assertIn("No commons unit id was matched", finding["remediation"])

    def test_pagination_completes_and_duplicate_cursor_stops(self):
        def good(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            cursor = (body.get("params") or {}).get("cursor")
            if cursor is None:
                return tools_result(body, [tool("one")], "page-2")
            return tools_result(body, [tool("two")])

        httpd = serve(good)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual([item["name"] for item in report["tools"]], ["one", "two"])
        self.assertEqual(report["pages"], 2)

        def loop(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            cursor = (body.get("params") or {}).get("cursor")
            if cursor is None:
                return tools_result(body, [tool("one")], "again")
            return tools_result(body, [tool("two")], "again")

        units = {
            "data": [
                {
                    "id": MCP.UNIT_DUPLICATE_CURSOR,
                    "insight": {"summary": "Cursor repeated.", "action": "Make every cursor unique."},
                }
            ]
        }
        loaded = {"ku_9761069253ac84e80730082f848c2f71": units["data"][0]}
        httpd = serve(loop)
        try:
            report = MCP.check_endpoint(httpd.base, units=loaded, timeout=3, max_pages=5)
        finally:
            stop(httpd)
        self.assertFalse(report["ok"])
        self.assertEqual([item["name"] for item in report["tools"]], ["one", "two"])
        finding = next(item for item in report["findings"] if item["code"] == "duplicate_cursor")
        self.assertEqual(finding["unit"]["summary"], "Cursor repeated.")
        self.assertTrue(any(item["code"] == "duplicate_cursor_stop" for item in report["recoveries"]))
        self.assertLessEqual(sum(1 for item in httpd.calls if item["rpc"] == "tools/list"), 2)

    def test_pagination_cap(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            cursor = (body.get("params") or {}).get("cursor") or "0"
            nxt = str(int(cursor) + 1)
            return tools_result(body, [tool("t" + cursor)], nxt)

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3, max_pages=2)
        finally:
            stop(httpd)
        self.assertFalse(report["ok"])
        self.assertTrue(any(item["code"] == "pagination_cap" for item in report["findings"]))
        self.assertEqual(report["toolCount"], 2)
        self.assertTrue(any(item["code"] == "pagination_cap_stop" for item in report["recoveries"]))

    def test_malformed_json_and_bad_error_codes(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return 200, [("Content-Type", "application/json")], "{not-json"
            return 500, [("Content-Type", "text/plain")], "no"

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "malformed_json" for item in report["findings"]))
        self.assertNotIn("tools/list", [item["rpc"] for item in httpd.calls])

        def bad_code(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            payload = {"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32604, "message": "reserved"}}
            return 200, [("Content-Type", "application/json")], json.dumps(payload)

        httpd = serve(bad_code)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "invalid_jsonrpc_error_code" for item in report["findings"]))
        self.assertIsNone(MCP.jsonrpc_code_problem(-32022))
        self.assertIsNone(MCP.jsonrpc_code_problem(-32602))
        self.assertIsNone(MCP.jsonrpc_code_problem(1))
        self.assertIsNotNone(MCP.jsonrpc_code_problem(True))
        self.assertIsNotNone(MCP.jsonrpc_code_problem("1"))
        self.assertIsNotNone(MCP.jsonrpc_code_problem(-32604))

    def test_content_type_and_sse_recovery(self):
        def plain(body, handler):
            if body.get("method") == "initialize":
                payload = init_result(body, session=None)[2]
                return 200, [("Content-Type", "text/plain")], payload
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool()])

        httpd = serve(plain)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "content_type" for item in report["findings"]))
        self.assertEqual(report["negotiatedVersion"], "2025-06-18")
        self.assertEqual(report["toolCount"], 1)

        def sse(body, handler):
            if body.get("method") == "initialize":
                payload = json.loads(init_result(body, session="sse-1")[2])
                text = "event: message\ndata: " + json.dumps(payload) + "\n\n"
                return 200, [("Content-Type", "text/event-stream"), ("Mcp-Session-Id", "sse-1")], text
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool()])

        httpd = serve(sse)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(httpd.calls[2]["headers"].get("mcp-session-id"), "sse-1")

    def test_protocol_retry_and_modern_recovery(self):
        def retry(body, handler):
            if body.get("method") == "initialize":
                offered = body["params"]["protocolVersion"]
                if offered == "2025-06-18":
                    payload = {
                        "jsonrpc": "2.0",
                        "id": body["id"],
                        "error": {"code": -32602, "message": "Unsupported protocol version", "data": {"supported": ["2025-03-26"], "requested": offered}},
                    }
                    return 200, [("Content-Type", "application/json")], json.dumps(payload)
                return init_result(body, version="2025-03-26", session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool()])

        httpd = serve(retry)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["negotiatedVersion"], "2025-03-26")
        self.assertTrue(any(item["code"] == "protocol_version_retry" for item in report["recoveries"]))

        def modern(body, handler):
            if body.get("method") == "initialize":
                payload = {
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "error": {"code": -32022, "message": "Unsupported protocol version", "data": {"supported": ["2026-07-28"], "requested": "2025-06-18"}},
                }
                return 400, [("Content-Type", "application/json")], json.dumps(payload)
            meta = body["params"]["_meta"]
            if meta.get("io.modelcontextprotocol/protocolVersion") != "2026-07-28":
                return 400, [("Content-Type", "text/plain")], "meta"
            if handler.headers.get("Mcp-Method") != "tools/list":
                return 400, [("Content-Type", "text/plain")], "method header"
            return tools_result(body, [tool("modern")])

        httpd = serve(modern)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["era"], "modern")
        self.assertEqual(report["tools"][0]["name"], "modern")
        self.assertTrue(any(item["code"] == "modern_tools_list" for item in report["recoveries"]))
        self.assertNotIn("initialize", [item["rpc"] for item in httpd.calls[1:]])

    def test_modern_request_falls_back_to_initialize(self):
        def script(body, handler):
            if body.get("method") == "tools/list" and "_meta" in (body.get("params") or {}):
                return 404, [("Content-Type", "text/plain")], "missing"
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool("legacy")])

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, protocol_version="2026-07-28", units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["tools"][0]["name"], "legacy")
        self.assertTrue(any(item["code"] == "legacy_fallback" for item in report["recoveries"]))

    def test_session_404_reinitializes_once(self):
        state = {"n": 0}

        def script(body, handler):
            if body.get("method") == "initialize":
                state["n"] += 1
                return init_result(body, session=f"s{state['n']}")
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            session = handler.headers.get("Mcp-Session-Id")
            if session == "s1":
                payload = {"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32001, "message": "Session not found"}}
                return 404, [("Content-Type", "application/json")], json.dumps(payload)
            return tools_result(body, [tool("after")])

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["toolCount"], 1)
        self.assertTrue(any(item["code"] == "session_not_found" for item in report["findings"]))
        self.assertTrue(any(item["code"] == "session_reinitialize" for item in report["recoveries"]))
        self.assertEqual(sum(1 for item in httpd.calls if item["rpc"] == "initialize"), 2)

    def test_invalid_session_space_and_boolean_schema(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session="bad id")
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            schema = {"type": "object", "properties": {"free": True}}
            return tools_result(body, [{"name": "loose", "inputSchema": schema}])

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertTrue(any(item["code"] == "session_header" for item in report["findings"]))
        self.assertTrue(any(item["code"] == "boolean_schema" for item in report["findings"]))
        self.assertEqual(report["toolCount"], 1)
        self.assertNotIn("mcp-session-id", httpd.calls[-1]["headers"])

    def test_notification_rejection_still_lists_tools(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 400, [("Content-Type", "text/plain")], "no"
            return tools_result(body, [tool("kept")])

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
        finally:
            stop(httpd)
        self.assertFalse(report["ok"])
        self.assertEqual(report["tools"][0]["name"], "kept")
        self.assertTrue(any(item["code"] == "notification_rejected" for item in report["findings"]))
        self.assertTrue(any(item["code"] == "continue_after_notification" for item in report["recoveries"]))

    def test_empty_cursor_and_cli_outputs(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool()], "")

        httpd = serve(script)
        try:
            report = MCP.check_endpoint(httpd.base, units={}, timeout=3)
            self.assertTrue(any(item["code"] == "bad_cursor" for item in report["findings"]))
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = MCP.main(["--url", httpd.base, "--json", "--annotations", "--no-units", "--timeout", "3"])
        finally:
            stop(httpd)
        self.assertEqual(code, 1)
        payload = json.loads(stdout.getvalue())
        self.assertIn("bad_cursor", {item["code"] for item in payload["findings"]})
        self.assertIn("::error", stderr.getvalue())
        help_out = io.StringIO()
        with redirect_stdout(help_out):
            help_code = MCP.main(["--help"])
        self.assertEqual(help_code, 0)
        self.assertIn("contact@neomorphic.io", help_out.getvalue())
        with redirect_stderr(io.StringIO()):
            refused = MCP.main(["--url", "http://example.com/mcp", "--no-units"])
        self.assertEqual(refused, 2)

    def test_units_file_cli_and_recovery(self):
        def script(body, handler):
            if body["method"] == "initialize":
                return init_result(body, session=None)
            if body["method"] == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool()])

        httpd = serve(script)
        self.addCleanup(stop, httpd)
        with TemporaryDirectory() as workspace:
            units = Path(workspace) / "units.json"
            args = ["--url", httpd.base, "--json", "--units-file", str(units), "--timeout", "3"]
            for count in (3, 6):
                units.write_text("{", encoding="utf-8")
                with redirect_stdout(io.StringIO()) as invalid_out, redirect_stderr(io.StringIO()) as invalid_err:
                    self.assertEqual(MCP.main(args), 2)
                self.assertEqual(invalid_out.getvalue(), "")
                self.assertIn("units file:", invalid_err.getvalue())
                self.assertEqual(len(httpd.calls), count - 3)

                units.write_text('{"data":[]}', encoding="utf-8")
                with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
                    self.assertEqual(MCP.main(args), 0)
                result = json.loads(output.getvalue())
                self.assertTrue(result["ok"])
                self.assertEqual(result["toolCount"], 1)
                self.assertFalse(result["toolsCallSent"])
                self.assertFalse(result["paid"])
                self.assertEqual(errors.getvalue(), "")
                self.assertEqual([row["rpc"] for row in httpd.calls[count - 3:count]],
                                 ["initialize", "notifications/initialized", "tools/list"])

    def test_strict_warning_and_public_copy(self):
        def script(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 200, [], ""
            return tools_result(body, [tool()])

        httpd = serve(script)
        try:
            stdout = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(io.StringIO()):
                code = MCP.main(["--url", httpd.base, "--strict", "--no-units", "--timeout", "3"])
        finally:
            stop(httpd)
        self.assertEqual(code, 1)
        text = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", text)
        self.assertIn("mcp_wire_check.py", text)
        self.assertTrue((ACTION / "mcp_wire_check.py").stat().st_mode & 0o111)
        for path in list(ACTION.rglob("*")) + list((ROOT / "skills" / "mcp-wire-check").rglob("*")):
            if not path.is_file() or path.suffix not in {".py", ".md", ".yml", ""} or "__pycache__" in path.parts:
                continue
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", raw, path)
            self.assertNotIn("\u2013", raw, path)
            self.assertNotIn("abuse@", raw.lower(), path)
            self.assertNotIn("Neomorphic" + " LLC", raw, path)

    def test_action_contains_the_standalone_commons_helper(self):
        loaded = Path(MCP.load_commons_candidate().__file__).resolve()
        self.assertEqual(loaded, (ACTION / "commons_candidate.py").resolve())
        self.assertEqual(loaded.read_bytes(), (ROOT / "tools" / "commons_candidate.py").read_bytes())

    def test_report_to_commons_is_opt_in(self):
        def failing(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [{"name": "bare"}])

        def passing(body, handler):
            if body.get("method") == "initialize":
                return init_result(body, session=None)
            if body.get("method") == "notifications/initialized":
                return 202, [], ""
            return tools_result(body, [tool()])

        httpd = serve(failing)
        good = None
        try:
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                code = MCP.main([
                    "--url", httpd.base, "--no-units", "--json", "--timeout", "3", "--report-to-commons",
                ])
            report = json.loads(out.getvalue())
            self.assertEqual(code, 1)
            envelope = report["commonsCandidates"]
            self.assertIs(envelope["publish"], False)
            self.assertIs(envelope["network_write"], False)
            self.assertEqual(MCP.load_commons_candidate().validate_envelope(envelope), [])
            codes = {unit["extensions"]["neomorphic:signature"]["code"] for unit in envelope["units"]}
            self.assertIn("missing_input_schema", codes)
            self.assertEqual(envelope["units"][0]["extensions"]["neomorphic:escalation"], "mcp-a2a")
            quiet = io.StringIO()
            with redirect_stdout(quiet), redirect_stderr(io.StringIO()):
                MCP.main(["--url", httpd.base, "--no-units", "--json", "--timeout", "3"])
            self.assertNotIn("commonsCandidates", json.loads(quiet.getvalue()))

            good = serve(passing)
            passed = io.StringIO()
            with redirect_stdout(passed), redirect_stderr(io.StringIO()):
                pass_code = MCP.main([
                    "--url", good.base, "--no-units", "--json", "--timeout", "3", "--report-to-commons",
                ])
            self.assertEqual(pass_code, 0)
            self.assertEqual(json.loads(passed.getvalue())["commonsCandidates"]["units"], [])
        finally:
            stop(httpd)
            if good is not None:
                stop(good)


if __name__ == "__main__":
    unittest.main()
