#!/usr/bin/env python3
"""Unpaid read-only conformance index for public agent protocols.

GET, HEAD, and OPTIONS only. Every request sends X-Pilot-QA: 1 and
User-Agent: NeomorphicConformanceIndex/1.0 (contact@neomorphic.io).
Contact: contact@neomorphic.io. License: MIT.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import ipaddress
import json
import re
import shlex
import socket
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urljoin, urlsplit

CHECKER = "NeomorphicConformanceIndex"
VERSION = "1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} ({CONTACT})"
ARTIFACT = "2026-12-03-v3"
BASELINE_ARTIFACT = "2026-12-02"
PRIOR_ARTIFACT = "2026-12-03"
RESEARCH_METHOD = "x-twitter-agentic-research v1.4"
MARKDOWN_NAME = "INDEX-2026-12-03-V3.md"
UNITS_URL = "https://neomorphic.io/commons/units.json"
ORIGIN = "https://example.com"
LINE_PASS_MAX = 6500
LINE_WARN_MAX = 8190
TAG_CAP = 5
HEADER_CAP = 131072
MAX_REDIRECTS = 3
BADGE_HOST_LIMIT = 40
RECONSTRUCTED_PREFIX = b"PAYMENT-REQUIRED: "
PROTOCOLS = ("x402", "mcp", "a2a", "storefront")
STORE_PATHS = ("/auth.md", "/AUTH.md", "/billing.md", "/BILLING.md", "/llms.txt")
REDIRECTS = {301, 302, 303, 307, 308}
PARKED_MARKERS = (
    b"this domain is parked",
    b"domain is for sale",
    b"buy this domain",
    b"this webpage is parked",
    b"sedoparking",
    b"hugedomains.com",
    b"parkingcrew",
    b"domainparking",
)
HTML_RE = re.compile(br"(?is)^\s*(?:<!doctype html|<html)\b")
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}
UNIT_BY_FINDING = {
    "payment_required_line_over_limit": "payment-required-header-too-large",
    "payment_required_reconstructed_line_over_limit": "payment-required-header-too-large",
    "payment_required_value_over_limit": "payment-required-header-too-large",
    "header_line_over_limit": "und_err_headers_overflow",
    "response_header_block_over_limit": "und_err_headers_overflow",
    "header_block_over_8190": "und_err_headers_overflow",
    "cors_expose_headers_missing": "cors-payment-headers-not-exposed",
    "tags_over_cap": "resource-tags-over-5",
    "tags_not_array": "resource-tags-over-5",
    "registry_not_latest": "search-returns-superseded-versions",
    "mcp_not_found": "mcp-mount-failed",
    "legacy_agent_json_missing": "agent-card-legacy-path",
}
RELATED_UNIT = {
    "cors_expose_headers_missing": "expose-headers-omit-payment",
}
HERE = Path(__file__).resolve().parent


class UsageError(Exception):
    """The command line or a target cannot be used."""


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def scrub_text(value):
    return (
        str(value)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("abuse" + "@", CONTACT)
    )


def scrub(value):
    if isinstance(value, str):
        return scrub_text(value)
    if isinstance(value, list):
        return [scrub(item) for item in value]
    if isinstance(value, dict):
        return {scrub(key) if isinstance(key, str) else key: scrub(item) for key, item in value.items()}
    return value


def ascii_text(value, limit=160):
    chars = []
    for char in str(value or ""):
        if char in "\r\n\t":
            chars.append(" ")
        elif 32 <= ord(char) < 127:
            chars.append(char)
        else:
            chars.append("?")
    return "".join(chars)[:limit]


def size_band(size):
    if size > LINE_WARN_MAX:
        return "FAIL"
    if size > LINE_PASS_MAX:
        return "WARN"
    return "PASS"


def idna_host(hostname):
    return hostname.encode("idna").decode("ascii")


def lookup_ips(hostname):
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise UsageError("DNS lookup failed") from exc
    ips = []
    for info in infos:
        raw = info[4][0].split("%", 1)[0]
        if raw.startswith("::ffff:"):
            raw = raw.removeprefix("::ffff:")
        try:
            ips.append(ipaddress.ip_address(raw))
        except ValueError as exc:
            raise UsageError("DNS returned an unreadable address") from exc
    if not ips:
        raise UsageError("DNS returned no addresses")
    return ips


def ip_is_public(ip):
    if hasattr(ip, "is_global"):
        return bool(ip.is_global)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def guard_url(url, allow_loopback, allow_http):
    if not isinstance(url, str) or len(url) > 2048:
        raise UsageError("URL length is not usable")
    try:
        parsed = urlsplit(url)
        parsed.port
    except ValueError as exc:
        raise UsageError("URL host or port is not usable") from exc
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("URL needs an http or https host")
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
        raise UsageError("URL must not contain credentials or a fragment")
    for key, _value in parse_qsl(parsed.query, keep_blank_values=True):
        if key.lower() in CREDENTIAL_QUERY_KEYS:
            raise UsageError("URL must not contain credentials")
    ips = lookup_ips(parsed.hostname)
    loopback = all(ip.is_loopback for ip in ips)
    if parsed.scheme == "http" and not (allow_http or (allow_loopback and loopback)):
        raise UsageError("public probes use https")
    for ip in ips:
        if ip.is_loopback and allow_loopback:
            continue
        if ip_is_public(ip):
            continue
        raise UsageError("The host resolves to a non-public address. This probe does not connect.")
    return parsed


def host_header(parsed):
    host = idna_host(parsed.hostname)
    if ":" in host:
        host = f"[{host}]"
    if parsed.port:
        return f"{host}:{parsed.port}"
    return host


def request_target(parsed):
    path = parsed.path or "/"
    if parsed.query:
        return f"{path}?{parsed.query}"
    return path


def build_request(method, parsed):
    if method not in {"GET", "HEAD", "OPTIONS"}:
        raise UsageError("method must be GET, HEAD, or OPTIONS")
    lines = "\r\n".join(
        [
            f"{method} {request_target(parsed)} HTTP/1.1",
            f"Host: {host_header(parsed)}",
            f"User-Agent: {USER_AGENT}",
            "X-Pilot-QA: 1",
            "Accept: application/json, text/event-stream, text/plain, text/markdown, */*;q=0.1",
            "Accept-Encoding: identity",
            f"Origin: {ORIGIN}",
            "Connection: close",
        ]
    )
    return (lines + "\r\n\r\n").encode("ascii")


def read_headers(sock, buf):
    while b"\r\n\r\n" not in buf:
        if len(buf) > HEADER_CAP:
            raise UsageError("response header block exceeded 131072 bytes")
        chunk = sock.recv(8192)
        if not chunk:
            break
        buf += chunk
    marker = buf.find(b"\r\n\r\n")
    if marker < 0:
        raise UsageError("connection closed before headers")
    header = buf[: marker + 4]
    return header, buf[marker + 4 :]


def split_header(header):
    core = header[:-4] if header.endswith(b"\r\n\r\n") else header
    lines = core.split(b"\r\n")
    if not lines or not lines[0]:
        raise UsageError("response status line is missing")
    return lines[0], lines[1:]


def parse_status(status_line):
    text = status_line.decode("latin-1", "replace")
    parts = text.split(" ", 2)
    if len(parts) < 2 or not parts[1].isdigit():
        raise UsageError("response status line is not HTTP")
    reason = parts[2] if len(parts) > 2 else ""
    return int(parts[1]), reason


def header_map(field_lines):
    found = {}
    order = []
    for line in field_lines:
        if b":" not in line:
            continue
        name, raw_value = line.split(b":", 1)
        if raw_value.startswith(b" "):
            raw_value = raw_value[1:]
        key = name.decode("latin-1", "replace").lower()
        value = raw_value.decode("latin-1", "replace")
        order.append((key, value, line))
        if key in found:
            found[key] = found[key] + ", " + value
        else:
            found[key] = value
    return found, order


def content_type_of(headers):
    raw = headers.get("content-type")
    if not raw:
        return ""
    return ascii_text(raw.split(";", 1)[0].strip().lower(), 80)


def dead_host_reason(headers, body):
    vercel = str((headers or {}).get("x-vercel-error") or "")
    if "deployment_disabled" in vercel.lower():
        return "x-vercel-error DEPLOYMENT_DISABLED"
    sample = (body or b"")[:12000].lower()
    if not sample:
        return None
    html = b"<html" in sample or b"<!doctype" in sample or b"sedoparking" in sample
    if not html:
        return None
    for marker in PARKED_MARKERS:
        if marker in sample:
            return "parked domain"
    return None


def read_exact(sock, buf, need, max_body):
    truncated = need > max_body
    target = min(need, max_body)
    while len(buf) < target:
        chunk = sock.recv(8192)
        if not chunk:
            return bytes(buf), True, True
        buf += chunk
    return bytes(buf[:target]), truncated, False


def read_until_close(sock, buf, max_body):
    truncated = False
    try:
        while len(buf) <= max_body:
            chunk = sock.recv(8192)
            if not chunk:
                return bytes(buf[:max_body]), truncated, False
            buf += chunk
            if len(buf) > max_body:
                truncated = True
                return bytes(buf[:max_body]), truncated, False
    except (TimeoutError, socket.timeout):
        return bytes(buf[:max_body]), True, True
    return bytes(buf[:max_body]), truncated, False


def read_chunked(sock, buf, max_body):
    out = bytearray()
    truncated = False
    try:
        while True:
            while b"\r\n" not in buf:
                chunk = sock.recv(8192)
                if not chunk:
                    return bytes(out), truncated, True
                buf += chunk
            line, buf = buf.split(b"\r\n", 1)
            token = line.split(b";", 1)[0].strip()
            try:
                size = int(token or b"0", 16)
            except ValueError:
                return bytes(out), truncated, True
            if size == 0:
                return bytes(out), truncated, False
            if len(out) >= max_body:
                return bytes(out), True, False
            take = size
            if len(out) + take > max_body:
                take = max_body - len(out)
                truncated = True
            while len(buf) < take:
                chunk = sock.recv(8192)
                if not chunk:
                    return bytes(out), True, True
                buf += chunk
            out += buf[:take]
            buf = buf[take:]
            if truncated:
                return bytes(out), True, False
            while len(buf) < 2:
                chunk = sock.recv(8192)
                if not chunk:
                    return bytes(out), truncated, True
                buf += chunk
            if not buf.startswith(b"\r\n"):
                return bytes(out), truncated, True
            buf = buf[2:]
    except (TimeoutError, socket.timeout):
        return bytes(out), True, True


def read_body(sock, buf, headers, max_body, method):
    if method == "HEAD":
        return b"", False, False
    encoding = (headers.get("transfer-encoding") or "").lower()
    if "chunked" in encoding:
        return read_chunked(sock, buf, max_body)
    length = headers.get("content-length")
    if length is not None and length.strip().isdigit():
        return read_exact(sock, buf, int(length.strip()), max_body)
    return read_until_close(sock, buf, max_body)


def blank_wire(url, method, started):
    return {
        "url": url,
        "final_url": url,
        "method": method,
        "status": None,
        "reason": "",
        "error": None,
        "header_block": b"",
        "field_lines": [],
        "headers": {},
        "body": b"",
        "body_truncated": False,
        "body_incomplete": False,
        "redirect_hops": 0,
        "elapsed_ms": int((time.monotonic() - started) * 1000),
    }


def fetch_once(method, url, timeout, max_body, allow_loopback, allow_http):
    started = time.monotonic()
    wire = blank_wire(url, method, started)
    sock = None
    try:
        if method not in {"GET", "HEAD", "OPTIONS"}:
            raise UsageError("method must be GET, HEAD, or OPTIONS")
        parsed = guard_url(url, allow_loopback, allow_http)
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        sock = socket.create_connection((idna_host(parsed.hostname), port), timeout=timeout)
        sock.settimeout(timeout)
        if parsed.scheme == "https":
            context = ssl.create_default_context()
            sock = context.wrap_socket(sock, server_hostname=idna_host(parsed.hostname))
            sock.settimeout(timeout)
        sock.sendall(build_request(method, parsed))
        buf = b""
        while True:
            header, buf = read_headers(sock, buf)
            status_line, field_lines = split_header(header)
            status, reason = parse_status(status_line)
            if status == 100:
                continue
            break
        headers, _order = header_map(field_lines)
        try:
            body, truncated, incomplete = read_body(sock, buf, headers, max_body, method)
        except (TimeoutError, socket.timeout):
            body, truncated, incomplete = b"", True, True
        wire.update(
            {
                "status": status,
                "reason": ascii_text(reason, 80),
                "header_block": header,
                "field_lines": field_lines,
                "headers": headers,
                "body": body,
                "body_truncated": truncated,
                "body_incomplete": incomplete,
            }
        )
    except UsageError as exc:
        wire["error"] = ascii_text(exc, 180)
    except (TimeoutError, socket.timeout):
        wire["error"] = "timed out"
    except ssl.SSLError:
        wire["error"] = "TLS certificate verification failed"
    except ConnectionRefusedError:
        wire["error"] = "connection refused"
    except OSError as exc:
        wire["error"] = ascii_text(f"{type(exc).__name__}: {exc}", 180)
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        wire["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    return wire


def fetch(method, url, timeout, max_body, allow_loopback, allow_http, follow):
    current = url
    seen = []
    hops = 0
    while True:
        if current in seen:
            wire = blank_wire(current, method, time.monotonic())
            wire["error"] = "redirect loop"
            wire["redirect_hops"] = hops
            return wire
        seen.append(current)
        wire = fetch_once(method, current, timeout, max_body, allow_loopback, allow_http)
        wire["url"] = url
        wire["final_url"] = current
        wire["redirect_hops"] = hops
        location = (wire["headers"].get("location") or "").strip()
        if not follow or wire["error"] or wire["status"] not in REDIRECTS or not location:
            if follow and wire["status"] in REDIRECTS and hops >= MAX_REDIRECTS and location:
                wire["error"] = "redirect limit"
            return wire
        if hops >= MAX_REDIRECTS:
            wire["error"] = "redirect limit"
            return wire
        nxt = urljoin(current, location)
        try:
            guard_url(nxt, allow_loopback, allow_http)
        except UsageError as exc:
            wire["error"] = ascii_text(exc, 180)
            return wire
        current = nxt
        hops += 1


class HostPacer:
    def __init__(self, interval):
        self.interval = interval
        self._lock = threading.Lock()
        self._next = {}

    def wait(self, host):
        if self.interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next.get(host, now))
            self._next[host] = start + self.interval
            delay = start - now
        if delay > 0:
            time.sleep(delay)


def payment_line(field_lines):
    found = [line for line in field_lines if line.lower().startswith(b"payment-required:")]
    if not found:
        return None
    return max(found, key=len)


def payment_value(line):
    raw = line.split(b":", 1)[1]
    if raw.startswith(b" "):
        raw = raw[1:]
    return raw


def decode_payment_document(value):
    text = value.decode("utf-8").strip().lstrip("\ufeff")
    if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
        text = text[1:-1]
    if not text:
        raise ValueError("empty")
    if text.startswith("{"):
        parsed = json.loads(text)
    else:
        padded = text.replace("-", "+").replace("_", "/")
        padded += "=" * ((4 - len(padded) % 4) % 4)
        decoded = base64.b64decode(padded, validate=True)
        parsed = json.loads(decoded.decode("utf-8").lstrip("\ufeff").strip())
    if not isinstance(parsed, dict):
        raise ValueError("not an object")
    return parsed


def tags_from_document(parsed):
    resource = parsed.get("resource") if isinstance(parsed, dict) else None
    if isinstance(resource, dict) and "tags" in resource:
        return resource.get("tags"), True
    return None, False


def bazaar_header_ready_value(parsed):
    """True when the decoded PAYMENT-REQUIRED object carries bazaar info and schema.

    Both values must be objects. A 402 body is not an input to this check.
    """
    if not isinstance(parsed, dict):
        return False
    extensions = parsed.get("extensions")
    if not isinstance(extensions, dict):
        return False
    bazaar = extensions.get("bazaar")
    if not isinstance(bazaar, dict):
        return False
    return isinstance(bazaar.get("info"), dict) and isinstance(bazaar.get("schema"), dict)


def tags_from_body(body):
    stripped = (body or b"").lstrip()
    if not stripped.startswith(b"{") and not stripped.startswith(b"["):
        return None, False
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return None, False
    if isinstance(parsed, dict):
        resource = parsed.get("resource")
        if isinstance(resource, dict) and "tags" in resource:
            return resource.get("tags"), True
    return None, False


def expose_missing(value):
    if value is None:
        return ["PAYMENT-REQUIRED", "PAYMENT-RESPONSE"], False
    names = []
    for part in str(value).split(","):
        item = part.strip().strip('"').strip()
        if item:
            names.append(item)
    lowered = {name.lower() for name in names}
    missing = [name for name in ("PAYMENT-REQUIRED", "PAYMENT-RESPONSE") if name.lower() not in lowered]
    return missing, "*" in lowered


def finding(severity, code, message):
    return {"severity": severity, "code": code, "message": message, "unit_id": None, "unit_code": None}


def add_size(findings, line_bytes, over_code, near_code, what):
    if line_bytes is None:
        return
    band = size_band(line_bytes)
    if band == "FAIL":
        findings.append(finding(
            "error",
            over_code,
            f"{what} is {line_bytes} bytes, over {LINE_WARN_MAX}.",
        ))
    elif band == "WARN":
        findings.append(finding(
            "warning",
            near_code,
            f"{what} is {line_bytes} bytes, above {LINE_PASS_MAX} and at or under {LINE_WARN_MAX}.",
        ))


def measure(wire):
    header = wire.get("header_block") or b""
    lines = wire.get("field_lines") or []
    line = payment_line(lines)
    line_bytes = len(line) + 2 if line is not None else None
    value = payment_value(line) if line is not None else b""
    reconstructed = len(RECONSTRUCTED_PREFIX) + len(value) + 2 if line is not None else None
    other = [len(item) + 2 for item in lines if not item.lower().startswith(b"payment-required:")]
    max_other = max(other) if other else 0
    max_line = max([line_bytes or 0, max_other])
    body = wire.get("body") or b""
    tags = None
    tags_checked = False
    decode_error = None
    bazaar_header_ready = None
    if line is not None:
        try:
            document = decode_payment_document(value)
            tags, tags_checked = tags_from_document(document)
            if wire.get("status") == 402:
                bazaar_header_ready = bazaar_header_ready_value(document)
        except (ValueError, UnicodeError, binascii.Error, RecursionError):
            decode_error = "undecodable"
            if wire.get("status") == 402:
                bazaar_header_ready = False
    elif wire.get("status") == 402:
        tags, tags_checked = tags_from_body(body)
        bazaar_header_ready = False
    scope = "prefix" if wire.get("body_truncated") or wire.get("body_incomplete") else "full"
    if wire.get("error") and wire.get("status") is None:
        scope = None
    return {
        "status": wire.get("status"),
        "reason": wire.get("reason") or "",
        "error": wire.get("error"),
        "final_url": wire.get("final_url"),
        "method": wire.get("method"),
        "elapsed_ms": wire.get("elapsed_ms") or 0,
        "redirect_hops": wire.get("redirect_hops") or 0,
        "header_block_bytes": len(header) if header else (0 if wire.get("status") else None),
        "header_block_sha256": sha256_bytes(header) if header else None,
        "max_header_line_bytes": max_line if wire.get("status") else None,
        "other_header_line_bytes": max_other if wire.get("status") else None,
        "payment_required_line_bytes": line_bytes,
        "payment_required_value_bytes": len(value) if line is not None else None,
        "payment_required_reconstructed_line_bytes": reconstructed,
        "payment_required_line_sha256": sha256_bytes(line + b"\r\n") if line is not None else None,
        "dead_host": dead_host_reason(wire.get("headers") or {}, body),
        "body_bytes": len(body) if wire.get("status") is not None or body else (0 if wire.get("status") is not None else None),
        "body_truncated": bool(wire.get("body_truncated")),
        "body_incomplete": bool(wire.get("body_incomplete")),
        "body_sha256": sha256_bytes(body) if wire.get("status") is not None else None,
        "body_sha256_scope": scope,
        "content_type": content_type_of(wire.get("headers") or {}),
        "expose": (wire.get("headers") or {}).get("access-control-expose-headers"),
        "allow": ascii_text((wire.get("headers") or {}).get("allow") or "", 180),
        "tags": tags,
        "tags_checked": tags_checked,
        "decode_error": decode_error,
        "bazaar_header_ready": bazaar_header_ready,
        "body": body,
    }


def dedupe_findings(findings):
    seen = set()
    output = []
    for item in findings:
        key = (item["code"], item["message"])
        if key in seen:
            continue
        seen.add(key)
        output.append(item)
    return output


def verdict_of(findings):
    severities = {item["severity"] for item in findings}
    if "error" in severities:
        return "FAIL"
    if "warning" in severities:
        return "WARN"
    return "PASS"


def evaluate_transport(measured):
    findings = []
    if measured.get("error") and measured.get("status") is None:
        findings.append(finding("error", "probe_failed", measured["error"]))
    elif measured.get("error"):
        findings.append(finding("error", "probe_failed", measured["error"]))
    if measured.get("body_incomplete"):
        findings.append(finding("warning", "body_incomplete", "The body read ended before a complete entity."))
    return findings


def evaluate_header_budget(measured, ignore_payment_line):
    findings = []
    other = measured.get("other_header_line_bytes")
    if other:
        add_size(
            findings,
            other,
            "header_line_over_limit",
            "header_line_near_limit",
            "The longest response header line other than PAYMENT-REQUIRED",
        )
    block = measured.get("header_block_bytes")
    payment = measured.get("payment_required_line_bytes") or 0
    if block is None:
        return findings
    rest = block - payment if ignore_payment_line else block
    if rest < 0:
        rest = block
    add_size(
        findings,
        rest,
        "response_header_block_over_limit",
        "response_header_block_near_limit",
        "The response header block excluding the PAYMENT-REQUIRED line" if ignore_payment_line else "The response header block",
    )
    return findings


def evaluate_x402(measured):
    findings = evaluate_transport(measured)
    if measured.get("status") is None:
        return findings
    status = measured["status"]
    line_bytes = measured.get("payment_required_line_bytes")
    if status != 402:
        findings.append(finding("error", "http_status", f"HTTP status is {status}. An x402 challenge is HTTP 402."))
    if line_bytes is None and status == 402:
        findings.append(finding("error", "payment_required_absent", "HTTP 402 has no PAYMENT-REQUIRED header line."))
    if line_bytes is not None:
        add_size(
            findings,
            line_bytes,
            "payment_required_line_over_limit",
            "payment_required_line_near_limit",
            "The raw PAYMENT-REQUIRED line",
        )
        reconstructed = measured.get("payment_required_reconstructed_line_bytes")
        if reconstructed is not None and reconstructed != line_bytes:
            add_size(
                findings,
                reconstructed,
                "payment_required_reconstructed_line_over_limit",
                "payment_required_reconstructed_line_near_limit",
                "The reconstructed PAYMENT-REQUIRED line",
            )
        value_bytes = measured.get("payment_required_value_bytes")
        if value_bytes is not None and value_bytes > LINE_WARN_MAX:
            findings.append(finding(
                "error",
                "payment_required_value_over_limit",
                f"The PAYMENT-REQUIRED value is {value_bytes} bytes, over {LINE_WARN_MAX}.",
            ))
        if measured.get("decode_error"):
            findings.append(finding(
                "error",
                "payment_required_undecodable",
                "PAYMENT-REQUIRED did not decode to a JSON object.",
            ))
    if measured.get("tags_checked"):
        tags = measured.get("tags")
        if not isinstance(tags, list):
            findings.append(finding("error", "tags_not_array", "resource.tags is not an array."))
        elif len(tags) > TAG_CAP:
            findings.append(finding(
                "error",
                "tags_over_cap",
                f"resource.tags has {len(tags)} entries. The cap is {TAG_CAP}.",
            ))
    if status == 402 or line_bytes is not None:
        missing, wildcard = expose_missing(measured.get("expose"))
        if missing:
            extra = " A value of * does not name the payment headers." if wildcard else ""
            findings.append(finding(
                "error",
                "cors_expose_headers_missing",
                "Access-Control-Expose-Headers does not name " + " and ".join(missing) + "." + extra,
            ))
    block = measured.get("header_block_bytes")
    if (status == 402 or line_bytes is not None) and block is not None and block > LINE_WARN_MAX:
        findings.append(finding(
            "error",
            "header_block_over_8190",
            f"The response header block is {block} bytes, over {LINE_WARN_MAX}.",
        ))
    findings.extend(evaluate_header_budget(measured, ignore_payment_line=True))
    return findings


def envelope_of(measured):
    ctype = measured.get("content_type") or ""
    body = measured.get("body") or b""
    stripped = body.lstrip()
    if ctype == "text/event-stream" or stripped.startswith(b"event:") or stripped.startswith(b"data:"):
        return "sse", None, None
    parsed = None
    if ctype in {"application/json", "application/problem+json", "text/json"} or stripped.startswith((b"{", b"[")):
        try:
            parsed = json.loads(body.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError):
            parsed = None
    if isinstance(parsed, dict) and "jsonrpc" in parsed:
        version = parsed.get("jsonrpc")
        return "jsonrpc", version if isinstance(version, str) else None, None
    if isinstance(parsed, list):
        return None, None, "batch"
    return None, None, None


def evaluate_mcp(measured, registry, options_measured=None):
    findings = evaluate_transport(measured)
    if measured.get("status") is None:
        return findings, None
    status = measured["status"]
    path = urlsplit(measured.get("final_url") or "").path.lower()
    if status == 404:
        code = "mcp_not_found" if "mcp" in path else "http_not_found"
        findings.append(finding("error", code, f"HTTP status is {status}."))
    elif 500 <= status <= 599:
        findings.append(finding("error", "http_server_error", f"HTTP status is {status}."))
    elif status in {401, 403}:
        findings.append(finding("warning", "auth_required", f"HTTP status is {status}."))
    elif status in {405, 406, 415}:
        findings.append(finding("warning", "method_not_allowed", f"HTTP status is {status} on GET."))
    envelope, version, batch = envelope_of(measured)
    if envelope is None and options_measured and options_measured.get("status") is not None:
        envelope, version, batch = envelope_of(options_measured)
    if batch:
        findings.append(finding("warning", "jsonrpc_batch", "The JSON body is an array. Streamable HTTP uses one JSON-RPC object."))
    elif envelope is None and status not in {404} and not (500 <= status <= 599):
        findings.append(finding("warning", "no_envelope", "GET and OPTIONS did not show a JSON-RPC object or an event-stream body."))
    elif envelope == "jsonrpc" and version != "2.0":
        findings.append(finding("warning", "jsonrpc_version", "The JSON-RPC envelope does not set jsonrpc to 2.0."))
    is_latest = None if not isinstance(registry, dict) else registry.get("is_latest")
    reg_status = None if not isinstance(registry, dict) else registry.get("status")
    if is_latest is False:
        findings.append(finding("warning", "registry_not_latest", "The registry row copied for this target has isLatest false."))
    elif is_latest is not True:
        findings.append(finding("warning", "registry_flag_missing", "The registry row copied for this target has no boolean isLatest true."))
    if isinstance(reg_status, str) and reg_status.lower() not in {"", "active"}:
        findings.append(finding("warning", "registry_status", f"The registry row status is {ascii_text(reg_status, 40)}."))
    findings.extend(evaluate_header_budget(measured, ignore_payment_line=False))
    return findings, envelope


def card_problem(measured):
    ctype = measured.get("content_type") or ""
    body = measured.get("body") or b""
    if "html" in ctype or HTML_RE.match(body or b""):
        return None, "html"
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return None, "not_json"
    if not isinstance(parsed, dict):
        return None, "not_object"
    return parsed, None


def evaluate_a2a(measured):
    findings = evaluate_transport(measured)
    if measured.get("status") is None:
        return findings
    path = urlsplit(measured.get("final_url") or "").path
    legacy = path.rstrip("/").endswith("/.well-known/agent.json")
    status = measured["status"]
    if status != 200:
        if legacy:
            findings.append(finding(
                "error",
                "legacy_agent_json_missing",
                f"/.well-known/agent.json returned HTTP {status}.",
            ))
        else:
            findings.append(finding("error", "http_status", f"HTTP status is {status}."))
    else:
        card, problem = card_problem(measured)
        if problem == "html":
            findings.append(finding("error", "card_not_json", "The card response is HTML."))
        elif problem:
            findings.append(finding("error", "card_not_json", "The card response is not a JSON object."))
        else:
            missing = []
            for field in ("name", "url", "version"):
                value = card.get(field)
                if not isinstance(value, str) or not value.strip():
                    missing.append(field)
            if not isinstance(card.get("capabilities"), dict):
                missing.append("capabilities")
            skills = card.get("skills")
            if not isinstance(skills, list) or not skills:
                missing.append("skills")
            if missing:
                findings.append(finding("error", "missing_field", "Missing " + ", ".join(missing) + "."))
            elif legacy:
                findings.append(finding(
                    "warning",
                    "legacy_agent_json_served",
                    "The card was served from /.well-known/agent.json.",
                ))
    findings.extend(evaluate_header_budget(measured, ignore_payment_line=False))
    return findings


def looks_html(body, ctype):
    if ctype and "html" in ctype.lower():
        return True
    return bool(HTML_RE.match(body or b""))


def document_public(path, wire, measured):
    return {
        "path": path,
        "url": wire.get("final_url"),
        "fetched": True,
        "status": measured.get("status"),
        "content_type": measured.get("content_type") or "",
        "body_bytes": measured.get("body_bytes"),
        "body_truncated": measured.get("body_truncated"),
        "body_sha256": measured.get("body_sha256"),
        "body_sha256_scope": measured.get("body_sha256_scope"),
        "header_block_bytes": measured.get("header_block_bytes"),
        "error": measured.get("error"),
    }


def pair_findings(name, low, high):
    findings = []
    low_status = low.get("status")
    high_status = high.get("status")
    if low.get("error") and low_status is None and high.get("error") and high_status is None:
        findings.append(finding("error", f"{name}_transport", low.get("error") or "transport error"))
        return findings
    if low_status == 200 and high_status == 404:
        findings.append(finding("error", f"{name}_case_mismatch", f"/{name}.md returned HTTP 200 and /{name.upper()}.md returned HTTP 404."))
    elif high_status == 200 and low_status == 404:
        findings.append(finding("error", f"{name}_case_mismatch", f"/{name.upper()}.md returned HTTP 200 and /{name}.md returned HTTP 404."))
    elif low_status == 404 and high_status == 404:
        findings.append(finding("warning", f"{name}_absent", f"Both /{name}.md and /{name.upper()}.md returned HTTP 404."))
    elif (low_status == 200 and high_status in REDIRECTS) or (high_status == 200 and low_status in REDIRECTS):
        findings.append(finding(
            "warning",
            f"{name}_case_redirect",
            f"/{name}.md returned HTTP {low_status} and /{name.upper()}.md returned HTTP {high_status}.",
        ))
    elif low_status != 200 or high_status != 200:
        findings.append(finding(
            "error",
            f"{name}_unreachable",
            f"/{name}.md returned HTTP {low_status} and /{name.upper()}.md returned HTTP {high_status}.",
        ))
    bodies = []
    for measured, label in ((low, f"/{name}.md"), (high, f"/{name.upper()}.md")):
        if measured.get("status") != 200:
            continue
        if measured.get("body_truncated") or measured.get("body_incomplete"):
            findings.append(finding("warning", f"{name}_truncated", f"{label} exceeded the read limit."))
            continue
        if looks_html(measured.get("body") or b"", measured.get("content_type") or ""):
            findings.append(finding("error", f"{name}_html", f"{label} returned HTML."))
            continue
        if not (measured.get("body") or b""):
            findings.append(finding("warning", f"{name}_empty", f"{label} returned an empty body."))
            continue
        bodies.append(measured.get("body_sha256"))
    if len(bodies) == 2 and bodies[0] != bodies[1]:
        findings.append(finding("warning", f"{name}_case_body_differs", f"/{name}.md and /{name.upper()}.md returned different bodies."))
    return findings


def evaluate_llms(measured):
    findings = []
    if measured.get("error") and measured.get("status") is None:
        findings.append(finding("error", "llms_txt_broken", measured["error"]))
        return findings
    if measured.get("error") == "redirect limit" or measured.get("error") == "redirect loop":
        findings.append(finding("error", "llms_txt_broken", measured["error"]))
        return findings
    status = measured.get("status")
    if status != 200:
        findings.append(finding("error", "llms_txt_broken", f"GET /llms.txt returned HTTP {status}."))
        return findings
    body = measured.get("body") or b""
    if measured.get("body_truncated") or measured.get("body_incomplete"):
        findings.append(finding("warning", "llms_txt_truncated", "GET /llms.txt exceeded the read limit."))
    if not body:
        findings.append(finding("error", "llms_txt_empty", "GET /llms.txt returned an empty body."))
        return findings
    if looks_html(body, measured.get("content_type") or ""):
        findings.append(finding("error", "llms_txt_html", "GET /llms.txt returned HTML."))
        return findings
    text = body.decode("utf-8", "replace").lstrip("\ufeff")
    if not any(line.startswith("# ") for line in text.splitlines()):
        findings.append(finding("warning", "llms_txt_missing_h1", "GET /llms.txt returned HTTP 200 and the body has no H1."))
    return findings


def origin_of(url):
    parsed = urlsplit(url)
    host = parsed.hostname
    if host and ":" in host:
        netloc = f"[{host}]"
    else:
        netloc = host or ""
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"
    return f"{parsed.scheme}://{netloc}"


def skipped_document(path, message):
    return {
        "path": path,
        "url": None,
        "fetched": False,
        "status": None,
        "content_type": "",
        "body_bytes": None,
        "body_truncated": False,
        "body_sha256": None,
        "body_sha256_scope": None,
        "header_block_bytes": None,
        "error": message,
    }


def probe_storefront(target, options, pacer):
    origin = origin_of(target["url"])
    host = urlsplit(origin).hostname or ""
    documents = []
    wires = {}
    down = None
    for path in STORE_PATHS:
        if down:
            documents.append(skipped_document(path, "skipped after a transport error on this origin"))
            continue
        pacer.wait(host)
        follow = MAX_REDIRECTS if path == "/llms.txt" else 0
        wire = fetch(
            "GET",
            origin + path,
            options.timeout,
            options.max_body,
            options.allow_loopback,
            options.allow_http,
            follow,
        )
        measured = measure(wire)
        wires[path] = measured
        documents.append(document_public(path, wire, measured))
        if measured.get("status") is None and measured.get("error"):
            down = measured["error"]
    dead_host = None
    for measured in wires.values():
        reason = measured.get("dead_host")
        if reason and "DEPLOYMENT_DISABLED" in reason:
            dead_host = reason
            break
    if dead_host is None:
        dead_host = (wires.get("/llms.txt") or {}).get("dead_host")
    findings = []
    if "/auth.md" in wires and "/AUTH.md" in wires:
        findings.extend(pair_findings("auth", wires["/auth.md"], wires["/AUTH.md"]))
    if "/billing.md" in wires and "/BILLING.md" in wires:
        findings.extend(pair_findings("billing", wires["/billing.md"], wires["/BILLING.md"]))
    if "/llms.txt" in wires:
        findings.extend(evaluate_llms(wires["/llms.txt"]))
    if down and not findings:
        findings.append(finding("error", "probe_failed", down))
    for measured in wires.values():
        findings.extend(evaluate_header_budget(measured, ignore_payment_line=False))
    findings = dedupe_findings(findings)
    elapsed = sum(item.get("elapsed_ms") or 0 for item in wires.values())
    return {
        "documents": documents,
        "findings": findings,
        "status": wires.get("/llms.txt", {}).get("status") if wires else None,
        "elapsed_ms": elapsed,
        "error": down,
        "final_url": origin,
        "header_block_bytes": None,
        "body_bytes": None,
        "body_sha256": None,
        "body_sha256_scope": None,
        "content_type": "",
        "payment_required_line_bytes": None,
        "payment_required_value_bytes": None,
        "payment_required_reconstructed_line_bytes": None,
        "payment_required_line_sha256": None,
        "header_block_sha256": None,
        "max_header_line_bytes": None,
        "redirect_hops": wires.get("/llms.txt", {}).get("redirect_hops") if wires else 0,
        "reason": "",
        "method": "GET",
        "body_truncated": False,
        "tags_count": None,
        "tags_checked": False,
        "envelope": None,
        "dead_host": dead_host,
        "bazaar_header_ready": None,
    }


def public_measured(measured, envelope=None):
    tags = measured.get("tags")
    return {
        "status": measured.get("status"),
        "reason": measured.get("reason") or "",
        "error": measured.get("error"),
        "final_url": measured.get("final_url"),
        "method": measured.get("method") or "GET",
        "elapsed_ms": measured.get("elapsed_ms") or 0,
        "redirect_hops": measured.get("redirect_hops") or 0,
        "header_block_bytes": measured.get("header_block_bytes"),
        "header_block_sha256": measured.get("header_block_sha256"),
        "max_header_line_bytes": measured.get("max_header_line_bytes"),
        "payment_required_line_bytes": measured.get("payment_required_line_bytes"),
        "payment_required_value_bytes": measured.get("payment_required_value_bytes"),
        "payment_required_reconstructed_line_bytes": measured.get("payment_required_reconstructed_line_bytes"),
        "payment_required_line_sha256": measured.get("payment_required_line_sha256"),
        "body_bytes": measured.get("body_bytes"),
        "body_truncated": bool(measured.get("body_truncated")),
        "body_sha256": measured.get("body_sha256"),
        "body_sha256_scope": measured.get("body_sha256_scope"),
        "content_type": measured.get("content_type") or "",
        "tags_count": len(tags) if isinstance(tags, list) else None,
        "tags_checked": bool(measured.get("tags_checked")),
        "envelope": envelope,
        "documents": None,
        "dead_host": measured.get("dead_host"),
        "bazaar_header_ready": measured.get("bazaar_header_ready"),
    }


def probe_target(target, options, pacer):
    fetched_at = utc_now()
    protocol = target["protocol"]
    registry = target.get("registry") if isinstance(target.get("registry"), dict) else None
    host = urlsplit(target["url"]).hostname or ""
    envelope = None
    if protocol == "storefront":
        detail = probe_storefront(target, options, pacer)
        findings = detail.pop("findings")
        row = detail
    else:
        pacer.wait(host)
        follow = 0 if protocol == "x402" else MAX_REDIRECTS
        wire = fetch(
            "GET",
            target["url"],
            options.timeout,
            options.max_body,
            options.allow_loopback,
            options.allow_http,
            follow,
        )
        measured = measure(wire)
        options_measured = None
        if protocol == "mcp" and measured.get("status") is not None and envelope_of(measured)[0] is None:
            pacer.wait(urlsplit(measured.get("final_url") or target["url"]).hostname or host)
            opt = fetch(
                "OPTIONS",
                measured.get("final_url") or target["url"],
                options.timeout,
                options.max_body,
                options.allow_loopback,
                options.allow_http,
                0,
            )
            options_measured = measure(opt)
        if protocol == "x402":
            findings = evaluate_x402(measured)
        elif protocol == "mcp":
            findings, envelope = evaluate_mcp(measured, registry, options_measured)
        else:
            findings = evaluate_a2a(measured)
        row = public_measured(measured, envelope)
    findings = attach_units(findings, options.units_index)
    if protocol != "x402" or row.get("status") != 402:
        row["bazaar_header_ready"] = None
    row.update(
        {
            "id": target.get("id"),
            "protocol": protocol,
            "url": target["url"],
            "fetched_at": fetched_at,
            "verdict": verdict_of(findings),
            "findings": findings,
            "source": target.get("source"),
            "source_detail": target.get("source_detail"),
            "registry_name": None if registry is None else registry.get("name"),
            "registry_version": None if registry is None else registry.get("version"),
            "registry_is_latest": None if registry is None else registry.get("is_latest"),
            "registry_status": None if registry is None else registry.get("status"),
            "registry_remote_type": None if registry is None else registry.get("remote_type"),
        }
    )
    return scrub(row)


def index_units(records):
    by_code = {}
    for record in records or []:
        if not isinstance(record, dict):
            continue
        extensions = record.get("extensions") if isinstance(record.get("extensions"), dict) else {}
        signature = extensions.get("neomorphic:signature") if isinstance(extensions.get("neomorphic:signature"), dict) else {}
        code = signature.get("code")
        if isinstance(code, str) and code:
            by_code.setdefault(code, []).append(record)
    return by_code


def unit_record(by_code, code):
    rows = by_code.get(code) or []
    if len(rows) != 1:
        return None
    record = rows[0]
    extensions = record.get("extensions") if isinstance(record.get("extensions"), dict) else {}
    title = extensions.get("neomorphic:title") if isinstance(extensions.get("neomorphic:title"), str) else ""
    unit_id = record.get("id")
    if not isinstance(unit_id, str) or not unit_id:
        return None
    return {"id": unit_id, "code": code, "title": title}


def attach_units(findings, by_code):
    attached = []
    for item in findings:
        row = dict(item)
        code = UNIT_BY_FINDING.get(item["code"])
        record = unit_record(by_code or {}, code) if code else None
        if record:
            row["unit_id"] = record["id"]
            row["unit_code"] = record["code"]
        attached.append(row)
    return attached


def load_units_file(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    records = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise UsageError("units file does not contain a data array")
    return records


def fetch_units(options, url):
    wire = fetch("GET", url, max(options.timeout, 20), 5_000_000, False, False, 0)
    meta = {
        "url": url,
        "fetched_at": utc_now(),
        "status": wire.get("status"),
        "bytes": len(wire.get("body") or b""),
        "sha256": sha256_bytes(wire.get("body") or b"") if wire.get("status") is not None else None,
        "records": 0,
        "error": wire.get("error"),
        "loaded": False,
    }
    if wire.get("status") != 200 or wire.get("body_truncated") or wire.get("body_incomplete"):
        meta["error"] = meta["error"] or f"units fetch HTTP {wire.get('status')}"
        return [], meta
    try:
        payload = json.loads(wire["body"].decode("utf-8"))
        records = payload.get("data") if isinstance(payload, dict) else None
    except (UnicodeError, ValueError, RecursionError) as exc:
        meta["error"] = ascii_text(exc, 120)
        return [], meta
    if not isinstance(records, list):
        meta["error"] = "units catalog does not contain a data array"
        return [], meta
    meta["records"] = len(records)
    meta["loaded"] = True
    meta["error"] = None
    return records, meta


def load_targets(document):
    if isinstance(document, dict):
        rows = document.get("targets")
    else:
        rows = document
    if not isinstance(rows, list) or not rows:
        raise UsageError("targets file needs a non-empty targets array")
    output = []
    seen = set()
    dropped = 0
    for row in rows:
        if not isinstance(row, dict):
            raise UsageError("each target must be an object")
        protocol = row.get("protocol")
        url = row.get("url")
        if protocol not in PROTOCOLS or not isinstance(url, str) or not url.strip():
            raise UsageError("each target needs a protocol and a url")
        url = url.strip()
        key = (protocol, url)
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        item = dict(row)
        item["url"] = url
        output.append(item)
    return output, dropped


def percent(part, whole):
    if not whole:
        return 0.0
    return round((100.0 * part) / whole, 1)


def count_verdicts(rows):
    counts = {"targets": len(rows), "PASS": 0, "WARN": 0, "FAIL": 0}
    for row in rows:
        verdict = row.get("verdict")
        if verdict in {"PASS", "WARN", "FAIL"}:
            counts[verdict] += 1
    counts["pass_percent"] = percent(counts["PASS"], counts["targets"])
    counts["warn_percent"] = percent(counts["WARN"], counts["targets"])
    counts["fail_percent"] = percent(counts["FAIL"], counts["targets"])
    return counts


def failure_modes(results, units_index):
    modes = {}
    for result in results:
        for item in result.get("findings") or []:
            code = item["code"]
            bucket = modes.setdefault(code, {
                "code": code,
                "count": 0,
                "errors": 0,
                "warnings": 0,
                "unit_id": item.get("unit_id"),
                "unit_code": item.get("unit_code"),
                "example_url": result["url"],
                "example_protocol": result["protocol"],
                "example_registry_name": result.get("registry_name"),
                "message": item.get("message") or "",
            })
            bucket["count"] += 1
            if item["severity"] == "error":
                bucket["errors"] += 1
            else:
                bucket["warnings"] += 1
            if not bucket.get("unit_id") and item.get("unit_id"):
                bucket["unit_id"] = item["unit_id"]
                bucket["unit_code"] = item.get("unit_code")
    related_cache = {}
    output = []
    for bucket in modes.values():
        related_code = RELATED_UNIT.get(bucket["code"])
        related = None
        if related_code:
            if related_code not in related_cache:
                related_cache[related_code] = unit_record(units_index or {}, related_code)
            record = related_cache[related_code]
            if record:
                related = {"id": record["id"], "code": record["code"]}
        bucket["related_unit"] = related
        bucket["fix_command"] = fix_command(bucket)
        output.append(bucket)
    output.sort(key=lambda item: (-item["count"], item["code"]))
    return output


def fix_command(mode):
    url = shlex.quote(mode["example_url"])
    name = shlex.quote(mode.get("example_registry_name") or "server/name")
    protocol = mode["example_protocol"]
    code = mode["code"]
    doctor = (
        "curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && "
        f"python3 x402-doctor.py --json {url}"
    )
    if code in {
        "payment_required_line_over_limit",
        "payment_required_line_near_limit",
        "payment_required_reconstructed_line_over_limit",
        "payment_required_reconstructed_line_near_limit",
        "payment_required_value_over_limit",
        "header_block_over_8190",
        "header_line_over_limit",
        "header_line_near_limit",
        "response_header_block_over_limit",
        "response_header_block_near_limit",
    }:
        return doctor
    if code in {
        "cors_expose_headers_missing",
        "tags_over_cap",
        "tags_not_array",
        "payment_required_absent",
        "payment_required_undecodable",
    }:
        return f"node actions/x402-cors-and-tags-check/bin/check.mjs --url {url} --no-preflight --json"
    if code in {"registry_not_latest", "registry_flag_missing", "registry_status"}:
        return f"python3 actions/mcp-registry-lint/mcp_registry_lint.py --name {name} --json"
    if protocol == "a2a" or code in {"missing_field", "card_not_json", "legacy_agent_json_missing", "legacy_agent_json_served"}:
        return f"python3 actions/a2a-card-lint/a2a_card_lint.py --url {url} --json"
    if protocol == "storefront" or code.startswith("llms_") or code.endswith("_case_mismatch") or code.endswith("_absent") or code.endswith("_html"):
        return f"python3 actions/agent-storefront-lint/agent_storefront_lint.py --url {url} --json"
    if protocol == "mcp":
        return f"python3 actions/mcp-wire-check/mcp_wire_check.py --url {url} --json"
    if protocol == "x402":
        return f"python3 actions/x402-wire-watch/x402_wire_watch.py --urls {url} --json"
    return doctor


def card_is_live(measured):
    if measured.get("dead_host") or measured.get("status") != 200:
        return False
    card, problem = card_problem(measured)
    if problem or not isinstance(card, dict):
        return False
    name = card.get("name")
    skills = card.get("skills")
    if not isinstance(name, str) or not name.strip():
        return False
    if not isinstance(skills, list) or not skills:
        return False
    return True


def sibling_card_url(url):
    return origin_of(url) + "/.well-known/agent-card.json"


def probe_sibling_cards(targets, results, options, pacer):
    summary = {"hosts_checked": 0, "live_cards": 0, "absent": 0}
    known = set()
    for target in targets:
        if isinstance(target.get("url"), str):
            known.add(target["url"].rstrip("/"))
    for row in results:
        if isinstance(row.get("url"), str):
            known.add(row["url"].rstrip("/"))
    pending = []
    seen_hosts = set()
    for target in targets:
        if not target.get("check_sibling_card"):
            continue
        host = (urlsplit(target["url"]).hostname or "").lower()
        if not host or host in seen_hosts:
            continue
        seen_hosts.add(host)
        card_url = sibling_card_url(target["url"])
        if card_url.rstrip("/") in known:
            continue
        pending.append((host, card_url))
    if not pending:
        return summary

    def one(item):
        host, card_url = item
        pacer.wait(host)
        wire = fetch(
            "GET",
            card_url,
            options.timeout,
            options.max_body,
            options.allow_loopback,
            options.allow_http,
            0,
        )
        return card_url, measure(wire)

    workers = max(1, options.concurrency)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, item) for item in pending]
        for future in as_completed(futures):
            card_url, measured = future.result()
            summary["hosts_checked"] += 1
            if not card_is_live(measured):
                summary["absent"] += 1
                continue
            summary["live_cards"] += 1
            target = {
                "id": "a2a-sibling-" + slug_host(urlsplit(card_url).hostname or "host"),
                "protocol": "a2a",
                "url": card_url,
                "source": "sibling /.well-known/agent-card.json",
                "source_detail": "v1.4 sibling card check returned HTTP 200 JSON with a name and a non-empty skills array.",
                "registry": None,
            }
            findings = attach_units(evaluate_a2a(measured), options.units_index)
            row = public_measured(measured, None)
            row.update(
                {
                    "id": target["id"],
                    "protocol": "a2a",
                    "url": card_url,
                    "fetched_at": utc_now(),
                    "verdict": verdict_of(findings),
                    "findings": findings,
                    "source": target["source"],
                    "source_detail": target["source_detail"],
                    "registry_name": None,
                    "registry_version": None,
                    "registry_is_latest": None,
                    "registry_status": None,
                    "registry_remote_type": None,
                }
            )
            results.append(scrub(row))
    return summary


def short_dead_host(row):
    return {
        "id": row.get("id"),
        "protocol": row.get("protocol"),
        "url": row.get("url"),
        "status": row.get("status"),
        "dead_host": row.get("dead_host"),
    }


def load_saved_run(artifact, path=None):
    saved_path = Path(path) if path else HERE / f"index-{artifact}.json"
    if not saved_path.is_file():
        return None
    try:
        payload = json.loads(saved_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None
    counts = payload.get("counts")
    if not isinstance(counts, dict) or "targets" not in counts:
        return None
    urls = []
    for row in payload.get("results") or []:
        if isinstance(row, dict) and isinstance(row.get("url"), str):
            urls.append(row["url"])
    return {
        "artifact": payload.get("artifact") or artifact,
        "counts": counts,
        "urls": urls,
    }


def load_baseline(path=None):
    if path:
        return load_saved_run(BASELINE_ARTIFACT, path)
    return load_saved_run(BASELINE_ARTIFACT)


def bazaar_summary(results):
    rows = [
        row for row in results
        if row.get("protocol") == "x402" and row.get("status") == 402
    ]
    ready = sum(1 for row in rows if row.get("bazaar_header_ready") is True)
    return {
        "http_402": len(rows),
        "ready": ready,
        "not_ready": len(rows) - ready,
        "percent": percent(ready, len(rows)),
    }


def build_report(results, options, units_meta, dropped, started_at):
    ordered = sorted(results, key=lambda row: (PROTOCOLS.index(row["protocol"]), {"FAIL": 0, "WARN": 1, "PASS": 2}.get(row["verdict"], 3), row["url"]))
    by_protocol = {}
    for protocol in PROTOCOLS:
        rows = [row for row in ordered if row["protocol"] == protocol]
        by_protocol[protocol] = count_verdicts(rows)
    modes = failure_modes(ordered, options.units_index)
    prior_runs = []
    for artifact in (BASELINE_ARTIFACT, PRIOR_ARTIFACT):
        saved = load_saved_run(artifact)
        if saved:
            prior_runs.append(saved)
    immediate = prior_runs[-1] if prior_runs else None
    baseline = None
    if immediate:
        after_urls = {row["url"] for row in ordered}
        before_urls = set(immediate.get("urls") or [])
        baseline = {
            "artifact": immediate.get("artifact") or PRIOR_ARTIFACT,
            "counts": immediate.get("counts"),
            "removed_urls": sorted(before_urls - after_urls),
            "added_targets": len(after_urls - before_urls),
        }
    progression = [
        {"artifact": item.get("artifact"), "counts": item.get("counts")}
        for item in prior_runs
    ]
    dead_hosts = list(getattr(options, "filtered_dead_hosts", []) or [])
    sibling = dict(getattr(options, "sibling_summary", None) or {"hosts_checked": 0, "live_cards": 0, "absent": 0})
    return {
        "artifact": ARTIFACT,
        "title": "Live Public Agent Protocol Conformance Index",
        "contact": CONTACT,
        "probe": {
            "methods": ["GET", "HEAD", "OPTIONS"],
            "user_agent": USER_AGENT,
            "qa_header": "X-Pilot-QA: 1",
            "origin": ORIGIN,
            "accept_encoding": "identity",
            "paid": False,
            "post": False,
            "research_method": RESEARCH_METHOD,
            "byte_accounting": [
                "payment_required_line_bytes",
                "payment_required_value_bytes",
                "payment_required_reconstructed_line_bytes",
            ],
            "line_pass_max_bytes": LINE_PASS_MAX,
            "line_warn_max_bytes": LINE_WARN_MAX,
            "header_block_fail_bytes": LINE_WARN_MAX,
            "tag_cap": TAG_CAP,
            "sibling_card_path": "/.well-known/agent-card.json",
            "bazaar_header_ready": "extensions.bazaar info object and schema object inside the PAYMENT-REQUIRED header on HTTP 402",
            "dead_host_filter": "x-vercel-error DEPLOYMENT_DISABLED or a parked-domain body",
            "timeout_seconds": options.timeout,
            "concurrency": options.concurrency,
            "host_interval_seconds": options.host_interval,
            "max_body_bytes": options.max_body,
            "started_at": started_at,
            "finished_at": utc_now(),
        },
        "units_catalog": units_meta,
        "targets_sha256": options.targets_sha256,
        "dropped_duplicates": dropped,
        "filtered_dead_hosts": dead_hosts,
        "sibling_agent_cards": sibling,
        "baseline": baseline,
        "progression": progression,
        "counts": {
            "targets": len(ordered),
            "http_status_observed": sum(row.get("status") is not None for row in ordered),
            "PASS": sum(1 for row in ordered if row["verdict"] == "PASS"),
            "WARN": sum(1 for row in ordered if row["verdict"] == "WARN"),
            "FAIL": sum(1 for row in ordered if row["verdict"] == "FAIL"),
            "by_protocol": by_protocol,
            "bazaar_header_ready": bazaar_summary(ordered),
        },
        "failure_modes": modes,
        "results": ordered,
    }


def cell(value):
    return ascii_text(value, 180).replace("|", "/")


def render_markdown(report):
    counts = report["counts"]
    probe = report["probe"]
    observed = counts.get("http_status_observed", sum(row.get("status") is not None for row in report["results"]))
    lines = [
        "# Live Public Agent Protocol Conformance Index",
        "",
        f"Artifact: {report['artifact']}",
        f"Probe started: {probe['started_at']}",
        f"Probe finished: {probe['finished_at']}",
        f"Contact: {report['contact']}",
        "",
        "This file records one unpaid read-only run. A URL is live here only when the result has an HTTP status from that run. Methods were GET, HEAD, and OPTIONS. No payment was sent and no POST was sent.",
        "",
        f"Requests used `{probe['user_agent']}` and `{probe['qa_header']}`. Method set: GET, HEAD, OPTIONS. Research method: {probe.get('research_method') or RESEARCH_METHOD}.",
        "",
        "Three payment header sizes are stored on every challenge: the raw on-wire line including CRLF, the value bytes after the colon and one space, and the reconstructed line `PAYMENT-REQUIRED: ` plus the value plus CRLF. "
        f"The raw line and the reconstructed line use the same bands: {probe['line_pass_max_bytes']} bytes or fewer PASS, {probe['line_pass_max_bytes'] + 1} through {probe['line_warn_max_bytes']} WARN, above {probe['line_warn_max_bytes']} FAIL. "
        f"A value over {probe['line_warn_max_bytes']} bytes fails. A full header block over {probe['line_warn_max_bytes']} bytes fails. `resource.tags` over {probe.get('tag_cap', TAG_CAP)} fails. "
        "A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or an HTML parked-domain body, is left out of the rates. One sibling GET of `/.well-known/agent-card.json` is recorded for each new host. "
        "`bazaar_header_ready` is true only when an HTTP 402 x402 response has `extensions.bazaar` with both an info object and a schema object inside the PAYMENT-REQUIRED header.",
        "",
        "## Rates",
        "",
        f"Targets: {counts['targets']}. PASS {counts['PASS']} ({percent(counts['PASS'], counts['targets'])}%). WARN {counts['WARN']} ({percent(counts['WARN'], counts['targets'])}%). FAIL {counts['FAIL']} ({percent(counts['FAIL'], counts['targets'])}%).",
        f"HTTP status observed for {observed} targets. Rates use all retained targets, including any transport failures without an HTTP status.",
        "",
        "| Protocol | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for protocol in PROTOCOLS:
        row = counts["by_protocol"][protocol]
        lines.append(
            f"| {protocol} | {row['targets']} | {row['PASS']} | {row['WARN']} | {row['FAIL']} | {row['pass_percent']} | {row['warn_percent']} | {row['fail_percent']} |"
        )
    lines.extend(bazaar_lines(report))
    lines.extend(progression_lines(report))
    lines.extend(fix_score_lines(report))
    catalog = report.get("units_catalog") or {}
    lines.extend([
        "",
        "## Failure modes",
        "",
        f"Unit ids come from {catalog.get('url') or UNITS_URL}. Catalog records: {catalog.get('records', 0)}. Catalog SHA-256: {catalog.get('sha256') or 'unavailable'}. When no record matched, the cell says no catalog unit.",
        "",
        "| Mode | Count | Unit | Related unit | One-line fix |",
        "| --- | ---: | --- | --- | --- |",
    ])
    modes = report.get("failure_modes") or []
    shown = modes[:10]
    if not shown:
        lines.append("| none | 0 | no catalog unit |  |  |")
    for mode in shown:
        unit = mode.get("unit_id") or "no catalog unit"
        related = (mode.get("related_unit") or {}).get("id") or ""
        lines.append(
            f"| {cell(mode['code'])} | {mode['count']} | {cell(unit)} | {cell(related)} | `{mode['fix_command'].replace('`', "'")}` |"
        )
    if modes:
        top = modes[0]
        doctor_url = shlex.quote(top["example_url"])
        lines.extend([
            "",
            "Doctor shim, default method GET:",
            "",
            f"`curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json {doctor_url}`",
        ])
    lines.extend(["", "## Leaderboard", ""])
    for protocol in PROTOCOLS:
        rows = [row for row in report["results"] if row["protocol"] == protocol]
        lines.append(f"### {protocol}")
        lines.append("")
        if protocol == "x402":
            lines.append("| Verdict | HTTP | Line | Value | Reconstructed | Header block | Tags | Bazaar | URL |")
            lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")
            for row in rows:
                tags = row.get("tags_count")
                tags_cell = "" if tags is None else str(tags)
                lines.append(
                    "| {verdict} | {status} | {line} | {value} | {reconstructed} | {block} | {tags} | {bazaar} | {url} |".format(
                        verdict=row["verdict"],
                        status=row.get("status") or "",
                        line=number_cell(row.get("payment_required_line_bytes")),
                        value=number_cell(row.get("payment_required_value_bytes")),
                        reconstructed=number_cell(row.get("payment_required_reconstructed_line_bytes")),
                        block=number_cell(row.get("header_block_bytes")),
                        tags=tags_cell,
                        bazaar=bazaar_cell(row.get("bazaar_header_ready")),
                        url=cell(row["url"]),
                    )
                )
        elif protocol == "mcp":
            lines.append("| Verdict | HTTP | Envelope | isLatest | URL |")
            lines.append("| --- | ---: | --- | --- | --- |")
            for row in rows:
                latest = row.get("registry_is_latest")
                latest_cell = "" if latest is None else str(latest).lower()
                lines.append(
                    f"| {row['verdict']} | {row.get('status') or ''} | {cell(row.get('envelope') or '')} | {latest_cell} | {cell(row['url'])} |"
                )
        elif protocol == "a2a":
            lines.append("| Verdict | HTTP | Header block bytes | URL |")
            lines.append("| --- | ---: | ---: | --- |")
            for row in rows:
                block = row.get("header_block_bytes")
                block_cell = "" if block is None else str(block)
                lines.append(f"| {row['verdict']} | {row.get('status') or ''} | {block_cell} | {cell(row['url'])} |")
        else:
            lines.append("| Verdict | auth.md | AUTH.md | billing.md | BILLING.md | llms.txt | URL |")
            lines.append("| --- | ---: | ---: | ---: | ---: | ---: | --- |")
            for row in rows:
                docs = {item.get("path"): item.get("status") for item in row.get("documents") or []}
                lines.append(
                    "| {verdict} | {a} | {b} | {c} | {d} | {e} | {url} |".format(
                        verdict=row["verdict"],
                        a=docs.get("/auth.md") if docs.get("/auth.md") is not None else "",
                        b=docs.get("/AUTH.md") if docs.get("/AUTH.md") is not None else "",
                        c=docs.get("/billing.md") if docs.get("/billing.md") is not None else "",
                        d=docs.get("/BILLING.md") if docs.get("/BILLING.md") is not None else "",
                        e=docs.get("/llms.txt") if docs.get("/llms.txt") is not None else "",
                        url=cell(row["url"]),
                    )
                )
        lines.append("")
    dead = report.get("filtered_dead_hosts") or []
    sibling = report.get("sibling_agent_cards") or {}
    lines.append(
        f"Dead hosts filtered during this run: {len(dead)}. "
        f"Sibling card checks on hosts that did not already publish `/.well-known/agent-card.json`: {sibling.get('hosts_checked', 0)}. "
        f"Live cards added from those checks: {sibling.get('live_cards', 0)}. Not a card: {sibling.get('absent', 0)}."
    )
    lines.append("")
    lines.append(
        f"Badge files are under `conformance-index/badges/`. The host badges are the {BADGE_HOST_LIMIT} hosts with the most FAIL results, then the most WARN results, then hostname order."
    )
    lines.append("")
    return scrub_text("\n".join(lines))


def number_cell(value):
    if value is None:
        return ""
    return str(value)


def bazaar_cell(value):
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return ""


def bazaar_lines(report):
    summary = (report.get("counts") or {}).get("bazaar_header_ready") or {}
    http_402 = summary.get("http_402", 0)
    ready = summary.get("ready", 0)
    rate = summary.get("percent", percent(ready, http_402))
    return [
        "",
        "## x402 bazaar_header_ready",
        "",
        f"Live HTTP 402 x402 endpoints: {http_402}. "
        f"extensions.bazaar with both an info object and a schema object inside the PAYMENT-REQUIRED header: {ready} ({rate}%). "
        "The check reads that header only. A 402 body does not count. This percentage does not change PASS, WARN, or FAIL.",
        "",
    ]


def protocol_rate_cells(counts, protocol):
    row = {}
    if isinstance(counts, dict):
        by_protocol = counts.get("by_protocol") or {}
        if isinstance(by_protocol, dict):
            row = by_protocol.get(protocol) or {}
    return rate_cells(row)


def rate_cells(counts):
    if not counts:
        return ["", "", "", "", "", "", ""]
    targets = counts.get("targets") or 0
    passes = counts.get("PASS") or 0
    warns = counts.get("WARN") or 0
    fails = counts.get("FAIL") or 0
    return [
        str(targets),
        str(passes),
        str(warns),
        str(fails),
        str(counts.get("pass_percent", percent(passes, targets))),
        str(counts.get("warn_percent", percent(warns, targets))),
        str(counts.get("fail_percent", percent(fails, targets))),
    ]


def progression_lines(report):
    priors = [item for item in (report.get("progression") or []) if isinstance(item, dict) and isinstance(item.get("counts"), dict)]
    if len(priors) < 2:
        return comparison_lines(report)
    runs = list(priors) + [{"artifact": report.get("artifact") or ARTIFACT, "counts": report.get("counts") or {}}]
    baseline = report.get("baseline") or {}
    removed = baseline.get("removed_urls") or []
    added = baseline.get("added_targets")
    lines = [
        "",
        "## Progression",
        "",
        "Three saved runs: `index-2026-12-02.json`, `index-2026-12-03.json`, and this run. "
        "The table counts targets retained by the dead-host filter, including transport failures without an HTTP status.",
    ]
    if baseline:
        lines.append(
            f"URLs in `{baseline.get('artifact')}` that are not in this run: {len(removed)}. "
            f"URLs in this run that were not in `{baseline.get('artifact')}`: {added if added is not None else 0}."
        )
    if removed:
        lines.append("Removed URLs:")
        for url in removed:
            lines.append(f"- {cell(url)}")
    lines.extend([
        "",
        "| Run | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for item in runs:
        lines.append("| " + str(item.get("artifact") or "") + " | " + " | ".join(rate_cells(item.get("counts"))) + " |")
    headers = ["Protocol"]
    for item in runs:
        label = str(item.get("artifact") or "")
        headers.extend([
            f"{label} targets",
            f"{label} PASS",
            f"{label} WARN",
            f"{label} FAIL",
            f"{label} PASS %",
            f"{label} WARN %",
            f"{label} FAIL %",
        ])
    lines.extend([
        "",
        "| " + " | ".join(headers) + " |",
        "| --- | " + " | ".join(["---:"] * (len(headers) - 1)) + " |",
    ])
    for protocol in PROTOCOLS:
        cells = [protocol]
        for item in runs:
            cells.extend(protocol_rate_cells(item.get("counts"), protocol))
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return lines


def comparison_lines(report):
    baseline = report.get("baseline") or None
    if not baseline or not isinstance(baseline.get("counts"), dict):
        return []
    before = baseline["counts"]
    after = report["counts"]
    before_cells = rate_cells(before)
    after_cells = rate_cells(after)
    removed = baseline.get("removed_urls") or []
    added = baseline.get("added_targets")
    lines = [
        "",
        "## Before vs After",
        "",
        f"Before is the {before.get('targets', 140)}-endpoint artifact `index-{baseline.get('artifact', BASELINE_ARTIFACT)}.json`. After is this run.",
        f"URLs in the before artifact that are not in this run: {len(removed)}. URLs in this run that were not in the before artifact: {added if added is not None else 0}.",
    ]
    if removed:
        lines.append("Removed URLs:")
        for url in removed:
            lines.append(f"- {cell(url)}")
    lines.extend([
        "",
        "| Run | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        "| Before " + str(baseline.get("artifact") or BASELINE_ARTIFACT) + " | " + " | ".join(before_cells) + " |",
        "| After " + str(report.get("artifact") or ARTIFACT) + " | " + " | ".join(after_cells) + " |",
        "",
        "| Protocol | Before targets | Before PASS | Before WARN | Before FAIL | Before PASS % | Before WARN % | Before FAIL % | After targets | After PASS | After WARN | After FAIL | After PASS % | After WARN % | After FAIL % |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    before_protocols = before.get("by_protocol") or {}
    after_protocols = after.get("by_protocol") or {}
    for protocol in PROTOCOLS:
        left = before_protocols.get(protocol) or {}
        right = after_protocols.get(protocol) or {}
        lines.append(
            "| {protocol} | {bt} | {bp} | {bw} | {bf} | {bpp} | {bwp} | {bfp} | {at} | {ap} | {aw} | {af} | {app} | {awp} | {afp} |".format(
                protocol=protocol,
                bt=left.get("targets", 0),
                bp=left.get("PASS", 0),
                bw=left.get("WARN", 0),
                bf=left.get("FAIL", 0),
                bpp=left.get("pass_percent", 0.0),
                bwp=left.get("warn_percent", 0.0),
                bfp=left.get("fail_percent", 0.0),
                at=right.get("targets", 0),
                ap=right.get("PASS", 0),
                aw=right.get("WARN", 0),
                af=right.get("FAIL", 0),
                app=right.get("pass_percent", 0.0),
                awp=right.get("warn_percent", 0.0),
                afp=right.get("fail_percent", 0.0),
            )
        )
    lines.append("")
    return lines


def pick_bazaar_url(report):
    rows = [
        row for row in report.get("results") or []
        if row.get("protocol") == "x402"
        and row.get("status") == 402
        and row.get("bazaar_header_ready") is False
    ]
    if rows:
        return rows[0].get("url")
    return None


def pick_example(report, protocol):
    rows = [row for row in report.get("results") or [] if row.get("protocol") == protocol]
    fails = [row for row in rows if row.get("verdict") == "FAIL"]
    chosen = (fails or rows or [None])[0]
    if not chosen:
        return "https://example.com/replace-with-your-route", None
    return chosen.get("url") or "https://example.com/replace-with-your-route", chosen.get("registry_name")


def fix_score_lines(report):
    catalog = report.get("units_catalog") or {}
    records = catalog.get("records")
    if records:
        catalog_text = f"the live {records}-record catalog at {catalog.get('url') or UNITS_URL}"
    else:
        catalog_text = f"the live catalog at {UNITS_URL}"
    x402_url, _name = pick_example(report, "x402")
    bazaar_url = pick_bazaar_url(report) or x402_url
    a2a_url, _name = pick_example(report, "a2a")
    mcp_url, mcp_name = pick_example(report, "mcp")
    store_url, _name = pick_example(report, "storefront")
    registry_name = mcp_name or "server/name"
    commands = [
        "curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json "
        + shlex.quote(x402_url),
        "python3 actions/x402-wire-watch/x402_wire_watch.py --urls " + shlex.quote(x402_url) + " --json",
        "node actions/x402-cors-and-tags-check/bin/check.mjs --url " + shlex.quote(x402_url) + " --no-preflight --json",
        "python3 actions/x402-bazaar-check/x402_bazaar_check.py --urls " + shlex.quote(bazaar_url) + " --json",
        "python3 actions/a2a-card-lint/a2a_card_lint.py --url " + shlex.quote(a2a_url) + " --json",
        "python3 actions/mcp-registry-lint/mcp_registry_lint.py --name " + shlex.quote(registry_name) + " --json",
        "python3 actions/mcp-wire-check/mcp_wire_check.py --url " + shlex.quote(mcp_url) + " --json",
        "python3 actions/agent-storefront-lint/agent_storefront_lint.py --url " + shlex.quote(store_url) + " --json",
        "python3 actions/acp-feed-lint/acp_feed_lint.py --file feed.jsonl --json",
    ]
    lines = [
        "",
        "## Fix Your Score in 1 PR",
        "",
        "Copy one command, change the URL or file to the route you own, and open one pull request with the fix. "
        "The eight actions are public MIT programs in this repository: "
        "`actions/a2a-card-lint`, `actions/acp-feed-lint`, `actions/agent-storefront-lint`, "
        "`actions/mcp-registry-lint`, `actions/mcp-wire-check`, `actions/x402-bazaar-check`, "
        "`actions/x402-cors-and-tags-check`, and `actions/x402-wire-watch`. "
        f"The doctor shim is one unpaid GET. `x402-bazaar-check` reads extensions.bazaar from the unpaid 402 header and does not settle a payment. Commons unit ids come from {catalog_text}.",
        "",
        "```bash",
    ]
    lines.extend(commands)
    lines.extend([
        "```",
        "",
        f"Contact: {report.get('contact') or CONTACT}",
        "",
    ])
    return lines


def badge_color(passes, warns, fails):
    if fails:
        return "red"
    if warns:
        return "yellow"
    if passes:
        return "green"
    return "lightgrey"


def badge_document(label, passes, warns, fails):
    total = passes + warns + fails
    message = f"{passes} pass, {warns} warn, {fails} fail"
    if total == 0:
        message = "no results"
    return {
        "schemaVersion": 1,
        "label": ascii_text(label, 48),
        "message": message,
        "color": badge_color(passes, warns, fails),
    }


def host_of(url):
    return (urlsplit(url).hostname or "unknown").lower()


def slug_host(host):
    cleaned = re.sub(r"[^a-z0-9._-]+", "-", host.lower()).strip("-")
    return cleaned or "host"


def write_badges(report, directory):
    directory = Path(directory)
    host_dir = directory / "hosts"
    host_dir.mkdir(parents=True, exist_ok=True)
    counts = report["counts"]
    index = badge_document("agent conformance", counts["PASS"], counts["WARN"], counts["FAIL"])
    (directory / "index.json").write_text(json.dumps(scrub(index), indent=2) + "\n", encoding="utf-8")
    grouped = {}
    for row in report["results"]:
        grouped.setdefault(host_of(row["url"]), []).append(row)
    ranked = sorted(
        grouped.items(),
        key=lambda item: (
            -sum(1 for row in item[1] if row["verdict"] == "FAIL"),
            -sum(1 for row in item[1] if row["verdict"] == "WARN"),
            item[0],
        ),
    )
    written = []
    used = set()
    kept = set()
    for host, rows in ranked[:BADGE_HOST_LIMIT]:
        slug = slug_host(host)
        base = slug
        number = 2
        while slug in used:
            slug = f"{base}-{number}"
            number += 1
        used.add(slug)
        passes = sum(1 for row in rows if row["verdict"] == "PASS")
        warns = sum(1 for row in rows if row["verdict"] == "WARN")
        fails = sum(1 for row in rows if row["verdict"] == "FAIL")
        document = badge_document(host, passes, warns, fails)
        path = host_dir / f"{slug}.json"
        path.write_text(json.dumps(scrub(document), indent=2) + "\n", encoding="utf-8")
        kept.add(path.name)
        written.append({"host": host, "file": str(path.name), "targets": len(rows), "PASS": passes, "WARN": warns, "FAIL": fails})
    for stale in host_dir.glob("*.json"):
        if stale.name not in kept:
            stale.unlink()
    return written


def run_targets(targets, options):
    started_at = utc_now()
    pacer = HostPacer(options.host_interval)
    results = []
    workers = max(1, options.concurrency)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(probe_target, target, options, pacer) for target in targets]
        done = 0
        for future in as_completed(futures):
            results.append(future.result())
            done += 1
            if done % 10 == 0 or done == len(targets):
                print(f"probed {done}/{len(targets)}", file=sys.stderr, flush=True)
    options.sibling_summary = probe_sibling_cards(targets, results, options, pacer)
    summary = options.sibling_summary
    if summary.get("hosts_checked"):
        print(
            f"sibling cards checked {summary['hosts_checked']} live {summary['live_cards']} absent {summary['absent']}",
            file=sys.stderr,
            flush=True,
        )
    live = []
    dead = []
    for row in results:
        if row.get("dead_host"):
            dead.append(short_dead_host(row))
        else:
            live.append(row)
    options.filtered_dead_hosts = dead
    if dead:
        print(f"filtered {len(dead)} dead hosts", file=sys.stderr, flush=True)
    return live, started_at


class Options:
    def __init__(self):
        self.timeout = 12.0
        self.concurrency = 6
        self.host_interval = 0.25
        self.max_body = 65536
        self.allow_loopback = False
        self.allow_http = False
        self.units_index = {}
        self.targets_sha256 = None
        self.filtered_dead_hosts = []
        self.sibling_summary = {"hosts_checked": 0, "live_cards": 0, "absent": 0}


def write_outputs(report, json_path, markdown_path, badges_dir):
    payload = scrub(report)
    text = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    Path(json_path).write_text(text, encoding="utf-8")
    Path(markdown_path).write_text(render_markdown(payload), encoding="utf-8")
    if badges_dir:
        write_badges(payload, badges_dir)


def build_parser():
    parser = argparse.ArgumentParser(prog="run_index.py", description="Unpaid read-only agent protocol conformance index.")
    parser.add_argument("--targets", default=str(HERE / "targets.json"))
    parser.add_argument("--json-out", default=str(HERE / f"index-{ARTIFACT}.json"))
    parser.add_argument("--markdown-out", default=str(HERE / MARKDOWN_NAME))
    parser.add_argument("--badges-dir", default=str(HERE / "badges"))
    parser.add_argument("--units-url", default=UNITS_URL)
    parser.add_argument("--units-file", default="")
    parser.add_argument("--no-units", action="store_true")
    parser.add_argument("--timeout", type=float, default=12.0)
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--host-interval", type=float, default=0.25)
    parser.add_argument("--max-body", type=int, default=65536)
    parser.add_argument("--allow-loopback", action="store_true")
    parser.add_argument("--allow-http", action="store_true")
    parser.add_argument("--strict", action="store_true")
    return parser


def main(argv=None):
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        if args.timeout <= 0 or args.timeout > 60:
            raise UsageError("timeout must be greater than 0 and at most 60 seconds")
        if args.concurrency < 1 or args.concurrency > 16:
            raise UsageError("concurrency must be from 1 through 16")
        if args.host_interval < 0 or args.host_interval > 5:
            raise UsageError("host interval must be from 0 through 5 seconds")
        if args.max_body < 1 or args.max_body > 2_000_000:
            raise UsageError("max body must be from 1 through 2000000 bytes")
        raw = Path(args.targets).read_bytes()
        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError) as exc:
            raise UsageError("targets file is not JSON") from exc
        targets, dropped = load_targets(document)
        options = Options()
        options.timeout = args.timeout
        options.concurrency = args.concurrency
        options.host_interval = args.host_interval
        options.max_body = args.max_body
        options.allow_loopback = args.allow_loopback
        options.allow_http = args.allow_http
        options.targets_sha256 = sha256_bytes(raw)
        if args.units_file:
            records = load_units_file(args.units_file)
            body = Path(args.units_file).read_bytes()
            units_meta = {
                "url": None,
                "file": args.units_file,
                "fetched_at": utc_now(),
                "status": None,
                "bytes": len(body),
                "sha256": sha256_bytes(body),
                "records": len(records),
                "error": None,
                "loaded": True,
            }
        elif args.no_units:
            records = []
            units_meta = {
                "url": None,
                "fetched_at": None,
                "status": None,
                "bytes": 0,
                "sha256": None,
                "records": 0,
                "error": "units catalog skipped",
                "loaded": False,
            }
        else:
            records, units_meta = fetch_units(options, args.units_url)
        options.units_index = index_units(records)
        results, started_at = run_targets(targets, options)
        report = build_report(results, options, units_meta, dropped, started_at)
        write_outputs(report, args.json_out, args.markdown_out, args.badges_dir)
    except UsageError as exc:
        print(f"usage: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"usage: {exc}", file=sys.stderr)
        return 2
    fails = report["counts"]["FAIL"]
    print(
        f"targets {report['counts']['targets']} PASS {report['counts']['PASS']} "
        f"WARN {report['counts']['WARN']} FAIL {fails}",
        file=sys.stderr,
    )
    if args.strict and fails:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
