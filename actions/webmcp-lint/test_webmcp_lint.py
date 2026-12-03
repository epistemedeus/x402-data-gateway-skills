#!/usr/bin/env python3
"""Unit tests for the unpaid WebMCP linter."""

from __future__ import annotations

import importlib.util
import io
import json
import os
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

ACTION = Path(__file__).resolve().parent
ROOT = ACTION.parents[1]
SKILL = ROOT / "skills" / "webmcp-lint" / "SKILL.md"
RESEARCH = ROOT / "research" / "erc8004-webmcp-v1"
FOREIGN_BRANDING = {("compass", "purple"), ("shield", "blue"), ("search", "blue"), ("list", "blue"), ("activity", "blue"), ("watch", "blue")}
ICONS = {
    "activity", "alert-circle", "archive", "award", "bell", "book", "bookmark", "box",
    "briefcase", "calendar", "check", "check-circle", "clipboard", "clock", "cloud", "code",
    "compass", "cpu", "database", "download", "eye", "file", "file-text", "filter", "flag",
    "folder", "git-branch", "git-commit", "git-merge", "git-pull-request", "globe", "hash",
    "heart", "home", "info", "layers", "link", "list", "lock", "mail", "map", "package",
    "search", "server", "settings", "shield", "star", "tag", "terminal", "tool", "upload",
    "user", "users", "watch", "zap",
}
COLORS = {"white", "yellow", "blue", "green", "orange", "red", "purple", "gray-dark"}


