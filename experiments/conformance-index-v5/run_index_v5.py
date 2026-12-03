#!/usr/bin/env python3
"""Live Conformance Index v5.

Unpaid HTTP/1.1 only. User-Agent: NeomorphicConformanceIndexV5/1.0
(contact@neomorphic.io). X-Pilot-QA: 1. No payment header, no tools/call,
no tools/list. Contact: contact@neomorphic.io. License: MIT.

Research method: x-twitter-agentic-research v1.7.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import gzip
import hashlib
import importlib.util
import ipaddress
import json
import re
import socket
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit

CHECKER = "NeomorphicConformanceIndexV5"
VERSION = "1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} ({CONTACT})"
ORIGIN = "https://example.com"
RESEARCH_METHOD = "x-twitter-agentic-research v1.7"
ARTIFACT = "2026-12-03-v5"
LINE_PASS_MAX = 6500
LINE_WARN_MAX = 8190
HEADER_CAP = 131072
MAX_REDIRECTS = 3
RECONSTRUCTED_PREFIX = b"PAYMENT-REQUIRED: "
CANONICAL_LINE_OVERHEAD = len(RECONSTRUCTED_PREFIX) + 2
INIT_PROTOCOL = "2025-03-26"
INIT_ID = 1
INIT_BODY = json.dumps(
    {
        "jsonrpc": "2.0",
        "id": INIT_ID,
        "method": "initialize",
        "params": {
            "protocolVersion": INIT_PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": CHECKER, "version": VERSION},
        },
    },
    separators=(",", ":"),
).encode("utf-8")
LIVE_NEW_STATUSES = {200, 201, 202, 204, 400, 401, 402, 403, 405, 406, 415, 429}
REDIRECTS = {301, 302, 303, 307, 308}
STORE_PATHS = ("/auth.md", "/AUTH.md", "/billing.md", "/BILLING.md", "/llms.txt")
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
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.I | re.S)
STYLE_RE = re.compile(r"<style\b[^>]*>.*?</style>", re.I | re.S)
SRC_RE = re.compile(r"""\bsrc\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s"'=<>`]+))""", re.I)
DOC_EXE = re.compile(r"(?:document|globalThis)\s*(?:\?\.|\.)\s*modelContext\b")
NAV_EXE = re.compile(r"navigator\s*(?:\?\.|\.)\s*modelContext\b")
TOOL_EXE = re.compile(r"(?:window|globalThis|self)\s*(?:\?\.|\.)\s*toolManager\b")
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}
PROTOCOL_ORDER = {"x402": 0, "mpp": 1, "mcp": 2, "a2a": 3, "ucp": 4, "storefront": 5}
BAZAAR_OFFSETS = (0, 45, 120, 300, 700, 1500, 3200, 6400, 12000, 20000, 32000, 48000, 64000, 80000)
BAZAAR_WAVE = (9000, 16000, 24000, 28000, 36000, 42000, 52000, 70000, 88000, 91000)
UCP_HOSTS = (
    "www.mount-it.com",
    "www.wyze.com",
    "hyperice.com",
    "www.glossier.com",
    "ucp.dev",
    "www.allbirds.com",
    "www.gymshark.com",
    "www.fashionnova.com",
    "www.skims.com",
    "kyliecosmetics.com",
    "www.colourpop.com",
    "www.ruggable.com",
    "www.brooklinen.com",
    "www.aloyoga.com",
    "www.mejuri.com",
    "www.awaytravel.com",
    "www.bombas.com",
    "www.everlane.com",
    "www.reformation.com",
    "www.outdoorvoices.com",
    "www.princesspolly.com",
    "www.thirdlove.com",
    "www.chubbiesshorts.com",
    "www.mvmt.com",
    "www.tentree.com",
    "www.ridge.com",
    "www.fabletics.com",
    "shop.app",
    "www.shopify.com",
    "www.brooklinen.com",
    "www.gymshark.com",
    "www.allbirds.com",
    "www.skims.com",
    "www.glossier.com",
)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INDEX_PATH = ROOT / "conformance-index" / "index-2026-12-03-v5.json"
REPORT_PATH = ROOT / "conformance-index" / "REPORT-v5.md"
PRIOR_PATH = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
COMMERCIAL_PATH = ROOT / "experiments" / "commercial-cors-audit-v1" / "results-2026-12-03.json"
UNITS_URL = "https://neomorphic.io/commons/units.json"
_ENGINE = None
_DNS = {}
_DNS_LOCK = threading.Lock()


class UsageError(Exception):
    """The URL cannot be probed."""


def eprint(message):
    print(message, file=sys.stderr, flush=True)


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def scrub_text(value):
    text = (
        str(value)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2012", "-")
        .replace("\u2212", "-")
    )

    def repl(match):
        found = match.group(0)
        if found.lower() == CONTACT:
            return CONTACT
        return "[redacted-email]"

    return EMAIL_RE.sub(repl, text)


def scrub(value):
    if isinstance(value, str):
        return scrub_text(value)
    if isinstance(value, list):
        return [scrub(item) for item in value]
    if isinstance(value, dict):
        return {key: scrub(item) for key, item in value.items()}
    return value


def ascii_text(value, limit=180):
    chars = []
    for char in scrub_text(value or ""):
        if char in "\r\n\t":
            chars.append(" ")
        elif 32 <= ord(char) < 127:
            chars.append(char)
        else:
            chars.append("?")
    return "".join(chars)[:limit]


def engine():
    global _ENGINE
    if _ENGINE is None:
        path = ROOT / "conformance-index" / "run_index.py"
        spec = importlib.util.spec_from_file_location("conformance_run_index_v3", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _ENGINE = module
    return _ENGINE


def split_header_list(value):
    if value is None:
        return []
    names = []
    for part in str(value).split(","):
        item = part.strip().strip('"').strip("'").strip()
        if item:
            names.append(item)
    return names


def expose_decision(value):
    """Name PAYMENT-REQUIRED only as an explicit token. A wildcard star is false."""
    names = split_header_list(value)
    lowered = {name.lower() for name in names}
    wildcard = "*" in lowered
    token = "payment-required" in lowered
    return {
        "expose_wildcard": wildcard,
        "expose_token_payment_required": token,
        "exposes_payment_required": bool(token and not wildcard),
    }


def acao_covers(value, credentials):
    if value is None:
        return False
    token = str(value).strip()
    if token == ORIGIN:
        return True
    if token == "*" and not credentials:
        return True
    return False


def browser_dimension(status, bazaar_ready, expose_value, allow_origin, credentials=False):
    """6th dimension for one HTTP response.

    browser_exposable_bazaar_header: HTTP 402, bazaar info and schema objects,
    and Access-Control-Expose-Headers names PAYMENT-REQUIRED. Wildcard star is false.
    browser_readable_402: the same expose rule, plus Allow-Origin covers the probe
    origin (star or https://example.com). Star with credentials is not a cover.
    """
    if status != 402:
        return {
            "expose_wildcard": None,
            "expose_token_payment_required": None,
            "exposes_payment_required": None,
            "acao_covers_probe_origin": None,
            "browser_exposable_bazaar_header": None,
            "browser_readable_402": None,
        }
    decision = expose_decision(expose_value)
    covers = acao_covers(allow_origin, credentials)
    named = decision["exposes_payment_required"]
    return {
        "expose_wildcard": decision["expose_wildcard"],
        "expose_token_payment_required": decision["expose_token_payment_required"],
        "exposes_payment_required": named,
        "acao_covers_probe_origin": covers,
        "browser_exposable_bazaar_header": bool(bazaar_ready and named),
        "browser_readable_402": bool(named and covers),
    }


def account_bytes(field_lines, header_block):
    """Three HTTP/1.1 sizes: raw line, value, full header block.

    The raw line is the on-wire field plus CRLF. The value is the bytes after
    the colon and one optional space. The reconstructed line is the canonical
    18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, so it is
    value_bytes + 20. The full block is the status line, every field line, and
    the closing blank line.
    """
    found = [line for line in field_lines or [] if line.lower().startswith(b"payment-required:")]
    line = max(found, key=len) if found else None
    full = len(header_block or b"")
    if line is None:
        return {
            "raw_payment_required_line_bytes": None,
            "payment_required_value_bytes": None,
            "payment_required_reconstructed_line_bytes": None,
            "payment_required_line_sha256": None,
            "full_response_header_bytes": full if header_block else None,
        }
    raw_value = line.split(b":", 1)[1]
    value = raw_value[1:] if raw_value.startswith(b" ") else raw_value
    raw = len(line) + 2
    return {
        "raw_payment_required_line_bytes": raw,
        "payment_required_value_bytes": len(value),
        "payment_required_reconstructed_line_bytes": len(value) + CANONICAL_LINE_OVERHEAD,
        "payment_required_line_sha256": sha256_bytes(line + b"\r\n"),
        "full_response_header_bytes": full,
        "_value": value,
        "_line": line,
    }


def idna_host(hostname):
    return hostname.encode("idna").decode("ascii")


def lookup_ips(hostname):
    with _DNS_LOCK:
        if hostname in _DNS:
            cached = _DNS[hostname]
            if isinstance(cached, Exception):
                raise UsageError("DNS lookup failed") from cached
            return cached
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        with _DNS_LOCK:
            _DNS[hostname] = exc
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
    with _DNS_LOCK:
        _DNS[hostname] = ips
    return ips


def ip_is_public(ip):
    if hasattr(ip, "is_global"):
        return bool(ip.is_global and not ip.is_multicast and not ip.is_reserved)
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_reserved or ip.is_multicast or ip.is_unspecified
    )


def guard_url(url):
    if not isinstance(url, str) or not url or len(url) > 2048:
        raise UsageError("URL length is not usable")
    try:
        parsed = urlsplit(url)
        parsed.port
    except ValueError as exc:
        raise UsageError("URL host or port is not usable") from exc
    if parsed.scheme != "https" or not parsed.hostname:
        raise UsageError("public probes use https")
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
        raise UsageError("URL must not contain credentials or a fragment")
    for key, _value in parse_qsl(parsed.query, keep_blank_values=True):
        if key.lower() in CREDENTIAL_QUERY_KEYS:
            raise UsageError("URL must not contain credentials")
    lowered = url.lower()
    if any(token in lowered for token in ("/photo/", "/video/", "pic.x.com", "twimg.com")):
        raise UsageError("media link")
    ips = lookup_ips(parsed.hostname)
    for ip in ips:
        if ip_is_public(ip):
            continue
        raise UsageError("The host resolves to a non-public address. This probe does not connect.")
    return parsed, tuple(ips)


def origin_of(url):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if ":" in host:
        netloc = f"[{host}]"
    else:
        netloc = host
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"
    return f"{parsed.scheme}://{netloc}"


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


def build_request(method, parsed, body=None, accept=None, content_type=None):
    if method not in {"GET", "POST"} or body != (INIT_BODY if method == "POST" else None):
        raise UsageError("only GET and the enrolled initialize request are permitted")
    header_lines = [
        f"{method} {request_target(parsed)} HTTP/1.1",
        f"Host: {host_header(parsed)}",
        f"User-Agent: {USER_AGENT}",
        "X-Pilot-QA: 1",
        f"Accept: {accept or 'application/json, text/event-stream, text/plain, text/markdown, */*;q=0.1'}",
        "Accept-Encoding: identity",
        f"Origin: {ORIGIN}",
        "Connection: close",
    ]
    payload = b""
    if body is not None:
        payload = body if isinstance(body, bytes) else body.encode("utf-8")
        header_lines.append(f"Content-Type: {content_type or 'application/json'}")
        header_lines.append(f"Content-Length: {len(payload)}")
    return ("\r\n".join(header_lines) + "\r\n\r\n").encode("ascii") + payload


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
    if not parts[0].startswith("HTTP/1."):
        raise UsageError("response is not HTTP/1.x")
    reason = parts[2] if len(parts) > 2 else ""
    return int(parts[1]), reason, parts[0]


def header_map(field_lines):
    found = {}
    for line in field_lines:
        if b":" not in line:
            continue
        name, raw_value = line.split(b":", 1)
        if raw_value.startswith(b" "):
            raw_value = raw_value[1:]
        key = name.decode("latin-1", "replace").lower()
        value = raw_value.decode("latin-1", "replace")
        if key in found:
            found[key] = found[key] + ", " + value
        else:
            found[key] = value
    return found


def content_type_of(headers):
    raw = headers.get("content-type") or ""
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
                return bytes(buf[:max_body]), True, False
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
    if length is not None and str(length).strip().isdigit():
        return read_exact(sock, buf, int(str(length).strip()), max_body)
    return read_until_close(sock, buf, max_body)


