#!/usr/bin/env python3
"""Unpaid payment-protocol classifier and UCP discovery linter.

Research method: x-twitter-agentic-research v1.8.

The payment mode sends GET and OPTIONS only. It classifies the GET response
as x402, mpp, dual, unpayable_402, or not_402. An HTTP 402 whose challenge is
WWW-Authenticate: Payment, and an HTTP 401 whose problem code is
receipt_required, are MPP. They are not failed x402 checks.

The UCP mode sends one GET to https://<origin>/.well-known/ucp. It does not
call checkout, it does not send a payment header, and it does not send a
JSON-RPC tools call.

Contact: contact@neomorphic.io
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import urllib.parse
from http import client as http_client

CHECKER = "mpp-and-ucp-check"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} ({CONTACT})"
ACCEPT = "application/json, text/plain;q=0.1, */*;q=0.05"
UCP_ACCEPT = "application/json"
PILOT_HEADER = "X-Pilot-QA"
PILOT_VALUE = "1"
CORS_ORIGIN = "https://example.com"
RESEARCH_METHOD = "x-twitter-agentic-research v1.8"

LINE_LIMIT = 8190
LINE_WARN = 6500
MAX_TARGETS = 16
MAX_BODY = 262144
MAX_DEPTH = 24
MAX_NODES = 5000
CANONICAL_PREFIX = b"PAYMENT-REQUIRED: "

LAB_URL = "https://neomorphic.io/lab/"
START_URL = "https://samedaydesk.com/start.md"
MPP_SPEC = "https://mpp.dev/protocol/challenges"
MPP_DRAFT = "https://datatracker.ietf.org/doc/draft-httpauth-payment/"
X402_SPEC = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/x402-specification-v2.md"
UCP_SPEC = "https://ucp.dev/2026-08-25/specification/overview/"
FETCH_SPEC = "https://fetch.spec.whatwg.org/#http-access-control-expose-headers"
HTTP_SPEC = "https://www.rfc-editor.org/rfc/rfc9110"

PAYMENT_SPECS = [MPP_SPEC, MPP_DRAFT, X402_SPEC]
UCP_SPECS = [UCP_SPEC]
CORS_SPECS = [FETCH_SPEC]
BYTE_SPECS = [HTTP_SPEC, X402_SPEC]

REDIRECTS = {301, 302, 303, 307, 308}
KNOWN_TRANSPORTS = {"rest", "mcp", "a2a", "embedded"}
ENDPOINT_TRANSPORTS = {"rest", "mcp", "a2a"}
REQUIRED_CHALLENGE = ("realm", "intent", "method", "amount", "currency")
FIELD_LIMITS = {
    "realm": 256,
    "intent": 64,
    "method": 64,
    "amount": 64,
    "currency": 16,
}
DATE_RE = re.compile(r"^(20[0-9]{2})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token",
}
LOOPBACK_NAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}
FORBIDDEN_REQUEST_HEADERS = {
    "authorization", "proxy-authorization", "cookie", "cookie2",
    "payment-signature", "payment-required", "payment-response", "payment-receipt",
    "x-payment", "x-payment-signature",
}
BANNED_DASHES = ("\u2013", "\u2014")

NEXT_STEP = {
    "summary": (
        "Review the lab notes, then use the seller handoff if a person should "
        "change the endpoint or the UCP profile. This check sent no payment, "
        "no checkout, and no tools call."
    ),
    "links": [LAB_URL, START_URL],
}


class UsageError(Exception):
    """The command line cannot be used."""


def finding(severity, code, message, spec):
    return {
        "severity": severity,
        "code": code,
        "message": message,
        "spec": list(spec),
    }


def add(findings, severity, code, message, spec):
    findings.append(finding(severity, code, message, spec))


def split_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        parts = []
        for item in value:
            parts.extend(split_list(item))
        return parts
    out = []
    for part in str(value).replace("\n", ",").split(","):
        item = part.strip()
        if item:
            out.append(item)
    return out


def truthy(value):
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def valid_date(value):
    return isinstance(value, str) and DATE_RE.fullmatch(value) is not None


def is_tchar(ch):
    return ch.isalnum() or ch in "!#$%&'*+-.^_`|~"


def has_banned_dash(value):
    return isinstance(value, str) and any(mark in value for mark in BANNED_DASHES)


def request_headers(kind):
    """Return the only headers this client sends.

    kind is GET, OPTIONS, or ucp. None of these include a payment header.
    """
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": UCP_ACCEPT if kind == "ucp" else ACCEPT,
        PILOT_HEADER: PILOT_VALUE,
        "Connection": "close",
    }
    if kind in {"GET", "OPTIONS"}:
        headers["Origin"] = CORS_ORIGIN
    if kind == "OPTIONS":
        headers["Access-Control-Request-Method"] = "GET"
    overlap = FORBIDDEN_REQUEST_HEADERS & {name.lower() for name in headers}
    if overlap or headers["User-Agent"] != USER_AGENT or headers[PILOT_HEADER] != PILOT_VALUE:
        raise RuntimeError("unsafe request header")
    return headers


def checked_parts(url):
    try:
        parsed = urllib.parse.urlsplit(url)
        parsed.port
    except ValueError as exc:
        raise UsageError("URL has an invalid host or port.") from exc
    return parsed


def resolve_probe(url, allow_loopback):
    if not isinstance(url, str) or not url or len(url) > 2048:
        raise UsageError("The URL is missing or longer than 2048 characters.")
    parsed = checked_parts(url)
    host = parsed.hostname
    if parsed.scheme not in {"https", "http"} or not host:
        raise UsageError("Only https URLs are probed. Loopback http is available with --allow-loopback.")
    if parsed.username is not None or parsed.password is not None:
        raise UsageError("Refusing a URL that contains userinfo.")
    if parsed.fragment:
        raise UsageError("Refusing a URL that contains a fragment.")
    if any(
        key.lower() in CREDENTIAL_QUERY_KEYS
        for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    ):
        raise UsageError("Refusing a URL that contains credential query parameters.")
    literal_host = host.strip("[]")
    try:
        literal_ip = ipaddress.ip_address(literal_host)
    except ValueError:
        literal_ip = None
    named_loopback = host.lower().rstrip(".") in LOOPBACK_NAMES
    if parsed.scheme != "https" and literal_ip is None and not named_loopback:
        raise UsageError("Only https URLs are probed. Loopback http is available with --allow-loopback.")
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UsageError("DNS lookup failed.") from exc
    ips = []
    for info in infos:
        raw = info[4][0].split("%", 1)[0]
        if raw.startswith("::ffff:"):
            raw = raw.removeprefix("::ffff:")
        try:
            ips.append(ipaddress.ip_address(raw))
        except ValueError as exc:
            raise UsageError("DNS returned an unreadable address.") from exc
    if not ips:
        raise UsageError("DNS returned no addresses.")
    if all(ip.is_loopback for ip in ips):
        if not allow_loopback:
            raise UsageError("Loopback is allowed only with --allow-loopback.")
        return parsed, infos
    if not all(ip.is_global and not ip.is_multicast and not ip.is_reserved for ip in ips):
        raise UsageError("The host resolves to a non-public address. This check does not send to that address.")
    if parsed.scheme != "https":
        raise UsageError("Only https URLs are probed. Loopback http is available with --allow-loopback.")
    return parsed, infos


def request_target(parsed):
    path = parsed.path or "/"
    if parsed.query:
        return f"{path}?{parsed.query}"
    return path


def display_url(url):
    try:
        parsed = checked_parts(url)
    except UsageError:
        return "[invalid URL]"
    host = parsed.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    port = parsed.port
    default = (parsed.scheme == "https" and port == 443) or (parsed.scheme == "http" and port == 80)
    netloc = host if port is None or default else f"{host}:{port}"
    return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path, "", ""))


def rebuild_url(parsed, path):
    host = parsed.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    port = parsed.port
    default = (parsed.scheme == "https" and port == 443) or (parsed.scheme == "http" and port == 80)
    netloc = host if port is None or default else f"{host}:{port}"
    return urllib.parse.urlunsplit((parsed.scheme, netloc, path, "", ""))


def normalize_ucp_url(value):
    if not isinstance(value, str) or not value.strip():
        raise UsageError("UCP origin is empty.")
    text = value.strip()
    if "://" not in text:
        text = "https://" + text
    parsed = checked_parts(text)
    if parsed.username is not None or parsed.password is not None:
        raise UsageError("Refusing a UCP origin that contains userinfo.")
    if parsed.query or parsed.fragment:
        raise UsageError("UCP origin must not include a query or fragment.")
    path = parsed.path or "/"
    if path in {"", "/"}:
        path = "/.well-known/ucp"
    elif path.rstrip("/") == "/.well-known/ucp":
        path = "/.well-known/ucp"
    else:
        raise UsageError("UCP origin path is limited to /.well-known/ucp.")
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("UCP origin must be an https origin.")
    return rebuild_url(parsed, path)


def skip_ws(text, index):
    while index < len(text) and text[index] in " \t":
        index += 1
    return index


def read_token(text, index):
    start = index
    while index < len(text) and is_tchar(text[index]):
        index += 1
    if index == start:
        return None, index
    return text[start:index], index


def read_auth_value(text, index):
    if index >= len(text):
        return None, index
    if text[index] == '"':
        index += 1
        chars = []
        while index < len(text):
            ch = text[index]
            if ch == "\\":
                if index + 1 >= len(text):
                    return None, index
                chars.append(text[index + 1])
                index += 2
                continue
            if ch == '"':
                return "".join(chars), index + 1
            chars.append(ch)
            index += 1
        return None, index
    return read_token(text, index)


def split_auth_commas(value):
    parts = []
    buf = []
    quoted = False
    index = 0
    while index < len(value):
        ch = value[index]
        if quoted and ch == "\\":
            buf.append(ch)
            if index + 1 < len(value):
                buf.append(value[index + 1])
                index += 2
                continue
        if ch == '"':
            quoted = not quoted
            buf.append(ch)
        elif ch == "," and not quoted:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        index += 1
    parts.append("".join(buf))
    return parts


def apply_auth_part(part, current, challenges):
    index = skip_ws(part, 0)
    name, index = read_token(part, index)
    if name is None:
        return current
    index = skip_ws(part, index)
    if index < len(part) and part[index] == "=":
        value, _end = read_auth_value(part, index + 1)
        if current is not None and value is not None:
            current["params"].setdefault(name.lower(), value)
        return current
    challenge = {"scheme": name, "params": {}}
    challenges.append(challenge)
    index = skip_ws(part, index)
    if index >= len(part):
        return challenge
    param, next_index = read_token(part, index)
    if param is None:
        return challenge
    next_index = skip_ws(part, next_index)
    if next_index < len(part) and part[next_index] == "=":
        value, _end = read_auth_value(part, next_index + 1)
        if value is not None:
            challenge["params"][param.lower()] = value
    return challenge


def parse_www_authenticate(value):
    """Parse one WWW-Authenticate header value into challenge objects."""
    challenges = []
    current = None
    if not isinstance(value, str) or not value.strip():
        return challenges
    for part in split_auth_commas(value):
        current = apply_auth_part(part, current, challenges)
    return challenges


def payment_challenges(header_value):
    found = []
    for challenge in parse_www_authenticate(header_value):
        if challenge["scheme"].lower() == "payment":
            found.append(challenge)
    return found


def scalar_string(value):
    if isinstance(value, str):
        text = value.strip()
        return text or None
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        text = format(value, "f").rstrip("0").rstrip(".")
        return text or None
    return None


def decode_request_object(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.startswith("{"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return None
        return data if isinstance(data, dict) else None
    compact = "".join(text.split())
    padded = compact.replace("-", "+").replace("_", "/")
    padded += "=" * ((-len(padded)) % 4)
    try:
        raw = base64.b64decode(padded, validate=True)
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def bounded_field(name, value):
    if not isinstance(value, str):
        return None
    limit = FIELD_LIMITS[name]
    if not value or len(value) > limit or has_banned_dash(value):
        return None
    if any(ord(ch) < 32 or ord(ch) > 126 for ch in value):
        return None
    return value


def describe_challenges(challenges):
    """Return public challenge fields and findings for missing parameters."""
    public = []
    findings = []
    for index, challenge in enumerate(challenges, start=1):
        params = challenge.get("params") or {}
        request_raw = params.get("request")
        request_obj = decode_request_object(request_raw) if request_raw else None
        if request_raw and request_obj is None:
            add(
                findings,
                "warning",
                "mpp_request_undecodable",
                f"Payment challenge {index} has a request parameter that did not decode to a JSON object.",
                PAYMENT_SPECS,
            )
        resolved = {
            "realm": params.get("realm"),
            "intent": params.get("intent"),
            "method": params.get("method"),
            "amount": params.get("amount"),
            "currency": params.get("currency"),
        }
        if request_obj is not None:
            if resolved["amount"] is None:
                resolved["amount"] = scalar_string(request_obj.get("amount"))
            if resolved["currency"] is None:
                resolved["currency"] = scalar_string(request_obj.get("currency"))
        for key in ("amount", "currency", "realm", "intent", "method"):
            if isinstance(resolved[key], str):
                resolved[key] = resolved[key].strip() or None
        item = {}
        invalid = []
        missing = []
        for key in REQUIRED_CHALLENGE:
            raw_value = resolved[key]
            if raw_value is None or raw_value == "":
                missing.append(key)
                continue
            safe = bounded_field(key, raw_value if isinstance(raw_value, str) else scalar_string(raw_value))
            if safe is None:
                invalid.append(key)
            else:
                item[key] = safe
        if missing:
            add(
                findings,
                "error",
                "mpp_parameter_missing",
                f"Payment challenge {index} is missing {', '.join(missing)}.",
                PAYMENT_SPECS,
            )
        if invalid:
            add(
                findings,
                "error",
                "mpp_parameter_invalid",
                f"Payment challenge {index} has an unusable {', '.join(invalid)} value.",
                PAYMENT_SPECS,
            )
        public.append(item)
    return public, findings


def problem_code(body):
    if not body:
        return None
    try:
        data = json.loads(body.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    candidates = []
    if isinstance(data.get("code"), str):
        candidates.append(data["code"].strip())
    error = data.get("error")
    if isinstance(error, dict) and isinstance(error.get("code"), str):
        candidates.append(error["code"].strip())
    for item in candidates:
        if TOKEN_RE.fullmatch(item):
            return item
    return None


def classify_protocol(status, has_payment_required, challenges, code):
    has_mpp = (status == 402 and bool(challenges)) or (status == 401 and code == "receipt_required")
    has_x402 = status == 402 and has_payment_required
    if has_x402 and has_mpp:
        return "dual"
    if has_x402:
        return "x402"
    if has_mpp:
        return "mpp"
    if status == 402:
        return "unpayable_402"
    return "not_402"


def response_message(raw_lines):
    messages = []
    current = []
    for line in raw_lines or []:
        current.append(line)
        if line in (b"\r\n", b"\n", b""):
            messages.append(current)
            current = []
    if current:
        messages.append(current)
    chosen = None
    for message in messages:
        if message and message[0].upper().startswith(b"HTTP/"):
            chosen = message
    if chosen is None and messages:
        chosen = messages[-1]
    return chosen or []


def header_fields(message):
    fields = []
    body = message[1:-1] if len(message) >= 2 else message[1:]
    for raw in body:
        if not raw or raw in (b"\r\n", b"\n"):
            continue
        if raw[:1] in (b" ", b"\t") and fields:
            fields[-1]["raw"].append(raw)
            extra = raw.strip(b" \t\r\n")
            if extra:
                fields[-1]["valueRaw"] += b" " + extra
            continue
        if b":" not in raw:
            continue
        name, rest = raw.split(b":", 1)
        fields.append({
            "name": name.decode("iso-8859-1").strip(),
            "raw": [raw],
            "valueRaw": rest.strip(b" \t\r\n"),
        })
    return fields


def header_map_from_lines(raw_lines):
    found = {}
    for field in header_fields(response_message(raw_lines)):
        found.setdefault(field["name"].lower(), []).append(field["valueRaw"].decode("iso-8859-1"))
    return found


def joined_header(header_map, name):
    values = header_map.get(name) or []
    if not values:
        return None
    return ", ".join(values)


def longest_header(header_map, name):
    values = header_map.get(name) or []
    if not values:
        return None
    return max(values, key=len)


def http11_bytes(raw_lines):
    """Three HTTP/1.1 sizes for PAYMENT-REQUIRED, plus the header block.

    rawLineBytes is the on-wire header line, including CRLF.
    valueBytes is the value after the colon, with surrounding whitespace removed.
    reconstructedLineBytes is len(b"PAYMENT-REQUIRED: " + value + b"\\r\\n").
    The three size fields are null when the header is absent.
    """
    message = response_message(raw_lines)
    fields = header_fields(message)
    payment = [field for field in fields if field["name"].lower() == "payment-required"]
    chosen = max(payment, key=lambda field: len(field["valueRaw"])) if payment else None
    block = sum(len(line) for line in message)
    if chosen is None:
        return {
            "paymentRequiredPresent": False,
            "rawLineBytes": None,
            "valueBytes": None,
            "reconstructedLineBytes": None,
            "fullHeaderBytes": block,
        }
    value = chosen["valueRaw"]
    return {
        "paymentRequiredPresent": True,
        "rawLineBytes": sum(len(part) for part in chosen["raw"]),
        "valueBytes": len(value),
        "reconstructedLineBytes": len(CANONICAL_PREFIX) + len(value) + 2,
        "fullHeaderBytes": block,
    }


def size_findings(info):
    if not info.get("paymentRequiredPresent"):
        return []
    findings = []
    labeled = (
        ("rawLineBytes", "raw PAYMENT-REQUIRED line", "payment_required_line"),
        ("reconstructedLineBytes", "reconstructed PAYMENT-REQUIRED line", "reconstructed_payment_required_line"),
        ("fullHeaderBytes", "full response header block", "header_block"),
    )
    for key, label, code in labeled:
        size = info.get(key)
        if size is None:
            continue
        if size > LINE_LIMIT:
            add(
                findings,
                "error",
                f"{code}_over_limit",
                f"The {label} is {size} bytes, over {LINE_LIMIT}.",
                BYTE_SPECS,
            )
        elif size > LINE_WARN:
            add(
                findings,
                "warning",
                f"{code}_near_limit",
                f"The {label} is {size} bytes, over {LINE_WARN}.",
                BYTE_SPECS,
            )
    return findings


def expose_tokens(value):
    if not value:
        return []
    tokens = []
    for part in str(value).split(","):
        token = part.strip().strip('"').strip().lower()
        if token:
            tokens.append(token)
    return tokens


def cors_findings(protocol, header_map, has_payment_required):
    if protocol not in {"x402", "mpp", "dual"}:
        return []
    needed = []
    if protocol in {"x402", "dual"} or has_payment_required:
        if "payment-required" not in needed:
            needed.append("payment-required")
    if protocol in {"mpp", "dual"}:
        needed.append("www-authenticate")
    tokens = expose_tokens(joined_header(header_map, "access-control-expose-headers"))
    explicit = {token for token in tokens if token != "*"}
    missing = [name for name in needed if name not in explicit]
    if not missing:
        return []
    shown = ", ".join("PAYMENT-REQUIRED" if name == "payment-required" else "WWW-Authenticate" for name in missing)
    if "*" in tokens:
        return [finding(
            "error",
            "cors_expose_wildcard",
            (
                f"Access-Control-Expose-Headers uses a wildcard star and does not list {shown}. "
                "A wildcard does not expose that response header to browser JavaScript."
            ),
            CORS_SPECS,
        )]
    return [finding(
        "error",
        "cors_expose_missing",
        f"Access-Control-Expose-Headers does not list {shown}.",
        CORS_SPECS,
    )]


def decode_payment_required(value):
    text = str(value).strip().lstrip("\ufeff")
    if not text:
        raise ValueError("empty")
    if len(text) >= 2 and text[0] == text[-1] == '"':
        try:
            loaded = json.loads(text)
        except json.JSONDecodeError:
            loaded = None
        if isinstance(loaded, dict):
            return loaded
        if isinstance(loaded, str):
            text = loaded.strip()
    if text.startswith("{") or text.startswith("["):
        parsed = json.loads(text)
    else:
        compact = "".join(text.split())
        padded = compact.replace("-", "+").replace("_", "/")
        padded += "=" * ((-len(padded)) % 4)
        parsed = json.loads(base64.b64decode(padded, validate=True).decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError("object")
    return parsed


def x402_summary(document):
    version = document.get("x402Version")
    accepts = document.get("accepts")
    return {
        "decoded": True,
        "x402Version": version if isinstance(version, int) else None,
        "accepts": len(accepts) if isinstance(accepts, list) else None,
    }


def classify_exchange(status, raw_lines, body):
    """Classify one HTTP response. This function does not touch the network."""
    info = http11_bytes(raw_lines)
    header_map = header_map_from_lines(raw_lines)
    challenges = payment_challenges(joined_header(header_map, "www-authenticate"))
    code = problem_code(body)
    has_payment_required = bool(info["paymentRequiredPresent"] or header_map.get("payment-required"))
    protocol = classify_protocol(status, has_payment_required, challenges, code)
    findings = []
    summary = None
    if has_payment_required:
        raw_value = longest_header(header_map, "payment-required")
        try:
            summary = x402_summary(decode_payment_required(raw_value or ""))
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
            summary = {"decoded": False, "x402Version": None, "accepts": None}
            add(
                findings,
                "error",
                "payment_required_undecodable",
                "PAYMENT-REQUIRED is present and did not decode to a JSON object.",
                [X402_SPEC],
            )
    public, challenge_findings = describe_challenges(challenges)
    if protocol in {"mpp", "dual"}:
        findings.extend(challenge_findings)
    findings.extend(cors_findings(protocol, header_map, has_payment_required and protocol in {"x402", "mpp", "dual"}))
    findings.extend(size_findings(info))
    if protocol == "unpayable_402":
        add(
            findings,
            "error",
            "unpayable_402",
            "HTTP 402 has neither a PAYMENT-REQUIRED header nor a WWW-Authenticate Payment challenge. Class: unpayable_402.",
            PAYMENT_SPECS,
        )
    if status in REDIRECTS:
        add(
            findings,
            "warning",
            "redirect_not_followed",
            "The response is a redirect. This check does not follow it.",
            [HTTP_SPEC],
        )
    expose = expose_tokens(joined_header(header_map, "access-control-expose-headers"))
    return {
        "protocol": protocol,
        "status": status,
        "problemCode": code,
        "http11Bytes": info,
        "x402": summary,
        "mpp": {
            "challengeCount": len(public),
            "challenges": public,
        },
        "cors": {
            "expose": expose,
            "wildcard": "*" in expose,
            "namesPaymentRequired": "payment-required" in expose,
            "namesWwwAuthenticate": "www-authenticate" in expose,
        },
        "findings": findings,
    }


def https_problem(value):
    if not isinstance(value, str) or not value.startswith("https://"):
        return "scheme"
    try:
        parsed = urllib.parse.urlsplit(value)
        parsed.port
    except ValueError:
        return "port"
    if parsed.username is not None or parsed.password is not None:
        return "userinfo"
    if not parsed.hostname:
        return "host"
    return None


def url_shape_problem(value):
    if not isinstance(value, str):
        return None
    if value.startswith("https://"):
        return https_problem(value)
    if value.startswith("http://") or value.startswith("//"):
        return "scheme"
    return None


def walk_urls(node, path, problems, state):
    state["nodes"] += 1
    if state["nodes"] > MAX_NODES:
        problems.append((path, "nodes"))
        state["stop"] = True
        return
    if state["depth"] > MAX_DEPTH:
        problems.append((path, "depth"))
        return
    if isinstance(node, dict):
        state["depth"] += 1
        for key, value in node.items():
            if state.get("stop"):
                break
            walk_urls(value, f"{path}.{key}", problems, state)
        state["depth"] -= 1
    elif isinstance(node, list):
        state["depth"] += 1
        for index, value in enumerate(node):
            if state.get("stop"):
                break
            walk_urls(value, f"{path}[{index}]", problems, state)
        state["depth"] -= 1
    else:
        reason = url_shape_problem(node)
        if reason:
            problems.append((path, reason))


def lint_binding(service, index, binding, findings):
    where = f"services.{service}[{index}]"
    if not isinstance(binding, dict):
        add(findings, "error", "ucp_transport_binding", f"{where} is not an object.", UCP_SPECS)
        return
    missing = [key for key in ("version", "spec", "transport", "schema") if key not in binding]
    if missing:
        add(
            findings,
            "error",
            "ucp_transport_binding",
            f"{where} is missing {', '.join(missing)}.",
            UCP_SPECS,
        )
    if "version" in binding and not valid_date(binding.get("version")):
        add(findings, "error", "ucp_version_invalid", f"{where}.version is not a YYYY-MM-DD version.", UCP_SPECS)
    transport = binding.get("transport")
    transport_name = transport.lower() if isinstance(transport, str) else ""
    if not isinstance(transport, str) or transport_name not in KNOWN_TRANSPORTS:
        add(
            findings,
            "error",
            "ucp_transport_unknown",
            f"{where}.transport must be rest, mcp, a2a, or embedded.",
            UCP_SPECS,
        )
    endpoint = binding.get("endpoint") if "endpoint" in binding else None
    if transport_name in ENDPOINT_TRANSPORTS and "endpoint" not in binding:
        add(
            findings,
            "error",
            "ucp_transport_binding",
            f"{where} transport {transport_name} requires an https endpoint.",
            UCP_SPECS,
        )
    if "endpoint" in binding and https_problem(endpoint):
        add(findings, "error", "ucp_https_integrity", f"{where}.endpoint is not an https URL.", UCP_SPECS)
    for key in ("spec", "schema"):
        if key in binding and https_problem(binding.get(key)):
            add(findings, "error", "ucp_https_integrity", f"{where}.{key} is not an https URL.", UCP_SPECS)


def lint_capability(name, index, item, findings):
    where = f"capabilities.{name}[{index}]"
    if not isinstance(item, dict):
        add(findings, "error", "ucp_capabilities_missing", f"{where} is not an object.", UCP_SPECS)
        return
    if not valid_date(item.get("version")):
        add(findings, "error", "ucp_version_invalid", f"{where}.version is not a YYYY-MM-DD version.", UCP_SPECS)
    if https_problem(item.get("spec")):
        add(findings, "error", "ucp_https_integrity", f"{where}.spec is not an https URL.", UCP_SPECS)
    if "schema" in item and https_problem(item.get("schema")):
        add(findings, "error", "ucp_https_integrity", f"{where}.schema is not an https URL.", UCP_SPECS)


def lint_ucp_document(document):
    """Validate a parsed UCP discovery profile. This does not fetch endpoints."""
    findings = []
    if not isinstance(document, dict):
        return [finding("error", "ucp_not_object", "The UCP profile is not a JSON object.", UCP_SPECS)]
    ucp = document.get("ucp")
    if not isinstance(ucp, dict):
        return [finding("error", "ucp_not_object", "The UCP profile has no ucp object.", UCP_SPECS)]
    if "version" not in ucp:
        add(findings, "error", "ucp_version_missing", "ucp.version is missing.", UCP_SPECS)
    elif not valid_date(ucp.get("version")):
        add(findings, "error", "ucp_version_invalid", "ucp.version is not a YYYY-MM-DD version.", UCP_SPECS)
    services = ucp.get("services")
    if not isinstance(services, dict) or not services:
        add(findings, "error", "ucp_services_missing", "ucp.services must be a non-empty object.", UCP_SPECS)
    else:
        for name, bindings in services.items():
            if not isinstance(name, str) or not name or not isinstance(bindings, list) or not bindings:
                add(findings, "error", "ucp_services_missing", f"ucp.services.{name} must be a non-empty list.", UCP_SPECS)
                continue
            for index, binding in enumerate(bindings):
                lint_binding(name, index, binding, findings)
    capabilities = ucp.get("capabilities")
    if not isinstance(capabilities, dict) or not capabilities:
        add(findings, "error", "ucp_capabilities_missing", "ucp.capabilities must be a non-empty object.", UCP_SPECS)
    else:
        for name, items in capabilities.items():
            if not isinstance(name, str) or not name or not isinstance(items, list) or not items:
                add(
                    findings,
                    "error",
                    "ucp_capabilities_missing",
                    f"ucp.capabilities.{name} must be a non-empty list.",
                    UCP_SPECS,
                )
                continue
            for index, item in enumerate(items):
                lint_capability(name, index, item, findings)
    supported = ucp.get("supported_versions")
    if supported is not None:
        if not isinstance(supported, dict) or not supported:
            add(findings, "error", "ucp_version_invalid", "ucp.supported_versions must be a non-empty object.", UCP_SPECS)
        else:
            for key, value in supported.items():
                if not valid_date(key) or https_problem(value):
                    add(
                        findings,
                        "error",
                        "ucp_version_invalid",
                        "ucp.supported_versions entries must map a YYYY-MM-DD version to an https URL.",
                        UCP_SPECS,
                    )
                    break
    handlers = ucp.get("payment_handlers")
    if handlers is not None:
        if not isinstance(handlers, dict):
            add(findings, "error", "ucp_payment_handlers", "ucp.payment_handlers must be an object.", UCP_SPECS)
        else:
            for name, items in handlers.items():
                if not isinstance(items, list):
                    add(findings, "error", "ucp_payment_handlers", f"ucp.payment_handlers.{name} must be a list.", UCP_SPECS)
                    continue
                for index, item in enumerate(items):
                    if not isinstance(item, dict) or not valid_date(item.get("version")) or https_problem(item.get("spec")):
                        add(
                            findings,
                            "error",
                            "ucp_payment_handlers",
                            f"ucp.payment_handlers.{name}[{index}] needs a YYYY-MM-DD version and an https spec.",
                            UCP_SPECS,
                        )
    keys = document.get("signing_keys")
    if keys is not None:
        if not isinstance(keys, list):
            add(findings, "error", "ucp_signing_keys", "signing_keys must be a list.", UCP_SPECS)
        else:
            for index, item in enumerate(keys):
                if not isinstance(item, dict) or not isinstance(item.get("kty"), str) or not item.get("kty"):
                    add(findings, "error", "ucp_signing_keys", f"signing_keys[{index}] needs a kty string.", UCP_SPECS)
    problems = []
    walk_urls(document, "$", problems, {"nodes": 0, "depth": 0})
    if problems:
        sample = ", ".join(path for path, _reason in problems[:4])
        add(
            findings,
            "error",
            "ucp_https_integrity",
            f"The profile contains a URL that is not https, or the profile is too deep to walk. Paths: {sample}.",
            UCP_SPECS,
        )
    return findings


def content_type_is_json(value):
    if not isinstance(value, str) or not value.strip():
        return False
    media = value.split(";", 1)[0].strip().lower()
    return media == "application/json" or media.endswith("+json")


def parse_profile_body(body):
    if body is None:
        return None, "empty"
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "encoding"
    if not text.strip():
        return None, "empty"
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None, "json"
    if not isinstance(parsed, dict):
        return None, "object"
    return parsed, None


def assess_ucp_response(status, content_type, body):
    findings = []
    if status in REDIRECTS:
        add(
            findings,
            "error",
            "ucp_redirect",
            "The profile URL returned a redirect. This check reads only the exact /.well-known/ucp URL and does not follow redirects.",
            UCP_SPECS,
        )
    elif status != 200:
        add(
            findings,
            "error",
            "ucp_http_status",
            f"The UCP profile URL returned HTTP {status}. A discovery profile is HTTP 200 JSON.",
            UCP_SPECS,
        )
    document, problem = parse_profile_body(body)
    if status == 200 and document is not None:
        findings.extend(lint_ucp_document(document))
        if content_type and not content_type_is_json(content_type):
            add(
                findings,
                "warning",
                "ucp_content_type",
                "The profile parsed as JSON and the Content-Type is not a JSON media type.",
                UCP_SPECS,
            )
    elif problem is not None:
        add(findings, "error", "ucp_not_json", "The response body is not a UCP profile JSON object.", UCP_SPECS)
    return findings, document


def profile_summary(document):
    if not isinstance(document, dict):
        return {
            "version": None,
            "services": [],
            "capabilities": [],
            "transports": [],
            "bindings": [],
        }
    ucp = document.get("ucp") if isinstance(document.get("ucp"), dict) else {}
    services = ucp.get("services") if isinstance(ucp.get("services"), dict) else {}
    capabilities = ucp.get("capabilities") if isinstance(ucp.get("capabilities"), dict) else {}
    bindings = []
    transports = []
    for name, items in services.items():
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            transport = item.get("transport") if isinstance(item.get("transport"), str) else None
            if transport and transport not in transports:
                transports.append(transport)
            endpoint = item.get("endpoint") if isinstance(item.get("endpoint"), str) else None
            bindings.append({
                "service": name,
                "transport": transport,
                "endpoint": display_url(endpoint) if endpoint else None,
                "version": item.get("version") if isinstance(item.get("version"), str) else None,
            })
    return {
        "version": ucp.get("version") if isinstance(ucp.get("version"), str) else None,
        "services": [name for name in services if isinstance(name, str)],
        "capabilities": [name for name in capabilities if isinstance(name, str)],
        "transports": transports,
        "bindings": bindings,
    }


class AccountingResponse(http_client.HTTPResponse):
    def begin(self):
        self.captured = []
        original = self.fp.readline

        def tap(limit=-1):
            line = original(limit)
            self.captured.append(line)
            return line

        self.fp.readline = tap
        try:
            super().begin()
        finally:
            self.fp.readline = original


def read_body(response, limit):
    raw = response.read(limit + 1)
    if len(raw) > limit:
        return raw[:limit], True
    return raw, False


def open_probe_socket(parsed, addresses, timeout):
    tls_context = ssl.create_default_context() if parsed.scheme == "https" else None
    last_error = None
    for family, kind, proto, _canonical, sockaddr in addresses:
        stream = socket.socket(family, kind, proto)
        try:
            stream.settimeout(timeout)
            stream.connect(sockaddr)
            if tls_context is not None:
                return tls_context.wrap_socket(stream, server_hostname=parsed.hostname)
            return stream
        except OSError as error:
            stream.close()
            last_error = error
    if last_error is None:
        raise OSError("No usable DNS address.")
    raise last_error


def send_once(parsed, kind, timeout, addresses):
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    connection_type = http_client.HTTPSConnection if parsed.scheme == "https" else http_client.HTTPConnection
    connection = connection_type(parsed.hostname, port, timeout=timeout)
    connection.sock = open_probe_socket(parsed, addresses, timeout)
    connection._http_vsn = 11
    connection._http_vsn_str = "HTTP/1.1"
    connection.response_class = AccountingResponse
    method = "OPTIONS" if kind == "OPTIONS" else "GET"
    try:
        connection.request(
            method,
            request_target(parsed),
            body=None,
            headers=request_headers(kind),
        )
        response = connection.getresponse()
        captured = list(getattr(response, "captured", []))
        body, truncated = read_body(response, MAX_BODY)
        return {
            "status": response.status,
            "contentType": response.getheader("Content-Type"),
            "rawLines": captured,
            "body": body,
            "truncated": truncated,
            "error": None,
        }
    finally:
        connection.close()


def empty_probe(method, url):
    return {
        "method": method,
        "url": display_url(url),
        "status": None,
        "error": None,
    }


def probe_once(url, kind, timeout, allow_loopback):
    method = "OPTIONS" if kind == "OPTIONS" else "GET"
    probe = empty_probe(method, url)
    try:
        parsed, addresses = resolve_probe(url, allow_loopback)
        observed = send_once(parsed, kind, timeout, addresses)
    except UsageError as exc:
        probe["error"] = str(exc)
        return probe, None
    except Exception as exc:  # noqa: BLE001 - transport failures become findings
        probe["error"] = type(exc).__name__
        return probe, None
    probe["status"] = observed["status"]
    return probe, observed


def sha256_bytes(body):
    return hashlib.sha256(body or b"").hexdigest()


def check_payment_url(url, timeout, allow_loopback):
    target = {
        "kind": "payment",
        "url": display_url(url) if isinstance(url, str) else "[invalid URL]",
        "protocol": None,
        "paid": False,
        "checkoutCalls": 0,
        "toolsCallSent": 0,
        "findings": [],
        "probes": [],
    }
    get_probe, get_observed = probe_once(url, "GET", timeout, allow_loopback)
    target["probes"].append(get_probe)
    options_probe, _options_observed = probe_once(url, "OPTIONS", timeout, allow_loopback)
    target["probes"].append(options_probe)
    if get_probe.get("error"):
        add(target["findings"], "error", "probe_refused" if "Refusing" in get_probe["error"] or "allowed" in get_probe["error"] or "https" in get_probe["error"] or "non-public" in get_probe["error"] or "userinfo" in get_probe["error"] or "fragment" in get_probe["error"] or "credential" in get_probe["error"] or "DNS" in get_probe["error"] or "longer" in get_probe["error"] else "probe_failed", get_probe["error"], PAYMENT_SPECS)
        if options_probe.get("error") and options_probe["error"] != get_probe["error"]:
            add(target["findings"], "warning", "options_probe_failed", options_probe["error"], PAYMENT_SPECS)
        return target
    if get_observed and get_observed.get("truncated"):
        add(
            target["findings"],
            "warning",
            "body_truncated",
            f"The GET body was longer than {MAX_BODY} bytes. The problem code was read from the prefix.",
            PAYMENT_SPECS,
        )
    classified = classify_exchange(
        get_observed["status"],
        get_observed["rawLines"],
        get_observed["body"],
    )
    target["protocol"] = classified["protocol"]
    target["status"] = classified["status"]
    target["problemCode"] = classified["problemCode"]
    target["http11Bytes"] = classified["http11Bytes"]
    target["x402"] = classified["x402"]
    target["mpp"] = classified["mpp"]
    target["cors"] = classified["cors"]
    target["findings"].extend(classified["findings"])
    if options_probe.get("error"):
        add(target["findings"], "warning", "options_probe_failed", options_probe["error"], PAYMENT_SPECS)
    return target


def check_ucp_origin(origin, timeout, allow_loopback):
    target = {
        "kind": "ucp",
        "origin": origin if isinstance(origin, str) else "",
        "url": None,
        "protocol": "ucp",
        "paid": False,
        "checkoutCalls": 0,
        "toolsCallSent": 0,
        "profileValid": False,
        "httpsIntegrity": False,
        "findings": [],
        "probes": [],
    }
    try:
        url = normalize_ucp_url(origin)
    except UsageError as exc:
        target["findings"].append(finding("error", "ucp_origin_rejected", str(exc), UCP_SPECS))
        return target
    target["url"] = display_url(url)
    probe, observed = probe_once(url, "ucp", timeout, allow_loopback)
    target["probes"].append(probe)
    if probe.get("error"):
        code = "probe_refused" if any(
            token in probe["error"]
            for token in ("Refusing", "allowed", "https", "non-public", "userinfo", "DNS", "longer", "fragment", "credential")
        ) else "probe_failed"
        add(target["findings"], "error", code, probe["error"], UCP_SPECS)
        return target
    if observed.get("truncated"):
        add(
            target["findings"],
            "error",
            "ucp_body_truncated",
            f"The profile body was longer than {MAX_BODY} bytes.",
            UCP_SPECS,
        )
        return target
    findings, document = assess_ucp_response(observed["status"], observed.get("contentType"), observed.get("body") or b"")
    target["findings"].extend(findings)
    target["status"] = observed["status"]
    target["contentType"] = observed.get("contentType")
    target["bodyBytes"] = len(observed.get("body") or b"")
    target["sha256"] = sha256_bytes(observed.get("body") or b"")
    summary = profile_summary(document)
    target.update(summary)
    https_codes = {item["code"] for item in target["findings"] if item["code"] == "ucp_https_integrity"}
    target["httpsIntegrity"] = document is not None and not https_codes and observed["status"] == 200
    target["profileValid"] = observed["status"] == 200 and document is not None and not any(
        item["severity"] == "error" for item in target["findings"]
    )
    return target


def new_report(strict):
    return {
        "name": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "researchMethod": RESEARCH_METHOD,
        "paid": False,
        "paymentHeadersSent": 0,
        "toolsCallSent": 0,
        "checkoutCalls": 0,
        "pilotQa": PILOT_VALUE,
        "userAgent": USER_AGENT,
        "corsOrigin": CORS_ORIGIN,
        "methods": ["GET", "OPTIONS"],
        "ok": False,
        "strict": bool(strict),
        "errorCount": 0,
        "warningCount": 0,
        "protocols": [],
        "targets": [],
        "nextStep": None,
    }


def finalize(report):
    findings = [item for target in report["targets"] for item in target.get("findings") or []]
    errors = sum(1 for item in findings if item["severity"] == "error")
    warnings = sum(1 for item in findings if item["severity"] == "warning")
    report["errorCount"] = errors
    report["warningCount"] = warnings
    report["ok"] = errors == 0 and not (report["strict"] and warnings > 0)
    protocols = []
    for target in report["targets"]:
        protocol = target.get("protocol")
        if protocol:
            protocols.append(protocol)
    report["protocols"] = protocols
    report["checkoutCalls"] = 0
    report["toolsCallSent"] = 0
    report["paymentHeadersSent"] = 0
    report["paid"] = False
    report["nextStep"] = dict(NEXT_STEP) if errors else None
    methods = []
    for target in report["targets"]:
        for probe in target.get("probes") or []:
            method = probe.get("method")
            if method and method not in methods:
                methods.append(method)
    if methods:
        report["methods"] = methods
    return report


def check(urls=None, origins=None, timeout=20, allow_loopback=False, strict=False):
    report = new_report(strict)
    targets = []
    for url in urls or []:
        targets.append(check_payment_url(url, timeout, allow_loopback))
    for origin in origins or []:
        targets.append(check_ucp_origin(origin, timeout, allow_loopback))
    report["targets"] = targets
    return finalize(report)


def github_escape(text):
    return str(text).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def render_text(report):
    lines = [
        f"{CHECKER} {VERSION}",
        (
            f"ok={str(report['ok']).lower()} errors={report['errorCount']} "
            f"warnings={report['warningCount']} paid=false checkoutCalls=0 toolsCallSent=0"
        ),
        f"research method: {RESEARCH_METHOD}",
    ]
    for target in report["targets"]:
        if target.get("kind") == "ucp":
            lines.append(
                "ucp {url} status={status} version={version} profileValid={valid} httpsIntegrity={https}".format(
                    url=target.get("url") or target.get("origin"),
                    status=target.get("status"),
                    version=target.get("version"),
                    valid=str(target.get("profileValid")).lower(),
                    https=str(target.get("httpsIntegrity")).lower(),
                )
            )
        else:
            info = target.get("http11Bytes") or {}
            lines.append(
                "payment {url} protocol={protocol} status={status} rawLine={raw} value={value} reconstructed={reconstructed}".format(
                    url=target.get("url"),
                    protocol=target.get("protocol"),
                    status=target.get("status"),
                    raw=info.get("rawLineBytes"),
                    value=info.get("valueBytes"),
                    reconstructed=info.get("reconstructedLineBytes"),
                )
            )
        for item in target.get("findings") or []:
            lines.append(f"{item['severity']} {item['code']} {item['message']}")
    step = report.get("nextStep")
    if step:
        lines.append("next: " + step["summary"])
        for link in step.get("links") or []:
            lines.append("link: " + link)
    return "\n".join(lines) + "\n"


def render_summary(report):
    lines = [
        "## MPP and UCP check",
        "",
        "Paid: false. Checkout calls: 0. Tools calls: 0. Methods are GET and OPTIONS.",
        "",
        "| Target | Kind | Protocol | Status | Result |",
        "| --- | --- | --- | --- | --- |",
    ]
    for target in report["targets"]:
        url = str(target.get("url") or target.get("origin") or "").replace("|", "/")
        if target.get("kind") == "ucp":
            result = "valid" if target.get("profileValid") else "invalid"
            protocol = "ucp"
        else:
            result = target.get("protocol")
            protocol = target.get("protocol")
        lines.append(
            f"| {url} | {target.get('kind')} | {protocol} | {target.get('status')} | {result} |"
        )
    lines.append("")
    if report["errorCount"] or report["warningCount"]:
        lines.append("### Findings")
        lines.append("")
        for target in report["targets"]:
            for item in target.get("findings") or []:
                lines.append(f"- {item['severity']} `{item['code']}` {item['message']}")
        lines.append("")
    step = report.get("nextStep")
    if step:
        lines.append("### Next step")
        lines.append("")
        lines.append(step["summary"])
        lines.append("")
        for link in step.get("links") or []:
            lines.append(f"- {link}")
        lines.append("")
    return "\n".join(lines)


def render_annotations(report):
    lines = []
    for target in report["targets"]:
        for item in target.get("findings") or []:
            if item["severity"] == "error":
                command = "error"
            elif item["severity"] == "warning":
                command = "warning"
            else:
                continue
            lines.append(f"::{command} title={github_escape(item['code'])}::{github_escape(item['message'])}")
    return "\n".join(lines) + ("\n" if lines else "")


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True, separators=(",", ":"))
    marker = f"MPPUCP_{os.urandom(8).hex()}"
    protocol = ",".join(report.get("protocols") or [])
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"protocol={protocol}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write(f"json<<{marker}\n{payload}\n{marker}\n")


def append_text(path, text):
    if not path:
        return
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text)
        if not text.endswith("\n"):
            handle.write("\n")


def emit(report, as_json=False, summary_path=None, output_path=None):
    if os.environ.get("GITHUB_ACTIONS") == "true" and not as_json:
        sys.stdout.write(render_annotations(report))
    if as_json:
        json.dump(report, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(render_text(report))
    summary = summary_path or os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        append_text(summary, render_summary(report))
    if output_path:
        directory = os.path.dirname(output_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    write_github_output(report)


def dedupe(items, limit, label):
    found = []
    seen = set()
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        found.append(item)
    if len(found) > limit:
        raise UsageError(f"Refusing more than {limit} {label}.")
    return found


def parse_timeout(value):
    try:
        timeout = float(value)
    except (TypeError, ValueError) as exc:
        raise UsageError("Timeout must be a number of seconds.") from exc
    if timeout < 1 or timeout > 60:
        raise UsageError("Timeout must be from 1 to 60 seconds.")
    return timeout


def build_parser():
    parser = argparse.ArgumentParser(prog="mpp_ucp_check")
    parser.add_argument("--url", action="append", default=[], help="HTTPS resource URL to classify. Repeat or separate with commas.")
    parser.add_argument("--ucp-origin", action="append", default=[], help="HTTPS origin. The check fetches only /.well-known/ucp.")
    parser.add_argument("--timeout", default="20", help="Per request timeout in seconds.")
    parser.add_argument("--strict", action="store_true", help="Warnings fail the process.")
    parser.add_argument("--allow-loopback", action="store_true", help="Permit loopback http and https fixtures.")
    parser.add_argument("--json", action="store_true", help="Print the JSON report.")
    parser.add_argument("--summary", help="Append markdown to this path.")
    parser.add_argument("--output", help="Write the JSON report to this path.")
    parser.add_argument("--from-env", action="store_true", help="Read INPUT_* variables for the GitHub Action.")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.from_env:
            urls = split_list(os.environ.get("INPUT_URL", "")) + split_list(os.environ.get("INPUT_URLS", ""))
            origins = split_list(os.environ.get("INPUT_UCP_ORIGIN", "")) + split_list(os.environ.get("INPUT_UCP_ORIGINS", ""))
            args.strict = truthy(os.environ.get("INPUT_STRICT", "")) or args.strict
            timeout_value = os.environ.get("INPUT_TIMEOUT_SECONDS") or args.timeout
            allow_loopback = False
        else:
            urls = split_list(args.url)
            origins = split_list(args.ucp_origin)
            timeout_value = args.timeout
            allow_loopback = args.allow_loopback
        urls = dedupe(urls, MAX_TARGETS, "URLs")
        origins = dedupe(origins, MAX_TARGETS, "UCP origins")
        if not urls and not origins:
            raise UsageError("Pass --url, --ucp-origin, or both.")
        timeout = parse_timeout(timeout_value)
    except UsageError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    report = check(urls, origins, timeout=timeout, allow_loopback=allow_loopback, strict=args.strict)
    emit(report, as_json=args.json, summary_path=args.summary, output_path=args.output)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
