#!/usr/bin/env python3
"""Unpaid read-only WebMCP lint.

Scans HTML, JavaScript, and TypeScript, or GETs a public page, for
document.modelContext.registerTool. Legacy navigator.modelContext is a
warning. An agentic or MCP page with no registration is a warning.

The checker sends HTTP GET only. It does not post, pay, or send telemetry.
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit, urljoin

CHECKER = "webmcp-lint"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"
SPEC_WEBMCP = "https://webmachinelearning.github.io/webmcp/"
SPEC_CHROME = "https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools"
CONFORMANCE_INDEX = "https://neomorphic.io/lab/conformance-index/"
SPECS = [SPEC_WEBMCP, SPEC_CHROME]

MAX_BODY = 1_500_000
MAX_SCRIPT_BYTES = 400_000
MAX_SCRIPTS = 6
SCAN_SUFFIXES = {".html", ".htm", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".mts", ".cts"}
HTML_SUFFIXES = {".html", ".htm"}
NAME_RE = re.compile(r"[A-Za-z0-9_.-]{1,128}")
IDENT_RE = re.compile(r"^[A-Za-z_$][\w$]*$")
SKIP_SCRIPT_HOSTS = (
    "googletagmanager.com",
    "google-analytics.com",
    "doubleclick.net",
    "facebook.net",
    "hotjar.com",
    "segment.io",
    "sentry.io",
    "cdn.cookielaw.org",
)
AGENTIC_MARKERS = (
    "modelcontextprotocol",
    "llms.txt",
    "agent-card.json",
    "webmcp",
    "/.well-known/mcp",
    "mcp.json",
    "x402",
)

STARTER_LINES = [
    "const controller = new AbortController();",
    "await document.modelContext.registerTool({",
    '  name: "lookup_offer",',
    '  description: "Read one public offer. This tool does not pay or submit.",',
    "  inputSchema: {",
    '    type: "object",',
    '    properties: { query: { type: "string" } },',
    '    required: ["query"]',
    "  },",
    "  annotations: { readOnlyHint: true, consequentialHint: false },",
    "  execute: async (input, { signal }) => ({ query: input.query, aborted: signal.aborted })",
    "}, { signal: controller.signal });",
    'window.addEventListener("pagehide", () => {',
    "  controller.abort();",
    "});",
]
STARTER_SNIPPET = "\n".join(STARTER_LINES)
MIGRATION_LINES = [
    "const controller = new AbortController();",
    "await document.modelContext.registerTool({",
    '  name: "lookup_offer",',
    '  description: "Read one public offer. This tool does not pay or submit.",',
    '  inputSchema: { type: "object", properties: { query: { type: "string" } }, required: ["query"] },',
    "  annotations: { readOnlyHint: true, consequentialHint: false },",
    "  execute: async (input, { signal }) => ({ query: input.query, aborted: signal.aborted })",
    "}, { signal: controller.signal });",
]
MIGRATION_SNIPPET = "\n".join(MIGRATION_LINES)

CALL_RE = re.compile(
    r"(?<![\w$])"
    r"(?:(?:window|globalThis)\s*(?:\?\s*\.\s*|\.\s*))?"
    r"document\s*(?:\?\s*\.\s*|\.\s*)modelContext\s*(?:\?\s*\.\s*|\.\s*)registerTool\s*\("
)
LEGACY_RE = re.compile(
    r"(?<![\w$])"
    r"(?:(?:window|globalThis)\s*(?:\?\s*\.\s*|\.\s*))?"
    r"navigator\s*(?:\?\s*\.\s*|\.\s*)modelContext\b"
)
DOCUMENT_RE = re.compile(
    r"(?<![\w$])"
    r"(?:(?:window|globalThis)\s*(?:\?\s*\.\s*|\.\s*))?"
    r"document\s*(?:\?\s*\.\s*|\.\s*)modelContext\b"
)
SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.I | re.S)
SRC_RE = re.compile(r"""\bsrc\s*=\s*(['"])(.*?)\1""", re.I | re.S)
TYPE_RE = re.compile(r"""\btype\s*=\s*(['"])(.*?)\1""", re.I | re.S)
BINDING_RE_TEMPLATE = r"(?:export\s+)?(?:const|let|var)\s+{name}\b[^;=\n]{{0,120}}=\s*\{{"


class UsageError(Exception):
    pass


class ParseError(Exception):
    pass


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def skip_string(code, index):
    quote = code[index]
    index += 1
    limit = len(code)
    while index < limit:
        if code[index] == "\\":
            index += 2
            continue
        if code[index] == quote:
            return index + 1
        index += 1
    return limit


def skip_balanced(code, index):
    """index points at an opening bracket. Return the index after the match."""
    opening = code[index]
    closing = { "(": ")", "[": "]", "{": "}" }[opening]
    depth = 0
    limit = len(code)
    while index < limit:
        if code.startswith("//", index):
            index += 2
            while index < limit and code[index] != "\n":
                index += 1
            continue
        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            index = limit if end < 0 else end + 2
            continue
        char = code[index]
        if char in "'\"":
            index = skip_string(code, index)
            continue
        if char == "`":
            index = skip_template(code, index)
            continue
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return limit


def skip_template(code, index):
    index += 1
    limit = len(code)
    while index < limit:
        if code[index] == "\\":
            index += 2
            continue
        if code[index] == "`":
            return index + 1
        if code[index] == "$" and index + 1 < limit and code[index + 1] == "{":
            index = skip_balanced(code, index + 1)
            continue
        index += 1
    return limit


def skip_ws_comments(code, index):
    limit = len(code)
    while index < limit:
        if code[index] in " \t\r\n":
            index += 1
            continue
        if code.startswith("//", index):
            index += 2
            while index < limit and code[index] != "\n":
                index += 1
            continue
        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            index = limit if end < 0 else end + 2
            continue
        break
    return index


def mask_code(source):
    chars = list(source)
    index = 0
    limit = len(source)

    def blank(start, end):
        for cursor in range(start, end):
            if chars[cursor] != "\n":
                chars[cursor] = " "

    while index < limit:
        if source.startswith("//", index):
            end = index
            while end < limit and source[end] != "\n":
                end += 1
            blank(index, end)
            index = end
            continue
        if source.startswith("/*", index):
            found = source.find("*/", index + 2)
            end = limit if found < 0 else found + 2
            blank(index, end)
            index = end
            continue
        if source[index] in "'\"":
            end = skip_string(source, index)
            blank(index, end)
            index = end
            continue
        if source[index] == "`":
            end = skip_template(source, index)
            blank(index, end)
            index = end
            continue
        index += 1
    return "".join(chars)


def decode_string(code, index):
    quote = code[index]
    cursor = index + 1
    limit = len(code)
    pieces = []
    while cursor < limit:
        char = code[cursor]
        if char == "\\":
            if cursor + 1 >= limit:
                break
            escaped = code[cursor + 1]
            mapping = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", "'": "'", '"': '"'}
            pieces.append(mapping.get(escaped, escaped))
            cursor += 2
            continue
        if char == quote:
            return "".join(pieces), cursor + 1
        pieces.append(char)
        cursor += 1
    return "".join(pieces), limit


def string_literal(value):
    text = value.strip()
    if not text or text[0] not in "'\"":
        return None
    decoded, end = decode_string(text, 0)
    rest = text[end:].strip()
    if rest:
        return None
    return decoded


def consume_value(code, index):
    limit = len(code)
    index = skip_ws_comments(code, index)
    start = index
    depth = 0
    while index < limit:
        if code[index] in "'\"":
            index = skip_string(code, index)
            continue
        if code[index] == "`":
            index = skip_template(code, index)
            continue
        if code.startswith("//", index):
            index += 2
            while index < limit and code[index] != "\n":
                index += 1
            continue
        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            index = limit if end < 0 else end + 2
            continue
        char = code[index]
        if char in "([{":
            depth += 1
            index += 1
            continue
        if char in ")]}":
            if depth == 0:
                return code[start:index], index
            depth -= 1
            index += 1
            continue
        if char == "," and depth == 0:
            return code[start:index], index
        index += 1
    return code[start:index], index


def read_key(code, index):
    if code[index] in "'\"":
        return decode_string(code, index)
    end = index
    while end < len(code) and (code[end].isalnum() or code[end] in "_$"):
        end += 1
    if end == index:
        raise ParseError("object key was not readable")
    return code[index:end], end


def parse_object(code, start):
    if start >= len(code) or code[start] != "{":
        raise ParseError("expected an object")
    index = start + 1
    keys = {}
    spread = False
    limit = len(code)
    while index < limit:
        index = skip_ws_comments(code, index)
        if index >= limit:
            break
        if code[index] == "}":
            return keys, spread, index + 1
        if code.startswith("...", index):
            spread = True
            index += 3
            _value, index = consume_value(code, index)
            index = skip_ws_comments(code, index)
            if index < limit and code[index] == ",":
                index += 1
            continue
        key, index = read_key(code, index)
        index = skip_ws_comments(code, index)
        if index < limit and code[index] == ":":
            index += 1
            value, index = consume_value(code, index)
            keys[key] = value.strip()
        else:
            keys[key] = key
        index = skip_ws_comments(code, index)
        if index < limit and code[index] == ",":
            index += 1
            continue
        if index < limit and code[index] == "}":
            return keys, spread, index + 1
        raise ParseError("object did not continue")
    raise ParseError("object did not close")


def split_call_args(code, paren_index):
    index = paren_index + 1
    limit = len(code)
    args = []
    start = index
    depth = 1
    while index < limit:
        if code[index] in "'\"":
            index = skip_string(code, index)
            continue
        if code[index] == "`":
            index = skip_template(code, index)
            continue
        if code.startswith("//", index):
            index += 2
            while index < limit and code[index] != "\n":
                index += 1
            continue
        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            index = limit if end < 0 else end + 2
            continue
        char = code[index]
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth == 0:
                args.append(code[start:index].strip())
                while args and args[-1] == "":
                    args.pop()
                return args, index + 1
        elif char == "," and depth == 1:
            args.append(code[start:index].strip())
            start = index + 1
        index += 1
    while args and args[-1] == "":
        args.pop()
    return args, index


def find_binding(code, name, before):
    pattern = re.compile(BINDING_RE_TEMPLATE.format(name=re.escape(name)))
    found = None
    for match in pattern.finditer(mask_code(code), 0, before):
        found = match.end() - 1
    if found is None or found >= len(code) or code[found] != "{":
        return None
    try:
        keys, spread, _end = parse_object(code, found)
    except ParseError:
        return None
    return keys, spread


def object_from_text(text):
    index = skip_ws_comments(text, 0)
    if index >= len(text) or text[index] != "{":
        return None
    try:
        return parse_object(text, index)
    except ParseError:
        return None


def script_is_js(attrs):
    match = TYPE_RE.search(attrs or "")
    if not match:
        return True
    kind = match.group(2).strip().lower()
    if kind in {"module", "text/javascript", "application/javascript", "text/ecmascript", "application/ecmascript"}:
        return True
    return "javascript" in kind or "typescript" in kind or kind.endswith("/ts")


def iter_scripts(html):
    for match in SCRIPT_RE.finditer(html):
        attrs = match.group(1) or ""
        body = match.group(2) or ""
        src_match = SRC_RE.search(attrs)
        src = src_match.group(2).strip() if src_match else ""
        line = line_of(html, match.start(2))
        if script_is_js(attrs):
            yield {"kind": "js", "body": body, "src": src, "line": line}
        else:
            yield {"kind": "other", "body": body, "src": src, "line": line}


def markup_without_js(html):
    pieces = []
    cursor = 0
    for match in SCRIPT_RE.finditer(html):
        pieces.append(html[cursor:match.start()])
        if not script_is_js(match.group(1) or ""):
            pieces.append(match.group(2) or "")
        cursor = match.end()
    pieces.append(html[cursor:])
    return "".join(pieces)


def count_mentions(text):
    folded = text.lower()
    return {
        "document": folded.count("document.modelcontext"),
        "legacy": folded.count("navigator.modelcontext"),
    }


def looks_agentic(text, url=""):
    haystack = f"{text}\n{url}".lower()
    if any(marker in haystack for marker in AGENTIC_MARKERS):
        return True
    host = (urlsplit(url).hostname or "").lower()
    if host.startswith("mcp.") or "webmcp" in host or "x402" in host:
        return True
    return False


def make_finding(severity, code, message, path, line, **extra):
    finding = {
        "severity": severity,
        "code": code,
        "message": message,
        "path": path,
        "line": line,
        "spec": list(SPECS),
    }
    finding.update(extra)
    return finding


def check_hints(keys, findings, path, line, label):
    for field, code in (
        ("readOnlyHint", "webmcp.missing_read_only_hint"),
        ("consequentialHint", "webmcp.missing_consequential_hint"),
    ):
        if field not in keys:
            findings.append(
                make_finding(
                    "error",
                    code,
                    f"{label} is missing annotations.{field}. The WebMCP report defines it as a boolean hint.",
                    path,
                    line,
                )
            )
            continue
        if not keys[field].strip() in {"true", "false"}:
            findings.append(
                make_finding(
                    "error",
                    "webmcp.hint_not_boolean",
                    f"annotations.{field} must be the boolean literal true or false.",
                    path,
                    line,
                )
            )


def check_tool_object(keys, spread, findings, path, line, source, source_index):
    if "name" not in keys:
        findings.append(make_finding("error", "webmcp.missing_name", "registerTool tool.name is missing. The report rejects an empty name.", path, line))
    elif "name" in keys:
        literal = string_literal(keys["name"])
        if literal is not None and not NAME_RE.fullmatch(literal):
            findings.append(
                make_finding(
                    "error",
                    "webmcp.invalid_name",
                    "tool.name must be 1 to 128 characters and use only ASCII letters, digits, underscore, hyphen, or dot.",
                    path,
                    line,
                )
            )
    if "description" not in keys:
        findings.append(
            make_finding(
                "error",
                "webmcp.missing_description",
                "registerTool tool.description is missing. The report rejects an empty description.",
                path,
                line,
            )
        )
    elif "description" in keys:
        literal = string_literal(keys["description"])
        if literal is not None and literal == "":
            findings.append(
                make_finding(
                    "error",
                    "webmcp.empty_description",
                    "tool.description is an empty string. The report rejects an empty description.",
                    path,
                    line,
                )
            )
    if "inputSchema" not in keys:
        findings.append(
            make_finding(
                "error",
                "webmcp.missing_input_schema",
                "registerTool tool.inputSchema is missing. Pass a JSON Schema object.",
                path,
                line,
            )
        )
    elif "inputSchema" in keys:
        parsed = object_from_text(keys["inputSchema"])
        if parsed is not None and "type" not in parsed[0]:
            findings.append(
                make_finding(
                    "warning",
                    "webmcp.input_schema_type",
                    "inputSchema is an object literal without a type key. Use a JSON Schema object, for example type object.",
                    path,
                    line,
                )
            )
    if "execute" not in keys:
        findings.append(
            make_finding(
                "error",
                "webmcp.missing_execute",
                "registerTool tool.execute is missing. The callback receives the input and { signal }.",
                path,
                line,
            )
        )
    if "annotations" not in keys:
        check_hints({}, findings, path, line, "The tool object")
        return
    parsed = object_from_text(keys["annotations"])
    if parsed is not None:
        check_hints(parsed[0], findings, path, line, "The annotations object")
        return
    raw = keys["annotations"].strip()
    if IDENT_RE.fullmatch(raw):
        bound = find_binding(source, raw, source_index)
        if bound is None:
            check_hints({}, findings, path, line, "annotations was not a local object binding, so")
            return
        check_hints(bound[0], findings, path, line, "The annotations binding")
        return
    findings.append(
        make_finding(
            "error",
            "webmcp.annotations_unreadable",
            "annotations was not an object literal or a local const binding, so readOnlyHint and consequentialHint were not checked.",
            path,
            line,
        )
    )


def check_signal(args, findings, path, line, source, source_index):
    if len(args) < 2 or args[1].strip() == "":
        findings.append(
            make_finding(
                "error",
                "webmcp.missing_abort_signal",
                "registerTool options must be an object with signal. Aborting that AbortSignal unregisters the tool. There is no unregisterTool method.",
                path,
                line,
            )
        )
        return
    parsed = object_from_text(args[1])
    if parsed is not None:
        if "signal" not in parsed[0]:
            findings.append(
                make_finding(
                    "error",
                    "webmcp.missing_abort_signal",
                    "The registerTool options object has no signal property. Pass { signal } from an AbortController.",
                    path,
                    line,
                )
            )
        return
    raw = args[1].strip()
    if IDENT_RE.fullmatch(raw):
        bound = find_binding(source, raw, source_index)
        if bound is not None and "signal" in bound[0]:
            return
    findings.append(
        make_finding(
            "error",
            "webmcp.missing_abort_signal",
            "The second registerTool argument must be an object with signal, or a local object binding that includes signal.",
            path,
            line,
        )
    )


def lint_javascript(code, path, line_base=1, source_for_bindings=None):
    source = source_for_bindings if source_for_bindings is not None else code
    masked = mask_code(code)
    findings = []
    # Map indexes in a script body back to the file. Bindings in the same body use `code`.
    offset = 0
    if source is not code:
        offset = source.find(code)
        if offset < 0:
            offset = 0
    for match in LEGACY_RE.finditer(masked):
        findings.append(
            make_finding(
                "warning",
                "webmcp.legacy_navigator",
                "navigator.modelContext is deprecated. Register with document.modelContext.registerTool(tool, { signal }). "
                "Chrome documents this replacement. Aborting signal unregisters the tool.",
                path,
                line_base + line_of(code, match.start()) - 1,
                migration=MIGRATION_SNIPPET,
            )
        )
    for match in CALL_RE.finditer(masked):
        paren = match.end() - 1
        line = line_base + line_of(code, match.start()) - 1
        try:
            args, _end = split_call_args(code, paren)
        except ParseError:
            findings.append(make_finding("error", "webmcp.call_unreadable", "registerTool arguments could not be read.", path, line))
            continue
        if not args:
            findings.append(make_finding("error", "webmcp.missing_input_schema", "registerTool was called without a tool object.", path, line))
            findings.append(
                make_finding(
                    "error",
                    "webmcp.missing_abort_signal",
                    "registerTool was called without { signal }.",
                    path,
                    line,
                )
            )
            continue
        tool = args[0]
        parsed = object_from_text(tool)
        absolute = offset + paren
        if parsed is not None:
            check_tool_object(parsed[0], parsed[1], findings, path, line, source, absolute)
        elif IDENT_RE.fullmatch(tool.strip()):
            bound = find_binding(source, tool.strip(), absolute)
            if bound is None:
                findings.append(
                    make_finding(
                        "warning",
                        "webmcp.tool_unresolved",
                        f"registerTool tool argument {tool.strip()} is not an object literal or a local const/let/var object. inputSchema and annotations were not checked.",
                        path,
                        line,
                    )
                )
            else:
                check_tool_object(bound[0], bound[1], findings, path, line, source, absolute)
        else:
            findings.append(
                make_finding(
                    "warning",
                    "webmcp.tool_unresolved",
                    "registerTool tool argument is not an object literal or a local object binding. inputSchema and annotations were not checked.",
                    path,
                    line,
                )
            )
        check_signal(args, findings, path, line, source, absolute)
    return {
        "findings": findings,
        "executableDocumentHits": len(DOCUMENT_RE.findall(masked)),
        "executableLegacyHits": len(LEGACY_RE.findall(masked)),
        "executableRegisterCalls": len(CALL_RE.findall(masked)),
    }


def empty_counts():
    return {
        "executableDocumentHits": 0,
        "executableLegacyHits": 0,
        "executableRegisterCalls": 0,
        "markupDocumentMentions": 0,
        "markupLegacyMentions": 0,
    }


def add_counts(total, part):
    for key in ("executableDocumentHits", "executableLegacyHits", "executableRegisterCalls"):
        total[key] += part.get(key, 0)


def lint_document(text, path, is_html, agentic_mode, url=""):
    counts = empty_counts()
    findings = []
    if is_html:
        mentions = count_mentions(markup_without_js(text))
        counts["markupDocumentMentions"] = mentions["document"]
        counts["markupLegacyMentions"] = mentions["legacy"]
        for script in iter_scripts(text):
            if script["kind"] != "js" or not script["body"].strip():
                continue
            part = lint_javascript(script["body"], path, script["line"], source_for_bindings=script["body"])
            add_counts(counts, part)
            findings.extend(part["findings"])
        agentic = looks_agentic(text, url)
    else:
        part = lint_javascript(text, path, 1)
        add_counts(counts, part)
        findings.extend(part["findings"])
        agentic = looks_agentic(text, url)
    if agentic_mode == "true":
        agentic = True
    elif agentic_mode == "false":
        agentic = False
    if agentic and counts["executableRegisterCalls"] == 0 and counts["executableLegacyHits"] == 0:
        findings.append(
            make_finding(
                "warning",
                "webmcp.missing_declaration",
                "No document.modelContext.registerTool registration was found in executable script on this agentic or MCP page. "
                "Paste the 15 line starter. It includes inputSchema, annotations.readOnlyHint, annotations.consequentialHint, and { signal }. "
                f"Optional index: {CONFORMANCE_INDEX}",
                path,
                1,
                starter=STARTER_SNIPPET,
                conformanceIndex=CONFORMANCE_INDEX,
            )
        )
    return findings, counts, agentic


def hash_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def address_blocked(hostname):
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        return f"DNS lookup failed: {exc}"
    ips = []
    for info in infos:
        raw = info[4][0].split("%", 1)[0]
        if raw.startswith("::ffff:"):
            raw = raw.removeprefix("::ffff:")
        try:
            ips.append(ipaddress.ip_address(raw))
        except ValueError:
            return f"Unreadable address {raw}."
    if not ips:
        return "DNS returned no addresses."
    if all(ip.is_loopback for ip in ips):
        return None
    if any(
        ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified or ip.is_loopback
        for ip in ips
    ):
        return "The host resolves to a loopback, private, link-local, or reserved address. This check does not send to that address."
    return None


def guard_url(url):
    parsed = urlsplit(url)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("The URL needs an http or https host.")
    if parsed.username or parsed.password:
        raise UsageError("The URL must not contain userinfo.")
    if parsed.scheme == "http":
        try:
            infos = socket.getaddrinfo(parsed.hostname, None)
        except socket.gaierror as exc:
            raise UsageError(f"DNS lookup failed: {exc}") from exc
        loopback = True
        for info in infos:
            raw = info[4][0].split("%", 1)[0].removeprefix("::ffff:")
            if not ipaddress.ip_address(raw).is_loopback:
                loopback = False
        if not loopback:
            raise UsageError("Public checks use https. HTTP is allowed only for a loopback fixture.")
    blocked = address_blocked(parsed.hostname)
    if blocked:
        raise UsageError(blocked)
    return parsed


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_headers():
    return {
        "User-Agent": USER_AGENT,
        "X-Pilot-QA": "1",
        "Accept-Encoding": "identity",
        "Accept": "text/html,application/xhtml+xml,application/javascript,text/javascript,*/*;q=0.1",
        "Connection": "close",
    }


def http_get(url, timeout, max_bytes):
    guard_url(url)
    current = url
    opener = urllib.request.build_opener(_NoRedirect)
    hops = [url]
    last_error = None
    for _hop in range(6):
        request = urllib.request.Request(current, headers=request_headers(), method="GET")
        try:
            with opener.open(request, timeout=timeout) as response:
                raw = response.read(max_bytes + 1)
                return {
                    "status": response.status,
                    "reason": response.reason or "",
                    "headers": list(response.headers.items()),
                    "body": raw[:max_bytes],
                    "truncated": len(raw) > max_bytes,
                    "url": current,
                    "hops": hops,
                }, None
        except urllib.error.HTTPError as exc:
            pairs = list(exc.headers.items()) if exc.headers else []
            raw = exc.read(max_bytes + 1) if exc.fp else b""
            location = next((value for key, value in pairs if key.lower() == "location"), "")
            if exc.code in {301, 302, 303, 307, 308} and location and len(hops) < 6:
                next_url = urljoin(current, location)
                try:
                    guard_url(next_url)
                except UsageError as err:
                    return None, str(err)
                hops.append(next_url)
                current = next_url
                continue
            return {
                "status": exc.code,
                "reason": exc.reason or "",
                "headers": pairs,
                "body": raw[:max_bytes],
                "truncated": len(raw) > max_bytes,
                "url": current,
                "hops": hops,
            }, None
        except UsageError:
            raise
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
            break
    return None, last_error or "Too many redirects."


def header_value(pairs, name):
    for key, value in pairs:
        if key.lower() == name.lower():
            return value
    return ""


def same_host(left, right):
    a = urlsplit(left)
    b = urlsplit(right)
    return (a.hostname or "").lower() == (b.hostname or "").lower() and (a.port or 0) == (b.port or 0)


def script_skipped(url):
    host = (urlsplit(url).hostname or "").lower()
    return any(host == item or host.endswith("." + item) for item in SKIP_SCRIPT_HOSTS)


def choose_scripts(page_url, html):
    found = []
    for script in iter_scripts(html):
        if script["kind"] != "js" or not script["src"]:
            continue
        if script["src"].startswith(("data:", "javascript:", "blob:")):
            continue
        absolute = urljoin(page_url, script["src"])
        parsed = urlsplit(absolute)
        if parsed.scheme not in {"https", "http"}:
            continue
        if script_skipped(absolute):
            continue
        found.append(absolute)
    unique = []
    seen = set()
    for item in found:
        if item in seen:
            continue
        seen.add(item)
        unique.append(item)
    unique.sort(key=lambda item: (0 if same_host(page_url, item) else 1, item))
    return unique[:MAX_SCRIPTS]


def is_html_response(content_type, body, url):
    if "html" in content_type.lower():
        return True
    if urlsplit(url).path.lower().endswith((".html", ".htm")):
        return True
    sample = body[:200].lstrip().lower()
    return sample.startswith(b"<!doctype html") or sample.startswith(b"<html") or sample.startswith(b"<head") or sample.startswith(b"<script")


def lint_text_target(text, path, agentic_mode, url="", is_html=None):
    if is_html is None:
        is_html = Path(path).suffix.lower() in HTML_SUFFIXES
    findings, counts, agentic = lint_document(text, path, is_html, agentic_mode, url)
    return findings, counts, agentic


def new_report():
    return {
        "checker": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "method": "GET",
        "ok": True,
        "errorCount": 0,
        "warningCount": 0,
        "findings": [],
        "targets": [],
    }


def finalize(report, strict):
    report["errorCount"] = sum(1 for item in report["findings"] if item["severity"] == "error")
    report["warningCount"] = sum(1 for item in report["findings"] if item["severity"] == "warning")
    report["ok"] = report["errorCount"] == 0 and not (strict and report["warningCount"])
    report["strict"] = bool(strict)
    return report


def collect_files(paths):
    files = []
    for raw in paths:
        path = Path(raw)
        if not path.exists():
            raise UsageError(f"Path not found: {raw}")
        if path.is_file():
            files.append(path)
            continue
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if not child.is_file():
                    continue
                if any(part in {"node_modules", ".git", "__pycache__"} for part in child.parts):
                    continue
                if child.suffix.lower() in SCAN_SUFFIXES:
                    files.append(child)
            continue
        raise UsageError(f"Path is not a file or directory: {raw}")
    return files


def lint_files(paths, agentic_mode):
    report = new_report()
    for path in collect_files(paths):
        text = path.read_text(encoding="utf-8")
        is_html = path.suffix.lower() in HTML_SUFFIXES
        findings, counts, agentic = lint_text_target(text, str(path), agentic_mode, is_html=is_html)
        payload = path.read_bytes()
        report["targets"].append(
            {
                "kind": "file",
                "path": str(path),
                "bytes": len(payload),
                "sha256": hash_bytes(payload),
                "agentic": agentic,
                "html": is_html,
                **counts,
            }
        )
        report["findings"].extend(findings)
    return report


def lint_url(url, timeout, agentic_mode, max_bytes=MAX_BODY):
    report = new_report()
    http, error = http_get(url, timeout, max_bytes)
    if error or http is None:
        raise UsageError(error or "GET failed")
    content_type = header_value(http["headers"], "content-type")
    text = http["body"].decode("utf-8", "replace")
    is_html = is_html_response(content_type, http["body"], http["url"])
    findings, counts, agentic = lint_text_target(text, http["url"], agentic_mode, url=http["url"], is_html=is_html)
    if http["truncated"]:
        findings.append(
            make_finding(
                "warning",
                "webmcp.truncated",
                f"The response body was longer than {max_bytes} bytes. Only the first {max_bytes} bytes were scanned.",
                http["url"],
                1,
            )
        )
    scripts = []
    if is_html and http["status"] and http["status"] < 400:
        for script_url in choose_scripts(http["url"], text):
            try:
                script_http, script_error = http_get(script_url, timeout, MAX_SCRIPT_BYTES)
            except UsageError as exc:
                scripts.append({"url": script_url, "error": str(exc), "executableRegisterCalls": 0})
                continue
            if script_error or script_http is None:
                scripts.append({"url": script_url, "error": script_error or "GET failed", "executableRegisterCalls": 0})
                continue
            script_type = header_value(script_http["headers"], "content-type")
            script_text = script_http["body"].decode("utf-8", "replace")
            part = lint_javascript(script_text, script_http["url"], 1)
            add_counts(counts, part)
            findings.extend(part["findings"])
            scripts.append(
                {
                    "url": script_http["url"],
                    "requestedUrl": script_url,
                    "status": script_http["status"],
                    "bytes": len(script_http["body"]),
                    "sha256": hash_bytes(script_http["body"]),
                    "contentType": script_type,
                    "truncated": script_http["truncated"],
                    "executableDocumentHits": part["executableDocumentHits"],
                    "executableLegacyHits": part["executableLegacyHits"],
                    "executableRegisterCalls": part["executableRegisterCalls"],
                }
            )
        if counts["executableRegisterCalls"] or counts["executableLegacyHits"]:
            findings = [item for item in findings if item["code"] != "webmcp.missing_declaration"]
    target = {
        "kind": "url",
        "requestedUrl": url,
        "finalUrl": http["url"],
        "hops": http["hops"],
        "status": http["status"],
        "bytes": len(http["body"]),
        "sha256": hash_bytes(http["body"]),
        "truncated": http["truncated"],
        "contentType": content_type,
        "agentic": agentic if agentic_mode != "false" else False,
        "html": is_html,
        "scripts": scripts,
        **counts,
    }
    if agentic_mode == "true":
        target["agentic"] = True
    report["targets"].append(target)
    report["findings"].extend(findings)
    return report


def classify_target(target):
    document_hits = target.get("executableDocumentHits", 0)
    legacy_hits = target.get("executableLegacyHits", 0)
    if document_hits and legacy_hits:
        return "document.modelContext", True
    if document_hits:
        return "document.modelContext", False
    if legacy_hits:
        return "navigator.modelContext", False
    return "absent", False


def format_human(report):
    lines = [
        f"{CHECKER} {VERSION}",
        f"contact: {CONTACT}",
        f"targets: {len(report['targets'])}",
        f"errors: {report['errorCount']}",
        f"warnings: {report['warningCount']}",
        "",
    ]
    if not report["findings"]:
        lines.append("No findings.")
    for finding in report["findings"]:
        lines.append(f"{finding['severity']} {finding['code']} {finding['path']}:{finding['line']}")
        lines.append(finding["message"])
        if finding.get("migration"):
            lines.append("migration:")
            lines.append(finding["migration"])
        if finding.get("starter"):
            lines.append("starter:")
            lines.append(finding["starter"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def format_annotation(finding):
    message = finding["message"]
    if finding.get("migration"):
        message += "\n" + finding["migration"]
    if finding.get("starter"):
        message += "\n" + finding["starter"]

    def escape(value):
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")

    level = "warning" if finding["severity"] == "warning" else "error"
    title = escape(finding["code"])
    return f"::{level} title={title}::{escape(message)}"


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write("json<<WEBMCP_LINT_JSON\n")
        handle.write(payload)
        if not payload.endswith("\n"):
            handle.write("\n")
        handle.write("WEBMCP_LINT_JSON\n")


def split_list(value):
    if not value:
        return []
    parts = []
    for line in str(value).replace(",", "\n").splitlines():
        item = line.strip()
        if item:
            parts.append(item)
    return parts


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="webmcp_lint.py", description=f"Unpaid read-only WebMCP lint. Contact: {CONTACT}")
    parser.add_argument("--path", action="append", default=[])
    parser.add_argument("--url", default="")
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--annotations", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--agentic", action="store_true")
    parser.add_argument("--no-agentic", action="store_true")
    parser.add_argument("--from-env", action="store_true")
    args = parser.parse_args(argv)
    if args.from_env:
        if not args.path:
            args.path = split_list(os.environ.get("INPUT_PATHS", ""))
        args.url = args.url or os.environ.get("INPUT_URL", "")
        if args.timeout is None and os.environ.get("INPUT_TIMEOUT_SECONDS"):
            args.timeout = float(os.environ["INPUT_TIMEOUT_SECONDS"])
        if os.environ.get("INPUT_STRICT", "").strip().lower() in {"1", "true", "yes"}:
            args.strict = True
        mode = os.environ.get("INPUT_AGENTIC", "auto").strip().lower()
        if mode in {"1", "true", "yes"}:
            args.agentic = True
        elif mode in {"0", "false", "no"}:
            args.no_agentic = True
        args.annotations = True
    if args.timeout is None:
        args.timeout = 20
    if args.agentic and args.no_agentic:
        raise UsageError("Pass only one of --agentic or --no-agentic.")
    return args


def agentic_mode(args):
    if args.agentic:
        return "true"
    if args.no_agentic:
        return "false"
    return "auto"


def emit(report, as_json, annotations):
    if as_json:
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(format_human(report))
    if annotations:
        for finding in report["findings"]:
            sys.stderr.write(format_annotation(finding) + "\n")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parse_args(argv)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    if not args.path and not args.url:
        sys.stderr.write(f"Pass --path or --url. Contact: {CONTACT}\n")
        return 2
    mode = agentic_mode(args)
    try:
        if args.path and args.url:
            report = lint_files(args.path, mode)
            remote = lint_url(args.url, args.timeout, mode)
            report["findings"].extend(remote["findings"])
            report["targets"].extend(remote["targets"])
        elif args.url:
            report = lint_url(args.url, args.timeout, mode)
        else:
            report = lint_files(args.path, mode)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except OSError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    finalize(report, args.strict)
    github = args.from_env or os.environ.get("GITHUB_ACTIONS") == "true"
    emit(report, args.json, args.annotations or github)
    if github:
        write_github_output(report)
    if not report["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
