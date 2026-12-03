#!/usr/bin/env python3
"""Ten-persona cold-agent funnel benchmark, wave 20.

Stdlib only. Read-only GET, HEAD, and OPTIONS, plus one JSON-RPC
initialize POST to https://ein.llc/mcp. Every request sends
X-Pilot-QA: 1 and a User-Agent that names contact@neomorphic.io.
The harness sends no payment and calls no tool.

v1, v2, and v3 numbers are copied from the committed baseline files.
A missing file stays missing. This run does not recompute old hashes.

Contact: contact@neomorphic.io
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import http.client
import json
import math
import os
import re
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

USER_AGENT = "Pilot-ColdAgentBench/4.0 (contact@neomorphic.io)"
QA_HEADER = "X-Pilot-QA"
QA_VALUE = "1"
CONTACT = "contact@neomorphic.io"
LINE_WARN = 6500
LINE_LIMIT = 8190
TARGET_FRICTION = 15
SHARD_BUDGET = 100_000
BULK_BYTES = 100_000
CLAIMED_UNIT_RECORDS = 305
MAX_BODY = 4_000_000
MAX_REDIRECTS = 5
SOURCE_REPO = "epistemedeus/x402-data-gateway-skills"
OWNER = "epistemedeus"
PAYMENT_NAME = "PAYMENT-REQUIRED"
EXPOSE_REQUIRED = ("PAYMENT-REQUIRED", "PAYMENT-RESPONSE")
ALLOW_REQUIRED = "PAYMENT-SIGNATURE"
READ_METHODS = ("GET", "HEAD", "OPTIONS")
RETRY_STATUSES = (403, 429, 503)
KNOWN_MCP_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_MCP_VERSION = "2025-03-26"
V1_BASELINE = "experiments/cold-agent-funnel-v1/baseline-20261202.json"
V2_BASELINE = "experiments/cold-agent-funnel-v2/baseline-v2-20261202.json"
V3_BASELINE = "experiments/cold-agent-funnel-v3/results-2026-12-03.json"
PRIOR_BASELINES = (("v1", V1_BASELINE), ("v2", V2_BASELINE), ("v3", V3_BASELINE))
ACP_COMMAND = "acp_feed_lint.py"
REGISTRY_COMMAND = "mcp_registry_lint.py"
BANNED_MAILBOX = "abuse" + "@"
BANNED_ENTITY = "neomorphic" + " llc"
SCALE_NOTE = (
    "v1, v2, and v3 friction scores and hop rows are copied from the committed baseline files. "
    "v4 friction scores the wave 20 route in this file. "
    "A v4 score is not a rescore of an earlier hop list. "
    "A SHA-256 left null in a prior file is copied as none and is not recomputed. "
    "v1 and v2 hops have no per-hop time, so their timestamp is the baseline file fetched_at."
)
QA_NOTE = (
    "Requests that send X-Pilot-QA: 1 are synthetic QA. "
    "They are excluded from demand and from revenue."
)
POST_NOTE = (
    "The only POST is one JSON-RPC initialize to https://ein.llc/mcp. "
    "The body does not include a payment signature and it does not call a tool. "
    "No merch mutation is requested."
)
CLAIM_NOTE = (
    "The task claimed 305 object records in units.json, four compact shards under 100000 body bytes, "
    "a live House API conformance index, a live House API receipt/verify route, "
    "and telemetry fields disk-daily-rollup and continuousHistory. "
    "Those figures are the claim. Measured columns come from this run's GET bodies. "
    "A match is reported only when the measured value meets the claim."
)
SHARD_NOTE = (
    "The four shard URLs are the compact files named in the v3 baseline: "
    "units-x402.json, units-mcp.json, units-a2a.json, and units-storefront.json. "
    "100000 body bytes is the v3 shard budget. Under that budget means the body is smaller than 100000 bytes."
)
SKILL_NOTE = (
    "Repo-scoped v1.4 keeps the exact token rule that the directory name equals the SKILL.md name, "
    "and it scopes the set to skills/*/SKILL.md on origin/main. "
    "This run GETs the skills.sh download URL for each directory. "
    "It does not run npx, it does not install a package, and it does not send a payment."
)

WEIGHTS = {
    "transport_error": (22, 44),
    "redirect_outside": (10, 20),
    "redirect_unresolved": (8, 16),
    "http_404": (12, 36),
    "http_405": (8, 24),
    "http_4xx": (10, 30),
    "http_5xx": (16, 32),
    "body_truncated": (10, 10),
    "static_lab_miss": (8, 16),
    "api_not_200": (8, 16),
    "receipt_verify_not_200": (8, 8),
    "receipt_verifier_not_200": (4, 4),
    "units_count_unreadable": (12, 12),
    "units_count_not_claim": (6, 6),
    "shard_missing": (12, 24),
    "shard_over_budget": (8, 16),
    "shard_not_json": (8, 8),
    "large_fetch": (4, 8),
    "knowledge_primary_404": (12, 12),
    "pagination_field_mismatch": (8, 8),
    "rules_not_on_landing": (6, 6),
    "escalation_not_linked": (8, 8),
    "sha_mismatch": (20, 20),
    "sha_unpublished": (10, 10),
    "sha_sources_disagree": (8, 8),
    "discovery_miss": (12, 12),
    "card_not_live": (14, 28),
    "mcp_manifest_miss": (8, 16),
    "mcp_get_unexpected": (8, 8),
    "allow_post_missing": (6, 6),
    "initialize_not_ok": (8, 8),
    "sample_command_missing": (10, 10),
    "lint_command_missing": (8, 8),
    "registry_not_ready": (8, 8),
    "placeholder_template": (8, 8),
    "skills_list_empty": (12, 12),
    "skill_name_mismatch": (4, 12),
    "skills_download_missing": (2, 14),
    "expected_402_missing": (18, 18),
    "payment_required_absent": (16, 16),
    "payment_required_undecodable": (16, 16),
    "bazaar_absent": (8, 8),
    "header_overflow": (16, 32),
    "header_warn": (6, 12),
    "cors_expose_missing": (10, 20),
    "options_not_2xx": (4, 8),
    "preflight_allow_missing": (8, 8),
    "head_status_drift": (4, 4),
    "example_url_absent": (16, 16),
    "example_url_outside": (8, 8),
    "audit_not_named_in_start": (6, 6),
    "catalog_unreadable": (10, 10),
    "privacy_flag": (12, 12),
    "badge_not_svg": (10, 10),
    "telemetry_shape": (8, 8),
    "telemetry_field_missing": (6, 12),
    "qa_excluded_not_incrementing": (8, 8),
    "first_value_missed": (12, 12),
    "status_copied_from_static": (20, 20),
}


def github_raw(path: str) -> str:
    return "https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/" + path.lstrip("/")


def download_url(name: str) -> str:
    if not SKILL_ID_RE.fullmatch(name or ""):
        raise ValueError("skill name is not a public id")
    return (
        "https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/"
        + name
    )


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
    "conformance_api": "https://api.neomorphic.io/api/lab/v1/conformance-index",
    "receipt_verifier": "https://neomorphic.io/lab/receipt-verifier/",
    "receipt_verify": "https://api.neomorphic.io/api/lab/v1/receipt/verify",
    "receipt_verifier_api": "https://api.neomorphic.io/api/lab/v1/receipt-verifier",
    "start": "https://samedaydesk.com/start.md",
    "desk_mcp": "https://samedaydesk.com/.well-known/mcp.json",
    "ein_mcp_json": "https://ein.llc/.well-known/mcp.json",
    "lab": "https://neomorphic.io/lab/",
    "lab_md": "https://neomorphic.io/lab/index.md",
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
    "badge": "https://api.neomorphic.io/api/lab/v1/badge.svg?experiment=doctor",
    "telemetry": "https://api.neomorphic.io/api/lab/v1/telemetry/summary",
}

SHARDS = (
    ("units-x402.json", URL["units_x402"]),
    ("units-mcp.json", URL["units_mcp"]),
    ("units-a2a.json", URL["units_a2a"]),
    ("units-storefront.json", URL["units_storefront"]),
)

NAMED_SURFACES = (
    ("units.json", "GET", URL["units"]),
    ("units-x402.json", "GET", URL["units_x402"]),
    ("units-mcp.json", "GET", URL["units_mcp"]),
    ("units-a2a.json", "GET", URL["units_a2a"]),
    ("units-storefront.json", "GET", URL["units_storefront"]),
    ("static conformance index", "GET", URL["conformance_index"]),
    ("house API conformance index", "GET", URL["conformance_api"]),
    ("static receipt verifier", "GET", URL["receipt_verifier"]),
    ("house API receipt verify", "GET", URL["receipt_verify"]),
    ("house API receipt verifier", "GET", URL["receipt_verifier_api"]),
    ("telemetry summary", "GET", URL["telemetry"]),
    ("ein.llc mcp GET", "GET", URL["ein_mcp"]),
    ("ein.llc mcp initialize", "POST", URL["ein_mcp"]),
    ("x402 catalog", "GET", URL["x402"]),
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
SKILL_ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,95}")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SHA_RE = re.compile(r"SHA-256\s*:?\s*(?:`|<code>)?\s*([a-fA-F0-9]{64})", re.I)
ASSIGN_RE = re.compile(
    r"^(KNOWLEDGE_URL|KNOWLEDGE_TWIN_URL)\s*=\s*\"(https://[^\"]+)\"",
    re.M,
)
USD_RE = re.compile(r"\$[0-9]+(?:\.[0-9]{2})?")
ENTITY_RE = re.compile(re.escape("Neomorphic") + r"\s+" + "LLC", re.I)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def path_inside_v4(path: str) -> bool:
    root = (repo_root() / "experiments" / "cold-agent-funnel-v4").resolve()
    resolved = Path(path).resolve()
    return resolved == root or root in resolved.parents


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
    cleaned = ENTITY_RE.sub("the operator", cleaned)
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
        return {str(key): scrub_tree(item) for key, item in value.items()}
    return value


def assert_public_copy(text: str) -> None:
    if "\u2014" in text or "\u2013" in text:
        raise RuntimeError("output contains an em dash or an en dash")
    lowered = text.lower()
    if BANNED_MAILBOX in lowered:
        raise RuntimeError("output contains a forbidden mailbox")
    if BANNED_ENTITY in lowered:
        raise RuntimeError("output contains a banned entity label")
    emails = {item.lower() for item in EMAIL_RE.findall(text)}
    extra = emails - {CONTACT}
    if extra:
        raise RuntimeError("output contains an unexpected mailbox")


def token_estimate(body_bytes: int) -> int:
    if body_bytes <= 0:
        return 0
    return (body_bytes + 3) // 4


def on_vetted_host(url: str) -> bool:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    if any(key.lower() in CREDENTIAL_QUERY_KEYS for key, _ in pairs):
        return False
    return (
        parts.scheme == "https"
        and parts.hostname in VETTED_HOSTS
        and parts.username is None
        and parts.fragment == ""
        and parts.port in (None, 443)
    )


def public_url(url: str) -> str:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return "[invalid URL]"
    if parts.username or parts.fragment:
        return "[credential or fragment omitted]"
    pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    if any(key.lower() in CREDENTIAL_QUERY_KEYS for key, _ in pairs):
        return "[credential query omitted]"
    host = parts.hostname or ""
    if host not in VETTED_HOSTS:
        return "[outside benchmark URL]"
    netloc = host
    if parts.port and parts.port != 443:
        netloc = f"{host}:{parts.port}"
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, parts.query, ""))


def _check_url_map() -> None:
    for key, url in URL.items():
        if not on_vetted_host(url):
            raise RuntimeError(f"URL map left the vetted set: {key}")
        if public_url(url) != url:
            raise RuntimeError(f"URL map is not stable: {key}")


_check_url_map()


class MethodNotAllowed(Exception):
    """Raised when a caller asks for a method this harness will not send."""


class PartialReport(Exception):
    """Raised when the report is incomplete and must not be saved."""


class SkillListError(Exception):
    """Raised when origin/main skill paths cannot be listed."""


def header_pairs(message) -> list[tuple[str, str]]:
    pairs = []
    for key, value in message.items():
        pairs.append((str(key), str(value)))
    return pairs


def header_block_bytes(status_line: str, pairs: list[tuple[str, str]]) -> tuple[int, int]:
    longest = len(status_line.encode("iso-8859-1", "replace"))
    total = longest
    for key, value in pairs:
        line = len(f"{key}: {value}\r\n".encode("iso-8859-1", "replace"))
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


def allow_methods(value: str | None) -> list[str] | None:
    if value is None:
        return None
    found = []
    for part in str(value).split(","):
        item = part.strip().strip('"').upper()
        if item and item not in found:
            found.append(item)
    return found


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
        parsed = json.loads(base64.b64decode(padded, validate=False))
    if not isinstance(parsed, dict):
        raise ValueError("PAYMENT-REQUIRED was not a JSON object")
    return parsed


def bazaar_view(hop: "Hop") -> dict:
    """Record whether extensions.bazaar is present. Do not copy prices or payees."""
    value = hop.header("payment-required")
    view = {
        "payment_required_present": bool(value),
        "decoded": False,
        "extensions_bazaar_present": False,
        "bazaar_value_type": None,
        "bazaar_keys": [],
        "x402_version": None,
        "accepts_count": None,
        "accept_has_amount_key": None,
        "accept_has_pay_to_key": None,
    }
    if not value:
        return view
    try:
        document = decode_payment_required(value)
    except (ValueError, RecursionError, UnicodeError, binascii.Error):
        return view
    view["decoded"] = True
    version = document.get("x402Version")
    if type(version) is int:
        view["x402_version"] = version
    extensions = document.get("extensions")
    bazaar = extensions.get("bazaar") if isinstance(extensions, dict) else None
    view["extensions_bazaar_present"] = bazaar is not None
    if isinstance(bazaar, dict):
        view["bazaar_value_type"] = "object"
        view["bazaar_keys"] = sorted(str(key) for key in bazaar.keys())[:12]
    elif bazaar is not None:
        view["bazaar_value_type"] = type(bazaar).__name__
    accepts = document.get("accepts")
    if isinstance(accepts, list):
        view["accepts_count"] = len(accepts)
        view["accept_has_amount_key"] = any(isinstance(item, dict) and "amount" in item for item in accepts)
        view["accept_has_pay_to_key"] = any(
            isinstance(item, dict) and ("payTo" in item or "payee" in item)
            for item in accepts
        )
    return view


def payment_line_bytes(value: str) -> int:
    return len(PAYMENT_NAME) + 2 + len(value) + 2


def measure_challenge(hop: "Hop") -> dict:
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
    view = bazaar_view(hop)
    measurement["decoded"] = view["decoded"]
    measurement["extensions_bazaar_present"] = view["extensions_bazaar_present"]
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


def build_initialize_body(protocol_version: str) -> bytes:
    if protocol_version not in KNOWN_MCP_VERSIONS:
        raise ValueError("refusing an unrecognized protocol version")
    document = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": protocol_version,
            "capabilities": {},
            "clientInfo": {"name": "Pilot-ColdAgentBench", "version": "4.0"},
        },
    }
    return json.dumps(document, separators=(",", ":"), sort_keys=True).encode("utf-8")


def describe_initialize_request(body: bytes) -> dict:
    document = json.loads(body.decode("utf-8"))
    method = document.get("method")
    params = document.get("params") if isinstance(document.get("params"), dict) else {}
    blob = body.decode("utf-8").lower()
    banned = ("tools/call", "checkout", "purchase", "payto", "payment-signature", "amount")
    return {
        "jsonrpc": document.get("jsonrpc"),
        "method": method,
        "protocol_version": params.get("protocolVersion") if isinstance(params.get("protocolVersion"), str) else None,
        "has_payment_signature": "payment" in blob,
        "calls_tool": method == "tools/call" or "tools/call" in blob,
        "mutates_merch": method != "initialize" or any(token in blob for token in banned),
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "body_bytes": len(body),
    }


def choose_protocol_version(text: str) -> tuple[str, str]:
    for version in KNOWN_MCP_VERSIONS:
        if version in text:
            return version, "get_body"
    return DEFAULT_MCP_VERSION, "default_" + DEFAULT_MCP_VERSION


def parse_json_or_sse(body: bytes):
    parsed = loads_json(body)
    if parsed is not None:
        return parsed
    text = body.decode("utf-8", "replace")
    for line in text.splitlines():
        if not line.startswith("data:"):
            continue
        raw = line[5:].strip()
        if not raw or raw == "[DONE]":
            continue
        try:
            return json.loads(raw)
        except ValueError:
            continue
    return None


def json_type(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int) and not isinstance(value, bool):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def preview_value(value):
    if value is None or isinstance(value, (bool, int, float)) and not isinstance(value, bool):
        return value
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return scrub(value, 80)
    if isinstance(value, list):
        return {"length": len(value)}
    if isinstance(value, dict):
        return {"keys": [str(key) for key in list(value.keys())[:12]]}
    return None


def find_key_paths(value, key: str, prefix: str = "$", found: list | None = None, cap: int = 8) -> list:
    if found is None:
        found = []
    if len(found) >= cap:
        return found
    if isinstance(value, str) and value == key:
        found.append({
            "path": prefix,
            "type": "str",
            "preview": preview_value(value),
            "match": "value",
        })
        return found
    if isinstance(value, dict):
        for child_key, child in value.items():
            path = f"{prefix}.{child_key}"
            if child_key == key:
                found.append({
                    "path": path,
                    "type": json_type(child),
                    "preview": preview_value(child),
                    "match": "key",
                })
                if len(found) >= cap:
                    return found
            find_key_paths(child, key, path, found, cap)
            if len(found) >= cap:
                return found
    elif isinstance(value, list):
        for index, child in enumerate(value[:40]):
            find_key_paths(child, key, f"{prefix}[{index}]", found, cap)
            if len(found) >= cap:
                return found
    return found


def unit_records(payload) -> tuple[list, str, int | None]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)], "top_level_list", len(payload)
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        data = payload["data"]
        return [item for item in data if isinstance(item, dict)], "data", len(data)
    return [], "unreadable", None


def published_shas(text: str) -> list[str]:
    found = []
    for item in SHA_RE.findall(text):
        lowered = item.lower()
        if lowered not in found:
            found.append(lowered)
    return found


def assigned_knowledge(text: str) -> dict[str, str]:
    found = {}
    for name, url in ASSIGN_RE.findall(text):
        found[name] = url
    return found


def text_if_200(hop: "Hop") -> str:
    if hop.status == 200 and hop.body and not hop.truncated:
        return hop.text()
    return ""


def has_usd(text: str) -> bool:
    return USD_RE.search(text) is not None


def card_is_live(hop: "Hop") -> bool:
    if hop.status != 200 or not hop.body or hop.truncated:
        return False
    payload = loads_json(hop.body)
    if not isinstance(payload, dict):
        return False
    name = payload.get("name")
    skills = payload.get("skills")
    return isinstance(name, str) and bool(name.strip()) and isinstance(skills, list)


def seller_example(payload) -> str | None:
    """Return only a published exampleUrl. Do not invent a route."""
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
    return None


def is_svg(hop: "Hop") -> bool:
    if hop.status != 200 or not hop.body or hop.truncated:
        return False
    ctype = (hop.content_type or "").split(";", 1)[0].strip().lower()
    body = hop.body.lstrip()
    looks_like = body.startswith(b"<svg") or body.startswith(b"<?xml") or b"<svg" in body[:200]
    return ctype == "image/svg+xml" and looks_like and b"</svg>" in hop.body


def summary_view(hop: "Hop") -> dict | None:
    if hop.status != 200 or hop.truncated:
        return None
    payload = loads_json(hop.body)
    if not isinstance(payload, dict):
        return None
    privacy = payload.get("privacy") if isinstance(payload.get("privacy"), dict) else {}
    count = payload.get("qaExcludedCount")
    if type(count) is not int or count < 0:
        count = None
    schema = payload.get("schema")
    return {
        "schema": schema if isinstance(schema, str) else None,
        "qaExcludedCount": count,
        "piiStored": privacy.get("piiStored", payload.get("piiStored")),
        "rawIpStored": privacy.get("rawIpStored", payload.get("rawIpStored")),
    }


def registry_issues(server_text: str, glama_text: str) -> list[str]:
    issues = []
    if "YOUR-" in server_text or "{{" in server_text:
        issues.append("server.json still contains placeholders")
    if "YOUR-" in glama_text or "{{" in glama_text:
        issues.append("glama.json still contains placeholders")
    server = loads_json(server_text.encode("utf-8"))
    glama = loads_json(glama_text.encode("utf-8"))
    if not isinstance(server, dict):
        issues.append("server.json is not a JSON object")
    else:
        name = server.get("name")
        if not isinstance(name, str) or not name.strip():
            issues.append("server.json name is empty")
        description = server.get("description")
        if isinstance(description, str) and len(description) > 100:
            issues.append("server.json description is over 100 characters")
    if not isinstance(glama, dict):
        issues.append("glama.json is not a JSON object")
    else:
        maintainers = glama.get("maintainers")
        if not isinstance(maintainers, list) or not maintainers:
            issues.append("glama.json maintainers is empty")
    return issues


def frontmatter_name(text: str) -> str | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("name:"):
            value = line.split(":", 1)[1].strip().strip("\"'")
            return value or None
    return None


def main_skill_paths(root: Path, ref: str | None) -> tuple[list[str], str]:
    if ref is None:
        base = root / "skills"
        paths = []
        if base.is_dir():
            for child in sorted(path for path in base.iterdir() if path.is_dir()):
                if (child / "SKILL.md").is_file():
                    paths.append(f"skills/{child.name}/SKILL.md")
        return paths, "fixture-tree"
    try:
        output = subprocess.check_output(
            ["git", "-C", str(root), "ls-tree", "-r", "--name-only", ref],
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except (subprocess.CalledProcessError, OSError, subprocess.TimeoutExpired) as exc:
        raise SkillListError(scrub(f"could not list {ref}: {type(exc).__name__}", 200)) from exc
    paths = []
    for line in output.decode("utf-8", "replace").splitlines():
        parts = line.split("/")
        if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
            paths.append(line)
    return sorted(paths), ref


def ref_commit(root: Path, ref: str | None) -> str | None:
    if not ref:
        return None
    try:
        output = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", ref],
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except (subprocess.CalledProcessError, OSError, subprocess.TimeoutExpired):
        return None
    commit = output.decode("utf-8", "replace").strip()
    if len(commit) == 40 and all(char in "0123456789abcdef" for char in commit):
        return commit
    return None


def read_skill_bytes(root: Path, ref: str | None, relpath: str) -> bytes:
    if ref is None:
        return (root / relpath).read_bytes()
    return subprocess.check_output(
        ["git", "-C", str(root), "show", f"{ref}:{relpath}"],
        stderr=subprocess.DEVNULL,
        timeout=30,
    )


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
        if self.retried:
            item["retried"] = True
        if self.error:
            item["error"] = scrub(self.error, 240)
        if self.redirect_to:
            item["redirect_to"] = public_url(self.redirect_to)
        return item


class Client:
    """HTTP client. GET, HEAD, and OPTIONS, plus one initialize POST."""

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
        self.post_count = 0
        self.initialize_body = b""
        self.initialize_version = ""
        self._ssl = ssl.create_default_context()

    def fetch(self, method: str, url: str, step: str) -> list[Hop]:
        method = method.upper()
        if method not in READ_METHODS:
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

    def post_initialize(self, url: str, step: str, protocol_version: str) -> Hop:
        if self.post_count:
            raise MethodNotAllowed("POST")
        self._assert_initialize_url(url)
        body = build_initialize_body(protocol_version)
        described = describe_initialize_request(body)
        if described["method"] != "initialize" or described["calls_tool"] or described["has_payment_signature"] or described["mutates_merch"]:
            raise MethodNotAllowed("POST")
        self.post_count += 1
        self.initialize_body = body
        self.initialize_version = protocol_version
        return self._once(
            "POST",
            url,
            url,
            step,
            body=body,
            accept="application/json, text/event-stream",
            extra_headers={
                "Content-Type": "application/json",
                "MCP-Protocol-Version": protocol_version,
            },
        )

    def _assert_initialize_url(self, url: str) -> None:
        parts = urllib.parse.urlsplit(url)
        if (
            parts.scheme != "https"
            or parts.hostname != "ein.llc"
            or parts.path != "/mcp"
            or parts.username
            or parts.query
            or parts.fragment
            or parts.port not in (None, 443)
        ):
            raise MethodNotAllowed("POST")

    def _should_retry(self, hop: Hop) -> bool:
        if hop.method == "POST":
            return False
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
        if self.mock_origin:
            parts = urllib.parse.urlsplit(url)
            if f"{parts.scheme}://{parts.netloc}" == self.mock_origin:
                return True
        return on_vetted_host(url)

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

    def _once(
        self,
        method: str,
        url: str,
        requested: str,
        step: str,
        body: bytes | None = None,
        accept: str = "*/*",
        extra_headers: dict | None = None,
    ) -> Hop:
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
            "Accept": accept,
            "Connection": "close",
        }
        if extra_headers:
            headers.update(extra_headers)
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
            connection.request(method, target, body=body, headers=headers)
            response = connection.getresponse()
            pairs = header_pairs(response.headers)
            version = response.version or 11
            major, minor = divmod(version, 10)
            reason = response.reason or ""
            status_line = f"HTTP/{major}.{minor} {response.status} {reason}\r\n"
            block, longest = header_block_bytes(status_line, pairs)
            truncated = False
            if method == "HEAD":
                payload = b""
            else:
                payload = response.read(MAX_BODY + 1)
                if len(payload) > MAX_BODY:
                    truncated = True
                    payload = b""
            elapsed = int((time.perf_counter() - started) * 1000)
            return Hop(
                step=step,
                method=method,
                url=url,
                requested_url=requested,
                status=response.status,
                reason=reason,
                content_type=header_get(pairs, "content-type"),
                body=payload,
                body_bytes=MAX_BODY if truncated else len(payload),
                header_block_bytes=block,
                longest_header_line=longest,
                elapsed_ms=elapsed,
                fetched_at=utc_now(),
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
    if hop.error and "outside" in hop.error:
        return defect("redirect_outside", hop.url, hop.step, hop.error)
    if hop.error and hop.status is None:
        return defect("transport_error", hop.url, hop.step, hop.error)
    if hop.truncated:
        return defect("body_truncated", hop.url, hop.step, "response body exceeded the read cap and was discarded")
    if hop.status is None:
        return defect("transport_error", hop.url, hop.step, hop.error or "no status")
    if hop.status == 402 or 200 <= hop.status < 300:
        return None
    if 300 <= hop.status < 400:
        return defect("redirect_unresolved", hop.url, hop.step, f"final status {hop.status} is a redirect")
    if hop.status == 404:
        return defect("http_404", hop.url, hop.step, f"GET returned {hop.status}")
    if hop.status == 405:
        allow = hop.header("allow") or "absent"
        return defect("http_405", hop.url, hop.step, f"returned 405. Allow is {allow}.")
    if 400 <= hop.status < 500:
        return defect("http_4xx", hop.url, hop.step, f"returned {hop.status}")
    if hop.status >= 500:
        return defect("http_5xx", hop.url, hop.step, f"returned {hop.status}")
    return None


def chain_summary(hops: list[Hop], requested: str) -> dict:
    first = hops[0]
    last = final_hop(hops)
    return {
        "requested_url": public_url(requested),
        "exact_status": first.status,
        "final_status": last.status,
        "final_url": public_url(last.url),
        "body_bytes": last.body_bytes,
        "sha256": hop_sha256(last),
        "fetched_at": first.fetched_at,
        "redirected": public_url(first.url) != public_url(last.url),
    }


def shard_note(hop: Hop) -> dict:
    payload = loads_json(hop.body) if hop.status == 200 and not hop.truncated else None
    records = None
    protocol = None
    valid = False
    if isinstance(payload, dict):
        protocol = payload.get("protocol") if isinstance(payload.get("protocol"), str) else None
        if isinstance(payload.get("data"), list):
            records = len(payload["data"])
            valid = True
    under = bool(hop.status == 200 and not hop.truncated and hop.body_bytes < SHARD_BUDGET)
    return {
        "url": public_url(hop.url),
        "status": hop.status,
        "body_bytes": hop.body_bytes,
        "sha256": hop_sha256(hop),
        "fetched_at": hop.fetched_at,
        "under_100000": under,
        "at_or_under_100000": bool(hop.status == 200 and not hop.truncated and hop.body_bytes <= SHARD_BUDGET),
        "valid_json_shard": valid,
        "records": records,
        "protocol": scrub(protocol, 40) if protocol else None,
    }


def add_shard(result: "PersonaResult", hop: Hop) -> None:
    if hop.status is None:
        result.defects.append(defect("transport_error", hop.url, hop.step, hop.error or "no status"))
    elif hop.truncated:
        result.defects.append(defect("body_truncated", hop.url, hop.step, "shard body exceeded the read cap and was discarded"))
    elif hop.status != 200:
        result.defects.append(defect("shard_missing", hop.url, hop.step, f"GET returned {hop.status}"))
    else:
        note = shard_note(hop)
        if not note["valid_json_shard"]:
            result.defects.append(defect(
                "shard_not_json",
                hop.url,
                hop.step,
                "shard body was not a JSON object with a data array",
            ))
        if hop.body_bytes >= SHARD_BUDGET:
            result.defects.append(defect(
                "shard_over_budget",
                hop.url,
                hop.step,
                f"shard body is {hop.body_bytes} bytes. Under budget means below {SHARD_BUDGET}.",
            ))
    note = shard_note(hop)
    result.notes.setdefault("shards", []).append(note)
    if note["under_100000"] and note["valid_json_shard"]:
        result.mark(f"compact shard {public_url(hop.url)} is under {SHARD_BUDGET} bytes")


def add_large_fetch(result: "PersonaResult", hop: Hop) -> None:
    if hop.status == 200 and not hop.truncated and hop.body_bytes > BULK_BYTES:
        result.defects.append(defect(
            "large_fetch",
            hop.url,
            hop.step,
            f"fetched {hop.body_bytes} body bytes. Threshold is {BULK_BYTES}.",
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

    def take(self, hops: list[Hop]) -> Hop:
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
            "notes": self.notes,
            "aborted": False,
        }


def fetch_chain(client: Client, result: PersonaResult, method: str, url: str, step: str, absorb: bool = True) -> tuple[list[Hop], Hop]:
    hops = client.fetch(method, url, step)
    result.hops.extend(hops)
    last = final_hop(hops)
    if absorb:
        found = classify_status(last)
        if found:
            result.defects.append(found)
    return hops, last


def open_card(client: Client, result: PersonaResult, url: str, legacy: str, step: str) -> None:
    _hops, hop = fetch_chain(client, result, "GET", url, step, absorb=False)
    if card_is_live(hop):
        result.mark(f"agent card {public_url(url)} has a name and skills")
        result.notes.setdefault("cards", []).append({"url": public_url(url), "live": True, "legacy_fetched": False})
        return
    result.defects.append(defect(
        "card_not_live",
        url,
        step,
        f"GET returned {hop.status} and the body is not a JSON card with name and skills",
    ))
    _legacy_hops, legacy_hop = fetch_chain(client, result, "GET", legacy, step + " legacy", absorb=False)
    live = card_is_live(legacy_hop)
    if live:
        result.mark(f"legacy agent card {public_url(legacy)} has a name and skills")
    else:
        result.defects.append(defect(
            "card_not_live",
            legacy,
            step + " legacy",
            f"legacy GET returned {legacy_hop.status} and the body is not a JSON card with name and skills",
        ))
    result.notes.setdefault("cards", []).append({
        "url": public_url(url),
        "live": False,
        "legacy_fetched": True,
        "legacy_url": public_url(legacy),
        "legacy_live": live,
    })


def add_mcp_manifest(result: PersonaResult, hop: Hop) -> None:
    payload = loads_json(hop.body) if hop.status == 200 and not hop.truncated else None
    name = payload.get("name") if isinstance(payload, dict) else None
    if hop.status == 200 and isinstance(name, str) and name.strip():
        result.mark(f"mcp manifest {public_url(hop.url)} names {scrub(name, 80)}")
        result.notes.setdefault("mcp_manifests", []).append({
            "url": public_url(hop.url),
            "status": hop.status,
            "body_bytes": hop.body_bytes,
            "sha256": hop_sha256(hop),
            "name": scrub(name, 80),
        })
        return
    result.defects.append(defect(
        "mcp_manifest_miss",
        hop.url,
        hop.step,
        f"GET returned {hop.status} and the body is not a JSON manifest with a name",
    ))


def persona_seller(client: Client) -> dict:
    result = PersonaResult(
        "p1",
        "x402 API seller, 8190 byte and CORS",
        "Read the doctor and the shim, count units.json, measure the four compact shards, and split the conformance index from its House API twin.",
        started=time.perf_counter(),
    )
    _hops, doctor = fetch_chain(client, result, "GET", URL["doctor"], "discover doctor page")
    _hops, doctor_md = fetch_chain(client, result, "GET", URL["doctor_md"], "read doctor markdown")
    landing = "\n".join(part for part in (text_if_200(doctor), text_if_200(doctor_md)) if part)
    html_shas = published_shas(text_if_200(doctor))
    md_shas = published_shas(text_if_200(doctor_md))
    if html_shas and md_shas and html_shas != md_shas:
        result.defects.append(defect(
            "sha_sources_disagree",
            URL["doctor"],
            "discover doctor page",
            "doctor HTML and doctor markdown publish different SHA-256 values",
        ))
    expected = (html_shas or md_shas or [None])[0]
    if expected is None:
        result.defects.append(defect("sha_unpublished", URL["doctor"], "discover doctor page", "doctor page did not publish a SHA-256"))
    if "8190" not in landing or "access-control-expose-headers" not in landing.lower():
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
    _hops, shim = fetch_chain(client, result, "GET", URL["shim"], "download x402-doctor.py")
    digest = hashlib.sha256(shim.body).hexdigest() if shim.status == 200 and shim.body and not shim.truncated else None
    result.notes["shim_sha256"] = digest
    result.notes["published_sha256"] = expected
    result.notes["sha256_match"] = bool(expected and digest == expected)
    if expected and digest and digest != expected:
        result.defects.append(defect(
            "sha_mismatch",
            URL["shim"],
            "download x402-doctor.py",
            "downloaded SHA-256 does not equal the published SHA-256",
        ))
    if result.notes["sha256_match"]:
        result.mark("verified doctor shim SHA-256")
    assignments = assigned_knowledge(text_if_200(shim))
    grouped: dict[str, list[str]] = {}
    for name, url in assignments.items():
        grouped.setdefault(url, []).append(name)
    for url, names in grouped.items():
        step = "shim " + ",".join(names)
        if not on_vetted_host(url):
            result.defects.append(defect("redirect_outside", url, step, "shim knowledge URL is outside the vetted hosts"))
            continue
        _hops, hop = fetch_chain(client, result, "GET", url, step)
        add_large_fetch(result, hop)
        if "KNOWLEDGE_URL" in names and hop.status == 404:
            result.defects.append(defect(
                "knowledge_primary_404",
                url,
                step,
                "the shim assigns KNOWLEDGE_URL and that GET returned 404",
            ))
    _hops, units = fetch_chain(client, result, "GET", URL["units"], "query commons units")
    add_large_fetch(result, units)
    payload = loads_json(units.body) if units.status == 200 and not units.truncated else None
    records, source, data_length = unit_records(payload) if payload is not None else ([], "unreadable", None)
    measured = len(records) if source != "unreadable" else None
    units_note = {
        "claimed_records": CLAIMED_UNIT_RECORDS,
        "measured_records": measured,
        "count_source": source,
        "data_length": data_length,
        "exact_status": chain_summary(_hops, URL["units"])["exact_status"],
        "final_status": units.status,
        "body_bytes": units.body_bytes,
        "sha256": hop_sha256(units),
        "fetched_at": units.fetched_at,
        "url": public_url(URL["units"]),
        "claim_met": measured == CLAIMED_UNIT_RECORDS and units.status == 200 and not units.truncated,
    }
    result.notes["units"] = units_note
    if source == "unreadable":
        result.defects.append(defect(
            "units_count_unreadable",
            URL["units"],
            "query commons units",
            f"units.json final status {units.status} did not yield a data array of objects",
        ))
    else:
        result.mark(f"measured {measured} object records in units.json")
        if measured != CLAIMED_UNIT_RECORDS:
            result.defects.append(defect(
                "units_count_not_claim",
                URL["units"],
                "query commons units",
                f"measured {measured} object records in {source}. The task claim is {CLAIMED_UNIT_RECORDS}. data_length is {data_length}.",
            ))
    for label, url in SHARDS:
        _hops, hop = fetch_chain(client, result, "GET", url, f"fetch {label}", absorb=False)
        add_shard(result, hop)
    shards = result.notes.get("shards") or []
    result.notes["shard_claim"] = {
        "budget_bytes": SHARD_BUDGET,
        "shard_count": len(shards),
        "all_under_100000": bool(shards) and all(item.get("under_100000") and item.get("valid_json_shard") for item in shards) and len(shards) == 4,
    }
    _hops, static_hop = fetch_chain(client, result, "GET", URL["conformance_index"], "fetch static conformance index")
    _hops, api_hop = fetch_chain(client, result, "GET", URL["conformance_api"], "fetch house API conformance index", absorb=False)
    twin = {
        "static_url": public_url(URL["conformance_index"]),
        "static_status": static_hop.status,
        "static_body_bytes": static_hop.body_bytes,
        "static_sha256": hop_sha256(static_hop),
        "static_fetched_at": static_hop.fetched_at,
        "api_url": public_url(URL["conformance_api"]),
        "api_status": api_hop.status,
        "api_body_bytes": api_hop.body_bytes,
        "api_sha256": hop_sha256(api_hop),
        "api_fetched_at": api_hop.fetched_at,
        "status_copied_from_static": False,
        "same_status": static_hop.status == api_hop.status,
    }
    result.notes["conformance_twin"] = twin
    if static_hop.status != 200:
        result.defects.append(defect("static_lab_miss", URL["conformance_index"], "fetch static conformance index", f"static GET returned {static_hop.status}"))
    if api_hop.status != 200:
        result.defects.append(defect(
            "api_not_200",
            URL["conformance_api"],
            "fetch house API conformance index",
            f"House API GET returned {api_hop.status}. Static Lab status was {static_hop.status} and was not reused.",
        ))
    else:
        result.mark("house API conformance index returned 200")
    fetch_chain(client, result, "GET", URL["start"], "follow escalation start.md")
    return result.finish()


def persona_builder(client: Client) -> dict:
    result = PersonaResult(
        "p2",
        "MCP server builder",
        "Read the mcp-wire-check docs, the compact MCP shard, and knowledge page 1.",
        started=time.perf_counter(),
    )
    for step, url in (
        ("fetch repository README", URL["github_readme"]),
        ("fetch mcp-wire-check action README", URL["github_action"]),
        ("fetch mcp-wire-check skill", URL["github_skill"]),
    ):
        fetch_chain(client, result, "GET", url, step)
    _hops, shard = fetch_chain(client, result, "GET", URL["units_mcp"], "fetch units-mcp.json", absorb=False)
    add_shard(result, shard)
    _hops, manifest = fetch_chain(client, result, "GET", URL["desk_mcp"], "fetch samedaydesk mcp.json", absorb=False)
    add_mcp_manifest(result, manifest)
    _hops, knowledge = fetch_chain(client, result, "GET", URL["knowledge"], "knowledge page 1")
    add_large_fetch(result, knowledge)
    payload = loads_json(knowledge.body) if knowledge.status == 200 and not knowledge.truncated else None
    if isinstance(payload, dict) and "next_cursor" in payload and "nextCursor" not in payload:
        result.defects.append(defect(
            "pagination_field_mismatch",
            URL["knowledge"],
            "knowledge page 1",
            "page 1 has next_cursor and does not have nextCursor. This run does not walk later pages.",
        ))
    if knowledge.status == 200:
        result.mark("knowledge page returned a document")
    return result.finish()


def persona_a2a(client: Client) -> dict:
    result = PersonaResult(
        "p3",
        "A2A agent developer",
        "Look for a2a-card-lint on the lab index, then read the A2A shard, the agent cards, and ein.llc mcp.json.",
        started=time.perf_counter(),
    )
    _hops, lab = fetch_chain(client, result, "GET", URL["lab"], "open lab index")
    _hops, lab_md = fetch_chain(client, result, "GET", URL["lab_md"], "open lab markdown")
    text = "\n".join(part for part in (text_if_200(lab), text_if_200(lab_md)) if part)
    if "a2a-card-lint" in text:
        result.mark("lab text names a2a-card-lint")
    elif lab.status == 200 or lab_md.status == 200:
        result.defects.append(defect(
            "discovery_miss",
            URL["lab"],
            "open lab index",
            "lab HTML and the lab markdown do not contain a2a-card-lint",
        ))
    _hops, shard = fetch_chain(client, result, "GET", URL["units_a2a"], "fetch units-a2a.json", absorb=False)
    add_shard(result, shard)
    open_card(client, result, URL["ein_card"], URL["ein_legacy_card"], "fetch ein.llc agent card")
    open_card(client, result, URL["desk_card"], URL["desk_legacy_card"], "fetch samedaydesk agent card")
    _hops, manifest = fetch_chain(client, result, "GET", URL["ein_mcp_json"], "fetch ein.llc mcp.json", absorb=False)
    add_mcp_manifest(result, manifest)
    return result.finish()


def persona_storefront(client: Client) -> dict:
    result = PersonaResult(
        "p4",
        "Agentic storefront, WebMCP, and UCP builder",
        "Read the lab builder pages, the compact storefront shard, and the storefront templates.",
        started=time.perf_counter(),
    )
    for step, url in (
        ("fetch ucp discovery", URL["ucp"]),
        ("fetch webmcp tools", URL["webmcp"]),
        ("fetch agent hook packs", URL["hooks"]),
        ("fetch 402 spend signal", URL["spend"]),
    ):
        _hops, hop = fetch_chain(client, result, "GET", url, step)
        if hop.status == 200:
            result.mark(f"lab page {public_url(url)} returned 200")
    _hops, shard = fetch_chain(client, result, "GET", URL["units_storefront"], "fetch units-storefront.json", absorb=False)
    add_shard(result, shard)
    fetch_chain(client, result, "GET", URL["lab_auth"], "fetch live lab AUTH.md")
    fetch_chain(client, result, "GET", URL["lab_billing"], "fetch live lab BILLING.md")
    _hops, auth = fetch_chain(client, result, "GET", URL["github_auth"], "fetch AUTH.md template")
    _hops, billing = fetch_chain(client, result, "GET", URL["github_billing"], "fetch BILLING.md template")
    placeholder_urls = []
    for hop in (auth, billing):
        if hop.status == 200 and ("{{" in hop.text() or "YOUR-" in hop.text()):
            placeholder_urls.append(public_url(hop.url))
    if placeholder_urls:
        result.defects.append(defect(
            "placeholder_template",
            URL["github_auth"],
            "fetch AUTH.md template",
            "template still contains placeholders: " + ", ".join(placeholder_urls),
        ))
    return result.finish()


def challenge_defects(hop: Hop, measurement: dict) -> list[dict]:
    found = []
    if hop.status != 402:
        found.append(defect("expected_402_missing", hop.url, hop.step, f"unpaid GET returned {hop.status}, not 402"))
    if hop.status == 402 and not measurement["payment_required_present"]:
        found.append(defect("payment_required_absent", hop.url, hop.step, "HTTP 402 did not include PAYMENT-REQUIRED"))
    elif measurement["payment_required_present"] and not measurement["decoded"]:
        found.append(defect(
            "payment_required_undecodable",
            hop.url,
            hop.step,
            "PAYMENT-REQUIRED was not a JSON object or base64 JSON object",
        ))
    if measurement["band"] == "overflow":
        found.append(defect("header_overflow", hop.url, hop.step, f"a challenge header size is above {LINE_LIMIT} bytes"))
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
    if hop.status == 402 and measurement["decoded"] and not measurement["extensions_bazaar_present"]:
        found.append(defect(
            "bazaar_absent",
            hop.url,
            hop.step,
            "decoded PAYMENT-REQUIRED has no extensions.bazaar value",
        ))
    return found


def persona_buyer(client: Client) -> dict:
    result = PersonaResult(
        "p5",
        "Autonomous buyer, paid seller audit",
        "Read start.md, follow only the published seller-integrity-audit exampleUrl, and GET receipt/verify without copying another status onto it.",
        started=time.perf_counter(),
    )
    _hops, start = fetch_chain(client, result, "GET", URL["start"], "read samedaydesk start.md")
    if start.status == 200:
        result.mark("start.md returned 200")
        if "seller-integrity-audit" not in start.text():
            result.defects.append(defect(
                "audit_not_named_in_start",
                URL["start"],
                "read samedaydesk start.md",
                "start.md does not contain seller-integrity-audit. The example URL is taken only from the x402 catalog.",
            ))
    _hops, catalog = fetch_chain(client, result, "GET", URL["x402"], "read x402 catalog", absorb=False)
    payload = loads_json(catalog.body) if catalog.status == 200 and not catalog.truncated else None
    if catalog.status != 200 or not isinstance(payload, dict):
        result.defects.append(defect("catalog_unreadable", URL["x402"], "read x402 catalog", f"catalog GET returned {catalog.status}"))
        example = None
    else:
        example = seller_example(payload)
    result.notes["example_url"] = public_url(example) if example else None
    result.notes["example_url_fetched"] = False
    if not example:
        result.defects.append(defect(
            "example_url_absent",
            URL["x402"],
            "read x402 catalog",
            "the catalog did not publish a seller-integrity-audit exampleUrl. No audit URL was invented.",
        ))
    elif not on_vetted_host(example):
        result.defects.append(defect(
            "example_url_outside",
            URL["x402"],
            "read x402 catalog",
            "the published exampleUrl is outside the vetted hosts and was not fetched",
        ))
    else:
        result.notes["example_url_fetched"] = True
        _hops, audit = fetch_chain(client, result, "GET", example, "unpaid seller-integrity-audit GET", absorb=False)
        measurement = measure_challenge(audit)
        result.defects.extend(challenge_defects(audit, measurement))
        view = bazaar_view(audit)
        result.notes["bazaar"] = view
        result.notes["challenge"] = {
            "status": measurement["status"],
            "band": measurement["band"],
            "decoded": measurement["decoded"],
            "extensions_bazaar_present": measurement["extensions_bazaar_present"],
            "value_bytes": measurement["value_bytes"],
            "line_bytes": measurement["line_bytes"],
        }
        if view["extensions_bazaar_present"]:
            result.mark("PAYMENT-REQUIRED includes extensions.bazaar")
        _opt_hops, options = fetch_chain(client, result, "OPTIONS", example, "seller-integrity-audit OPTIONS", absorb=False)
        if options.status is None or not (200 <= options.status < 300):
            result.defects.append(defect("options_not_2xx", example, "seller-integrity-audit OPTIONS", f"OPTIONS returned {options.status}"))
        if options.status is not None and not allows_payment_signature(options.header("access-control-allow-headers")):
            result.defects.append(defect(
                "preflight_allow_missing",
                example,
                "seller-integrity-audit OPTIONS",
                "OPTIONS Access-Control-Allow-Headers does not list PAYMENT-SIGNATURE",
            ))
        _head_hops, head = fetch_chain(client, result, "HEAD", example, "seller-integrity-audit HEAD", absorb=False)
        if head.status != audit.status:
            result.defects.append(defect(
                "head_status_drift",
                example,
                "seller-integrity-audit HEAD",
                f"HEAD returned {head.status} and GET returned {audit.status}",
            ))
        result.notes["head_bazaar_present"] = bazaar_view(head)["extensions_bazaar_present"]
    _hops, shard = fetch_chain(client, result, "GET", URL["units_x402"], "fetch units-x402.json", absorb=False)
    add_shard(result, shard)
    _hops, static_hop = fetch_chain(client, result, "GET", URL["receipt_verifier"], "fetch static receipt verifier")
    verify_hops, verify = fetch_chain(client, result, "GET", URL["receipt_verify"], "fetch house API receipt verify", absorb=False)
    verifier_hops, verifier = fetch_chain(client, result, "GET", URL["receipt_verifier_api"], "fetch house API receipt verifier", absorb=False)
    result.notes["receipt_verify"] = chain_summary(verify_hops, URL["receipt_verify"])
    result.notes["receipt_verifier_api"] = chain_summary(verifier_hops, URL["receipt_verifier_api"])
    result.notes["receipt_static_status"] = static_hop.status
    result.notes["receipt_status_copied"] = False
    if verify.status != 200:
        result.defects.append(defect(
            "receipt_verify_not_200",
            URL["receipt_verify"],
            "fetch house API receipt verify",
            f"GET {URL['receipt_verify']} returned {verify.status}. The receipt-verifier status {verifier.status} was not copied.",
        ))
    else:
        result.mark("house API receipt/verify returned 200")
    if verifier.status != 200:
        result.defects.append(defect(
            "receipt_verifier_not_200",
            URL["receipt_verifier_api"],
            "fetch house API receipt verifier",
            f"GET {URL['receipt_verifier_api']} returned {verifier.status}. This status is separate from receipt/verify.",
        ))
    return result.finish()


def initialize_summary(hop: Hop) -> dict:
    summary = {
        "status": hop.status,
        "content_type": (hop.content_type or "").split(";", 1)[0].strip() if hop.content_type else None,
        "body_bytes": hop.body_bytes,
        "sha256": hop_sha256(hop),
        "fetched_at": hop.fetched_at,
        "payment_required_present": bool(hop.header("payment-required")),
        "paid": False,
        "tool_called": False,
        "notifications_initialized_sent": False,
        "jsonrpc_ok": False,
        "ok": False,
    }
    payload = parse_json_or_sse(hop.body) if hop.body else None
    if isinstance(payload, dict):
        error = payload.get("error") if isinstance(payload.get("error"), dict) else None
        result = payload.get("result") if isinstance(payload.get("result"), dict) else None
        if error:
            code = error.get("code")
            summary["jsonrpc_error_code"] = code if type(code) is int else None
            message = error.get("message")
            summary["jsonrpc_error_message"] = scrub(message, 180) if isinstance(message, str) else None
        if result is not None and error is None:
            summary["jsonrpc_ok"] = True
            version = result.get("protocolVersion")
            summary["protocol_version"] = version if isinstance(version, str) else None
            info = result.get("serverInfo") if isinstance(result.get("serverInfo"), dict) else {}
            name = info.get("name")
            summary["server_name"] = scrub(name, 80) if isinstance(name, str) else None
            caps = result.get("capabilities") if isinstance(result.get("capabilities"), dict) else {}
            summary["capability_keys"] = sorted(str(key) for key in caps)[:12]
    summary["ok"] = bool(hop.status in (200, 202) and summary["jsonrpc_ok"] and not summary["payment_required_present"])
    return summary


def persona_founder(client: Client) -> dict:
    result = PersonaResult(
        "p6",
        "International founder and agent",
        "Read the EIN documents, GET https://ein.llc/mcp, and send one read-only initialize POST.",
        started=time.perf_counter(),
    )
    texts = []
    for step, url in (
        ("read ein skill.md", URL["ein_skill"]),
        ("read ein start.md", URL["ein_start"]),
        ("read ein llms.txt", URL["ein_llms"]),
    ):
        _hops, hop = fetch_chain(client, result, "GET", url, step)
        if hop.status == 200:
            texts.append(hop.text())
    _hops, card = fetch_chain(client, result, "GET", URL["ein_card"], "read ein agent card", absorb=False)
    if card_is_live(card):
        result.mark("EIN agent card has a name and skills")
    else:
        result.defects.append(defect("card_not_live", URL["ein_card"], "read ein agent card", f"GET returned {card.status}"))
    _hops, manifest = fetch_chain(client, result, "GET", URL["ein_mcp_json"], "fetch ein.llc mcp.json", absorb=False)
    add_mcp_manifest(result, manifest)
    _get_hops, mcp_get = fetch_chain(client, result, "GET", URL["ein_mcp"], "probe documented MCP URL with GET", absorb=False)
    methods = allow_methods(mcp_get.header("allow"))
    allow_value = mcp_get.header("allow")
    mcp_note = {
        "url": public_url(URL["ein_mcp"]),
        "status": mcp_get.status,
        "expected_status": 405,
        "expected_status_met": mcp_get.status == 405,
        "allow": scrub(allow_value, 200) if allow_value else None,
        "allow_methods": methods,
        "allow_includes_post": ("POST" in methods) if methods is not None else None,
        "body_bytes": mcp_get.body_bytes,
        "sha256": hop_sha256(mcp_get),
        "fetched_at": mcp_get.fetched_at,
    }
    result.notes["mcp_get"] = mcp_note
    if mcp_get.status == 405 and mcp_note["allow_includes_post"] is True:
        result.mark("GET https://ein.llc/mcp returned 405 and Allow includes POST")
    if mcp_get.status != 405:
        result.defects.append(defect(
            "mcp_get_unexpected",
            URL["ein_mcp"],
            "probe documented MCP URL with GET",
            f"GET returned {mcp_get.status}. The expected probe status is 405.",
        ))
    if mcp_note["allow_includes_post"] is not True:
        result.defects.append(defect(
            "allow_post_missing",
            URL["ein_mcp"],
            "probe documented MCP URL with GET",
            "Allow is absent" if methods is None else "Allow does not include POST",
        ))
    version, source = choose_protocol_version(mcp_get.text() if mcp_get.body else "")
    init_hop = client.post_initialize(URL["ein_mcp"], "jsonrpc initialize", version)
    result.hops.append(init_hop)
    summary = initialize_summary(init_hop)
    summary["protocol_version_sent"] = version
    summary["protocol_version_source"] = source
    summary["request"] = describe_initialize_request(client.initialize_body)
    result.notes["initialize"] = summary
    if summary["ok"]:
        result.mark("initialize returned a JSON-RPC result without a payment header")
    else:
        result.defects.append(defect(
            "initialize_not_ok",
            URL["ein_mcp"],
            "jsonrpc initialize",
            f"initialize status {init_hop.status}, jsonrpc_ok {summary['jsonrpc_ok']}, payment_required_present {summary['payment_required_present']}. No payment was sent.",
        ))
    fetch_chain(client, result, "GET", URL["ein_catalog"], "read service catalog")
    fetch_chain(client, result, "GET", URL["ein_openapi"], "read linked openapi")
    joined = "\n".join(texts)
    result.notes["usd_literal_present"] = has_usd(joined)
    result.notes["https_url_present"] = "https://" in joined
    if result.notes["usd_literal_present"] and result.notes["https_url_present"]:
        result.mark("EIN document states a USD literal and a URL")
    return result.finish()


def persona_merchant(client: Client) -> dict:
    result = PersonaResult(
        "p7",
        "Shopify and ChatGPT default-on merchant",
        "Read acp-feed-lint on public main and the storefront shard.",
        started=time.perf_counter(),
    )
    texts = []
    for step, url in (
        ("fetch acp-feed-lint action README", URL["acp_readme"]),
        ("fetch acp-feed-lint action manifest", URL["acp_action"]),
        ("fetch acp-feed-lint skill", URL["acp_skill"]),
    ):
        _hops, hop = fetch_chain(client, result, "GET", url, step)
        if hop.status == 200:
            texts.append(hop.text())
    if any(ACP_COMMAND in text for text in texts):
        result.mark("acp-feed-lint documents name the sample feed command")
    else:
        result.defects.append(defect(
            "sample_command_missing",
            URL["acp_skill"],
            "fetch acp-feed-lint skill",
            "the fetched acp-feed-lint documents do not name acp_feed_lint.py",
        ))
    fetch_chain(client, result, "GET", URL["start"], "follow escalation start.md")
    _hops, shard = fetch_chain(client, result, "GET", URL["units_storefront"], "fetch units-storefront.json", absorb=False)
    add_shard(result, shard)
    _hops, manifest = fetch_chain(client, result, "GET", URL["desk_mcp"], "fetch samedaydesk mcp.json", absorb=False)
    add_mcp_manifest(result, manifest)
    return result.finish()


def persona_registry(client: Client) -> dict:
    result = PersonaResult(
        "p8",
        "Official MCP registry publisher",
        "Read mcp-registry-lint and the templates, then measure the live mcp.json files without publishing them.",
        started=time.perf_counter(),
    )
    texts = []
    for step, url in (
        ("fetch mcp-registry-lint action README", URL["registry_readme"]),
        ("fetch mcp-registry-lint action manifest", URL["registry_action"]),
        ("fetch mcp-registry-lint skill", URL["registry_skill"]),
    ):
        _hops, hop = fetch_chain(client, result, "GET", url, step)
        if hop.status == 200:
            texts.append(hop.text())
    if any(REGISTRY_COMMAND in text for text in texts):
        result.mark("mcp-registry-lint documents name the lint command")
    else:
        result.defects.append(defect(
            "lint_command_missing",
            URL["registry_skill"],
            "fetch mcp-registry-lint skill",
            "the fetched registry documents do not name mcp_registry_lint.py",
        ))
    _hops, server = fetch_chain(client, result, "GET", URL["server_json"], "fetch server.json template")
    _hops, glama = fetch_chain(client, result, "GET", URL["glama_json"], "fetch glama.json template")
    issues = []
    if server.status == 200 and glama.status == 200:
        issues = registry_issues(server.text(), glama.text())
    elif server.status != 200 or glama.status != 200:
        issues.append("server.json or glama.json did not return 200")
    if issues:
        result.defects.append(defect(
            "registry_not_ready",
            URL["server_json"],
            "fetch server.json template",
            "server.json or glama.json is not publish-ready: " + "; ".join(issues),
        ))
    for step, url in (
        ("fetch samedaydesk mcp.json", URL["desk_mcp"]),
        ("fetch ein.llc mcp.json", URL["ein_mcp_json"]),
    ):
        _hops, hop = fetch_chain(client, result, "GET", url, step, absorb=False)
        add_mcp_manifest(result, hop)
    _hops, shard = fetch_chain(client, result, "GET", URL["units_mcp"], "fetch units-mcp.json", absorb=False)
    add_shard(result, shard)
    return result.finish()


def persona_skills(client: Client, skill_root: Path, skill_ref: str | None) -> dict:
    result = PersonaResult(
        "p9",
        "External developer via skills.sh",
        "GET the skills.sh download URL for every skills/*/SKILL.md on origin/main.",
        started=time.perf_counter(),
    )
    paths, source = main_skill_paths(skill_root, skill_ref)
    result.notes["skill_list_source"] = source
    result.notes["skill_list_commit"] = ref_commit(skill_root, skill_ref)
    result.notes["skill_paths"] = paths
    result.notes["npx_executed"] = False
    result.notes["payment_sent"] = False
    if not paths:
        result.defects.append(defect("skills_list_empty", "", "list skills", f"skill list source {source} returned no skills/*/SKILL.md paths"))
        result.notes["downloads"] = []
        return result.finish()
    downloads = []
    for relpath in paths:
        directory = relpath.split("/")[1]
        try:
            raw = read_skill_bytes(skill_root, skill_ref, relpath)
            text = raw.decode("utf-8-sig")
            parsed = frontmatter_name(text)
            repo_sha = hashlib.sha256(raw).hexdigest()
            read_error = None
        except (OSError, UnicodeError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            parsed = None
            repo_sha = None
            read_error = type(exc).__name__
        exact = parsed == directory
        if not exact:
            result.defects.append(defect(
                "skill_name_mismatch",
                relpath,
                "read SKILL.md name",
                f"directory {directory} and SKILL.md name {parsed or 'absent'} differ",
            ))
        hop = None
        if SKILL_ID_RE.fullmatch(directory):
            url = download_url(directory)
            _hops, hop = fetch_chain(client, result, "GET", url, f"download {directory}", absorb=False)
            if hop.status != 200:
                result.defects.append(defect(
                    "skills_download_missing",
                    url,
                    f"download {directory}",
                    f"GET returned {hop.status}. The repo-scoped skill {directory} is not downloadable from skills.sh.",
                ))
        else:
            url = ""
        downloads.append({
            "skill": directory,
            "repo_path": relpath,
            "frontmatter_name": parsed,
            "exact_name": exact,
            "repo_sha256": repo_sha,
            "read_error": read_error,
            "download_url": url,
            "status": None if hop is None else hop.status,
            "body_bytes": None if hop is None else hop.body_bytes,
            "sha256": None if hop is None else hop_sha256(hop),
            "fetched_at": None if hop is None else hop.fetched_at,
        })
    result.notes["downloads"] = downloads
    result.notes["counts"] = {
        "directories": len(downloads),
        "exact_name": sum(1 for item in downloads if item["exact_name"]),
        "download_200": sum(1 for item in downloads if item["status"] == 200),
        "download_not_200": sum(1 for item in downloads if item["status"] != 200),
    }
    result.mark(f"recorded download status for {len(downloads)} repo-scoped skills")
    return result.finish()


def field_presence(hop: Hop, key: str) -> list:
    if hop.status != 200 or hop.truncated:
        return []
    payload = loads_json(hop.body)
    if payload is None:
        return []
    return find_key_paths(payload, key)


def persona_badge(client: Client) -> dict:
    result = PersonaResult(
        "p10",
        "Live badge and telemetry consumer",
        "Read telemetry summary for disk-daily-rollup and continuousHistory, then the doctor badge and the conformance API.",
        started=time.perf_counter(),
    )
    _hops, before = fetch_chain(client, result, "GET", URL["telemetry"], "read telemetry summary before")
    _hops, badge = fetch_chain(client, result, "GET", URL["badge"], "fetch doctor badge svg", absorb=False)
    if is_svg(badge):
        result.mark("doctor badge returned an SVG")
    else:
        result.defects.append(defect("badge_not_svg", URL["badge"], "fetch doctor badge svg", f"badge GET returned {badge.status}"))
    _hops, after = fetch_chain(client, result, "GET", URL["telemetry"], "read telemetry summary after")
    before_view = summary_view(before)
    after_view = summary_view(after)
    before_count = None if before_view is None else before_view.get("qaExcludedCount")
    after_count = None if after_view is None else after_view.get("qaExcludedCount")
    result.notes["telemetry"] = {
        "before": before_view,
        "after": after_view,
        "before_sha256": hop_sha256(before),
        "after_sha256": hop_sha256(after),
        "before_bytes": before.body_bytes,
        "after_bytes": after.body_bytes,
    }
    fields = {}
    for key in ("disk-daily-rollup", "continuousHistory"):
        before_paths = field_presence(before, key)
        after_paths = field_presence(after, key)
        fields[key] = {
            "before": before_paths,
            "after": after_paths,
            "present_after": bool(after_paths),
        }
        if not after_paths:
            result.defects.append(defect(
                "telemetry_field_missing",
                URL["telemetry"],
                "read telemetry summary after",
                f"the after summary does not contain {key} as a key or as an exact string value",
            ))
    result.notes["telemetry_fields"] = fields
    if before_view is None and after_view is None:
        result.defects.append(defect("telemetry_shape", URL["telemetry"], "read telemetry summary after", "telemetry summary was not a JSON object"))
    else:
        view = after_view or before_view
        if view.get("piiStored") is not False or view.get("rawIpStored") is not False:
            result.defects.append(defect(
                "privacy_flag",
                URL["telemetry"],
                "read telemetry summary after",
                "piiStored and rawIpStored were not both false",
            ))
        if type(before_count) is int and type(after_count) is int and after_count > before_count:
            result.mark(f"qaExcludedCount moved from {before_count} to {after_count}")
        else:
            result.defects.append(defect(
                "qa_excluded_not_incrementing",
                URL["telemetry"],
                "read telemetry summary after",
                f"qaExcludedCount moved from {before_count} to {after_count}",
            ))
    if any(item.get("present_after") for item in fields.values()):
        result.mark("telemetry summary contains a requested rollup field")
    _hops, static_hop = fetch_chain(client, result, "GET", URL["conformance_index"], "fetch static conformance index")
    _hops, api_hop = fetch_chain(client, result, "GET", URL["conformance_api"], "fetch house API conformance index", absorb=False)
    result.notes["conformance_twin"] = {
        "static_url": public_url(URL["conformance_index"]),
        "static_status": static_hop.status,
        "static_body_bytes": static_hop.body_bytes,
        "static_sha256": hop_sha256(static_hop),
        "api_url": public_url(URL["conformance_api"]),
        "api_status": api_hop.status,
        "api_body_bytes": api_hop.body_bytes,
        "api_sha256": hop_sha256(api_hop),
        "status_copied_from_static": False,
        "same_status": static_hop.status == api_hop.status,
    }
    if api_hop.status != 200:
        result.defects.append(defect(
            "api_not_200",
            URL["conformance_api"],
            "fetch house API conformance index",
            f"House API GET returned {api_hop.status}. Static Lab status was {static_hop.status} and was not reused.",
        ))
    return result.finish()


PERSONAS = (
    ("p1", persona_seller),
    ("p2", persona_builder),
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
        "under_15_target": False,
        "hops": [],
        "defects": [],
        "notes": {},
        "aborted": True,
        "error": scrub(f"{type(exc).__name__}: {exc}", 300),
    }


def copy_hop(hop: dict, file_fetched_at: str | None) -> dict:
    item = {
        "step": scrub(hop.get("step"), 160) if isinstance(hop.get("step"), str) else None,
        "method": hop.get("method") if isinstance(hop.get("method"), str) else None,
        "url": hop.get("url") if isinstance(hop.get("url"), str) else None,
        "requested_url": hop.get("requested_url") if isinstance(hop.get("requested_url"), str) else hop.get("url"),
        "status": hop.get("status") if type(hop.get("status")) is int else None,
        "body_bytes": hop.get("body_bytes") if type(hop.get("body_bytes")) is int else None,
        "fetched_at": hop.get("fetched_at") if isinstance(hop.get("fetched_at"), str) else None,
    }
    if "sha256" not in hop:
        item["sha256"] = None
        item["sha256_missing"] = True
    else:
        sha = hop.get("sha256")
        item["sha256"] = sha if isinstance(sha, str) else None
        item["sha256_missing"] = False
        item["sha256_null_in_baseline"] = sha is None
    if item["fetched_at"]:
        item["fetched_at_source"] = "hop"
    else:
        item["fetched_at"] = file_fetched_at
        item["fetched_at_source"] = "baseline_file" if file_fetched_at else "missing"
    return item


def empty_run(source: str, reason: str) -> dict:
    return {
        "present": False,
        "source": source,
        "fetched_at": None,
        "reason": reason,
        "by_id": {},
    }


def load_historical(root: Path | None = None) -> dict:
    base = root or repo_root()
    loaded = {}
    for key, relative in PRIOR_BASELINES:
        path = base / relative
        if not path.is_file():
            loaded[key] = empty_run(relative, "baseline file is not in this checkout")
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            loaded[key] = empty_run(relative, f"baseline file could not be parsed: {type(exc).__name__}")
            continue
        if not isinstance(document, dict):
            loaded[key] = empty_run(relative, "baseline file is not a JSON object")
            continue
        fetched_at = document.get("fetched_at") if isinstance(document.get("fetched_at"), str) else None
        by_id = {}
        for persona in document.get("personas") or []:
            if not isinstance(persona, dict):
                continue
            persona_id = persona.get("id")
            if not isinstance(persona_id, str) or persona_id in by_id:
                continue
            score = persona.get("friction_score")
            hops = []
            for hop in persona.get("hops") or []:
                if isinstance(hop, dict):
                    hops.append(copy_hop(hop, fetched_at))
            by_id[persona_id] = {
                "title": scrub(persona.get("title"), 160) if isinstance(persona.get("title"), str) else None,
                "friction_score": score if type(score) is int else None,
                "hops": hops,
            }
        loaded[key] = {
            "present": True,
            "source": relative,
            "fetched_at": fetched_at,
            "reason": None,
            "by_id": by_id,
        }
    return loaded


def blank_measurement() -> dict:
    return {
        "status": None,
        "body_bytes": None,
        "sha256": None,
        "fetched_at": None,
        "present": False,
    }


def measurement_from(hop: dict | None) -> dict:
    if not hop:
        return blank_measurement()
    return {
        "status": hop.get("status"),
        "body_bytes": hop.get("body_bytes"),
        "sha256": hop.get("sha256"),
        "fetched_at": hop.get("fetched_at"),
        "present": True,
    }


def index_hops(personas_by_id: dict) -> dict[tuple[str, str], dict]:
    found = {}
    for persona_id in [item[0] for item in PERSONAS]:
        persona = personas_by_id.get(persona_id) or {}
        for hop in persona.get("hops") or []:
            method = hop.get("method") or "GET"
            url = hop.get("url")
            if not isinstance(url, str):
                continue
            key = (method, url)
            if key in found:
                found[key]["duplicate_count"] = found[key].get("duplicate_count", 1) + 1
                continue
            item = measurement_from(hop)
            item["persona"] = persona_id
            item["step"] = hop.get("step")
            item["duplicate_count"] = 1
            found[key] = item
    return found


def build_progression(personas: list[dict], historical: dict) -> list[dict]:
    current = {persona["id"]: persona for persona in personas}
    rows = []
    for persona_id, _fn in PERSONAS:
        persona = current.get(persona_id) or {}
        friction = {"v4": persona.get("friction_score") if type(persona.get("friction_score")) is int else None}
        runs = {}
        titles = {"v4": persona.get("title")}
        for key, _relative in PRIOR_BASELINES:
            run = historical.get(key) or empty_run("", "baseline file is not in this checkout")
            if not run.get("present"):
                runs[key] = {
                    "present": False,
                    "reason": run.get("reason"),
                    "source": run.get("source"),
                    "friction_score": None,
                    "hops": [],
                }
                friction[key] = None
                titles[key] = None
                continue
            prior = (run.get("by_id") or {}).get(persona_id)
            if not prior:
                runs[key] = {
                    "present": False,
                    "reason": "persona is not in this baseline",
                    "source": run.get("source"),
                    "fetched_at": run.get("fetched_at"),
                    "friction_score": None,
                    "hops": [],
                }
                friction[key] = None
                titles[key] = None
                continue
            runs[key] = {
                "present": True,
                "reason": None,
                "source": run.get("source"),
                "fetched_at": run.get("fetched_at"),
                "friction_score": prior.get("friction_score"),
                "title": prior.get("title"),
                "hops": prior.get("hops") or [],
            }
            friction[key] = prior.get("friction_score")
            titles[key] = prior.get("title")
        hops = persona.get("hops") or []
        runs["v4"] = {
            "present": not persona.get("aborted"),
            "reason": persona.get("error"),
            "source": "this run",
            "fetched_at": hops[0].get("fetched_at") if hops else None,
            "friction_score": friction["v4"],
            "title": persona.get("title"),
            "hops": [
                {
                    "step": hop.get("step"),
                    "method": hop.get("method"),
                    "url": hop.get("url"),
                    "requested_url": hop.get("requested_url"),
                    "status": hop.get("status"),
                    "body_bytes": hop.get("body_bytes"),
                    "sha256": hop.get("sha256"),
                    "fetched_at": hop.get("fetched_at"),
                    "fetched_at_source": "hop",
                    "sha256_missing": False,
                    "sha256_null_in_baseline": hop.get("sha256") is None,
                }
                for hop in hops
            ],
        }
        def delta(left, right):
            if type(left) is not int or type(right) is not int:
                return None
            return right - left
        rows.append({
            "id": persona_id,
            "title": persona.get("title") or persona_id,
            "titles": titles,
            "friction": friction,
            "delta_v1_to_v2": delta(friction.get("v1"), friction.get("v2")),
            "delta_v2_to_v3": delta(friction.get("v2"), friction.get("v3")),
            "delta_v3_to_v4": delta(friction.get("v3"), friction.get("v4")),
            "v4_under_15": bool(type(friction.get("v4")) is int and friction["v4"] < TARGET_FRICTION),
            "runs": runs,
        })
    return rows


def build_surfaces(personas: list[dict], historical: dict) -> list[dict]:
    current = {persona["id"]: persona for persona in personas}
    v4_index = index_hops(current)
    prior_index = {}
    for key, _relative in PRIOR_BASELINES:
        run = historical.get(key) or {}
        prior_index[key] = index_hops(run.get("by_id") or {}) if run.get("present") else {}
    rows = []
    seen = set()
    ordered = list(NAMED_SURFACES)
    for (method, url), hop in v4_index.items():
        ordered.append((hop.get("step") or url, method, url))
    for name, method, url in ordered:
        key = (method, url)
        if key in seen:
            continue
        seen.add(key)
        row = {"name": name, "method": method, "url": url}
        for version in ("v1", "v2", "v3"):
            row[version] = measurement_from(prior_index.get(version, {}).get(key))
        row["v4"] = measurement_from(v4_index.get(key))
        rows.append(row)
    return rows


def claim_checks(personas: list[dict]) -> dict:
    by_id = {persona["id"]: persona for persona in personas}
    p1 = (by_id.get("p1") or {}).get("notes") or {}
    p5 = (by_id.get("p5") or {}).get("notes") or {}
    p6 = (by_id.get("p6") or {}).get("notes") or {}
    p9 = (by_id.get("p9") or {}).get("notes") or {}
    p10 = (by_id.get("p10") or {}).get("notes") or {}
    fields = p10.get("telemetry_fields") or {}
    return {
        "units": p1.get("units"),
        "shard_claim": p1.get("shard_claim"),
        "shards": p1.get("shards"),
        "conformance_twin": p1.get("conformance_twin"),
        "receipt_verify": p5.get("receipt_verify"),
        "receipt_verifier_api": p5.get("receipt_verifier_api"),
        "receipt_status_copied": p5.get("receipt_status_copied"),
        "example_url": p5.get("example_url"),
        "example_url_fetched": p5.get("example_url_fetched"),
        "bazaar": p5.get("bazaar"),
        "mcp_get": p6.get("mcp_get"),
        "initialize": p6.get("initialize"),
        "skills": p9.get("counts"),
        "skill_list_source": p9.get("skill_list_source"),
        "skill_list_commit": p9.get("skill_list_commit"),
        "telemetry_fields_present_after": {key: bool((fields.get(key) or {}).get("present_after")) for key in ("disk-daily-rollup", "continuousHistory")},
        "telemetry_field_hits": {
            key: [
                {"path": item.get("path"), "match": item.get("match"), "type": item.get("type")}
                for item in ((fields.get(key) or {}).get("after") or [])
                if isinstance(item, dict)
            ]
            for key in ("disk-daily-rollup", "continuousHistory")
        },
        "telemetry_counts": {
            "before": None if not isinstance(p10.get("telemetry"), dict) else (p10["telemetry"].get("before") or {}).get("qaExcludedCount") if isinstance(p10["telemetry"].get("before"), dict) else None,
            "after": None if not isinstance(p10.get("telemetry"), dict) else (p10["telemetry"].get("after") or {}).get("qaExcludedCount") if isinstance(p10["telemetry"].get("after"), dict) else None,
        },
    }


def run_benchmark(
    client: Client,
    skill_root: Path,
    skill_ref: str | None,
    historical_root: Path,
    only: set[str] | None = None,
) -> dict:
    started = utc_now()
    personas = []
    for persona_id, fn in PERSONAS:
        if only and persona_id not in only:
            continue
        try:
            if persona_id == "p9":
                personas.append(fn(client, skill_root, skill_ref))
            else:
                personas.append(fn(client))
        except Exception as exc:
            personas.append(aborted_persona(persona_id, exc))
    historical = load_historical(historical_root)
    described = describe_initialize_request(client.initialize_body) if client.initialize_body else None
    report = {
        "benchmark": "cold-agent-funnel-v4",
        "wave": 20,
        "contact": CONTACT,
        "user_agent": USER_AGENT,
        "qa_header": QA_HEADER,
        "qa_value": QA_VALUE,
        "qa_note": QA_NOTE,
        "post_note": POST_NOTE,
        "scale_note": SCALE_NOTE,
        "claim_note": CLAIM_NOTE,
        "shard_note": SHARD_NOTE,
        "skill_note": SKILL_NOTE,
        "methods_allowed": list(READ_METHODS) + ["POST"],
        "methods_used": sorted(set(client.methods_used)),
        "post_count": client.post_count,
        "payments": 0,
        "demand_counted": False,
        "revenue_counted": False,
        "issues_opened": 0,
        "initialize_request": described,
        "fetched_at": started,
        "finished_at": utc_now(),
        "shard_budget_bytes": SHARD_BUDGET,
        "claimed_unit_records": CLAIMED_UNIT_RECORDS,
        "target_friction": TARGET_FRICTION,
        "historical_sources": {key: value.get("source") for key, value in historical.items()},
        "historical_present": {key: bool(value.get("present")) for key, value in historical.items()},
        "historical_reason": {key: value.get("reason") for key, value in historical.items()},
        "progression": build_progression(personas, historical),
        "surfaces": build_surfaces(personas, historical),
        "claim_checks": claim_checks(personas),
        "personas": personas,
    }
    return scrub_tree(report)


def assert_complete(report: dict, skill_ref: str | None) -> None:
    personas = report.get("personas") or []
    ids = [persona.get("id") for persona in personas]
    expected = [persona_id for persona_id, _fn in PERSONAS]
    if ids != expected:
        raise PartialReport("report is missing a persona or is partial")
    if any(persona.get("aborted") for persona in personas):
        raise PartialReport("a persona aborted")
    methods = set(report.get("methods_used") or [])
    if not methods <= {"GET", "HEAD", "OPTIONS", "POST"}:
        raise PartialReport("report used a forbidden method")
    if report.get("payments") != 0 or report.get("post_count") != 1:
        raise PartialReport("report payment or POST count is wrong")
    request = report.get("initialize_request") or {}
    if request.get("method") != "initialize" or request.get("calls_tool") or request.get("has_payment_signature") or request.get("mutates_merch"):
        raise PartialReport("initialize request was not read-only")
    checks = report.get("claim_checks") or {}
    twin = checks.get("conformance_twin") or {}
    if twin.get("status_copied_from_static") is not False:
        raise PartialReport("conformance status was copied from the static page")
    if twin.get("static_url") == twin.get("api_url"):
        raise PartialReport("conformance twin used one URL")
    verify = checks.get("receipt_verify") or {}
    verifier = checks.get("receipt_verifier_api") or {}
    if verify.get("requested_url") != URL["receipt_verify"]:
        raise PartialReport("receipt/verify was not fetched")
    if verifier.get("requested_url") != URL["receipt_verifier_api"]:
        raise PartialReport("receipt-verifier was not fetched")
    if verify.get("requested_url") == verifier.get("requested_url"):
        raise PartialReport("receipt routes were collapsed")
    if checks.get("receipt_status_copied") is not False:
        raise PartialReport("receipt status was copied")
    mcp_get = checks.get("mcp_get") or {}
    if mcp_get.get("url") != URL["ein_mcp"]:
        raise PartialReport("ein.llc/mcp GET is missing")
    if "allow_includes_post" not in mcp_get:
        raise PartialReport("Allow POST flag is missing")
    if checks.get("skill_list_source") != (skill_ref or "fixture-tree"):
        raise PartialReport("skill list source does not match the requested ref")
    if skill_ref and not checks.get("skill_list_commit"):
        raise PartialReport("skill list commit was not recorded")
    counts = checks.get("skills") or {}
    if counts.get("directories") in (None, 0):
        raise PartialReport("no repo-scoped skills were checked")
    bazaar = checks.get("bazaar")
    if checks.get("example_url_fetched") and not isinstance(bazaar, dict):
        raise PartialReport("bazaar view is missing for a fetched example")
    if isinstance(bazaar, dict):
        banned = ("amount", "payTo", "payee", "424242")
        blob = json.dumps(bazaar)
        if any(token in blob for token in ("payTo", "payee")):
            raise PartialReport("bazaar view copied a payee")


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


def hop_rows(run_name: str, run: dict) -> list[str]:
    if not run.get("present"):
        return [
            "| {run} | {reason} | none | none | none | none | none | none |".format(
                run=run_name,
                reason=cell(run.get("reason") or "missing"),
            )
        ]
    rows = []
    hops = run.get("hops") or []
    if not hops:
        rows.append(f"| {run_name} | no hops stored | none | none | none | none | none | none |")
        return rows
    for hop in hops:
        rows.append(
            "| {run} | {step} | {method} | {status} | {bytes} | {sha} | {at} | {url} |".format(
                run=run_name,
                step=cell(hop.get("step")),
                method=cell(hop.get("method")),
                status=cell(hop.get("status")),
                bytes=cell(hop.get("body_bytes")),
                sha=cell(hop.get("sha256")),
                at=cell(hop.get("fetched_at")),
                url=cell(hop.get("url")),
            )
        )
    return rows


def render_markdown(report: dict) -> str:
    lines = [
        "# Cold-agent funnel baseline v4 2026-12-03",
        "",
        f"Contact: {CONTACT}",
        "",
        "This file is the output of `experiments/cold-agent-funnel-v4/run_funnel_v4.py`.",
        f"Run started at {cell(report.get('fetched_at'))} and finished at {cell(report.get('finished_at'))}.",
        "GET, HEAD, and OPTIONS were unpaid and read-only. The only POST is JSON-RPC initialize to `https://ein.llc/mcp`.",
        f"User-Agent: `{USER_AGENT}`.",
        f"Header: `{QA_HEADER}: {QA_VALUE}`.",
        QA_NOTE,
        POST_NOTE,
        SCALE_NOTE,
        CLAIM_NOTE,
        SHARD_NOTE,
        SKILL_NOTE,
        "No payment was sent. No issue was opened. No merch mutation was requested.",
        "",
        "## Friction progression, p1 through p10",
        "",
        "A friction cell is none when that persona or that baseline file is absent. The harness does not fill the gap.",
        "",
        "| Persona | v1 friction | v2 friction | v3 friction | v4 friction | v1 to v2 | v2 to v3 | v3 to v4 | v4 under 15 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in report.get("progression") or []:
        friction = row.get("friction") or {}
        lines.append(
            "| {pid} | {v1} | {v2} | {v3} | {v4} | {d12} | {d23} | {d34} | {under} |".format(
                pid=cell(row.get("id")),
                v1=cell(friction.get("v1")),
                v2=cell(friction.get("v2")),
                v3=cell(friction.get("v3")),
                v4=cell(friction.get("v4")),
                d12=delta_cell(row.get("delta_v1_to_v2")),
                d23=delta_cell(row.get("delta_v2_to_v3")),
                d34=delta_cell(row.get("delta_v3_to_v4")),
                under=cell(row.get("v4_under_15")),
            )
        )
    lines.extend([
        "",
        "## Measured claim checks",
        "",
    ])
    checks = report.get("claim_checks") or {}
    units = checks.get("units") or {}
    lines.append(
        "units.json measured object records: {measured}. data_length: {length}. count source: {source}. Task claim: {claim}. Claim met: {met}.".format(
            measured=cell(units.get("measured_records")),
            length=cell(units.get("data_length")),
            source=cell(units.get("count_source")),
            claim=cell(units.get("claimed_records")),
            met=cell(units.get("claim_met")),
        )
    )
    lines.append(
        "Exact URL status: {exact}. Final status: {final}. Body bytes: {bytes}. SHA-256: {sha}.".format(
            exact=cell(units.get("exact_status")),
            final=cell(units.get("final_status")),
            bytes=cell(units.get("body_bytes")),
            sha=cell(units.get("sha256")),
        )
    )
    shard_claim = checks.get("shard_claim") or {}
    lines.append(
        "Four shards all under {budget} bytes and JSON: {flag}.".format(
            budget=cell(SHARD_BUDGET),
            flag=cell(shard_claim.get("all_under_100000")),
        )
    )
    lines.append("")
    lines.append("| Shard | Status | Body bytes | Under 100000 | JSON data array | Records | SHA-256 |")
    lines.append("| --- | ---: | ---: | --- | --- | ---: | --- |")
    for shard in checks.get("shards") or []:
        lines.append(
            "| {url} | {status} | {bytes} | {under} | {valid} | {records} | {sha} |".format(
                url=cell(shard.get("url")),
                status=cell(shard.get("status")),
                bytes=cell(shard.get("body_bytes")),
                under=cell(shard.get("under_100000")),
                valid=cell(shard.get("valid_json_shard")),
                records=cell(shard.get("records")),
                sha=cell(shard.get("sha256")),
            )
        )
    if not checks.get("shards"):
        lines.append("| none | none | none | none | none | none | none |")
    twin = checks.get("conformance_twin") or {}
    lines.extend([
        "",
        "House API conformance index status: {status}. Static status: {static}. Status copied from static: {copied}.".format(
            status=cell(twin.get("api_status")),
            static=cell(twin.get("static_status")),
            copied=cell(twin.get("status_copied_from_static")),
        ),
        f"Conformance API URL: {cell(twin.get('api_url'))}.",
        f"Conformance API SHA-256: {cell(twin.get('api_sha256'))}. Body bytes: {cell(twin.get('api_body_bytes'))}.",
    ])
    verify = checks.get("receipt_verify") or {}
    verifier = checks.get("receipt_verifier_api") or {}
    lines.extend([
        "",
        "receipt/verify status: {status}. Body bytes: {bytes}. SHA-256: {sha}.".format(
            status=cell(verify.get("final_status")),
            bytes=cell(verify.get("body_bytes")),
            sha=cell(verify.get("sha256")),
        ),
        f"receipt/verify URL: {cell(verify.get('requested_url'))}.",
        "receipt-verifier status: {status}. Body bytes: {bytes}. SHA-256: {sha}. Status copied onto receipt/verify: {copied}.".format(
            status=cell(verifier.get("final_status")),
            bytes=cell(verifier.get("body_bytes")),
            sha=cell(verifier.get("sha256")),
            copied=cell(checks.get("receipt_status_copied")),
        ),
        f"receipt-verifier URL: {cell(verifier.get('requested_url'))}.",
    ])
    if (
        verify.get("sha256")
        and verify.get("sha256") == verifier.get("sha256")
        and verify.get("requested_url")
        and verify.get("requested_url") != verifier.get("requested_url")
    ):
        lines.append("The two receipt URLs were requested separately. Their response bodies have the same SHA-256.")
    fields = checks.get("telemetry_fields_present_after") or {}
    hits = checks.get("telemetry_field_hits") or {}
    counts = checks.get("telemetry_counts") or {}

    def first_hit(name: str) -> str:
        rows = hits.get(name) or []
        if not rows:
            return "none"
        first = rows[0]
        kind = {"key": "key", "value": "exact string value"}.get(first.get("match"), cell(first.get("match")))
        return f"{first.get('path')} ({kind})"

    lines.extend([
        "",
        "telemetry disk-daily-rollup present on the after summary as a key or as an exact string value: {flag}. First hit: {hit}.".format(
            flag=cell(fields.get("disk-daily-rollup")),
            hit=first_hit("disk-daily-rollup"),
        ),
        "telemetry continuousHistory present on the after summary as a key or as an exact string value: {flag}. First hit: {hit}.".format(
            flag=cell(fields.get("continuousHistory")),
            hit=first_hit("continuousHistory"),
        ),
        "qaExcludedCount before: {before}. after: {after}.".format(
            before=cell(counts.get("before")),
            after=cell(counts.get("after")),
        ),
    ])
    mcp_get = checks.get("mcp_get") or {}
    init = checks.get("initialize") or {}
    lines.extend([
        "",
        "ein.llc/mcp GET status: {status}. Expected 405 met: {met}. Allow: {allow}. Allow includes POST: {post}.".format(
            status=cell(mcp_get.get("status")),
            met=cell(mcp_get.get("expected_status_met")),
            allow=cell(mcp_get.get("allow")),
            post=cell(mcp_get.get("allow_includes_post")),
        ),
        "initialize status: {status}. JSON-RPC ok: {ok}. Payment header present: {pay}. Paid: {paid}. Tool called: {tool}.".format(
            status=cell(init.get("status")),
            ok=cell(init.get("jsonrpc_ok")),
            pay=cell(init.get("payment_required_present")),
            paid=cell(init.get("paid")),
            tool=cell(init.get("tool_called")),
        ),
        "Protocol version sent: {version}. Source: {source}.".format(
            version=cell(init.get("protocol_version_sent")),
            source=cell(init.get("protocol_version_source")),
        ),
    ])
    bazaar = checks.get("bazaar") or {}
    lines.extend([
        "",
        "Seller example URL fetched: {fetched}. URL: {url}.".format(
            fetched=cell(checks.get("example_url_fetched")),
            url=cell(checks.get("example_url")),
        ),
        "PAYMENT-REQUIRED decoded: {decoded}. extensions.bazaar present: {present}. x402Version: {version}. accepts count: {count}.".format(
            decoded=cell(bazaar.get("decoded")),
            present=cell(bazaar.get("extensions_bazaar_present")),
            version=cell(bazaar.get("x402_version")),
            count=cell(bazaar.get("accepts_count")),
        ),
        "Accept objects include an amount key: {amount}. Accept objects include a payee key: {payee}. Values are not copied.".format(
            amount=cell(bazaar.get("accept_has_amount_key")),
            payee=cell(bazaar.get("accept_has_pay_to_key")),
        ),
    ])
    skills = checks.get("skills") or {}
    lines.extend([
        "",
        "skills.sh v1.4 download checks. Source: {source}. Commit: {commit}. Directories: {count}. Exact names: {exact}. Download 200: {ok}. Download not 200: {miss}.".format(
            source=cell(checks.get("skill_list_source")),
            commit=cell(checks.get("skill_list_commit")),
            count=cell(skills.get("directories")),
            exact=cell(skills.get("exact_name")),
            ok=cell(skills.get("download_200")),
            miss=cell(skills.get("download_not_200")),
        ),
        "",
        "## Joined surfaces",
        "",
        "The joined row is the first stored hop for that method and URL. A prior cell is none when that baseline did not store the hop. Null hashes stay none.",
        "",
        "| Surface | Method | v1 status | v1 bytes | v1 SHA-256 | v2 status | v2 bytes | v2 SHA-256 | v3 status | v3 bytes | v3 SHA-256 | v4 status | v4 bytes | v4 SHA-256 | URL |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- | --- |",
    ])
    for row in report.get("surfaces") or []:
        cells = [cell(row.get("name")), cell(row.get("method"))]
        for version in ("v1", "v2", "v3", "v4"):
            item = row.get(version) or {}
            if not item.get("present"):
                cells.extend(["none", "none", "none"])
            else:
                cells.extend([cell(item.get("status")), cell(item.get("body_bytes")), cell(item.get("sha256"))])
        cells.append(cell(row.get("url")))
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["", "## Personas and four-run hops", ""])
    by_id = {persona.get("id"): persona for persona in report.get("personas") or []}
    for row in report.get("progression") or []:
        persona = by_id.get(row.get("id")) or {}
        lines.append(f"## {row.get('id')}. {row.get('title')}")
        lines.append("")
        lines.append(persona.get("goal") or "")
        lines.append("")
        friction = row.get("friction") or {}
        lines.append(
            "v4 friction: {v4}. Under 15: {under}. First value: {first}. v1 {v1}, v2 {v2}, v3 {v3}.".format(
                v4=cell(friction.get("v4")),
                under=cell(row.get("v4_under_15")),
                first=cell(persona.get("first_value")),
                v1=cell(friction.get("v1")),
                v2=cell(friction.get("v2")),
                v3=cell(friction.get("v3")),
            )
        )
        lines.append("")
        lines.append("| Run | Step | Method | Status | Body bytes | SHA-256 | Fetched at | URL |")
        lines.append("| --- | --- | --- | ---: | ---: | --- | --- | --- |")
        runs = row.get("runs") or {}
        for version in ("v1", "v2", "v3", "v4"):
            lines.extend(hop_rows(version, runs.get(version) or {"present": False, "reason": "missing"}))
        lines.append("")
        if persona.get("defects"):
            lines.append("v4 defects:")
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
        if row.get("id") == "p9":
            lines.append("### v1.4 download checks")
            lines.append("")
            lines.append("| Skill | Name match | Download status | Body bytes | SHA-256 | URL |")
            lines.append("| --- | --- | ---: | ---: | --- | --- |")
            for item in (persona.get("notes") or {}).get("downloads") or []:
                lines.append(
                    "| {skill} | {exact} | {status} | {bytes} | {sha} | {url} |".format(
                        skill=cell(item.get("skill")),
                        exact=cell(item.get("exact_name")),
                        status=cell(item.get("status")),
                        bytes=cell(item.get("body_bytes")),
                        sha=cell(item.get("sha256")),
                        url=cell(item.get("download_url")),
                    )
                )
            if not (persona.get("notes") or {}).get("downloads"):
                lines.append("| none | none | none | none | none | none |")
            lines.append("")
    lines.extend([
        "## Run",
        "",
        "From the repository root:",
        "",
        "```bash",
        "python3 experiments/cold-agent-funnel-v4/test_run_funnel_v4.py",
        "python3 experiments/cold-agent-funnel-v4/run_funnel_v4.py --live \\",
        "  --json-out experiments/cold-agent-funnel-v4/results-2026-12-03-v4.json \\",
        "  --md-out experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md",
        "```",
        "",
    ])
    return "\n".join(lines)


def atomic_write(path: str, text: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".funnel-v4-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, target)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_report(report: dict, json_out: str | None, md_out: str | None, skill_ref: str | None) -> None:
    assert_complete(report, skill_ref)
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    markdown = render_markdown(report)
    assert_public_copy(encoded)
    assert_public_copy(markdown)
    if json_out:
        atomic_write(json_out, encoded)
    if md_out:
        atomic_write(md_out, markdown)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wave 20 cold-agent funnel benchmark")
    parser.add_argument("--live", action="store_true", help="fetch the vetted public origins")
    parser.add_argument("--mock-origin", help="replay public URLs at an HTTP loopback origin")
    parser.add_argument("--json-out", default="experiments/cold-agent-funnel-v4/results-2026-12-03-v4.json")
    parser.add_argument("--md-out", default="experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md")
    parser.add_argument("--only", help="comma separated persona ids; the partial report is not saved")
    parser.add_argument("--skill-root", help="directory whose skills/ tree is scanned when --skill-ref is omitted")
    parser.add_argument("--skill-ref", help="git ref whose skills/*/SKILL.md paths are the v1.4 scope")
    parser.add_argument("--historical-root", help="checkout that holds the v1, v2, and v3 baseline files")
    parser.add_argument("--pace", type=float, default=None)
    parser.add_argument("--timeout", type=float, default=40.0)
    args = parser.parse_args(argv)
    if not args.live and not args.mock_origin:
        parser.print_help()
        return 2
    if args.live and args.mock_origin:
        print("Choose --live or --mock-origin.", file=sys.stderr)
        return 2
    if args.live:
        for path in (args.json_out, args.md_out):
            if not path_inside_v4(path):
                print("refusing to write outside experiments/cold-agent-funnel-v4", file=sys.stderr)
                return 2
    only = None
    if args.only:
        only = {item.strip() for item in args.only.split(",") if item.strip()}
    pace = 0.12 if args.pace is None and args.live else (args.pace or 0.0)
    skill_root = Path(args.skill_root) if args.skill_root else repo_root()
    historical_root = Path(args.historical_root) if args.historical_root else repo_root()
    skill_ref = args.skill_ref if args.skill_ref is not None else ("origin/main" if args.live else None)
    try:
        client = Client(mock_origin=args.mock_origin, timeout=args.timeout, pace=pace)
        report = run_benchmark(client, skill_root, skill_ref, historical_root, only=only)
        if only:
            print("Partial run was not saved.", file=sys.stderr)
            return 2
        write_report(report, args.json_out, args.md_out, skill_ref)
    except (PartialReport, MethodNotAllowed, RuntimeError, ValueError, OSError, SkillListError) as exc:
        print(scrub(str(exc), 300), file=sys.stderr)
        return 2
    print(f"wrote {args.json_out} and {args.md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
