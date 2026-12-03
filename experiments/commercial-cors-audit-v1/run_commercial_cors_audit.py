#!/usr/bin/env python3
"""Commercial x402 browser and WebMCP CORS readiness benchmark.

Unpaid HTTP/1.1 GET and OPTIONS probes only. No payment header. No tools/call.
Contact: contact@neomorphic.io. Research method: x-twitter-agentic-research v1.6.
License: MIT.

Reads conformance-index/index-2026-12-03-v4.json. Writes only beside this file.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import gzip
import hashlib
import ipaddress
import json
import re
import socket
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urljoin, urlsplit

CHECKER = "NeomorphicCommercialCorsAudit"
VERSION = "1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} ({CONTACT})"
RESEARCH_METHOD = "x-twitter-agentic-research v1.6"
ORIGIN = "https://example.com"
ARTIFACT = "commercial-cors-audit-v1"
OBSERVED_ON = "2026-12-03"
RESULTS_NAME = "results-2026-12-03.json"
REPORT_NAME = "COMMERCIAL-X402-CORS-REPORT-2026-12-03.md"
INDEX_NAME = "index-2026-12-03-v4.json"
ACTION_URL = (
    "https://github.com/epistemedeus/x402-data-gateway-skills/tree/main/"
    "actions/x402-cors-and-tags-check"
)
START_URL = "https://samedaydesk.com/start.md"
PASS_REFERENCE_MANIFEST = "https://agents.samedaydesk.com/.well-known/x402"
PASS_REFERENCE_MARKER = "seller-integrity-audit"
PASS_REFERENCE_VENDOR = "SameDayDesk"
HEADER_CAP = 131072
ENDPOINT_BODY_MAX = 16384
MANIFEST_BODY_MAX = 262144
MAX_REDIRECTS = 3
EM_DASH = chr(0x2014)
EN_DASH = chr(0x2013)
ABUSE_MARK = "abuse" + "@"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
REQUIRED_VENDORS = ("Massive", "Apify", "Bitrefill", "CoinGecko", "Brave Search")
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
CREDENTIAL_QUERY_KEYS = {
    "access_token",
    "api_key",
    "apikey",
    "auth",
    "authorization",
    "password",
    "sig",
    "signature",
    "token",
    "x-amz-signature",
    "x-goog-signature",
}
REDIRECTS = {301, 302, 303, 307, 308}
VENDOR_BY_HOST = {
    "agent.massive.com": "Massive",
    "agi.apify.com": "Apify",
    "api.bitrefill.com": "Bitrefill",
    "pro-api.coingecko.com": "CoinGecko",
    "search.agent.s.brave.app": "Brave Search",
    "api.nansen.ai": "Nansen",
    "x402.glassnode.com": "Glassnode",
    "api.financialdatasets.ai": "Financial Datasets",
    "api.flashpoint.ai": "Flashpoint",
    "api.onesource.io": "OneSource",
    "api.loyalspark.online": "LoyalSpark",
    "www.blockchainiq.co": "BlockchainIQ",
    "cheaptokens.ai": "CheapTokens",
    "blockrun.ai": "Blockrun",
    "www.api-xpay.com": "API XPay",
    "x402.asterpay.io": "Asterpay",
    "readfetch.com": "Readfetch",
    "convert.guru": "Convert Guru",
    "hotels.use.x402atlas.com": "x402 Atlas",
    "websearch.use.x402atlas.com": "x402 Atlas",
    "youtube.use.x402atlas.com": "x402 Atlas",
    "wiki.use.x402atlas.com": "x402 Atlas",
    "twitter.use.x402atlas.com": "x402 Atlas",
    "seo.openverbs.com": "OpenVerbs",
    "dex.rdxdata.xyz": "RDX Data",
    "proxy.suverse.io": "Suverse",
    "x402.clashofcoins.com": "Clash of Coins",
    "x402.ottoai.services": "Otto AI",
    "api.kadec0.xyz": "Kadec0",
    "api.crawlwitness.com": "CrawlWitness",
    "api.geoprimitives.dev": "Geoprimitives",
    "api.telemost.io": "Telemost",
    "agent.connskill.com": "Connskill",
    "agentalog.com": "Agentalog",
    "omniterminal.app": "OmniTerminal",
    "x402.klimalabs.com": "Klima Labs",
    "laso.finance": "Laso Finance",
    "liquidvision.app": "Liquid Vision",
    "api.prereason.com": "Prereason",
    "netintel.dev": "NetIntel",
    "crypto.apitoll.cloud": "Apitoll",
    "edgar.apitoll.cloud": "Apitoll",
    "gas.apitoll.cloud": "Apitoll",
    "news.apitoll.cloud": "Apitoll",
}
HERE = Path(__file__).resolve().parent


class UsageError(Exception):
    """The command line or a target cannot be used."""


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def eprint(message):
    print(message, file=sys.stderr, flush=True)


def sha256_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scrub_text(value):
    text = str(value).replace(EM_DASH, "-").replace(EN_DASH, "-")
    text = re.sub(re.escape(ABUSE_MARK) + r"\S*", CONTACT, text, flags=re.IGNORECASE)

    def repl(match):
        found = match.group(0)
        if found.lower() == CONTACT:
            return CONTACT
        return "[email]"

    return EMAIL_RE.sub(repl, text)


def scrub(value):
    if isinstance(value, str):
        return scrub_text(value)
    if isinstance(value, list):
        return [scrub(item) for item in value]
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            cleaned[scrub_text(key) if isinstance(key, str) else key] = scrub(item)
        return cleaned
    return value


def ascii_text(value, limit=500):
    chars = []
    for char in str(value or ""):
        if char in "\r\n\t":
            chars.append(" ")
        elif 32 <= ord(char) < 127:
            chars.append(char)
        else:
            chars.append("?")
    return "".join(chars)[:limit]


def public_copy_problems(text):
    problems = []
    if EM_DASH in text or ("\\" + "u2014") in text:
        problems.append("em dash")
    if EN_DASH in text or ("\\" + "u2013") in text:
        problems.append("en dash")
    if ABUSE_MARK.lower() in text.lower():
        problems.append("abuse address")
    emails = {item.lower() for item in EMAIL_RE.findall(text)}
    extra = emails - {CONTACT}
    if extra:
        problems.append("unexpected email")
    return problems


def percent_text(part, whole):
    if whole <= 0:
        return None
    value = (Decimal(part) * Decimal(100) / Decimal(whole)).quantize(
        Decimal("0.1"),
        rounding=ROUND_HALF_UP,
    )
    return f"{value:.1f}"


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


def guard_url(url):
    if not isinstance(url, str) or len(url) > 2048:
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
    query = parsed.query
    for part in query.split("&"):
        if not part:
            continue
        key = part.split("=", 1)[0].lower()
        if key in CREDENTIAL_QUERY_KEYS:
            raise UsageError("URL must not contain credentials")
    ips = lookup_ips(parsed.hostname)
    for ip in ips:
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


def build_request(method, parsed, preflight):
    if method not in {"GET", "OPTIONS"}:
        raise UsageError("method must be GET or OPTIONS")
    lines = [
        f"{method} {request_target(parsed)} HTTP/1.1",
        f"Host: {host_header(parsed)}",
        f"User-Agent: {USER_AGENT}",
        "X-Pilot-QA: 1",
        "Accept: application/json, text/plain, */*;q=0.1",
        "Accept-Encoding: identity",
        f"Origin: {ORIGIN}",
    ]
    if preflight:
        lines.append("Access-Control-Request-Method: GET")
        lines.append("Access-Control-Request-Headers: payment-signature")
    lines.append("Connection: close")
    return ("\r\n".join(lines) + "\r\n\r\n").encode("ascii")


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


def http_version(status_line):
    if not status_line:
        return None
    token = status_line.split(b" ", 1)[0].decode("latin-1", "replace").upper()
    if token.startswith("HTTP/"):
        return token
    return None


def header_maps(field_lines):
    first = {}
    lists = {}
    for line in field_lines:
        if b":" not in line:
            continue
        name, raw_value = line.split(b":", 1)
        if raw_value.startswith(b" "):
            raw_value = raw_value[1:]
        key = name.decode("latin-1", "replace").lower()
        value = raw_value.decode("latin-1", "replace")
        lists.setdefault(key, []).append(value)
        if key not in first:
            first[key] = value
    combined = {key: ", ".join(values) for key, values in lists.items()}
    return first, combined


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


def read_body(sock, buf, headers, max_body):
    encoding = (headers.get("transfer-encoding") or "").lower()
    if "chunked" in encoding:
        return read_chunked(sock, buf, max_body)
    length = headers.get("content-length")
    if length is not None and length.strip().isdigit():
        return read_exact(sock, buf, int(length.strip()), max_body)
    return read_until_close(sock, buf, max_body)


def blank_wire(url, method):
    return {
        "url": url,
        "final_url": url,
        "method": method,
        "status": None,
        "reason": "",
        "error": None,
        "status_line": b"",
        "header_block": b"",
        "field_lines": [],
        "headers_first": {},
        "headers": {},
        "body": b"",
        "body_truncated": False,
        "body_incomplete": False,
        "redirect_hops": 0,
        "elapsed_ms": 0,
        "attempts": 1,
    }


def transport_retry(error):
    if not error:
        return False
    text = error.lower()
    return (
        "timed out" in text
        or "timeout" in text
        or "connection refused" in text
        or "reset" in text
        or "temporary" in text
        or text.startswith("connectionerror")
        or text.startswith("timeouterror")
    )


def fetch_once(method, url, timeout, max_body, preflight):
    started = time.monotonic()
    wire = blank_wire(url, method)
    sock = None
    try:
        parsed = guard_url(url)
        port = parsed.port or 443
        sock = socket.create_connection((idna_host(parsed.hostname), port), timeout=timeout)
        sock.settimeout(timeout)
        context = ssl.create_default_context()
        sock = context.wrap_socket(sock, server_hostname=idna_host(parsed.hostname))
        sock.settimeout(timeout)
        sock.sendall(build_request(method, parsed, preflight))
        buf = b""
        while True:
            header, buf = read_headers(sock, buf)
            status_line, field_lines = split_header(header)
            status, reason = parse_status(status_line)
            if status == 100:
                continue
            break
        first, combined = header_maps(field_lines)
        try:
            body, truncated, incomplete = read_body(sock, buf, combined, max_body)
        except (TimeoutError, socket.timeout):
            body, truncated, incomplete = b"", True, True
        wire.update(
            {
                "status": status,
                "reason": ascii_text(reason, 80),
                "status_line": status_line,
                "header_block": header,
                "field_lines": field_lines,
                "headers_first": first,
                "headers": combined,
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


def fetch(method, url, timeout, max_body, preflight, follow, pacer):
    current = url
    seen = []
    hops = 0
    spent = 0
    while True:
        host = urlsplit(current).hostname or ""
        if pacer is not None and host:
            pacer.wait(host.lower())
        wire = fetch_once(method, current, timeout, max_body, preflight)
        spent += 1
        if transport_retry(wire.get("error")):
            if pacer is not None and host:
                pacer.wait(host.lower())
            wire = fetch_once(method, current, timeout, max_body, preflight)
            spent += 1
        wire["attempts"] = spent
        wire["url"] = url
        wire["final_url"] = current
        wire["redirect_hops"] = hops
        if not follow or wire.get("error") or wire.get("status") not in REDIRECTS:
            return wire
        location = (wire["headers_first"].get("location") or "").strip()
        if not location:
            return wire
        if hops >= MAX_REDIRECTS or current in seen:
            wire["error"] = "redirect limit" if hops >= MAX_REDIRECTS else "redirect loop"
            return wire
        seen.append(current)
        nxt = urljoin(current, location)
        try:
            guard_url(nxt)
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


def bazaar_header_ready_value(parsed):
    """True only when the header object carries bazaar info and schema objects."""
    if not isinstance(parsed, dict):
        return False
    extensions = parsed.get("extensions")
    if not isinstance(extensions, dict):
        return False
    bazaar = extensions.get("bazaar")
    if not isinstance(bazaar, dict):
        return False
    return isinstance(bazaar.get("info"), dict) and isinstance(bazaar.get("schema"), dict)


def split_header_list(value):
    if value is None:
        return []
    names = []
    for part in str(value).split(","):
        item = part.strip().strip('"').strip()
        if item:
            names.append(item)
    return names


def expose_info(value):
    names = split_header_list(value)
    lowered = {name.lower() for name in names}
    return {
        "present": value is not None,
        "wildcard": "*" in lowered,
        "payment_required": "payment-required" in lowered,
        "payment_response": "payment-response" in lowered,
    }


def allows_payment_signature(value):
    return "payment-signature" in {name.lower() for name in split_header_list(value)}


def allow_headers_wildcard(value):
    return "*" in {name.lower() for name in split_header_list(value)}


def acao_covers_probe(value):
    if value is None:
        return False
    token = str(value).strip()
    return token == "*" or token == ORIGIN


def scalar_text(value, limit=160):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float, str)):
        return ascii_text(value, limit)
    return None


def listed_price(document):
    accepts = document.get("accepts")
    if not isinstance(accepts, list):
        accepts = []
    first = next((item for item in accepts if isinstance(item, dict)), {})
    amount = first.get("amount")
    if amount is None:
        amount = first.get("maxAmountRequired")
    version = document.get("x402Version")
    if isinstance(version, bool) or not isinstance(version, int):
        version = None
    return {
        "x402_version": version,
        "accepts_count": len(accepts),
        "listed_amount": scalar_text(amount, 80),
        "listed_asset": scalar_text(first.get("asset"), 120),
        "listed_network": scalar_text(first.get("network"), 80),
        "listed_scheme": scalar_text(first.get("scheme"), 40),
    }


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


def maybe_decompress(body, headers):
    encoding = (headers.get("content-encoding") or "").lower()
    if "gzip" in encoding and body:
        try:
            return gzip.decompress(body), "gzip"
        except OSError:
            return body, "gzip-failed"
    if "gzip" in encoding:
        return body, "gzip"
    return body, "identity"


def measure_wire(wire):
    header = wire.get("header_block") or b""
    lines = wire.get("field_lines") or []
    first = wire.get("headers_first") or {}
    combined = wire.get("headers") or {}
    line = payment_line(lines)
    value = payment_value(line) if line is not None else None
    expose_raw = combined.get("access-control-expose-headers")
    exposed = expose_info(expose_raw)
    allow_origin = first.get("access-control-allow-origin")
    credentials = str(first.get("access-control-allow-credentials") or "").strip().lower() == "true"
    bazaar_ready = False if wire.get("status") == 402 else None
    decode_error = None
    extensions = None
    price = {
        "x402_version": None,
        "accepts_count": None,
        "listed_amount": None,
        "listed_asset": None,
        "listed_network": None,
        "listed_scheme": None,
    }
    if line is not None and wire.get("status") == 402:
        try:
            document = decode_payment_document(value)
            node = document.get("extensions")
            bazaar = node.get("bazaar") if isinstance(node, dict) else None
            info_ready = isinstance(bazaar, dict) and isinstance(bazaar.get("info"), dict)
            schema_ready = isinstance(bazaar, dict) and isinstance(bazaar.get("schema"), dict)
            bazaar_ready = bazaar_header_ready_value(document)
            extensions = {
                "info": info_ready,
                "schema": schema_ready,
                "header_source": "payment-required",
            }
            price = listed_price(document)
        except (ValueError, UnicodeError, binascii.Error, RecursionError, json.JSONDecodeError):
            decode_error = "undecodable"
            bazaar_ready = False
    body, _encoding = maybe_decompress(wire.get("body") or b"", combined)
    dead = dead_host_reason(combined, body) if wire.get("status") else None
    scope = None
    if wire.get("status") is not None:
        scope = "prefix" if wire.get("body_truncated") or wire.get("body_incomplete") else "full"
    expose_stored = None if expose_raw is None else ascii_text(expose_raw, 4000)
    return {
        "http_version": http_version(wire.get("status_line") or b""),
        "status": wire.get("status"),
        "reason": ascii_text(wire.get("reason") or "", 80),
        "final_url": wire.get("final_url") or wire.get("url"),
        "redirect_hops": wire.get("redirect_hops") or 0,
        "elapsed_ms": wire.get("elapsed_ms") or 0,
        "attempts": wire.get("attempts") or 1,
        "error": ascii_text(wire.get("error"), 180) if wire.get("error") else None,
        "raw_payment_required_line_bytes": (len(line) + 2) if line is not None else None,
        "payment_required_value_bytes": len(value) if value is not None else None,
        "full_response_header_bytes": len(header) if wire.get("status") is not None else None,
        "bazaar_header_ready": bazaar_ready,
        "extensions_bazaar": extensions,
        "decode_error": decode_error,
        "access_control_allow_origin": ascii_text(allow_origin, 200) if allow_origin is not None else None,
        "access_control_allow_methods": ascii_text(combined.get("access-control-allow-methods"), 300)
        if combined.get("access-control-allow-methods") is not None
        else None,
        "access_control_allow_headers": ascii_text(combined.get("access-control-allow-headers"), 500)
        if combined.get("access-control-allow-headers") is not None
        else None,
        "access_control_expose_headers": expose_stored,
        "access_control_expose_headers_truncated": bool(expose_raw is not None and len(expose_raw) > 4000),
        "exposes_payment_required": exposed["payment_required"],
        "exposes_payment_response": exposed["payment_response"],
        "expose_wildcard": exposed["wildcard"],
        "allows_payment_signature": allows_payment_signature(combined.get("access-control-allow-headers")),
        "allow_headers_wildcard": allow_headers_wildcard(combined.get("access-control-allow-headers")),
        "acao_covers_probe_origin": acao_covers_probe(allow_origin),
        "allow_credentials": credentials,
        "content_type": ascii_text((first.get("content-type") or "").split(";", 1)[0].strip().lower(), 80),
        "dead_host": dead,
        "body_bytes": len(wire.get("body") or b"") if wire.get("status") is not None else None,
        "body_sha256": sha256_bytes(wire.get("body") or b"") if wire.get("status") is not None else None,
        "body_sha256_scope": scope,
        **price,
    }


def classify_get(measured):
    if measured.get("dead_host") or measured.get("error") or measured.get("status") is None:
        return "transport_or_dead"
    if measured.get("status") != 402:
        return "not_402"
    if measured.get("bazaar_header_ready") is not True:
        return "bazaar_not_ready"
    if not measured.get("exposes_payment_required"):
        return "silent_expose_fail"
    return "expose_pass"


def endpoint_record(spec, get_wire, options_wire):
    measured = measure_wire(get_wire)
    options = measure_wire(options_wire)
    browser_class = classify_get(measured)
    in_denominator = browser_class in {"silent_expose_fail", "expose_pass"}
    can_read = (
        browser_class == "expose_pass"
        and measured["exposes_payment_required"]
        and measured["acao_covers_probe_origin"]
    )
    return {
        "id": spec["id"],
        "vendor": spec["vendor"],
        "role": spec["role"],
        "required_brand": spec["required_brand"],
        "url": spec["url"],
        "index_id": spec.get("index_id"),
        "index_status": spec.get("index_status"),
        "manifest_url": spec["manifest_url"],
        "paid": False,
        "tools_call": False,
        "payment_header_sent": False,
        "browser_class": browser_class,
        "browser_silent_expose_fail": browser_class == "silent_expose_fail",
        "browser_can_read_payment_required": can_read,
        "in_headline_denominator": in_denominator,
        "get": measured,
        "options": options,
    }


def error_endpoint(spec, message):
    empty = blank_wire(spec["url"], "GET")
    empty["error"] = message
    options = blank_wire(spec["url"], "OPTIONS")
    options["error"] = message
    return endpoint_record(spec, empty, options)


def is_query_complete(url):
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    return bool(parsed.query)


def add_https_url(found, value):
    if not isinstance(value, str):
        return
    text = value.strip()
    if not text.startswith("https://") or text in found or len(text) > 2048:
        return
    try:
        parsed = urlsplit(text)
    except ValueError:
        return
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        return
    found.append(text)


def declared_resource_urls(payload):
    """Concrete https resource URLs a manifest already published.

    Query strings are kept only when the manifest wrote them. This function
    does not add query parameters.
    """
    found = []
    lists = []
    if isinstance(payload, dict):
        for key in ("items", "resources", "endpoints", "examples"):
            if isinstance(payload.get(key), list):
                lists.append(payload[key])
    elif isinstance(payload, list):
        lists.append(payload)
    for items in lists:
        for item in items:
            if isinstance(item, str):
                add_https_url(found, item)
                continue
            if not isinstance(item, dict):
                continue
            resource = item.get("resource")
            request = item.get("request") if isinstance(item.get("request"), dict) else {}
            added_resource = False
            if isinstance(resource, str):
                add_https_url(found, resource)
                added_resource = True
            elif isinstance(resource, dict):
                add_https_url(found, resource.get("url"))
                added_resource = isinstance(resource.get("url"), str)
            example = request.get("exampleUrl")
            if isinstance(example, str):
                add_https_url(found, example)
            elif not added_resource:
                add_https_url(found, request.get("url"))
                add_https_url(found, item.get("url"))
    return found


def select_pass_reference(payload):
    declared = declared_resource_urls(payload)
    result = {
        "declared_url_count": len(declared),
        "query_complete_url_count": sum(1 for url in declared if is_query_complete(url)),
        "url": None,
        "identity_id": None,
        "error": None,
    }
    if not isinstance(payload, dict):
        result["error"] = "manifest JSON is not an object"
        return result
    items = payload.get("items")
    if not isinstance(items, list):
        result["error"] = "manifest items list is missing"
        return result
    for item in items:
        if not isinstance(item, dict):
            continue
        identity = item.get("identity") if isinstance(item.get("identity"), dict) else {}
        resource = item.get("resource") if isinstance(item.get("resource"), dict) else {}
        ident = str(identity.get("id") or "")
        route = str(resource.get("routeTemplate") or "")
        if PASS_REFERENCE_MARKER not in ident and PASS_REFERENCE_MARKER not in route:
            continue
        request = item.get("request") if isinstance(item.get("request"), dict) else {}
        for candidate in (request.get("exampleUrl"), resource.get("url")):
            if (
                isinstance(candidate, str)
                and candidate.startswith("https://")
                and is_query_complete(candidate)
            ):
                result["identity_id"] = ident or route
                result["url"] = candidate
                return result
        result["error"] = "published seller-integrity-audit URL has no query string"
        return result
    result["error"] = "manifest published no query-complete seller-integrity-audit URL"
    return result


def manifest_score(status, declared_count, error, truncated, dead_host, parsed_ok):
    if dead_host or error or truncated or status is None or status != 200 or not parsed_ok:
        return "FAIL"
    if not declared_count:
        return "WARN"
    return "PASS"


def loads_json(body):
    try:
        parsed = json.loads(body.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        return None, type(exc).__name__
    if not isinstance(parsed, (dict, list)):
        return None, "not an object or list"
    return parsed, None


def manifest_record(host, wire, pass_reference_url=None, identity_id=None):
    combined = wire.get("headers") or {}
    body, _encoding = maybe_decompress(wire.get("body") or b"", combined)
    parsed = None
    parse_error = None
    truncated = bool(wire.get("body_truncated") or wire.get("body_incomplete"))
    if wire.get("status") == 200 and not wire.get("error") and not truncated:
        parsed, parse_error = loads_json(body)
    declared = declared_resource_urls(parsed) if parsed is not None else []
    query_count = sum(1 for url in declared if is_query_complete(url))
    dead = dead_host_reason(combined, body) if wire.get("status") else None
    error = wire.get("error") or parse_error
    score = manifest_score(
        wire.get("status"),
        len(declared),
        error,
        truncated,
        dead,
        parsed is not None,
    )
    measured = measure_wire(wire)
    record = {
        "host": host,
        "url": f"https://{host}/.well-known/x402",
        "http_version": measured["http_version"],
        "status": measured["status"],
        "error": ascii_text(error, 180) if error else None,
        "elapsed_ms": measured["elapsed_ms"],
        "attempts": measured["attempts"],
        "dead_host": dead,
        "body_truncated": truncated,
        "body_bytes": measured["body_bytes"],
        "body_sha256": measured["body_sha256"],
        "body_sha256_scope": measured["body_sha256_scope"],
        "content_type": measured["content_type"],
        "declared_url_count": len(declared) if parsed is not None and not truncated else None,
        "query_complete_url_count": query_count if parsed is not None and not truncated else None,
        "manifest_score": score,
        "access_control_allow_origin": measured["access_control_allow_origin"],
        "access_control_expose_headers": measured["access_control_expose_headers"],
        "exposes_payment_required": measured["exposes_payment_required"],
        "paid": False,
        "tools_call": False,
        "payment_header_sent": False,
        "counts_toward_silent_fail_percent": False,
    }
    if host == "agents.samedaydesk.com":
        record["pass_reference_url"] = pass_reference_url
        record["pass_reference_identity"] = identity_id
    return record


def default_index_path():
    for parent in HERE.parents:
        candidate = parent / "conformance-index" / INDEX_NAME
        if candidate.is_file():
            return candidate
    raise UsageError("conformance index file not found")


def cohort_from_index(document):
    rows = []
    seen = set()
    for row in document.get("results") or []:
        if row.get("protocol") != "x402" or row.get("status") != 402:
            continue
        url = row.get("url")
        if not isinstance(url, str) or url in seen:
            continue
        host = (urlsplit(url).hostname or "").lower()
        vendor = VENDOR_BY_HOST.get(host)
        if not vendor:
            continue
        seen.add(url)
        rows.append(
            {
                "id": row.get("id") or url,
                "vendor": vendor,
                "role": "index_cohort",
                "required_brand": vendor in REQUIRED_VENDORS,
                "url": url,
                "index_id": row.get("id"),
                "index_status": 402,
                "manifest_url": f"https://{host}/.well-known/x402",
            }
        )
    rows.sort(key=lambda item: (item["vendor"].lower(), item["url"]))
    return rows


def pass_reference_spec(url):
    return {
        "id": "pass-reference",
        "vendor": PASS_REFERENCE_VENDOR,
        "role": "pass_reference",
        "required_brand": False,
        "url": url,
        "index_id": None,
        "index_status": None,
        "manifest_url": PASS_REFERENCE_MANIFEST,
    }


def summarize_endpoints(rows):
    counts = {
        "endpoints": len(rows),
        "http_402": 0,
        "bazaar_ready": 0,
        "silent_expose_fail": 0,
        "expose_pass": 0,
        "bazaar_not_ready": 0,
        "not_402": 0,
        "transport_or_dead": 0,
        "silent_fail_with_allow_origin": 0,
        "expose_pass_missing_allow_origin": 0,
        "browser_can_read_payment_required": 0,
        "required_brand_bazaar_ready": 0,
        "required_brand_silent_expose_fail": 0,
        "required_brand_expose_pass": 0,
    }
    for row in rows:
        kind = row["browser_class"]
        counts[kind] = counts.get(kind, 0) + 1
        if row["get"].get("status") == 402 and not row["get"].get("dead_host") and not row["get"].get("error"):
            counts["http_402"] += 1
        if row.get("browser_can_read_payment_required"):
            counts["browser_can_read_payment_required"] += 1
        if kind == "silent_expose_fail" and row["get"].get("acao_covers_probe_origin"):
            counts["silent_fail_with_allow_origin"] += 1
        if kind == "expose_pass" and not row["get"].get("acao_covers_probe_origin"):
            counts["expose_pass_missing_allow_origin"] += 1
        if row.get("required_brand") and kind in {"silent_expose_fail", "expose_pass"}:
            counts["required_brand_bazaar_ready"] += 1
            if kind == "silent_expose_fail":
                counts["required_brand_silent_expose_fail"] += 1
            else:
                counts["required_brand_expose_pass"] += 1
    counts["bazaar_ready"] = counts["silent_expose_fail"] + counts["expose_pass"]
    counts["silent_expose_fail_percent"] = percent_text(
        counts["silent_expose_fail"],
        counts["bazaar_ready"],
    )
    counts["required_brand_silent_expose_fail_percent"] = percent_text(
        counts["required_brand_silent_expose_fail"],
        counts["required_brand_bazaar_ready"],
    )
    return counts


def headline_sentence(counts):
    percent = counts["silent_expose_fail_percent"]
    if percent is None:
        return "No Bazaar-ready commercial x402 API returned a live HTTP 402 on this run."
    return (
        f"{percent} percent of Bazaar-ready commercial x402 APIs "
        f"({counts['silent_expose_fail']} of {counts['bazaar_ready']}) silently fail in "
        f"browser and WebMCP agents because Access-Control-Expose-Headers omits PAYMENT-REQUIRED."
    )


def definition_text():
    return (
        "Denominator: live HTTP 402 rows whose PAYMENT-REQUIRED header contains bazaar info "
        "and bazaar schema as JSON objects. Numerator: those rows whose "
        "Access-Control-Expose-Headers omits PAYMENT-REQUIRED. A wildcard star does not expose "
        "that header. Manifest scores are not in this denominator. A listed_amount is the price "
        "in the header. It is not a paid receipt. Verified receipts at or above 10 USD: 0."
    )


def concrete_silent_sentence(endpoints):
    for row in endpoints:
        if not row.get("required_brand") or row.get("browser_class") != "silent_expose_fail":
            continue
        measured = row.get("get") or {}
        expose = measured.get("access_control_expose_headers")
        if not expose or not measured.get("acao_covers_probe_origin"):
            continue
        shown = str(expose).replace('"', "'")[:180]
        return (
            f"{row['vendor']} returns HTTP 402 with bazaar info and schema, and Allow-Origin covers the probe. "
            f"Access-Control-Expose-Headers is \"{shown}\". That list omits PAYMENT-REQUIRED."
        )
    return None


def reference_sentences(row):
    if row is None:
        return (
            "The SameDayDesk manifest did not publish a query-complete "
            "seller-integrity-audit URL on this run."
        )
    measured = row["get"]
    bazaar = "yes" if measured.get("bazaar_header_ready") else "no"
    expose = "yes" if measured.get("exposes_payment_required") else "no"
    silent = "yes" if row["browser_silent_expose_fail"] else "no"
    version = measured.get("http_version") or "none"
    status = measured.get("status")
    status_text = "none" if status is None else str(status)
    return (
        f"The verified PASS reference is the query-complete URL published by {PASS_REFERENCE_MANIFEST}. "
        f"This run kept the seller-integrity-audit exampleUrl only when that published URL already "
        f"included a query string. Selected URL: {row['url']}. "
        f"Live GET status: {status_text}. HTTP version: {version}. "
        f"Bazaar info and schema in the header: {bazaar}. "
        f"Access-Control-Expose-Headers names PAYMENT-REQUIRED: {expose}. "
        f"Browser silent expose fail: {silent}."
    )


def yn(value):
    return "yes" if value else "no"


def acao_cell(value):
    if value is None or value == "":
        return "none"
    token = str(value).strip()
    if token == "*":
        return "star"
    if token == ORIGIN:
        return "example.com"
    return "other"


def cell(value):
    if value is None:
        return "none"
    text = str(value).replace("|", "/").replace("\r", " ").replace("\n", " ")
    return text


def silent_cell(row):
    if row["browser_class"] == "silent_expose_fail":
        return "yes"
    if row["browser_class"] == "expose_pass":
        return "no"
    return "excluded"


def render_report(document):
    counts = document["counts"]
    headline = document["headline"]["sentence"]
    lines = [
        "# Commercial x402 browser and WebMCP CORS readiness",
        "",
        "posted: false",
        f"observed_on: {document['observed_on']}",
        f"contact: {CONTACT}",
        f"research_method: {RESEARCH_METHOD}",
        "paid: false",
        "tools_call: false",
        "external_posts: 0",
        "verified_receipts_at_or_above_10_usd: 0",
        "",
        f"**{headline}**",
        "",
        definition_text(),
        "",
        reference_sentences(document.get("pass_reference_row")),
        "",
        (
            "The MIT Action that checks this expose list is x402 CORS and tags check: "
            f"{ACTION_URL}. The start note is {START_URL}."
        ),
        "",
        (
            "Required brands in this run: Massive, Apify, Bitrefill, CoinGecko, and Brave Search. "
            f"{counts['required_brand_silent_expose_fail']} of "
            f"{counts['required_brand_bazaar_ready']} Bazaar-ready endpoints on those brands "
            f"omit PAYMENT-REQUIRED "
            f"({counts['required_brand_silent_expose_fail_percent'] or 'none'} percent)."
        ),
        "",
    ]
    example = concrete_silent_sentence(document["endpoints"])
    if example:
        lines.extend([example, ""])
    lines.extend([
        (
            f"Silent fails whose Allow-Origin already covers {ORIGIN} or a wildcard star: "
            f"{counts['silent_fail_with_allow_origin']}. "
            "On those APIs a cross-origin script can see the HTTP 402 and still cannot read "
            "PAYMENT-REQUIRED. "
            f"Expose passes that omit Allow-Origin for the probe: "
            f"{counts['expose_pass_missing_allow_origin']}. "
            "Those rows stay expose passes in the headline percent. A browser still needs an "
            "origin allow before it can read the header."
        ),
        "",
        "## Probe",
        "",
        "- Methods: GET and OPTIONS. Request version: HTTP/1.1.",
        f"- User-Agent: {USER_AGENT}",
        "- X-Pilot-QA: 1 on every request.",
        f"- Origin: {ORIGIN}",
        "- Accept-Encoding: identity.",
        "- OPTIONS preflight sends Access-Control-Request-Method: GET and Access-Control-Request-Headers: payment-signature.",
        "- No Payment-Signature header, no payment body, and no tools/call.",
        "- These probes are synthetic QA. Count them as agent traffic. Do not count them as customer revenue.",
        f"- Index read only: {document['index_input']['path']}. SHA-256: {document['index_input']['sha256']}.",
        f"- Requests sent: {document['probe']['requests_sent']}. Payment headers sent: 0.",
        "",
        "## Byte counts",
        "",
        "raw_payment_required_line_bytes is the PAYMENT-REQUIRED header line as received, including its CRLF. When several lines share that name, the longest line is measured.",
        "",
        "payment_required_value_bytes is the byte length after the colon, with one leading space removed when it is present.",
        "",
        "full_response_header_bytes is the status line, every header line, and the blank line that ends the header block.",
        "",
        "The bazaar check reads the PAYMENT-REQUIRED header value. A JSON body is not an input to bazaar_header_ready.",
        "",
        "## Endpoints",
        "",
        "| Vendor | GET | HTTP | Bazaar | Allow-Origin | Exposes PAYMENT-REQUIRED | Silent fail | Line | Value | Full header | OPTIONS | URL |",
        "| --- | ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ])
    for row in document["endpoints"]:
        measured = row["get"]
        lines.append(
            "| "
            + " | ".join(
                [
                    cell(row["vendor"]),
                    cell(measured.get("status")),
                    cell(measured.get("http_version")),
                    yn(measured.get("bazaar_header_ready") is True),
                    acao_cell(measured.get("access_control_allow_origin")),
                    yn(measured.get("exposes_payment_required")),
                    silent_cell(row),
                    cell(measured.get("raw_payment_required_line_bytes")),
                    cell(measured.get("payment_required_value_bytes")),
                    cell(measured.get("full_response_header_bytes")),
                    cell(row["options"].get("status")),
                    cell(row["url"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Manifests",
            "",
            "Each cohort host also received GET /.well-known/x402. manifest_score is PASS when that response is HTTP 200 JSON and declares at least one concrete https URL, WARN when the JSON declares none, and FAIL otherwise. A query-complete URL is a declared https URL that already includes a query string. This run does not invent query parameters. Manifest scores do not change the silent-fail percent.",
            "",
            (
                f"Manifests checked: {counts['manifests']}. "
                f"PASS: {counts['manifest_pass']}. "
                f"WARN: {counts['manifest_warn']}. "
                f"FAIL: {counts['manifest_fail']}."
            ),
            "",
            "| Host | GET | HTTP | Declared URLs | Query-complete | Manifest score | Exposes PAYMENT-REQUIRED | URL |",
            "| --- | ---: | --- | ---: | ---: | --- | --- | --- |",
        ]
    )
    for item in document["manifests"]:
        lines.append(
            "| "
            + " | ".join(
                [
                    cell(item["host"]),
                    cell(item.get("status")),
                    cell(item.get("http_version")),
                    cell(item.get("declared_url_count")),
                    cell(item.get("query_complete_url_count")),
                    cell(item.get("manifest_score")),
                    yn(item.get("exposes_payment_required")),
                    cell(item.get("url")),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Counts",
            "",
            f"- Endpoints probed: {counts['endpoints']}.",
            f"- Live HTTP 402: {counts['http_402']}.",
            f"- Bazaar-ready: {counts['bazaar_ready']}.",
            f"- Silent expose fail: {counts['silent_expose_fail']}.",
            f"- Expose pass: {counts['expose_pass']}.",
            f"- Bazaar not ready: {counts['bazaar_not_ready']}.",
            f"- Not HTTP 402: {counts['not_402']}.",
            f"- Transport or dead host: {counts['transport_or_dead']}.",
            f"- Browser can read PAYMENT-REQUIRED: {counts['browser_can_read_payment_required']}.",
            "",
        ]
    )
    return "\n".join(lines)


def summarize_manifests(manifests):
    counts = {"manifests": len(manifests), "manifest_pass": 0, "manifest_warn": 0, "manifest_fail": 0}
    for item in manifests:
        score = item.get("manifest_score")
        if score == "PASS":
            counts["manifest_pass"] += 1
        elif score == "WARN":
            counts["manifest_warn"] += 1
        else:
            counts["manifest_fail"] += 1
    return counts


def probe_endpoint(spec, timeout, pacer):
    try:
        get_wire = fetch("GET", spec["url"], timeout, ENDPOINT_BODY_MAX, False, True, pacer)
        options_wire = fetch("OPTIONS", spec["url"], timeout, 4096, True, False, pacer)
        return endpoint_record(spec, get_wire, options_wire)
    except Exception as exc:
        return error_endpoint(spec, ascii_text(f"{type(exc).__name__}: {exc}", 180))


def probe_manifest(host, timeout, pacer):
    url = f"https://{host}/.well-known/x402"
    try:
        wire = fetch("GET", url, timeout, MANIFEST_BODY_MAX, False, True, pacer)
    except Exception as exc:
        wire = blank_wire(url, "GET")
        wire["error"] = ascii_text(f"{type(exc).__name__}: {exc}", 180)
    return manifest_record(host, wire)


def hosts_for(endpoints):
    hosts = []
    for spec in endpoints:
        host = (urlsplit(spec["url"]).hostname or "").lower()
        if host and host not in hosts:
            hosts.append(host)
    if "agents.samedaydesk.com" not in hosts:
        hosts.append("agents.samedaydesk.com")
    return hosts


def request_total(endpoints, manifests):
    total = 0
    for row in endpoints:
        total += row["get"].get("attempts") or 0
        total += row["options"].get("attempts") or 0
    for item in manifests:
        total += item.get("attempts") or 0
    return total


def build_document(index_sha, endpoints, manifests, started_at, finished_at, timeout, concurrency):
    endpoint_counts = summarize_endpoints(endpoints)
    manifest_counts = summarize_manifests(manifests)
    counts = dict(endpoint_counts)
    counts.update(manifest_counts)
    reference = next((row for row in endpoints if row["role"] == "pass_reference"), None)
    sentence = headline_sentence(counts)
    document = {
        "artifact": ARTIFACT,
        "title": "Commercial x402 browser and WebMCP CORS readiness",
        "observed_on": OBSERVED_ON,
        "posted": False,
        "contact": CONTACT,
        "paid": False,
        "tools_call": False,
        "external_posts": 0,
        "verified_receipts_at_or_above_10_usd": 0,
        "qa_probes_are_customer_revenue": False,
        "qa_probes_count_as_agent_traffic": True,
        "research_method": RESEARCH_METHOD,
        "probe": {
            "http_request_version": "HTTP/1.1",
            "methods": ["GET", "OPTIONS"],
            "user_agent": USER_AGENT,
            "qa_header": "X-Pilot-QA: 1",
            "origin": ORIGIN,
            "accept_encoding": "identity",
            "preflight_request_method": "GET",
            "preflight_request_headers": "payment-signature",
            "payment_header_sent": False,
            "tools_call": False,
            "paid": False,
            "timeout_seconds": timeout,
            "concurrency": concurrency,
            "requests_sent": request_total(endpoints, manifests),
            "started_at": started_at,
            "finished_at": finished_at,
        },
        "index_input": {
            "path": "conformance-index/index-2026-12-03-v4.json",
            "read_only": True,
            "sha256": index_sha,
        },
        "headline": {
            "sentence": sentence,
            "definition": definition_text(),
            "bazaar_ready": counts["bazaar_ready"],
            "silent_expose_fail": counts["silent_expose_fail"],
            "expose_pass": counts["expose_pass"],
            "silent_expose_fail_percent": counts["silent_expose_fail_percent"],
            "required_brand_bazaar_ready": counts["required_brand_bazaar_ready"],
            "required_brand_silent_expose_fail": counts["required_brand_silent_expose_fail"],
            "required_brand_silent_expose_fail_percent": counts["required_brand_silent_expose_fail_percent"],
            "action_url": ACTION_URL,
            "start_url": START_URL,
            "posted": False,
        },
        "counts": counts,
        "pass_reference": None
        if reference is None
        else {
            "vendor": reference["vendor"],
            "url": reference["url"],
            "manifest_url": reference["manifest_url"],
            "http_status": reference["get"].get("status"),
            "http_version": reference["get"].get("http_version"),
            "bazaar_header_ready": reference["get"].get("bazaar_header_ready"),
            "exposes_payment_required": reference["get"].get("exposes_payment_required"),
            "browser_silent_expose_fail": reference["browser_silent_expose_fail"],
            "verified_pass": bool(
                reference["get"].get("status") == 402
                and reference["get"].get("bazaar_header_ready") is True
                and reference["get"].get("exposes_payment_required") is True
                and reference["browser_silent_expose_fail"] is False
            ),
        },
        "endpoints": endpoints,
        "manifests": manifests,
    }
    document["pass_reference_row"] = reference
    return document


def write_outputs(out_dir, document):
    report_document = dict(document)
    report = render_report(report_document)
    stored = dict(document)
    stored.pop("pass_reference_row", None)
    stored = scrub(stored)
    text = json.dumps(stored, indent=2, ensure_ascii=True) + "\n"
    report = scrub_text(report)
    problems = public_copy_problems(text) + public_copy_problems(report)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / RESULTS_NAME).write_text(text, encoding="utf-8")
    (out_dir / REPORT_NAME).write_text(report, encoding="utf-8")
    if problems:
        raise UsageError("public copy check failed: " + ", ".join(problems))
    return stored


def run_probe(index_path, out_dir, timeout, concurrency, host_interval):
    started_at = utc_now()
    document_index = json.loads(index_path.read_text(encoding="utf-8"))
    index_sha = sha256_file(index_path)
    cohort = cohort_from_index(document_index)
    missing = [vendor for vendor in REQUIRED_VENDORS if vendor not in {row["vendor"] for row in cohort}]
    if missing:
        raise UsageError("index cohort is missing " + ", ".join(missing))
    if len(cohort) < 25:
        raise UsageError("index cohort has fewer than 25 commercial HTTP 402 URLs")
    pacer = HostPacer(host_interval)
    eprint(f"cohort {len(cohort)} from index, discovering pass reference")
    manifest_wire = fetch(
        "GET",
        PASS_REFERENCE_MANIFEST,
        timeout,
        MANIFEST_BODY_MAX,
        False,
        True,
        pacer,
    )
    parsed = None
    if manifest_wire.get("status") == 200 and not manifest_wire.get("error") and not manifest_wire.get("body_truncated"):
        body, _encoding = maybe_decompress(manifest_wire.get("body") or b"", manifest_wire.get("headers") or {})
        parsed, _error = loads_json(body)
    selected = select_pass_reference(parsed)
    endpoints_spec = list(cohort)
    if selected.get("url") and selected["url"] not in {row["url"] for row in endpoints_spec}:
        endpoints_spec.insert(0, pass_reference_spec(selected["url"]))
    elif selected.get("url"):
        for row in endpoints_spec:
            if row["url"] == selected["url"]:
                row["role"] = "pass_reference"
                row["vendor"] = PASS_REFERENCE_VENDOR
    known = {
        "agents.samedaydesk.com": manifest_record(
            "agents.samedaydesk.com",
            manifest_wire,
            selected.get("url"),
            selected.get("identity_id"),
        )
    }
    hosts = hosts_for(endpoints_spec)
    eprint(f"probing {len(endpoints_spec)} endpoints and {len(hosts)} manifests")
    endpoint_by_url = {}
    manifest_by_host = {}
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = []
        for spec in endpoints_spec:
            futures.append(("endpoint", pool.submit(probe_endpoint, spec, timeout, pacer)))
        for host in hosts:
            if host in known:
                continue
            futures.append(("manifest", pool.submit(probe_manifest, host, timeout, pacer)))
        done = 0
        for kind, future in futures:
            result = future.result()
            done += 1
            if kind == "endpoint":
                endpoint_by_url[result["url"]] = result
            else:
                manifest_by_host[result["host"]] = result
            if done % 10 == 0:
                eprint(f"completed {done} of {len(futures)}")
    endpoints = [endpoint_by_url[spec["url"]] for spec in endpoints_spec]
    manifests = []
    for host in hosts:
        if host in known:
            manifests.append(known[host])
        else:
            manifests.append(manifest_by_host[host])
    manifests.sort(key=lambda item: item["host"])
    finished_at = utc_now()
    document = build_document(
        index_sha,
        endpoints,
        manifests,
        started_at,
        finished_at,
        timeout,
        concurrency,
    )
    stored = write_outputs(out_dir, document)
    eprint(stored["headline"]["sentence"])
    live_402 = stored["counts"]["http_402"]
    if live_402 < 25 or stored["pass_reference"] is None:
        return 1
    return 0


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Unpaid commercial x402 CORS audit")
    parser.add_argument("--index", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=HERE)
    parser.add_argument("--timeout", type=float, default=12.0)
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--host-interval", type=float, default=0.3)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        index_path = args.index or default_index_path()
        if not index_path.is_file():
            raise UsageError("index file not found")
        if args.timeout <= 0 or args.concurrency < 1:
            raise UsageError("timeout and concurrency must be positive")
        return run_probe(
            index_path,
            args.out_dir,
            args.timeout,
            args.concurrency,
            args.host_interval,
        )
    except UsageError as exc:
        eprint(ascii_text(exc, 200))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
