#!/usr/bin/env python3
"""Ten-persona cold-agent funnel benchmark, wave 13.

Stdlib only. Read-only GET, HEAD, and OPTIONS. Every request sends
X-Pilot-QA: 1. Destinations are the vetted Pilot, GitHub, and skills.sh
origins. The harness sends no payment, no request body, and no other method.

A persona meets the wave 13 target when its friction score is under 15.
P1 to P6 keep the v1 defect codes so the delta against the #48 baseline
is the same scale. P7 to P10 add the merchant, registry, skills.sh, and
badge journeys.

Contact: contact@neomorphic.io
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import math
import os
import re
import socket
import ssl
import sys
import tempfile
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Callable

USER_AGENT = "Pilot-ColdAgentBench/2.0 (contact@neomorphic.io)"
QA_HEADER = "X-Pilot-QA"
QA_VALUE = "1"
CONTACT = "contact@neomorphic.io"
LINE_WARN = 6500
LINE_LIMIT = 8190
TARGET_FRICTION = 15
UNITS_FLOOR = 280
V1_UNITS_RECORDS = 260
V1_FETCHED_AT = "2026-12-03T01:53:27Z"
V1_SOURCE = "experiments/cold-agent-funnel-v1/BASELINE-20261202.md"
MAX_BODY = 8_000_000
MAX_REDIRECTS = 5
KNOWLEDGE_PAGE_CAP = 20
BULK_BYTES = 100_000
ALLOWED_METHODS = ("GET", "HEAD", "OPTIONS")
BASELINE_LABEL = "2026-12-02"
RETRY_STATUSES = (403, 429, 503)
LOGICAL_ERRORS = (
    "URL is outside",
    "redirect outside",
    "redirect loop",
    "redirect cap",
    "invalid redirect",
)

PAYMENT_NAME = "PAYMENT-REQUIRED"
EXPOSE_REQUIRED = ("PAYMENT-REQUIRED", "PAYMENT-RESPONSE")
ALLOW_REQUIRED = "PAYMENT-SIGNATURE"
SOURCE_REPO = "epistemedeus/x402-data-gateway-skills"
TELEMETRY_SCHEMA = "neomorphic.lab.demand-telemetry.summary.v1"
SERVER_SCHEMA = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
GLAMA_SCHEMA = "https://glama.ai/mcp/schemas/server.json"
ACP_COMMAND = "python3 actions/acp-feed-lint/acp_feed_lint.py --file feed.jsonl --json"
REGISTRY_COMMAND = "python3 actions/mcp-registry-lint/mcp_registry_lint.py"
DESCRIPTION_MAX = 100

MERGED_SKILLS = (
    "a2a-card-lint",
    "acp-feed-lint",
    "agent-storefront-lint",
    "mcp-registry-lint",
    "mcp-wire-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
)
SEED_ACTION = "npx skills add epistemedeus/x402-data-gateway-skills --all --yes"

V1_FRICTION = {
    "p1": 66,
    "p2": 16,
    "p3": 12,
    "p4": 48,
    "p5": 6,
    "p6": 26,
}


def github_raw(path: str) -> str:
    return "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/" + path.lstrip("/")


def download_url(skill: str) -> str:
    return "https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/" + skill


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
    "lab_auth": "https://neomorphic.io/lab/AUTH.md",
    "lab_billing": "https://neomorphic.io/lab/BILLING.md",
    "github_readme": github_raw("README.md"),
    "github_action": github_raw("actions/mcp-wire-check/README.md"),
    "github_skill": github_raw("skills/mcp-wire-check/SKILL.md"),
    "github_auth": github_raw("templates/agent-storefront/AUTH.md"),
    "github_billing": github_raw("templates/agent-storefront/BILLING.md"),
    "acp_readme": github_raw("actions/acp-feed-lint/README.md"),
    "acp_action": github_raw("actions/acp-feed-lint/action.yml"),
    "acp_skill": github_raw("skills/acp-feed-lint/SKILL.md"),
    "registry_readme": github_raw("actions/mcp-registry-lint/README.md"),
    "registry_action": github_raw("actions/mcp-registry-lint/action.yml"),
    "registry_skill": github_raw("skills/mcp-registry-lint/SKILL.md"),
    "server_json": github_raw("templates/mcp-registry/server.json"),
    "glama_json": github_raw("templates/mcp-registry/glama.json"),
    "x402": "https://agents.samedaydesk.com/.well-known/x402",
    "ein_card": "https://ein.llc/.well-known/agent-card.json",
    "desk_card": "https://samedaydesk.com/.well-known/agent-card.json",
    "ein_legacy_card": "https://ein.llc/.well-known/agent.json",
    "desk_legacy_card": "https://samedaydesk.com/.well-known/agent.json",
    "ein_skill": "https://ein.llc/skill.md",
    "ein_start": "https://ein.llc/start.md",
    "ein_llms": "https://ein.llc/llms.txt",
    "ein_catalog": "https://ein.llc/api/v1/service-catalog",
    "ein_mcp": "https://ein.llc/mcp",
    "skills_search": "https://skills.sh/api/search?owner=epistemedeus",
    "badge": "https://api.neomorphic.io/api/lab/v1/badge.svg?experiment=doctor",
    "telemetry": "https://api.neomorphic.io/api/lab/v1/telemetry/summary",
}

VETTED_HOSTS = frozenset({
    "neomorphic.io",
    "api.neomorphic.io",
    "samedaydesk.com",
    "agents.samedaydesk.com",
    "ein.llc",
    "github.com",
    "raw.githubusercontent.com",
    "skills.sh",
    "www.skills.sh",
})
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}
SAFE_QUERY_KEYS = {
    "experiment", "owner", "limit", "q", "method", "origin",
    "requireBazaar", "requiredPaths", "route",
}
REPORT_URL_RE = re.compile(r"https?://[^\s<>\"']+")
PAYMENT_ADDRESS_RE = re.compile(r"(?:0x[0-9a-fA-F]{40}|[1-9A-HJ-NP-Za-km-z]{32,44})")


def _check_url_map() -> None:
    for key, url in URL.items():
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.hostname not in VETTED_HOSTS or parts.username is not None:
            raise RuntimeError(f"URL map left the vetted set: {key}")
        pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        if any(name.lower() in CREDENTIAL_QUERY_KEYS for name, _ in pairs):
            raise RuntimeError(f"URL map contains a credential query: {key}")


_check_url_map()


def public_query(parts: urllib.parse.SplitResult) -> str:
    pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    if not pairs:
        return ""
    unsafe = [
        key for key, _ in pairs
        if key not in SAFE_QUERY_KEYS or key.lower() in CREDENTIAL_QUERY_KEYS
    ]
    if not unsafe:
        return parts.query
    kept = [
        (key, value) for key, value in pairs
        if key in SAFE_QUERY_KEYS and key.lower() not in CREDENTIAL_QUERY_KEYS
    ]
    return urllib.parse.urlencode(kept)


def public_url(url: str) -> str:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return "[invalid URL]"
    host = parts.hostname
    if host not in VETTED_HOSTS and host not in {"127.0.0.1", "::1"}:
        return "[outside benchmark URL]"
    if parts.username is not None:
        return "[outside benchmark URL]"
    netloc = host or ""
    if parts.port:
        netloc = f"{netloc}:{parts.port}"
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, public_query(parts), ""))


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
    "units_shortfall": (6, 6),
    "live_storefront_missing": (10, 20),
    "sample_command_missing": (10, 10),
    "lint_command_missing": (8, 8),
    "registry_not_ready": (8, 8),
    "skills_sh_unseeded": (14, 14),
    "skills_sh_visibility_gap": (2, 14),
    "skills_sh_download_missing": (2, 14),
    "privacy_flag": (12, 12),
    "qa_excluded_not_incrementing": (8, 8),
    "badge_not_svg": (10, 10),
    "telemetry_shape": (8, 8),
}

FIX_RANK = {
    "skills_sh_unseeded": 100,
    "skills_sh_visibility_gap": 99,
    "privacy_flag": 98,
    "sha_mismatch": 97,
    "header_overflow": 96,
    "expected_402_missing": 95,
    "payment_required_undecodable": 94,
    "payment_required_absent": 93,
    "http_404": 92,
    "knowledge_primary_404": 90,
    "cors_expose_missing": 89,
    "discovery_miss": 88,
    "card_not_live": 87,
    "live_storefront_missing": 86,
    "sample_command_missing": 85,
    "badge_not_svg": 84,
    "skills_sh_download_missing": 83,
    "telemetry_shape": 82,
    "post_route_get_404": 80,
    "pagination_broken": 79,
    "pagination_field_mismatch": 78,
    "header_warn": 76,
    "post_route_get_405": 74,
    "registry_not_ready": 72,
    "escalation_not_linked": 70,
    "audit_not_named_in_start": 68,
    "large_fetch": 66,
    "placeholder_template": 64,
    "qa_excluded_not_incrementing": 63,
    "example_url_absent": 62,
    "rules_not_on_landing": 60,
    "lint_command_missing": 59,
    "units_shortfall": 58,
    "knowledge_fallback": 56,
    "first_value_missed": 54,
    "preflight_allow_missing": 52,
    "pricing_unclear": 50,
    "flow_unclear": 48,
    "no_machine_next_action": 46,
    "catalog_unreadable": 44,
    "shim_link_missing": 42,
    "sha_unpublished": 40,
    "sha_sources_disagree": 38,
    "http_405": 36,
    "http_5xx": 34,
    "http_4xx": 32,
    "options_not_2xx": 30,
    "head_status_drift": 28,
    "catalog_shape": 26,
    "llms_missing_h1": 24,
    "transport_error": 22,
    "body_truncated": 20,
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


class PartialReport(Exception):
    """Raised when a report is missing a persona or otherwise must not be saved."""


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


def clean_notes(value):
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, list):
        return [clean_notes(item) for item in value]
    if isinstance(value, dict):
        return {key: clean_notes(item) for key, item in value.items()}
    return value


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
    for item in defects:
        points, cap = WEIGHTS[item["code"]]
        already = used.get(item["code"], 0)
        added = max(0, min(points, cap - already))
        used[item["code"]] = already + added
        item["points"] = added
    uncapped = sum(item["points"] for item in defects)
    return min(100, uncapped), uncapped


def defect(code: str, url: str, step: str, detail: str) -> dict:
    return {
        "code": code,
        "url": url,
        "step": step,
        "detail": scrub(detail, 500),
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
    retried: bool = False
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
            "content_type": self.content_type.split(";", 1)[0].strip() if self.content_type else None,
            "body_bytes": self.body_bytes,
            "header_block_bytes": self.header_block_bytes,
            "longest_header_line": self.longest_header_line,
            "elapsed_ms": self.elapsed_ms,
            "truncated": self.truncated,
            "sha256": hashlib.sha256(self.body).hexdigest() if self.body else None,
        }
        if self.retried:
            item["retried"] = True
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
    """Read-only HTTP client. Public https URLs can be replayed at a mock origin."""

    def __init__(self, mock_origin: str | None = None, timeout: float = 40.0, pace: float = 0.0, retry_wait: float = 0.0):
        self.mock_origin = mock_origin.rstrip("/") if mock_origin else None
        if self.mock_origin:
            mock = urllib.parse.urlsplit(self.mock_origin)
            if (mock.scheme != "http" or mock.hostname not in {"127.0.0.1", "::1"} or not mock.port
                    or mock.username is not None or mock.path or mock.query or mock.fragment):
                raise ValueError("Mock origin must be a bare HTTP loopback origin with a port.")
        if not math.isfinite(timeout) or not 0 < timeout <= 120:
            raise ValueError("Timeout must be positive and at most 120 seconds.")
        if not math.isfinite(pace) or pace < 0 or pace > 2:
            raise ValueError("Pace must be from 0 to 2 seconds.")
        if not math.isfinite(retry_wait) or retry_wait < 0 or retry_wait > 5:
            raise ValueError("Retry wait must be from 0 to 5 seconds.")
        self.timeout = timeout
        self.pace = pace
        self.retry_wait = retry_wait
        self.methods_used: list[str] = []
        self._ssl = ssl.create_default_context()

    def fetch(self, method: str, url: str, step: str) -> list[Hop]:
        hops = self._chain(method, url, step)
        last = hops[-1] if hops else None
        if last and self._should_retry(last):
            if self.retry_wait:
                time.sleep(self.retry_wait)
            more = self._chain(method, url, step + " retry")
            if more:
                more[-1].retried = True
                hops.extend(more)
        return hops

    def _should_retry(self, hop: Hop) -> bool:
        if hop.status in RETRY_STATUSES:
            return True
        if hop.status is None and hop.error and not hop.error.startswith(LOGICAL_ERRORS):
            return True
        return False

    def _chain(self, method: str, url: str, step: str) -> list[Hop]:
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
            if parts.scheme == "https" and parts.hostname in VETTED_HOSTS and parts.port in (None, 443):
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
        if self.pace:
            time.sleep(self.pace)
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
        return defect("body_truncated", hop.url, hop.step, "response body hit the 8000000 byte read cap and was discarded")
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
        "within_pass_line": True,
        "pass_line_bytes": LINE_WARN,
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
                    field_value = first.get(key)
                    if key == "amount" and isinstance(field_value, (int, str)) and re.fullmatch(r"[0-9]{1,50}", str(field_value)):
                        measurement[dest] = field_value
                    elif isinstance(field_value, str) and (
                        (key in ("asset", "payTo") and PAYMENT_ADDRESS_RE.fullmatch(field_value))
                        or (key == "network" and re.fullmatch(r"[a-z0-9-]{3,8}:[a-zA-Z0-9_-]{1,32}", field_value))
                    ):
                        measurement[dest] = field_value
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
    measurement["within_pass_line"] = measurement["band"] == "ok"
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
                f"The wave 13 pass line is {LINE_WARN}. Overflow is greater than {LINE_LIMIT}."
            ),
        ))
    elif measurement["band"] == "warn":
        found.append(defect(
            "header_warn",
            hop.url,
            hop.step,
            (
                f"a measured header size is above the {LINE_WARN} byte pass line and at or under {LINE_LIMIT}. "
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
        self.notes = clean_notes(self.notes)
        return {
            "id": self.persona_id,
            "title": self.title,
            "goal": self.goal,
            "friction_score": score,
            "friction_uncapped": uncapped,
            "target_friction": TARGET_FRICTION,
            "under_15_target": score < TARGET_FRICTION,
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
            "aborted": False,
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


def on_vetted_host(url: str) -> bool:
    try:
        return urllib.parse.urlsplit(url).hostname in VETTED_HOSTS
    except ValueError:
        return False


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
            if cleaned not in found and on_vetted_host(cleaned):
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
            if path.rstrip("/").endswith("mcp") and cleaned not in found and on_vetted_host(cleaned):
                found.append(cleaned)
    return found[:2]


def openapi_targets(text: str) -> list[str]:
    found = []
    for url in URL_RE.findall(text):
        cleaned = clean_url(url)
        if urllib.parse.urlsplit(cleaned).path.endswith("openapi.json") and cleaned not in found and on_vetted_host(cleaned):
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
        "Discover the lab doctor, verify the shim, query Commons units, then open the escalation note.",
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
    result.notes["units_records"] = len(records)
    result.notes["units_floor"] = UNITS_FLOOR
    result.notes["v1_units_records"] = V1_UNITS_RECORDS
    if units.status == 200 and payload is None:
        result.defects.append(defect("catalog_unreadable", URL["units"], "query commons units", "units.json was not JSON"))
    elif units.status == 200 and not records:
        result.defects.append(defect("catalog_shape", URL["units"], "query commons units", "units.json has no data array"))
    elif units.status == 200 and len(records) < UNITS_FLOOR:
        result.defects.append(defect(
            "units_shortfall",
            URL["units"],
            "query commons units",
            f"units.json has {len(records)} records. The post-deploy floor measured for this wave is {UNITS_FLOOR}.",
        ))
    hits = matching_units(records)
    result.notes["unit_hits"] = hits
    shim_text = shim.text() if shim.status == 200 else ""
    for name, knowledge_url in assigned_knowledge(shim_text).items():
        if not on_vetted_host(knowledge_url):
            result.notes.setdefault("skipped_outside_origin", []).append(knowledge_url)
            continue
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
        if not on_vetted_host(endpoint):
            result.notes.setdefault("skipped_outside_origin", []).append(endpoint)
            continue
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
            "url": public_url(current),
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
    result.notes["skill_mentions_nextCursor"] = "nextCursor" in joined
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
        "Read the lab builder pages, the live lab AUTH.md and BILLING.md, and the public storefront templates.",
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
            if not on_vetted_host(endpoint):
                result.notes.setdefault("skipped_outside_origin", []).append(endpoint)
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
    live_status = {}
    for key, step in (("lab_auth", "fetch live lab AUTH.md"), ("lab_billing", "fetch live lab BILLING.md")):
        hop = result.extend(client.fetch("GET", URL[key], step))
        live_status[key] = hop.status
        if hop.status is None or hop.truncated:
            absorb_status(result, hop)
            continue
        if hop.status != 200:
            result.defects.append(defect(
                "live_storefront_missing",
                URL[key],
                step,
                f"GET returned {hop.status}. The post-deploy lab document is {URL[key]}.",
            ))
            continue
        if result.first_value is None:
            result.mark(f"live lab document {URL[key]} returned 200")
        if "{{" in hop.text():
            placeholder_hits.append(URL[key])
    result.notes["lab_auth_status"] = live_status.get("lab_auth")
    result.notes["lab_billing_status"] = live_status.get("lab_billing")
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
        "Read start.md, open the x402 catalog, and run an unpaid GET preflight that must stay at or under 6500 bytes and expose the payment headers.",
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
    if not on_vetted_host(example):
        result.defects.append(defect(
            "example_url_absent",
            catalog_url,
            "read x402 catalog",
            "catalog exampleUrl is outside the vetted origins. The harness did not fetch it and did not invent a replacement.",
        ))
        return result.finish()
    challenge = result.extend(client.fetch("GET", example, "unpaid seller-integrity-audit GET"))
    if challenge.status is None:
        absorb_status(result, challenge)
        measurement = {"status": None, "decoded": False, "band": "ok", "within_pass_line": False}
    else:
        measurement = measure_challenge(challenge)
        result.defects.extend(challenge_defects(challenge, measurement, expect_402=True))
        if challenge.status == 402 and measurement["decoded"] and measurement["band"] == "ok":
            result.mark("unpaid GET returned a decodable 402 challenge at or under 6500 bytes")
        elif challenge.status == 402 and measurement["decoded"]:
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
    result.notes["head_header_block_bytes"] = head.header_block_bytes
    result.notes["options_status"] = options.status
    return result.finish()


def persona_founder(client: Client) -> dict:
    result = PersonaResult(
        "p6",
        "International founder and agent",
        "Read the EIN.LLC skill, start file, and agent card, then GET the documented MCP URL.",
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
                if hop.status is None or (hop.status is not None and hop.status >= 500):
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
    if URL["ein_mcp"] not in extra_seen:
        extra_seen.add(URL["ein_mcp"])
        hop = result.extend(client.fetch("GET", URL["ein_mcp"], "probe documented MCP URL with GET"))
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


def persona_merchant(client: Client) -> dict:
    result = PersonaResult(
        "p7",
        "Shopify and ChatGPT default-on merchant",
        "Discover acp-feed-lint on public main, check the sample feed command, and follow the escalation path to start.md.",
        started=time.perf_counter(),
    )
    bodies = []
    for key, step in (
        ("acp_readme", "fetch acp-feed-lint action README"),
        ("acp_action", "fetch acp-feed-lint action manifest"),
        ("acp_skill", "fetch acp-feed-lint skill"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status == 200:
            bodies.append(hop.text())
    blob = "\n".join(bodies)
    command_found = ACP_COMMAND in blob
    linked = URL["escalation"] in blob
    result.notes["sample_command_found"] = command_found
    result.notes["escalation_linked"] = linked
    result.notes["sample_command"] = ACP_COMMAND
    if bodies and command_found:
        result.mark("acp-feed-lint documents name the sample feed command")
    if bodies and not command_found:
        result.defects.append(defect(
            "sample_command_missing",
            URL["acp_skill"],
            "fetch acp-feed-lint skill",
            "The action README and the skill do not contain the sample command: " + ACP_COMMAND,
        ))
    if bodies and not linked:
        result.defects.append(defect(
            "escalation_not_linked",
            URL["acp_skill"],
            "fetch acp-feed-lint skill",
            "acp-feed-lint docs do not contain https://samedaydesk.com/start.md",
        ))
    escalation = result.extend(client.fetch("GET", URL["escalation"], "follow escalation start.md"))
    absorb_status(result, escalation)
    result.notes["start_status"] = escalation.status
    return result.finish()


def registry_issues(server_text: str, glama_text: str) -> list[str]:
    issues = []
    server = loads_json(server_text.encode("utf-8"))
    glama = loads_json(glama_text.encode("utf-8"))
    if not isinstance(server, dict):
        issues.append("server.json is not a JSON object")
        server = {}
    if not isinstance(glama, dict):
        issues.append("glama.json is not a JSON object")
        glama = {}
    if server:
        if server.get("$schema") != SERVER_SCHEMA:
            issues.append("server.json $schema is not the 2025-12-11 server schema")
        name = server.get("name")
        if not isinstance(name, str) or not name.strip():
            issues.append("server.json name is empty")
        description = server.get("description")
        if not isinstance(description, str) or not description.strip():
            issues.append("server.json description is empty")
        elif len(description) > DESCRIPTION_MAX:
            issues.append(f"server.json description is {len(description)} characters and the max is {DESCRIPTION_MAX}")
        version = server.get("version")
        if not isinstance(version, str) or not version.strip():
            issues.append("server.json version is empty")
        packages = server.get("packages") if isinstance(server.get("packages"), list) else []
        remotes = server.get("remotes") if isinstance(server.get("remotes"), list) else []
        has_transport = any(isinstance(item, dict) and isinstance(item.get("transport"), dict) and item["transport"].get("type") for item in packages)
        has_remote = any(isinstance(item, dict) and isinstance(item.get("url"), str) and item["url"].startswith("https://") for item in remotes)
        if not has_transport and not has_remote:
            issues.append("server.json has no package transport and no remote URL")
    if glama:
        if glama.get("$schema") != GLAMA_SCHEMA:
            issues.append("glama.json $schema is not the Glama server schema")
        maintainers = glama.get("maintainers")
        if not isinstance(maintainers, list) or not maintainers or not all(isinstance(item, str) and item.strip() for item in maintainers):
            issues.append("glama.json maintainers is empty")
    if "YOUR-" in server_text or "{{" in server_text:
        issues.append("server.json still contains placeholders")
    if "YOUR-" in glama_text or "{{" in glama_text:
        issues.append("glama.json still contains placeholders")
    return issues


def persona_registry(client: Client) -> dict:
    result = PersonaResult(
        "p8",
        "Official MCP registry publisher",
        "Discover mcp-registry-lint and the registry templates on public main, then check server.json and glama.json readiness.",
        started=time.perf_counter(),
    )
    bodies = []
    for key, step in (
        ("registry_readme", "fetch mcp-registry-lint action README"),
        ("registry_action", "fetch mcp-registry-lint action manifest"),
        ("registry_skill", "fetch mcp-registry-lint skill"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status == 200:
            bodies.append(hop.text())
    blob = "\n".join(bodies)
    command_found = REGISTRY_COMMAND in blob
    result.notes["lint_command_found"] = command_found
    if bodies and command_found:
        result.mark("mcp-registry-lint documents name the lint command")
    if bodies and not command_found:
        result.defects.append(defect(
            "lint_command_missing",
            URL["registry_skill"],
            "fetch mcp-registry-lint skill",
            "The registry skill and action README do not contain " + REGISTRY_COMMAND,
        ))
    server_hop = result.extend(client.fetch("GET", URL["server_json"], "fetch server.json template"))
    glama_hop = result.extend(client.fetch("GET", URL["glama_json"], "fetch glama.json template"))
    absorb_status(result, server_hop)
    absorb_status(result, glama_hop)
    if server_hop.status == 200 and glama_hop.status == 200:
        issues = registry_issues(server_hop.text(), glama_hop.text())
        result.notes["registry_issues"] = issues
        result.notes["registry_ready"] = not issues
        if issues:
            result.defects.append(defect(
                "registry_not_ready",
                URL["server_json"],
                "fetch server.json template",
                "server.json or glama.json is not publish-ready: " + "; ".join(issues),
            ))
        elif result.first_value is None:
            result.mark("server.json and glama.json are structurally ready")
    else:
        result.notes["registry_ready"] = False
        result.notes["registry_issues"] = ["template fetch did not return 200"]
    return result.finish()


def listed_merged_skills(payload) -> list[str]:
    if not isinstance(payload, dict):
        return []
    items = payload.get("skills")
    if not isinstance(items, list):
        return []
    found = []
    for item in items:
        if not isinstance(item, dict):
            continue
        skill_id = item.get("skillId") or item.get("name") or item.get("slug")
        source = item.get("source")
        if source not in (None, "", SOURCE_REPO):
            continue
        if skill_id in MERGED_SKILLS and skill_id not in found:
            found.append(skill_id)
    return found


def persona_skills_sh(client: Client) -> dict:
    result = PersonaResult(
        "p9",
        "External developer via skills.sh",
        "Check the owner search and the download URL for each of the 7 merged skills, and record the search-visibility gap.",
        started=time.perf_counter(),
    )
    search = result.extend(client.fetch("GET", URL["skills_search"], "search skills.sh by owner"))
    payload = loads_json(search.body) if search.status == 200 else None
    if search.status == 400:
        error_payload = loads_json(search.body) if search.body else None
        error_text = ""
        if isinstance(error_payload, dict) and isinstance(error_payload.get("error"), str):
            error_text = error_payload["error"]
        result.notes["search_error"] = error_text or "owner search returned 400"
    elif search.status != 200:
        absorb_status(result, search)
    listed = listed_merged_skills(payload)
    result.notes["search_status"] = search.status
    result.notes["listed_skills"] = listed
    result.notes["listed_count"] = len(listed)
    result.notes["merged_skills"] = list(MERGED_SKILLS)
    result.notes["search_visibility_gap"] = len(MERGED_SKILLS) - len(listed)
    downloads = []
    for skill in MERGED_SKILLS:
        url = download_url(skill)
        hop = result.extend(client.fetch("GET", url, f"download {skill}"))
        downloads.append({"skill": skill, "status": hop.status, "url": url})
        if hop.status != 200:
            result.defects.append(defect(
                "skills_sh_download_missing",
                url,
                f"download {skill}",
                f"GET returned {hop.status}. The merged skill {skill} is not downloadable from skills.sh.",
            ))
    result.notes["downloads"] = downloads
    missing = [skill for skill in MERGED_SKILLS if skill not in listed]
    result.notes["missing_from_search"] = missing
    if len(listed) == 0:
        status_note = f" Search status was {search.status}."
        result.defects.append(defect(
            "skills_sh_unseeded",
            URL["skills_search"],
            "search skills.sh by owner",
            (
                f"Owner search listed 0 of {len(MERGED_SKILLS)} merged skills ({', '.join(MERGED_SKILLS)})."
                f"{status_note} The deterministic seed action is: {SEED_ACTION}. "
                "This harness does not run that command."
            ),
        ))
        result.notes["seed_action"] = SEED_ACTION
        result.notes["seed_flagged"] = True
    elif missing:
        for skill in missing:
            result.defects.append(defect(
                "skills_sh_visibility_gap",
                URL["skills_search"],
                "search skills.sh by owner",
                f"{skill} is one of the 7 merged skills and the owner search did not list it. Gap is {len(missing)}.",
            ))
        result.notes["seed_action"] = SEED_ACTION
        result.notes["seed_flagged"] = False
    else:
        result.notes["seed_flagged"] = False
    result.mark("recorded the owner search status and the 7 download statuses")
    return result.finish()


def summary_view(hop: Hop) -> dict | None:
    if hop.status != 200:
        return None
    payload = loads_json(hop.body)
    if not isinstance(payload, dict):
        return None
    privacy = payload.get("privacy") if isinstance(payload.get("privacy"), dict) else {}
    count = payload.get("qaExcludedCount")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        count = None
    return {
        "schema": payload.get("schema"),
        "qaExcludedCount": count,
        "piiStored": privacy.get("piiStored", payload.get("piiStored")),
        "rawIpStored": privacy.get("rawIpStored", payload.get("rawIpStored")),
    }


def is_svg(hop: Hop) -> bool:
    if hop.status != 200 or not hop.body or hop.truncated:
        return False
    ctype = (hop.content_type or "").split(";", 1)[0].strip().lower()
    body = hop.body.lstrip()
    looks_like = body.startswith(b"<svg") or body.startswith(b"<?xml") or b"<svg" in body[:200]
    return ctype == "image/svg+xml" and looks_like and b"</svg>" in hop.body


def persona_badge(client: Client) -> dict:
    result = PersonaResult(
        "p10",
        "Live badge and telemetry consumer",
        "Fetch the doctor badge and the telemetry summary, and check SVG, privacy flags, and qaExcludedCount.",
        started=time.perf_counter(),
    )
    before = result.extend(client.fetch("GET", URL["telemetry"], "read telemetry summary before"))
    badge = result.extend(client.fetch("GET", URL["badge"], "fetch doctor badge svg"))
    after = result.extend(client.fetch("GET", URL["telemetry"], "read telemetry summary after"))
    before_view = summary_view(before)
    after_view = summary_view(after)
    svg = is_svg(badge)
    result.notes["badge_status"] = badge.status
    result.notes["badge_content_type"] = (badge.content_type or "").split(";", 1)[0].strip() if badge.content_type else None
    result.notes["svg"] = svg
    result.notes["telemetry_before_status"] = before.status
    result.notes["telemetry_after_status"] = after.status
    if badge.status != 200:
        absorb_status(result, badge)
    elif not svg:
        result.defects.append(defect(
            "badge_not_svg",
            URL["badge"],
            "fetch doctor badge svg",
            "badge GET returned 200 and the body is not an image/svg+xml document with an svg element",
        ))
    else:
        result.mark("doctor badge returned an SVG")
    for hop, view, step in (
        (before, before_view, "read telemetry summary before"),
        (after, after_view, "read telemetry summary after"),
    ):
        if hop.status != 200:
            absorb_status(result, hop)
            continue
        if view is None or view.get("schema") != TELEMETRY_SCHEMA:
            result.defects.append(defect(
                "telemetry_shape",
                URL["telemetry"],
                step,
                "telemetry summary was not the demand telemetry schema",
            ))
    privacy_source = before_view or after_view
    if privacy_source is not None:
        result.notes["piiStored"] = privacy_source.get("piiStored")
        result.notes["rawIpStored"] = privacy_source.get("rawIpStored")
        if privacy_source.get("piiStored") is not False or privacy_source.get("rawIpStored") is not False:
            result.defects.append(defect(
                "privacy_flag",
                URL["telemetry"],
                "read telemetry summary before",
                "piiStored and rawIpStored must both be false. "
                f"piiStored is {privacy_source.get('piiStored')}. rawIpStored is {privacy_source.get('rawIpStored')}.",
            ))
    before_count = None if before_view is None else before_view.get("qaExcludedCount")
    after_count = None if after_view is None else after_view.get("qaExcludedCount")
    result.notes["qa_excluded_before"] = before_count
    result.notes["qa_excluded_after"] = after_count
    if isinstance(before_count, int) and isinstance(after_count, int):
        result.notes["qa_excluded_incremented"] = after_count > before_count
        if after_count <= before_count:
            result.defects.append(defect(
                "qa_excluded_not_incrementing",
                URL["telemetry"],
                "read telemetry summary after",
                f"qaExcludedCount moved from {before_count} to {after_count}. A QA read should increase it.",
            ))
    elif before.status == 200 and after.status == 200:
        result.notes["qa_excluded_incremented"] = False
        result.defects.append(defect(
            "qa_excluded_not_incrementing",
            URL["telemetry"],
            "read telemetry summary after",
            "qaExcludedCount was absent on a 200 summary",
        ))
    else:
        result.notes["qa_excluded_incremented"] = False
    return result.finish()


PERSONAS: tuple[tuple[str, Callable[[Client], dict]], ...] = (
    ("p1", persona_seller),
    ("p2", persona_mcp),
    ("p3", persona_a2a),
    ("p4", persona_storefront),
    ("p5", persona_buyer),
    ("p6", persona_founder),
    ("p7", persona_merchant),
    ("p8", persona_registry),
    ("p9", persona_skills_sh),
    ("p10", persona_badge),
)


def _urls_for(code: str, persona: dict) -> list[str]:
    found = []
    for item in persona["defects"]:
        if item["code"] == code and item.get("url") and item["url"] not in found:
            found.append(item["url"])
    return found


def _fix(code: str, personas: list[str], title: str, detail: str, rank: int | None = None) -> dict:
    return {
        "code": code,
        "rank_score": FIX_RANK.get(code, 10) if rank is None else rank,
        "personas": personas,
        "title": scrub(title, 180),
        "detail": scrub(detail, 900),
        "points_covered": 0,
    }


def build_fixes(personas: list[dict]) -> list[dict]:
    fixes = []
    by_id = {item["id"]: item for item in personas}

    def present(code: str) -> list[dict]:
        return [item for item in personas if any(defect_item["code"] == code for defect_item in item["defects"])]

    def owners(code: str) -> list[str]:
        return [item["id"] for item in present(code)]

    def evidence(code: str) -> str:
        found = []
        for persona in present(code):
            for item in persona["defects"]:
                if item["code"] == code:
                    found.append(item["detail"])
                    break
        return " Evidence: " + " ".join(found[:2]) if found else ""

    lab_404 = []
    for persona in present("http_404"):
        for url in _urls_for("http_404", persona):
            path = urllib.parse.urlsplit(url).path
            if path.startswith("/api/lab/v1/") and url not in lab_404:
                lab_404.append(url)
    p10 = by_id.get("p10") or {}
    badge_ok = (p10.get("notes") or {}).get("svg") is True and (p10.get("notes") or {}).get("badge_status") == 200
    if lab_404:
        sample = ", ".join(lab_404[:6])
        more = "" if len(lab_404) <= 6 else f" Plus {len(lab_404) - 6} more."
        badge_note = ""
        if badge_ok:
            badge_note = f" The live badge GET {URL['badge']} returned an SVG. Point the doctor and lab badge lines at that host."
        fixes.append(_fix(
            "http_404",
            [item["id"] for item in present("http_404") if any(urllib.parse.urlsplit(u).path.startswith("/api/lab/v1/") for u in _urls_for("http_404", item))],
            "Serve the lab endpoints the markdown already names, or point them at the host that answers.",
            f"GET returned 404 for advertised lab routes: {sample}.{more} A cold agent that follows API endpoint, MCP manifest, and badge lines stops there.{badge_note}",
            rank=92,
        ))
    other_urls = []
    other_personas = []
    for persona in present("http_404"):
        urls = [url for url in _urls_for("http_404", persona) if not urllib.parse.urlsplit(url).path.startswith("/api/lab/v1/")]
        if urls:
            other_personas.append(persona["id"])
            for url in urls:
                if url not in other_urls:
                    other_urls.append(url)
    if other_urls:
        fixes.append(_fix(
            "http_404",
            other_personas,
            "Repair or unlink the fetched URLs that returned 404.",
            "GET returned 404 for: " + ", ".join(other_urls[:8]),
            rank=40,
        ))
    download_misses = sum(
        1 for persona in personas for item in persona["defects"] if item["code"] == "skills_sh_download_missing"
    )
    gap_note = f" Download URLs returned non-200 for {download_misses} of {len(MERGED_SKILLS)} merged skills." if download_misses else ""
    statements = (
        (
            "skills_sh_unseeded",
            "Seed the 7 merged skills into skills.sh with the deterministic install command.",
            (
                f"Owner search listed 0 of {len(MERGED_SKILLS)} merged skills ({', '.join(MERGED_SKILLS)}). "
                f"The deterministic seed action is: {SEED_ACTION}. "
                "This harness does not run that command, does not install a package, and does not send a payment."
                + gap_note
            ),
        ),
        (
            "skills_sh_visibility_gap",
            "Close the skills.sh search gap for the merged skills that the owner search omitted.",
            (
                "The owner search listed only part of the 7 merged skills. "
                f"The deterministic seed action is: {SEED_ACTION}. "
                "This harness does not run that command."
                + gap_note
            ),
        ),
        (
            "skills_sh_download_missing",
            "Make each merged skill downloadable from skills.sh.",
            "A download URL for a merged skill did not return 200. After the seed action, each of the 7 download URLs should return the skill files.",
        ),
        (
            "knowledge_primary_404",
            "Point the doctor shim KNOWLEDGE_URL at the host that answers.",
            "The shim assigns KNOWLEDGE_URL and that GET returned 404. Keep the assignment on a URL whose first page returns 200, or start from units.json.",
        ),
        (
            "knowledge_fallback",
            "Restore https://api.neomorphic.io/api/v1/knowledge or document units.json as the only knowledge source.",
            "The knowledge GET returned 404. The harness recorded that status and continued with units.json.",
        ),
        (
            "discovery_miss",
            "Name a2a-card-lint on the lab index and the lab markdown.",
            "The lab fetch returned 200 and the body did not contain a2a-card-lint. Link the public skill path skills/a2a-card-lint/SKILL.md and one card URL that this run actually fetched.",
        ),
        (
            "card_not_live",
            "Publish a JSON agent card at the well-known path that returned a non-card.",
            "A fetched /.well-known/agent-card.json was not a JSON object with name and skills. The report status is the fetch status.",
        ),
        (
            "escalation_not_linked",
            "Put https://samedaydesk.com/start.md on the page that should hand the agent to SameDayDesk.",
            "The landing or skill text did not contain the escalation URL. This run still fetched that URL on its own later hop.",
        ),
        (
            "rules_not_on_landing",
            "State the 8190 byte rule and the expose-header names on the doctor page.",
            "The landing text did not state both 8190 and Access-Control-Expose-Headers. Put both next to the shim command.",
        ),
        (
            "pagination_field_mismatch",
            "Add nextCursor as an alias of next_cursor on the knowledge API.",
            "Knowledge page 1 returned next_cursor and Link rel=next, and it did not return nextCursor. The MCP wire skill tells a builder to follow nextCursor.",
        ),
        (
            "pagination_broken",
            "Make knowledge pagination stop on a stable cursor.",
            "A knowledge page repeated a cursor, disagreed with Link rel=next, or held a next cursor at the page cap.",
        ),
        (
            "audit_not_named_in_start",
            "Name the seller-integrity-audit example on start.md.",
            "start.md did not contain seller-integrity-audit. The unpaid example URL was found only inside the x402 catalog.",
        ),
        (
            "example_url_absent",
            "Publish the seller-integrity-audit exampleUrl in the x402 catalog.",
            "The catalog fetch did not contain a seller-integrity-audit exampleUrl on a vetted origin. The harness did not invent one and did not send a payment.",
        ),
        (
            "header_overflow",
            "Shorten the unpaid 402 challenge to the 6500 byte pass line.",
            f"The unpaid GET exceeded {LINE_LIMIT} bytes on the PAYMENT-REQUIRED value, the reconstructed line, a header line, or the header block. The wave 13 pass line is {LINE_WARN}.",
        ),
        (
            "header_warn",
            "Bring the unpaid 402 challenge to 6500 bytes or fewer.",
            f"A measured size was above {LINE_WARN} and at or under {LINE_LIMIT}. The wave 13 buyer check fails until every measured size is at or under {LINE_WARN}.",
        ),
        (
            "cors_expose_missing",
            "Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE on the 402.",
            "Access-Control-Expose-Headers did not name both PAYMENT-REQUIRED and PAYMENT-RESPONSE. A value of * does not pass.",
        ),
        (
            "expected_402_missing",
            "Return HTTP 402 from the published seller-integrity-audit example.",
            "The unpaid GET of the catalog exampleUrl was not HTTP 402. Do not send the buyer to a different invented checkout.",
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
            "A fetched storefront file still contains double-brace placeholders. A lab page that presents the file as a live storefront should point at a filled file instead.",
        ),
        (
            "live_storefront_missing",
            "Serve https://neomorphic.io/lab/AUTH.md and https://neomorphic.io/lab/BILLING.md with HTTP 200.",
            "The post-deploy lab documents were not HTTP 200 on this run.",
        ),
        (
            "post_route_get_404",
            "Answer GET on documented POST routes with 405 and the OpenAPI URL.",
            "GET of a URL the EIN document marks as POST returned 404. Return 405, Allow: POST, and a JSON body that links the fetched OpenAPI document.",
        ),
        (
            "post_route_get_405",
            "Return a GET tool index next to the MCP POST endpoint.",
            "GET of the documented MCP URL returned 405. Keep POST for the session, and add a GET JSON list of the tool names the start file already names.",
        ),
        (
            "pricing_unclear",
            "Put one USD amount in skill.md and one USD price object in the service catalog.",
            "The fetched EIN documents had no USD literal and no USD price object.",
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
            "The persona finished without the shim, a knowledge page, a live card, a decodable 402, a lint command, or a badge.",
        ),
        (
            "sample_command_missing",
            "Print the acp-feed-lint sample command in the action README and the skill.",
            "The sample command is " + ACP_COMMAND,
        ),
        (
            "lint_command_missing",
            "Print the mcp-registry-lint command in the action README and the skill.",
            "The command prefix is " + REGISTRY_COMMAND,
        ),
        (
            "registry_not_ready",
            "Replace YOUR- tokens in templates/mcp-registry/server.json and glama.json before publish.",
            "The public templates are starters. A publisher still has to replace placeholders, keep the description within 100 characters, and match the server and Glama schemas. This harness does not publish.",
        ),
        (
            "privacy_flag",
            "Keep piiStored and rawIpStored false on the telemetry summary.",
            "The summary must say both flags are false. A QA client sends X-Pilot-QA: 1 and must not be stored as a person or a raw IP.",
        ),
        (
            "qa_excluded_not_incrementing",
            "Increment qaExcludedCount when a request sends X-Pilot-QA: 1.",
            "Two summary reads with a badge read between them did not show a higher qaExcludedCount.",
        ),
        (
            "badge_not_svg",
            "Return image/svg+xml from the doctor badge URL.",
            "The badge URL is " + URL["badge"],
        ),
        (
            "telemetry_shape",
            "Return the demand telemetry summary schema with HTTP 200.",
            "The summary schema is " + TELEMETRY_SCHEMA,
        ),
        (
            "units_shortfall",
            "Keep the Commons units file at or above the post-deploy record floor.",
            f"The v1 baseline counted {V1_UNITS_RECORDS} records. This wave's floor is {UNITS_FLOOR}.",
        ),
    )
    present_codes = {item["code"] for persona in personas for item in persona["defects"]}
    for code, title, detail in statements:
        if code == "http_404":
            continue
        if code == "skills_sh_download_missing" and (
            "skills_sh_unseeded" in present_codes or "skills_sh_visibility_gap" in present_codes
        ):
            continue
        ids = owners(code)
        if not ids:
            continue
        fixes.append(_fix(code, ids, title, detail + evidence(code)))
    for item in fixes:
        item["points_covered"] = sum(
            defect_item["points"]
            for persona in personas
            if persona["id"] in item["personas"]
            for defect_item in persona["defects"]
            if defect_item["code"] == item["code"]
        )
    fixes.sort(key=lambda item: (-item["rank_score"], -item["points_covered"], item["code"], item["title"]))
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


def delta_text(value) -> str:
    if value is None:
        return "none"
    if value > 0:
        return f"+{value}"
    return str(value)


def yn(flag: bool) -> str:
    return "yes" if flag else "no"


def render_markdown(report: dict) -> str:
    lines = [
        "# Cold-agent funnel baseline v2 2026-12-02",
        "",
        f"Contact: {CONTACT}",
        "",
        "This file is the empirical output of `experiments/cold-agent-funnel-v2/run_funnel_v2.py`.",
        f"Fetches ran at {report['fetched_at']}. The file name keeps the requested baseline label {report['baseline_label']}.",
        "Every status and byte count comes from a read-only GET, HEAD, or OPTIONS sent with `X-Pilot-QA: 1`.",
        "Origins are the vetted Pilot, GitHub, and skills.sh hosts. No payment was sent. No POST was sent.",
        "Token estimates are ceil(body bytes / 4), not a model tokenizer count.",
        f"The wave 13 target is a friction score under {TARGET_FRICTION}.",
        f"P1 to P6 before scores are the #48 baseline in `{V1_SOURCE}`, fetched at {V1_FETCHED_AT}.",
        "Delta is v2 minus v1. A negative delta is lower friction.",
        "",
        "## Before and after, P1 to P6",
        "",
        "| Persona | v1 friction | v2 friction | Delta | Under 15 |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    by_id = {item["id"]: item for item in report["personas"]}
    for row in report.get("comparison") or []:
        lines.append(
            f"| {row['id']} | {row['before']} | {row['after']} | {delta_text(row['delta'])} | {yn(row['under_15_target'])} |"
        )
    p1 = by_id.get("p1") or {}
    units_now = (p1.get("notes") or {}).get("units_records")
    lines.extend([
        "",
        f"P1 commons units records: v1 baseline {V1_UNITS_RECORDS}, this run {units_now}.",
        "",
        "## New personas, P7 to P10",
        "",
        "| Persona | Friction | Under 15 | First value |",
        "| --- | ---: | --- | --- |",
    ])
    for pid in ("p7", "p8", "p9", "p10"):
        persona = by_id.get(pid)
        if persona is None:
            lines.append(f"| {pid} | not run |  |  |")
            continue
        lines.append(
            f"| {pid} | {persona['friction_score']} | {yn(persona['under_15_target'])} | {persona.get('first_value') or 'not reached'} |"
        )
    lines.extend([
        "",
        "## Top 10 remaining high-ROI conversion and visibility fixes",
        "",
        "Rank uses defect severity, then measured points, then how many personas share the fix.",
        "Conversion fixes repair a hop that stops the agent. Visibility fixes repair a missing public listing.",
        "",
    ])
    top = report.get("top_fixes") or []
    if not top:
        lines.append("No measured defect produced a fix.")
        lines.append("")
    else:
        lines.append(f"Ranked {report.get('fix_count', len(top))} measured fixes. Showing {len(top[:10])}.")
        lines.append("")
        for item in top[:10]:
            owners_text = ", ".join(item["personas"])
            lines.append(f"{item['rank']}. {item['title']} ({owners_text}, {item['code']})")
            lines.append("")
            lines.append(item["detail"])
            lines.append("")
    lines.extend([
        "## Score",
        "",
        "Friction starts at 0. Each defect code adds a fixed number of points up to a per-code cap. The persona score is that sum, capped at 100.",
        f"A persona meets the wave 13 target when the score is under {TARGET_FRICTION}.",
        f"A 402 on the unpaid seller challenge is not an error. The pass line is {LINE_WARN} bytes. Header warn is above {LINE_WARN} and at or under {LINE_LIMIT}. Header overflow is above {LINE_LIMIT}.",
        "A truncated body is discarded and does not count as a parsed document.",
        "",
    ])
    for persona in report["personas"]:
        lines.append(f"## {persona['id']}. {persona['title']}")
        lines.append("")
        lines.append(persona.get("goal") or "")
        lines.append("")
        before = persona.get("v1_friction_score")
        before_text = "none" if before is None else str(before)
        lines.append(
            f"Friction score: {persona['friction_score']}. v1 score: {before_text}. "
            f"Delta: {delta_text(persona.get('friction_delta'))}. Under 15: {yn(persona.get('under_15_target'))}."
        )
        ttfv = "not reached" if persona.get("time_to_first_value_ms") is None else f"{persona['time_to_first_value_ms']} ms"
        lines.append(f"Time to first value: {ttfv}")
        if persona.get("first_value"):
            lines.append(f"First value: {persona['first_value']}")
        lines.append(
            f"Body bytes: {persona['body_bytes']}. Header bytes: {persona['header_bytes']}. "
            f"Fetched bytes: {persona['fetched_bytes']}. Token estimate: {persona['token_estimate_body_div4']}."
        )
        lines.append("")
        lines.append("Steps: " + "; ".join(persona["steps"]) if persona.get("steps") else "Steps: none")
        lines.append("")
        lines.append("| Step | Method | Status | Body bytes | Header bytes | Elapsed ms | URL |")
        lines.append("| --- | --- | --- | ---: | ---: | ---: | --- |")
        for hop in persona.get("hops") or []:
            status = hop["status"] if hop["status"] is not None else hop.get("error", "error")
            lines.append(
                f"| {hop['step']} | {hop['method']} | {status} | {hop['body_bytes']} | "
                f"{hop['header_block_bytes']} | {hop['elapsed_ms']} | {hop['url']} |"
            )
        lines.append("")
        if persona.get("defects"):
            lines.append("Failures:")
            lines.append("")
            for item in persona["defects"]:
                where = item.get("url") or item.get("step")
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
    lines.extend([
        "## Safety",
        "",
        f"Methods used: {', '.join(report.get('methods_used') or [])}.",
        f"User-Agent: `{USER_AGENT}`.",
        "The client raises if asked to use any other method. It sends no request body and no payment header.",
        "A 403, 429, 503, or transport error is fetched once more. The later hop is the one that is scored.",
        "The report is not written when a persona is missing or a persona aborts.",
        f"Vetted hosts: {', '.join(report.get('vetted_hosts') or [])}.",
        "",
    ])
    text = "\n".join(lines).rstrip() + "\n"
    assert_public_copy(text)
    return text


def annotate(persona: dict) -> dict:
    persona_id = persona["id"]
    before = V1_FRICTION.get(persona_id)
    persona["v1_friction_score"] = before
    persona["friction_delta"] = None if before is None else persona["friction_score"] - before
    persona["target_friction"] = TARGET_FRICTION
    persona["under_15_target"] = persona["friction_score"] < TARGET_FRICTION
    return persona


def aborted_persona(persona_id: str, exc: Exception) -> dict:
    item = {
        "id": persona_id,
        "title": persona_id,
        "goal": "",
        "friction_score": 100,
        "friction_uncapped": 100,
        "target_friction": TARGET_FRICTION,
        "under_15_target": False,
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
        "aborted": True,
    }
    score, uncapped = score_defects(item["defects"])
    item["friction_score"] = score
    item["friction_uncapped"] = uncapped
    return annotate(item)


def run_benchmark(client_factory: Callable[[], Client], only: set[str] | None = None) -> dict:
    personas = []
    methods: list[str] = []
    reasons = []
    expected = [persona_id for persona_id, _ in PERSONAS]
    selected = [persona_id for persona_id in expected if not only or persona_id in only]
    if only and set(only) - set(expected):
        reasons.append("unknown persona id")
    for persona_id, function in PERSONAS:
        if only and persona_id not in only:
            continue
        client = client_factory()
        try:
            personas.append(annotate(function(client)))
        except MethodNotAllowed:
            raise
        except Exception as exc:
            personas.append(aborted_persona(persona_id, exc))
            reasons.append(f"{persona_id} aborted")
        methods.extend(client.methods_used)
    if selected != expected:
        reasons.append("persona subset is a partial report")
    if [item["id"] for item in personas] != selected:
        reasons.append("persona ids are not the requested set")
    if any(item.get("aborted") for item in personas):
        reasons.append("a persona aborted")
    method_set = set(methods)
    if methods and not method_set <= set(ALLOWED_METHODS):
        reasons.append("a method outside GET, HEAD, and OPTIONS was recorded")
    personas = report_safe(personas)
    fixes = build_fixes(personas)
    fixes = report_safe(fixes)
    for persona in personas:
        persona["fixes"] = persona_fixes(fixes, persona["id"])
    comparison = []
    for persona in personas:
        if persona["id"] not in V1_FRICTION:
            continue
        comparison.append({
            "id": persona["id"],
            "title": persona["title"],
            "before": persona["v1_friction_score"],
            "after": persona["friction_score"],
            "delta": persona["friction_delta"],
            "under_15_target": persona["under_15_target"],
        })
    complete = not reasons and [item["id"] for item in personas] == expected
    report = {
        "harness": "cold-agent-funnel-v2",
        "rubric": "wave-13-under-15",
        "contact": CONTACT,
        "baseline_label": BASELINE_LABEL,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "v1_source": V1_SOURCE,
        "v1_fetched_at": V1_FETCHED_AT,
        "user_agent": USER_AGENT,
        "qa_header": {QA_HEADER: QA_VALUE},
        "methods_allowed": list(ALLOWED_METHODS),
        "methods_used": sorted(method_set),
        "payment_attempted": False,
        "request_body_sent": False,
        "network_write": False,
        "complete": complete,
        "incomplete_reason": "; ".join(reasons),
        "vetted_hosts": sorted(VETTED_HOSTS),
        "thresholds": {
            "header_pass_bytes": LINE_WARN,
            "header_overflow_bytes": LINE_LIMIT,
            "bulk_bytes": BULK_BYTES,
            "units_floor": UNITS_FLOOR,
            "v1_units_records": V1_UNITS_RECORDS,
            "target_friction": TARGET_FRICTION,
        },
        "token_estimate": "ceil(body bytes / 4)",
        "comparison": comparison,
        "personas": personas,
        "fix_count": len(fixes),
        "top_fixes": fixes[:10],
    }
    encoded = json.dumps(report, indent=2, sort_keys=True)
    assert_public_copy(encoded)
    return json.loads(encoded)


def assert_complete(report: dict) -> None:
    reasons = []
    if report.get("complete") is not True:
        reasons.append(report.get("incomplete_reason") or "complete flag is false")
    ids = [item.get("id") for item in report.get("personas") or []]
    if ids != [f"p{index}" for index in range(1, 11)]:
        reasons.append("persona ids are not p1 through p10")
    if report.get("payment_attempted") is not False:
        reasons.append("payment flag is set")
    if report.get("network_write") is not False:
        reasons.append("network write flag is set")
    if report.get("request_body_sent") is not False:
        reasons.append("request body flag is set")
    methods = set(report.get("methods_used") or [])
    if not methods or not methods <= set(ALLOWED_METHODS):
        reasons.append("methods are outside GET, HEAD, and OPTIONS")
    if any(item.get("aborted") for item in report.get("personas") or []):
        reasons.append("a persona aborted")
    if reasons:
        raise PartialReport("; ".join(reasons))


def atomic_write(path: str, text: str) -> None:
    parent = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp = tempfile.mkstemp(prefix=".partial-", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def write_report(report: dict, json_out: str | None, md_out: str | None) -> None:
    assert_complete(report)
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    markdown = render_markdown(report)
    assert_public_copy(encoded)
    assert_public_copy(markdown)
    if json_out:
        atomic_write(json_out, encoded)
    if md_out:
        atomic_write(md_out, markdown)
    if not json_out and not md_out:
        sys.stdout.write(encoded)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the cold-agent 10-persona funnel benchmark. Read-only GET, HEAD, and OPTIONS."
    )
    parser.add_argument("--json-out", help="Write the JSON report to this path.")
    parser.add_argument("--md-out", help="Write the markdown report to this path.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--mock-origin", help="Rewrite public URLs onto this HTTP loopback origin.")
    source.add_argument("--live", action="store_true", help="Run the synthetic QA benchmark against vetted public origins.")
    parser.add_argument("--timeout", type=float, default=40.0, help="Per-request timeout in seconds.")
    parser.add_argument("--pace", type=float, default=None, help="Seconds to wait before each request. Live default is 0.08.")
    parser.add_argument("--only", action="append", default=[], help="Persona id to run, such as p1. Repeatable. A subset is a partial report and is not saved.")
    args = parser.parse_args(argv)
    pace = 0.08 if args.pace is None and args.live else (0.0 if args.pace is None else args.pace)
    retry_wait = 0.4 if args.live else 0.0
    only = set(args.only) if args.only else None
    try:
        Client(mock_origin=args.mock_origin, timeout=args.timeout, pace=pace, retry_wait=retry_wait)
    except ValueError as exc:
        parser.error(str(exc))
    try:
        report = run_benchmark(
            lambda: Client(mock_origin=args.mock_origin, timeout=args.timeout, pace=pace, retry_wait=retry_wait),
            only=only,
        )
    except MethodNotAllowed as exc:
        print(f"refusing method: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"benchmark aborted: {scrub(str(exc), 300)}", file=sys.stderr)
        return 3
    try:
        write_report(report, args.json_out, args.md_out)
    except PartialReport as exc:
        print(f"refusing partial report: {exc}", file=sys.stderr)
        return 3
    scores = ", ".join(
        f"{item['id']}={item['friction_score']} (delta {delta_text(item.get('friction_delta'))})"
        for item in report["personas"]
    )
    print(f"cold-agent-funnel-v2 {scores}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except MethodNotAllowed as exc:
        print(f"refusing method: {exc}", file=sys.stderr)
        raise SystemExit(2)
