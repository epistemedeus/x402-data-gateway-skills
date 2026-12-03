#!/usr/bin/env python3
"""Cold-agent 6-persona live funnel benchmark.

Stdlib only. Read-only GET, HEAD, and OPTIONS. Every request sends
X-Pilot-QA: 1 and the Pilot benchmark user agent. The harness never
sends a payment, a POST, or a request body.

Contact: contact@neomorphic.io
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import math
import re
import socket
import ssl
import sys
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Callable

USER_AGENT = "Pilot-ColdAgentBench/1.0 (contact@neomorphic.io)"
QA_HEADER = "X-Pilot-QA"
QA_VALUE = "1"
CONTACT = "contact@neomorphic.io"
LINE_WARN = 6500
LINE_LIMIT = 8190
MAX_BODY = 8_000_000
MAX_REDIRECTS = 5
KNOWLEDGE_PAGE_CAP = 20
BULK_BYTES = 100_000
ALLOWED_METHODS = ("GET", "HEAD", "OPTIONS")
BASELINE_LABEL = "2026-12-02"

PAYMENT_NAME = "PAYMENT-REQUIRED"
EXPOSE_REQUIRED = ("PAYMENT-REQUIRED", "PAYMENT-RESPONSE")
ALLOW_REQUIRED = "PAYMENT-SIGNATURE"

URL = {
    "doctor": "https://neomorphic.io/lab/doctor/",
    "shim": "https://neomorphic.io/lab/shims/x402-doctor.py",
    "units": "https://neomorphic.io/commons/units.json",
    "knowledge": "https://api.neomorphic.io/api/v1/knowledge",
    "escalation": "https://samedaydesk.com/start.md",
    "lab": "https://neomorphic.io/lab/",
    "ucp": "https://neomorphic.io/lab/ucp-discovery/",
    "webmcp": "https://neomorphic.io/lab/webmcp-tools/",
    "hooks": "https://neomorphic.io/lab/agent-hook-packs/",
    "spend": "https://neomorphic.io/lab/402-spend-signal/",
    "github_readme": "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/README.md",
    "github_action": "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/actions/mcp-wire-check/README.md",
    "github_skill": "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/skills/mcp-wire-check/SKILL.md",
    "github_auth": "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/templates/agent-storefront/AUTH.md",
    "github_billing": "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/templates/agent-storefront/BILLING.md",
    "x402": "https://agents.samedaydesk.com/.well-known/x402",
    "ein_card": "https://ein.llc/.well-known/agent-card.json",
    "desk_card": "https://samedaydesk.com/.well-known/agent-card.json",
    "ein_legacy_card": "https://ein.llc/.well-known/agent.json",
    "desk_legacy_card": "https://samedaydesk.com/.well-known/agent.json",
    "ein_skill": "https://ein.llc/skill.md",
    "ein_start": "https://ein.llc/start.md",
    "ein_llms": "https://ein.llc/llms.txt",
    "ein_catalog": "https://ein.llc/api/v1/service-catalog",
}

PUBLIC_HOSTS = {urllib.parse.urlsplit(value).hostname for value in URL.values()} | {"raw.githubusercontent.com"}
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}
REPORT_URL_RE = re.compile(r"https?://[^\s<>\"']+")
PAYMENT_ADDRESS_RE = re.compile(r"(?:0x[0-9a-fA-F]{40}|[1-9A-HJ-NP-Za-km-z]{32,44})")


def public_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
        if parts.hostname not in PUBLIC_HOSTS and parts.hostname not in {"127.0.0.1", "::1"}:
            return "[outside benchmark URL]"
        host = parts.hostname
        netloc = f"[{host}]" if ":" in host else host
        if parts.port:
            netloc += f":{parts.port}"
        return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, "", ""))
    except ValueError:
        return "[invalid URL]"


def report_safe(value):
    if isinstance(value, str):
        return REPORT_URL_RE.sub(lambda match: public_url(match.group()), value)
    if isinstance(value, list):
        return [report_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: report_safe(item) for key, item in value.items()}
    return value


REMEDIATION_URLS = (
    "https://neomorphic.io/commons/units.json",
    "https://neomorphic.io/lab/doctor/",
    "https://samedaydesk.com/start.md",
)

# Points added for one occurrence, then a cap for that code inside one persona.
WEIGHTS = {
    "transport_error": (22, 44),
    "http_404": (12, 36),
    "http_405": (8, 24),
    "http_4xx": (10, 30),
    "http_5xx": (16, 32),
    "sha_mismatch": (20, 20),
    "sha_unpublished": (10, 10),
    "shim_link_missing": (8, 8),
    "expected_402_missing": (18, 18),
    "payment_required_absent": (16, 16),
    "payment_required_undecodable": (16, 16),
    "header_overflow": (16, 32),
    "header_warn": (6, 12),
    "cors_expose_missing": (10, 20),
    "preflight_allow_missing": (8, 8),
    "options_not_2xx": (4, 8),
    "head_status_drift": (4, 4),
    "knowledge_fallback": (12, 12),
    "knowledge_primary_404": (12, 12),
    "pagination_broken": (12, 12),
    "pagination_field_mismatch": (8, 8),
    "discovery_miss": (12, 12),
    "card_not_live": (14, 28),
    "escalation_not_linked": (8, 8),
    "rules_not_on_landing": (6, 6),
    "audit_not_named_in_start": (6, 6),
    "example_url_absent": (16, 16),
    "placeholder_template": (8, 8),
    "post_route_get_404": (10, 20),
    "post_route_get_405": (6, 12),
    "pricing_unclear": (8, 8),
    "flow_unclear": (8, 8),
    "no_machine_next_action": (8, 8),
    "llms_missing_h1": (4, 4),
    "catalog_unreadable": (10, 10),
    "catalog_shape": (8, 8),
    "first_value_missed": (12, 12),
    "large_fetch": (4, 8),
    "body_truncated": (10, 10),
    "sha_sources_disagree": (8, 8),
}

FIX_RANK = {
    "header_overflow": 96,
    "expected_402_missing": 94,
    "payment_required_undecodable": 93,
    "payment_required_absent": 92,
    "cors_expose_missing": 90,
    "http_404": 88,
    "knowledge_primary_404": 84,
    "card_not_live": 83,
    "discovery_miss": 82,
    "sha_mismatch": 98,
    "first_value_missed": 80,
    "example_url_absent": 79,
    "header_warn": 77,
    "post_route_get_404": 72,
    "pricing_unclear": 71,
    "catalog_unreadable": 70,
    "post_route_get_405": 66,
    "pagination_broken": 64,
    "escalation_not_linked": 62,
    "audit_not_named_in_start": 60,
    "pagination_field_mismatch": 58,
    "placeholder_template": 57,
    "flow_unclear": 55,
    "no_machine_next_action": 54,
    "large_fetch": 50,
    "rules_not_on_landing": 46,
    "knowledge_fallback": 44,
    "preflight_allow_missing": 42,
    "shim_link_missing": 40,
    "sha_unpublished": 38,
    "sha_sources_disagree": 36,
    "http_405": 34,
    "http_5xx": 33,
    "http_4xx": 32,
    "options_not_2xx": 28,
    "head_status_drift": 26,
    "llms_missing_h1": 24,
    "catalog_shape": 22,
    "transport_error": 20,
    "body_truncated": 18,
}

URL_RE = re.compile(r"https://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+")
SHA_RE = re.compile(r"SHA-256\s*:?\s*(?:`|<code>)?\s*([a-fA-F0-9]{64})", re.I)
BANNED_MAILBOX = "abuse" + "@"
USD_RE = re.compile(r"\b\d[\d,]*(?:\.\d+)?\s*USD\b")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
LABEL_RE = re.compile(
    r"(?i)(?:API endpoint|MCP manifest|Status badge(?: \((?:SVG|JSON)\))?)\s*:\s*(https://[^\s)]+)"
)
HREF_RE = re.compile(r'href="([^"]+)"')
ASSIGN_RE = re.compile(
    r'^(KNOWLEDGE_URL|KNOWLEDGE_TWIN_URL)\s*=\s*"(https://[^"]+)"',
    re.M,
)


class MethodNotAllowed(Exception):
    """Raised when a caller asks for a method other than GET, HEAD, or OPTIONS."""


def scrub(text: str, limit: int | None = None) -> str:
    """Make fetched prose safe to commit: ASCII punctuation, no mailbox copy."""
    cleaned = (
        str(text)
        .replace("\u2014", " - ")
        .replace("\u2013", "-")
        .replace("\u00a0", " ")
        .replace("\u200b", "")
    )
    cleaned = EMAIL_RE.sub("[contact omitted]", cleaned)
    cleaned = cleaned.replace(BANNED_MAILBOX, "abuse ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if limit is not None and len(cleaned) > limit:
        cleaned = cleaned[: limit - 3].rstrip() + "..."
    return cleaned


def assert_public_copy(text: str) -> None:
    if "\u2014" in text or "\u2013" in text:
        raise RuntimeError("output contains an em dash or an en dash")
    lowered = text.lower()
    if BANNED_MAILBOX in lowered:
        raise RuntimeError("output contains a forbidden mailbox")
    emails = {item.lower() for item in EMAIL_RE.findall(text)}
    extra = emails - {CONTACT}
    if extra:
        raise RuntimeError("output contains an unexpected mailbox")


def token_estimate(body_bytes: int) -> int:
    """Rough token count used only as a size signal: ceil(body bytes / 4)."""
    if body_bytes <= 0:
        return 0
    return (body_bytes + 3) // 4


def payment_line_bytes(value: str) -> int:
    """Canonical line: 'PAYMENT-REQUIRED: ' + value + CRLF."""
    return len(PAYMENT_NAME) + 2 + len(value) + 2


def split_header_list(value: str | None) -> list[str]:
    if not value:
        return []
    out = []
    for part in str(value).split(","):
        item = part.strip().strip('"').strip()
        if item:
            out.append(item)
    return out


def missing_expose(value: str | None) -> list[str]:
    names = {item.lower() for item in split_header_list(value)}
    if "*" in names:
        return list(EXPOSE_REQUIRED)
    return [name for name in EXPOSE_REQUIRED if name.lower() not in names]


def allows_payment_signature(value: str | None) -> bool:
    return any(item.lower() == ALLOW_REQUIRED.lower() for item in split_header_list(value))


def decode_payment_required(value: str) -> dict:
    text = str(value).strip().lstrip("\ufeff")
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        text = text[1:-1]
    if not text:
        raise ValueError("PAYMENT-REQUIRED is empty")
    if text.startswith("{"):
        parsed = json.loads(text)
    else:
        padded = text.replace("-", "+").replace("_", "/")
        padded += "=" * ((4 - len(padded) % 4) % 4)
        decoded = base64.b64decode(padded, validate=True)
        parsed = json.loads(decoded.decode("utf-8").lstrip("\ufeff").strip())
    if not isinstance(parsed, dict):
        raise ValueError("PAYMENT-REQUIRED did not decode to an object")
    return parsed


def link_next(value: str | None) -> str | None:
    if not value:
        return None
    for part in re.split(r",(?=\s*<)", value):
        match = re.search(r"<([^>]+)>", part)
        if match and re.search(r";\s*rel=\"?[^\";]*\bnext\b", part, re.I):
            return match.group(1).strip()
    return None


def published_sha256(text: str) -> str | None:
    match = SHA_RE.search(text)
    if not match:
        return None
    return match.group(1).lower()


def header_pairs(message) -> list[tuple[str, str]]:
    pairs = []
    raw = message.raw_items() if hasattr(message, "raw_items") else message.items()
    for name, value in raw:
        if name is None:
            if pairs:
                previous, earlier = pairs[-1]
                pairs[-1] = (previous, f"{earlier} {value}")
            continue
        pairs.append((str(name), "" if value is None else str(value)))
    return pairs


def header_block_bytes(status_line: str, pairs: list[tuple[str, str]]) -> tuple[int, int]:
    total = len(status_line)
    longest = 0
    for name, value in pairs:
        line = len(name) + len(value) + 4
        total += line
        if line > longest:
            longest = line
    total += len(b"\r\n")
    return total, longest


def header_get(pairs: list[tuple[str, str]], name: str) -> str | None:
    found = [value for key, value in pairs if key.lower() == name.lower()]
    if not found:
        return None
    if name.lower() == "payment-required":
        return max(found, key=len)
    return ", ".join(found)


def loads_json(body: bytes):
    try:
        return json.loads(body.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return None


def unit_records(payload) -> list:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        return [item for item in payload["data"] if isinstance(item, dict)]
    return []


def matching_units(records: list) -> list[dict]:
    """Match insight text only. A unit id that merely contains 8190 is not a hit."""
    hits = []
    for record in records:
        insight = record.get("insight")
        if not isinstance(insight, dict):
            continue
        text = "\n".join(str(insight.get(key) or "") for key in ("summary", "detail", "action"))
        reasons = []
        if "8190" in text or "8,190" in text:
            reasons.append("8190")
        if "access-control-expose-headers" in text.lower():
            reasons.append("expose-headers")
        if not reasons:
            continue
        unit_id = record.get("id")
        if not isinstance(unit_id, str) or not unit_id:
            continue
        hits.append({
            "id": unit_id,
            "reasons": reasons,
            "summary": scrub(str(insight.get("summary") or ""), 180),
        })
    return hits


def usd_literals(text: str) -> list[str]:
    found = []
    for item in USD_RE.findall(text):
        if item not in found:
            found.append(item)
    return found[:8]


def json_usd_prices(payload, limit: int = 6) -> list[dict]:
    found = []

    def walk(node, path):
        if len(found) >= limit:
            return
        if isinstance(node, dict):
            if "amount" in node and "currency" in node and str(node.get("currency")).upper() == "USD":
                amount = node.get("amount")
                if isinstance(amount, (int, float)) and not isinstance(amount, bool):
                    found.append({"path": path or "price", "amount": amount, "currency": "USD"})
            for key, value in node.items():
                if key == "referenceData":
                    continue
                walk(value, f"{path}.{key}" if path else str(key))
        elif isinstance(node, list):
            for index, value in enumerate(node[:40]):
                walk(value, f"{path}[{index}]")

    walk(payload, "")
    return found


def state_count(payload) -> int | None:
    if not isinstance(payload, dict):
        return None
    ref = payload.get("referenceData")
    if not isinstance(ref, dict):
        return None
    comparison = ref.get("state-comparison")
    if not isinstance(comparison, dict):
        return None
    states = comparison.get("states")
    if isinstance(states, list):
        return len(states)
    return None


def score_defects(defects: list[dict]) -> tuple[int, int]:
    used: dict[str, int] = {}
    for defect in defects:
        points, cap = WEIGHTS[defect["code"]]
        already = used.get(defect["code"], 0)
        added = max(0, min(points, cap - already))
        used[defect["code"]] = already + added
        defect["points"] = added
    uncapped = sum(item["points"] for item in defects)
    return min(100, uncapped), uncapped


def defect(code: str, url: str, step: str, detail: str) -> dict:
    return {
        "code": code,
        "url": url,
        "step": step,
        "detail": scrub(detail, 400),
        "points": 0,
    }


@dataclass
class Hop:
    step: str
    method: str
    url: str
    status: int | None
    reason: str
    content_type: str | None
    body: bytes
    body_bytes: int
    header_block_bytes: int
    longest_header_line: int
    elapsed_ms: int
    error: str | None = None
    truncated: bool = False
    redirect_to: str | None = None
    pairs: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)

    def text(self) -> str:
        return self.body.decode("utf-8", "replace")

    def header(self, name: str) -> str | None:
        return header_get(self.pairs, name)

    def to_public(self) -> dict:
        item = {
            "step": self.step,
            "method": self.method,
            "url": self.url,
            "status": self.status,
            "reason": HTTPStatus(self.status).phrase if self.status in HTTPStatus._value2member_map_ else "",
            "content_type": self.content_type.split(";", 1)[0] if self.content_type else None,
            "body_bytes": self.body_bytes,
            "header_block_bytes": self.header_block_bytes,
            "longest_header_line": self.longest_header_line,
            "elapsed_ms": self.elapsed_ms,
            "truncated": self.truncated,
            "sha256": hashlib.sha256(self.body).hexdigest() if self.body else None,
        }
        if self.error:
            item["error"] = scrub(self.error, 240)
        if self.redirect_to:
            item["redirect_to"] = self.redirect_to
        expose = self.header("access-control-expose-headers")
        if expose is not None:
            item["access_control_expose_headers"] = ", ".join(
                name for name in (*EXPOSE_REQUIRED, "*")
                if name.lower() in {part.lower() for part in split_header_list(expose)}
            )
        if self.extra:
            item["measurement"] = self.extra
        return item


class Client:
    """Read-only HTTP client. Public https URLs can be redirected at a mock origin."""

    def __init__(self, mock_origin: str | None = None, timeout: float = 40.0):
        self.mock_origin = mock_origin.rstrip("/") if mock_origin else None
        if self.mock_origin:
            mock = urllib.parse.urlsplit(self.mock_origin)
            if (mock.scheme != "http" or mock.hostname not in {"127.0.0.1", "::1"} or not mock.port
                    or mock.username is not None or mock.path or mock.query or mock.fragment):
                raise ValueError("Mock origin must be a bare HTTP loopback origin with a port.")
        if not math.isfinite(timeout) or not 0 < timeout <= 120:
            raise ValueError("Timeout must be positive and at most 120 seconds.")
        self.timeout = timeout
        self.methods_used: list[str] = []
        self._ssl = ssl.create_default_context()

    def fetch(self, method: str, url: str, step: str) -> list[Hop]:
        method = method.upper()
        if method not in ALLOWED_METHODS:
            raise MethodNotAllowed(method)
        hops: list[Hop] = []
        current = url
        seen: set[str] = set()
        for index in range(MAX_REDIRECTS + 1):
            if not self._allowed(current):
                hops.append(self._failed(method, current, step, "URL is outside the credential-free benchmark origins"))
                break
            if current in seen:
                hops.append(self._failed(method, current, step, "redirect loop"))
                break
            seen.add(current)
            hop = self._once(method, current, step if index == 0 else step + " redirect")
            hops.append(hop)
            if hop.status not in (301, 302, 303, 307, 308):
                break
            location = hop.header("location")
            if not location:
                break
            try:
                nxt = urllib.parse.urljoin(current, location.strip())
            except ValueError:
                hops.append(self._failed(method, current, step + " redirect", "invalid redirect URL"))
                break
            if not self._allowed(nxt):
                hops.append(self._failed(method, nxt, step + " redirect", "redirect outside the credential-free benchmark origins"))
                break
            hop.redirect_to = nxt
            current = nxt
            if index == MAX_REDIRECTS:
                hops.append(self._failed(method, current, step + " redirect", "redirect cap"))
        return hops

    def _allowed(self, url: str) -> bool:
        try:
            parts = urllib.parse.urlsplit(url)
            if parts.username is not None or parts.fragment or any(
                key.lower() in CREDENTIAL_QUERY_KEYS
                for key, _ in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
            ):
                return False
            if parts.scheme == "https" and parts.hostname in PUBLIC_HOSTS and parts.port in (None, 443):
                return True
            return bool(self.mock_origin and f"{parts.scheme}://{parts.netloc}" == self.mock_origin)
        except ValueError:
            return False

    def _failed(self, method: str, url: str, step: str, message: str) -> Hop:
        self.methods_used.append(method)
        return Hop(
            step=step,
            method=method,
            url=url,
            status=None,
            reason="",
            content_type=None,
            body=b"",
            body_bytes=0,
            header_block_bytes=0,
            longest_header_line=0,
            elapsed_ms=0,
            error=message,
        )

    def _wire(self, url: str) -> str:
        if not self.mock_origin:
            return url
        public = urllib.parse.urlsplit(url)
        mock = urllib.parse.urlsplit(self.mock_origin)
        if public.scheme == mock.scheme and public.netloc == mock.netloc:
            return url
        path = "/" + public.netloc + (public.path or "/")
        return urllib.parse.urlunsplit((mock.scheme, mock.netloc, path, public.query, ""))

    def _once(self, method: str, url: str, step: str) -> Hop:
        self.methods_used.append(method)
        started = time.perf_counter()
        wire = self._wire(url)
        parsed = urllib.parse.urlsplit(wire)
        connection = None
        try:
            if parsed.scheme == "https":
                connection = http.client.HTTPSConnection(
                    parsed.hostname,
                    parsed.port or 443,
                    timeout=self.timeout,
                    context=self._ssl,
                )
            elif parsed.scheme == "http":
                connection = http.client.HTTPConnection(
                    parsed.hostname,
                    parsed.port or 80,
                    timeout=self.timeout,
                )
            else:
                raise ValueError("unsupported URL scheme")
            target = parsed.path or "/"
            if parsed.query:
                target += "?" + parsed.query
            connection.request(
                method,
                target,
                headers={
                    "User-Agent": USER_AGENT,
                    QA_HEADER: QA_VALUE,
                    "Accept": "*/*",
                    "Connection": "close",
                },
            )
            response = connection.getresponse()
            pairs = header_pairs(response.headers)
            version = response.version or 11
            major, minor = divmod(version, 10)
            reason = response.reason or ""
            status_line = f"HTTP/{major}.{minor} {response.status} {reason}\r\n"
            block, longest = header_block_bytes(status_line, pairs)
            truncated = False
            if method == "HEAD":
                body = b""
            else:
                body = response.read(MAX_BODY + 1)
                if len(body) > MAX_BODY:
                    truncated = True
                    body = b""
            elapsed = int((time.perf_counter() - started) * 1000)
            return Hop(
                step=step,
                method=method,
                url=url,
                status=response.status,
                reason=reason,
                content_type=header_get(pairs, "content-type"),
                body=body,
                body_bytes=MAX_BODY if truncated else len(body),
                header_block_bytes=block,
                longest_header_line=longest,
                elapsed_ms=elapsed,
                truncated=truncated,
                pairs=pairs,
            )
        except (http.client.HTTPException, socket.timeout, TimeoutError, OSError, ValueError) as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            return Hop(
                step=step,
                method=method,
                url=url,
                status=None,
                reason="",
                content_type=None,
                body=b"",
                body_bytes=0,
                header_block_bytes=0,
                longest_header_line=0,
                elapsed_ms=elapsed,
                error=f"{type(exc).__name__}: {exc}",
            )
        finally:
            if connection is not None:
                connection.close()


def final_hop(hops: list[Hop]) -> Hop:
    for hop in reversed(hops):
        if hop.error != "redirect cap" and hop.status is not None:
            return hop
    return hops[-1]


def classify_status(hop: Hop, kind: str = "generic") -> dict | None:
    if hop.error and hop.status is None:
        return defect("transport_error", hop.url, hop.step, hop.error)
    if hop.truncated:
        return defect("body_truncated", hop.url, hop.step, "response body hit the 8000000 byte read cap")
    status = hop.status
    if status is None:
        return defect("transport_error", hop.url, hop.step, hop.error or "no status")
    if kind == "knowledge" and status == 404:
        return None
    if kind == "post_probe":
        if status == 404:
            return defect(
                "post_route_get_404",
                hop.url,
                hop.step,
                f"GET returned {status} {hop.content_type or 'no content type'}. The source line tells the agent to POST this URL.",
            )
        if status == 405:
            allow = hop.header("allow") or "(absent)"
            return defect(
                "post_route_get_405",
                hop.url,
                hop.step,
                f"GET returned 405. Allow is {allow}. A read-only agent cannot list the action from this URL.",
            )
        return None
    if kind == "challenge":
        return None
    if 300 <= status < 400:
        return None
    if status == 404:
        return defect("http_404", hop.url, hop.step, f"GET returned 404 {hop.content_type or ''}".strip())
    if status == 405:
        allow = hop.header("allow") or "(absent)"
        return defect("http_405", hop.url, hop.step, f"returned 405. Allow is {allow}.")
    if status >= 500:
        return defect("http_5xx", hop.url, hop.step, f"returned {status}")
    if status >= 400 and status != 402:
        return defect("http_4xx", hop.url, hop.step, f"returned {status}")
    return None


def measure_challenge(hop: Hop) -> dict:
    value = hop.header("payment-required")
    expose = hop.header("access-control-expose-headers")
    measurement = {
        "status": hop.status,
        "payment_required_present": bool(value),
        "observed_name": None,
        "value_bytes": 0,
        "line_bytes": 0,
        "header_block_bytes": hop.header_block_bytes,
        "longest_header_line": hop.longest_header_line,
        "band": "ok",
        "decoded": False,
        "expose": ", ".join(
            name for name in (*EXPOSE_REQUIRED, "*")
            if name.lower() in {part.lower() for part in split_header_list(expose)}
        ) if expose is not None else None,
        "expose_missing": [],
        "amount": None,
        "asset": None,
        "pay_to": None,
        "network": None,
        "resource_url": None,
        "tag_count": None,
        "www_authenticate_bytes": 0,
    }
    auth = hop.header("www-authenticate")
    if auth:
        measurement["www_authenticate_bytes"] = len(auth)
    if value:
        observed = next((name for name, _ in hop.pairs if name.lower() == "payment-required"), PAYMENT_NAME)
        measurement["observed_name"] = observed
        measurement["value_bytes"] = len(value)
        measurement["line_bytes"] = payment_line_bytes(value)
        try:
            parsed = decode_payment_required(value)
            measurement["decoded"] = True
            accepts = parsed.get("accepts")
            if isinstance(accepts, list) and accepts and isinstance(accepts[0], dict):
                first = accepts[0]
                for key, dest in (
                    ("amount", "amount"),
                    ("asset", "asset"),
                    ("payTo", "pay_to"),
                    ("network", "network"),
                ):
                    value = first.get(key)
                    if key == "amount" and isinstance(value, (int, str)) and re.fullmatch(r"[0-9]{1,50}", str(value)):
                        measurement[dest] = value
                    elif isinstance(value, str) and (
                        (key in ("asset", "payTo") and PAYMENT_ADDRESS_RE.fullmatch(value))
                        or (key == "network" and re.fullmatch(r"[a-z0-9-]{3,8}:[a-zA-Z0-9_-]{1,32}", value))
                    ):
                        measurement[dest] = value
            resource = parsed.get("resource")
            if isinstance(resource, dict):
                if isinstance(resource.get("url"), str):
                    measurement["resource_url"] = resource["url"]
                tags = resource.get("tags")
                if isinstance(tags, list):
                    measurement["tag_count"] = len(tags)
        except (ValueError, RecursionError):
            measurement["decoded"] = False
    sizes = [
        measurement["value_bytes"] if value else 0,
        measurement["line_bytes"] if value else 0,
        hop.header_block_bytes,
        hop.longest_header_line,
    ]
    if any(size > LINE_LIMIT for size in sizes):
        measurement["band"] = "overflow"
    elif any(size > LINE_WARN for size in sizes):
        measurement["band"] = "warn"
    if hop.status == 402 or value:
        measurement["expose_missing"] = missing_expose(expose)
    hop.extra = _public_measurement(measurement)
    return measurement


def _public_measurement(measurement: dict) -> dict:
    exported = {}
    for key, value in measurement.items():
        if isinstance(value, str):
            exported[key] = scrub(value, 300)
        elif isinstance(value, list):
            exported[key] = [scrub(str(item), 80) for item in value]
        else:
            exported[key] = value
    return exported


def challenge_defects(hop: Hop, measurement: dict, expect_402: bool) -> list[dict]:
    found = []
    if expect_402 and hop.status != 402:
        found.append(defect(
            "expected_402_missing",
            hop.url,
            hop.step,
            f"unpaid GET returned {hop.status}, not 402",
        ))
    if hop.status == 402 and not measurement["payment_required_present"]:
        found.append(defect(
            "payment_required_absent",
            hop.url,
            hop.step,
            "HTTP 402 did not include PAYMENT-REQUIRED",
        ))
    elif measurement["payment_required_present"] and not measurement["decoded"]:
        found.append(defect(
            "payment_required_undecodable",
            hop.url,
            hop.step,
            "PAYMENT-REQUIRED was not a JSON object or base64 JSON object",
        ))
    if measurement["band"] == "overflow":
        found.append(defect(
            "header_overflow",
            hop.url,
            hop.step,
            (
                f"PAYMENT-REQUIRED value {measurement['value_bytes']} bytes, "
                f"line {measurement['line_bytes']} bytes, header block {measurement['header_block_bytes']} bytes. "
                f"Overflow is greater than {LINE_LIMIT}."
            ),
        ))
    elif measurement["band"] == "warn":
        found.append(defect(
            "header_warn",
            hop.url,
            hop.step,
            (
                f"a measured header size is above {LINE_WARN} and at or under {LINE_LIMIT}. "
                f"value {measurement['value_bytes']}, line {measurement['line_bytes']}, "
                f"block {measurement['header_block_bytes']}."
            ),
        ))
    if measurement["expose_missing"] and (hop.status == 402 or measurement["payment_required_present"]):
        found.append(defect(
            "cors_expose_missing",
            hop.url,
            hop.step,
            "Access-Control-Expose-Headers is missing " + " and ".join(measurement["expose_missing"]),
        ))
    return found


def add_large_fetch(defects: list[dict], url: str, step: str, body_bytes: int) -> None:
    if body_bytes > BULK_BYTES:
        defects.append(defect(
            "large_fetch",
            url,
            step,
            f"fetched {body_bytes} body bytes before the next action. Threshold for this signal is {BULK_BYTES}.",
        ))


@dataclass
class PersonaResult:
    persona_id: str
    title: str
    goal: str
    hops: list[Hop] = field(default_factory=list)
    defects: list[dict] = field(default_factory=list)
    first_value: str | None = None
    time_to_first_value_ms: int | None = None
    notes: dict = field(default_factory=dict)
    started: float = 0.0

    def extend(self, hops: list[Hop]) -> Hop:
        self.hops.extend(hops)
        return final_hop(hops)

    def mark(self, reason: str) -> None:
        if self.first_value is None:
            self.first_value = reason
            self.time_to_first_value_ms = int((time.perf_counter() - self.started) * 1000)

    def finish(self) -> dict:
        if self.first_value is None:
            self.defects.append(defect("first_value_missed", "", "persona", "no fetched hop satisfied the first-value rule"))
        score, uncapped = score_defects(self.defects)
        body_bytes = sum(hop.body_bytes for hop in self.hops)
        header_bytes = sum(hop.header_block_bytes for hop in self.hops)
        steps = []
        for hop in self.hops:
            if hop.step not in steps:
                steps.append(hop.step)
        return {
            "id": self.persona_id,
            "title": self.title,
            "goal": self.goal,
            "friction_score": score,
            "friction_uncapped": uncapped,
            "time_to_first_value_ms": self.time_to_first_value_ms,
            "first_value": self.first_value,
            "body_bytes": body_bytes,
            "header_bytes": header_bytes,
            "fetched_bytes": body_bytes + header_bytes,
            "token_estimate_body_div4": token_estimate(body_bytes),
            "steps": steps,
            "hops": [hop.to_public() for hop in self.hops],
            "defects": self.defects,
            "notes": self.notes,
        }


def same_host_links(text: str, base: str) -> list[str]:
    host = urllib.parse.urlsplit(base).netloc
    found = []
    for href in HREF_RE.findall(text):
        if href.startswith("#") or href.startswith("mailto:"):
            continue
        absolute = urllib.parse.urljoin(base, href)
        if urllib.parse.urlsplit(absolute).netloc == host and absolute not in found:
            found.append(absolute)
    return found


def markdown_alternate(links: list[str]) -> str | None:
    for link in links:
        if urllib.parse.urlsplit(link).path.endswith("/index.md"):
            return link
    return None


def labeled_endpoints(text: str) -> list[str]:
    found = []
    for match in LABEL_RE.findall(text):
        url = match.rstrip(").,")
        if url not in found:
            found.append(url)
    return found


def artifact_links(links: list[str], page_host: str) -> list[str]:
    found = []
    for link in links:
        parsed = urllib.parse.urlsplit(link)
        if parsed.netloc != page_host:
            continue
        if parsed.path.endswith("units.json") or (
            "/lab/" in parsed.path and parsed.path.endswith((".json", ".py"))
        ):
            if not parsed.path.endswith("/index.md") and link not in found:
                found.append(link)
    return found


def assigned_knowledge(text: str) -> dict[str, str]:
    return {name: url for name, url in ASSIGN_RE.findall(text)}


def seller_example(payload) -> str | None:
    if not isinstance(payload, dict):
        return None
    items = payload.get("items")
    if not isinstance(items, list):
        return None
    for item in items:
        if not isinstance(item, dict):
            continue
        identity = item.get("identity") if isinstance(item.get("identity"), dict) else {}
        resource = item.get("resource") if isinstance(item.get("resource"), dict) else {}
        request = item.get("request") if isinstance(item.get("request"), dict) else {}
        ident = str(identity.get("id") or "")
        route = str(resource.get("routeTemplate") or "")
        if "seller-integrity-audit" not in ident and "seller-integrity-audit" not in route:
            continue
        example = request.get("exampleUrl")
        if isinstance(example, str) and example.startswith("https://"):
            return example
        resource_url = resource.get("url")
        if isinstance(resource_url, str) and resource_url.startswith("https://"):
            return resource_url
    return None


def card_is_live(hop: Hop) -> bool:
    if hop.status != 200 or not hop.body:
        return False
    payload = loads_json(hop.body)
    if not isinstance(payload, dict):
        return False
    name = payload.get("name")
    skills = payload.get("skills")
    return isinstance(name, str) and bool(name.strip()) and isinstance(skills, list)
def clean_url(url: str) -> str:
    """Drop markdown or sentence punctuation that the URL scan would otherwise keep."""
    return url.rstrip(".,;:)'\">")


def post_targets(text: str) -> list[str]:
    found = []
    for line in text.splitlines():
        if "POST" not in line or "<" in line or "{" in line:
            continue
        for url in URL_RE.findall(line):
            cleaned = clean_url(url)
            if cleaned not in found:
                found.append(cleaned)
    return found[:4]


def mcp_targets(text: str) -> list[str]:
    found = []
    for line in text.splitlines():
        if "/mcp" not in line or "<" in line:
            continue
        for url in URL_RE.findall(line):
            cleaned = clean_url(url)
            path = urllib.parse.urlsplit(cleaned).path
            if path.rstrip("/").endswith("mcp") and cleaned not in found:
                found.append(cleaned)
    return found[:2]


def openapi_targets(text: str) -> list[str]:
    found = []
    for url in URL_RE.findall(text):
        cleaned = clean_url(url)
        if urllib.parse.urlsplit(cleaned).path.endswith("openapi.json") and cleaned not in found:
            found.append(cleaned)
    return found[:2]


def absorb_status(result: PersonaResult, hop: Hop, kind: str = "generic") -> None:
    item = classify_status(hop, kind)
    if item:
        result.defects.append(item)


def persona_seller(client: Client) -> dict:
    result = PersonaResult(
        "p1",
        "x402 API seller, 8190 byte and CORS",
        "Discover the lab doctor, verify the shim, query Commons for the 8190 byte and expose-header units, then open the escalation note.",
        started=time.perf_counter(),
    )
    doctor = result.extend(client.fetch("GET", URL["doctor"], "discover doctor page"))
    absorb_status(result, doctor)
    doctor_text = doctor.text() if doctor.status == 200 else ""
    index_url = markdown_alternate(same_host_links(doctor_text, URL["doctor"]))
    index_text = ""
    if index_url:
        index_hop = result.extend(client.fetch("GET", index_url, "read doctor markdown"))
        absorb_status(result, index_hop)
        if index_hop.status == 200:
            index_text = index_hop.text()
    landing = "\n".join(part for part in (doctor_text, index_text) if part)
    hashes = [item for item in (published_sha256(doctor_text), published_sha256(index_text)) if item]
    unique_hashes = []
    for item in hashes:
        if item not in unique_hashes:
            unique_hashes.append(item)
    if len(unique_hashes) > 1:
        result.defects.append(defect(
            "sha_sources_disagree",
            URL["doctor"],
            "discover doctor page",
            "doctor HTML and doctor markdown publish different SHA-256 values",
        ))
    expected = unique_hashes[0] if unique_hashes else None
    if expected is None:
        result.defects.append(defect(
            "sha_unpublished",
            URL["doctor"],
            "discover doctor page",
            "doctor page did not publish a SHA-256",
        ))
    if URL["shim"] in landing:
        shim_url = URL["shim"]
    else:
        found = re.search(r"https://neomorphic\.io/lab/shims/[A-Za-z0-9._-]+\.py", landing)
        if found:
            shim_url = found.group(0)
        else:
            shim_url = URL["shim"]
            result.defects.append(defect(
                "shim_link_missing",
                URL["doctor"],
                "discover doctor page",
                "doctor page did not name the shim URL. The harness still fetched the published shim path.",
            ))
    shim = result.extend(client.fetch("GET", shim_url, "download x402-doctor.py"))
    absorb_status(result, shim)
    digest = hashlib.sha256(shim.body).hexdigest() if shim.body else None
    result.notes["shim_sha256"] = digest
    result.notes["published_sha256"] = expected
    result.notes["sha256_match"] = bool(expected and digest == expected and shim.status == 200)
    if shim.status == 200 and expected and digest != expected:
        result.defects.append(defect(
            "sha_mismatch",
            shim_url,
            "download x402-doctor.py",
            f"downloaded SHA-256 {digest} does not equal published {expected}",
        ))
    if result.notes["sha256_match"]:
        result.mark("verified doctor shim SHA-256")
    rules_text = landing.lower()
    has_limit = "8190" in landing or "8,190" in landing
    has_expose = "access-control-expose-headers" in rules_text
    result.notes["landing_states_8190"] = has_limit
    result.notes["landing_states_expose"] = has_expose
    if not has_limit or not has_expose:
        result.defects.append(defect(
            "rules_not_on_landing",
            URL["doctor"],
            "discover doctor page",
            "doctor landing text does not state both the 8190 byte line limit and Access-Control-Expose-Headers",
        ))
    if URL["escalation"] not in landing:
        result.defects.append(defect(
            "escalation_not_linked",
            URL["doctor"],
            "discover doctor page",
            "doctor HTML and markdown do not contain https://samedaydesk.com/start.md",
        ))
    units = result.extend(client.fetch("GET", URL["units"], "query commons units"))
    absorb_status(result, units)
    add_large_fetch(result.defects, URL["units"], "query commons units", units.body_bytes)
    payload = loads_json(units.body) if units.status == 200 else None
    records = unit_records(payload) if payload is not None else []
    if units.status == 200 and payload is None:
        result.defects.append(defect("catalog_unreadable", URL["units"], "query commons units", "units.json was not JSON"))
    elif units.status == 200 and not records:
        result.defects.append(defect("catalog_shape", URL["units"], "query commons units", "units.json has no data array"))
    hits = matching_units(records)
    result.notes["units_records"] = len(records)
    result.notes["unit_hits"] = hits
    shim_text = shim.text() if shim.status == 200 else ""
    for name, knowledge_url in assigned_knowledge(shim_text).items():
        hop = result.extend(client.fetch("GET", knowledge_url, f"shim {name}"))
        if name == "KNOWLEDGE_URL" and hop.status == 404:
            result.defects.append(defect(
                "knowledge_primary_404",
                knowledge_url,
                f"shim {name}",
                "the shim assigns KNOWLEDGE_URL and that GET returned 404",
            ))
        else:
            absorb_status(result, hop)
    for endpoint in labeled_endpoints(index_text)[:8]:
        hop = result.extend(client.fetch("GET", endpoint, "doctor advertised endpoint"))
        absorb_status(result, hop)
    escalation = result.extend(client.fetch("GET", URL["escalation"], "follow escalation start.md"))
    absorb_status(result, escalation)
    return result.finish()


def walk_knowledge(client: Client, result: PersonaResult) -> dict:
    summary = {
        "status": None,
        "pages": [],
        "items": 0,
        "body_bytes": 0,
        "field_mismatch": False,
        "link_next_worked": False,
    }
    current = URL["knowledge"]
    seen_cursors: list[str] = []
    followed_link = False
    for index in range(1, KNOWLEDGE_PAGE_CAP + 1):
        hop = result.extend(client.fetch("GET", current, f"knowledge page {index}"))
        if index == 1:
            summary["status"] = hop.status
        if hop.status == 404 and index == 1:
            return summary
        if hop.error and hop.status is None:
            result.defects.append(defect("transport_error", current, hop.step, hop.error))
            return summary
        if hop.status != 200:
            absorb_status(result, hop)
            return summary
        payload = loads_json(hop.body)
        if not isinstance(payload, dict):
            result.defects.append(defect("catalog_unreadable", current, hop.step, "knowledge page was not a JSON object"))
            return summary
        data = payload.get("data")
        if not isinstance(data, list):
            result.defects.append(defect("catalog_unreadable", current, hop.step, "knowledge page has no data array"))
            return summary
        count = len(data)
        if followed_link:
            summary["link_next_worked"] = True
        if index == 1 and count > 0:
            result.mark("knowledge page returned a data array")
        cursor = payload.get("next_cursor")
        if not isinstance(cursor, str) or not cursor:
            cursor = None
        link = link_next(hop.header("link"))
        summary["pages"].append({
            "url": current,
            "status": hop.status,
            "items": count,
            "body_bytes": hop.body_bytes,
            "next_cursor": cursor is not None,
            "nextCursor_key": "nextCursor" in payload,
            "link_next": link is not None,
        })
        summary["items"] += count
        summary["body_bytes"] += hop.body_bytes
        if cursor is None and link is None:
            break
        if cursor and cursor in seen_cursors:
            result.defects.append(defect("pagination_broken", current, hop.step, "next_cursor repeated an earlier cursor"))
            break
        if cursor:
            seen_cursors.append(cursor)
        if link:
            try:
                nxt = urllib.parse.urljoin(hop.url, link)
                parts = urllib.parse.urlsplit(nxt)
            except ValueError:
                result.defects.append(defect("pagination_broken", current, hop.step, "Link rel=next URL is malformed"))
                break
            base = urllib.parse.urlsplit(URL["knowledge"])
            if (parts.scheme, parts.netloc, parts.path) != (base.scheme, base.netloc, base.path):
                result.defects.append(defect("pagination_broken", current, hop.step, "Link rel=next left the catalog route"))
                break
            query = urllib.parse.parse_qs(parts.query)
            link_cursor = (query.get("cursor") or [None])[0]
            if cursor and link_cursor and link_cursor != cursor:
                result.defects.append(defect(
                    "pagination_broken",
                    current,
                    hop.step,
                    "Link rel=next cursor does not equal next_cursor",
                ))
                break
        else:
            parts = urllib.parse.urlsplit(current)
            query = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
            query["cursor"] = cursor
            nxt = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), ""))
        if nxt == current:
            result.defects.append(defect("pagination_broken", current, hop.step, "next page URL did not change"))
            break
        followed_link = bool(link)
        current = nxt
    else:
        result.defects.append(defect(
            "pagination_broken",
            URL["knowledge"],
            "knowledge page cap",
            f"stopped at {KNOWLEDGE_PAGE_CAP} pages while a next cursor was still set",
        ))
    if len(summary["pages"]) > 1 and summary["pages"][0]["next_cursor"] and not summary["pages"][0]["nextCursor_key"]:
        summary["field_mismatch"] = True
        result.defects.append(defect(
            "pagination_field_mismatch",
            URL["knowledge"],
            "knowledge page 1",
            "page 1 has next_cursor and Link rel=next, and it does not have nextCursor. An MCP client that only reads nextCursor stops after the first page.",
        ))
    return summary


def persona_mcp(client: Client) -> dict:
    result = PersonaResult(
        "p2",
        "MCP server builder",
        "Read the public GitHub MCP wire docs, check knowledge pagination, and follow the Commons remediation links.",
        started=time.perf_counter(),
    )
    bodies = []
    for key, step in (
        ("github_readme", "fetch repository README"),
        ("github_action", "fetch mcp-wire-check action README"),
        ("github_skill", "fetch mcp-wire-check skill"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status == 200:
            bodies.append(hop.text())
    joined = "\n".join(bodies)
    summary = walk_knowledge(client, result)
    result.notes["knowledge"] = {
        "status": summary["status"],
        "pages": len(summary["pages"]),
        "items": summary["items"],
        "body_bytes": summary["body_bytes"],
        "field_mismatch": summary["field_mismatch"],
        "source": "https://api.neomorphic.io/api/v1/knowledge",
    }
    fallback = summary["status"] == 404
    if fallback:
        result.defects.append(defect(
            "knowledge_fallback",
            URL["knowledge"],
            "knowledge page 1",
            "GET https://api.neomorphic.io/api/v1/knowledge returned 404. Continued with https://neomorphic.io/commons/units.json.",
        ))
        result.notes["knowledge"]["source"] = "https://neomorphic.io/commons/units.json"
    add_large_fetch(result.defects, URL["knowledge"], "knowledge pages", summary["body_bytes"])
    remediation = [url for url in REMEDIATION_URLS if url in joined]
    if fallback and URL["units"] not in remediation:
        remediation.insert(0, URL["units"])
    result.notes["remediation_followed"] = remediation
    for url in remediation:
        hop = result.extend(client.fetch("GET", url, "commons remediation"))
        absorb_status(result, hop)
        if url == URL["units"]:
            add_large_fetch(result.defects, url, "commons remediation", hop.body_bytes)
            payload = loads_json(hop.body) if hop.status == 200 else None
            records = unit_records(payload) if payload is not None else []
            result.notes["remediation_units"] = len(records)
            if fallback and records and result.first_value is None:
                result.mark("units.json fallback returned catalog records")
    if "nextCursor" in joined:
        result.notes["skill_mentions_nextCursor"] = True
    return result.finish()


def fetch_card(client: Client, result: PersonaResult, url: str, legacy: str, step: str) -> bool:
    hop = result.extend(client.fetch("GET", url, step))
    if card_is_live(hop):
        result.mark(f"live agent card at {url}")
        return True
    legacy_hop = result.extend(client.fetch("GET", legacy, step + " legacy agent.json"))
    if card_is_live(legacy_hop):
        result.mark(f"live legacy agent card at {legacy}")
        result.defects.append(defect(
            "card_not_live",
            url,
            step,
            f"{url} returned {hop.status} and is not a JSON card. The legacy path returned a card.",
        ))
        return True
    for probed in (hop, legacy_hop):
        if probed.status is None or (probed.status is not None and probed.status >= 500):
            absorb_status(result, probed)
    result.defects.append(defect(
        "card_not_live",
        url,
        step,
        f"{url} returned {hop.status} and is not a JSON agent card with name and skills. "
        f"Legacy {legacy} returned {legacy_hop.status}.",
    ))
    return False


def persona_a2a(client: Client) -> dict:
    result = PersonaResult(
        "p3",
        "A2A agent developer",
        "Start at the lab index, look for a2a-card-lint, then check the EIN.LLC and SameDayDesk agent cards.",
        started=time.perf_counter(),
    )
    lab = result.extend(client.fetch("GET", URL["lab"], "open lab index"))
    absorb_status(result, lab)
    texts = [lab.text()] if lab.status == 200 else []
    index_url = markdown_alternate(same_host_links(texts[0] if texts else "", URL["lab"])) if texts else None
    if index_url:
        index_hop = result.extend(client.fetch("GET", index_url, "open lab markdown"))
        absorb_status(result, index_hop)
        if index_hop.status == 200:
            texts.append(index_hop.text())
    blob = "\n".join(texts)
    found = "a2a-card-lint" in blob
    result.notes["a2a_card_lint_on_lab"] = found
    if not found:
        result.defects.append(defect(
            "discovery_miss",
            URL["lab"],
            "open lab index",
            "lab HTML and the linked lab markdown do not contain a2a-card-lint",
        ))
    ein_live = fetch_card(client, result, URL["ein_card"], URL["ein_legacy_card"], "fetch ein.llc agent card")
    desk_live = fetch_card(client, result, URL["desk_card"], URL["desk_legacy_card"], "fetch samedaydesk agent card")
    result.notes["ein_card_live"] = ein_live
    result.notes["samedaydesk_card_live"] = desk_live
    return result.finish()


def persona_storefront(client: Client) -> dict:
    result = PersonaResult(
        "p4",
        "Agentic storefront, WebMCP, and UCP builder",
        "Read the four lab builder pages and the public storefront AUTH and BILLING templates.",
        started=time.perf_counter(),
    )
    pages = (
        ("ucp", "fetch ucp discovery"),
        ("webmcp", "fetch webmcp tools"),
        ("hooks", "fetch agent hook packs"),
        ("spend", "fetch 402 spend signal"),
    )
    seen: set[str] = set()
    for key, step in pages:
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status != 200:
            continue
        text = hop.text()
        if result.first_value is None and ("https://" in text or "```" in text):
            result.mark(f"lab page {URL[key]} returned instructions")
        links = same_host_links(text, URL[key])
        index_url = markdown_alternate(links)
        index_text = ""
        if index_url and index_url not in seen:
            seen.add(index_url)
            index_hop = result.extend(client.fetch("GET", index_url, step + " markdown"))
            absorb_status(result, index_hop)
            if index_hop.status == 200:
                index_text = index_hop.text()
        for endpoint in labeled_endpoints(index_text)[:8]:
            if endpoint in seen:
                continue
            seen.add(endpoint)
            endpoint_hop = result.extend(client.fetch("GET", endpoint, step + " advertised endpoint"))
            absorb_status(result, endpoint_hop)
        host = urllib.parse.urlsplit(URL[key]).netloc
        for artifact in artifact_links(links, host)[:4]:
            if artifact in seen:
                continue
            seen.add(artifact)
            artifact_hop = result.extend(client.fetch("GET", artifact, step + " artifact"))
            absorb_status(result, artifact_hop)
            add_large_fetch(result.defects, artifact, step + " artifact", artifact_hop.body_bytes)
    placeholder_hits = []
    for key, step in (("github_auth", "fetch AUTH.md template"), ("github_billing", "fetch BILLING.md template")):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status == 200 and "{{" in hop.text():
            placeholder_hits.append(URL[key])
    if placeholder_hits:
        result.defects.append(defect(
            "placeholder_template",
            placeholder_hits[0],
            "fetch storefront templates",
            "template still contains {{ placeholders: " + ", ".join(placeholder_hits),
        ))
    result.notes["placeholder_templates"] = placeholder_hits
    return result.finish()


def persona_buyer(client: Client) -> dict:
    result = PersonaResult(
        "p5",
        "Autonomous buyer, paid seller audit",
        "Read start.md, open the x402 catalog, and run an unpaid GET preflight on the published seller-integrity-audit example.",
        started=time.perf_counter(),
    )
    start = result.extend(client.fetch("GET", URL["escalation"], "read samedaydesk start.md"))
    absorb_status(result, start)
    start_text = start.text() if start.status == 200 else ""
    catalog_url = URL["x402"]
    result.notes["x402_linked_from_start"] = URL["x402"] in start_text
    catalog = result.extend(client.fetch("GET", catalog_url, "read x402 catalog"))
    absorb_status(result, catalog)
    payload = loads_json(catalog.body) if catalog.status == 200 else None
    example = seller_example(payload) if payload is not None else None
    result.notes["seller_example_url"] = example
    named = "seller-integrity-audit" in start_text
    result.notes["start_names_seller_integrity_audit"] = named
    if example and not named:
        result.defects.append(defect(
            "audit_not_named_in_start",
            URL["escalation"],
            "read samedaydesk start.md",
            "start.md does not contain seller-integrity-audit. The example URL was found only in the x402 catalog.",
        ))
    if catalog.status == 200 and payload is None:
        result.defects.append(defect("catalog_unreadable", catalog_url, "read x402 catalog", "x402 document was not JSON"))
    if not example:
        result.defects.append(defect(
            "example_url_absent",
            catalog_url,
            "read x402 catalog",
            "catalog did not publish a seller-integrity-audit exampleUrl. No audit URL was invented.",
        ))
        return result.finish()
    challenge = result.extend(client.fetch("GET", example, "unpaid seller-integrity-audit GET"))
    if challenge.status is None:
        absorb_status(result, challenge)
        measurement = {"status": None, "decoded": False, "band": "ok"}
    else:
        measurement = measure_challenge(challenge)
        result.defects.extend(challenge_defects(challenge, measurement, expect_402=True))
        if challenge.status == 402 and measurement["decoded"]:
            result.mark("unpaid GET returned a decodable 402 challenge")
    result.notes["challenge"] = measurement
    options = result.extend(client.fetch("OPTIONS", example, "seller-integrity-audit OPTIONS"))
    if options.status is None:
        absorb_status(result, options)
    elif options.status < 200 or options.status >= 300:
        result.defects.append(defect(
            "options_not_2xx",
            example,
            "seller-integrity-audit OPTIONS",
            f"OPTIONS returned {options.status}",
        ))
    elif not allows_payment_signature(options.header("access-control-allow-headers")):
        shown = options.header("access-control-allow-headers") or "(absent)"
        result.defects.append(defect(
            "preflight_allow_missing",
            example,
            "seller-integrity-audit OPTIONS",
            f"OPTIONS returned {options.status} and Access-Control-Allow-Headers is {shown}",
        ))
    head = result.extend(client.fetch("HEAD", example, "seller-integrity-audit HEAD"))
    if head.status is None or (head.status not in (402, 200) and head.status >= 400):
        absorb_status(result, head)
    elif challenge.status and head.status and head.status != challenge.status:
        result.defects.append(defect(
            "head_status_drift",
            example,
            "seller-integrity-audit HEAD",
            f"HEAD returned {head.status} and GET returned {challenge.status}",
        ))
    result.notes["head_status"] = head.status
    result.notes["options_status"] = options.status
    return result.finish()


def persona_founder(client: Client) -> dict:
    result = PersonaResult(
        "p6",
        "Founder needing a US LLC and EIN",
        "Read the EIN.LLC skill, start file, agent card, and llms.txt, then judge pricing, flow, and machine-readable next actions from those fetches.",
        started=time.perf_counter(),
    )
    docs = []
    for key, step in (
        ("ein_skill", "read ein skill.md"),
        ("ein_start", "read ein start.md"),
        ("ein_card", "read ein agent card"),
        ("ein_llms", "read ein llms.txt"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        if key == "ein_card":
            live = card_is_live(hop)
            result.notes["agent_card_live"] = live
            if live:
                result.mark("ein.llc agent card is live JSON")
            else:
                result.defects.append(defect(
                    "card_not_live",
                    URL[key],
                    step,
                    f"agent card returned {hop.status} and is not a JSON card with name and skills",
                ))
                if hop.status is None or hop.status >= 500:
                    absorb_status(result, hop)
        else:
            absorb_status(result, hop)
        if hop.status == 200:
            text = hop.text()
            docs.append((URL[key], text))
            if result.first_value is None and "https://" in text and usd_literals(text):
                result.mark("document states a USD literal and a next URL")
    joined = "\n".join(text for _, text in docs)
    if result.first_value is None and "https://" in joined:
        result.mark("fetched EIN document contains a next URL")
    literals = usd_literals(joined)
    result.notes["usd_literals"] = literals
    llms = next((text for url, text in docs if url == URL["ein_llms"]), "")
    if llms and not llms.lstrip().startswith("#"):
        result.defects.append(defect("llms_missing_h1", URL["ein_llms"], "read ein llms.txt", "llms.txt does not open with an H1"))
    flow_blob = joined.lower()
    if not any(token in flow_blob for token in ("assess", "prepare", "status")):
        result.defects.append(defect(
            "flow_unclear",
            URL["ein_start"],
            "read ein start.md",
            "fetched EIN documents do not name assess, prepare, or status",
        ))
    if "https://" not in joined:
        result.defects.append(defect(
            "no_machine_next_action",
            URL["ein_skill"],
            "read ein skill.md",
            "fetched EIN documents contain no https URL",
        ))
    extra_seen: set[str] = set()
    if URL["ein_catalog"] in joined and URL["ein_catalog"] not in extra_seen:
        extra_seen.add(URL["ein_catalog"])
        hop = result.extend(client.fetch("GET", URL["ein_catalog"], "read service catalog"))
        absorb_status(result, hop)
        payload = loads_json(hop.body) if hop.status == 200 else None
        prices = json_usd_prices(payload) if payload is not None else []
        result.notes["catalog_prices"] = prices
        result.notes["state_comparison_count"] = state_count(payload) if payload is not None else None
        if hop.status == 200 and payload is None:
            result.defects.append(defect("catalog_unreadable", URL["ein_catalog"], "read service catalog", "service catalog was not JSON"))
    else:
        prices = []
        result.notes["catalog_prices"] = []
        result.notes["state_comparison_count"] = None
    for url in openapi_targets(joined):
        if url in extra_seen:
            continue
        extra_seen.add(url)
        hop = result.extend(client.fetch("GET", url, "read linked openapi"))
        absorb_status(result, hop)
    for url in post_targets(joined):
        if url in extra_seen:
            continue
        extra_seen.add(url)
        hop = result.extend(client.fetch("GET", url, "probe documented POST URL with GET"))
        absorb_status(result, hop, "post_probe")
    for url in mcp_targets(joined):
        if url in extra_seen:
            continue
        extra_seen.add(url)
        hop = result.extend(client.fetch("GET", url, "probe documented MCP URL with GET"))
        absorb_status(result, hop, "post_probe")
    if not literals and not result.notes["catalog_prices"]:
        result.defects.append(defect(
            "pricing_unclear",
            URL["ein_skill"],
            "read ein skill.md",
            "no USD literal and no USD price object were present in the fetched EIN documents",
        ))
    result.notes["probed_next_actions"] = sorted(extra_seen)
    return result.finish()


PERSONAS: tuple[tuple[str, Callable[[Client], dict]], ...] = (
    ("p1", persona_seller),
    ("p2", persona_mcp),
    ("p3", persona_a2a),
    ("p4", persona_storefront),
    ("p5", persona_buyer),
    ("p6", persona_founder),
)


def _urls_for(code: str, persona: dict) -> list[str]:
    found = []
    for item in persona["defects"]:
        if item["code"] == code and item.get("url") and item["url"] not in found:
            found.append(item["url"])
    return found


def _fix(code: str, personas: list[str], title: str, detail: str) -> dict:
    return {
        "code": code,
        "rank_score": FIX_RANK.get(code, 10),
        "personas": personas,
        "title": scrub(title, 180),
        "detail": scrub(detail, 700),
    }


def build_fixes(personas: list[dict]) -> list[dict]:
    fixes = []
    by_id = {item["id"]: item for item in personas}

    def present(code: str) -> list[dict]:
        return [item for item in personas if any(defect_item["code"] == code for defect_item in item["defects"])]

    lab_404 = []
    for persona in present("http_404"):
        for url in _urls_for("http_404", persona):
            path = urllib.parse.urlsplit(url).path
            if path.startswith("/api/lab/v1/") and url not in lab_404:
                lab_404.append(url)
    if lab_404:
        sample = ", ".join(lab_404[:6])
        more = "" if len(lab_404) <= 6 else f" Plus {len(lab_404) - 6} more."
        fixes.append(_fix(
            "http_404",
            [item["id"] for item in present("http_404") if any(u.startswith("https://neomorphic.io/api/lab/v1/") for u in _urls_for("http_404", item))],
            "Serve the lab endpoints the markdown already names, or remove those lines.",
            f"GET returned 404 for advertised lab routes: {sample}.{more} A cold agent that follows API endpoint, MCP manifest, and badge lines stops there.",
        ))
    other_404_personas = []
    other_urls = []
    for persona in present("http_404"):
        urls = [
            url for url in _urls_for("http_404", persona)
            if not urllib.parse.urlsplit(url).path.startswith("/api/lab/v1/")
        ]
        if urls:
            other_404_personas.append(persona["id"])
            for url in urls:
                if url not in other_urls:
                    other_urls.append(url)
    if other_urls:
        fixes.append(_fix(
            "http_404",
            other_404_personas,
            "Repair or unlink the fetched URLs that returned 404.",
            "GET returned 404 for: " + ", ".join(other_urls[:8]),
        ))
    for code, title, detail in (
        (
            "knowledge_primary_404",
            "Point the doctor shim KNOWLEDGE_URL at the host that answers.",
            "The shim assigns KNOWLEDGE_URL and that GET returned 404. Keep the assignment on a URL whose first page returns 200, or start from units.json.",
        ),
        (
            "knowledge_fallback",
            "Restore https://api.neomorphic.io/api/v1/knowledge or document units.json as the only knowledge source.",
            "The knowledge GET returned 404. The harness recorded that status and continued with units.json. Do not add a third undocumented route.",
        ),
        (
            "discovery_miss",
            "Name a2a-card-lint on the lab index and the lab markdown.",
            "The lab fetch returned 200 and the body did not contain a2a-card-lint. Link the public skill path skills/a2a-card-lint/SKILL.md and one card URL that this run actually fetched.",
        ),
        (
            "card_not_live",
            "Publish a JSON agent card at the well-known path that returned a non-card.",
            "A fetched /.well-known/agent-card.json was not a JSON object with name and skills. The report status is the fetch status. Do not describe that card as live.",
        ),
        (
            "escalation_not_linked",
            "Put the escalation URL on the doctor page.",
            "Add https://samedaydesk.com/start.md to the doctor HTML and the doctor markdown. This run found that URL in the later escalation hop, not in the landing body.",
        ),
        (
            "rules_not_on_landing",
            "State the 8190 byte rule and the expose-header names on the doctor page.",
            "The landing text did not state both 8190 and Access-Control-Expose-Headers. Put both next to the shim command so a seller sees the bug class before running the file.",
        ),
        (
            "pagination_field_mismatch",
            "Add nextCursor as an alias of next_cursor on the knowledge API.",
            "Knowledge page 1 returned next_cursor and Link rel=next, and it did not return nextCursor. The MCP wire skill tells a builder to follow nextCursor. Without the alias, a client stops after the first page.",
        ),
        (
            "pagination_broken",
            "Make knowledge pagination stop on a stable cursor.",
            "A knowledge page repeated a cursor, disagreed with Link rel=next, or held a next cursor at the page cap.",
        ),
        (
            "audit_not_named_in_start",
            "Name the seller-integrity-audit example on start.md.",
            "start.md did not contain seller-integrity-audit. The unpaid example URL was found only inside the x402 catalog. Add that published exampleUrl to start.md.",
        ),
        (
            "example_url_absent",
            "Publish the seller-integrity-audit exampleUrl in the x402 catalog.",
            "The catalog fetch did not contain a seller-integrity-audit exampleUrl. The harness did not invent one and did not send a payment.",
        ),
        (
            "header_overflow",
            "Shorten the seller-integrity-audit challenge to 8190 bytes or fewer.",
            "The unpaid GET exceeded 8190 bytes on the PAYMENT-REQUIRED value, the reconstructed line, a header line, or the header block. Trim the challenge until every one of those sizes is at or under 8190.",
        ),
        (
            "header_warn",
            "Bring the seller-integrity-audit header block under the 6500 byte warn line.",
            "A measured size was above 6500 and at or under 8190. The unpaid GET did not overflow, and it is already in the warn band the wire watch uses.",
        ),
        (
            "cors_expose_missing",
            "Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE on the 402.",
            "Access-Control-Expose-Headers did not name both PAYMENT-REQUIRED and PAYMENT-RESPONSE. A value of * does not pass.",
        ),
        (
            "expected_402_missing",
            "Return HTTP 402 from the published seller-integrity-audit example.",
            "The unpaid GET of the catalog exampleUrl was not HTTP 402, so a buyer cannot read a challenge. Do not send the buyer to a different invented checkout.",
        ),
        (
            "payment_required_absent",
            "Put a decodable PAYMENT-REQUIRED header on the 402.",
            "The unpaid GET returned 402 and did not include PAYMENT-REQUIRED.",
        ),
        (
            "payment_required_undecodable",
            "Make PAYMENT-REQUIRED a JSON object or base64 JSON object.",
            "The header was present and did not decode to an object, so the buyer cannot read the amount or the payee from it.",
        ),
        (
            "placeholder_template",
            "Keep AUTH.md and BILLING.md marked as templates until the placeholders are gone.",
            "The fetched template still contains double-brace placeholders, and BILLING.md leaves price and payee unset. A lab page that presents the file as a live storefront should point at a filled file instead.",
        ),
        (
            "post_route_get_404",
            "Answer GET on documented POST routes with 405 and the OpenAPI URL.",
            "GET of a URL the EIN document marks as POST returned 404. Return 405, Allow: POST, and a JSON body that links the fetched OpenAPI document so the route does not look missing.",
        ),
        (
            "post_route_get_405",
            "Return a GET tool index next to the MCP POST endpoint.",
            "GET of the documented MCP URL returned 405. Keep POST for the session, and add a GET JSON list of the tool names the start file already names.",
        ),
        (
            "pricing_unclear",
            "Put one USD amount in skill.md and one USD price object in the service catalog.",
            "The fetched EIN documents had no USD literal and no USD price object. Do not add an amount that the service does not already charge.",
        ),
        (
            "large_fetch",
            "Offer a filtered knowledge and units fetch for the 8190 byte and expose-header cases.",
            "A fetched catalog family was over 100000 body bytes. A seller or MCP builder should be able to ask for those records without downloading the whole file.",
        ),
        (
            "sha_mismatch",
            "Publish the SHA-256 of the shim bytes that the doctor URL serves.",
            "The downloaded shim hash did not equal the hash on the doctor page.",
        ),
        (
            "first_value_missed",
            "Make the first fetched document satisfy that persona's first-value rule.",
            "The persona finished without a verified shim, a knowledge or units page, a live card, a decodable 402, or an EIN next step.",
        ),
    ):
        owners = [item["id"] for item in present(code)]
        if not owners:
            continue
        if code == "http_404":
            continue
        evidence = []
        for persona in present(code):
            for item in persona["defects"]:
                if item["code"] == code:
                    evidence.append(item["detail"])
                    break
        extra = " Evidence: " + " ".join(evidence[:2]) if evidence else ""
        fixes.append(_fix(code, owners, title, detail + extra))
    fixes.sort(key=lambda item: (-item["rank_score"], item["code"], ",".join(item["personas"])))
    # Drop empty persona lists and keep the specific http_404 fixes already added.
    deduped = []
    seen = set()
    for item in fixes:
        if not item["personas"]:
            continue
        key = (item["code"], item["title"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    for index, item in enumerate(deduped, start=1):
        item["rank"] = index
    return deduped


def persona_fixes(all_fixes: list[dict], persona_id: str) -> list[dict]:
    return [item for item in all_fixes if persona_id in item["personas"]][:10]


def render_markdown(report: dict) -> str:
    lines = [
        "# Cold-agent funnel baseline 2026-12-02",
        "",
        f"Contact: {CONTACT}",
        "",
        "This file is the empirical output of `experiments/cold-agent-funnel-v1/run_funnel_bench.py`.",
        f"Fetches ran at {report['fetched_at']}. The file name keeps the requested baseline label {report['baseline_label']}.",
        "Every status and byte count comes from a read-only GET, HEAD, or OPTIONS sent with `X-Pilot-QA: 1`.",
        "No payment was sent. No POST was sent. Token estimates are ceil(body bytes / 4), not a model tokenizer count.",
        "",
        "## Top 10 fixes",
        "",
    ]
    top = report["top_fixes"][:10]
    if not top:
        lines.append("No measured defect produced a fix.")
    for item in top:
        owners = ", ".join(item["personas"])
        lines.append(f"{item['rank']}. {item['title']} ({owners}, {item['code']})")
        lines.append("")
        lines.append(item["detail"])
        lines.append("")
    lines.extend([
        "## Score",
        "",
        "Friction starts at 0. Each defect code adds a fixed number of points up to a per-code cap. The persona score is that sum, capped at 100.",
        "A 402 on the unpaid seller challenge is not an error. Header warn is a size above 6500 and at or under 8190. Header overflow is a size above 8190.",
        "",
    ])
    for persona in report["personas"]:
        lines.append(f"## {persona['id']}. {persona['title']}")
        lines.append("")
        lines.append(persona["goal"])
        lines.append("")
        lines.append(f"Friction score: {persona['friction_score']}")
        ttfv = "not reached" if persona["time_to_first_value_ms"] is None else f"{persona['time_to_first_value_ms']} ms"
        lines.append(f"Time to first value: {ttfv}")
        if persona.get("first_value"):
            lines.append(f"First value: {persona['first_value']}")
        lines.append(
            f"Body bytes: {persona['body_bytes']}. Header bytes: {persona['header_bytes']}. "
            f"Fetched bytes: {persona['fetched_bytes']}. Token estimate: {persona['token_estimate_body_div4']}."
        )
        lines.append("")
        lines.append("Steps: " + "; ".join(persona["steps"]) if persona["steps"] else "Steps: none")
        lines.append("")
        lines.append("| Step | Method | Status | Body bytes | Header bytes | Elapsed ms | URL |")
        lines.append("| --- | --- | --- | ---: | ---: | ---: | --- |")
        for hop in persona["hops"]:
            status = hop["status"] if hop["status"] is not None else hop.get("error", "error")
            lines.append(
                f"| {hop['step']} | {hop['method']} | {status} | {hop['body_bytes']} | "
                f"{hop['header_block_bytes']} | {hop['elapsed_ms']} | {hop['url']} |"
            )
        lines.append("")
        if persona["defects"]:
            lines.append("Failures:")
            lines.append("")
            for item in persona["defects"]:
                where = item["url"] or item["step"]
                lines.append(f"- `{item['code']}` ({item['points']} points) {where}: {item['detail']}")
            lines.append("")
        else:
            lines.append("Failures: none.")
            lines.append("")
        own = persona.get("fixes") or []
        if own:
            lines.append("Fixes from this persona:")
            lines.append("")
            for item in own[:10]:
                lines.append(f"- {item['title']}")
            lines.append("")
        notes = persona.get("notes") or {}
        if notes:
            lines.append("Notes:")
            lines.append("")
            lines.append("```json")
            lines.append(json.dumps(notes, indent=2, sort_keys=True))
            lines.append("```")
            lines.append("")
    lines.append("## Safety")
    lines.append("")
    lines.append(f"Methods used: {', '.join(report['methods_used'])}.")
    lines.append(f"User-Agent: `{USER_AGENT}`.")
    lines.append("The client raises if asked to use any other method. It sends no request body and no payment header.")
    lines.append("")
    text = "\n".join(lines).rstrip() + "\n"
    assert_public_copy(text)
    return text


def run_benchmark(client_factory: Callable[[], Client], only: set[str] | None = None) -> dict:
    personas = []
    methods: list[str] = []
    for persona_id, function in PERSONAS:
        if only and persona_id not in only:
            continue
        client = client_factory()
        try:
            personas.append(function(client))
        except MethodNotAllowed:
            raise
        except Exception as exc:
            personas.append({
                "id": persona_id,
                "title": persona_id,
                "goal": "",
                "friction_score": 100,
                "friction_uncapped": 100,
                "time_to_first_value_ms": None,
                "first_value": None,
                "body_bytes": 0,
                "header_bytes": 0,
                "fetched_bytes": 0,
                "token_estimate_body_div4": 0,
                "steps": [],
                "hops": [],
                "defects": [defect("transport_error", "", persona_id, f"{type(exc).__name__}: {exc}")],
                "notes": {},
            })
            score, uncapped = score_defects(personas[-1]["defects"])
            personas[-1]["friction_score"] = score
            personas[-1]["friction_uncapped"] = uncapped
        methods.extend(client.methods_used)
    personas = report_safe(personas)
    fixes = build_fixes(personas)
    for persona in personas:
        persona["fixes"] = persona_fixes(fixes, persona["id"])
    report = {
        "harness": "cold-agent-funnel-v1",
        "contact": CONTACT,
        "baseline_label": BASELINE_LABEL,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "user_agent": USER_AGENT,
        "qa_header": {QA_HEADER: QA_VALUE},
        "methods_allowed": list(ALLOWED_METHODS),
        "methods_used": sorted(set(methods)),
        "payment_attempted": False,
        "thresholds": {"warn_bytes": LINE_WARN, "overflow_bytes": LINE_LIMIT},
        "token_estimate": "ceil(body bytes / 4)",
        "personas": personas,
        "top_fixes": fixes[:10],
    }
    encoded = json.dumps(report, indent=2, sort_keys=True)
    assert_public_copy(encoded)
    return json.loads(encoded)


def write_report(report: dict, json_out: str | None, md_out: str | None) -> None:
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    markdown = render_markdown(report)
    assert_public_copy(encoded)
    assert_public_copy(markdown)
    if json_out:
        with open(json_out, "w", encoding="utf-8") as handle:
            handle.write(encoded)
    if md_out:
        with open(md_out, "w", encoding="utf-8") as handle:
            handle.write(markdown)
    if not json_out and not md_out:
        sys.stdout.write(encoded)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the cold-agent 6-persona funnel benchmark. Read-only GET, HEAD, and OPTIONS."
    )
    parser.add_argument("--json-out", help="Write the JSON report to this path.")
    parser.add_argument("--md-out", help="Write the markdown report to this path.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--mock-origin", help="Rewrite public URLs onto this HTTP loopback origin.")
    source.add_argument("--live", action="store_true", help="Run the synthetic QA benchmark against public destinations.")
    parser.add_argument("--timeout", type=float, default=40.0, help="Per-request timeout in seconds.")
    parser.add_argument("--only", action="append", default=[], help="Persona id to run, such as p1. Repeatable.")
    args = parser.parse_args(argv)
    only = set(args.only) if args.only else None
    try:
        Client(mock_origin=args.mock_origin, timeout=args.timeout)
    except ValueError as exc:
        parser.error(str(exc))
    report = run_benchmark(lambda: Client(mock_origin=args.mock_origin, timeout=args.timeout), only=only)
    write_report(report, args.json_out, args.md_out)
    scores = ", ".join(f"{item['id']}={item['friction_score']}" for item in report["personas"])
    print(f"cold-agent-funnel-v1 {scores}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except MethodNotAllowed as exc:
        print(f"refusing method: {exc}", file=sys.stderr)
        raise SystemExit(2)
