#!/usr/bin/env python3
"""Unpaid read-only HTTP/1.1 probe for SEP-2127, Web Bot Auth, and header size.

GET only. No POST, no payment header, no Signature-Agent request header.
Every request sends X-Pilot-QA: 1. These probes are not demand and not revenue.
Contact: contact@neomorphic.io.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import ipaddress
import json
import re
import socket
import ssl
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit, urlunsplit

CONTACT = "contact@neomorphic.io"
USER_AGENT = "cursor-fleet-readonly/1.0 (contact@neomorphic.io)"
ORIGIN = "https://example.com"
QA_HEADER = "X-Pilot-QA: 1"
TASK_LIMIT = 8192
REPO_FAIL = 8190
REPO_WARN = 6500
HEADER_CAP = 131072
BODY_CAP = 262144
STREAM_CAP = 4096
SPEC_CAP = 2_000_000
DEADLINE_S = 12
TARGET_COUNT = 100
QUOTAS = (("mcp", 45), ("x402", 35), ("mpp", 20))

AI_CATALOG_PATH = "/.well-known/ai-catalog.json"
DEPRECATED_JSON_PATH = "/.well-known/mcp/server-card.json"
LEGACY_CARD_PATH = "/.well-known/mcp/server-card"
WBA_DIRECTORY_PATH = "/.well-known/http-message-signatures-directory"

ACCEPT_RESOURCE = "application/json, text/event-stream, text/plain, */*;q=0.1"
ACCEPT_CARD = "application/mcp-server-card+json, application/json;q=0.5, */*;q=0.1"
ACCEPT_CATALOG = "application/ai-catalog+json, application/json;q=0.5, */*;q=0.1"
ACCEPT_WBA = "application/http-message-signatures-directory+json, application/json;q=0.5, */*;q=0.1"
ACCEPT_SPEC = "text/plain, text/markdown, text/html, application/json, */*;q=0.1"

CARD_MEDIA = "application/mcp-server-card+json"
CATALOG_MEDIA = "application/ai-catalog+json"
WBA_MEDIA = "application/http-message-signatures-directory+json"

SPEC_URLS = (
    "https://modelcontextprotocol.io/seps/2127-mcp-server-cards",
    "https://raw.githubusercontent.com/modelcontextprotocol/ext-server-card/main/docs/discovery.md",
    "https://datatracker.ietf.org/doc/html/draft-ietf-webbotauth-httpsig-protocol-01",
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

RAW_HEADER_NAMES = {
    "access-control-allow-credentials",
    "access-control-allow-headers",
    "access-control-allow-methods",
    "access-control-allow-origin",
    "access-control-expose-headers",
    "access-control-max-age",
    "age",
    "allow",
    "cache-control",
    "content-type",
    "etag",
    "vary",
}

RETRYABLE = {"timeout", "connection_reset", "connection_refused"}
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


class ProbeError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_text(text):
    return sha256_bytes(text.encode("utf-8"))


def force_ascii(text):
    out = []
    for char in str(text):
        code = ord(char)
        if char == "\n":
            out.append("\n")
        elif 32 <= code < 127:
            out.append(char)
        else:
            out.append("\\u%04x" % code)
    return "".join(out)


def ascii_escape(value):
    if value is None:
        return ""
    out = []
    for char in str(value):
        code = ord(char)
        if char in "\r\n\t":
            out.append(" ")
        elif 32 <= code < 127:
            out.append(char)
        else:
            out.append("\\u%04x" % code)
    return "".join(out)


def ascii_reason(value, limit=80):
    text = ascii_escape(value)
    return text[:limit]


def repo_sha(repo):
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=repo,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    text = out.strip()
    if re.fullmatch(r"[0-9a-f]{40}", text):
        return text
    return None


def id_key(row):
    ident = str(row.get("source_id") or row.get("id") or "")
    match = re.search(r"(\d+)$", ident)
    number = int(match.group(1)) if match else 10**9
    return (number, ident, str(row.get("url") or ""))


def concrete_reason(url):
    if not isinstance(url, str) or not url or len(url) > 2048:
        return False, "url_unusable"
    try:
        parts = urlsplit(url)
        _ = parts.port
    except ValueError:
        return False, "url_unusable"
    if parts.scheme != "https" or not parts.hostname:
        return False, "not_https"
    if parts.username is not None or parts.password is not None or parts.fragment:
        return False, "credentials_or_fragment"
    host = parts.hostname.lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith(
        (".local", ".internal", ".localhost")
    ):
        return False, "local_host"
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None and not literal.is_global:
        return False, "non_global_literal"
    path = parts.path or ""
    if any(mark in path for mark in (":", "{", "}", " ")):
        return False, "non_concrete_path"
    for key, _value in parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in CREDENTIAL_QUERY_KEYS:
            return False, "credential_query"
    try:
        host.encode("idna")
    except UnicodeError:
        return False, "bad_host"
    return True, ""


def prepare_pool(rows):
    ready = []
    excluded = []
    seen = set()
    for row in sorted(rows, key=id_key):
        url = row.get("url")
        if url in seen:
            continue
        seen.add(url)
        ok, why = concrete_reason(url)
        if not ok:
            excluded.append(
                {
                    "source_id": row.get("source_id"),
                    "protocol": row.get("protocol"),
                    "url": url if isinstance(url, str) else None,
                    "reason": why,
                    "evidence": "FILE_ON_MAIN",
                }
            )
            continue
        ready.append(row)
    return ready, excluded


def select_endpoints(pools, quotas=QUOTAS, target=TARGET_COUNT):
    prepared = {}
    excluded = []
    for protocol, rows in pools.items():
        ready, extra = prepare_pool(rows)
        prepared[protocol] = ready
        excluded.extend(extra)
    selected = []
    used = set()

    def take(protocol, limit):
        taken = 0
        for row in prepared.get(protocol, []):
            if taken >= limit or len(selected) >= target:
                break
            if row["url"] in used:
                continue
            used.add(row["url"])
            selected.append(row)
            taken += 1
        return taken

    filled = {}
    for protocol, quota in quotas:
        filled[protocol] = take(protocol, quota)
    if len(selected) < target:
        for protocol, _quota in quotas:
            if len(selected) >= target:
                break
            filled[protocol] = filled.get(protocol, 0) + take(protocol, target - len(selected))
    available = {protocol: len(rows) for protocol, rows in prepared.items()}
    return selected[:target], excluded, filled, available


def load_targets(repo):
    path = repo / "conformance-index" / "targets.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    pools = {"mcp": [], "x402": [], "mpp": []}
    for row in document.get("targets") or []:
        protocol = row.get("protocol")
        if protocol not in pools:
            continue
        pools[protocol].append(
            {
                "protocol": protocol,
                "url": row.get("url"),
                "source_id": row.get("id"),
                "source_file": "conformance-index/targets.json",
                "source_label": ascii_escape(row.get("source") or "")[:300],
                "url_evidence": "FILE_ON_MAIN",
            }
        )
    return pools


def load_mpp_index(repo):
    path = repo / "conformance-index" / "index-2026-12-03-v5.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for row in document.get("results") or []:
        if row.get("protocol") != "mpp":
            continue
        rows.append(
            {
                "protocol": "mpp",
                "url": row.get("url"),
                "source_id": row.get("id"),
                "source_file": "conformance-index/index-2026-12-03-v5.json",
                "source_label": ascii_escape(row.get("source") or "")[:300],
                "url_evidence": "FILE_ON_MAIN",
            }
        )
    return rows


def server_card_url(url):
    parts = urlsplit(url)
    path = parts.path or "/"
    query_dropped = bool(parts.query)
    trimmed = path.rstrip("/") or "/"
    if trimmed.endswith("/server-card") or trimmed.endswith("/server-card.json"):
        kept = trimmed
        return urlunsplit((parts.scheme, parts.netloc, kept, "", "")), query_dropped
    if path.endswith("/"):
        path = path + "server-card"
    else:
        path = path + "/server-card"
    return urlunsplit((parts.scheme, parts.netloc, path, "", "")), query_dropped


def origin_url(url, path):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def request_target(parts):
    path = parts.path or "/"
    if parts.query:
        return path + "?" + parts.query
    return path


def host_header(parts):
    host = parts.hostname.encode("idna").decode("ascii")
    if ":" in host:
        host = "[" + host + "]"
    port = parts.port
    if port and not (parts.scheme == "https" and port == 443):
        return host + ":" + str(port)
    return host


def build_request(url, accept):
    parts = urlsplit(url)
    target = request_target(parts)
    lines = [
        "GET " + target + " HTTP/1.1",
        "Host: " + host_header(parts),
        "User-Agent: " + USER_AGENT,
        "X-Pilot-QA: 1",
        "Accept: " + accept,
        "Accept-Encoding: identity",
        "Origin: " + ORIGIN,
        "Connection: close",
    ]
    raw = "\r\n".join(lines) + "\r\n\r\n"
    if not raw.isascii() or not target.isascii():
        raise ProbeError("non_ascii_request")
    encoded = raw.encode("ascii")
    if b"Signature-Agent:" in encoded or b"Authorization:" in encoded or b"PAYMENT-" in encoded:
        raise ProbeError("forbidden_request_header")
    if not encoded.startswith(b"GET "):
        raise ProbeError("method_not_get")
    return encoded


def choose_accept(roles):
    names = set(roles)
    if names & {"server_card", "deprecated_server_card_json", "legacy_well_known_server_card"}:
        return ACCEPT_CARD
    if "ai_catalog" in names:
        return ACCEPT_CATALOG
    if "wba_directory" in names:
        return ACCEPT_WBA
    if "spec_source" in names:
        return ACCEPT_SPEC
    return ACCEPT_RESOURCE


def lookup_global_ip(hostname):
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise ProbeError("dns", ascii_reason(str(exc), 160)) from exc
    ips = []
    for info in infos:
        raw = info[4][0].split("%", 1)[0]
        if raw.startswith("::ffff:"):
            raw = raw[7:]
        try:
            ips.append(ipaddress.ip_address(raw))
        except ValueError as exc:
            raise ProbeError("dns", "unreadable_address") from exc
    if not ips:
        raise ProbeError("dns", "no_address")
    if any(not ip.is_global for ip in ips):
        raise ProbeError("dns_not_global", "resolved_address_not_global")
    public = sorted(ips, key=lambda ip: (ip.version != 4, ip.version))
    return public[0]


def recv_some(sock, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ProbeError("timeout")
    sock.settimeout(min(8.0, remaining))
    try:
        return sock.recv(8192)
    except socket.timeout as exc:
        raise ProbeError("timeout") from exc


def read_headers(sock, deadline):
    buf = b""
    capped = False
    while b"\r\n\r\n" not in buf:
        if len(buf) > HEADER_CAP:
            capped = True
            break
        chunk = recv_some(sock, deadline)
        if not chunk:
            break
        buf += chunk
    if capped:
        return buf[: HEADER_CAP + 1], b"", True
    marker = buf.find(b"\r\n\r\n")
    if marker < 0:
        raise ProbeError("incomplete_headers")
    return buf[: marker + 4], buf[marker + 4 :], False


def read_exact(sock, buf, need, max_body, deadline):
    truncated = need > max_body
    target = min(need, max_body)
    while len(buf) < target:
        chunk = recv_some(sock, deadline)
        if not chunk:
            return bytes(buf), True, True
        buf += chunk
    return bytes(buf[:target]), truncated, False


def read_until_close(sock, buf, max_body, deadline):
    truncated = False
    incomplete = False
    try:
        while len(buf) <= max_body:
            chunk = recv_some(sock, deadline)
            if not chunk:
                return bytes(buf[:max_body]), truncated, False
            buf += chunk
            if len(buf) > max_body:
                truncated = True
                return bytes(buf[:max_body]), truncated, False
    except ProbeError as exc:
        if exc.code == "timeout":
            return bytes(buf[:max_body]), True, True
        raise
    return bytes(buf[:max_body]), truncated, incomplete


def read_chunked(sock, buf, max_body, deadline):
    out = bytearray()
    truncated = False
    while True:
        while b"\r\n" not in buf:
            chunk = recv_some(sock, deadline)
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
            chunk = recv_some(sock, deadline)
            if not chunk:
                return bytes(out), True, True
            buf += chunk
        out += buf[:take]
        buf = buf[take:]
        if truncated:
            return bytes(out), True, False
        while len(buf) < 2:
            chunk = recv_some(sock, deadline)
            if not chunk:
                return bytes(out), truncated, True
            buf += chunk
        if not buf.startswith(b"\r\n"):
            return bytes(out), truncated, True
        buf = buf[2:]


def parse_status_line(line):
    text = line.decode("latin-1", "replace")
    parts = text.split(" ", 2)
    if len(parts) < 2 or not parts[1].isdigit():
        return None, "", ""
    reason = parts[2] if len(parts) > 2 else ""
    return int(parts[1]), parts[0], reason


def split_header_block(header):
    if header.endswith(b"\r\n\r\n"):
        core = header[:-4]
    else:
        core = header
    lines = core.split(b"\r\n") if core else []
    if not lines:
        raise ProbeError("missing_status_line")
    return lines[0], lines[1:]


def field_value(line):
    raw = line.split(b":", 1)[1]
    if raw.startswith(b" "):
        raw = raw[1:]
    return raw


def measure_fields(field_lines):
    fields = []
    folding = False
    for line in field_lines:
        if line.startswith(b" ") or line.startswith(b"\t"):
            folding = True
        name = ""
        value = ""
        if b":" in line and not line[:1] in (b" ", b"\t"):
            raw_name, _rest = line.split(b":", 1)
            name = raw_name.decode("latin-1", "replace").lower()
            value = field_value(line).decode("latin-1", "replace")
        fields.append({"name": name, "value": value, "line_bytes": len(line) + 2, "raw": line})
    return fields, folding


def grouped_headers(fields):
    found = {}
    for field in fields:
        if not field["name"]:
            continue
        found.setdefault(field["name"], []).append(field)
    return found


def header_values_bytes(group):
    return sum(len(field_value(item["raw"])) for item in group)


def payment_fields(fields):
    return [field for field in fields if field["name"] == "payment-required"]


def size_band(size):
    if size is None:
        return None
    if size > REPO_FAIL:
        return "FAIL"
    if size > REPO_WARN:
        return "WARN"
    return "PASS"


def auth_schemes(value):
    schemes = []
    names = []
    current = []
    in_quotes = False
    for char in value:
        if char == '"':
            in_quotes = not in_quotes
            current.append(char)
            continue
        if char == "," and not in_quotes:
            piece = "".join(current).strip()
            if piece:
                scheme, params = split_challenge(piece)
                if scheme:
                    schemes.append(scheme)
                names.extend(params)
            current = []
            continue
        current.append(char)
    piece = "".join(current).strip()
    if piece:
        scheme, params = split_challenge(piece)
        if scheme:
            schemes.append(scheme)
        names.extend(params)
    return schemes, names


def split_challenge(piece):
    if "=" in piece.split(" ", 1)[0]:
        return "", parameter_names(piece)
    parts = piece.split(" ", 1)
    scheme = parts[0].strip()
    if not scheme or not re.fullmatch(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+", scheme):
        return "", parameter_names(piece)
    params = parameter_names(parts[1]) if len(parts) == 2 else []
    return scheme, params


def parameter_names(text):
    names = []
    for match in re.finditer(r"([!#$%&'*+\-.^_`|~0-9A-Za-z]+)\s*=", text or ""):
        names.append(match.group(1).lower())
    return names


def may_store_authenticate(value):
    lowered = value.lower()
    if len(value) > 160:
        return False
    if any(word in lowered for word in ("amount", "payto", "payee", "request=")):
        return False
    return True


def expose_tokens(values):
    tokens = []
    for value in values:
        for part in str(value).split(","):
            token = part.strip().strip('"').strip().lower()
            if token:
                tokens.append(token)
    return tokens


def media_base(value):
    if not value:
        return ""
    return value.split(";", 1)[0].strip().lower()


def sensitive_name(name):
    markers = ("cookie", "authorization", "token", "secret", "api-key", "apikey", "password")
    return any(marker in name for marker in markers)


def select_header_record(name, group, status):
    values = [item["value"] for item in group]
    raw_bytes = b"\n".join(field_value(item["raw"]) for item in group)
    record = {
        "present": True,
        "count": len(group),
        "bytes": len(raw_bytes),
        "sha256": sha256_bytes(raw_bytes),
        "value_stored": False,
    }
    if status is None:
        return record
    if name == "www-authenticate":
        schemes, params = [], []
        for value in values:
            found_schemes, found_params = auth_schemes(value)
            schemes.extend(found_schemes)
            params.extend(found_params)
        record["schemes"] = schemes
        record["parameter_names"] = sorted(set(params))
        if len(values) == 1 and may_store_authenticate(values[0]):
            record["values"] = values
            record["value_stored"] = True
        return record
    if name == "signature-agent":
        if len(values) == 1 and len(values[0]) <= 500 and values[0].isascii():
            record["values"] = values
            record["value_stored"] = True
        return record
    if name in {"signature", "signature-input", "payment-required", "payment-response", "mcp-session-id"}:
        return record
    if sensitive_name(name):
        return record
    if name == "location":
        record["value_stored"] = False
        if len(values) == 1:
            loc = values[0]
            try:
                parts = urlsplit(loc)
            except ValueError:
                parts = None
            if parts and parts.scheme in {"https", "http"} and parts.hostname:
                record["location_host"] = parts.hostname.lower()
            if (
                parts
                and not parts.username
                and not parts.query
                and len(loc) <= 300
                and loc.isascii()
            ):
                record["values"] = [loc]
                record["value_stored"] = True
        return record
    if name in RAW_HEADER_NAMES:
        joined = " | ".join(values)
        if len(joined) <= 4000:
            record["values"] = values
            record["value_stored"] = True
        return record
    return record


def header_report(fields, status):
    grouped = grouped_headers(fields)
    selected = {}
    for name, group in grouped.items():
        interesting = (
            name in RAW_HEADER_NAMES
            or name
            in {
                "www-authenticate",
                "signature",
                "signature-input",
                "signature-agent",
                "payment-required",
                "payment-response",
                "mcp-session-id",
                "location",
                "content-length",
                "transfer-encoding",
                "set-cookie",
            }
            or "signature" in name
            or name.startswith("access-control-")
            or "webbot" in name
        )
        if interesting:
            selected[name] = select_header_record(name, group, status)
    expose_values = [item["value"] for item in grouped.get("access-control-expose-headers", [])]
    tokens = expose_tokens(expose_values) if status is not None else []
    token_set = set(tokens)
    acao_values = [item["value"].strip() for item in grouped.get("access-control-allow-origin", [])]
    acac_values = [item["value"].strip().lower() for item in grouped.get("access-control-allow-credentials", [])]
    content_values = [item["value"] for item in grouped.get("content-type", [])]
    content_type = content_values[0] if content_values else ""
    length_values = [item["value"].strip() for item in grouped.get("content-length", [])]
    content_length = None
    if len(length_values) == 1 and length_values[0].isdigit():
        content_length = int(length_values[0])
    live = status is not None

    def flag(value):
        return value if live else None

    schemes = []
    if live and "www-authenticate" in selected:
        schemes = selected["www-authenticate"].get("schemes") or []
    acao = None
    if live and len(acao_values) == 1 and acao_values[0].isascii() and len(acao_values[0]) <= 300:
        acao = acao_values[0]
    return {
        "selected_headers": selected,
        "content_type": content_type if live else "",
        "content_length": content_length,
        "transfer_encoding": (
            selected.get("transfer-encoding", {}).get("values", [""])[0]
            if live and selected.get("transfer-encoding", {}).get("value_stored")
            else (",".join(item["value"] for item in grouped.get("transfer-encoding", [])) if live else "")
        ),
        "expose_present": flag(bool(expose_values)),
        "expose_tokens": tokens if live else [],
        "expose_star": flag("*" in token_set),
        "expose_payment_required": flag("payment-required" in token_set),
        "expose_payment_response": flag("payment-response" in token_set),
        "expose_www_authenticate": flag("www-authenticate" in token_set),
        "expose_etag": flag("etag" in token_set),
        "expose_signature_agent": flag("signature-agent" in token_set),
        "signature_agent_present": flag("signature-agent" in grouped),
        "signature_present": flag("signature" in grouped),
        "signature_input_present": flag("signature-input" in grouped),
        "www_authenticate_present": flag("www-authenticate" in grouped),
        "www_authenticate_schemes": schemes if live else [],
        "payment_required_present": flag("payment-required" in grouped),
        "acao": acao,
        "acao_star": flag(any(value == "*" for value in acao_values)),
        "acao_exact_probe_origin": flag(any(value == ORIGIN for value in acao_values)),
        "acao_credentials_true": flag(any(value == "true" for value in acac_values)),
        "set_cookie_present": flag("set-cookie" in grouped),
    }


def payment_report(fields):
    found = payment_fields(fields)
    if not found:
        return {
            "payment_required_field_count": 0,
            "payment_required_line_bytes": None,
            "payment_required_value_bytes": None,
            "payment_required_reconstructed_line_bytes": None,
            "payment_required_line_sha256": None,
            "payment_required_value_sha256": None,
            "payment_required_value_stored": False,
        }
    longest = max(found, key=lambda item: item["line_bytes"])
    value = field_value(longest["raw"])
    line_bytes = longest["line_bytes"]
    reconstructed = len(b"PAYMENT-REQUIRED: ") + len(value) + 2
    return {
        "payment_required_field_count": len(found),
        "payment_required_line_bytes": line_bytes,
        "payment_required_value_bytes": len(value),
        "payment_required_reconstructed_line_bytes": reconstructed,
        "payment_required_line_sha256": sha256_bytes(longest["raw"] + b"\r\n"),
        "payment_required_value_sha256": sha256_bytes(value),
        "payment_required_value_stored": False,
    }


def task_8192(status, block_over, line_over, pay_line_over, pay_value_over):
    if status is None:
        return None
    if block_over or line_over or pay_line_over or pay_value_over:
        return "fail"
    return "pass"


def walk_private(node, budget):
    if budget[0] <= 0:
        return False
    budget[0] -= 1
    if isinstance(node, dict):
        if "kty" in node and "d" in node:
            return True
        return any(walk_private(value, budget) for value in node.values())
    if isinstance(node, list):
        return any(walk_private(value, budget) for value in node[:40])
    return False


def url_sample_ok(url):
    ok, _why = concrete_reason(url)
    return ok and len(url) <= 300


def summarize_json(body, roles):
    names = set(roles)
    parse_roles = names & {
        "server_card",
        "ai_catalog",
        "deprecated_server_card_json",
        "legacy_well_known_server_card",
        "wba_directory",
    }
    if not parse_roles:
        return None
    stripped = body.lstrip()
    if not stripped.startswith((b"{", b"[")):
        return {"parsed": False}
    try:
        document = json.loads(stripped.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return {"parsed": False}
    summary = {"parsed": True, "private_jwk_field_present": walk_private(document, [2000])}
    if isinstance(document, dict):
        summary["json_type"] = "object"
        summary["top_level_keys"] = sorted(str(key) for key in list(document.keys())[:40])
    elif isinstance(document, list):
        summary["json_type"] = "array"
        summary["array_length"] = len(document)
        return summary
    else:
        summary["json_type"] = "other"
        return summary
    if names & {"server_card", "deprecated_server_card_json", "legacy_well_known_server_card"}:
        remotes = document.get("remotes")
        name = document.get("name")
        summary["name_present"] = isinstance(name, str) and bool(name)
        summary["version_present"] = isinstance(document.get("version"), str)
        summary["description_present"] = isinstance(document.get("description"), str)
        summary["remotes_present"] = isinstance(remotes, list)
        summary["remotes_count"] = len(remotes) if isinstance(remotes, list) else None
        summary["schema_present"] = "$schema" in document
        if isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", name):
            summary["name"] = name
        schema = document.get("$schema")
        if isinstance(schema, str) and url_sample_ok(schema) and "?" not in schema and len(schema) <= 200:
            summary["schema_url"] = schema
    if "ai_catalog" in names and isinstance(document, dict):
        spec = document.get("specVersion")
        if isinstance(spec, str) and spec.isascii() and len(spec) <= 40:
            summary["spec_version"] = spec
        entries = document.get("entries")
        if isinstance(entries, list):
            summary["entries_count"] = len(entries)
            cards = 0
            with_url = 0
            with_data = 0
            samples = []
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                if entry.get("type") == CARD_MEDIA:
                    cards += 1
                    url = entry.get("url")
                    if isinstance(url, str) and url_sample_ok(url) and len(samples) < 8:
                        samples.append(url)
                if isinstance(entry.get("url"), str):
                    with_url += 1
                if "data" in entry:
                    with_data += 1
            summary["mcp_server_card_entries"] = cards
            summary["entries_with_url"] = with_url
            summary["entries_with_data"] = with_data
            summary["sample_card_urls"] = samples
        else:
            summary["entries_count"] = None
    if "wba_directory" in names:
        keys = document.get("keys") if isinstance(document, dict) else None
        ktys = []
        if isinstance(keys, list):
            summary["keys_count"] = len(keys)
            for item in keys[:30]:
                if isinstance(item, dict) and isinstance(item.get("kty"), str):
                    kty = item["kty"]
                    if kty.isascii() and len(kty) <= 20:
                        ktys.append(kty)
        else:
            summary["keys_count"] = None
        summary["kty_values"] = sorted(set(ktys))
    summary["json_schema_validation"] = "not_run"
    return summary


def needle_hits(body):
    hits = {}
    needles = [
        "/server-card",
        "/.well-known/ai-catalog.json",
        "/.well-known/mcp/server-card.json",
        "Signature-Agent",
        "http-message-signatures-directory",
        "deprecated",
    ]
    for needle in needles:
        hits[needle] = body.count(needle.encode("ascii"))
    legacy = "/.well-known/mcp/server-card".encode("ascii")
    count = 0
    start = 0
    while True:
        index = body.find(legacy, start)
        if index < 0:
            break
        after = body[index + len(legacy) : index + len(legacy) + 5]
        if after != b".json":
            count += 1
        start = index + 1
    hits["/.well-known/mcp/server-card"] = count
    return hits


def media_type_match(roles, content_type):
    base = media_base(content_type)
    names = set(roles)
    if names & {"server_card", "deprecated_server_card_json", "legacy_well_known_server_card"}:
        return base == CARD_MEDIA
    if "ai_catalog" in names:
        return base == CATALOG_MEDIA
    if "wba_directory" in names:
        return base == WBA_MEDIA
    return None


def classify_exception(exc):
    if isinstance(exc, ProbeError):
        return exc.code, ascii_reason(exc.detail, 160)
    if isinstance(exc, socket.gaierror):
        return "dns", ascii_reason(str(exc), 160)
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return "timeout", ""
    if isinstance(exc, ConnectionRefusedError):
        return "connection_refused", ""
    if isinstance(exc, (ConnectionResetError, BrokenPipeError)):
        return "connection_reset", ""
    if isinstance(exc, ssl.SSLError):
        return "tls", ascii_reason(str(exc), 160)
    if isinstance(exc, OSError):
        return "connection", ascii_reason(str(exc), 160)
    return "internal", type(exc).__name__


def blank_result(url, roles, endpoint_ids, accept, error, detail, started):
    return {
        "url": url,
        "roles": sorted(roles),
        "endpoint_ids": sorted(endpoint_ids),
        "method": "GET",
        "accept": accept,
        "evidence": "insufficient-evidence",
        "status": None,
        "http_version": None,
        "reason_ascii": "",
        "error": error,
        "error_detail": detail,
        "attempts": 1,
        "elapsed_ms": int((time.monotonic() - started) * 1000),
        "alpn": None,
        "ip_version": None,
        "header_block_bytes": None,
        "header_block_sha256": None,
        "header_block_complete": None,
        "max_header_field_line_bytes": None,
        "status_line_bytes": None,
        "header_folding_present": None,
        "over_8192_header_block": None,
        "over_8192_header_field_line": None,
        "over_8192_payment_line": None,
        "over_8192_payment_value": None,
        "task_8192": None,
        "over_8190_header_block": None,
        "over_8190_payment_line": None,
        "over_8190_payment_value": None,
        "over_8190_reconstructed_line": None,
        "repo_6500_band_payment_line": None,
        "repo_6500_band_header_block": None,
        "payment_required_field_count": None,
        "payment_required_line_bytes": None,
        "payment_required_value_bytes": None,
        "payment_required_reconstructed_line_bytes": None,
        "payment_required_line_sha256": None,
        "payment_required_value_sha256": None,
        "payment_required_value_stored": False,
        "selected_headers": {},
        "content_type": "",
        "media_type_match": None,
        "expose_present": None,
        "expose_tokens": [],
        "expose_star": None,
        "expose_payment_required": None,
        "expose_payment_response": None,
        "expose_www_authenticate": None,
        "expose_etag": None,
        "expose_signature_agent": None,
        "signature_agent_present": None,
        "signature_present": None,
        "signature_input_present": None,
        "www_authenticate_present": None,
        "www_authenticate_schemes": [],
        "payment_required_present": None,
        "acao": None,
        "acao_star": None,
        "acao_exact_probe_origin": None,
        "acao_credentials_true": None,
        "set_cookie_present": None,
        "body_bytes": None,
        "body_sha256": None,
        "body_sha256_scope": None,
        "body_truncated": None,
        "body_incomplete": None,
        "content_length": None,
        "stream_capped": None,
        "json_summary": None,
        "needle_hits": None,
        "checked_at": now_utc(),
    }


def max_body_for(roles, content_type):
    if content_type and "text/event-stream" in content_type.lower():
        return STREAM_CAP, True
    if "spec_source" in roles:
        return SPEC_CAP, False
    return BODY_CAP, False


def fetch_once(url, roles, endpoint_ids, accept, context):
    started = time.monotonic()
    deadline = started + DEADLINE_S
    parts = urlsplit(url)
    try:
        request = build_request(url, accept)
        ip = lookup_global_ip(parts.hostname)
    except ProbeError as exc:
        result = blank_result(url, roles, endpoint_ids, accept, exc.code, ascii_reason(exc.detail, 160), started)
        return result
    port = parts.port or 443
    raw = None
    wrapped = None
    try:
        raw = socket.create_connection((str(ip), port), timeout=8)
        raw.settimeout(8)
        wrapped = context.wrap_socket(raw, server_hostname=parts.hostname)
        alpn = wrapped.selected_alpn_protocol()
        wrapped.sendall(request)
        header, leftover, capped = read_headers(wrapped, deadline)
        status_line, field_lines = split_header_block(header) if header.startswith(b"HTTP/") or b" " in header[:40] else (b"", [])
        status, version, reason = parse_status_line(status_line) if status_line else (None, "", "")
        fields, folding = measure_fields(field_lines) if status is not None else ([], False)
        pay = payment_report(fields) if status is not None else payment_report([])
        headers = header_report(fields, status) if status is not None else header_report([], None)
        content_type = headers.get("content_type") or ""
        cap, stream_capped = max_body_for(roles, content_type)
        body = b""
        truncated = False
        incomplete = False
        body_error = None
        if status is not None and capped:
            incomplete = True
            truncated = True
            body_error = "header_cap"
        elif status is not None:
            try:
                encoding = (headers.get("transfer_encoding") or "").lower()
                if "chunked" in encoding:
                    body, truncated, incomplete = read_chunked(wrapped, leftover, cap, deadline)
                elif headers.get("content_length") is not None:
                    body, truncated, incomplete = read_exact(
                        wrapped, leftover, headers["content_length"], cap, deadline
                    )
                else:
                    body, truncated, incomplete = read_until_close(wrapped, leftover, cap, deadline)
            except Exception as exc:
                body_error, _detail = classify_exception(exc)
                incomplete = True
                truncated = True
        field_lengths = [field["line_bytes"] for field in fields]
        max_field = max(field_lengths) if field_lengths else 0
        status_line_bytes = len(status_line) + 2 if status is not None else None
        block_bytes = len(header) if header else None
        block_over = bool(block_bytes is not None and block_bytes > TASK_LIMIT)
        if capped:
            block_over = True
            block_bytes = len(header)
        line_over = bool(max_field > TASK_LIMIT)
        pay_line = pay.get("payment_required_line_bytes")
        pay_value = pay.get("payment_required_value_bytes")
        error = None
        if status is None and capped:
            error = "header_cap"
        elif status is None:
            error = "not_http" if header else "incomplete_headers"
        elif body_error and body_error != "header_cap":
            error = body_error
        elif capped:
            error = "header_cap"
        result = blank_result(url, roles, endpoint_ids, accept, error, "", started)
        if status is not None:
            result.update(pay)
        result.update({key: value for key, value in headers.items() if key != "transfer_encoding"})
        result.update(
            {
                "evidence": "LIVE" if status is not None else "insufficient-evidence",
                "status": status,
                "http_version": version or None,
                "reason_ascii": ascii_reason(reason, 80),
                "error": error,
                "alpn": alpn,
                "ip_version": ip.version,
                "header_block_bytes": block_bytes,
                "header_block_sha256": sha256_bytes(header) if header else None,
                "header_block_complete": False if capped else True,
                "max_header_field_line_bytes": max_field if status is not None else None,
                "status_line_bytes": status_line_bytes,
                "header_folding_present": folding if status is not None else None,
                "over_8192_header_block": block_over if block_bytes is not None else None,
                "over_8192_header_field_line": line_over if status is not None else None,
                "over_8192_payment_line": bool(pay_line > TASK_LIMIT) if pay_line is not None else False if status is not None else None,
                "over_8192_payment_value": bool(pay_value > TASK_LIMIT) if pay_value is not None else False if status is not None else None,
                "over_8190_header_block": bool(block_bytes > REPO_FAIL) if block_bytes is not None else None,
                "over_8190_payment_line": bool(pay_line > REPO_FAIL) if pay_line is not None else False if status is not None else None,
                "over_8190_payment_value": bool(pay_value > REPO_FAIL) if pay_value is not None else False if status is not None else None,
                "over_8190_reconstructed_line": (
                    bool(pay["payment_required_reconstructed_line_bytes"] > REPO_FAIL)
                    if pay.get("payment_required_reconstructed_line_bytes") is not None
                    else False if status is not None else None
                ),
                "repo_6500_band_payment_line": size_band(pay_line) if status is not None else None,
                "repo_6500_band_header_block": size_band(block_bytes) if status is not None else None,
                "body_bytes": len(body) if status is not None and not capped else None,
                "body_sha256": sha256_bytes(body) if status is not None and not capped else None,
                "body_sha256_scope": (
                    ("prefix" if truncated or incomplete else "full") if status is not None and not capped else None
                ),
                "body_truncated": truncated if status is not None else None,
                "body_incomplete": incomplete if status is not None else None,
                "stream_capped": stream_capped if status is not None else None,
                "json_summary": summarize_json(body, roles) if status is not None and not capped else None,
                "needle_hits": needle_hits(body) if status is not None and not capped and "spec_source" in roles else None,
                "media_type_match": media_type_match(roles, content_type) if status is not None else None,
                "elapsed_ms": int((time.monotonic() - started) * 1000),
                "checked_at": now_utc(),
            }
        )
        result["task_8192"] = task_8192(
            status,
            bool(result["over_8192_header_block"]),
            bool(result["over_8192_header_field_line"]),
            bool(result["over_8192_payment_line"]),
            bool(result["over_8192_payment_value"]),
        )
        if capped and status is not None:
            result["task_8192"] = "fail"
        return result
    except Exception as exc:
        code, detail = classify_exception(exc)
        result = blank_result(url, roles, endpoint_ids, accept, code, detail, started)
        result["ip_version"] = ip.version if "ip" in locals() else None
        return result
    finally:
        for sock in (wrapped, raw):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass


def fetch_with_retry(url, roles, endpoint_ids, accept, context):
    last = None
    for attempt in (1, 2):
        result = fetch_once(url, roles, endpoint_ids, accept, context)
        result["attempts"] = attempt
        last = result
        if result.get("status") is not None:
            return result
        if result.get("error") not in RETRYABLE or attempt == 2:
            return result
        time.sleep(0.25)
    return last


class HostGate:
    def __init__(self):
        self._lock = threading.Lock()
        self._sems = {}

    def acquire(self, host):
        with self._lock:
            sem = self._sems.get(host)
            if sem is None:
                sem = threading.Semaphore(2)
                self._sems[host] = sem
        sem.acquire()
        return sem


def probe_id_for(url):
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


def build_jobs(endpoints):
    jobs = {}

    def add(url, role, endpoint_id):
        item = jobs.get(url)
        if item is None:
            item = {"url": url, "roles": set(), "endpoint_ids": set()}
            jobs[url] = item
        item["roles"].add(role)
        if endpoint_id:
            item["endpoint_ids"].add(endpoint_id)

    for endpoint in endpoints:
        add(endpoint["url"], "resource", endpoint["source_id"])
        if endpoint["protocol"] == "mcp":
            card, dropped = server_card_url(endpoint["url"])
            endpoint["server_card_url"] = card
            endpoint["server_card_query_dropped"] = dropped
            add(card, "server_card", endpoint["source_id"])
        else:
            endpoint["server_card_url"] = None
            endpoint["server_card_query_dropped"] = False
        for role, path in (
            ("ai_catalog", AI_CATALOG_PATH),
            ("deprecated_server_card_json", DEPRECATED_JSON_PATH),
            ("legacy_well_known_server_card", LEGACY_CARD_PATH),
            ("wba_directory", WBA_DIRECTORY_PATH),
        ):
            add(origin_url(endpoint["url"], path), role, endpoint["source_id"])
    for url in SPEC_URLS:
        add(url, "spec_source", None)
    built = []
    for url, item in jobs.items():
        roles = sorted(item["roles"])
        built.append(
            {
                "url": url,
                "roles": roles,
                "endpoint_ids": sorted(item["endpoint_ids"]),
                "accept": choose_accept(roles),
                "probe_id": probe_id_for(url),
            }
        )
    return built


def run_jobs(jobs, workers):
    context = ssl.create_default_context()
    context.set_alpn_protocols(["http/1.1"])
    gate = HostGate()
    results = []
    lock = threading.Lock()
    done = {"n": 0}

    def one(job):
        host = urlsplit(job["url"]).hostname or ""
        sem = gate.acquire(host)
        try:
            result = fetch_with_retry(
                job["url"], job["roles"], job["endpoint_ids"], job["accept"], context
            )
        finally:
            sem.release()
        result["probe_id"] = job["probe_id"]
        with lock:
            done["n"] += 1
            if done["n"] % 25 == 0 or done["n"] == len(jobs):
                print("probed " + str(done["n"]) + "/" + str(len(jobs)), flush=True)
        return result

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, job) for job in jobs]
        for future in as_completed(futures):
            results.append(future.result())
    results.sort(key=lambda item: item["url"])
    return results


def index_results(results):
    return {item["url"]: item for item in results}


def endpoint_view(endpoint, by_url):
    roles = [("resource", endpoint["url"])]
    if endpoint.get("server_card_url"):
        roles.append(("server_card", endpoint["server_card_url"]))
    for role, path in (
        ("ai_catalog", AI_CATALOG_PATH),
        ("deprecated_server_card_json", DEPRECATED_JSON_PATH),
        ("legacy_well_known_server_card", LEGACY_CARD_PATH),
        ("wba_directory", WBA_DIRECTORY_PATH),
    ):
        roles.append((role, origin_url(endpoint["url"], path)))
    probes = []
    for role, url in roles:
        probe = by_url.get(url)
        if probe is None:
            probes.append({"role": role, "url": url, "evidence": "insufficient-evidence", "status": None})
            continue
        probes.append({"role": role, "probe_id": probe["probe_id"], "url": url, "evidence": probe["evidence"], "status": probe["status"]})
    return {
        "source_id": endpoint["source_id"],
        "protocol": endpoint["protocol"],
        "url": endpoint["url"],
        "url_evidence": "FILE_ON_MAIN",
        "source_file": endpoint["source_file"],
        "source_label": endpoint["source_label"],
        "server_card_url": endpoint.get("server_card_url"),
        "server_card_query_dropped": endpoint.get("server_card_query_dropped"),
        "probes": probes,
    }


def count_dataset(endpoints, probes):
    counts = Counter()
    counts["endpoints"] = len(endpoints)
    counts["unique_probe_urls"] = len(probes)
    over = []
    cards_200 = []
    catalogs_200 = []
    deprecated_200 = []
    legacy_200 = []
    signature_agent = []
    for probe in probes:
        evidence = probe.get("evidence")
        counts["probes_" + str(evidence)] += 1
        if probe.get("method") == "GET":
            counts["get_requests_recorded"] += 1
            counts["wire_get_attempts"] += int(probe.get("attempts") or 1)
        status = probe.get("status")
        if status is None:
            counts["status_none"] += 1
        else:
            counts["status_" + str(status)] += 1
        for role in probe.get("roles") or []:
            counts["role_" + role] += 1
            if status is not None:
                counts["role_" + role + "_http"] += 1
            if status == 200:
                counts["role_" + role + "_200"] += 1
            if probe.get("media_type_match") is True and status == 200:
                counts["role_" + role + "_200_media"] += 1
        if probe.get("task_8192") == "fail":
            counts["task_8192_fail"] += 1
            over.append(
                {
                    "url": probe["url"],
                    "status": status,
                    "roles": probe.get("roles"),
                    "header_block_bytes": probe.get("header_block_bytes"),
                    "max_header_field_line_bytes": probe.get("max_header_field_line_bytes"),
                    "payment_required_line_bytes": probe.get("payment_required_line_bytes"),
                    "payment_required_value_bytes": probe.get("payment_required_value_bytes"),
                    "evidence": evidence,
                }
            )
        elif probe.get("task_8192") == "pass":
            counts["task_8192_pass"] += 1
        if probe.get("repo_6500_band_payment_line"):
            counts["repo_band_payment_" + probe["repo_6500_band_payment_line"]] += 1
        if probe.get("signature_agent_present") is True:
            counts["signature_agent_response"] += 1
            signature_agent.append({"url": probe["url"], "status": status, "roles": probe.get("roles")})
        elif probe.get("signature_agent_present") is False:
            counts["signature_agent_absent"] += 1
        if probe.get("signature_present") is True:
            counts["signature_response"] += 1
        if probe.get("expose_present") is True:
            counts["expose_present"] += 1
        elif probe.get("expose_present") is False:
            counts["expose_absent"] += 1
        if probe.get("expose_payment_required") is True:
            counts["expose_payment_required"] += 1
        if probe.get("expose_payment_response") is True:
            counts["expose_payment_response"] += 1
        if probe.get("expose_www_authenticate") is True:
            counts["expose_www_authenticate"] += 1
        if probe.get("expose_etag") is True:
            counts["expose_etag"] += 1
        if probe.get("expose_star") is True:
            counts["expose_star"] += 1
        if "server_card" in (probe.get("roles") or []) and status == 200:
            cards_200.append(brief(probe))
        if "ai_catalog" in (probe.get("roles") or []) and status == 200:
            catalogs_200.append(brief(probe))
        if "deprecated_server_card_json" in (probe.get("roles") or []) and status == 200:
            deprecated_200.append(brief(probe))
        if "legacy_well_known_server_card" in (probe.get("roles") or []) and status == 200:
            legacy_200.append(brief(probe))
    resource_status = Counter()
    protocol_status = Counter()
    insufficient_endpoints = 0
    for endpoint in endpoints:
        resource = next((item for item in endpoint["probes"] if item["role"] == "resource"), None)
        status = None if resource is None else resource.get("status")
        if status is None:
            insufficient_endpoints += 1
        resource_status[str(status)] += 1
        protocol_status[endpoint["protocol"] + ":" + str(status)] += 1
    counts["endpoints_resource_insufficient_evidence"] = insufficient_endpoints
    return {
        "counts": dict(counts),
        "resource_status": dict(resource_status),
        "protocol_resource_status": dict(protocol_status),
        "over_8192": over,
        "server_card_200": cards_200,
        "ai_catalog_200": catalogs_200,
        "deprecated_json_200": deprecated_200,
        "legacy_card_200": legacy_200,
        "signature_agent_responses": signature_agent,
    }


def brief(probe):
    summary = probe.get("json_summary") or {}
    return {
        "url": probe["url"],
        "status": probe.get("status"),
        "content_type": probe.get("content_type") or "",
        "media_type_match": probe.get("media_type_match"),
        "body_bytes": probe.get("body_bytes"),
        "body_sha256": probe.get("body_sha256"),
        "evidence": probe.get("evidence"),
        "name": summary.get("name"),
        "remotes_count": summary.get("remotes_count"),
        "entries_count": summary.get("entries_count"),
        "mcp_server_card_entries": summary.get("mcp_server_card_entries"),
        "spec_version": summary.get("spec_version"),
    }


def spec_notes_from_probes(spec_probes):
    notes = []
    for probe in spec_probes:
        notes.append(
            {
                "url": probe["url"],
                "evidence": probe["evidence"],
                "status": probe.get("status"),
                "body_bytes": probe.get("body_bytes"),
                "body_sha256": probe.get("body_sha256"),
                "body_sha256_scope": probe.get("body_sha256_scope"),
                "content_type": probe.get("content_type") or "",
                "needle_hits": probe.get("needle_hits"),
            }
        )
    return notes


def render_findings(dataset):
    counts = dataset["counts"]
    lines = []
    add = lines.append
    add("# SEP-2127, Web Bot Auth, and 8192-byte header probe")
    add("")
    add("Role: Live-Wire-SEP2127-Probe")
    add("Contact: " + CONTACT)
    add("Branch: research/dec10-live-wire-sep2127-wba-cors")
    add("Source files commit: " + str(dataset.get("source_files_commit") or ""))
    add("Window: " + str(dataset.get("started_at")) + " to " + str(dataset.get("finished_at")))
    add("Paid: false. POST requests: 0. Payment headers sent: 0. Signature-Agent request header sent: 0.")
    add(
        "GET probe rows: "
        + str(counts.get("get_requests_recorded", 0))
        + ". GET attempts including one retry on timeout, reset, or refusal: "
        + str(counts.get("wire_get_attempts", 0))
        + "."
    )
    add("X-Pilot-QA: 1. QA probes are demand: false. QA probes are revenue: false.")
    add("User-Agent: " + USER_AGENT)
    add("HTTP version sent: HTTP/1.1. Redirects followed: 0. HTTP/2 header size: not measured.")
    add("")
    add("## Evidence classes")
    add("")
    add("- LIVE: this run parsed an HTTP status line from that URL.")
    add("- FILE_ON_MAIN: the URL or the 8190-byte checker rule was read from this checkout.")
    add("- source_claim: a public spec URL was fetched and searched for path strings. Needle counts are properties of the fetched bytes.")
    add("- DEMAND: the task named the 8192-byte check and called /.well-known/mcp/server-card.json deprecated.")
    add("- PR-FILE: none.")
    add("- ADMIT-ONLY: none.")
    add("- insufficient-evidence: the row has no HTTP status, or a check was not run.")
    add("")
    add("## Selection")
    add("")
    selection = dataset["selection"]
    gap_text = dataset.get("run_gap") or "none"
    add(
        "Endpoints attempted: "
        + str(counts.get("endpoints", 0))
        + ". Target: "
        + str(dataset["endpoint_target"])
        + ". Run gap: "
        + gap_text
        + "."
    )
    add(
        "FILE_ON_MAIN concrete pools before the quota: "
        + json.dumps(selection.get("available_concrete"), ensure_ascii=True)
        + "."
    )
    add(
        "Quota filled: "
        + json.dumps(selection.get("filled"), ensure_ascii=True)
        + ". Requested quotas were mcp 45, x402 35, mpp 20, then extra concrete rows until 100."
    )
    excluded_n = selection.get("excluded_count")
    if excluded_n is None:
        excluded_n = len(selection.get("excluded") or [])
    add(
        "Non-concrete rows excluded and not probed: "
        + str(excluded_n)
        + ". A path containing a colon or brace was treated as a route template. The rows are in selection.json."
    )
    add(
        "Resource responses with an HTTP status are LIVE. Resource rows with no status: "
        + str(counts.get("endpoints_resource_insufficient_evidence", 0))
        + "."
    )
    add("Resource status histogram: " + json.dumps(dataset.get("resource_status"), ensure_ascii=True) + ".")
    add(
        "Protocol plus resource status: "
        + json.dumps(dataset.get("protocol_resource_status"), ensure_ascii=True)
        + "."
    )
    add("")
    add("## SEP-2127 paths")
    add("")
    add("Final card path used here, source_claim from the fetched discovery document when that needle is present: append /server-card to the MCP streamable HTTP path. Query strings are dropped and flagged. This suffix is probed for protocol mcp only.")
    add("Domain catalog path: /.well-known/ai-catalog.json on each selected origin.")
    add("DEMAND path: /.well-known/mcp/server-card.json on each selected origin. The label deprecated is DEMAND. The spec fetches in this run are the evidence for whether those bytes contain the path or the word deprecated.")
    add("Comparison path probed on every selected origin: /.well-known/mcp/server-card without a .json suffix.")
    add("JSON Schema validation: not_run. A 200 response is not a schema pass.")
    add("Well-known URLs are fetched once per origin. One origin probe is shared by every selected endpoint on that origin.")
    add("")
    add("| Role | URLs probed | HTTP status received | HTTP 200 | HTTP 200 and matching media type |")
    add("| --- | --- | --- | --- | --- |")
    for role in (
        "resource",
        "server_card",
        "ai_catalog",
        "deprecated_server_card_json",
        "legacy_well_known_server_card",
        "wba_directory",
        "spec_source",
    ):
        add(
            "| "
            + role
            + " | "
            + str(counts.get("role_" + role, 0))
            + " | "
            + str(counts.get("role_" + role + "_http", 0))
            + " | "
            + str(counts.get("role_" + role + "_200", 0))
            + " | "
            + str(counts.get("role_" + role + "_200_media", 0))
            + " |"
        )
    add("")
    add("HTTP 200 MCP /server-card rows: " + str(len(dataset.get("server_card_200") or [])) + ".")
    for row in dataset.get("server_card_200") or []:
        add(
            "- LIVE "
            + row["url"]
            + " status "
            + str(row["status"])
            + " media_type_match "
            + str(row["media_type_match"])
            + " body_bytes "
            + str(row["body_bytes"])
            + " body_sha256 "
            + str(row["body_sha256"])
        )
    add("")
    add("HTTP 200 /.well-known/ai-catalog.json rows: " + str(len(dataset.get("ai_catalog_200") or [])) + ".")
    for row in dataset.get("ai_catalog_200") or []:
        add(
            "- LIVE "
            + row["url"]
            + " media_type_match "
            + str(row["media_type_match"])
            + " entries "
            + str(row.get("entries_count"))
            + " mcp_server_card_entries "
            + str(row.get("mcp_server_card_entries"))
            + " body_sha256 "
            + str(row["body_sha256"])
        )
    add("")
    add("HTTP 200 deprecated .json card rows: " + str(len(dataset.get("deprecated_json_200") or [])) + ".")
    for row in dataset.get("deprecated_json_200") or []:
        add(
            "- LIVE "
            + row["url"]
            + " media_type_match "
            + str(row["media_type_match"])
            + " body_sha256 "
            + str(row["body_sha256"])
        )
    add("")
    add("HTTP 200 legacy unsuffixed card rows: " + str(len(dataset.get("legacy_card_200") or [])) + ".")
    for row in dataset.get("legacy_card_200") or []:
        add(
            "- LIVE "
            + row["url"]
            + " media_type_match "
            + str(row["media_type_match"])
            + " body_sha256 "
            + str(row["body_sha256"])
        )
    add("")
    add("## Web Bot Auth")
    add("")
    add("DEMAND check, executed as an observation. This client has no signing key, so it did not send Signature-Agent, Signature, or Signature-Input. An unsigned Signature-Agent value would be an unresolved claim.")
    add(
        "Response Signature-Agent present: "
        + str(counts.get("signature_agent_response", 0))
        + ". Response Signature-Agent absent on LIVE responses: "
        + str(counts.get("signature_agent_absent", 0))
        + ". Response Signature present: "
        + str(counts.get("signature_response", 0))
        + "."
    )
    for probe in dataset.get("probes") or []:
        if probe.get("signature_present") or probe.get("signature_input_present"):
            add(
                "- LIVE "
                + probe["url"]
                + " status "
                + str(probe.get("status"))
                + " signature_present "
                + str(probe.get("signature_present"))
                + " signature_input_present "
                + str(probe.get("signature_input_present"))
                + " signature_agent_present "
                + str(probe.get("signature_agent_present"))
            )
        if "wba_directory" in (probe.get("roles") or []) and probe.get("status") == 200 and probe.get("media_type_match") is True:
            summary = probe.get("json_summary") or {}
            add(
                "- LIVE directory "
                + probe["url"]
                + " media_type_match true keys_count "
                + str(summary.get("keys_count"))
                + " kty "
                + json.dumps(summary.get("kty_values"), ensure_ascii=True)
                + " private_jwk_field_present "
                + str(summary.get("private_jwk_field_present"))
                + " body_sha256 "
                + str(probe.get("body_sha256"))
            )
    for row in dataset.get("signature_agent_responses") or []:
        add("- LIVE " + row["url"] + " status " + str(row["status"]) + " roles " + ",".join(row["roles"]))
    add("Directory path probed: /.well-known/http-message-signatures-directory. Counts are in the role table under wba_directory.")
    add("JWK private field d, when a directory body parses, is flagged and not stored.")
    add("")
    add("## CORS expose")
    add("")
    add("Origin sent: " + ORIGIN + ". Access-Control-Expose-Headers is recorded exactly when the value is within 4000 characters. A star token is recorded and is not treated as naming PAYMENT-REQUIRED.")
    add(
        "Expose header present: "
        + str(counts.get("expose_present", 0))
        + ". Absent on LIVE responses: "
        + str(counts.get("expose_absent", 0))
        + ". Names payment-required: "
        + str(counts.get("expose_payment_required", 0))
        + ". Names payment-response: "
        + str(counts.get("expose_payment_response", 0))
        + ". Names www-authenticate: "
        + str(counts.get("expose_www_authenticate", 0))
        + ". Names etag: "
        + str(counts.get("expose_etag", 0))
        + ". Star token: "
        + str(counts.get("expose_star", 0))
        + "."
    )
    add("")
    add("## 8192-byte header compliance")
    add("")
    add("DEMAND rule applied by this script: a LIVE response fails when the header block, any header field line including CRLF, the PAYMENT-REQUIRED raw line including CRLF, or the PAYMENT-REQUIRED value is greater than 8192. Otherwise it passes. No status means task_8192 is null and evidence is insufficient-evidence.")
    add("The header block is the status line, the field lines, and the blank line that ends the headers. Field line bytes include that line's CRLF. The value is the bytes after the colon with one leading space removed. The longest PAYMENT-REQUIRED field is the one measured when several are present. That longest-line choice matches conformance-index/run_index.py (FILE_ON_MAIN).")
    add("FILE_ON_MAIN comparison, not the same threshold: conformance-index/run_index.py sets LINE_WARN_MAX to 8190 and LINE_PASS_MAX to 6500. FAIL is above 8190, WARN is 6501 through 8190, PASS is 6500 or below. Those bands are stored separately.")
    add(
        "task_8192 pass: "
        + str(counts.get("task_8192_pass", 0))
        + ". task_8192 fail: "
        + str(counts.get("task_8192_fail", 0))
        + "."
    )
    add(
        "PAYMENT-REQUIRED repo bands: "
        + "PASS "
        + str(counts.get("repo_band_payment_PASS", 0))
        + ", WARN "
        + str(counts.get("repo_band_payment_WARN", 0))
        + ", FAIL "
        + str(counts.get("repo_band_payment_FAIL", 0))
        + "."
    )
    if not dataset.get("over_8192"):
        add("LIVE responses over 8192: 0.")
    for row in dataset.get("over_8192") or []:
        add(
            "- LIVE "
            + row["url"]
            + " status "
            + str(row["status"])
            + " header_block_bytes "
            + str(row["header_block_bytes"])
            + " max_header_field_line_bytes "
            + str(row["max_header_field_line_bytes"])
            + " payment_required_line_bytes "
            + str(row["payment_required_line_bytes"])
            + " payment_required_value_bytes "
            + str(row["payment_required_value_bytes"])
        )
    add("")
    add("## Spec fetches")
    add("")
    add("Needle counts below are source_claim only as a reading of these bytes. They are LIVE observations of whether the fetched body contains the ASCII needle. They do not by themselves prove the English word deprecated in the SEP.")
    for note in dataset.get("spec_fetches") or []:
        add(
            "- "
            + str(note.get("evidence"))
            + " "
            + note["url"]
            + " status "
            + str(note.get("status"))
            + " body_bytes "
            + str(note.get("body_bytes"))
            + " body_sha256 "
            + str(note.get("body_sha256"))
            + " needles "
            + json.dumps(note.get("needle_hits"), ensure_ascii=True, sort_keys=True)
        )
    add("")
    add("## Gaps")
    add("")
    add("HTTP/2 and HTTP/3 header blocks were not measured. Evidence for those sizes: insufficient-evidence.")
    add("Signature verification was not performed. This run did not hold a Web Bot Auth key.")
    add("Server Card JSON Schema validation was not run.")
    prefix_n = 0
    for probe in dataset.get("probes") or []:
        if probe.get("body_sha256_scope") == "prefix":
            prefix_n += 1
    add(
        "Body SHA-256 covers bytes read, capped at 262144 bytes for ordinary responses and 4096 bytes for text/event-stream. Scope prefix means the hash is not the full representation. Prefix-scoped responses in this run: "
        + str(prefix_n)
        + "."
    )
    add("PAYMENT-REQUIRED and long WWW-Authenticate values are stored as byte length and SHA-256. Amounts, assets, and payees were not copied. value_stored is false for those fields.")
    add("Set-Cookie and session ids are stored as presence, byte length, and SHA-256 only.")
    if dataset.get("run_gap"):
        add("Run gap: " + dataset["run_gap"] + ".")
    else:
        add("Run gap: none for the 100-endpoint attempt. Individual rows with no status stay insufficient-evidence.")
    add("")
    add("## Files")
    add("")
    add("- dataset.json holds the endpoint index, counts, and every probe summary.")
    add("- probes.jsonl is one probe per line.")
    add("- rollup.csv is the same probe table for graph import.")
    add("- selection.json is the FILE_ON_MAIN URL list and the excluded templates.")
    add("")
    text = force_ascii("\n".join(lines) + "\n")
    if not text.isascii():
        raise ProbeError("findings_not_ascii")
    return text


def write_csv(path, probes):
    columns = [
        "probe_id",
        "url",
        "roles",
        "endpoint_ids",
        "evidence",
        "status",
        "error",
        "header_block_bytes",
        "max_header_field_line_bytes",
        "status_line_bytes",
        "task_8192",
        "over_8192_header_block",
        "over_8192_header_field_line",
        "payment_required_line_bytes",
        "payment_required_value_bytes",
        "payment_required_line_sha256",
        "payment_required_value_sha256",
        "repo_6500_band_payment_line",
        "over_8190_header_block",
        "expose_present",
        "expose_payment_required",
        "expose_www_authenticate",
        "expose_star",
        "expose_etag",
        "signature_agent_present",
        "signature_present",
        "www_authenticate_schemes",
        "content_type",
        "media_type_match",
        "body_bytes",
        "body_sha256",
        "body_sha256_scope",
        "body_truncated",
        "attempts",
        "elapsed_ms",
    ]
    with path.open("w", encoding="ascii", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for probe in probes:
            row = {}
            for column in columns:
                value = probe.get(column)
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, ensure_ascii=True, sort_keys=True)
                row[column] = ascii_escape(value)
            writer.writerow(row)


def assert_ascii_files(paths):
    bad = []
    for path in paths:
        data = path.read_bytes()
        if any(byte > 127 for byte in data):
            bad.append(path.name)
    if bad:
        raise ProbeError("non_ascii_output", ",".join(bad))


def selection_document(selected, excluded, filled, available, source_commit):
    return {
        "evidence": "FILE_ON_MAIN",
        "source_files_commit": source_commit,
        "endpoint_target": TARGET_COUNT,
        "endpoint_count": len(selected),
        "requested_quotas": {"mcp": 45, "x402": 35, "mpp": 20},
        "filled": filled,
        "available_concrete": available,
        "excluded_count": len(excluded),
        "excluded": excluded,
        "endpoints": selected,
        "rules": {
            "https_only": True,
            "skip_template_paths": True,
            "skip_credential_query": True,
            "skip_non_global_literals": True,
            "paid": False,
            "post": False,
        },
    }


def build_dataset(meta, selected, selection, probes):
    by_url = index_results(probes)
    endpoints = [endpoint_view(endpoint, by_url) for endpoint in selected]
    spec = [probe for probe in probes if "spec_source" in (probe.get("roles") or [])]
    rolled = count_dataset(endpoints, probes)
    run_gap = None if len(endpoints) >= TARGET_COUNT else "insufficient-evidence"
    dataset = {
        "role": "Live-Wire-SEP2127-Probe",
        "contact": CONTACT,
        "repo": "epistemedeus/x402-data-gateway-skills",
        "branch": "research/dec10-live-wire-sep2127-wba-cors",
        "source_files_commit": meta["source_files_commit"],
        "started_at": meta["started_at"],
        "finished_at": now_utc(),
        "paid": False,
        "post_requests": 0,
        "payment_headers_sent": False,
        "signature_agent_request_sent": False,
        "qa_header": QA_HEADER,
        "qa_probes_are_demand": False,
        "qa_probes_are_revenue": False,
        "user_agent": USER_AGENT,
        "origin_header": ORIGIN,
        "http_version_sent": "HTTP/1.1",
        "redirects_followed": 0,
        "http2_measured": False,
        "http2_evidence": "insufficient-evidence",
        "json_schema_validation": "not_run",
        "header_limit_bytes_demand": TASK_LIMIT,
        "header_limit_evidence": "DEMAND",
        "repo_line_warn_max_bytes": REPO_FAIL,
        "repo_line_pass_max_bytes": REPO_WARN,
        "repo_limit_evidence": "FILE_ON_MAIN",
        "repo_limit_file": "conformance-index/run_index.py",
        "endpoint_target": TARGET_COUNT,
        "endpoint_count": len(endpoints),
        "run_gap": run_gap,
        "request_headers": {
            "User-Agent": USER_AGENT,
            "X-Pilot-QA": "1",
            "Accept-Encoding": "identity",
            "Origin": ORIGIN,
            "Connection": "close",
        },
        "accept_by_role": {
            "resource": ACCEPT_RESOURCE,
            "server_card": ACCEPT_CARD,
            "ai_catalog": ACCEPT_CATALOG,
            "deprecated_server_card_json": ACCEPT_CARD,
            "legacy_well_known_server_card": ACCEPT_CARD,
            "wba_directory": ACCEPT_WBA,
            "spec_source": ACCEPT_SPEC,
        },
        "path_rules": {
            "server_card": "Append /server-card to an mcp URL path. Drop the query. Do not append for x402 or mpp resource URLs.",
            "server_card_evidence": "source_claim",
            "ai_catalog": AI_CATALOG_PATH,
            "ai_catalog_evidence": "source_claim",
            "deprecated_json": DEPRECATED_JSON_PATH,
            "deprecated_json_evidence": "DEMAND",
            "legacy_card": LEGACY_CARD_PATH,
            "legacy_card_evidence": "source_claim",
            "wba_directory": WBA_DIRECTORY_PATH,
            "wba_directory_evidence": "source_claim",
        },
        "selection": {
            "filled": selection["filled"],
            "available_concrete": selection["available_concrete"],
            "excluded_count": len(selection["excluded"]),
        },
        "counts": rolled["counts"],
        "resource_status": rolled["resource_status"],
        "protocol_resource_status": rolled["protocol_resource_status"],
        "over_8192": rolled["over_8192"],
        "server_card_200": rolled["server_card_200"],
        "ai_catalog_200": rolled["ai_catalog_200"],
        "deprecated_json_200": rolled["deprecated_json_200"],
        "legacy_card_200": rolled["legacy_card_200"],
        "signature_agent_responses": rolled["signature_agent_responses"],
        "spec_fetches": spec_notes_from_probes(spec),
        "endpoints": endpoints,
        "probes": probes,
    }
    return dataset


def write_outputs(out_dir, dataset, selection_doc):
    out_dir.mkdir(parents=True, exist_ok=True)
    selection_path = out_dir / "selection.json"
    dataset_path = out_dir / "dataset.json"
    jsonl_path = out_dir / "probes.jsonl"
    csv_path = out_dir / "rollup.csv"
    findings_path = out_dir / "FINDINGS.md"
    manifest_path = out_dir / "MANIFEST.json"
    selection_path.write_text(json.dumps(selection_doc, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="ascii")
    dataset_path.write_text(json.dumps(dataset, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="ascii")
    with jsonl_path.open("w", encoding="ascii") as handle:
        for probe in dataset["probes"]:
            handle.write(json.dumps(probe, ensure_ascii=True, sort_keys=True) + "\n")
    write_csv(csv_path, dataset["probes"])
    findings_path.write_text(render_findings(dataset), encoding="ascii")
    files = [selection_path, dataset_path, jsonl_path, csv_path, findings_path]
    manifest = {
        "files": {
            path.name: {"bytes": path.stat().st_size, "sha256": sha256_bytes(path.read_bytes())}
            for path in files
        }
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="ascii")
    assert_ascii_files(files + [manifest_path])
    return manifest


def main():
    parser = argparse.ArgumentParser(description="Unpaid SEP-2127 / Web Bot Auth / header-size probe")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--out-dir", default=str(HERE))
    args = parser.parse_args()
    if args.workers < 1 or args.workers > 32:
        raise SystemExit("workers must be from 1 to 32")
    started = now_utc()
    source_commit = repo_sha(REPO)
    pools = load_targets(REPO)
    pools["mpp"] = load_mpp_index(REPO)
    selected, excluded, filled, available = select_endpoints(pools)
    if args.limit:
        selected = selected[: args.limit]
    selection_doc = selection_document(selected, excluded, filled, available, source_commit)
    out_dir = Path(args.out_dir)
    if args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "selection.json"
        path.write_text(json.dumps(selection_doc, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="ascii")
        assert_ascii_files([path])
        print(json.dumps({"selected": len(selected), "excluded": len(excluded), "filled": filled, "available": available}, sort_keys=True))
        return 0
    socket.setdefaulttimeout(8)
    jobs = build_jobs(selected)
    print("jobs " + str(len(jobs)) + " endpoints " + str(len(selected)), flush=True)
    probes = run_jobs(jobs, args.workers)
    dataset = build_dataset(
        {"source_files_commit": source_commit, "started_at": started},
        selected,
        {"filled": filled, "available_concrete": available, "excluded": excluded},
        probes,
    )
    if args.limit and args.limit < TARGET_COUNT:
        dataset["run_gap"] = "insufficient-evidence"
        dataset["limit_argument"] = args.limit
    write_outputs(out_dir, dataset, selection_doc)
    print(
        json.dumps(
            {
                "endpoints": dataset["endpoint_count"],
                "probes": len(probes),
                "live": dataset["counts"].get("probes_LIVE", 0),
                "insufficient": dataset["counts"].get("probes_insufficient-evidence", 0),
                "task_8192_fail": dataset["counts"].get("task_8192_fail", 0),
                "run_gap": dataset["run_gap"],
            },
            sort_keys=True,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