def load_checker():
    spec = importlib.util.spec_from_file_location("webmcp_lint", ACTION / "webmcp_lint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W = load_checker()


COMPLIANT = """\
const controller = new AbortController();
await document.modelContext.registerTool({
  name: "lookup_offer",
  description: "Read one public offer. This tool does not pay or submit.",
  inputSchema: {
    type: "object",
    properties: { query: { type: "string" } },
    required: ["query"]
  },
  annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false },
  execute: async (input, { signal }) => ({ query: input.query, aborted: signal.aborted })
}, { signal: controller.signal });
window.addEventListener("pagehide", () => controller.abort());
"""


def codes(report):
    return [item["code"] for item in report["findings"]]


def lint_source(name, text, mode="auto"):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        report = W.lint_files([str(path)], mode)
        W.finalize(report, False)
        return report


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.server.calls.append({"method": "GET", "path": self.path, "headers": dict(self.headers)})
        status, body, content_type = self.server.routes(self.path)
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length:
            self.rfile.read(length)
        self.server.posts.append(self.path)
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


def header_map(headers):
    return {key.lower(): value for key, value in headers.items()}


class WebmcpLintTest(unittest.TestCase):
    def test_starter_is_15_lines_and_clean(self):
        self.assertEqual(len(W.STARTER_LINES), 15)
        self.assertEqual(W.STARTER_SNIPPET.count("\n") + 1, 15)
        for token in (
            "document.modelContext.registerTool",
            "inputSchema",
            "readOnlyHint",
            "consequentialHint",
            "untrustedContentHint",
            "signal",
        ):
            self.assertIn(token, W.STARTER_SNIPPET)
        report = lint_source("starter.js", W.STARTER_SNIPPET)
        self.assertEqual(report["findings"], [])
        report = lint_source("migration.js", W.MIGRATION_SNIPPET)
        self.assertEqual(report["findings"], [])

    def test_compliant_call_passes(self):
        report = lint_source("page.js", COMPLIANT)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["errorCount"], 0)
        self.assertEqual(report["targets"][0]["executableRegisterCalls"], 1)
        label, legacy_also = W.classify_target(report["targets"][0])
        self.assertEqual(label, "document.modelContext")
        self.assertFalse(legacy_also)

    def test_missing_input_schema_is_an_error(self):
        source = COMPLIANT.replace("  inputSchema: {\n    type: \"object\",\n    properties: { query: { type: \"string\" } },\n    required: [\"query\"]\n  },\n", "")
        report = lint_source("page.js", source)
        self.assertIn("webmcp.missing_input_schema", codes(report))
        self.assertGreater(report["errorCount"], 0)

    def test_missing_hints_are_separate_errors(self):
        source = COMPLIANT.replace(
            "annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false }",
            "annotations: { consequentialHint: false }",
        )
        report = lint_source("page.js", source)
        self.assertIn("webmcp.missing_read_only_hint", codes(report))
        self.assertNotIn("webmcp.missing_consequential_hint", codes(report))
        source = COMPLIANT.replace(
            "annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false }",
            "annotations: { readOnlyHint: true }",
        )
        report = lint_source("page.js", source)
        self.assertIn("webmcp.missing_consequential_hint", codes(report))
        self.assertNotIn("webmcp.missing_read_only_hint", codes(report))

    def test_hint_must_be_boolean_literal(self):
        source = COMPLIANT.replace("readOnlyHint: true", "readOnlyHint: flag")
        report = lint_source("page.js", source)
        self.assertIn("webmcp.hint_not_boolean", codes(report))

    def test_execute_signal_does_not_replace_registration_signal(self):
        source = COMPLIANT.replace(", { signal: controller.signal }", "")
        report = lint_source("page.js", source)
        self.assertIn("webmcp.missing_abort_signal", codes(report))
        self.assertNotIn("webmcp.missing_input_schema", codes(report))

    def test_shorthand_signal_and_optional_chaining_pass(self):
        source = """\
document?.modelContext?.registerTool({
  name: "lookup_offer",
  description: "Read one public offer.",
  inputSchema: { type: "object" },
  annotations: { readOnlyHint: true, consequentialHint: true, untrustedContentHint: false },
  execute: async () => ({ ok: true })
}, { signal });
"""
        report = lint_source("page.js", source)
        self.assertEqual(report["findings"], [], report["findings"])

    def test_comment_and_string_are_not_calls(self):
        source = """\
// navigator.modelContext.registerTool({})
const note = "navigator.modelContext";
const other = "document.modelContext.registerTool";
const value = 1;
"""
        report = lint_source("page.js", source)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["targets"][0]["executableLegacyHits"], 0)
        self.assertEqual(report["targets"][0]["executableDocumentHits"], 0)
        label, _legacy = W.classify_target(report["targets"][0])
        self.assertEqual(label, "absent")

    def test_comment_inside_object_does_not_warn(self):
        source = """\
const controller = new AbortController();
document.modelContext.registerTool({
  // navigator.modelContext is not a call here
  name: "lookup_offer",
  description: "Read one public offer.",
  inputSchema: { type: "object" },
  annotations: { readOnlyHint: false, consequentialHint: true, untrustedContentHint: false },
  execute: async () => ({ ok: true })
}, { signal: controller.signal });
window.addEventListener("pagehide", () => controller.abort());
"""
        report = lint_source("page.js", source)
        self.assertEqual(report["findings"], [], report["findings"])

    def test_legacy_navigator_is_removed(self):
        source = "navigator.modelContext.registerTool({});\n"
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.legacy_navigator"])
        self.assertEqual(report["findings"][0]["severity"], "error")
        self.assertEqual(report["findings"][0]["deprecatedIn"], "Chrome 150")
        self.assertEqual(report["findings"][0]["removedIn"], "Chrome 152.0.7943.0")
        self.assertIn("152.0.7943.0", report["findings"][0]["message"])
        self.assertIn("Chrome 150", report["findings"][0]["message"])
        self.assertEqual(report["findings"][0]["migration"], W.MIGRATION_SNIPPET)
        self.assertEqual(report["findings"][0]["updates"], W.CHROME_UPDATES)
        self.assertNotIn("starter", report["findings"][0])
        label, legacy_also = W.classify_target(report["targets"][0])
        self.assertEqual(label, "navigator.modelContext")
        self.assertFalse(legacy_also)

    def test_legacy_plus_compliant_keeps_both_signals(self):
        source = "navigator.modelContext;\n" + COMPLIANT
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.legacy_navigator"])
        label, legacy_also = W.classify_target(report["targets"][0])
        self.assertEqual(label, "document.modelContext")
        self.assertTrue(legacy_also)

    def test_agentic_page_without_registration_includes_starter(self):
        source = """\
<!doctype html>
<html><body>
<p>Pay with x402.</p>
<pre>document.modelContext.registerTool({})</pre>
</body></html>
"""
        report = lint_source("page.html", source)
        self.assertEqual(codes(report), ["webmcp.missing_declaration"])
        finding = report["findings"][0]
        self.assertEqual(finding["severity"], "warning")
        self.assertEqual(finding["starter"], W.STARTER_SNIPPET)
        self.assertEqual(finding["starter"].count("\n") + 1, 15)
        self.assertEqual(finding["conformanceIndex"], "https://neomorphic.io/lab/conformance-index/")
        self.assertIn("https://neomorphic.io/lab/conformance-index/", finding["message"])
        target = report["targets"][0]
        self.assertEqual(target["executableRegisterCalls"], 0)
        self.assertGreaterEqual(target["markupDocumentMentions"], 1)
        self.assertTrue(target["agentic"])
        label, _legacy = W.classify_target(target)
        self.assertEqual(label, "absent")

    def test_no_agentic_suppresses_missing_declaration(self):
        source = 'const href = "https://example.com/llms.txt";\n'
        report = lint_source("page.js", source, mode="false")
        self.assertEqual(report["findings"], [])
        report = lint_source("page.js", source, mode="auto")
        self.assertEqual(codes(report), ["webmcp.missing_declaration"])

    def test_plain_file_is_not_flagged(self):
        report = lint_source("util.js", "export function add(a, b) { return a + b; }\n")
        self.assertEqual(report["findings"], [])
        self.assertFalse(report["targets"][0]["agentic"])

    def test_local_binding_and_typescript_annotation(self):
        source = """\
export const tool: Record<string, unknown> = {
  name: "lookup_offer",
  description: "Read one public offer.",
  inputSchema: { type: "object" },
  annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false },
  execute: async () => ({ ok: true })
};
const controller = new AbortController();
document.modelContext.registerTool(tool, { signal: controller.signal });
window.addEventListener("pagehide", () => controller.abort());
"""
        report = lint_source("tool.ts", source)
        self.assertEqual(report["findings"], [], report["findings"])

    def test_unresolved_tool_warns_without_inventing_schema_errors(self):
        source = "document.modelContext.registerTool(buildTool(), { signal });\n"
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.tool_unresolved"])
        self.assertEqual(report["findings"][0]["severity"], "warning")

    def test_invalid_name_and_empty_description(self):
        source = COMPLIANT.replace('name: "lookup_offer"', 'name: "bad name"').replace(
            'description: "Read one public offer. This tool does not pay or submit."',
            'description: ""',
        )
        report = lint_source("page.js", source)
        self.assertIn("webmcp.invalid_name", codes(report))
        self.assertIn("webmcp.empty_description", codes(report))

    def test_empty_input_schema_warns_for_missing_type(self):
        source = COMPLIANT.replace(
            """inputSchema: {
    type: "object",
    properties: { query: { type: "string" } },
    required: ["query"]
  }""",
            "inputSchema: {}",
        )
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.input_schema_type"])
        self.assertEqual(report["findings"][0]["severity"], "warning")

    def test_directory_scans_js_and_ts_only(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skip.txt").write_text(COMPLIANT.replace("lookup_offer", "bad name"), encoding="utf-8")
            (root / "app.tsx").write_text("document.modelContext.registerTool();\n", encoding="utf-8")
            report = W.lint_files([str(root)], "false")
            W.finalize(report, False)
        self.assertEqual(len(report["targets"]), 1)
        self.assertTrue(report["targets"][0]["path"].endswith("app.tsx"))
        self.assertIn("webmcp.missing_input_schema", codes(report))

    def test_inline_html_script_is_executable(self):
        source = "<!doctype html><html><body><p>x402</p><script>\n" + COMPLIANT + "</script></body></html>\n"
        report = lint_source("store.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        label, _legacy = W.classify_target(report["targets"][0])
        self.assertEqual(label, "document.modelContext")

    def test_live_get_fetches_same_origin_script_and_skips_analytics(self):
        html = """<!doctype html><html><body>
<p>x402 catalog</p>
<script src="https://www.googletagmanager.com/gtm.js"></script>
<script src="/app.js"></script>
</body></html>
"""

        def routes(path):
            if path == "/app.js":
                return 200, COMPLIANT, "text/javascript"
            return 200, html, "text/html"

        httpd = serve(routes)
        try:
            report = W.lint_url(httpd.base + "/", timeout=5, agentic_mode="auto")
            W.finalize(report, False)
        finally:
            stop(httpd)
        self.assertEqual(report["findings"], [], report["findings"])
        self.assertEqual(httpd.posts, [])
        paths = [item["path"] for item in httpd.calls]
        self.assertEqual(paths, ["/", "/app.js"])
        for call in httpd.calls:
            headers = header_map(call["headers"])
            self.assertEqual(call["method"], "GET")
            self.assertEqual(headers.get("x-pilot-qa"), "1")
            self.assertEqual(headers.get("user-agent"), W.USER_AGENT)
            self.assertIn("contact@neomorphic.io", headers.get("user-agent", ""))
            self.assertEqual(headers.get("accept-encoding"), "identity")
        self.assertEqual(len(report["targets"][0]["scripts"]), 1)
        label, _legacy = W.classify_target(report["targets"][0])
        self.assertEqual(label, "document.modelContext")

    def test_live_legacy_script_returns_exact_migration(self):
        html = "<!doctype html><html><body><p>mcp.json</p><script src=\"/legacy.js\"></script></body></html>"

        def routes(path):
            if path == "/legacy.js":
                return 200, "window.navigator.modelContext.registerTool({});\n", "text/javascript"
            return 200, html, "text/html"

        httpd = serve(routes)
        try:
            report = W.lint_url(httpd.base + "/store", timeout=5, agentic_mode="auto")
            W.finalize(report, False)
        finally:
            stop(httpd)
        self.assertEqual(codes(report), ["webmcp.legacy_navigator"])
        self.assertEqual(report["findings"][0]["migration"], W.MIGRATION_SNIPPET)
        self.assertNotIn("webmcp.missing_declaration", codes(report))
        label, _legacy = W.classify_target(report["targets"][0])
        self.assertEqual(label, "navigator.modelContext")

    def test_truncated_body_warns(self):
        html = "<!doctype html><html><body>" + ("x" * 200) + " x402</body></html>"

        def routes(path):
            return 200, html, "text/html"

        httpd = serve(routes)
        try:
            report = W.lint_url(httpd.base + "/", timeout=5, agentic_mode="false", max_bytes=40)
            W.finalize(report, False)
        finally:
            stop(httpd)
        self.assertIn("webmcp.truncated", codes(report))
        self.assertTrue(report["targets"][0]["truncated"])

    def test_public_http_and_userinfo_are_refused(self):
        with self.assertRaises(W.UsageError):
            W.guard_url("http://1.1.1.1/tool")
        with self.assertRaises(W.UsageError):
            W.guard_url("https://user:pass@example.com/tool")
        with redirect_stderr(io.StringIO()):
            code = W.main(["--url", "http://1.1.1.1/tool"])
        self.assertEqual(code, 2)

    def test_strict_and_from_env(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "schema.js"
            path.write_text(
                COMPLIANT.replace(
                    """inputSchema: {
    type: "object",
    properties: { query: { type: "string" } },
    required: ["query"]
  }""",
                    "inputSchema: {}",
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = W.main(["--path", str(path), "--json", "--no-agentic"])
            self.assertEqual(code, 0)
            report = json.loads(stdout.getvalue())
            self.assertTrue(report["ok"])
            self.assertEqual(report["warningCount"], 1)
            self.assertEqual(report["findings"][0]["code"], "webmcp.input_schema_type")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = W.main(["--path", str(path), "--json", "--strict", "--no-agentic"])
            self.assertEqual(code, 1)
            report = json.loads(stdout.getvalue())
            self.assertFalse(report["ok"])
            legacy = Path(tmp) / "legacy.js"
            legacy.write_text("navigator.modelContext;\n", encoding="utf-8")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = W.main(["--path", str(legacy), "--json", "--no-agentic"])
            self.assertEqual(code, 1)
            report = json.loads(stdout.getvalue())
            self.assertFalse(report["ok"])
            self.assertEqual(report["errorCount"], 1)
            output = Path(tmp) / "github.out"
            previous = {key: os.environ.get(key) for key in ("INPUT_PATHS", "INPUT_URL", "INPUT_STRICT", "INPUT_AGENTIC", "GITHUB_OUTPUT", "GITHUB_ACTIONS")}
            os.environ["INPUT_PATHS"] = str(path)
            os.environ["INPUT_URL"] = ""
            os.environ["INPUT_STRICT"] = "true"
            os.environ["INPUT_AGENTIC"] = "false"
            os.environ["GITHUB_OUTPUT"] = str(output)
            os.environ["GITHUB_ACTIONS"] = "true"
            try:
                stderr = io.StringIO()
                with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                    code = W.main(["--from-env", "--json"])
            finally:
                for key, value in previous.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
            self.assertEqual(code, 1)
            text = output.read_text(encoding="utf-8")
            self.assertIn("ok=false\n", text)
            self.assertIn("info_count=", text)
            self.assertIn("WEBMCP_LINT_JSON", text)
            self.assertIn("webmcp.input_schema_type", stderr.getvalue())

    def test_missing_arguments_exit_2(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = W.main([])
        self.assertEqual(code, 2)
        self.assertIn("contact@neomorphic.io", stderr.getvalue())

    def test_action_branding_is_unique(self):
        text = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("icon: cpu\n", text)
        self.assertIn("color: green\n", text)
        self.assertIn("python3 \"$GITHUB_ACTION_PATH/webmcp_lint.py\" --from-env --json", text)
        self.assertIn("author: SameDayDesk\n", text)
        pairs = []
        for path in sorted((ROOT / "actions").glob("*/action.yml")):
            icon = color = None
            in_block = False
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("branding:"):
                    in_block = True
                    continue
                if in_block and not line.startswith("  "):
                    break
                if line.startswith("  icon:"):
                    icon = line.split(":", 1)[1].strip()
                if line.startswith("  color:"):
                    color = line.split(":", 1)[1].strip()
            self.assertIn(icon, ICONS, path.parent.name)
            self.assertIn(color, COLORS, path.parent.name)
            pairs.append((path.parent.name, icon, color))
        ours = [item for item in pairs if item[0] == "webmcp-lint"]
        self.assertEqual(ours, [("webmcp-lint", "cpu", "green")])
        self.assertEqual(sum(1 for _name, icon, color in pairs if (icon, color) == ("cpu", "green")), 1)
        self.assertNotIn(("cpu", "green"), FOREIGN_BRANDING)

    def test_public_copy_has_no_dashes_or_forbidden_contact(self):
        roots = [ACTION, SKILL.parent]
        if RESEARCH.exists():
            roots.append(RESEARCH)
        seen = 0
        for root in roots:
            paths = [root] if root.is_file() else list(root.rglob("*"))
            for path in paths:
                if not path.is_file():
                    continue
                if path.suffix.lower() in {".pyc", ".pyo"} or "__pycache__" in path.parts:
                    continue
                text = path.read_text(encoding="utf-8")
                seen += 1
                forbidden_contact = "abuse" + "@"
                forbidden_name = "Neomorphic " + "LLC"
                self.assertNotIn("\u2014", text, str(path))
                self.assertNotIn("\u2013", text, str(path))
                self.assertNotIn(forbidden_contact, text.lower(), str(path))
                self.assertNotIn(forbidden_name, text, str(path))
                ein_token = "e" + "in"
                desk_token = "same" + "daydesk"
                for line in text.splitlines():
                    folded = line.lower()
                    if ein_token in folded or desk_token in folded:
                        self.assertNotIn(forbidden_name, line, str(path))
        self.assertGreaterEqual(seen, 5)

    def test_skill_and_readme_contract(self):
        skill = SKILL.read_text(encoding="utf-8")
        readme = (ACTION / "README.md").read_text(encoding="utf-8")
        license_text = (ACTION / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: webmcp-lint\n"))
        self.assertIn("license: MIT", skill)
        self.assertIn("contact@neomorphic.io", skill)
        self.assertIn("document.modelContext.registerTool", skill)
        self.assertIn("navigator.modelContext", skill)
        self.assertIn("inputSchema", skill)
        self.assertIn("readOnlyHint", skill)
        self.assertIn("consequentialHint", skill)
        self.assertIn("https://neomorphic.io/lab/conformance-index/", readme)
        self.assertIn("cpu", readme)
        self.assertIn("green", readme)
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 SameDayDesk", license_text)
        self.assertIn("contact@neomorphic.io", W.CONTACT)
        self.assertIn("contact@neomorphic.io", W.USER_AGENT)
        self.assertIn('version: "2.1.0"', skill)
        self.assertIn("window.toolManager", skill)
        self.assertIn("8806158", skill)
        self.assertIn("152.0.7943.0", skill)
        self.assertIn("v1.6", skill)
        self.assertIn("v1.7", skill)
        self.assertIn("toolname", skill)
        self.assertIn("tooldescription", skill)
        self.assertIn("toolautosubmit", skill)
        self.assertIn("untrustedContentHint", skill)
        self.assertIn("X-Pilot-QA: 1", skill)
        self.assertIn("2.1.0", readme)
        self.assertIn("toolname", readme)
        self.assertIn("untrustedContentHint", readme)
        self.assertIn("window.toolManager", readme)
        self.assertIn("info_count", (ACTION / "action.yml").read_text(encoding="utf-8"))


TOOL_MANAGER_CLEAN = """\
const controller = new AbortController();
window.toolManager.registerTool({
  name: "lookup_offer",
  description: "Read one public offer.",
  inputSchema: { type: "object" },
  annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false },
  execute: async () => ({ ok: true })
}, { signal: controller.signal });
controller.abort();
"""

DOCS_PROSE = """\
<!doctype html>
<html><head><title>WebMCP</title></head>
<body>
<article class="post">
<h1>Blog</h1>
<p>This guide explains navigator.modelContext, window.toolManager, and document.modelContext.registerTool(tool, options).</p>
<pre><code>
document.modelContext.registerTool({
  name: "lookup_offer"
}, { signal });
window.toolManager.registerTool({});
navigator.modelContext.registerTool({});
</code></pre>
<pre><code>&lt;iframe sandbox allow="tools" src="https://partner.example/tool"&gt;&lt;/iframe&gt;</code></pre>
<pre><code>&lt;meta http-equiv="Content-Security-Policy" content="script-src 'none'"&gt;</code></pre>
<p>Content-Security-Policy and iframe sandbox are explained here, not applied.</p>
</article>
<script type="text/plain">
navigator.modelContext.registerTool({});
window.toolManager.registerTool({});
document.modelContext.registerTool({});
</script>
</body></html>
"""


class WebmcpLintV2Test(unittest.TestCase):
    def test_version_and_filter_identity(self):
        self.assertEqual(W.VERSION, "2.1.0")
        self.assertEqual(W.MENTION_FILTER, "v1.7")
        self.assertIn("2.1.0", W.USER_AGENT)
        self.assertIn("X-Pilot-QA", "X-Pilot-QA: 1")
        report = lint_source("page.js", "export const ready = true;\n")
        self.assertEqual(report["version"], "2.1.0")
        self.assertEqual(report["mentionFilter"], "v1.7")
        self.assertEqual(report["pilotQa"], "X-Pilot-QA: 1")
        self.assertEqual(report["infoCount"], 0)

    def test_three_surfaces_stay_distinct(self):
        source = "navigator.modelContext;\nglobalThis.toolManager.getTools();\n" + COMPLIANT
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.legacy_navigator", "webmcp.tool_manager"])
        self.assertEqual(report["findings"][0]["severity"], "error")
        self.assertEqual(report["findings"][1]["severity"], "info")
        self.assertEqual(report["errorCount"], 1)
        self.assertEqual(report["infoCount"], 1)
        self.assertFalse(report["ok"])
        target = report["targets"][0]
        label, legacy_also = W.classify_target(target)
        self.assertEqual(label, "document.modelContext")
        self.assertTrue(legacy_also)
        info = W.classify_surfaces(target)
        self.assertEqual(
            info["surfaces"],
            ["document.modelContext", "navigator.modelContext", "window.toolManager"],
        )
        self.assertEqual(target["surface"], "document.modelContext")
        self.assertTrue(target["documentModelContext"])
        self.assertTrue(target["navigatorModelContext"])
        self.assertTrue(target["windowToolManager"])
        self.assertEqual(target["executableToolManagerHits"], 1)
        self.assertEqual(target["executableRegisterCalls"], 1)
        self.assertIn("8806158", report["findings"][1]["message"])
        self.assertEqual(report["findings"][1]["chromiumCl"], "8806158")
        self.assertNotEqual(report["findings"][1]["code"], "webmcp.legacy_navigator")

    def test_tool_manager_only_is_not_canonical(self):
        report = lint_source("page.js", TOOL_MANAGER_CLEAN)
        self.assertEqual(codes(report), ["webmcp.tool_manager"])
        label, legacy_also = W.classify_target(report["targets"][0])
        self.assertEqual(label, "window.toolManager")
        self.assertFalse(legacy_also)
        self.assertEqual(report["targets"][0]["surfaces"], ["window.toolManager"])
        self.assertNotIn("webmcp.missing_declaration", codes(report))
        self.assertEqual(W.format_annotation(report["findings"][0]).split(" ", 1)[0], "::notice")

    def test_self_and_optional_chaining_tool_manager(self):
        source = "self?.toolManager?.registerTool();\n"
        report = lint_source("page.js", source)
        self.assertIn("webmcp.tool_manager", codes(report))
        self.assertIn("webmcp.missing_abort_signal", codes(report))
        self.assertIn("webmcp.missing_input_schema", codes(report))
        self.assertEqual(report["targets"][0]["executableToolManagerRegisterCalls"], 1)
        self.assertEqual(report["targets"][0]["executableDocumentHits"], 0)

    def test_tool_manager_comment_and_string_are_not_hits(self):
        source = """\
// window.toolManager.registerTool({})
const note = "window.toolManager";
const other = "navigator.modelContext";
const sample = "document.modelContext.registerTool";
"""
        report = lint_source("page.js", source)
        self.assertEqual(report["findings"], [])
        target = report["targets"][0]
        self.assertEqual(target["executableToolManagerHits"], 0)
        self.assertEqual(target["executableLegacyHits"], 0)
        self.assertEqual(target["executableDocumentHits"], 0)
        self.assertEqual(target["surface"], "absent")

    def test_strict_ignores_tool_manager_info(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "tool.js"
            path.write_text(TOOL_MANAGER_CLEAN, encoding="utf-8")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = W.main(["--path", str(path), "--json", "--strict", "--no-agentic"])
        self.assertEqual(code, 0)
        report = json.loads(stdout.getvalue())
        self.assertTrue(report["ok"])
        self.assertEqual(report["infoCount"], 1)
        self.assertEqual(report["errorCount"], 0)
        self.assertEqual(report["warningCount"], 0)

    def test_docs_prose_does_not_false_positive(self):
        report = lint_source("guide.html", DOCS_PROSE)
        self.assertEqual(report["findings"], [], report["findings"])
        target = report["targets"][0]
        self.assertTrue(target["docsMentionOnly"])
        self.assertEqual(target["surface"], "absent")
        self.assertEqual(target["executableRegisterCalls"], 0)
        self.assertEqual(target["executableLegacyHits"], 0)
        self.assertEqual(target["executableToolManagerHits"], 0)
        self.assertGreaterEqual(target["markupDocumentMentions"], 1)
        self.assertGreaterEqual(target["markupLegacyMentions"], 1)
        self.assertGreaterEqual(target["markupToolManagerMentions"], 1)
        self.assertGreaterEqual(target["markupRegisterMentions"], 1)
        self.assertTrue(target["agentic"])

    def test_prose_without_product_marker_is_a_docs_mention(self):
        source = "<!doctype html><html><body><p>WebMCP draft shows document.modelContext.registerTool(tool, options).</p></body></html>\n"
        report = lint_source("spec.html", source)
        self.assertEqual(report["findings"], [])
        self.assertTrue(report["targets"][0]["docsMentionOnly"])

    def test_product_page_prose_still_warns_missing_registration(self):
        source = "<!doctype html><html><body><p>Pay with x402. See document.modelContext.registerTool( in the notes.</p></body></html>\n"
        report = lint_source("store.html", source)
        self.assertEqual(codes(report), ["webmcp.missing_declaration"])
        self.assertFalse(report["targets"][0]["docsMentionOnly"])

    def test_text_plain_script_is_a_docs_mention(self):
        source = """\
<!doctype html><html><body>
<p>This guide keeps the sample out of JavaScript.</p>
<script type="text/plain">
navigator.modelContext.registerTool({});
window.toolManager.registerTool({});
document.modelContext.registerTool({});
</script>
</body></html>
"""
        report = lint_source("plain.html", source)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["targets"][0]["executableLegacyHits"], 0)
        self.assertGreaterEqual(report["targets"][0]["markupLegacyMentions"], 1)
        self.assertGreaterEqual(report["targets"][0]["markupToolManagerMentions"], 1)

    def test_real_inline_script_on_a_docs_page_is_still_linted(self):
        source = """\
<!doctype html><html><body>
<p>This guide also ships a real script.</p>
<script>
navigator.modelContext.registerTool({});
</script>
</body></html>
"""
        report = lint_source("guide.html", source)
        self.assertEqual(codes(report), ["webmcp.legacy_navigator"])
        self.assertEqual(report["findings"][0]["severity"], "error")
        self.assertFalse(report["targets"][0]["docsMentionOnly"])
        self.assertEqual(report["targets"][0]["surface"], "navigator.modelContext")

    def test_inline_script_and_prose_do_not_double_count(self):
        source = "<!doctype html><html><body><p>This guide mentions document.modelContext.registerTool( in prose.</p><script>\n" + COMPLIANT + "</script></body></html>\n"
        report = lint_source("guide.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        target = report["targets"][0]
        self.assertEqual(target["executableRegisterCalls"], 1)
        self.assertGreaterEqual(target["markupRegisterMentions"], 1)
        self.assertEqual(target["surface"], "document.modelContext")
        self.assertFalse(target["docsMentionOnly"])

    def test_missing_abort_cleanup_warns_and_comment_does_not_count(self):
        source = COMPLIANT.replace(
            'window.addEventListener("pagehide", () => controller.abort());',
            "// controller.abort();",
        )
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.missing_abort_cleanup"])
        self.assertEqual(report["findings"][0]["severity"], "warning")
        self.assertIn("346", report["findings"][0]["message"])
        self.assertIn(W.ISSUE_ABORT, report["findings"][0]["issue"])
        self.assertNotIn("webmcp.missing_abort_signal", codes(report))

    def test_invalid_hints_cite_358(self):
        source = COMPLIANT.replace(
            "annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false }",
            'annotations: { readOnlyHint: "true", consequentialHint: 1 }',
        )
        report = lint_source("page.js", source)
        hint_findings = [item for item in report["findings"] if item["code"] == "webmcp.hint_not_boolean"]
        self.assertEqual(len(hint_findings), 2)
        for finding in hint_findings:
            self.assertIn("358", finding["message"])
            self.assertEqual(finding["issue"], W.ISSUE_HINTS)
            self.assertEqual(finding["severity"], "error")

    def test_iframe_sandbox_and_tool_exposure(self):
        source = """\
<!doctype html><html><body>
<iframe sandbox allow="tools" src="https://partner.example/widget"></iframe>
</body></html>
"""
        report = lint_source("frame.html", source)
        self.assertEqual(codes(report), ["webmcp.iframe_sandbox", "webmcp.iframe_tool_exposure"])
        for finding in report["findings"]:
            self.assertEqual(finding["severity"], "warning")
            self.assertIn("389", finding["message"])
            self.assertEqual(finding["issue"], W.ISSUE_FRAME)

    def test_iframe_sample_inside_pre_is_not_a_live_frame(self):
        source = """\
<!doctype html><html><body>
<p>This guide shows a sample.</p>
<pre><code><iframe sandbox allow="tools" src="https://partner.example/widget"></iframe></code></pre>
</body></html>
"""
        report = lint_source("guide.html", source)
        self.assertEqual(report["findings"], [], report["findings"])

    def test_frame_ancestors_suppresses_exposure_warning(self):
        source = """\
<!doctype html><html><head>
<meta http-equiv="Content-Security-Policy" content="frame-ancestors 'self'">
</head><body>
<iframe sandbox="allow-scripts" allow="tools" src="https://partner.example/widget"></iframe>
</body></html>
"""
        report = lint_source("frame.html", source)
        self.assertEqual(report["findings"], [], report["findings"])

    def test_csp_blocks_inline_tool_script(self):
        source = (
            "<!doctype html><html><head>"
            '<meta http-equiv="Content-Security-Policy" content="script-src \'self\'">'
            "</head><body><script>\n"
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("page.html", source)
        self.assertEqual(codes(report), ["webmcp.csp_blocks_inline_tool"])
        self.assertIn("389", report["findings"][0]["message"])

    def test_csp_nonce_and_hash_allow_the_inline_script(self):
        nonce_page = (
            "<!doctype html><html><head>"
            '<meta http-equiv="Content-Security-Policy" content="script-src \'nonce-abc123\' \'self\'">'
            "</head><body><script nonce=\"abc123\">\n"
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("nonce.html", nonce_page)
        self.assertEqual(report["findings"], [], report["findings"])
        digest = W.csp_sha256(COMPLIANT)
        hash_page = (
            "<!doctype html><html><head>"
            f"<meta http-equiv=\"Content-Security-Policy\" content=\"script-src '{digest}'\">"
            "</head><body><script>"
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("hash.html", hash_page)
        self.assertEqual(report["findings"], [], report["findings"])

    def test_csp_unsafe_inline_allows_and_sandbox_blocks(self):
        allowed = (
            "<!doctype html><html><head>"
            '<meta http-equiv="Content-Security-Policy" content="script-src \'unsafe-inline\'">'
            "</head><body><script>\n"
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("inline.html", allowed)
        self.assertEqual(report["findings"], [], report["findings"])
        blocked = (
            "<!doctype html><html><head>"
            '<meta http-equiv="Content-Security-Policy" content="sandbox">'
            "</head><body><script>\n"
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("sand.html", blocked)
        self.assertEqual(codes(report), ["webmcp.csp_sandbox"])

    def test_live_docs_page_and_bundled_script_stay_separate(self):
        docs = """<!doctype html><html><body>
<p>This guide mentions WebMCP, navigator.modelContext, and window.toolManager.registerTool( in prose.</p>
<pre>document.modelContext.registerTool({})</pre>
</body></html>
"""
        blog = """<!doctype html><html><body>
<article class="post"><p>This guide links the bundle.</p>
<pre>navigator.modelContext.registerTool({})</pre>
<script src="/app.js"></script>
</article></body></html>
"""

        def routes(path):
            if path == "/docs/guide":
                return 200, docs, "text/html"
            if path == "/blog/post":
                return 200, blog, "text/html"
            if path == "/app.js":
                return 200, TOOL_MANAGER_CLEAN, "text/javascript"
            return 404, "missing", "text/plain"

        httpd = serve(routes)
        try:
            docs_report = W.lint_url(httpd.base + "/docs/guide", timeout=5, agentic_mode="auto")
            W.finalize(docs_report, False)
            blog_report = W.lint_url(httpd.base + "/blog/post", timeout=5, agentic_mode="auto")
            W.finalize(blog_report, False)
        finally:
            stop(httpd)
        self.assertEqual(docs_report["findings"], [], docs_report["findings"])
        self.assertTrue(docs_report["targets"][0]["docsMentionOnly"])
        self.assertEqual(docs_report["targets"][0]["surface"], "absent")
        self.assertEqual(codes(blog_report), ["webmcp.tool_manager"])
        self.assertTrue(blog_report["findings"][0]["path"].endswith("/app.js"))
        self.assertGreaterEqual(blog_report["targets"][0]["markupLegacyMentions"], 1)
        self.assertEqual(blog_report["targets"][0]["executableLegacyHits"], 0)
        self.assertEqual(blog_report["targets"][0]["surface"], "window.toolManager")
        self.assertEqual(httpd.posts, [])
        paths = [item["path"] for item in httpd.calls]
        self.assertEqual(paths, ["/docs/guide", "/blog/post", "/app.js"])
        for call in httpd.calls:
            headers = header_map(call["headers"])
            self.assertEqual(call["method"], "GET")
            self.assertEqual(headers.get("x-pilot-qa"), "1")
            self.assertIn("contact@neomorphic.io", headers.get("user-agent", ""))
            self.assertIn("2.1.0", headers.get("user-agent", ""))

    def test_live_csp_header_blocks_inline_registration(self):
        html = "<!doctype html><html><body><script>\n" + COMPLIANT + "</script></body></html>"

        class CspHandler(Handler):
            def do_GET(self):
                self.server.calls.append({"method": "GET", "path": self.path, "headers": dict(self.headers)})
                data = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Security-Policy", "script-src 'self'")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        httpd = ThreadingHTTPServer(("127.0.0.1", 0), CspHandler)
        httpd.calls = []
        httpd.posts = []
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        try:
            report = W.lint_url(base + "/", timeout=5, agentic_mode="false")
            W.finalize(report, False)
        finally:
            stop(httpd)
        self.assertIn("webmcp.csp_blocks_inline_tool", codes(report))
        self.assertEqual(httpd.posts, [])
        self.assertEqual(header_map(httpd.calls[0]["headers"]).get("x-pilot-qa"), "1")


class WebmcpLintV21Test(unittest.TestCase):
    def test_declarative_form_is_not_an_imperative_call(self):
        source = """\
<!doctype html>
<html><body>
<form
  toolname="lookup_offer"
  tooldescription="Read one public offer."
  toolautosubmit>
  <label>Query <input name="query"></label>
  <button type="submit">Search</button>
</form>
</body></html>
"""
        report = lint_source("page.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        target = report["targets"][0]
        self.assertEqual(target["declarativeFormCount"], 1)
        self.assertEqual(target["declarativeFormNames"], ["lookup_offer"])
        self.assertEqual(target["executableRegisterCalls"], 0)
        self.assertEqual(target["executableDocumentHits"], 0)
        self.assertEqual(target["markupDeclarativeFormMentions"], 0)
        self.assertEqual(target["surface"], "declarative.form")
        self.assertEqual(target["surfaces"], ["declarative.form"])
        self.assertTrue(W.classify_surfaces(target)["declarativeForm"])
        self.assertFalse(target["documentModelContext"])

    def test_missing_tooldescription_stays_off_the_imperative_codes(self):
        source = '<!doctype html><html><body><form toolname="lookup_offer"></form></body></html>\n'
        report = lint_source("page.html", source)
        self.assertEqual(codes(report), ["webmcp.form_missing_tooldescription"])
        finding = report["findings"][0]
        self.assertEqual(finding["severity"], "error")
        self.assertIn("tooldescription", finding["message"])
        self.assertNotIn("webmcp.missing_description", codes(report))
        self.assertNotIn("webmcp.missing_execute", codes(report))
        self.assertNotIn("webmcp.missing_input_schema", codes(report))
        self.assertNotIn("webmcp.missing_abort_signal", codes(report))
        self.assertEqual(report["targets"][0]["executableRegisterCalls"], 0)
        self.assertEqual(report["targets"][0]["declarativeFormCount"], 1)
        self.assertIn(W.SPEC_DECLARATIVE, finding["spec"])

    def test_invalid_untrusted_content_hint_types(self):
        source = COMPLIANT.replace(
            "untrustedContentHint: false",
            'untrustedContentHint: "yes"',
        )
        report = lint_source("string.js", source)
        hinted = [item for item in report["findings"] if item["code"] == "webmcp.hint_not_boolean"]
        self.assertEqual(len(hinted), 1)
        self.assertIn("untrustedContentHint", hinted[0]["message"])
        self.assertIn("358", hinted[0]["message"])
        self.assertEqual(hinted[0]["issue"], W.ISSUE_HINTS)
        self.assertNotIn("webmcp.missing_read_only_hint", codes(report))
        self.assertNotIn("webmcp.missing_consequential_hint", codes(report))
        source = COMPLIANT.replace("untrustedContentHint: false", "untrustedContentHint: 1")
        report = lint_source("number.js", source)
        hinted = [item for item in report["findings"] if item["code"] == "webmcp.hint_not_boolean"]
        self.assertEqual(len(hinted), 1)
        self.assertIn("untrustedContentHint", hinted[0]["message"])
        source = COMPLIANT.replace("untrustedContentHint: false", "untrustedContentHint: null")
        report = lint_source("null.js", source)
        self.assertIn("webmcp.hint_not_boolean", codes(report))
        self.assertIn("untrustedContentHint", report["findings"][0]["message"])

    def test_missing_untrusted_content_hint_is_its_own_error(self):
        source = COMPLIANT.replace(", untrustedContentHint: false", "")
        report = lint_source("page.js", source)
        self.assertEqual(codes(report), ["webmcp.missing_untrusted_content_hint"])
        self.assertEqual(report["findings"][0]["severity"], "error")

    def test_boolean_untrusted_content_hint_passes(self):
        for literal in ("true", "false"):
            source = COMPLIANT.replace("untrustedContentHint: false", f"untrustedContentHint: {literal}")
            report = lint_source("page.js", source)
            self.assertEqual(report["findings"], [], report["findings"])

    def test_mixed_imperative_and_declarative_page(self):
        source = (
            "<!doctype html><html><body><p>x402 catalog</p>"
            '<form toolname="lookup_offer" tooldescription="Read one public offer." toolautosubmit="false">'
            '<input name="query"></form><script>\n'
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("store.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        target = report["targets"][0]
        self.assertEqual(target["executableRegisterCalls"], 1)
        self.assertEqual(target["declarativeFormCount"], 1)
        self.assertEqual(target["declarativeFormNames"], ["lookup_offer"])
        self.assertEqual(target["surface"], "document.modelContext")
        self.assertEqual(target["surfaces"], ["document.modelContext", "declarative.form"])
        self.assertFalse(target["docsMentionOnly"])
        self.assertNotIn("webmcp.missing_declaration", codes(report))

    def test_form_sample_in_pre_is_a_docs_mention(self):
        source = """\
<!doctype html>
<html><body>
<article class="post">
<p>This guide shows a sample form, not a live tool.</p>
<pre><code><form toolname="lookup_offer" tooldescription="Read one public offer." toolautosubmit></form></code></pre>
</article>
</body></html>
"""
        report = lint_source("guide.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        target = report["targets"][0]
        self.assertEqual(target["declarativeFormCount"], 0)
        self.assertEqual(target["declarativeFormNames"], [])
        self.assertGreaterEqual(target["markupDeclarativeFormMentions"], 3)
        self.assertTrue(target["docsMentionOnly"])
        self.assertEqual(target["surface"], "absent")
        self.assertEqual(target["executableRegisterCalls"], 0)

    def test_product_page_form_sample_still_warns_missing_registration(self):
        source = """\
<!doctype html><html><body>
<p>Pay with x402.</p>
<pre><form toolname="lookup_offer" tooldescription="Read one public offer."></form></pre>
</body></html>
"""
        report = lint_source("store.html", source)
        self.assertEqual(codes(report), ["webmcp.missing_declaration"])
        self.assertEqual(report["targets"][0]["declarativeFormCount"], 0)
        self.assertGreaterEqual(report["targets"][0]["markupDeclarativeFormMentions"], 2)
        self.assertFalse(report["targets"][0]["docsMentionOnly"])

    def test_ordinary_form_and_data_attribute_are_not_tools(self):
        source = """\
<!doctype html><html><body>
<p>Pay with x402.</p>
<form action="/pay" method="post"><input name="card" data-toolname="not-a-tool"></form>
</body></html>
"""
        report = lint_source("pay.html", source)
        self.assertEqual(codes(report), ["webmcp.missing_declaration"])
        self.assertEqual(report["targets"][0]["declarativeFormCount"], 0)
        self.assertEqual(report["targets"][0]["markupDeclarativeFormMentions"], 0)

    def test_script_string_form_is_not_a_live_form(self):
        source = """\
<!doctype html><html><body>
<p>This guide keeps the sample in a script string.</p>
<script>
const sample = '<form toolname="lookup_offer" tooldescription="Read one public offer."></form>';
</script>
</body></html>
"""
        report = lint_source("guide.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        self.assertEqual(report["targets"][0]["declarativeFormCount"], 0)
        self.assertGreaterEqual(report["targets"][0]["markupDeclarativeFormMentions"], 2)
        self.assertEqual(report["targets"][0]["executableRegisterCalls"], 0)

    def test_invalid_toolname_and_toolautosubmit(self):
        source = '<form toolname="bad name" tooldescription="Read one public offer." toolautosubmit="yes"></form>\n'
        report = lint_source("page.html", "<!doctype html><html><body>" + source + "</body></html>\n")
        self.assertEqual(
            codes(report),
            ["webmcp.form_invalid_toolname", "webmcp.form_toolautosubmit_not_boolean"],
        )
        self.assertEqual(report["targets"][0]["declarativeFormNames"], ["bad name"])

    def test_empty_tooldescription_and_missing_toolname(self):
        empty = '<!doctype html><html><body><form toolname="lookup_offer" tooldescription=""></form></body></html>\n'
        report = lint_source("empty.html", empty)
        self.assertEqual(codes(report), ["webmcp.form_empty_tooldescription"])
        missing = '<!doctype html><html><body><form tooldescription="Read one public offer." toolautosubmit></form></body></html>\n'
        report = lint_source("missing.html", missing)
        self.assertEqual(codes(report), ["webmcp.form_missing_toolname"])
        self.assertEqual(report["targets"][0]["declarativeFormNames"], [""])

    def test_single_quoted_and_unquoted_attributes(self):
        source = """\
<!doctype html><html><body>
<form toolname='lookup_offer' tooldescription='Read one public offer.' toolautosubmit='true'>
  <input name="query">
</form>
<form toolname=lookup_offer tooldescription=Read>
  <input name="query">
</form>
</body></html>
"""
        report = lint_source("page.html", source)
        self.assertEqual(report["findings"], [], report["findings"])
        self.assertEqual(report["targets"][0]["declarativeFormCount"], 2)
        self.assertEqual(report["targets"][0]["declarativeFormNames"], ["lookup_offer", "lookup_offer"])

    def test_three_surfaces_plus_a_form_keep_document_primary(self):
        source = (
            "<!doctype html><html><body>"
            '<form toolname="lookup_offer" tooldescription="Read one public offer."></form>'
            "<script>\n"
            "navigator.modelContext;\n"
            "globalThis.toolManager.getTools();\n"
            + COMPLIANT
            + "</script></body></html>\n"
        )
        report = lint_source("page.html", source)
        self.assertEqual(codes(report), ["webmcp.legacy_navigator", "webmcp.tool_manager"])
        target = report["targets"][0]
        self.assertEqual(
            target["surfaces"],
            ["document.modelContext", "navigator.modelContext", "window.toolManager", "declarative.form"],
        )
        self.assertEqual(target["surface"], "document.modelContext")
        self.assertEqual(target["declarativeFormCount"], 1)
        self.assertEqual(target["executableRegisterCalls"], 1)


if __name__ == "__main__":
    unittest.main()