def blank_wire(url, method):
    return {
        "url": url,
        "final_url": url,
        "method": method,
        "status": None,
        "reason": "",
        "error": None,
        "http_request_version": "HTTP/1.1",
        "response_http_version": None,
        "header_block": b"",
        "field_lines": [],
        "headers": {},
        "body": b"",
        "body_truncated": False,
        "body_incomplete": False,
        "redirect_hops": 0,
        "elapsed_ms": 0,
        "attempts": 1,
    }


def fetch_once(method, url, timeout, max_body, body=None, accept=None):
    started = time.monotonic()
    wire = blank_wire(url, method)
    sock = None
    try:
        parsed, addresses = guard_url(url)
        port = parsed.port or 443
        # Dial the exact vetted addresses. Keep the original hostname for TLS and Host.
        connection_error = None
        for address in addresses:
            try:
                sock = socket.create_connection((str(address), port), timeout=timeout)
                break
            except OSError as exc:
                connection_error = exc
        if sock is None:
            raise connection_error or UsageError("no vetted address available")
        sock.settimeout(timeout)
        context = ssl.create_default_context()
        try:
            context.set_alpn_protocols(["http/1.1"])
        except (NotImplementedError, AttributeError):
            pass
        sock = context.wrap_socket(sock, server_hostname=idna_host(parsed.hostname))
        sock.settimeout(timeout)
        sock.sendall(build_request(method, parsed, body=body, accept=accept))
        buf = b""
        while True:
            header, buf = read_headers(sock, buf)
            status_line, field_lines = split_header(header)
            status, reason, version = parse_status(status_line)
            if status == 100:
                continue
            break
        headers = header_map(field_lines)
        try:
            payload, truncated, incomplete = read_body(sock, buf, headers, max_body, method)
        except (TimeoutError, socket.timeout):
            payload, truncated, incomplete = b"", True, True
        wire.update(
            {
                "status": status,
                "reason": ascii_text(reason, 80),
                "response_http_version": version,
                "header_block": header,
                "field_lines": field_lines,
                "headers": headers,
                "body": payload,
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
        wire["error"] = f"transport {type(exc).__name__}"
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        wire["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    return wire


def retryable(error):
    if not error:
        return False
    text = error.lower()
    tokens = ("timed out", "timeout", "reset", "temporarily", "eof", "broken pipe", "remote")
    return any(token in text for token in tokens)


def fetch(method, url, timeout, max_body, follow=MAX_REDIRECTS, body=None, accept=None, attempts=2):
    last = None
    for attempt in range(attempts):
        current = url
        seen = []
        hops = 0
        wire = None
        while True:
            if current in seen:
                wire = blank_wire(current, method)
                wire["error"] = "redirect loop"
                wire["redirect_hops"] = hops
                wire["url"] = url
                break
            seen.append(current)
            wire = fetch_once(method, current, timeout, max_body, body=body if hops == 0 else None, accept=accept)
            wire["url"] = url
            wire["final_url"] = current
            wire["redirect_hops"] = hops
            wire["attempts"] = attempt + 1
            location = (wire["headers"].get("location") or "").strip()
            if not follow or wire["error"] or wire["status"] not in REDIRECTS or not location:
                if follow and wire["status"] in REDIRECTS and hops >= follow and location:
                    wire["error"] = "redirect limit"
                break
            if hops >= follow:
                wire["error"] = "redirect limit"
                break
            nxt = urljoin(current, location)
            try:
                guard_url(nxt)
            except UsageError as exc:
                wire["error"] = ascii_text(exc, 180)
                break
            current = nxt
            hops += 1
            body = None
        last = wire
        if wire["status"] is not None or not retryable(wire.get("error")):
            return wire
        time.sleep(0.15 * (attempt + 1))
    return last


def maybe_decompress(body, headers):
    encoding = (headers.get("content-encoding") or "").lower()
    if "gzip" in encoding and body:
        try:
            return gzip.decompress(body)
        except OSError:
            return body
    return body


def loads_json(body):
    if not body:
        return None
    try:
        parsed = json.loads(body.decode("utf-8").lstrip("\ufeff"))
    except (UnicodeError, ValueError, RecursionError):
        return None
    return parsed


def measure(wire):
    header = wire.get("header_block") or b""
    lines = wire.get("field_lines") or []
    headers = wire.get("headers") or {}
    body = maybe_decompress(wire.get("body") or b"", headers)
    accounted = account_bytes(lines, header)
    value = accounted.pop("_value", None)
    line = accounted.pop("_line", None)
    other = [len(item) + 2 for item in lines if not item.lower().startswith(b"payment-required:")]
    max_other = max(other) if other else 0
    line_bytes = accounted["raw_payment_required_line_bytes"]
    max_line = max([line_bytes or 0, max_other])
    tags = None
    tags_checked = False
    decode_error = None
    bazaar_ready = None
    extensions = None
    challenge = None
    eng = engine()
    if line is not None and value is not None:
        try:
            document = eng.decode_payment_document(value)
            tags, tags_checked = eng.tags_from_document(document)
            if wire.get("status") == 402:
                bazaar_ready = bool(eng.bazaar_header_ready_value(document))
                extensions = {
                    "info": False,
                    "schema": False,
                    "header_source": "payment-required",
                }
                node = document.get("extensions") if isinstance(document, dict) else None
                bazaar = node.get("bazaar") if isinstance(node, dict) else None
                if isinstance(bazaar, dict):
                    extensions["info"] = isinstance(bazaar.get("info"), dict)
                    extensions["schema"] = isinstance(bazaar.get("schema"), dict)
                challenge = challenge_view(document, bazaar if isinstance(bazaar, dict) else None, tags)
        except (ValueError, UnicodeError, binascii.Error, RecursionError, json.JSONDecodeError):
            decode_error = "undecodable"
            if wire.get("status") == 402:
                bazaar_ready = False
    elif wire.get("status") == 402:
        tags, tags_checked = eng.tags_from_body(body)
        bazaar_ready = False
    parsed = loads_json(body)
    scope = None
    if wire.get("status") is not None:
        scope = "prefix" if wire.get("body_truncated") or wire.get("body_incomplete") else "full"
    credentials = str(headers.get("access-control-allow-credentials") or "").strip().lower() == "true"
    browser = browser_dimension(
        wire.get("status"),
        bool(bazaar_ready),
        headers.get("access-control-expose-headers"),
        headers.get("access-control-allow-origin"),
        credentials,
    )
    if wire.get("status") != 402:
        browser = {
            "expose_wildcard": None,
            "expose_token_payment_required": None,
            "exposes_payment_required": None,
            "acao_covers_probe_origin": None,
            "browser_exposable_bazaar_header": None,
            "browser_readable_402": None,
        }
    return {
        "status": wire.get("status"),
        "reason": wire.get("reason") or "",
        "error": wire.get("error"),
        "final_url": wire.get("final_url"),
        "method": wire.get("method"),
        "elapsed_ms": wire.get("elapsed_ms") or 0,
        "redirect_hops": wire.get("redirect_hops") or 0,
        "attempts": wire.get("attempts") or 1,
        "http_request_version": "HTTP/1.1",
        "response_http_version": wire.get("response_http_version"),
        "header_block_bytes": len(header) if wire.get("status") is not None else None,
        "header_block_sha256": sha256_bytes(header) if header else None,
        "max_header_line_bytes": max_line if wire.get("status") else None,
        "other_header_line_bytes": max_other if wire.get("status") else None,
        "payment_required_line_bytes": line_bytes,
        "payment_required_value_bytes": accounted["payment_required_value_bytes"],
        "payment_required_reconstructed_line_bytes": accounted["payment_required_reconstructed_line_bytes"],
        "raw_payment_required_line_bytes": line_bytes,
        "full_response_header_bytes": accounted["full_response_header_bytes"] if wire.get("status") is not None else None,
        "payment_required_line_sha256": accounted["payment_required_line_sha256"],
        "dead_host": dead_host_reason(headers, body) if wire.get("status") else None,
        "body_bytes": len(body) if wire.get("status") is not None else None,
        "body_truncated": bool(wire.get("body_truncated")),
        "body_incomplete": bool(wire.get("body_incomplete")),
        "body_sha256": sha256_bytes(body) if wire.get("status") is not None else None,
        "body_sha256_scope": scope,
        "content_type": content_type_of(headers),
        "expose": headers.get("access-control-expose-headers"),
        "allow_origin": headers.get("access-control-allow-origin"),
        "allow": ascii_text(headers.get("allow") or "", 180),
        "www_authenticate_present": bool(headers.get("www-authenticate")),
        "tags": tags,
        "tags_checked": tags_checked,
        "decode_error": decode_error,
        "bazaar_header_ready": bazaar_ready,
        "extensions_bazaar": extensions,
        "challenge": challenge,
        "json_object": isinstance(parsed, dict),
        "ucp_profile": isinstance(parsed, dict) and isinstance(parsed.get("ucp"), dict),
        "parsed": parsed if isinstance(parsed, dict) else None,
        "body": body,
        "headers": headers,
        **browser,
    }


def challenge_view(document, bazaar, tags):
    accepts = document.get("accepts") if isinstance(document, dict) else None
    if not isinstance(accepts, list):
        accepts = []
    first = next((item for item in accepts if isinstance(item, dict)), {})
    amount = first.get("amount")
    if amount is None:
        amount = first.get("maxAmountRequired")
    version = document.get("x402Version") if isinstance(document, dict) else None
    if isinstance(version, bool) or not isinstance(version, int):
        version = None
    info = bazaar.get("info") if isinstance(bazaar, dict) else None
    input_node = info.get("input") if isinstance(info, dict) else None
    description = document.get("description") if isinstance(document, dict) else None
    if not isinstance(description, str) and isinstance(document.get("resource"), dict):
        description = document["resource"].get("description")
    return {
        "decoded": True,
        "listed_amount_is_not_a_receipt": True,
        "x402_version": version,
        "network": ascii_text(first.get("network"), 80) or None,
        "amount": ascii_text(amount, 80) or None,
        "asset": ascii_text(first.get("asset"), 120) or None,
        "scheme": ascii_text(first.get("scheme"), 40) or None,
        "accepts_count": len(accepts),
        "bazaar_present": isinstance(bazaar, dict),
        "bazaar_info": isinstance(info, dict),
        "bazaar_schema": isinstance(bazaar, dict) and isinstance(bazaar.get("schema"), dict),
        "bazaar_input_type": ascii_text(input_node.get("type"), 40) if isinstance(input_node, dict) else None,
        "bazaar_input_method": ascii_text(input_node.get("method"), 20) if isinstance(input_node, dict) else None,
        "resource_url": None,
        "resource_tag_count": len(tags) if isinstance(tags, list) else None,
        "description_length": len(description) if isinstance(description, str) else None,
    }


def public_base(measured):
    tags = measured.get("tags")
    return {
        "status": measured.get("status"),
        "reason": measured.get("reason") or "",
        "error": measured.get("error"),
        "final_url": measured.get("final_url"),
        "method": measured.get("method") or "GET",
        "elapsed_ms": measured.get("elapsed_ms") or 0,
        "redirect_hops": measured.get("redirect_hops") or 0,
        "attempts": measured.get("attempts") or 1,
        "http_request_version": "HTTP/1.1",
        "response_http_version": measured.get("response_http_version"),
        "header_block_bytes": measured.get("header_block_bytes"),
        "header_block_sha256": measured.get("header_block_sha256"),
        "max_header_line_bytes": measured.get("max_header_line_bytes"),
        "payment_required_line_bytes": measured.get("payment_required_line_bytes"),
        "payment_required_value_bytes": measured.get("payment_required_value_bytes"),
        "payment_required_reconstructed_line_bytes": measured.get("payment_required_reconstructed_line_bytes"),
        "raw_payment_required_line_bytes": measured.get("raw_payment_required_line_bytes"),
        "full_response_header_bytes": measured.get("full_response_header_bytes"),
        "payment_required_line_sha256": measured.get("payment_required_line_sha256"),
        "body_bytes": measured.get("body_bytes"),
        "body_truncated": measured.get("body_truncated"),
        "body_sha256": measured.get("body_sha256"),
        "body_sha256_scope": measured.get("body_sha256_scope"),
        "content_type": measured.get("content_type") or "",
        "tags_count": len(tags) if isinstance(tags, list) else None,
        "tags_checked": bool(measured.get("tags_checked")),
        "dead_host": measured.get("dead_host"),
        "bazaar_header_ready": measured.get("bazaar_header_ready"),
        "extensions_bazaar": measured.get("extensions_bazaar"),
        "challenge": measured.get("challenge"),
        "expose_wildcard": measured.get("expose_wildcard"),
        "expose_token_payment_required": measured.get("expose_token_payment_required"),
        "exposes_payment_required": measured.get("exposes_payment_required"),
        "acao_covers_probe_origin": measured.get("acao_covers_probe_origin"),
        "browser_exposable_bazaar_header": measured.get("browser_exposable_bazaar_header"),
        "browser_readable_402": measured.get("browser_readable_402"),
        "access_control_allow_origin": ascii_text(measured.get("allow_origin"), 180) or None,
        "www_authenticate_present": bool(measured.get("www_authenticate_present")),
        "allow": measured.get("allow") or "",
        "paid": False,
        "tools_call": False,
        "payment_header_sent": False,
    }


def allow_has_post(value):
    parts = [item.strip().upper() for item in str(value or "").split(",")]
    return "POST" in parts


def initialize_trigger(spec, measured):
    if spec.get("protocol") != "mcp" or measured.get("error") or measured.get("dead_host"):
        return None
    destination = measured.get("final_url")
    if not destination:
        return None
    original, final = urlsplit(spec["url"]), urlsplit(destination)
    if (original.scheme, original.hostname, original.port or 443) != (
        final.scheme, final.hostname, final.port or 443
    ):
        return None
    status = measured.get("status")
    if status == 405 and allow_has_post(measured.get("allow")):
        return "get_405_allow_post"
    if status == 200 and spec.get("force_initialize"):
        return "registry_streamable_http"
    return None


def is_initialize_response(obj):
    return (
        isinstance(obj, dict)
        and obj.get("jsonrpc") == "2.0"
        and type(obj.get("id")) is int
        and obj["id"] == INIT_ID
        and ("result" in obj) != ("error" in obj)
    )


def parse_jsonrpc(body, content_type):
    text = (body or b"").decode("utf-8", "replace")
    stripped = text.lstrip()
    if "event-stream" in (content_type or "") or stripped.startswith("event:") or stripped.startswith("data:"):
        for line in text.splitlines():
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if not payload or payload == "[DONE]":
                continue
            try:
                obj = json.loads(payload)
            except ValueError:
                continue
            if is_initialize_response(obj):
                return obj, "sse"
        return None, "sse"
    try:
        obj = json.loads(stripped or "null")
    except ValueError:
        return None, None
    if is_initialize_response(obj):
        return obj, "json"
    return None, None


def post_initialize(url, timeout):
    wire = fetch(
        "POST",
        url,
        timeout,
        200000,
        follow=0,
        body=INIT_BODY,
        accept="application/json, text/event-stream",
        attempts=1,
    )
    measured = measure(wire)
    obj, kind = parse_jsonrpc(measured.get("body") or b"", measured.get("content_type"))
    outcome = "http_error"
    protocol = None
    error = None
    result = obj.get("result") if obj else None
    info = result.get("serverInfo") if isinstance(result, dict) else None
    if (
        measured.get("status") == 200 and isinstance(result, dict)
        and isinstance(result.get("capabilities"), dict)
        and isinstance(info, dict)
        and all(isinstance(info.get(key), str) and info[key] for key in ("name", "version"))
    ):
        version = result.get("protocolVersion")
        if isinstance(version, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", version):
            protocol = version
        if protocol == INIT_PROTOCOL:
            outcome = "accepted"
        else:
            outcome = "version_mismatch"
            error = "initialize_version_mismatch"
    elif obj and isinstance(obj.get("error"), dict):
        outcome = "jsonrpc_error"
        error = "initialize_jsonrpc_error"
    elif measured.get("status") is None:
        outcome = "transport_error"
        error = "initialize_transport_error"
    else:
        error = "initialize_response_unverified"
    headers = (wire.get("headers") or {})
    return {
        "attempted": True,
        "request_method": "initialize",
        "protocol_version_offered": INIT_PROTOCOL,
        "tools_call_sent": False,
        "paid": False,
        "payment_header_sent": False,
        "http_request_version": "HTTP/1.1",
        "status": measured.get("status"),
        "outcome": outcome,
        "response_protocol_version": protocol if isinstance(protocol, str) else None,
        "server_name": None,
        "jsonrpc": kind,
        "session_header_present": "mcp-session-id" in headers,
        "content_type": measured.get("content_type") or "",
        "error": error,
        "elapsed_ms": measured.get("elapsed_ms") or 0,
        "post_url": url,
    }


def document_public(path, measured):
    return {
        "path": path,
        "url": measured.get("final_url"),
        "fetched": True,
        "status": measured.get("status"),
        "content_type": measured.get("content_type") or "",
        "body_bytes": measured.get("body_bytes"),
        "body_truncated": measured.get("body_truncated"),
        "body_sha256": measured.get("body_sha256"),
        "body_sha256_scope": measured.get("body_sha256_scope"),
        "header_block_bytes": measured.get("header_block_bytes"),
        "full_response_header_bytes": measured.get("full_response_header_bytes"),
        "error": measured.get("error"),
        "dead_host": measured.get("dead_host"),
    }


def score_storefront(spec, timeout):
    eng = engine()
    origin = origin_of(spec["url"])
    documents = []
    wires = {}
    down = None
    for path in STORE_PATHS:
        if down:
            documents.append({
                "path": path,
                "url": origin + path,
                "fetched": False,
                "status": None,
                "error": "skipped after a transport error on this origin",
            })
            continue
        follow = MAX_REDIRECTS if path == "/llms.txt" else 0
        wire = fetch("GET", origin + path, timeout, 180000, follow=follow)
        measured = measure(wire)
        wires[path] = measured
        documents.append(document_public(path, measured))
        if measured.get("status") is None and measured.get("error"):
            down = measured["error"]
    dead = None
    for measured in wires.values():
        reason = measured.get("dead_host")
        if reason and "DEPLOYMENT_DISABLED" in str(reason):
            dead = reason
            break
    if dead is None:
        dead = (wires.get("/llms.txt") or {}).get("dead_host")
    findings = []
    if "/auth.md" in wires and "/AUTH.md" in wires:
        findings.extend(eng.pair_findings("auth", wires["/auth.md"], wires["/AUTH.md"]))
    if "/billing.md" in wires and "/BILLING.md" in wires:
        findings.extend(eng.pair_findings("billing", wires["/billing.md"], wires["/BILLING.md"]))
    if "/llms.txt" in wires:
        findings.extend(eng.evaluate_llms(wires["/llms.txt"]))
    if down and not findings:
        findings.append(eng.finding("error", "probe_failed", down))
    for measured in wires.values():
        findings.extend(eng.evaluate_header_budget(measured, ignore_payment_line=False))
    findings = eng.dedupe_findings(findings)
    primary = wires.get("/llms.txt") or next(iter(wires.values()), {})
    row = public_base(primary or blank_measured())
    row.update({
        "documents": documents,
        "findings": findings,
        "verdict": eng.verdict_of(findings),
        "dead_host": dead,
        "final_url": origin,
        "status": (wires.get("/llms.txt") or {}).get("status"),
        "elapsed_ms": sum(item.get("elapsed_ms") or 0 for item in wires.values()),
        "header_block_bytes": (wires.get("/llms.txt") or {}).get("header_block_bytes"),
        "full_response_header_bytes": (wires.get("/llms.txt") or {}).get("full_response_header_bytes"),
    })
    if row.get("status") != 402:
        row["raw_payment_required_line_bytes"] = None
        row["payment_required_value_bytes"] = None
        row["payment_required_reconstructed_line_bytes"] = None
        row["payment_required_line_bytes"] = None
        row["browser_exposable_bazaar_header"] = None
        row["browser_readable_402"] = None
        row["bazaar_header_ready"] = None
    if row["status"] is None:
        for measured in wires.values():
            if measured.get("status") is not None:
                row["status"] = measured["status"]
                row["full_response_header_bytes"] = measured.get("full_response_header_bytes")
                row["header_block_bytes"] = measured.get("header_block_bytes")
                break
    return row


def blank_measured():
    return {"status": None, "elapsed_ms": 0, "dead_host": None}


def score_ucp(measured):
    eng = engine()
    findings = eng.evaluate_transport(measured)
    parsed = measured.get("parsed")
    if measured.get("status") is None:
        return findings
    if measured.get("status") != 200:
        findings.append(eng.finding("error", "http_status", f"HTTP status is {measured.get('status')}."))
    elif not isinstance(parsed, dict) or not isinstance(parsed.get("ucp"), dict):
        findings.append(eng.finding("error", "ucp_profile_missing", "The body is not a JSON object with a ucp member."))
    else:
        ucp = parsed["ucp"]
        missing = []
        version = ucp.get("version")
        if not isinstance(version, str) or not version.strip():
            missing.append("ucp.version")
        if not isinstance(ucp.get("services"), (dict, list)):
            missing.append("ucp.services")
        if missing:
            findings.append(eng.finding("error", "missing_field", "Missing " + ", ".join(missing) + "."))
        if "payment_handlers" not in ucp:
            findings.append(eng.finding(
                "warning",
                "payment_handlers_absent",
                "ucp.payment_handlers is absent. The profile still publishes services.",
            ))
    block = measured.get("header_block_bytes")
    if block is not None and block > LINE_WARN_MAX:
        findings.append(eng.finding(
            "error",
            "header_block_over_8190",
            f"The response header block is {block} bytes, over {LINE_WARN_MAX}.",
        ))
    findings.extend(eng.evaluate_header_budget(measured, ignore_payment_line=False))
    return findings


def score_mpp(spec, measured):
    eng = engine()
    findings = eng.evaluate_transport(measured)
    if measured.get("status") is None:
        return findings
    status = measured["status"]
    if spec.get("mpp_kind") == "manifest":
        if status != 200:
            findings.append(eng.finding("error", "http_status", f"HTTP status is {status}."))
        elif not measured.get("json_object"):
            findings.append(eng.finding("error", "manifest_not_json", "The MPP manifest is not a JSON object."))
        else:
            parsed = measured.get("parsed") or {}
            if not any(key in parsed for key in ("endpoints", "resources", "paths", "version", "provider")):
                findings.append(eng.finding(
                    "warning",
                    "manifest_shape",
                    "The MPP manifest JSON has no endpoints, resources, paths, version, or provider field.",
                ))
    else:
        if status != 402:
            findings.append(eng.finding(
                "error",
                "http_status",
                f"HTTP status is {status}. An unpaid MPP read is kept when the host answers, and a challenge is HTTP 402.",
            ))
        elif measured.get("payment_required_line_bytes") is None and not measured.get("www_authenticate_present"):
            findings.append(eng.finding(
                "warning",
                "challenge_header_absent",
                "HTTP 402 has neither PAYMENT-REQUIRED nor WWW-Authenticate.",
            ))
        if status == 402 and measured.get("payment_required_line_bytes") is not None:
            extra = eng.evaluate_x402(measured)
            findings.extend(item for item in extra if item["code"] != "http_status")
    block = measured.get("header_block_bytes")
    if spec.get("mpp_kind") != "challenge" and block is not None and block > LINE_WARN_MAX:
        findings.append(eng.finding(
            "error",
            "header_block_over_8190",
            f"The response header block is {block} bytes, over {LINE_WARN_MAX}.",
        ))
    if spec.get("mpp_kind") == "manifest":
        findings.extend(eng.evaluate_header_budget(measured, ignore_payment_line=False))
    return eng.dedupe_findings(findings)


def apply_initialize(findings, init):
    eng = engine()
    if not init or not init.get("attempted"):
        return findings
    outcome = init.get("outcome")
    if outcome in {"accepted", "jsonrpc_error", "version_mismatch"}:
        findings = [
            item for item in findings
            if item["code"] not in {"method_not_allowed", "no_envelope", "jsonrpc_version", "jsonrpc_batch"}
        ]
    if outcome == "jsonrpc_error":
        findings.append(eng.finding(
            "warning",
            "initialize_rejected",
            "POST initialize with protocolVersion 2025-03-26 returned a JSON-RPC error.",
        ))
    elif outcome == "version_mismatch":
        findings.append(eng.finding(
            "warning",
            "initialize_version",
            "POST initialize did not select protocolVersion 2025-03-26.",
        ))
    elif outcome == "http_error":
        findings.append(eng.finding(
            "warning",
            "initialize_not_jsonrpc",
            init.get("error") or "POST initialize did not return a JSON-RPC object.",
        ))
    elif outcome == "transport_error":
        findings.append(eng.finding(
            "warning",
            "initialize_transport",
            init.get("error") or "POST initialize failed before HTTP status.",
        ))
    return findings


def score_protocol(spec, measured, init):
    eng = engine()
    protocol = spec["protocol"]
    if protocol == "storefront":
        return []
    if protocol == "ucp":
        findings = score_ucp(measured)
    elif protocol == "mpp":
        findings = score_mpp(spec, measured)
    elif protocol == "mcp":
        registry = spec.get("registry") if spec.get("registry_required") else None
        findings, _envelope = eng.evaluate_mcp(measured, registry)
        if not spec.get("registry_required"):
            findings = [
                item for item in findings
                if item["code"] not in {"registry_flag_missing", "registry_not_latest", "registry_status"}
            ]
        findings = apply_initialize(findings, init)
    elif protocol == "a2a":
        findings = eng.evaluate_a2a(measured)
    else:
        findings = eng.evaluate_x402(measured)
    return eng.dedupe_findings(findings)


def keep_row(spec, row):
    if row.get("dead_host"):
        return False
    if row.get("status") is None:
        return False
    if spec.get("retained") or spec.get("commercial"):
        return True
    status = row["status"]
    protocol = spec["protocol"]
    if protocol == "ucp":
        return status == 200 and spec.get("_ucp_profile")
    if protocol == "mpp" and spec.get("mpp_kind") == "manifest":
        return status == 200 and spec.get("_json_object")
    if protocol == "a2a" and spec.get("sibling"):
        return bool(spec.get("_card_live"))
    if status not in LIVE_NEW_STATUSES:
        return False
    return True


def score_spec(spec, timeout):
    extras = []
    if spec["protocol"] == "storefront":
        row = score_storefront(spec, timeout)
        init = {"attempted": False, "tools_call_sent": False, "paid": False}
    else:
        wire = fetch("GET", spec["url"], timeout, 220000, follow=MAX_REDIRECTS)
        measured = measure(wire)
        init = {"attempted": False, "tools_call_sent": False, "paid": False}
        trigger = initialize_trigger(spec, measured)
        if trigger and b"tools/call" not in INIT_BODY:
            init = post_initialize(measured.get("final_url") or spec["url"], timeout)
            init["trigger"] = trigger
        findings = score_protocol(spec, measured, init)
        if spec["protocol"] == "ucp" and measured.get("ucp_profile"):
            spec["_ucp_profile"] = True
            extras.extend(ucp_mcp_specs(spec, measured.get("parsed")))
        if spec["protocol"] == "mpp" and spec.get("mpp_kind") == "manifest":
            spec["_json_object"] = bool(measured.get("json_object"))
        if spec["protocol"] == "a2a":
            spec["_card_live"] = bool(engine().card_is_live(measured))
        row = public_base(measured)
        row["findings"] = findings
        row["verdict"] = engine().verdict_of(findings)
        if measured.get("dead_host"):
            row["dead_host"] = measured["dead_host"]
    row["mcp_initialize"] = init
    row["protocol"] = spec["protocol"]
    row["url"] = spec["url"]
    row["source"] = spec["source"]
    row["sources"] = list(spec.get("sources") or [spec["source"]])
    row["source_detail"] = spec["source_detail"]
    row["commercial_cors"] = bool(spec.get("commercial"))
    row["retained_from_v4"] = bool(spec.get("retained"))
    registry = spec.get("registry") if isinstance(spec.get("registry"), dict) else {}
    row["registry_name"] = registry.get("name")
    row["registry_version"] = registry.get("version")
    row["registry_is_latest"] = registry.get("is_latest")
    row["registry_status"] = registry.get("status")
    row["registry_remote_type"] = registry.get("remote_type")
    row["fetched_at"] = utc_now()
    row["measurement_cohort"] = "v5-live"
    row["posted"] = False
    return row, extras, spec


def ucp_mcp_specs(spec, parsed):
    found = []
    ucp = parsed.get("ucp") if isinstance(parsed, dict) else None
    services = ucp.get("services") if isinstance(ucp, dict) else None
    if isinstance(services, dict):
        groups = list(services.values())
    elif isinstance(services, list):
        groups = [services]
    else:
        groups = []
    seen = set()
    for group in groups:
        if not isinstance(group, list):
            continue
        for entry in group:
            if not isinstance(entry, dict):
                continue
            if str(entry.get("transport") or "").lower() != "mcp":
                continue
            endpoint = entry.get("endpoint")
            if not isinstance(endpoint, str) or endpoint in seen:
                continue
            if not endpoint.startswith("https://"):
                continue
            seen.add(endpoint)
            found.append({
                "url": endpoint,
                "protocol": "mcp",
                "source": "ucp-profile-mcp-endpoint",
                "source_detail": f"MCP transport endpoint declared by the live UCP profile {spec['url']}.",
                "force_initialize": True,
                "registry_required": False,
                "registry": None,
            })
    return found


class Book:
    def __init__(self):
        self.specs = {}

    def add(self, url, protocol, source, source_detail, **kwargs):
        if not isinstance(url, str):
            return False
        url = url.strip()
        try:
            guard_url(url)
        except UsageError:
            return False
        existing = self.specs.get(url)
        if existing:
            if source not in existing["sources"]:
                existing["sources"].append(source)
            if kwargs.get("commercial"):
                existing["commercial"] = True
            if kwargs.get("retained"):
                existing["retained"] = True
            if kwargs.get("force_initialize"):
                existing["force_initialize"] = True
            if kwargs.get("registry_required") and not existing.get("registry"):
                existing["registry"] = kwargs.get("registry")
                existing["registry_required"] = True
            return False
        self.specs[url] = {
            "url": url,
            "protocol": protocol,
            "source": source,
            "sources": [source],
            "source_detail": source_detail,
            "commercial": bool(kwargs.get("commercial")),
            "retained": bool(kwargs.get("retained")),
            "force_initialize": bool(kwargs.get("force_initialize")),
            "registry_required": bool(kwargs.get("registry_required")),
            "registry": kwargs.get("registry"),
            "mpp_kind": kwargs.get("mpp_kind"),
            "sibling": bool(kwargs.get("sibling")),
            "host_family": kwargs.get("host_family"),
        }
        return True


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def add_retained_and_commercial(book):
    prior = load_json(PRIOR_PATH)
    commercial = load_json(COMMERCIAL_PATH)
    prior_urls = []
    for row in prior["results"]:
        if row.get("status") is None or row.get("dead_host"):
            continue
        registry = None
        if row.get("registry_name"):
            registry = {
                "name": row.get("registry_name"),
                "version": row.get("registry_version"),
                "is_latest": row.get("registry_is_latest"),
                "status": row.get("registry_status"),
                "remote_type": row.get("registry_remote_type"),
            }
        book.add(
            row["url"],
            row["protocol"],
            "index-2026-12-03-v4",
            "Retained live target from artifact 2026-12-03-v4 and re-probed unpaid on this run.",
            retained=True,
            registry=registry,
            registry_required=row.get("protocol") == "mcp" and registry is not None,
            force_initialize=False,
        )
        prior_urls.append(row["url"])
    commercial_urls = []
    for endpoint in commercial["endpoints"]:
        commercial_urls.append(endpoint["url"])
        book.add(
            endpoint["url"],
            "x402",
            "commercial-cors-audit-v1",
            "Folded from experiments/commercial-cors-audit-v1/results-2026-12-03.json and re-probed unpaid on this run.",
            commercial=True,
        )
    return prior, commercial, set(prior_urls), commercial_urls


def catalog_get(url, timeout, max_body):
    wire = fetch("GET", url, timeout, max_body, follow=2, attempts=3)
    measured = measure(wire)
    return measured


def discover_bazaar(book, offsets, host_cap, stats, claims):
    added_urls = []
    host_counts = {}
    for offset in offsets:
        url = (
            "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources"
            f"?type=http&limit=15&offset={offset}"
        )
        eprint(f"bazaar offset {offset}")
        measured = catalog_get(url, 25, 4_000_000)
        stats["bazaar_pages_fetched"] = stats.get("bazaar_pages_fetched", 0) + 1
        parsed = measured.get("parsed")
        if not isinstance(parsed, dict):
            stats["bazaar_page_errors"] = stats.get("bazaar_page_errors", 0) + 1
            continue
        pagination = parsed.get("pagination") if isinstance(parsed.get("pagination"), dict) else {}
        total = pagination.get("total")
        if isinstance(total, int) and "cdp_bazaar_pagination_total" not in claims:
            claims["cdp_bazaar_pagination_total"] = {
                "field": "pagination.total",
                "label": "source_claim",
                "value": total,
                "note": "Publisher catalog size. It is not the measured endpoint count.",
            }
        items = parsed.get("items") if isinstance(parsed.get("items"), list) else []
        stats["bazaar_items_parsed"] = stats.get("bazaar_items_parsed", 0) + len(items)
        for item in items:
            if not isinstance(item, dict):
                continue
            resource = item.get("resource")
            if isinstance(resource, dict):
                resource = resource.get("url")
            if not isinstance(resource, str):
                continue
            host = (urlsplit(resource).hostname or "").lower()
            if host_counts.get(host, 0) >= host_cap:
                continue
            if book.add(
                resource,
                "x402",
                "cdp-bazaar",
                "Resource URL from the public CDP Bazaar discovery catalog. quality.* on the catalog row was not copied. It is a source claim, not a receipt.",
                host_family="bazaar",
            ):
                host_counts[host] = host_counts.get(host, 0) + 1
                added_urls.append(resource)
    stats["bazaar_candidates_added"] = stats.get("bazaar_candidates_added", 0) + len(added_urls)
    return added_urls


def discover_mcp(book, stats, claims):
    cursor = None
    added = 0
    for page in range(8):
        url = "https://registry.modelcontextprotocol.io/v0/servers?limit=100"
        if cursor:
            url += "&cursor=" + cursor
        eprint(f"mcp registry page {page}")
        measured = catalog_get(url, 25, 4_000_000)
        parsed = measured.get("parsed")
        if not isinstance(parsed, dict):
            break
        stats["mcp_registry_pages"] = stats.get("mcp_registry_pages", 0) + 1
        meta = parsed.get("metadata") if isinstance(parsed.get("metadata"), dict) else {}
        if isinstance(meta.get("count"), int):
            claims["mcp_registry_page_count"] = {
                "field": "metadata.count",
                "label": "source_claim",
                "value": meta["count"],
                "note": "Count of rows in one registry page. It is not the number of live endpoints measured here.",
            }
        for row in parsed.get("servers") or []:
            if not isinstance(row, dict):
                continue
            server = row.get("server") if isinstance(row.get("server"), dict) else {}
            official = ((row.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {})
            if official.get("isLatest") is not True:
                continue
            if str(official.get("status") or "active").lower() not in {"active", ""}:
                continue
            stats["mcp_latest_seen"] = stats.get("mcp_latest_seen", 0) + 1
            for remote in server.get("remotes") or []:
                if not isinstance(remote, dict) or remote.get("type") != "streamable-http":
                    continue
                remote_url = remote.get("url")
                if book.add(
                    remote_url,
                    "mcp",
                    "official-mcp-registry",
                    "Official MCP registry row with isLatest true and a streamable-http remote. An initialize attempt is recorded separately when eligible.",
                    force_initialize=True,
                    registry_required=True,
                    registry={
                        "name": server.get("name") if isinstance(server.get("name"), str) else None,
                        "version": server.get("version") if isinstance(server.get("version"), str) else None,
                        "is_latest": True,
                        "status": official.get("status") if isinstance(official.get("status"), str) else "active",
                        "remote_type": "streamable-http",
                    },
                ):
                    added += 1
        cursor = meta.get("nextCursor")
        if not cursor or added >= 80:
            break
    stats["mcp_candidates_added"] = added
    return added


def discover_a2a(book, stats, claims):
    eprint("a2a registry")
    measured = catalog_get("https://a2acards.com/registry/summary.json", 25, 3_000_000)
    parsed = measured.get("parsed")
    if not isinstance(parsed, dict):
        return 0
    if isinstance(parsed.get("total"), int):
        claims["a2a_registry_total"] = {
            "field": "total",
            "label": "source_claim",
            "value": parsed["total"],
            "note": "Registry total. Only card URLs that answer HTTP on this run are measured endpoints.",
        }
    added = 0
    entries = parsed.get("entries") if isinstance(parsed.get("entries"), list) else []
    stats["a2a_entries_parsed"] = len(entries)
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if book.add(
            entry.get("cardUrl"),
            "a2a",
            "a2acards-registry",
            "cardUrl from the public A2A card registry summary. Kept when this run gets an HTTP response that is not a dead host.",
        ):
            added += 1
    stats["a2a_candidates_added"] = added
    return added


def discover_mpp(book, stats, claims):
    eprint("mpp catalog")
    measured = catalog_get("https://mpp.dev/api/services", 30, 4_000_000)
    parsed = measured.get("parsed")
    if not isinstance(parsed, dict):
        return 0
    services = parsed.get("services") if isinstance(parsed.get("services"), list) else []
    claims["mpp_catalog"] = {
        "field": "services",
        "label": "source_claim",
        "services_in_fetched_document": len(services),
        "note": "The catalog document lists services. payment.amount inside it is a source claim, not a receipt and not a probe count.",
    }
    stats["mpp_services_parsed"] = len(services)
    manifests = 0
    gets = 0
    for service in services:
        if not isinstance(service, dict):
            continue
        if str(service.get("status") or "").lower() not in {"active", "beta"}:
            continue
        base = service.get("serviceUrl") or service.get("url")
        if not isinstance(base, str) or not base.startswith("https://"):
            continue
        manifest = origin_of(base) + "/.well-known/mpp.json"
        if book.add(
            manifest,
            "mpp",
            "mpp-catalog",
            "Manifest URL derived from an active service in the live MPP catalog at https://mpp.dev/api/services.",
            mpp_kind="manifest",
        ):
            manifests += 1
        if gets >= 70:
            continue
        for endpoint in service.get("endpoints") or []:
            if not isinstance(endpoint, dict):
                continue
            if str(endpoint.get("method") or "").upper() != "GET":
                continue
            path = endpoint.get("path")
            if not isinstance(path, str) or "{" in path or not path.startswith("/"):
                continue
            target = origin_of(base) + path
            if book.add(
                target,
                "mpp",
                "mpp-catalog",
                "GET path declared by the live MPP catalog. The catalog price was not copied. A 402 amount on the wire is a listed challenge, not a receipt.",
                mpp_kind="challenge",
            ):
                gets += 1
            break
    stats["mpp_manifest_candidates"] = manifests
    stats["mpp_get_candidates"] = gets
    return manifests + gets


def discover_ucp(book, stats):
    added = 0
    seen = set()
    for host in UCP_HOSTS:
        if host in seen:
            continue
        seen.add(host)
        url = f"https://{host}/.well-known/ucp"
        if book.add(
            url,
            "ucp",
            "ucp-well-known",
            "Public UCP business profile at /.well-known/ucp. Kept when the body is HTTP 200 JSON with a ucp member.",
        ):
            added += 1
    stats["ucp_profile_candidates"] = added
    return added


def probe_many(specs, timeout, concurrency):
    kept = []
    dropped = []
    extras = []
    total = len(specs)
    done = 0
    lock = threading.Lock()

    def one(spec):
        try:
            return score_spec(spec, timeout)
        except Exception as exc:
            row = {
                "url": spec["url"],
                "protocol": spec["protocol"],
                "status": None,
                "error": ascii_text(f"{type(exc).__name__}: {exc}", 180),
                "dead_host": None,
                "findings": [],
                "verdict": "FAIL",
                "paid": False,
                "tools_call": False,
                "payment_header_sent": False,
                "mcp_initialize": {"attempted": False, "tools_call_sent": False, "paid": False},
                "source": spec.get("source"),
                "sources": list(spec.get("sources") or []),
                "source_detail": spec.get("source_detail"),
                "posted": False,
                "http_request_version": "HTTP/1.1",
            }
            return row, [], spec

    workers = max(1, concurrency)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, spec) for spec in specs]
        for future in as_completed(futures):
            row, extra, spec = future.result()
            with lock:
                done += 1
                if keep_row(spec, row):
                    kept.append(row)
                else:
                    reason = row.get("dead_host") or row.get("error") or f"status {row.get('status')}"
                    dropped.append({
                        "url": spec["url"],
                        "protocol": spec["protocol"],
                        "reason": "dead_host" if row.get("dead_host") else "not_kept",
                        "detail": ascii_text(reason, 180),
                        "status": row.get("status"),
                        "dead_host": row.get("dead_host"),
                    })
                extras.extend(extra)
                if done % 40 == 0 or done == total:
                    eprint(f"probed {done}/{total} kept {len(kept)}")
    return kept, dropped, extras


def sibling_specs(book, rows):
    known_hosts = set()
    for spec in book.specs.values():
        if "/.well-known/agent-card.json" in spec["url"]:
            known_hosts.add((urlsplit(spec["url"]).hostname or "").lower())
    for row in rows:
        if row["protocol"] == "a2a" and row["url"].rstrip("/").endswith("/.well-known/agent-card.json"):
            known_hosts.add((urlsplit(row["url"]).hostname or "").lower())
    pending = []
    seen = set()
    for row in rows:
        if not row.get("retained_from_v4") and row["protocol"] not in {"x402", "mpp", "mcp", "ucp"}:
            continue
        if row.get("retained_from_v4") and row["protocol"] == "a2a":
            continue
        host = (urlsplit(row["url"]).hostname or "").lower()
        if not host or host in known_hosts or host in seen:
            continue
        seen.add(host)
        pending.append({
            "url": origin_of(row["url"]) + "/.well-known/agent-card.json",
            "protocol": "a2a",
            "source": "sibling-agent-card",
            "sources": ["sibling-agent-card"],
            "source_detail": "Sibling GET /.well-known/agent-card.json on a host probed in this run. Kept when the body is HTTP 200 JSON with a name and a non-empty skills array.",
            "commercial": False,
            "retained": False,
            "force_initialize": False,
            "registry_required": False,
            "registry": None,
            "mpp_kind": None,
            "sibling": True,
        })
    return pending


def surface_flags(text, executable):
    if not text:
        return {"document.modelContext": False, "navigator.modelContext": False, "window.toolManager": False}
    if executable:
        return {
            "document.modelContext": bool(DOC_EXE.search(text)),
            "navigator.modelContext": bool(NAV_EXE.search(text)),
            "window.toolManager": bool(TOOL_EXE.search(text)),
        }
    return {
        "document.modelContext": "document.modelContext" in text or "document?.modelContext" in text,
        "navigator.modelContext": "navigator.modelContext" in text or "navigator?.modelContext" in text,
        "window.toolManager": "window.toolManager" in text or "window?.toolManager" in text,
    }


def script_layer(url):
    path = urlsplit(url).path.lower()
    if path.endswith(".mjs"):
        return "mjs"
    if not path.endswith(".js"):
        return None
    if "chunk" in path or ".chunk." in path or re.search(r"[-.][a-f0-9]{6,}\.js$", path):
        return "chunks"
    if "/assets/" in path or "/static/" in path or "/_next/" in path:
        return "chunks"
    return None


def survey_page(url, timeout):
    wire = fetch("GET", url, timeout, 500000, follow=2, accept="text/html, application/xhtml+xml, text/plain, */*;q=0.1")
    measured = measure(wire)
    if measured.get("dead_host") or measured.get("status") is None:
        return None
    body = measured.get("body") or b""
    text = body.decode("utf-8", "replace")
    layers = {
        "inline": {"fetched": False, "document.modelContext": False, "navigator.modelContext": False, "window.toolManager": False},
        "mjs": {"fetched": False, "document.modelContext": False, "navigator.modelContext": False, "window.toolManager": False},
        "chunks": {"fetched": False, "document.modelContext": False, "navigator.modelContext": False, "window.toolManager": False},
        "markup": {"fetched": True, "document.modelContext": False, "navigator.modelContext": False, "window.toolManager": False},
    }
    inline_parts = []
    external = []
    for match in SCRIPT_RE.finditer(text):
        attrs, code = match.group(1), match.group(2)
        src_match = SRC_RE.search(attrs or "")
        if src_match:
            src = next(group for group in src_match.groups() if group)
            external.append(urljoin(measured.get("final_url") or url, src))
        elif code and code.strip():
            inline_parts.append(code)
    if inline_parts:
        flags = surface_flags("\n".join(inline_parts), True)
        layers["inline"]["fetched"] = True
        layers["inline"].update(flags)
    markup = SCRIPT_RE.sub(" ", text)
    markup = STYLE_RE.sub(" ", markup)
    layers["markup"].update(surface_flags(markup, False))
    page_host = (urlsplit(measured.get("final_url") or url).hostname or "").lower()
    picked = {"mjs": [], "chunks": []}
    for src in external:
        try:
            guard_url(src)
        except UsageError:
            continue
        if (urlsplit(src).hostname or "").lower() != page_host:
            continue
        layer = script_layer(src)
        if layer and len(picked[layer]) < 2:
            picked[layer].append(src)
    script_errors = 0
    for layer, urls in picked.items():
        blob = []
        for src in urls:
            script_wire = fetch("GET", src, min(timeout, 8), 350000, follow=1, accept="text/javascript, application/javascript, */*;q=0.1")
            script_measured = measure(script_wire)
            if script_measured.get("status") != 200 or script_measured.get("dead_host"):
                script_errors += 1
                continue
            blob.append((script_measured.get("body") or b"").decode("utf-8", "replace"))
        if blob:
            flags = surface_flags("\n".join(blob), True)
            layers[layer]["fetched"] = True
            layers[layer].update(flags)
    real_surfaces = []
    for layer in ("inline", "mjs", "chunks"):
        for name in ("document.modelContext", "navigator.modelContext", "window.toolManager"):
            if layers[layer][name] and name not in real_surfaces:
                real_surfaces.append(name)
    doc_surfaces = [
        name for name in ("document.modelContext", "navigator.modelContext", "window.toolManager")
        if layers["markup"][name]
    ]
    real_script = bool(real_surfaces)
    docs_mention = bool(doc_surfaces)
    if real_script:
        detected = "real_script"
    elif docs_mention:
        detected = "docs_mention"
    else:
        detected = "none"
    return {
        "url": url,
        "final_url": measured.get("final_url"),
        "status": measured.get("status"),
        "content_type": measured.get("content_type"),
        "body_bytes": measured.get("body_bytes"),
        "body_sha256": measured.get("body_sha256"),
        "dead_host": None,
        "fetched_at": utc_now(),
        "http_request_version": "HTTP/1.1",
        "layers": layers,
        "document_model_context": "document.modelContext" in real_surfaces or "document.modelContext" in doc_surfaces,
        "navigator_model_context": "navigator.modelContext" in real_surfaces or "navigator.modelContext" in doc_surfaces,
        "window_tool_manager": "window.toolManager" in real_surfaces or "window.toolManager" in doc_surfaces,
        "surfaces_real_script": real_surfaces,
        "surfaces_docs_mention": doc_surfaces,
        "real_script": real_script,
        "docs_mention": docs_mention,
        "docs_mention_only": bool(docs_mention and not real_script),
        "webmcp_detected": detected,
        "external_scripts_fetched": sum(1 for layer in ("mjs", "chunks") if layers[layer]["fetched"]),
        "external_script_errors": script_errors,
        "paid": False,
        "tools_call": False,
    }


def survey_urls(prior, rows):
    urls = []
    seen = set()

    def push(url):
        if not isinstance(url, str) or url in seen:
            return
        seen.add(url)
        urls.append(url)

    for item in prior.get("webmcp_survey") or []:
        if item.get("document_model_context") or item.get("navigator_model_context"):
            push(item.get("url"))
    for item in prior.get("webmcp_survey") or []:
        push(item.get("url"))
        if len(urls) >= 50:
            break
    for row in rows:
        if row["protocol"] in {"x402", "ucp", "storefront"}:
            push(origin_of(row["url"]) + "/")
        if len(urls) >= 64:
            break
    return urls[:64]


def run_survey(prior, rows, timeout, concurrency):
    urls = survey_urls(prior, rows)
    eprint(f"webmcp pages {len(urls)}")
    found = []
    with ThreadPoolExecutor(max_workers=max(1, min(concurrency, 8))) as pool:
        futures = [pool.submit(survey_page, url, timeout) for url in urls]
        for future in as_completed(futures):
            item = future.result()
            if item:
                found.append(item)
    found.sort(key=lambda item: item["url"])
    return found


def summarize_webmcp(survey):
    live = [item for item in survey if item.get("status") == 200 and not item.get("dead_host")]
    summary = {
        "fetched": len(survey),
        "live_http_200": len(live),
        "real_script": sum(1 for item in live if item["real_script"]),
        "docs_mention": sum(1 for item in live if item["docs_mention"]),
        "docs_mention_only": sum(1 for item in live if item["docs_mention_only"]),
        "none": sum(1 for item in live if item["webmcp_detected"] == "none"),
        "surfaces_real_script": {
            "document.modelContext": 0,
            "navigator.modelContext": 0,
            "window.toolManager": 0,
        },
        "surfaces_docs_mention": {
            "document.modelContext": 0,
            "navigator.modelContext": 0,
            "window.toolManager": 0,
        },
        "layers_fetched": {"inline": 0, "mjs": 0, "chunks": 0},
    }
    for item in live:
        for name in item["surfaces_real_script"]:
            summary["surfaces_real_script"][name] += 1
        for name in item["surfaces_docs_mention"]:
            summary["surfaces_docs_mention"][name] += 1
        for layer in ("inline", "mjs", "chunks"):
            if item["layers"][layer]["fetched"]:
                summary["layers_fetched"][layer] += 1
    return summary


def attach_units(rows):
    meta = {
        "url": UNITS_URL,
        "fetched_at": utc_now(),
        "status": None,
        "loaded": False,
        "records": 0,
        "error": None,
    }
    try:
        wire = fetch("GET", UNITS_URL, 25, 5_000_000, follow=2, attempts=2)
        measured = measure(wire)
        meta["status"] = measured.get("status")
        meta["bytes"] = measured.get("body_bytes")
        meta["sha256"] = measured.get("body_sha256")
        parsed = measured.get("parsed")
        records = parsed.get("data") if isinstance(parsed, dict) else None
        if measured.get("status") == 200 and isinstance(records, list):
            by_code = engine().index_units(records)
            for row in rows:
                row["findings"] = engine().attach_units(row.get("findings") or [], by_code)
            meta["records"] = len(records)
            meta["loaded"] = True
            meta["by_code_size"] = len(by_code)
            return meta, by_code
        meta["error"] = measured.get("error") or "units catalog did not return a data array"
    except Exception as exc:
        meta["error"] = ascii_text(exc, 160)
    return meta, {}


def count_rows(rows):
    counts = {"targets": len(rows), "PASS": 0, "WARN": 0, "FAIL": 0, "http_status_observed": 0, "by_protocol": {}}
    bazaar_402 = 0
    bazaar_ready = 0
    browser = {
        "http_402": 0,
        "browser_exposable_bazaar_header": 0,
        "browser_readable_402": 0,
        "expose_wildcard": 0,
        "exposes_payment_required": 0,
    }
    for row in rows:
        counts[row["verdict"]] += 1
        if row.get("status") is not None:
            counts["http_status_observed"] += 1
        block = counts["by_protocol"].setdefault(row["protocol"], {"targets": 0, "PASS": 0, "WARN": 0, "FAIL": 0})
        block["targets"] += 1
        block[row["verdict"]] += 1
        if row.get("status") == 402:
            browser["http_402"] += 1
            if row.get("browser_exposable_bazaar_header"):
                browser["browser_exposable_bazaar_header"] += 1
            if row.get("browser_readable_402"):
                browser["browser_readable_402"] += 1
            if row.get("expose_wildcard"):
                browser["expose_wildcard"] += 1
            if row.get("exposes_payment_required"):
                browser["exposes_payment_required"] += 1
            if row.get("protocol") == "x402":
                bazaar_402 += 1
                if row.get("bazaar_header_ready"):
                    bazaar_ready += 1
    counts["bazaar_header_ready"] = {"http_402": bazaar_402, "ready": bazaar_ready}
    counts["browser_402"] = browser
    return counts


PUBLIC_METHODS = ("GET", "HEAD", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "TRACE", "CONNECT")
PUBLIC_CONTENT_TYPES = (
    "", "application/a2a+json", "application/json", "application/problem+json",
    "text/event-stream", "text/html", "text/markdown", "text/plain",
)
PUBLIC_SOURCES = (
    "a2acards-registry", "cdp-bazaar", "commercial-cors-audit-v1", "index-2026-12-03-v4",
    "mpp-catalog", "official-mcp-registry", "sibling-agent-card",
    "ucp-profile-mcp-endpoint", "ucp-well-known",
)
WEBMCP_SURFACES = ("document.modelContext", "navigator.modelContext", "window.toolManager")
PUBLIC_FINDING_CODES = set("""
    auth_required body_incomplete card_not_json challenge_header_absent cors_expose_headers_missing
    header_block_over_8190 header_line_near_limit http_not_found http_server_error http_status
    initialize_not_jsonrpc initialize_rejected initialize_transport initialize_version jsonrpc_batch
    jsonrpc_version legacy_agent_json_missing legacy_agent_json_served llms_txt_broken llms_txt_empty
    llms_txt_html llms_txt_missing_h1 llms_txt_truncated manifest_not_json manifest_shape mcp_not_found
    method_not_allowed missing_field no_envelope payment_handlers_absent payment_required_absent
    payment_required_line_near_limit payment_required_line_over_limit payment_required_undecodable
    payment_required_value_over_limit probe_failed registry_flag_missing registry_not_latest
    registry_status response_header_block_near_limit tags_not_array tags_over_cap ucp_profile_missing
""".split())
PUBLIC_FINDING_CODES.update(
    f"{name}_{kind}" for name in ("auth", "billing")
    for kind in ("absent", "case_mismatch", "unreachable", "transport", "truncated", "html",
                 "empty", "case_body_differs")
)
CLAIM_FIELDS = {
    "cdp_bazaar_pagination_total": "pagination.total",
    "mcp_registry_page_count": "metadata.count",
    "a2a_registry_total": "total",
    "mpp_catalog": "services",
    "quality_fields": "quality.l30DaysTotalCalls, quality.l30DaysUniquePayers, quality.lastCalledAt",
}
HISTORICAL_INIT_MATCH = "parsed_offered_version_match"


def public_url(value):
    """Keep an HTTPS display URL without credentials, queries, or fragments."""
    if not isinstance(value, str) or len(value) > 2048:
        return None
    # urlsplit can silently remove control characters before parsing.
    if re.search(r"[\x00-\x20\x7f\\]", value):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname:
            return None
        host = idna_host(parsed.hostname)
        port = parsed.port
        if ":" in host:
            host = f"[{ipaddress.IPv6Address(host)}]"
        elif not re.fullmatch(r"[a-zA-Z0-9.-]+", host):
            return None
    except (UnicodeError, ValueError):
        return None
    path = unquote(parsed.path)
    if re.search(r"[\x00-\x20\x7f\\@?&#=<>]", path):
        return None
    authority = f"{host}:{port}" if port is not None else host
    return f"https://{authority}{parsed.path}"


def public_scalars(item, fields):
    result = {}
    for key in fields.split():
        if key in item:
            value = item[key]
            bounded = isinstance(value, bool) or (type(value) is int and 0 <= value < 2**53)
            result[key] = value if bounded else None
    return result


def public_choice(value, choices, other=None):
    return value if isinstance(value, str) and value in choices else other


def public_pattern(value, pattern):
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


def public_wire(item, *, transport_error=True):
    wire = public_scalars(item, """
        status elapsed_ms redirect_hops attempts header_block_bytes max_header_line_bytes
        payment_required_line_bytes payment_required_value_bytes payment_required_reconstructed_line_bytes
        raw_payment_required_line_bytes full_response_header_bytes body_bytes body_truncated tags_count
        tags_checked bazaar_header_ready expose_wildcard expose_token_payment_required
        exposes_payment_required acao_covers_probe_origin browser_exposable_bazaar_header
        browser_readable_402 www_authenticate_present paid tools_call payment_header_sent posted
    """)
    for key in ("header_block_sha256", "body_sha256", "payment_required_line_sha256", "sha256"):
        if key in item:
            wire[key] = public_pattern(item[key], r"[a-f0-9]{64}")
    for key in ("url", "final_url"):
        if key in item:
            wire[key] = public_url(item[key])
    for key in ("http_request_version", "response_http_version"):
        if key in item:
            wire[key] = public_choice(item[key], ("HTTP/1.0", "HTTP/1.1"))
    if "fetched_at" in item:
        wire["fetched_at"] = public_pattern(item["fetched_at"], r"[0-9T:+.Z-]{20,32}")
    if "body_sha256_scope" in item:
        wire["body_sha256_scope"] = public_choice(item["body_sha256_scope"], ("full", "prefix"))
    if "content_type" in item:
        wire["content_type"] = public_choice(item["content_type"], PUBLIC_CONTENT_TYPES, "other")
    if "dead_host" in item:
        wire["dead_host"] = public_choice(item["dead_host"], ("x-vercel-error DEPLOYMENT_DISABLED", "parked domain"))
    if transport_error and "error" in item:
        wire["transport_error_observed"] = bool(item["error"] and item.get("status") is None)
    return wire


def public_initialize(item, historical):
    init = public_wire(item, transport_error=False)
    init.update(public_scalars(item, "attempted tools_call_sent session_header_present"))
    if not init.get("attempted"):
        return init
    outcome = public_choice(item.get("outcome"), (
        "accepted", "http_error", "jsonrpc_error", "transport_error", "version_mismatch",
    ), "unknown")
    if historical and outcome == "accepted":
        outcome = HISTORICAL_INIT_MATCH
    init.update({
        "outcome": outcome,
        "request_method": "initialize",
        "protocol_version_offered": INIT_PROTOCOL,
        "response_protocol_version": public_pattern(item.get("response_protocol_version"), r"[0-9]{4}-[0-9]{2}-[0-9]{2}"),
        "jsonrpc": public_choice(item.get("jsonrpc"), ("json", "sse")),
        "trigger": public_choice(item.get("trigger"), (
            "get_200_event_stream", "get_405_allow_post", "registry_streamable_http",
        )),
        "post_url": public_url(item.get("post_url")),
    })
    return init


def public_row(row, historical, prior_urls):
    result = public_wire(row)
    origin = row.get("access_control_allow_origin")
    allow = {method.strip() for method in str(row.get("allow") or "").upper().split(",")}
    result.update({
        "id": public_pattern(row.get("id"), r"(?:x402|mpp|mcp|a2a|ucp|storefront)-[0-9]{3,8}"),
        "protocol": public_choice(row.get("protocol"), PROTOCOL_ORDER),
        "verdict": public_choice(row.get("verdict"), ("PASS", "WARN", "FAIL")),
        "method": "GET",
        "source": public_choice(row.get("source"), PUBLIC_SOURCES),
        "sources": [name for name in PUBLIC_SOURCES if name in row.get("sources", ())],
        "commercial_cors": row.get("commercial_cors") is True,
        "retained_from_v4": row.get("retained_from_v4") is True,
        "input_url_in_v4": row.get("url") in prior_urls,
        "registry_entry_observed": bool(row.get("registry_name")),
        "registry_is_latest": public_scalars(row, "registry_is_latest").get("registry_is_latest"),
        "registry_status": public_choice(row.get("registry_status"), ("active", "deprecated")),
        "registry_remote_type": public_choice(row.get("registry_remote_type"), ("streamable-http", "sse")),
        "access_control_allow_origin": public_choice(origin, ("*", ORIGIN), "other" if origin else None),
        "allow": ", ".join(method for method in PUBLIC_METHODS if method in allow),
        "measurement_cohort": "v5-live",
        "mcp_initialize": public_initialize(row.get("mcp_initialize") or {}, historical),
        "findings": [
            {"severity": public_choice(item.get("severity"), ("error", "warning"), "other"),
             "code": public_choice(item.get("code"), PUBLIC_FINDING_CODES, "other")}
            for item in row.get("findings", ())
        ],
    })
    challenge = row.get("challenge")
    result["challenge"] = None
    if isinstance(challenge, dict):
        result["challenge"] = {
            **public_scalars(challenge, """
                decoded listed_amount_is_not_a_receipt x402_version accepts_count bazaar_present
                bazaar_info bazaar_schema resource_tag_count description_length
            """),
            "amount_present": bool(challenge.get("amount")),
            "asset_present": bool(challenge.get("asset")),
            "network_present": bool(challenge.get("network")),
            "scheme": public_choice(challenge.get("scheme"), ("exact", "upto")),
            "bazaar_input_type": public_choice(challenge.get("bazaar_input_type"), ("http",)),
            "bazaar_input_method": public_choice(challenge.get("bazaar_input_method"), PUBLIC_METHODS),
        }
    bazaar = row.get("extensions_bazaar")
    result["extensions_bazaar"] = None
    if isinstance(bazaar, dict):
        result["extensions_bazaar"] = {
            **public_scalars(bazaar, "info schema"),
            "header_source": public_choice(bazaar.get("header_source"), ("payment-required",)),
        }
    if "documents" in row:
        result["documents"] = [
            {**public_wire(item), **public_scalars(item, "fetched"),
             "path": public_choice(item.get("path"), STORE_PATHS)}
            for item in row["documents"]
        ]
    return result


def public_survey(item):
    survey = public_wire(item)
    survey.update(public_scalars(item, """
        document_model_context navigator_model_context window_tool_manager real_script
        docs_mention docs_mention_only external_scripts_fetched external_script_errors
    """))
    survey["webmcp_detected"] = public_choice(item.get("webmcp_detected"), ("real_script", "docs_mention", "none"))
    survey["layers"] = {
        name: public_scalars(layer, "fetched " + " ".join(WEBMCP_SURFACES))
        for name, layer in item["layers"].items() if name in ("inline", "mjs", "chunks", "markup")
    }
    for key in ("surfaces_real_script", "surfaces_docs_mention"):
        survey[key] = [name for name in item[key] if name in WEBMCP_SURFACES]
    return survey


def project_public_document(document, prior_urls, *, historical=False):
    """Publish protocol measurements while keeping response text and full URL identities private."""
    raw_rows = document["results"]
    rows = [public_row(item, historical, prior_urls) for item in raw_rows]
    final_ids = {}
    for raw, row in zip(raw_rows, rows):
        if raw.get("final_url"):
            # Ordinals preserve final URL equivalence without encoding undisclosed components.
            row["final_url_id"] = final_ids.setdefault(raw["final_url"], len(final_ids) + 1)
        else:
            row["final_url_id"] = None

    # These metadata sections are assembled by this runner from local constants and counts.
    result = {key: document[key] for key in (
        "artifact", "title", "contact", "posted", "verified_receipts_at_or_above_10_usd", "probe",
        "discovery", "new_live_targets", "inherited_targets", "prior_artifact", "prior_targets",
        "progression",
    )}
    result["source_claims"] = {
        key: {"label": "source_claim", "field": field,
              **public_scalars(document["source_claims"][key], "value services_in_fetched_document")}
        for key, field in CLAIM_FIELDS.items() if key in document["source_claims"]
    }
    commercial = document["commercial_cors"]
    result["commercial_cors"] = {
        "path": "experiments/commercial-cors-audit-v1/results-2026-12-03.json",
        **public_scalars(commercial, "source_rows folded"),
        "urls": [public_url(url) for url in commercial["urls"]],
    }
    units = document["units_catalog"]
    result["units_catalog"] = {**public_wire(units), **public_scalars(units, "loaded records bytes")}
    for key in ("filtered_dead_hosts", "filtered_not_live"):
        result[key] = [
            {**public_wire(item), "protocol": public_choice(item.get("protocol"), PROTOCOL_ORDER),
             "reason": "dead_host" if key == "filtered_dead_hosts" else "not_kept"}
            for item in document[key]
        ]
    result["counts"] = count_rows(rows)
    result["mcp_initialize_summary"] = init_summary(rows, historical=historical)
    result["webmcp_survey"] = [public_survey(item) for item in document["webmcp_survey"]]
    result["webmcp_summary"] = summarize_webmcp(result["webmcp_survey"])
    result["failure_modes"] = [
        {**public_scalars(item, "count errors warnings"),
         "code": public_choice(item.get("code"), PUBLIC_FINDING_CODES, "other"),
         "example_protocol": public_choice(item.get("example_protocol"), PROTOCOL_ORDER)}
        for item in document["failure_modes"]
    ]
    result["results"] = rows
    result["evidence"] = {
        "public_projection_version": 1,
        "kind": "historical_snapshot" if historical else "captured_http_run",
        "distinct_input_urls": len({row["url"] for row in raw_rows}),
        "distinct_final_urls": len(final_ids),
        "distinct_public_input_urls": len({row["url"] for row in rows if row["url"]}),
        "distinct_public_final_urls": len({row["final_url"] for row in rows if row["final_url"]}),
        "browser_readable_402": "response_header_screen",
        "webmcp_detected": "lexical_script_and_markup_screen",
    }
    if historical:
        result["probe"] = {
            **result["probe"],
            "post_scope": "Historical JSON-RPC initialize requests. No tools/call, tools/list, or payment header.",
        }
    return result


def init_summary(rows, *, historical=False):
    match = HISTORICAL_INIT_MATCH if historical else "accepted"
    total = "parsed_offered_version_matches" if historical else "verified_initialize_results"
    verdicts = "parsed_match_verdict" if historical else "verified_result_verdict"
    summary = {
        "attempted": 0,
        total: 0,
        "tools_call_sent": 0,
        "paid": False,
        "offered_protocol_version": INIT_PROTOCOL,
        "response_protocol_version": {},
        "outcomes": {},
        "triggers": {},
        verdicts: {},
    }
    for row in rows:
        init = row.get("mcp_initialize") or {}
        if init.get("tools_call_sent"):
            summary["tools_call_sent"] += 1
        if not init.get("attempted"):
            continue
        summary["attempted"] += 1
        outcome = init.get("outcome") or "unknown"
        summary["outcomes"][outcome] = summary["outcomes"].get(outcome, 0) + 1
        trigger = init.get("trigger") or "unspecified"
        summary["triggers"][trigger] = summary["triggers"].get(trigger, 0) + 1
        if outcome == match:
            summary[total] += 1
            version = init.get("response_protocol_version") or "missing"
            summary["response_protocol_version"][version] = summary["response_protocol_version"].get(version, 0) + 1
            summary[verdicts][row["verdict"]] = summary[verdicts].get(row["verdict"], 0) + 1
    return summary


def progression_from_files():
    rows = []
    for artifact, path in (
        ("2026-12-02", ROOT / "conformance-index" / "index-2026-12-02.json"),
        ("2026-12-03", ROOT / "conformance-index" / "index-2026-12-03.json"),
        ("2026-12-03-v3", ROOT / "conformance-index" / "index-2026-12-03-v3.json"),
        ("2026-12-03-v4", PRIOR_PATH),
    ):
        try:
            data = load_json(path)
            counts = data["counts"]
            rows.append({
                "artifact": artifact,
                "targets": counts["targets"],
                "PASS": counts["PASS"],
                "WARN": counts["WARN"],
                "FAIL": counts["FAIL"],
            })
        except (OSError, ValueError, KeyError):
            continue
    return rows


def percent(part, whole):
    if not whole:
        return "0.0"
    return f"{(100.0 * part / whole):.1f}"


def render_report(document):
    counts = document["counts"]
    browser = counts["browser_402"]
    probe = document["probe"]
    evidence = document["evidence"]
    historical = evidence["kind"] == "historical_snapshot"
    initialize = document["mcp_initialize_summary"]
    lines = [
        "# Live Public Agent Protocol Conformance Index",
        "",
        f"Artifact: {document['artifact']}",
        f"Probe started: {probe['started_at']}",
        f"Probe finished: {probe['finished_at']}",
        f"Contact: {CONTACT}",
        "Posted: false",
        "",
        ("This is an offline public projection of a stored unpaid HTTP/1.1 snapshot. Statuses, verdicts, and cohort totals describe that snapshot."
         if historical else "This file records one unpaid HTTP/1.1 run."),
        "The run used GET and JSON-RPC POST initialize with offered protocolVersion 2025-03-26. Initialization can create server session state. No tools/call, tools/list, or payment was sent.",
        "",
        f"Requests used `{probe['user_agent']}` and `{probe['qa_header']}`. Research method: {probe['research_method']}.",
        "",
        "Six measurement dimensions are recorded: x402, mcp, a2a, storefront, webmcp_detected, and browser_readable_402. browser_exposable_bazaar_header is the bazaar half of that sixth dimension. Both fields are measured on every HTTP 402 row.",
        "",
        "browser_readable_402 is true only when Access-Control-Expose-Headers names PAYMENT-REQUIRED and Access-Control-Allow-Origin covers the probe origin (https://example.com or *). A wildcard star in Access-Control-Expose-Headers is false, including when the star sits beside the payment name. This rule treats Access-Control-Allow-Origin * with Access-Control-Allow-Credentials true as inadequate. It is a response-header screen. It excludes OPTIONS, browser execution, and the full CORS checker verdict.",
        "",
        "browser_exposable_bazaar_header is true only when the row is HTTP 402, the PAYMENT-REQUIRED header has extensions.bazaar with both an info object and a schema object, and the expose list names PAYMENT-REQUIRED without a wildcard star.",
        "",
        "Three payment header sizes are stored when a PAYMENT-REQUIRED line is present: raw_payment_required_line_bytes (the on-wire line including CRLF), payment_required_value_bytes (the bytes after the colon and one space), and full_response_header_bytes (the status line, every header line, and the blank line). The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, which is value bytes plus 20. The raw line uses the same bands as earlier runs: 6500 bytes or fewer PASS, 6501 through 8190 WARN, above 8190 FAIL. A value over 8190 bytes fails. A full header block over 8190 bytes fails. resource.tags over 5 fails. A response with x-vercel-error DEPLOYMENT_DISABLED, or an HTML parked-domain body, is left out.",
        "",
        "webmcp_detected keeps three surfaces separate: document.modelContext, navigator.modelContext, and window.toolManager. real_script marks a text match in inline script content or a selected external script. docs_mention marks a match in the remaining markup. docs_mention_only marks a markup match without a script text match. These labels do not establish registration or runtime behavior.",
        "",
        "Catalog pagination.total and quality.* are source_claim fields. They are not measured endpoint counts, not receipts, and not revenue. Synthetic QA probes use X-Pilot-QA: 1. They count as agent traffic. They are not customer revenue and they are not outside demand.",
        "",
        "## Rates",
        "",
        (
            f"Targets: {counts['targets']}. "
            f"PASS {counts['PASS']} ({percent(counts['PASS'], counts['targets'])}%). "
            f"WARN {counts['WARN']} ({percent(counts['WARN'], counts['targets'])}%). "
            f"FAIL {counts['FAIL']} ({percent(counts['FAIL'], counts['targets'])}%)."
        ),
        f"The captured cohort contains {evidence['distinct_input_urls']} unique input URLs and "
        f"{evidence['distinct_final_urls']} distinct final URLs. "
        f"HTTP status observed for {counts['http_status_observed']} records. "
        "The cohort includes authentication, payment, and other error statuses.",
        f"After removing URL credentials, query strings, and fragments, the public display has "
        f"{evidence['distinct_public_input_urls']} distinct input URLs and "
        f"{evidence['distinct_public_final_urls']} distinct final URLs. "
        "Row IDs preserve input records. final_url_id groups the original final URLs within this snapshot.",
        "The public schema keeps response categories, shape flags, sizes, and digests. It omits remote message and name text, challenge URLs, and free-form catalog descriptions.",
        f"Input URLs also present in artifact 2026-12-03-v4: {document['inherited_targets']}.",
        f"Input URLs absent from artifact 2026-12-03-v4: {document['new_live_targets']}.",
        "Verified receipts at or above 10 USD: 0.",
        "Posted: false.",
        "",
        "| Protocol | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for protocol, block in sorted(counts["by_protocol"].items(), key=lambda item: (PROTOCOL_ORDER.get(item[0], 9), item[0])):
        lines.append(
            f"| {protocol} | {block['targets']} | {block['PASS']} | {block['WARN']} | {block['FAIL']} | "
            f"{percent(block['PASS'], block['targets'])} | {percent(block['WARN'], block['targets'])} | "
            f"{percent(block['FAIL'], block['targets'])} |"
        )
    lines.extend([
        "",
        "## browser_readable_402",
        "",
        (
            f"HTTP 402 rows: {browser['http_402']}. "
            f"browser_exposable_bazaar_header: {browser['browser_exposable_bazaar_header']}. "
            f"browser_readable_402: {browser['browser_readable_402']}. "
            f"Expose names PAYMENT-REQUIRED without a wildcard star: {browser['exposes_payment_required']}. "
            f"Expose wildcard star: {browser['expose_wildcard']}."
        ),
        (
            f"x402 HTTP 402 rows: {counts['bazaar_header_ready']['http_402']}. "
            f"bazaar_header_ready: {counts['bazaar_header_ready']['ready']} "
            f"({percent(counts['bazaar_header_ready']['ready'], counts['bazaar_header_ready']['http_402'])}%)."
        ),
        "",
        "## MCP initialize",
        "",
        (
            f"Rows recording POST initialize: {initialize['attempted']}. "
            f"tools/call sent: {initialize['tools_call_sent']}. "
            f"Offered protocolVersion: {INIT_PROTOCOL}."
        ),
        (f"{initialize['parsed_offered_version_matches']} historical records contain a parsed offered-version match. "
         "The snapshot lacks the response evidence needed to establish correlated successful initialization."
         if historical else f"Verified correlated initialize results: {initialize['verified_initialize_results']}."),
        "",
        "## webmcp_detected",
        "",
    ])
    web = document["webmcp_summary"]
    lines.append(
        f"Pages fetched: {web['fetched']}. Live HTTP 200: {web['live_http_200']}. "
        f"real_script: {web['real_script']}. docs_mention: {web['docs_mention']}. "
        f"docs_mention_only: {web['docs_mention_only']}. none: {web['none']}."
    )
    lines.append(
        "Real-script surfaces: "
        f"document.modelContext {web['surfaces_real_script']['document.modelContext']}, "
        f"navigator.modelContext {web['surfaces_real_script']['navigator.modelContext']}, "
        f"window.toolManager {web['surfaces_real_script']['window.toolManager']}."
    )
    lines.append(
        "Docs-mention surfaces: "
        f"document.modelContext {web['surfaces_docs_mention']['document.modelContext']}, "
        f"navigator.modelContext {web['surfaces_docs_mention']['navigator.modelContext']}, "
        f"window.toolManager {web['surfaces_docs_mention']['window.toolManager']}."
    )
    lines.append(
        "Layers fetched: "
        f"inline {web['layers_fetched']['inline']}, "
        f".mjs {web['layers_fetched']['mjs']}, "
        f"chunks {web['layers_fetched']['chunks']}."
    )
    lines.extend(["", "## Source claims", ""])
    lines.append("These values are labeled source_claim. They are not the target denominator.")
    for key, claim in document["source_claims"].items():
        if isinstance(claim, dict) and claim.get("label") == "source_claim":
            value = claim.get("value", claim.get("services_in_fetched_document"))
            if value is not None:
                lines.append(f"- {CLAIM_FIELDS[key]} = {value}.")
    lines.extend([
        "",
        "## QA probes",
        "",
        "X-Pilot-QA: 1 is on every request. qa_probes_are_customer_revenue: false. qa_probes_count_as_outside_demand: false. qa_probes_count_as_agent_traffic: true. Verified receipts at or above 10 USD: 0.",
        "",
        "## Progression",
        "",
        "| Run | Targets | PASS | WARN | FAIL |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    for item in document["progression"]:
        lines.append(f"| {item['artifact']} | {item['targets']} | {item['PASS']} | {item['WARN']} | {item['FAIL']} |")
    lines.extend(["", "## Discovery", ""])
    for key, value in sorted(document["discovery"].items()):
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Failure modes", "", "| Mode | Count | Example protocol |", "| --- | ---: | --- |"])
    for mode in document["failure_modes"][:20]:
        lines.append(f"| {mode['code']} | {mode['count']} | {mode['example_protocol']} |")
    lines.extend([
        "",
        "## Commercial rows",
        "",
        f"Folded commercial x402 URLs: {document['commercial_cors']['folded']}. Source rows: {document['commercial_cors']['source_rows']}.",
        "",
        f"Contact: {CONTACT}",
        "",
    ])
    return "\n".join(lines)


def assign_ids(rows):
    rows.sort(key=lambda row: (PROTOCOL_ORDER.get(row["protocol"], 9), row["url"]))
    counters = {}
    for row in rows:
        counters[row["protocol"]] = counters.get(row["protocol"], 0) + 1
        row["id"] = f"{row['protocol']}-{counters[row['protocol']]:03d}"


def build_document(rows, dropped, prior_urls, commercial_urls, claims, stats, survey, units_meta, units_index, started):
    assign_ids(rows)
    counts = count_rows(rows)
    urls = [row["url"] for row in rows]
    inherited = [url for url in urls if url in prior_urls]
    new_urls = [url for url in urls if url not in prior_urls]
    commercial_hit = [url for url in commercial_urls if url in set(urls)]
    progression = progression_from_files()
    progression.append({
        "artifact": ARTIFACT,
        "targets": counts["targets"],
        "PASS": counts["PASS"],
        "WARN": counts["WARN"],
        "FAIL": counts["FAIL"],
    })
    dead = [item for item in dropped if item.get("dead_host")]
    not_live = [item for item in dropped if not item.get("dead_host")]
    claims.setdefault("quality_fields", {
        "field": "quality.l30DaysTotalCalls, quality.l30DaysUniquePayers, quality.lastCalledAt",
        "label": "source_claim",
        "note": "Bazaar quality.* values were not copied onto rows and were not used as receipts, revenue, or the target count.",
    })
    document = {
        "artifact": ARTIFACT,
        "title": "Live Public Agent Protocol Conformance Index",
        "contact": CONTACT,
        "posted": False,
        "verified_receipts_at_or_above_10_usd": 0,
        "probe": {
            "methods": ["GET", "POST"],
            "http_request_version": "HTTP/1.1",
            "post_scope": "At most one JSON-RPC initialize per eligible probe. No tools/call, tools/list, or payment header.",
            "user_agent": USER_AGENT,
            "qa_header": "X-Pilot-QA: 1",
            "origin": ORIGIN,
            "accept_encoding": "identity",
            "paid": False,
            "tools_call": False,
            "payment_header_sent": False,
            "posted": False,
            "research_method": RESEARCH_METHOD,
            "dimensions": [
                "x402",
                "mcp",
                "a2a",
                "storefront",
                "webmcp_detected",
                "browser_readable_402",
            ],
            "browser_dimension_fields": [
                "browser_exposable_bazaar_header",
                "browser_readable_402",
            ],
            "byte_accounting": [
                "raw_payment_required_line_bytes",
                "payment_required_value_bytes",
                "full_response_header_bytes",
            ],
            "line_pass_max_bytes": LINE_PASS_MAX,
            "line_warn_max_bytes": LINE_WARN_MAX,
            "header_block_fail_bytes": LINE_WARN_MAX,
            "tag_cap": 5,
            "dead_host_filter": "x-vercel-error DEPLOYMENT_DISABLED or a parked-domain body",
            "verified_receipts_at_or_above_10_usd": 0,
            "qa_probes_are_customer_revenue": False,
            "qa_probes_count_as_outside_demand": False,
            "qa_probes_count_as_agent_traffic": True,
            "qa_probe_note": "Synthetic QA probes are agent traffic. They are not customer revenue and they are not outside demand.",
            "usdc_base": {
                "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
                "network": "eip155:8453",
                "decimals": 6,
                "read": "listed in the unpaid challenge when the server sends it",
                "paid": False,
            },
            "started_at": started,
            "finished_at": utc_now(),
        },
        "source_claims": claims,
        "discovery": stats,
        "commercial_cors": {
            "path": "experiments/commercial-cors-audit-v1/results-2026-12-03.json",
            "source_rows": len(commercial_urls),
            "folded": len(commercial_hit),
            "urls": commercial_hit,
        },
        "units_catalog": {key: value for key, value in units_meta.items() if key != "by_code_size"},
        "filtered_dead_hosts": dead,
        "filtered_not_live": not_live[:400],
        "new_live_targets": len(new_urls),
        "inherited_targets": len(inherited),
        "prior_artifact": "2026-12-03-v4",
        "prior_targets": len(prior_urls),
        "progression": progression,
        "counts": counts,
        "webmcp_survey": survey,
        "failure_modes": engine().failure_modes(rows, units_index),
        "results": rows,
    }
    return scrub(document)


def self_check(document, prior_urls, commercial_urls):
    problems = []
    urls = [row["url"] for row in document["results"]]
    if len(urls) < 460:
        problems.append(f"targets {len(urls)} < 460")
    if len(urls) != len(set(urls)):
        problems.append("duplicate urls")
    new_urls = [url for url in urls if url not in prior_urls]
    if len(new_urls) < 75:
        problems.append(f"new urls {len(new_urls)} < 75")
    missing = [url for url in commercial_urls if url not in set(urls)]
    if missing:
        problems.append(f"commercial missing {len(missing)}")
    if document["posted"] is not False:
        problems.append("posted")
    if document["verified_receipts_at_or_above_10_usd"] != 0:
        problems.append("receipts")
    text = json.dumps(document)
    if "\u2014" in text or "\u2013" in text:
        problems.append("dash")
    for row in document["results"]:
        if row.get("dead_host"):
            problems.append("dead " + row["url"])
            break
        if row.get("status") == 402 and row.get("raw_payment_required_line_bytes") is not None:
            raw = row["raw_payment_required_line_bytes"]
            value = row["payment_required_value_bytes"]
            recon = row["payment_required_reconstructed_line_bytes"]
            full = row["full_response_header_bytes"]
            if recon != value + 20 or not (19 <= raw - value <= 24) or not (full > raw):
                problems.append("bytes " + row["url"])
                break
    return problems


def write_outputs(document, prior_urls, *, historical=False):
    document = project_public_document(document, prior_urls, historical=historical)
    INDEX_PATH.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = render_report(document)
    report = scrub_text(report)
    REPORT_PATH.write_text(report, encoding="utf-8")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Probe the v5 conformance index. Contact: contact@neomorphic.io")
    parser.add_argument("--timeout", type=float, default=8.0)
    parser.add_argument("--concurrency", type=int, default=14)
    parser.add_argument("--skip-webmcp", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    if b"tools/call" in INIT_BODY or b"tools/list" in INIT_BODY:
        raise SystemExit("initialize body is not read-only")
    args = parse_args(argv)
    started = utc_now()
    book = Book()
    prior, _commercial, prior_urls, commercial_urls = add_retained_and_commercial(book)
    claims = {}
    stats = {}
    discover_bazaar(book, BAZAAR_OFFSETS, 4, stats, claims)
    discover_mcp(book, stats, claims)
    discover_a2a(book, stats, claims)
    discover_mpp(book, stats, claims)
    discover_ucp(book, stats)
    eprint(f"candidates {len(book.specs)}")
    engine()
    kept, dropped, extras = probe_many(list(book.specs.values()), args.timeout, args.concurrency)
    for spec in extras:
        book.add(
            spec["url"],
            spec["protocol"],
            spec["source"],
            spec["source_detail"],
            force_initialize=spec.get("force_initialize"),
            registry_required=spec.get("registry_required"),
            registry=spec.get("registry"),
        )
    if extras:
        extra_kept, extra_dropped, _more = probe_many(extras, args.timeout, args.concurrency)
        kept.extend(extra_kept)
        dropped.extend(extra_dropped)
    siblings = [spec for spec in sibling_specs(book, kept) if spec["url"] not in book.specs]
    for spec in siblings:
        book.add(spec["url"], spec["protocol"], spec["source"], spec["source_detail"], sibling=True)
    if siblings:
        eprint(f"sibling cards {len(siblings)}")
        sib_kept, sib_dropped, _unused = probe_many(siblings, args.timeout, args.concurrency)
        kept.extend(sib_kept)
        dropped.extend(sib_dropped)
    def live_gap():
        urls = {row["url"] for row in kept}
        new_count = len([url for url in urls if url not in prior_urls])
        commercial_missing = [url for url in commercial_urls if url not in urls]
        return len(urls), new_count, commercial_missing

    targets, new_count, commercial_missing = live_gap()
    wave = 0
    while (targets < 470 or new_count < 90 or commercial_missing) and wave < 3:
        wave += 1
        eprint(f"wave {wave} targets {targets} new {new_count} commercial_missing {len(commercial_missing)}")
        extra_specs = []
        if commercial_missing:
            for url in commercial_missing:
                spec = book.specs.get(url)
                if spec:
                    extra_specs.append(spec)
        before = len(book.specs)
        added_urls = discover_bazaar(book, BAZAAR_WAVE[wave * 3:(wave + 1) * 3], 3, stats, claims)
        for url in added_urls:
            extra_specs.append(book.specs[url])
        pending = [spec for spec in extra_specs if spec["url"] not in {row["url"] for row in kept}]
        pending = pending[:180]
        if not pending:
            break
        wave_kept, wave_dropped, wave_extra = probe_many(pending, args.timeout, args.concurrency)
        kept.extend(wave_kept)
        dropped.extend(wave_dropped)
        if wave_extra:
            extra_kept, extra_dropped, _unused = probe_many(wave_extra, args.timeout, args.concurrency)
            kept.extend(extra_kept)
            dropped.extend(extra_dropped)
        targets, new_count, commercial_missing = live_gap()
        eprint(f"after wave {wave} targets {targets} new {new_count}")
        if len(book.specs) == before and not commercial_missing:
            break
    # Deduplicate kept by URL, prefer a row that has HTTP 402 browser fields when duplicated.
    by_url = {}
    for row in kept:
        current = by_url.get(row["url"])
        if current is None or (row.get("status") == 402 and current.get("status") != 402):
            by_url[row["url"]] = row
    rows = list(by_url.values())
    survey = [] if args.skip_webmcp else run_survey(prior, rows, args.timeout, args.concurrency)
    units_meta, units_index = attach_units(rows)
    document = build_document(
        rows, dropped, prior_urls, commercial_urls, claims, stats, survey, units_meta, units_index, started
    )
    problems = self_check(document, prior_urls, commercial_urls)
    if problems:
        eprint("SELF CHECK " + "; ".join(problems))
        return 2
    write_outputs(document, prior_urls)
    eprint(
        f"wrote {INDEX_PATH} targets {document['counts']['targets']} "
        f"new {document['new_live_targets']} commercial {document['commercial_cors']['folded']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
