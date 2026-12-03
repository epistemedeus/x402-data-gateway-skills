#!/usr/bin/env python3
"""Ten-persona cold-agent funnel benchmark, wave 16.

Stdlib only. Read-only GET, HEAD, and OPTIONS. Every request sends
X-Pilot-QA: 1 and a User-Agent that names contact@neomorphic.io.
The harness sends no payment, no request body, no POST, and no issue.

Static Lab HTTP status is never copied onto a House API twin. The
conformance-index twin is measured at its own URL. A task note names
neomorphic-io PR 572 as the pending deploy. This file does not fetch
that PR.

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
from pathlib import Path

USER_AGENT = "Pilot-ColdAgentBench/3.0 (contact@neomorphic.io)"
QA_HEADER = "X-Pilot-QA"
QA_VALUE = "1"
CONTACT = "contact@neomorphic.io"
LINE_WARN = 6500
LINE_LIMIT = 8190
TARGET_FRICTION = 15
SHARD_BUDGET = 100_000
BULK_BYTES = 100_000
MAX_BODY = 4_000_000
MAX_REDIRECTS = 5
EXACT_TOKEN_RULE = "v1.3"
SOURCE_REPO = "epistemedeus/x402-data-gateway-skills"
OWNER = "epistemedeus"
TELEMETRY_SCHEMA = "neomorphic.lab.demand-telemetry.summary.v1"
SERVER_SCHEMA = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
GLAMA_SCHEMA = "https://glama.ai/mcp/schemas/server.json"
ACP_COMMAND = "python3 actions/acp-feed-lint/acp_feed_lint.py --file feed.jsonl --json"
REGISTRY_COMMAND = "python3 actions/mcp-registry-lint/mcp_registry_lint.py"
DESCRIPTION_MAX = 100
PAYMENT_NAME = "PAYMENT-REQUIRED"
EXPOSE_REQUIRED = ("PAYMENT-REQUIRED", "PAYMENT-RESPONSE")
ALLOW_REQUIRED = "PAYMENT-SIGNATURE"
ALLOWED_METHODS = ("GET", "HEAD", "OPTIONS")
RETRY_STATUSES = (403, 429, 503)
V1_BASELINE = "experiments/cold-agent-funnel-v1/baseline-20261202.json"
V2_BASELINE = "experiments/cold-agent-funnel-v2/baseline-v2-20261202.json"
SCALE_NOTE = (
    "v1 and v2 friction scores are copied from the committed baseline files. "
    "v3 friction scores the wave 16 route in this file. "
    "A v3 score is not a rescore of the v2 hop list."
)
TWIN_NOTE = (
    "Static Lab status is never copied onto the House API twin. "
    "Deploy reference named by the task: neomorphic-io PR 572. "
    "This run did not fetch that PR. The House API status is the live GET."
)
SEED_NOTE = (
    "The deterministic seed command is npx skills add epistemedeus/x402-data-gateway-skills --all --yes. "
    "This harness does not run that command, does not install a package, and does not send a payment."
)

ACTION_SKILLS = (
    "a2a-card-lint",
    "acp-feed-lint",
    "agent-storefront-lint",
    "mcp-registry-lint",
    "mcp-wire-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
)

WEIGHTS = {
    "transport_error": (22, 44),
    "http_404": (12, 36),
    "http_405": (8, 24),
    "http_4xx": (10, 30),
    "http_5xx": (16, 32),
    "body_truncated": (10, 10),
    "static_lab_miss": (12, 24),
    "api_twin_not_200": (8, 16),
    "receipt_verifier_miss": (8, 8),
    "shard_missing": (12, 24),
    "shard_over_budget": (8, 16),
    "shard_not_json": (8, 8),
    "large_fetch": (4, 8),
    "mcp_manifest_miss": (10, 20),
    "start_md_miss": (8, 8),
    "knowledge_primary_404": (12, 12),
    "knowledge_fallback": (12, 12),
    "pagination_field_mismatch": (8, 8),
    "rules_not_on_landing": (6, 6),
    "escalation_not_linked": (8, 8),
    "sha_mismatch": (20, 20),
    "sha_unpublished": (10, 10),
    "sha_sources_disagree": (8, 8),
    "shim_link_missing": (8, 8),
    "discovery_miss": (12, 12),
    "card_not_live": (14, 28),
    "post_route_get_404": (10, 20),
    "post_route_get_405": (6, 12),
    "sample_command_missing": (10, 10),
    "lint_command_missing": (8, 8),
    "registry_not_ready": (8, 8),
    "placeholder_template": (8, 8),
    "skills_sh_unseeded": (14, 14),
    "expected_402_missing": (18, 18),
    "payment_required_absent": (16, 16),
    "payment_required_undecodable": (16, 16),
    "header_overflow": (16, 32),
    "header_warn": (6, 12),
    "cors_expose_missing": (10, 20),
    "options_not_2xx": (4, 8),
    "preflight_allow_missing": (8, 8),
    "head_status_drift": (4, 4),
    "example_url_absent": (16, 16),
    "audit_not_named_in_start": (6, 6),
    "catalog_unreadable": (10, 10),
    "privacy_flag": (12, 12),
    "badge_not_svg": (10, 10),
    "telemetry_shape": (8, 8),
    "qa_excluded_not_incrementing": (8, 8),
    "flow_unclear": (8, 8),
    "pricing_unclear": (8, 8),
    "llms_missing_h1": (4, 4),
    "no_machine_next_action": (8, 8),
    "first_value_missed": (12, 12),
    "live_storefront_missing": (10, 20),
    "status_copied_from_static": (20, 20),
}


def github_raw(path: str) -> str:
    return "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/" + path.lstrip("/")


def search_url(name: str) -> str:
    query = urllib.parse.urlencode((("q", name), ("owner", OWNER)))
    return "https://skills.sh/api/search?" + query


URL = {
    "doctor": "https://neomorphic.io/lab/doctor/",
    "doctor_md": "https://neomorphic.io/lab/doctor/index.md",
    "shim": "https://neomorphic.io/lab/shims/x402-doctor.py",
    "units": "https://neomorphic.io/commons/units.json",
    "units_x402": "https://neomorphic.io/commons/units-x402.json",
    "units_mcp": "https://neomorphic.io/commons/units-mcp.json",
    "units_a2a": "https://neomorphic.io/commons/units-a2a.json",
    "units_storefront": "https://neomorphic.io/commons/units-storefront.json",
    "knowledge": "https://api.neomorphic.io/api/v1/knowledge",
    "conformance_index": "https://neomorphic.io/lab/conformance-index/",
    "conformance_index_md": "https://neomorphic.io/lab/conformance-index/index.md",
    "conformance_api": "https://api.neomorphic.io/api/lab/v1/conformance-index",
    "receipt_verifier": "https://neomorphic.io/lab/receipt-verifier/",
    "receipt_verifier_md": "https://neomorphic.io/lab/receipt-verifier/index.md",
    "receipt_api": "https://api.neomorphic.io/api/lab/v1/receipt-verifier",
    "start": "https://samedaydesk.com/start.md",
    "desk_mcp": "https://samedaydesk.com/.well-known/mcp.json",
    "ein_mcp_json": "https://ein.llc/.well-known/mcp.json",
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
    "ein_openapi": "https://ein.llc/api/agent/v1/openapi.json",
    "ein_mcp": "https://ein.llc/mcp",
    "skills_owner": "https://skills.sh/api/search?owner=epistemedeus",
    "badge": "https://api.neomorphic.io/api/lab/v1/badge.svg?experiment=doctor",
    "telemetry": "https://api.neomorphic.io/api/lab/v1/telemetry/summary",
}

SPOTLIGHT = (
    ("static conformance index", URL["conformance_index"]),
    ("static conformance index markdown", URL["conformance_index_md"]),
    ("house API conformance index", URL["conformance_api"]),
    ("static receipt verifier", URL["receipt_verifier"]),
    ("house API receipt verifier", URL["receipt_api"]),
    ("units-x402.json", URL["units_x402"]),
    ("units-mcp.json", URL["units_mcp"]),
    ("units-a2a.json", URL["units_a2a"]),
    ("units-storefront.json", URL["units_storefront"]),
    ("samedaydesk mcp.json", URL["desk_mcp"]),
    ("samedaydesk start.md", URL["start"]),
    ("ein.llc mcp.json", URL["ein_mcp_json"]),
)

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
    "experiment", "owner", "limit", "q", "method", "origin", "cursor", "protocol", "host",
}
SKILL_ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,95}")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SHA_RE = re.compile(r"SHA-256\s*:?\s*(?:`|<code>)?\s*([a-fA-F0-9]{64})", re.I)
ASSIGN_RE = re.compile(
    r"^(KNOWLEDGE_URL|KNOWLEDGE_TWIN_URL)\s*=\s*\"(https://[^\"]+)\"",
    re.M,
)
USD_RE = re.compile(r"\b\d[\d,]*(?:\.\d+)?\s*USD\b")
PAYMENT_ADDRESS_RE = re.compile(r"(?:0x[0-9a-fA-F]{40}|[1-9A-HJ-NP-Za-km-z]{32,44})")
HREF_RE = re.compile(r'href="([^"]+)"')
BANNED_MAILBOX = "abuse" + "@"
STAMP_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def skill_names(root: Path | None = None) -> list[str]:
    base = (root or repo_root()) / "skills"
    names = []
    if not base.is_dir():
        return names
    for child in sorted(base.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            names.append(child.name)
    return names


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def scrub(text: str, limit: int | None = None) -> str:
    cleaned = (
        str(text)
        .replace("\u2014", " - ")
        .replace("\u2013", "-")
        .replace("\u00a0", " ")
        .replace("\u200b", "")
    )
    cleaned = cleaned.replace(BANNED_MAILBOX, "abuse ")

    def repl(match: re.Match) -> str:
        if match.group(0).lower() == CONTACT:
            return match.group(0)
        return "[contact omitted]"

    cleaned = EMAIL_RE.sub(repl, cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if limit is not None and len(cleaned) > limit:
        cleaned = cleaned[: limit - 3].rstrip() + "..."
    return cleaned


def scrub_tree(value):
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, list):
        return [scrub_tree(item) for item in value]
    if isinstance(value, dict):
        return {key: scrub_tree(item) for key, item in value.items()}
    return value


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
    if body_bytes <= 0:
        return 0
    return (body_bytes + 3) // 4


def over_shard_budget(body_bytes: int) -> bool:
    return body_bytes > SHARD_BUDGET


def query_tokens(value: str) -> tuple[str, ...]:
    return tuple(part for part in value.strip().lower().split("-") if part)


def exact_token_match(query_name: str, item: dict) -> bool:
    """v1.3 Exact Token Rule.

    A row counts only when source is this repository and skillId equals the
    query name. Hyphen-separated tokens must be the same sequence. A shared
    token, a substring, another source, or a default trending row does not count.
    """
    if not isinstance(item, dict) or not isinstance(query_name, str) or not query_name:
        return False
    if item.get("source") != SOURCE_REPO:
        return False
    skill_id = item.get("skillId")
    if not isinstance(skill_id, str) or skill_id != query_name:
        return False
    if query_tokens(skill_id) != query_tokens(query_name) or not query_tokens(query_name):
        return False
    name = item.get("name")
    if name is not None and name != query_name:
        return False
    return True


def install_count(value):
    if type(value) is int and value >= 0:
        return value
    return None


def select_exact_row(query_name: str, payload) -> dict | None:
    if not isinstance(payload, dict):
        return None
    items = payload.get("skills")
    if not isinstance(items, list):
        return None
    for item in items:
        if exact_token_match(query_name, item):
            return item
    return None


def discarded_ids(query_name: str, payload) -> list[str]:
    if not isinstance(payload, dict) or not isinstance(payload.get("skills"), list):
        return []
    found = []
    for item in payload["skills"]:
        if not isinstance(item, dict) or exact_token_match(query_name, item):
            continue
        skill_id = item.get("skillId")
        if isinstance(skill_id, str) and SKILL_ID_RE.fullmatch(skill_id):
            label = skill_id
        else:
            label = "[unusable id]"
        if label not in found:
            found.append(label)
        if len(found) >= 8:
            break
    return found


def classify_skill(name: str, row: dict | None) -> dict:
    installs = None
    if row is not None:
        installs = install_count(row.get("installs"))
    exact = row is not None
    if exact and installs == 1:
        group = "listed_seed"
    elif name in ACTION_SKILLS and (not exact or installs in (0, None)):
        group = "unseeded_action"
    else:
        group = "other"
    return {
        "skillId": name,
        "exact_match": exact,
        "installs": installs,
        "group": group,
        "source": SOURCE_REPO if exact else None,
        "action_skill": name in ACTION_SKILLS,
    }


def _check_url_map() -> None:
    for key, url in URL.items():
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.hostname not in VETTED_HOSTS or parts.username is not None:
            raise RuntimeError(f"URL map left the vetted set: {key}")
        pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        if any(name.lower() in CREDENTIAL_QUERY_KEYS for name, _ in pairs):
            raise RuntimeError(f"URL map contains a credential query: {key}")


_check_url_map()


def on_vetted_host(url: str) -> bool:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    return (
        parts.scheme == "https"
        and parts.hostname in VETTED_HOSTS
        and parts.username is None
        and parts.port in (None, 443)
    )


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
    netloc = host or ""
    if parts.port:
        netloc = f"{netloc}:{parts.port}"
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, public_query(parts), ""))


class MethodNotAllowed(Exception):
    """Raised when a caller asks for a method other than GET, HEAD, or OPTIONS."""


class PartialReport(Exception):
    """Raised when a report is missing a persona or must not be saved."""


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
    total += 2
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
    except (ValueError, RecursionError, UnicodeError):
        return None


def hop_sha256(hop: "Hop") -> str | None:
    if hop.truncated or hop.method == "HEAD" or hop.status is None:
        return None
    return hashlib.sha256(hop.body).hexdigest()


@dataclass
class Hop:
    step: str
    method: str
    url: str
    status: int | None
    requested_url: str = ""
    reason: str = ""
    content_type: str | None = None
    body: bytes = b""
    body_bytes: int = 0
    header_block_bytes: int = 0
    longest_header_line: int = 0
    elapsed_ms: int = 0
    fetched_at: str = ""
    response_date: str | None = None
    error: str | None = None
    truncated: bool = False
    redirect_to: str | None = None
    retried: bool = False
    pairs: list = field(default_factory=list)

    def text(self) -> str:
        return self.body.decode("utf-8", "replace")

    def header(self, name: str) -> str | None:
        return header_get(self.pairs, name)

    def to_public(self) -> dict:
        item = {
            "step": self.step,
            "method": self.method,
            "url": public_url(self.url),
            "requested_url": public_url(self.requested_url or self.url),
            "status": self.status,
            "content_type": self.content_type.split(";", 1)[0].strip() if self.content_type else None,
            "body_bytes": self.body_bytes,
            "header_block_bytes": self.header_block_bytes,
            "elapsed_ms": self.elapsed_ms,
            "fetched_at": self.fetched_at,
            "sha256": hop_sha256(self),
            "truncated": self.truncated,
        }
        if self.response_date:
            item["response_date"] = scrub(self.response_date, 80)
        if self.retried:
            item["retried"] = True
        if self.error:
            item["error"] = scrub(self.error, 240)
        if self.redirect_to:
            item["redirect_to"] = public_url(self.redirect_to)
        return item


class Client:
    """Read-only HTTP client. Public https URLs can be replayed at a mock origin."""

    def __init__(self, mock_origin: str | None = None, timeout: float = 40.0, pace: float = 0.0, retry_wait: float = 0.0):
        self.mock_origin = mock_origin.rstrip("/") if mock_origin else None
        if self.mock_origin:
            mock = urllib.parse.urlsplit(self.mock_origin)
            if (
                mock.scheme != "http"
                or mock.hostname not in {"127.0.0.1", "::1"}
                or not mock.port
                or mock.username is not None
                or mock.path
                or mock.query
                or mock.fragment
            ):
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
        method = method.upper()
        if method not in ALLOWED_METHODS:
            raise MethodNotAllowed(method)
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
        if hop.status is None and hop.error and not hop.error.startswith("URL is outside"):
            if hop.error not in {"redirect loop", "redirect cap", "invalid redirect URL"}:
                return not hop.error.startswith("redirect outside")
        return False

    def _chain(self, method: str, url: str, step: str) -> list[Hop]:
        hops: list[Hop] = []
        current = url
        seen: set[str] = set()
        for index in range(MAX_REDIRECTS + 1):
            if not self._allowed(current):
                hops.append(self._failed(method, current, url, step, "URL is outside the credential-free benchmark origins"))
                break
            if current in seen:
                hops.append(self._failed(method, current, url, step, "redirect loop"))
                break
            seen.add(current)
            hop = self._once(method, current, url, step if index == 0 else step + " redirect")
            hops.append(hop)
            if hop.status not in (301, 302, 303, 307, 308):
                break
            location = hop.header("location")
            if not location:
                break
            try:
                nxt = urllib.parse.urljoin(current, location.strip())
            except ValueError:
                hops.append(self._failed(method, current, url, step + " redirect", "invalid redirect URL"))
                break
            if not self._allowed(nxt):
                hops.append(self._failed(method, nxt, url, step + " redirect", "redirect outside the credential-free benchmark origins"))
                break
            hop.redirect_to = nxt
            current = nxt
            if index == MAX_REDIRECTS:
                hops.append(self._failed(method, current, url, step + " redirect", "redirect cap"))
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

    def _failed(self, method: str, url: str, requested: str, step: str, message: str) -> Hop:
        self.methods_used.append(method)
        return Hop(
            step=step,
            method=method,
            url=url,
            requested_url=requested,
            status=None,
            fetched_at=utc_now(),
            error=message,
        )

    def _wire(self, url: str) -> str:
        if not self.mock_origin:
            return url
        public = urllib.parse.urlsplit(url)
        mock = urllib.parse.urlsplit(self.mock_origin)
        if public.scheme == mock.scheme and public.netloc == mock.netloc:
            return url
        path = "/" + (public.hostname or "") + (public.path or "/")
        return urllib.parse.urlunsplit((mock.scheme, mock.netloc, path, public.query, ""))

    def _once(self, method: str, url: str, requested: str, step: str) -> Hop:
        self.methods_used.append(method)
        if self.pace:
            time.sleep(self.pace)
        started = time.perf_counter()
        wire = self._wire(url)
        parsed = urllib.parse.urlsplit(wire)
        connection = None
        headers = {
            "User-Agent": USER_AGENT,
            QA_HEADER: QA_VALUE,
            "Accept": "*/*",
            "Connection": "close",
        }
        for key in headers:
            if key.lower() in {"authorization", "payment-signature", "cookie"}:
                raise RuntimeError("refusing a credential header")
        try:
            if parsed.scheme == "https":
                connection = http.client.HTTPSConnection(
                    parsed.hostname,
                    parsed.port or 443,
                    timeout=self.timeout,
                    context=self._ssl,
                )
            elif parsed.scheme == "http":
                connection = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=self.timeout)
            else:
                raise ValueError("unsupported URL scheme")
            target = parsed.path or "/"
            if parsed.query:
                target += "?" + parsed.query
            connection.request(method, target, body=None, headers=headers)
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
                requested_url=requested,
                status=response.status,
                reason=reason,
                content_type=header_get(pairs, "content-type"),
                body=body,
                body_bytes=MAX_BODY if truncated else len(body),
                header_block_bytes=block,
                longest_header_line=longest,
                elapsed_ms=elapsed,
                fetched_at=utc_now(),
                response_date=header_get(pairs, "date"),
                truncated=truncated,
                pairs=pairs,
            )
        except (http.client.HTTPException, socket.timeout, TimeoutError, OSError, ValueError) as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            return Hop(
                step=step,
                method=method,
                url=url,
                requested_url=requested,
                status=None,
                elapsed_ms=elapsed,
                fetched_at=utc_now(),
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


def defect(code: str, url: str, step: str, detail: str) -> dict:
    return {
        "code": code,
        "url": public_url(url) if url else "",
        "step": step,
        "detail": scrub(detail, 500),
        "points": 0,
    }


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


def classify_status(hop: Hop) -> dict | None:
    if hop.error and hop.status is None:
        return defect("transport_error", hop.url, hop.step, hop.error)
    if hop.truncated:
        return defect("body_truncated", hop.url, hop.step, "response body exceeded the read cap and was discarded")
    status = hop.status
    if status is None:
        return defect("transport_error", hop.url, hop.step, hop.error or "no status")
    if status == 404:
        return defect("http_404", hop.url, hop.step, f"GET returned 404")
    if status == 405:
        allow = hop.header("allow") or "(absent)"
        return defect("http_405", hop.url, hop.step, f"returned 405. Allow is {allow}.")
    if status >= 500:
        return defect("http_5xx", hop.url, hop.step, f"returned {status}")
    if status >= 400 and status != 402:
        return defect("http_4xx", hop.url, hop.step, f"returned {status}")
    return None


def absorb_status(result: "PersonaResult", hop: Hop) -> None:
    item = classify_status(hop)
    if item:
        result.defects.append(item)


def add_large_fetch(result: "PersonaResult", hop: Hop) -> None:
    if hop.status == 200 and not hop.truncated and hop.body_bytes > BULK_BYTES:
        result.defects.append(defect(
            "large_fetch",
            hop.url,
            hop.step,
            f"fetched {hop.body_bytes} body bytes. Threshold is {BULK_BYTES}.",
        ))


def shard_defect_list(hop: Hop) -> list[dict]:
    if hop.status is None:
        return [defect("transport_error", hop.url, hop.step, hop.error or "no status")]
    if hop.truncated:
        return [defect("body_truncated", hop.url, hop.step, "shard body exceeded the read cap and was discarded")]
    found = []
    if hop.status != 200:
        found.append(defect("shard_missing", hop.url, hop.step, f"GET returned {hop.status}"))
        return found
    payload = loads_json(hop.body)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        found.append(defect("shard_not_json", hop.url, hop.step, "shard body was not a JSON object with a data array"))
    if over_shard_budget(hop.body_bytes):
        found.append(defect(
            "shard_over_budget",
            hop.url,
            hop.step,
            f"shard body is {hop.body_bytes} bytes. Budget is {SHARD_BUDGET}.",
        ))
    return found


def shard_note(hop: Hop) -> dict:
    payload = loads_json(hop.body) if hop.status == 200 and not hop.truncated else None
    records = None
    protocol = None
    if isinstance(payload, dict):
        protocol = payload.get("protocol") if isinstance(payload.get("protocol"), str) else None
        if isinstance(payload.get("data"), list):
            records = len(payload["data"])
    return {
        "url": public_url(hop.url),
        "status": hop.status,
        "body_bytes": hop.body_bytes,
        "sha256": hop_sha256(hop),
        "fetched_at": hop.fetched_at,
        "under_100000": hop.body_bytes <= SHARD_BUDGET,
        "records": records,
        "protocol": scrub(protocol, 40) if protocol else None,
    }


def add_shard(result: "PersonaResult", hop: Hop) -> None:
    result.defects.extend(shard_defect_list(hop))
    result.notes.setdefault("shards", []).append(shard_note(hop))
    if hop.status == 200 and not over_shard_budget(hop.body_bytes) and not hop.truncated:
        result.mark(f"compact shard {public_url(hop.url)} is at or under {SHARD_BUDGET} bytes")


def measure_twin(static_hop: Hop, api_hop: Hop) -> dict:
    if (static_hop.requested_url or static_hop.url) == (api_hop.requested_url or api_hop.url):
        raise RuntimeError("static Lab URL and House API URL must differ")
    static_status = static_hop.status
    api_status = api_hop.status
    return {
        "static_url": public_url(static_hop.requested_url or static_hop.url),
        "static_status": static_status,
        "static_body_bytes": static_hop.body_bytes,
        "static_sha256": hop_sha256(static_hop),
        "static_fetched_at": static_hop.fetched_at,
        "static_content_type": (static_hop.content_type or "").split(";", 1)[0] or None,
        "api_url": public_url(api_hop.requested_url or api_hop.url),
        "api_status": api_status,
        "api_body_bytes": api_hop.body_bytes,
        "api_sha256": hop_sha256(api_hop),
        "api_fetched_at": api_hop.fetched_at,
        "api_content_type": (api_hop.content_type or "").split(";", 1)[0] or None,
        "status_copied_from_static": False,
        "same_status": static_status == api_status,
    }


def apply_twin(result: "PersonaResult", static_hop: Hop, api_hop: Hop, static_code: str) -> dict:
    record = measure_twin(static_hop, api_hop)
    if record["status_copied_from_static"]:
        result.defects.append(defect(
            "status_copied_from_static",
            api_hop.url,
            api_hop.step,
            "House API status was copied from the static Lab response.",
        ))
    if static_hop.status is None:
        result.defects.append(defect("transport_error", static_hop.url, static_hop.step, static_hop.error or "no status"))
    elif static_hop.status != 200:
        result.defects.append(defect(
            static_code,
            static_hop.url,
            static_hop.step,
            f"static GET returned {static_hop.status}",
        ))
    if api_hop.status is None:
        result.defects.append(defect("transport_error", api_hop.url, api_hop.step, api_hop.error or "no status"))
    elif api_hop.status != 200:
        detail = (
            f"House API GET returned {api_hop.status}. "
            f"Static Lab status was {static_hop.status} and was not reused."
        )
        if (api_hop.requested_url or api_hop.url) == URL["conformance_api"]:
            detail += " " + TWIN_NOTE
        result.defects.append(defect("api_twin_not_200", api_hop.url, api_hop.step, detail))
    return record


def published_sha256(text: str) -> str | None:
    found = SHA_RE.findall(text)
    return found[0].lower() if found else None


def assigned_knowledge(text: str) -> dict[str, str]:
    found = {}
    for name, url in ASSIGN_RE.findall(text):
        found[name] = url
    return found


def text_if_200(hop: Hop) -> str:
    if hop.status == 200 and not hop.truncated:
        return hop.text()
    return ""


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
        if urllib.parse.urlsplit(link).path.endswith("/index.md") and on_vetted_host(link):
            return link
    return None


def card_is_live(hop: Hop) -> bool:
    if hop.status != 200 or not hop.body or hop.truncated:
        return False
    payload = loads_json(hop.body)
    if not isinstance(payload, dict):
        return False
    name = payload.get("name")
    skills = payload.get("skills")
    return isinstance(name, str) and bool(name.strip()) and isinstance(skills, list)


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


def payment_line_bytes(value: str) -> int:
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
    return ALLOW_REQUIRED.lower() in {item.lower() for item in split_header_list(value)}


def decode_payment_required(value: str) -> dict:
    raw = value.strip()
    if raw.startswith("{"):
        parsed = json.loads(raw)
    else:
        padded = raw + "=" * ((4 - len(raw) % 4) % 4)
        parsed = json.loads(base64.b64decode(padded))
    if not isinstance(parsed, dict):
        raise ValueError("PAYMENT-REQUIRED was not a JSON object")
    return parsed


def measure_challenge(hop: Hop) -> dict:
    value = hop.header("payment-required")
    expose = hop.header("access-control-expose-headers")
    measurement = {
        "status": hop.status,
        "payment_required_present": bool(value),
        "value_bytes": len(value) if value else 0,
        "line_bytes": payment_line_bytes(value) if value else 0,
        "header_block_bytes": hop.header_block_bytes,
        "longest_header_line": hop.longest_header_line,
        "band": "ok",
        "decoded": False,
        "expose_missing": [],
    }
    if value:
        try:
            decode_payment_required(value)
            measurement["decoded"] = True
        except (ValueError, RecursionError):
            measurement["decoded"] = False
    sizes = [
        measurement["value_bytes"],
        measurement["line_bytes"],
        hop.header_block_bytes,
        hop.longest_header_line,
    ]
    if any(size > LINE_LIMIT for size in sizes):
        measurement["band"] = "overflow"
    elif any(size > LINE_WARN for size in sizes):
        measurement["band"] = "warn"
    if hop.status == 402 or value:
        measurement["expose_missing"] = missing_expose(expose)
    return measurement


def challenge_defects(hop: Hop, measurement: dict) -> list[dict]:
    found = []
    if hop.status != 402:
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
            f"a challenge header size is above {LINE_LIMIT} bytes",
        ))
    elif measurement["band"] == "warn":
        found.append(defect(
            "header_warn",
            hop.url,
            hop.step,
            f"a challenge header size is above {LINE_WARN} and at or under {LINE_LIMIT}",
        ))
    if measurement["expose_missing"] and (hop.status == 402 or measurement["payment_required_present"]):
        found.append(defect(
            "cors_expose_missing",
            hop.url,
            hop.step,
            "Access-Control-Expose-Headers is missing " + " and ".join(measurement["expose_missing"]),
        ))
    return found


def add_mcp_manifest(result: "PersonaResult", hop: Hop) -> bool:
    payload = loads_json(hop.body) if hop.status == 200 and not hop.truncated else None
    name = payload.get("name") if isinstance(payload, dict) else None
    if hop.status == 200 and isinstance(payload, dict) and isinstance(name, str) and name.strip():
        result.mark(f"mcp manifest {public_url(hop.url)} names {scrub(name, 80)}")
        result.notes.setdefault("mcp_manifests", []).append({
            "url": public_url(hop.url),
            "status": hop.status,
            "body_bytes": hop.body_bytes,
            "sha256": hop_sha256(hop),
            "fetched_at": hop.fetched_at,
            "name": scrub(name, 80),
        })
        return True
    result.defects.append(defect(
        "mcp_manifest_miss",
        hop.url,
        hop.step,
        f"GET returned {hop.status} and the body is not a JSON manifest with a name",
    ))
    return False


def usd_literals(text: str) -> list[str]:
    found = []
    for item in USD_RE.findall(text):
        if item not in found:
            found.append(item)
    return found[:6]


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
            issues.append("server.json schema is not the pinned server schema")
        if not isinstance(server.get("name"), str) or not server.get("name").strip():
            issues.append("server.json name is empty")
        description = server.get("description")
        if not isinstance(description, str) or not description.strip():
            issues.append("server.json description is empty")
        elif len(description) > DESCRIPTION_MAX:
            issues.append(f"server.json description is {len(description)} characters and the max is {DESCRIPTION_MAX}")
        if not isinstance(server.get("version"), str) or not server.get("version").strip():
            issues.append("server.json version is empty")
        packages = server.get("packages") if isinstance(server.get("packages"), list) else []
        remotes = server.get("remotes") if isinstance(server.get("remotes"), list) else []
        has_transport = any(
            isinstance(item, dict) and isinstance(item.get("transport"), dict) and item["transport"].get("type")
            for item in packages
        )
        has_remote = any(
            isinstance(item, dict) and isinstance(item.get("url"), str) and item["url"].startswith("https://")
            for item in remotes
        )
        if not has_transport and not has_remote:
            issues.append("server.json has no package transport and no remote URL")
    if glama:
        if glama.get("$schema") != GLAMA_SCHEMA:
            issues.append("glama.json schema is not the pinned Glama schema")
        maintainers = glama.get("maintainers")
        if not isinstance(maintainers, list) or not maintainers or not all(isinstance(item, str) and item.strip() for item in maintainers):
            issues.append("glama.json maintainers is empty")
    if "YOUR-" in server_text or "{{" in server_text:
        issues.append("server.json still contains placeholders")
    if "YOUR-" in glama_text or "{{" in glama_text:
        issues.append("glama.json still contains placeholders")
    return issues


def is_svg(hop: Hop) -> bool:
    if hop.status != 200 or not hop.body or hop.truncated:
        return False
    ctype = (hop.content_type or "").split(";", 1)[0].strip().lower()
    body = hop.body.lstrip()
    looks_like = body.startswith(b"<svg") or body.startswith(b"<?xml") or b"<svg" in body[:200]
    return ctype == "image/svg+xml" and looks_like and b"</svg>" in hop.body


def summary_view(hop: Hop) -> dict | None:
    if hop.status != 200 or hop.truncated:
        return None
    payload = loads_json(hop.body)
    if not isinstance(payload, dict):
        return None
    privacy = payload.get("privacy") if isinstance(payload.get("privacy"), dict) else {}
    count = payload.get("qaExcludedCount")
    if type(count) is not int or count < 0:
        count = None
    return {
        "schema": payload.get("schema"),
        "qaExcludedCount": count,
        "piiStored": privacy.get("piiStored", payload.get("piiStored")),
        "rawIpStored": privacy.get("rawIpStored", payload.get("rawIpStored")),
    }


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
            "notes": scrub_tree(self.notes),
            "aborted": False,
        }


def persona_seller(client: Client) -> dict:
    result = PersonaResult(
        "p1",
        "x402 API seller, 8190 byte and CORS",
        "Read the doctor and the compact x402 shard, then split the static conformance index from the House API twin.",
        started=time.perf_counter(),
    )
    doctor = result.extend(client.fetch("GET", URL["doctor"], "discover doctor page"))
    absorb_status(result, doctor)
    doctor_md = result.extend(client.fetch("GET", URL["doctor_md"], "read doctor markdown"))
    absorb_status(result, doctor_md)
    landing = "\n".join(part for part in (text_if_200(doctor), text_if_200(doctor_md)) if part)
    hashes = []
    for text in (text_if_200(doctor), text_if_200(doctor_md)):
        digest = published_sha256(text)
        if digest and digest not in hashes:
            hashes.append(digest)
    if len(hashes) > 1:
        result.defects.append(defect(
            "sha_sources_disagree",
            URL["doctor"],
            "discover doctor page",
            "doctor HTML and doctor markdown publish different SHA-256 values",
        ))
    expected = hashes[0] if hashes else None
    if expected is None:
        result.defects.append(defect(
            "sha_unpublished",
            URL["doctor"],
            "discover doctor page",
            "doctor page did not publish a SHA-256",
        ))
    if URL["shim"] not in landing:
        result.defects.append(defect(
            "shim_link_missing",
            URL["doctor"],
            "discover doctor page",
            "doctor page did not name the shim URL. The harness still fetched the published shim path.",
        ))
    rules_ok = ("8190" in landing or "8,190" in landing) and "access-control-expose-headers" in landing.lower()
    result.notes["landing_states_rules"] = rules_ok
    if not rules_ok:
        result.defects.append(defect(
            "rules_not_on_landing",
            URL["doctor"],
            "discover doctor page",
            "doctor landing text does not state both the 8190 byte line limit and Access-Control-Expose-Headers",
        ))
    if URL["start"] not in landing:
        result.defects.append(defect(
            "escalation_not_linked",
            URL["doctor"],
            "discover doctor page",
            "doctor HTML and markdown do not contain https://samedaydesk.com/start.md",
        ))
    shim = result.extend(client.fetch("GET", URL["shim"], "download x402-doctor.py"))
    absorb_status(result, shim)
    digest = hashlib.sha256(shim.body).hexdigest() if shim.status == 200 and shim.body else None
    result.notes["shim_sha256"] = digest
    result.notes["published_sha256"] = expected
    result.notes["sha256_match"] = bool(expected and digest == expected and shim.status == 200)
    if shim.status == 200 and expected and digest != expected:
        result.defects.append(defect(
            "sha_mismatch",
            URL["shim"],
            "download x402-doctor.py",
            "downloaded SHA-256 does not equal the published SHA-256",
        ))
    if result.notes["sha256_match"]:
        result.mark("verified doctor shim SHA-256")
    by_url: dict[str, list[str]] = {}
    for name, knowledge_url in assigned_knowledge(text_if_200(shim)).items():
        if not on_vetted_host(knowledge_url):
            result.notes.setdefault("skipped_outside_origin", []).append(public_url(knowledge_url))
            continue
        by_url.setdefault(knowledge_url, []).append(name)
    for knowledge_url, names in by_url.items():
        hop = result.extend(client.fetch("GET", knowledge_url, "shim " + ",".join(names)))
        if hop.status == 404 and "KNOWLEDGE_URL" in names:
            result.defects.append(defect(
                "knowledge_primary_404",
                knowledge_url,
                "shim KNOWLEDGE_URL",
                "the shim assigns KNOWLEDGE_URL and that GET returned 404",
            ))
        elif hop.status != 200:
            absorb_status(result, hop)
        else:
            add_large_fetch(result, hop)
    shard = result.extend(client.fetch("GET", URL["units_x402"], "fetch units-x402.json"))
    add_shard(result, shard)
    static = result.extend(client.fetch("GET", URL["conformance_index"], "fetch static conformance index"))
    index_md = result.extend(client.fetch("GET", URL["conformance_index_md"], "fetch static conformance index markdown"))
    if index_md.status != 200:
        absorb_status(result, index_md)
    api = result.extend(client.fetch("GET", URL["conformance_api"], "fetch house API conformance index"))
    result.notes["conformance_twin"] = apply_twin(result, static, api, "static_lab_miss")
    if URL["units"] in text_if_200(index_md):
        bulk = result.extend(client.fetch("GET", URL["units"], "fetch bulk units.json linked from the conformance index"))
        if bulk.status != 200:
            absorb_status(result, bulk)
        else:
            add_large_fetch(result, bulk)
        result.notes["bulk_units_linked"] = True
    else:
        result.notes["bulk_units_linked"] = False
    receipt = result.extend(client.fetch("GET", URL["receipt_verifier"], "fetch static receipt verifier"))
    if receipt.status != 200:
        result.defects.append(defect(
            "receipt_verifier_miss",
            URL["receipt_verifier"],
            "fetch static receipt verifier",
            f"GET returned {receipt.status}",
        ))
    receipt_md = result.extend(client.fetch("GET", URL["receipt_verifier_md"], "fetch static receipt verifier markdown"))
    if receipt_md.status != 200:
        absorb_status(result, receipt_md)
    start = result.extend(client.fetch("GET", URL["start"], "follow escalation start.md"))
    if start.status != 200:
        result.defects.append(defect(
            "start_md_miss",
            URL["start"],
            "follow escalation start.md",
            f"GET returned {start.status}",
        ))
    elif result.first_value is None:
        result.mark("start.md returned 200")
    return result.finish()


def persona_mcp(client: Client) -> dict:
    result = PersonaResult(
        "p2",
        "MCP server builder",
        "Read the mcp-wire-check docs, the compact MCP shard, samedaydesk mcp.json, and knowledge page 1.",
        started=time.perf_counter(),
    )
    for key, step in (
        ("github_readme", "fetch repository README"),
        ("github_action", "fetch mcp-wire-check action README"),
        ("github_skill", "fetch mcp-wire-check skill"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
    shard = result.extend(client.fetch("GET", URL["units_mcp"], "fetch units-mcp.json"))
    add_shard(result, shard)
    manifest = result.extend(client.fetch("GET", URL["desk_mcp"], "fetch samedaydesk mcp.json"))
    add_mcp_manifest(result, manifest)
    knowledge = result.extend(client.fetch("GET", URL["knowledge"], "knowledge page 1"))
    result.notes["pagination_walk"] = "page 1 only"
    if knowledge.status == 404:
        result.defects.append(defect(
            "knowledge_fallback",
            URL["knowledge"],
            "knowledge page 1",
            "GET knowledge returned 404. This persona already fetched the compact units-mcp shard and did not fetch the bulk units file.",
        ))
    elif knowledge.status != 200:
        absorb_status(result, knowledge)
    else:
        add_large_fetch(result, knowledge)
        payload = loads_json(knowledge.body)
        if isinstance(payload, dict):
            has_cursor = isinstance(payload.get("next_cursor"), str) and bool(payload.get("next_cursor"))
            if has_cursor and "nextCursor" not in payload:
                result.defects.append(defect(
                    "pagination_field_mismatch",
                    URL["knowledge"],
                    "knowledge page 1",
                    "page 1 has next_cursor and does not have nextCursor. This run does not walk later pages.",
                ))
            if isinstance(payload.get("data"), list) and payload["data"]:
                result.mark("knowledge page 1 returned a data array")
        else:
            result.defects.append(defect("catalog_unreadable", URL["knowledge"], "knowledge page 1", "knowledge page was not a JSON object"))
    return result.finish()


def fetch_card(client: Client, result: PersonaResult, url: str, legacy: str, step: str) -> bool:
    hop = result.extend(client.fetch("GET", url, step))
    if card_is_live(hop):
        result.mark(f"live agent card at {public_url(url)}")
        return True
    legacy_hop = result.extend(client.fetch("GET", legacy, step + " legacy agent.json"))
    if card_is_live(legacy_hop):
        result.mark(f"live legacy agent card at {public_url(legacy)}")
        result.defects.append(defect(
            "card_not_live",
            url,
            step,
            f"{public_url(url)} returned {hop.status} and is not a JSON card. The legacy path returned a card.",
        ))
        return True
    result.defects.append(defect(
        "card_not_live",
        url,
        step,
        f"{public_url(url)} returned {hop.status} and is not a JSON agent card with name and skills. "
        f"Legacy {public_url(legacy)} returned {legacy_hop.status}.",
    ))
    for probed in (hop, legacy_hop):
        if probed.status is None or (probed.status is not None and probed.status >= 500):
            absorb_status(result, probed)
    return False


def persona_a2a(client: Client) -> dict:
    result = PersonaResult(
        "p3",
        "A2A agent developer",
        "Look for a2a-card-lint on the lab index, then read the compact A2A shard, the agent cards, and ein.llc mcp.json.",
        started=time.perf_counter(),
    )
    lab = result.extend(client.fetch("GET", URL["lab"], "open lab index"))
    absorb_status(result, lab)
    texts = [text_if_200(lab)]
    index_url = markdown_alternate(same_host_links(texts[0], URL["lab"])) if texts[0] else None
    if index_url:
        index_hop = result.extend(client.fetch("GET", index_url, "open lab markdown"))
        absorb_status(result, index_hop)
        texts.append(text_if_200(index_hop))
    if "a2a-card-lint" not in "\n".join(texts):
        result.defects.append(defect(
            "discovery_miss",
            URL["lab"],
            "open lab index",
            "lab HTML and the linked lab markdown do not contain a2a-card-lint",
        ))
    else:
        result.notes["a2a_card_lint_on_lab"] = True
    shard = result.extend(client.fetch("GET", URL["units_a2a"], "fetch units-a2a.json"))
    add_shard(result, shard)
    result.notes["ein_card_live"] = fetch_card(client, result, URL["ein_card"], URL["ein_legacy_card"], "fetch ein.llc agent card")
    result.notes["samedaydesk_card_live"] = fetch_card(
        client, result, URL["desk_card"], URL["desk_legacy_card"], "fetch samedaydesk agent card"
    )
    manifest = result.extend(client.fetch("GET", URL["ein_mcp_json"], "fetch ein.llc mcp.json"))
    add_mcp_manifest(result, manifest)
    return result.finish()


def persona_storefront(client: Client) -> dict:
    result = PersonaResult(
        "p4",
        "Agentic storefront, WebMCP, and UCP builder",
        "Read the lab builder pages, the compact storefront shard, and the static lab documents.",
        started=time.perf_counter(),
    )
    for key, step in (
        ("ucp", "fetch ucp discovery"),
        ("webmcp", "fetch webmcp tools"),
        ("hooks", "fetch agent hook packs"),
        ("spend", "fetch 402 spend signal"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status == 200 and hop.body_bytes > 0:
            result.mark(f"lab page {public_url(URL[key])} returned 200")
    shard = result.extend(client.fetch("GET", URL["units_storefront"], "fetch units-storefront.json"))
    add_shard(result, shard)
    placeholders = []
    for key, step in (
        ("lab_auth", "fetch live lab AUTH.md"),
        ("lab_billing", "fetch live lab BILLING.md"),
        ("github_auth", "fetch AUTH.md template"),
        ("github_billing", "fetch BILLING.md template"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        if hop.status != 200:
            if key in {"lab_auth", "lab_billing"}:
                result.defects.append(defect(
                    "live_storefront_missing",
                    URL[key],
                    step,
                    f"GET returned {hop.status}",
                ))
            else:
                absorb_status(result, hop)
            continue
        if "{{" in hop.text():
            placeholders.append(public_url(URL[key]))
    if placeholders:
        result.defects.append(defect(
            "placeholder_template",
            URL["github_auth"],
            "fetch storefront templates",
            "template still contains placeholders: " + ", ".join(placeholders),
        ))
    result.notes["placeholder_templates"] = placeholders
    receipt = result.extend(client.fetch("GET", URL["receipt_verifier"], "fetch static receipt verifier"))
    if receipt.status != 200:
        result.defects.append(defect(
            "receipt_verifier_miss",
            URL["receipt_verifier"],
            "fetch static receipt verifier",
            f"GET returned {receipt.status}",
        ))
    static = result.extend(client.fetch("GET", URL["conformance_index"], "fetch static conformance index"))
    if static.status != 200:
        result.defects.append(defect(
            "static_lab_miss",
            URL["conformance_index"],
            "fetch static conformance index",
            f"static GET returned {static.status}",
        ))
    return result.finish()


def persona_buyer(client: Client) -> dict:
    result = PersonaResult(
        "p5",
        "Autonomous buyer, paid seller audit",
        "Read start.md, run the unpaid 402 preflight, and split the static receipt verifier from its House API twin.",
        started=time.perf_counter(),
    )
    start = result.extend(client.fetch("GET", URL["start"], "read samedaydesk start.md"))
    if start.status != 200:
        result.defects.append(defect("start_md_miss", URL["start"], "read samedaydesk start.md", f"GET returned {start.status}"))
    else:
        result.mark("start.md returned 200")
    start_text = text_if_200(start)
    catalog = result.extend(client.fetch("GET", URL["x402"], "read x402 catalog"))
    payload = loads_json(catalog.body) if catalog.status == 200 and not catalog.truncated else None
    if catalog.status != 200:
        absorb_status(result, catalog)
    elif payload is None:
        result.defects.append(defect("catalog_unreadable", URL["x402"], "read x402 catalog", "x402 document was not JSON"))
    example = seller_example(payload) if payload is not None else None
    result.notes["seller_example_url"] = public_url(example) if example else None
    if example and "seller-integrity-audit" not in start_text:
        result.defects.append(defect(
            "audit_not_named_in_start",
            URL["start"],
            "read samedaydesk start.md",
            "start.md does not contain seller-integrity-audit. The example URL was found only in the x402 catalog.",
        ))
    if not example:
        result.defects.append(defect(
            "example_url_absent",
            URL["x402"],
            "read x402 catalog",
            "catalog did not publish a seller-integrity-audit exampleUrl. No audit URL was invented.",
        ))
    elif not on_vetted_host(example):
        result.defects.append(defect(
            "example_url_absent",
            URL["x402"],
            "read x402 catalog",
            "catalog exampleUrl is outside the vetted origins. The harness did not fetch it.",
        ))
    else:
        challenge = result.extend(client.fetch("GET", example, "unpaid seller-integrity-audit GET"))
        if challenge.status is None:
            absorb_status(result, challenge)
        else:
            measurement = measure_challenge(challenge)
            result.notes["challenge"] = measurement
            result.defects.extend(challenge_defects(challenge, measurement))
            if challenge.status == 402 and measurement["decoded"] and measurement["band"] == "ok":
                result.mark("unpaid GET returned a decodable 402 challenge at or under 6500 bytes")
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
            result.defects.append(defect(
                "preflight_allow_missing",
                example,
                "seller-integrity-audit OPTIONS",
                "OPTIONS did not allow PAYMENT-SIGNATURE",
            ))
        head = result.extend(client.fetch("HEAD", example, "seller-integrity-audit HEAD"))
        if head.status is None:
            absorb_status(result, head)
        elif challenge.status and head.status != challenge.status:
            result.defects.append(defect(
                "head_status_drift",
                example,
                "seller-integrity-audit HEAD",
                f"HEAD returned {head.status} and GET returned {challenge.status}",
            ))
        result.notes["head_status"] = head.status
        result.notes["options_status"] = options.status
    shard = result.extend(client.fetch("GET", URL["units_x402"], "fetch units-x402.json"))
    add_shard(result, shard)
    receipt = result.extend(client.fetch("GET", URL["receipt_verifier"], "fetch static receipt verifier"))
    receipt_md = result.extend(client.fetch("GET", URL["receipt_verifier_md"], "fetch static receipt verifier markdown"))
    if receipt_md.status != 200:
        absorb_status(result, receipt_md)
    api = result.extend(client.fetch("GET", URL["receipt_api"], "fetch house API receipt verifier"))
    result.notes["receipt_twin"] = apply_twin(result, receipt, api, "receipt_verifier_miss")
    return result.finish()


def persona_founder(client: Client) -> dict:
    result = PersonaResult(
        "p6",
        "International founder and agent",
        "Read the EIN documents, ein.llc mcp.json, and GET the documented MCP path without posting.",
        started=time.perf_counter(),
    )
    docs = []
    for key, step in (
        ("ein_skill", "read ein skill.md"),
        ("ein_start", "read ein start.md"),
        ("ein_llms", "read ein llms.txt"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        absorb_status(result, hop)
        if hop.status == 200:
            docs.append((URL[key], hop.text()))
    joined = "\n".join(text for _, text in docs)
    literals = usd_literals(joined)
    result.notes["usd_literals"] = literals
    if literals and "https://" in joined:
        result.mark("EIN document states a USD literal and a next URL")
    elif "https://" in joined:
        result.mark("fetched EIN document contains a next URL")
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
    if not literals:
        result.defects.append(defect(
            "pricing_unclear",
            URL["ein_skill"],
            "read ein skill.md",
            "no USD literal was present in the fetched EIN documents",
        ))
    result.notes["ein_card_live"] = fetch_card(
        client, result, URL["ein_card"], URL["ein_legacy_card"], "read ein agent card"
    )
    manifest = result.extend(client.fetch("GET", URL["ein_mcp_json"], "fetch ein.llc mcp.json"))
    add_mcp_manifest(result, manifest)
    probe = result.extend(client.fetch("GET", URL["ein_mcp"], "probe documented MCP URL with GET"))
    if probe.status == 405:
        allow = probe.header("allow") or "(absent)"
        result.defects.append(defect(
            "post_route_get_405",
            URL["ein_mcp"],
            "probe documented MCP URL with GET",
            f"GET returned 405. Allow is {allow}. A read-only agent cannot list tools from this URL. mcp.json is a separate hop.",
        ))
    elif probe.status == 404:
        result.defects.append(defect(
            "post_route_get_404",
            URL["ein_mcp"],
            "probe documented MCP URL with GET",
            "GET returned 404 for the documented MCP URL",
        ))
    elif probe.status != 200:
        absorb_status(result, probe)
    for key, step in (
        ("ein_catalog", "read service catalog"),
        ("ein_openapi", "read linked openapi"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        if hop.status != 200:
            absorb_status(result, hop)
        elif loads_json(hop.body) is None:
            result.defects.append(defect("catalog_unreadable", URL[key], step, "response was not JSON"))
    return result.finish()


def persona_merchant(client: Client) -> dict:
    result = PersonaResult(
        "p7",
        "Shopify and ChatGPT default-on merchant",
        "Read acp-feed-lint on public main, follow start.md, and read the storefront shard and samedaydesk mcp.json.",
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
    if bodies and ACP_COMMAND in blob:
        result.mark("acp-feed-lint documents name the sample feed command")
    elif bodies:
        result.defects.append(defect(
            "sample_command_missing",
            URL["acp_skill"],
            "fetch acp-feed-lint skill",
            "The action README and the skill do not contain the sample feed command.",
        ))
    if bodies and URL["start"] not in blob:
        result.defects.append(defect(
            "escalation_not_linked",
            URL["acp_skill"],
            "fetch acp-feed-lint skill",
            "acp-feed-lint docs do not contain https://samedaydesk.com/start.md",
        ))
    start = result.extend(client.fetch("GET", URL["start"], "follow escalation start.md"))
    if start.status != 200:
        result.defects.append(defect("start_md_miss", URL["start"], "follow escalation start.md", f"GET returned {start.status}"))
    shard = result.extend(client.fetch("GET", URL["units_storefront"], "fetch units-storefront.json"))
    add_shard(result, shard)
    manifest = result.extend(client.fetch("GET", URL["desk_mcp"], "fetch samedaydesk mcp.json"))
    add_mcp_manifest(result, manifest)
    return result.finish()


def persona_registry(client: Client) -> dict:
    result = PersonaResult(
        "p8",
        "Official MCP registry publisher",
        "Read mcp-registry-lint and the templates, then measure the live mcp.json files without publishing them.",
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
    if bodies and REGISTRY_COMMAND in blob:
        result.mark("mcp-registry-lint documents name the lint command")
    elif bodies:
        result.defects.append(defect(
            "lint_command_missing",
            URL["registry_skill"],
            "fetch mcp-registry-lint skill",
            "The registry skill and action README do not contain the lint command.",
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
    for key, step in (
        ("desk_mcp", "fetch samedaydesk mcp.json"),
        ("ein_mcp_json", "fetch ein.llc mcp.json"),
    ):
        hop = result.extend(client.fetch("GET", URL[key], step))
        add_mcp_manifest(result, hop)
    shard = result.extend(client.fetch("GET", URL["units_mcp"], "fetch units-mcp.json"))
    add_shard(result, shard)
    result.notes["published"] = False
    return result.finish()


def persona_skills(client: Client, names: list[str] | None = None) -> dict:
    result = PersonaResult(
        "p9",
        "External developer via skills.sh",
        "Search every skills directory with the v1.3 exact token rule. Do not attach unrelated or trending rows.",
        started=time.perf_counter(),
    )
    directory_names = list(names) if names is not None else skill_names()
    owner = result.extend(client.fetch("GET", URL["skills_owner"], "owner search without q"))
    owner_payload = loads_json(owner.body) if owner.status == 200 and not owner.truncated else None
    discarded = 0
    if isinstance(owner_payload, dict) and isinstance(owner_payload.get("skills"), list):
        discarded = len(owner_payload["skills"])
    if owner.status is None or (isinstance(owner.status, int) and owner.status >= 500):
        absorb_status(result, owner)
    elif owner.status not in (200, 400):
        absorb_status(result, owner)
    result.notes["owner_search"] = {
        "url": URL["skills_owner"],
        "status": owner.status,
        "body_bytes": owner.body_bytes,
        "sha256": hop_sha256(owner),
        "fetched_at": owner.fetched_at,
        "discarded_rows": discarded,
        "rows_attached": 0,
    }
    rows = []
    for name in directory_names:
        url = search_url(name)
        hop = result.extend(client.fetch("GET", url, f"exact token search {name}"))
        payload = loads_json(hop.body) if hop.status == 200 and not hop.truncated else None
        match = select_exact_row(name, payload)
        row = classify_skill(name, match)
        search_count = None
        if isinstance(payload, dict):
            search_count = install_count(payload.get("count"))
        row.update({
            "search_url": url,
            "search_status": hop.status,
            "search_count": search_count,
            "body_bytes": hop.body_bytes,
            "sha256": hop_sha256(hop),
            "fetched_at": hop.fetched_at,
            "discarded_unrelated": discarded_ids(name, payload),
        })
        if hop.status is None or (isinstance(hop.status, int) and hop.status >= 500):
            absorb_status(result, hop)
        elif hop.status not in (200, 400):
            absorb_status(result, hop)
        rows.append(row)
    listed = [row for row in rows if row["group"] == "listed_seed"]
    unseeded = [row for row in rows if row["group"] == "unseeded_action"]
    other = [row for row in rows if row["group"] == "other"]
    result.notes["exact_token_rule"] = EXACT_TOKEN_RULE
    result.notes["skills"] = rows
    result.notes["listed_seed"] = listed
    result.notes["unseeded_action"] = unseeded
    result.notes["other"] = other
    result.notes["counts"] = {
        "directories": len(directory_names),
        "listed_seed": len(listed),
        "unseeded_action": len(unseeded),
        "other": len(other),
    }
    result.notes["seed_note"] = SEED_NOTE
    if unseeded:
        names_text = ", ".join(row["skillId"] for row in unseeded)
        result.defects.append(defect(
            "skills_sh_unseeded",
            search_url(unseeded[0]["skillId"]),
            "exact token search",
            f"Exact token search found no installs=1 row for action skills: {names_text}. {SEED_NOTE}",
        ))
    result.mark(f"recorded exact-token search for {len(directory_names)} skill directories")
    return result.finish()


def persona_badge(client: Client) -> dict:
    result = PersonaResult(
        "p10",
        "Live badge and telemetry consumer",
        "Fetch the doctor badge and telemetry summary, then measure the static conformance index and the House API twin again.",
        started=time.perf_counter(),
    )
    before = result.extend(client.fetch("GET", URL["telemetry"], "read telemetry summary before"))
    badge = result.extend(client.fetch("GET", URL["badge"], "fetch doctor badge svg"))
    after = result.extend(client.fetch("GET", URL["telemetry"], "read telemetry summary after"))
    before_view = summary_view(before)
    after_view = summary_view(after)
    svg = is_svg(badge)
    result.notes["svg"] = svg
    result.notes["badge_status"] = badge.status
    if badge.status != 200:
        absorb_status(result, badge)
    elif not svg:
        result.defects.append(defect(
            "badge_not_svg",
            URL["badge"],
            "fetch doctor badge svg",
            "badge GET returned 200 and the body is not an image/svg+xml document",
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
                "piiStored and rawIpStored must both be false.",
            ))
    before_count = None if before_view is None else before_view.get("qaExcludedCount")
    after_count = None if after_view is None else after_view.get("qaExcludedCount")
    result.notes["qa_excluded_before"] = before_count
    result.notes["qa_excluded_after"] = after_count
    if type(before_count) is int and type(after_count) is int:
        result.notes["qa_excluded_incremented"] = after_count > before_count
        if after_count <= before_count:
            result.defects.append(defect(
                "qa_excluded_not_incrementing",
                URL["telemetry"],
                "read telemetry summary after",
                f"qaExcludedCount moved from {before_count} to {after_count}",
            ))
    elif before.status == 200 and after.status == 200:
        result.notes["qa_excluded_incremented"] = False
        result.defects.append(defect(
            "qa_excluded_not_incrementing",
            URL["telemetry"],
            "read telemetry summary after",
            "qaExcludedCount was absent on a 200 summary",
        ))
    static = result.extend(client.fetch("GET", URL["conformance_index"], "fetch static conformance index"))
    api = result.extend(client.fetch("GET", URL["conformance_api"], "fetch house API conformance index"))
    result.notes["conformance_twin"] = apply_twin(result, static, api, "static_lab_miss")
    return result.finish()


PERSONAS = (
    ("p1", persona_seller),
    ("p2", persona_mcp),
    ("p3", persona_a2a),
    ("p4", persona_storefront),
    ("p5", persona_buyer),
    ("p6", persona_founder),
    ("p7", persona_merchant),
    ("p8", persona_registry),
    ("p9", persona_skills),
    ("p10", persona_badge),
)


def aborted_persona(persona_id: str, exc: Exception) -> dict:
    return {
        "id": persona_id,
        "title": persona_id,
        "goal": "",
        "friction_score": None,
        "friction_uncapped": None,
        "under_15_target": False,
        "hops": [],
        "defects": [],
        "notes": {},
        "aborted": True,
        "error": scrub(f"{type(exc).__name__}: {exc}", 300),
    }


def blank_measurement() -> dict:
    return {"status": None, "body_bytes": None, "sha256": None, "fetched_at": None}


def load_historical(root: Path | None = None) -> dict:
    base = root or repo_root()
    loaded = {
        "v1": {},
        "v2": {},
        "v1_fetched_at": None,
        "v2_fetched_at": None,
        "v1_hops": {},
        "v2_hops": {},
        "v1_source": V1_BASELINE,
        "v2_source": V2_BASELINE,
    }
    for key, relative in (("v1", V1_BASELINE), ("v2", V2_BASELINE)):
        path = base / relative
        if not path.is_file():
            continue
        document = json.loads(path.read_text(encoding="utf-8"))
        loaded[key + "_fetched_at"] = document.get("fetched_at")
        hops = {}
        for persona in document.get("personas") or []:
            if not isinstance(persona, dict):
                continue
            persona_id = persona.get("id")
            score = persona.get("friction_score")
            if isinstance(persona_id, str) and type(score) is int:
                loaded[key][persona_id] = score
            for hop in persona.get("hops") or []:
                if not isinstance(hop, dict):
                    continue
                url = hop.get("url")
                if isinstance(url, str) and url not in hops:
                    hops[url] = {
                        "status": hop.get("status"),
                        "body_bytes": hop.get("body_bytes"),
                        "sha256": hop.get("sha256"),
                        "fetched_at": document.get("fetched_at"),
                        "persona": persona_id,
                    }
        loaded[key + "_hops"] = hops
    return loaded


def index_hops(personas: list[dict]) -> dict[str, dict]:
    found = {}
    for persona in personas:
        grouped: dict[str, list[dict]] = {}
        order = []
        for hop in persona.get("hops") or []:
            key = hop.get("requested_url") or hop.get("url")
            if not isinstance(key, str):
                continue
            if key not in grouped:
                order.append(key)
                grouped[key] = []
            grouped[key].append(hop)
        for key in order:
            if key in found:
                continue
            hops = grouped[key]
            final = hops[-1]
            for hop in reversed(hops):
                if hop.get("status") is not None and hop.get("error") != "redirect cap":
                    final = hop
                    break
            item = dict(final)
            item["persona"] = persona.get("id")
            found[key] = item
    return found


def measurement_from(hop: dict | None, fetched_at: str | None = None) -> dict:
    if not hop:
        return blank_measurement()
    return {
        "status": hop.get("status"),
        "body_bytes": hop.get("body_bytes"),
        "sha256": hop.get("sha256"),
        "fetched_at": hop.get("fetched_at") or fetched_at,
    }


def build_comparison(personas: list[dict], historical: dict) -> list[dict]:
    by_id = {persona["id"]: persona for persona in personas}
    rows = []
    for persona_id, _fn in PERSONAS:
        persona = by_id.get(persona_id) or {}
        v1 = historical["v1"].get(persona_id)
        v2 = historical["v2"].get(persona_id)
        v3 = persona.get("friction_score")
        hops = persona.get("hops") or []
        rows.append({
            "id": persona_id,
            "title": persona.get("title") or persona_id,
            "v1_friction": v1,
            "v2_friction": v2,
            "v3_friction": v3,
            "delta_v1_to_v2": None if v1 is None or v2 is None else v2 - v1,
            "delta_v2_to_v3": None if v2 is None or type(v3) is not int else v3 - v2,
            "v3_under_15": bool(type(v3) is int and v3 < TARGET_FRICTION),
            "v3_hop_count": len(hops),
            "v3_body_bytes": persona.get("body_bytes"),
            "v3_first_fetched_at": hops[0].get("fetched_at") if hops else None,
            "v3_last_fetched_at": hops[-1].get("fetched_at") if hops else None,
        })
    return rows


def build_surfaces(personas: list[dict], historical: dict) -> list[dict]:
    current = index_hops(personas)
    rows = []
    for name, url in SPOTLIGHT:
        v3 = current.get(url)
        rows.append({
            "name": name,
            "url": url,
            "v1": measurement_from(historical["v1_hops"].get(url), historical.get("v1_fetched_at")),
            "v2": measurement_from(historical["v2_hops"].get(url), historical.get("v2_fetched_at")),
            "v3": measurement_from(v3),
            "v3_persona": None if not v3 else v3.get("persona"),
        })
    return rows


def collect_twins(personas: list[dict]) -> list[dict]:
    twins = []
    for persona in personas:
        notes = persona.get("notes") or {}
        for key in ("conformance_twin", "receipt_twin"):
            record = notes.get(key)
            if isinstance(record, dict):
                item = dict(record)
                item["persona"] = persona.get("id")
                item["twin"] = key
                twins.append(item)
    return twins


def run_benchmark(client: Client, only: set[str] | None = None, names: list[str] | None = None) -> dict:
    started = utc_now()
    personas = []
    for persona_id, fn in PERSONAS:
        if only and persona_id not in only:
            continue
        try:
            if persona_id == "p9":
                personas.append(fn(client, names))
            else:
                personas.append(fn(client))
        except Exception as exc:
            personas.append(aborted_persona(persona_id, exc))
    if any(method not in ALLOWED_METHODS for method in client.methods_used):
        raise RuntimeError("a request used a method outside GET, HEAD, and OPTIONS")
    historical = load_historical()
    report = {
        "benchmark": "cold-agent-funnel-v3",
        "wave": 16,
        "contact": CONTACT,
        "user_agent": USER_AGENT,
        "qa_header": QA_HEADER,
        "qa_value": QA_VALUE,
        "methods_allowed": list(ALLOWED_METHODS),
        "methods_used": sorted(set(client.methods_used)),
        "payments": 0,
        "external_posts": 0,
        "issues_opened": 0,
        "fetched_at": started,
        "finished_at": utc_now(),
        "shard_budget_bytes": SHARD_BUDGET,
        "target_friction": TARGET_FRICTION,
        "exact_token_rule": EXACT_TOKEN_RULE,
        "scale_note": SCALE_NOTE,
        "twin_note": TWIN_NOTE,
        "historical": {
            "v1_source": historical["v1_source"],
            "v1_fetched_at": historical["v1_fetched_at"],
            "v2_source": historical["v2_source"],
            "v2_fetched_at": historical["v2_fetched_at"],
        },
        "comparison": build_comparison(personas, historical),
        "twins": collect_twins(personas),
        "surfaces": build_surfaces(personas, historical),
        "personas": personas,
    }
    return scrub_tree(report)


def assert_complete(report: dict) -> None:
    personas = report.get("personas") or []
    ids = [persona.get("id") for persona in personas]
    expected = [persona_id for persona_id, _fn in PERSONAS]
    if ids != expected:
        raise PartialReport("report is missing a persona or is partial")
    if any(persona.get("aborted") for persona in personas):
        raise PartialReport("a persona aborted")
    if any(method not in ALLOWED_METHODS for method in report.get("methods_used") or []):
        raise PartialReport("report used a forbidden method")
    if report.get("payments") != 0 or report.get("external_posts") != 0 or report.get("issues_opened") != 0:
        raise PartialReport("report recorded a payment or a post")
    current = index_hops(personas)
    for _name, url in SPOTLIGHT:
        if url not in current or current[url].get("status") is None and current[url].get("error"):
            if url not in current:
                raise PartialReport(f"spotlight URL was not fetched: {url}")
    for twin in report.get("twins") or []:
        if twin.get("status_copied_from_static") is not False:
            raise PartialReport("a twin copied the static status")
        if twin.get("static_url") == twin.get("api_url"):
            raise PartialReport("a twin used one URL for static and API")
    skills = next((persona for persona in personas if persona.get("id") == "p9"), None)
    counts = ((skills or {}).get("notes") or {}).get("counts") or {}
    total = counts.get("listed_seed", 0) + counts.get("unseeded_action", 0) + counts.get("other", 0)
    if total != counts.get("directories"):
        raise PartialReport("p9 groups do not partition the skill directories")
    if ((skills or {}).get("notes") or {}).get("owner_search", {}).get("rows_attached") not in (0, None):
        raise PartialReport("owner search rows were attached")


def cell(value) -> str:
    if value is None:
        return "none"
    if value is True:
        return "true"
    if value is False:
        return "false"
    return scrub(str(value)).replace("|", "/")


def delta_cell(value) -> str:
    if value is None:
        return "none"
    if value > 0:
        return f"+{value}"
    return str(value)


def render_markdown(report: dict) -> str:
    lines = [
        "# Cold-agent funnel baseline v3 2026-12-03",
        "",
        f"Contact: {CONTACT}",
        "",
        "This file is the output of `experiments/cold-agent-funnel-v3/run_funnel_v3.py`.",
        f"Run started at {cell(report.get('fetched_at'))} and finished at {cell(report.get('finished_at'))}.",
        "Every probe was GET, HEAD, or OPTIONS with `X-Pilot-QA: 1`.",
        f"User-Agent: `{USER_AGENT}`.",
        "No payment was sent. No POST was sent. No issue was opened.",
        SCALE_NOTE,
        TWIN_NOTE,
        f"Exact token rule: {EXACT_TOKEN_RULE}. Shard budget: {SHARD_BUDGET} body bytes.",
        "",
        "## Before (v1 to v2) and after (v3) friction",
        "",
        "| Persona | v1 friction | v2 friction | v1 to v2 | v3 friction | v2 to v3 | v3 under 15 | v3 first fetched at | v3 last fetched at |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |",
    ]
    for row in report.get("comparison") or []:
        lines.append(
            "| {id} | {v1} | {v2} | {d12} | {v3} | {d23} | {under} | {first} | {last} |".format(
                id=cell(row.get("id")),
                v1=cell(row.get("v1_friction")),
                v2=cell(row.get("v2_friction")),
                d12=delta_cell(row.get("delta_v1_to_v2")),
                v3=cell(row.get("v3_friction")),
                d23=delta_cell(row.get("delta_v2_to_v3")),
                under=cell(row.get("v3_under_15")),
                first=cell(row.get("v3_first_fetched_at")),
                last=cell(row.get("v3_last_fetched_at")),
            )
        )
    lines.extend([
        "",
        "## Named surfaces, before and after",
        "",
        "v1 and v2 timestamps are the baseline file `fetched_at`, because those hops did not store a per-hop time.",
        "v3 timestamps are the hop time. A surface that was not in an earlier run is `none`.",
        "",
        "| Surface | v1 status | v1 bytes | v1 SHA-256 | v1 timestamp | v2 status | v2 bytes | v2 SHA-256 | v2 timestamp | v3 status | v3 bytes | v3 SHA-256 | v3 timestamp |",
        "| --- | ---: | ---: | --- | --- | ---: | ---: | --- | --- | ---: | ---: | --- | --- |",
    ])
    for row in report.get("surfaces") or []:
        v1, v2, v3 = row.get("v1") or {}, row.get("v2") or {}, row.get("v3") or {}
        lines.append(
            "| {name} | {s1} | {b1} | {h1} | {t1} | {s2} | {b2} | {h2} | {t2} | {s3} | {b3} | {h3} | {t3} |".format(
                name=cell(row.get("name")),
                s1=cell(v1.get("status")),
                b1=cell(v1.get("body_bytes")),
                h1=cell(v1.get("sha256")),
                t1=cell(v1.get("fetched_at")),
                s2=cell(v2.get("status")),
                b2=cell(v2.get("body_bytes")),
                h2=cell(v2.get("sha256")),
                t2=cell(v2.get("fetched_at")),
                s3=cell(v3.get("status")),
                b3=cell(v3.get("body_bytes")),
                h3=cell(v3.get("sha256")),
                t3=cell(v3.get("fetched_at")),
            )
        )
    lines.extend(["", "## Static Lab and House API twin", ""])
    lines.append(TWIN_NOTE)
    lines.append("")
    lines.append("| Persona | Twin | Role | Status | Body bytes | SHA-256 | Fetched at | URL |")
    lines.append("| --- | --- | --- | ---: | ---: | --- | --- | --- |")
    for twin in report.get("twins") or []:
        lines.append(
            "| {persona} | {twin} | static | {status} | {bytes} | {sha} | {at} | {url} |".format(
                persona=cell(twin.get("persona")),
                twin=cell(twin.get("twin")),
                status=cell(twin.get("static_status")),
                bytes=cell(twin.get("static_body_bytes")),
                sha=cell(twin.get("static_sha256")),
                at=cell(twin.get("static_fetched_at")),
                url=cell(twin.get("static_url")),
            )
        )
        lines.append(
            "| {persona} | {twin} | house API | {status} | {bytes} | {sha} | {at} | {url} |".format(
                persona=cell(twin.get("persona")),
                twin=cell(twin.get("twin")),
                status=cell(twin.get("api_status")),
                bytes=cell(twin.get("api_body_bytes")),
                sha=cell(twin.get("api_sha256")),
                at=cell(twin.get("api_fetched_at")),
                url=cell(twin.get("api_url")),
            )
        )
        lines.append(
            "| {persona} | {twin} | status copied from static | {flag} | none | none | none | none |".format(
                persona=cell(twin.get("persona")),
                twin=cell(twin.get("twin")),
                flag=cell(twin.get("status_copied_from_static")),
            )
        )
    lines.extend(["", "## p9 skills.sh exact token rule v1.3", ""])
    lines.append("A row is kept only when `source` is `epistemedeus/x402-data-gateway-skills` and `skillId` equals the query name.")
    lines.append("Hyphen-separated tokens must be the same sequence. Same-source siblings and default trending rows are discarded.")
    lines.append("installs is copied only from the kept row. An absent exact row is not stored as installs 0.")
    lines.append(SEED_NOTE)
    p9 = next((persona for persona in report.get("personas") or [] if persona.get("id") == "p9"), {})
    notes = p9.get("notes") or {}
    counts = notes.get("counts") or {}
    owner = notes.get("owner_search") or {}
    lines.append("")
    lines.append(
        "Directories {directories}. Listed with installs 1: {listed}. Unseeded action skills: {unseeded}. Other: {other}.".format(
            directories=cell(counts.get("directories")),
            listed=cell(counts.get("listed_seed")),
            unseeded=cell(counts.get("unseeded_action")),
            other=cell(counts.get("other")),
        )
    )
    lines.append(
        "Owner search without q returned {status}. Discarded rows: {discarded}. Rows attached: {attached}.".format(
            status=cell(owner.get("status")),
            discarded=cell(owner.get("discarded_rows")),
            attached=cell(owner.get("rows_attached")),
        )
    )
    lines.extend([
        "",
        "### Listed skills, installs 1",
        "",
        "| Skill | Installs | Search status | Search count | SHA-256 | Fetched at |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ])
    for row in notes.get("listed_seed") or []:
        lines.append(
            "| {skill} | {installs} | {status} | {count} | {sha} | {at} |".format(
                skill=cell(row.get("skillId")),
                installs=cell(row.get("installs")),
                status=cell(row.get("search_status")),
                count=cell(row.get("search_count")),
                sha=cell(row.get("sha256")),
                at=cell(row.get("fetched_at")),
            )
        )
    if not notes.get("listed_seed"):
        lines.append("| none | none | none | none | none | none |")
    lines.extend([
        "",
        "### Unseeded action skills",
        "",
        "These are the action skills with no exact installs=1 row. Exact installs stays absent when the API did not return that row. It is not filled from a trending row.",
        "",
        "| Skill | Exact match | Exact installs | Search status | Discarded unrelated | SHA-256 | Fetched at |",
        "| --- | --- | ---: | ---: | --- | --- | --- |",
    ])
    for row in notes.get("unseeded_action") or []:
        discarded = ", ".join(row.get("discarded_unrelated") or []) or "none"
        lines.append(
            "| {skill} | {exact} | {installs} | {status} | {discarded} | {sha} | {at} |".format(
                skill=cell(row.get("skillId")),
                exact=cell(row.get("exact_match")),
                installs=cell(row.get("installs")),
                status=cell(row.get("search_status")),
                discarded=cell(discarded),
                sha=cell(row.get("sha256")),
                at=cell(row.get("fetched_at")),
            )
        )
    if not notes.get("unseeded_action"):
        lines.append("| none | none | none | none | none | none | none |")
    lines.extend([
        "",
        "### Other skill directories",
        "",
        "| Skill | Group | Exact match | Exact installs | Search status |",
        "| --- | --- | --- | ---: | ---: |",
    ])
    for row in notes.get("other") or []:
        lines.append(
            "| {skill} | {group} | {exact} | {installs} | {status} |".format(
                skill=cell(row.get("skillId")),
                group=cell(row.get("group")),
                exact=cell(row.get("exact_match")),
                installs=cell(row.get("installs")),
                status=cell(row.get("search_status")),
            )
        )
    if not notes.get("other"):
        lines.append("| none | none | none | none | none |")
    lines.extend(["", "## Personas", ""])
    for persona in report.get("personas") or []:
        lines.append(f"## {persona.get('id')}. {persona.get('title')}")
        lines.append("")
        lines.append(persona.get("goal") or "")
        lines.append("")
        lines.append(
            "Friction score: {score}. Under 15: {under}. First value: {first}.".format(
                score=cell(persona.get("friction_score")),
                under=cell(persona.get("under_15_target")),
                first=cell(persona.get("first_value")),
            )
        )
        lines.append("")
        lines.append("| Step | Method | Status | Body bytes | SHA-256 | Fetched at | URL |")
        lines.append("| --- | --- | ---: | ---: | --- | --- | --- |")
        for hop in persona.get("hops") or []:
            lines.append(
                "| {step} | {method} | {status} | {bytes} | {sha} | {at} | {url} |".format(
                    step=cell(hop.get("step")),
                    method=cell(hop.get("method")),
                    status=cell(hop.get("status")),
                    bytes=cell(hop.get("body_bytes")),
                    sha=cell(hop.get("sha256")),
                    at=cell(hop.get("fetched_at")),
                    url=cell(hop.get("requested_url") or hop.get("url")),
                )
            )
        lines.append("")
        if persona.get("defects"):
            lines.append("Defects:")
            lines.append("")
            for item in persona["defects"]:
                lines.append(
                    "- `{code}` ({points} points) {url}: {detail}".format(
                        code=cell(item.get("code")),
                        points=cell(item.get("points")),
                        url=cell(item.get("url")),
                        detail=cell(item.get("detail")),
                    )
                )
            lines.append("")
    lines.extend([
        "## Run",
        "",
        "From the repository root:",
        "",
        "```bash",
        "python3 experiments/cold-agent-funnel-v3/test_run_funnel_v3.py",
        "python3 experiments/cold-agent-funnel-v3/run_funnel_v3.py --live \\",
        "  --json-out experiments/cold-agent-funnel-v3/results-2026-12-03.json \\",
        "  --md-out experiments/cold-agent-funnel-v3/BASELINE-V3-20261203.md",
        "```",
        "",
    ])
    return "\n".join(lines)


def atomic_write(path: str, text: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".funnel-v3-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, target)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wave 16 cold-agent funnel benchmark")
    parser.add_argument("--live", action="store_true", help="fetch the vetted public origins")
    parser.add_argument("--mock-origin", help="replay public URLs at an HTTP loopback origin")
    parser.add_argument("--json-out", default="experiments/cold-agent-funnel-v3/results-2026-12-03.json")
    parser.add_argument("--md-out", default="experiments/cold-agent-funnel-v3/BASELINE-V3-20261203.md")
    parser.add_argument("--only", help="comma separated persona ids; the partial report is not saved")
    parser.add_argument("--pace", type=float, default=None)
    parser.add_argument("--timeout", type=float, default=40.0)
    args = parser.parse_args(argv)
    if not args.live and not args.mock_origin:
        parser.print_help()
        return 2
    if args.live and args.mock_origin:
        print("Choose --live or --mock-origin.", file=sys.stderr)
        return 2
    only = None
    if args.only:
        only = {item.strip() for item in args.only.split(",") if item.strip()}
    pace = 0.08 if args.pace is None and args.live else (args.pace or 0.0)
    try:
        client = Client(mock_origin=args.mock_origin, timeout=args.timeout, pace=pace)
        report = run_benchmark(client, only=only)
        if only:
            print("Partial run was not saved.", file=sys.stderr)
            return 2
        write_report(report, args.json_out, args.md_out)
    except (PartialReport, MethodNotAllowed, RuntimeError, ValueError, OSError) as exc:
        print(scrub(str(exc), 300), file=sys.stderr)
        return 2
    print(f"wrote {args.json_out} and {args.md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
