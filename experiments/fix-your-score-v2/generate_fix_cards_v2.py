#!/usr/bin/env python3
"""Top 25 Fix-Your-Score handback cards from the v5 conformance index.

Reads local bytes only. Standard library only. This program does not open a
socket and does not post.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
INDEX_PATH = HERE / "index-2026-12-03-v5.json"
AUDIT_PATH = ROOT / "experiments" / "commercial-cors-audit-v1" / "results-2026-12-03.json"
PRIOR_INDEX_PATH = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
JSON_PATH = HERE / "top-25-handback-cards.json"
MARKDOWN_PATH = HERE / "TOP-25-HANDBACK-CARDS.md"

INDEX_URL = "https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/d041282b12a6e8943e8b679b89c8b9849deae824/conformance-index/index-2026-12-03-v5.json"
CLAIMED_TARGETS = 905
CAP = 8190
TOP_N = 25
MAX_OVERFLOW = 12
MIN_PROTOCOL = 3
CONTACT = "contact@neomorphic.io"
BADGE = "https://api.neomorphic.io/api/lab/v1/conformance-index/badge.svg?host="

CAT_OVERFLOW = "payment_required_over_8190"
CAT_BROWSER = "commercial_bazaar_browser_readable_402"
CAT_PROTOCOL = "protocol_mpp_a2a_mcp"
CATEGORIES = (CAT_OVERFLOW, CAT_BROWSER, CAT_PROTOCOL)

# Marketplace listings read on 2026-12-03. Each returned HTTP 200.
# latestRelease.tagName is recorded here. The generator does not fetch them.
ACTIONS = {
    "x402-cors-and-tags-check": {
        "uses": "epistemedeus/x402-cors-and-tags-check@v0.2.0",
        "url": "https://github.com/marketplace/actions/x402-cors-and-tags-check",
        "tag": "v0.2.0",
        "input": "urls",
        "http_status_observed": 200,
    },
    "a2a-card-lint": {
        "uses": "epistemedeus/a2a-card-lint@v0.1.0",
        "url": "https://github.com/marketplace/actions/a2a-card-lint",
        "tag": "v0.1.0",
        "input": "url",
        "http_status_observed": 200,
    },
    "mcp-wire-check": {
        "uses": "epistemedeus/mcp-wire-check@v0.1.0",
        "url": "https://github.com/marketplace/actions/mcp-wire-check",
        "tag": "v0.1.0",
        "input": "url",
        "http_status_observed": 200,
    },
}

MPP_ACTION = "mpp-and-ucp-check"
ACTIONS[MPP_ACTION] = {
    "uses": "epistemedeus/x402-data-gateway-skills/actions/mpp-and-ucp-check@8ada9206239a7423eaa2ec4d38b1410d873f8110",
    "url": "https://github.com/epistemedeus/x402-data-gateway-skills/tree/8ada9206239a7423eaa2ec4d38b1410d873f8110/actions/mpp-and-ucp-check",
    "input": "url",
}

DASHES = ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2015", "\u2212")
PITCH = ("signup", "sign up", "subscribe", "buy now", "book a demo")


def load_bytes(path):
    raw = Path(path).read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest(), len(raw)


def word_count(text):
    return len(text.split())


def hostname(url):
    host = urlparse(url).hostname
    if not host:
        raise ValueError(f"missing host in {url}")
    return host


def finding_codes(row):
    return [item.get("code") for item in (row.get("findings") or []) if item.get("code")]


def error_code(row):
    for finding in row.get("findings") or []:
        code = finding.get("code")
        if finding.get("severity") == "error" and isinstance(code, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", code):
            return code
    return None


def line_of(row):
    value = row.get("raw_payment_required_line_bytes")
    return value if isinstance(value, int) else None


def int_or_zero(value):
    return value if isinstance(value, int) else 0


def listed_amount(endpoint):
    if not endpoint:
        return None
    raw = (endpoint.get("get") or {}).get("listed_amount")
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int) and raw > 0:
        return raw
    if isinstance(raw, str) and raw.isdigit() and int(raw) > 0:
        return int(raw)
    return None


def dead_or_parked(row, dead_urls, not_live_urls):
    url = row.get("url") or ""
    if url in dead_urls or url in not_live_urls:
        return True
    dead = row.get("dead_host")
    if isinstance(dead, str) and dead.strip():
        return True
    blob = " ".join(
        str(row.get(key) or "") for key in ("error", "reason", "dead_host")
    ).lower()
    if "deployment_disabled" in blob or "parked" in blob:
        return True
    lowered = url.lower()
    if "/photo/" in lowered or "/video/" in lowered:
        return True
    if "pic.x.com" in lowered or "twimg.com" in lowered:
        return True
    return False


def overflow_amount(row):
    line = line_of(row) or 0
    value = row.get("payment_required_value_bytes")
    value_n = value if isinstance(value, int) else 0
    over = 0
    if line > CAP:
        over = max(over, line - CAP)
    if value_n > CAP:
        over = max(over, value_n - CAP)
    return over


def is_overflow(row):
    return overflow_amount(row) > 0


def sort_desc(rows, key):
    rows.sort(key=lambda row: row.get("url") or "")
    rows.sort(key=key, reverse=True)
    return rows


def protocol_sort_key(row):
    line = line_of(row) or 0
    full = int_or_zero(row.get("full_response_header_bytes"))
    status = int_or_zero(row.get("status"))
    codes = finding_codes(row)
    if row.get("protocol") == "mpp":
        return (
            1 if line > CAP else 0,
            1 if "cors_expose_headers_missing" in codes else 0,
            line,
            full,
            status,
        )
    if row.get("protocol") == "mcp":
        outcome = (row.get("mcp_initialize") or {}).get("outcome")
        return (
            1 if status >= 500 else 0,
            1 if outcome in ("http_error", "jsonrpc_error") else 0,
            full,
            status,
        )
    current = 1 if str(row.get("url") or "").endswith("/agent-card.json") else 0
    return (
        1 if status >= 500 else 0,
        1 if status >= 400 else 0,
        current,
        status,
        full,
    )


def browser_sort_key(row, audit_map):
    amount = listed_amount(audit_map.get(row["url"])) or 0
    acao = 1 if row.get("acao_covers_probe_origin") is True else 0
    return (acao, min(amount, 100_000_000), line_of(row) or 0)


def impact_score(row, category, audit_ep=None):
    """Any PAYMENT-REQUIRED overage outranks every card at or under 8190."""
    line_n = line_of(row) or 0
    value = row.get("payment_required_value_bytes")
    value_n = value if isinstance(value, int) else 0
    over = overflow_amount(row)
    full = row.get("full_response_header_bytes")
    reasons = []
    if line_n > CAP:
        reasons.append("payment_required_line_over_8190")
    if value_n > CAP:
        reasons.append("payment_required_value_over_8190")
    if isinstance(full, int) and full > CAP:
        reasons.append("header_block_over_8190")
    if over > 0:
        score = 100_000_000_000 + over * 1_000_000 + max(line_n, value_n)
    else:
        score = line_n
    if category == CAT_BROWSER:
        score += 50_000_000
        reasons.append("browser_readable_402_false")
        reasons.append("expose_omits_payment_required")
        if row.get("acao_covers_probe_origin") is True:
            score += 20_000_000
            reasons.append("allow_origin_covers_probe")
        amount = listed_amount(audit_ep)
        if isinstance(amount, int):
            score += min(amount, 100_000_000) // 100
            reasons.append("listed_amount")
        if audit_ep and audit_ep.get("required_brand"):
            reasons.append("required_brand")
    elif category == CAT_OVERFLOW:
        reasons.append("commercial_x402_overflow")
        if row.get("exposes_payment_required") is False:
            score += 2
            reasons.append("expose_omits_payment_required")
        if row.get("browser_readable_402") is False:
            score += 1
            reasons.append("browser_readable_402_false")
    elif category == CAT_PROTOCOL:
        reasons.append("protocol_" + str(row.get("protocol")))
        if over == 0:
            status = int_or_zero(row.get("status"))
            proto = row.get("protocol")
            if proto == "mpp":
                score += 40_000_000
            elif proto == "mcp":
                score += 30_000_000
                if status >= 500:
                    score += 10_000
            elif proto == "a2a":
                score += 20_000_000
                if status >= 500:
                    score += 20_000
                elif status >= 400:
                    score += 10_000
            if isinstance(full, int) and full > 0:
                score += full
        else:
            reasons.append("protocol_header_overflow")
            if row.get("exposes_payment_required") is False:
                score += 2
                reasons.append("expose_omits_payment_required")
    return score, reasons


def pool_overflow(rows, dead):
    chosen = []
    for row in rows:
        if row.get("protocol") != "x402" or not row.get("commercial_cors"):
            continue
        if row.get("verdict") != "FAIL" or not isinstance(row.get("status"), int):
            continue
        if dead(row) or not is_overflow(row):
            continue
        chosen.append(row)
    return sort_desc(chosen, overflow_amount)


def pool_brands(rows, audit_map, dead, exclude):
    chosen = []
    for row in rows:
        if row.get("url") in exclude:
            continue
        if row.get("protocol") != "x402" or not row.get("commercial_cors"):
            continue
        if row.get("status") != 402 or row.get("bazaar_header_ready") is not True:
            continue
        if row.get("browser_readable_402") is not False:
            continue
        if row.get("exposes_payment_required") is not False:
            continue
        if row.get("verdict") != "FAIL" or dead(row):
            continue
        endpoint = audit_map.get(row["url"])
        if not endpoint or not endpoint.get("required_brand"):
            continue
        chosen.append(row)
    return sort_desc(chosen, lambda row: browser_sort_key(row, audit_map))


def pool_protocol(rows, dead, exclude):
    chosen = []
    for row in rows:
        if row.get("url") in exclude:
            continue
        if row.get("protocol") not in ("mpp", "a2a", "mcp"):
            continue
        if row.get("verdict") != "FAIL" or not isinstance(row.get("status"), int):
            continue
        if dead(row):
            continue
        chosen.append(row)
    return chosen


def fill_protocols(rows, slots):
    if slots <= 0:
        return []
    grouped = {"mpp": [], "a2a": [], "mcp": []}
    for row in rows:
        grouped[row["protocol"]].append(row)
    for items in grouped.values():
        sort_desc(items, protocol_sort_key)
    chosen = []
    seen = set()

    def take(row):
        if row["url"] in seen or len(chosen) >= slots:
            return False
        chosen.append(row)
        seen.add(row["url"])
        return True

    for _pass in (1, 2):
        for proto in ("mpp", "a2a", "mcp"):
            have = sum(1 for row in chosen if row["protocol"] == proto)
            if have >= _pass:
                continue
            for row in grouped[proto]:
                if take(row):
                    break
    for proto in ("mcp", "mpp", "a2a"):
        for row in grouped[proto]:
            take(row)
    return chosen


def audit_display_url(url):
    parsed = urlsplit(url)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def unambiguous_audit_rows(audit, rows):
    index_counts = Counter(row["url"] for row in rows)
    by_url = {}
    ambiguous = set()
    for endpoint in audit.get("endpoints") or []:
        url = audit_display_url(endpoint["url"])
        if url in by_url:
            ambiguous.add(url)
        by_url[url] = endpoint
    return {
        url: endpoint for url, endpoint in by_url.items()
        if url not in ambiguous and index_counts[url] == 1
    }


def choose_rows(index, audit, top_n=TOP_N, max_overflow=MAX_OVERFLOW, min_protocol=MIN_PROTOCOL):
    dead_urls = {item.get("url") for item in index.get("filtered_dead_hosts") or []}
    not_live_urls = {item.get("url") for item in index.get("filtered_not_live") or []}

    def dead(row):
        return dead_or_parked(row, dead_urls, not_live_urls)

    audit_map = unambiguous_audit_rows(audit, index["results"])
    overflows = pool_overflow(index["results"], dead)[:max_overflow]
    exclude = {row["url"] for row in overflows}
    brand_cap = max(0, top_n - len(overflows) - min_protocol)
    brands = pool_brands(index["results"], audit_map, dead, exclude)[:brand_cap]
    exclude.update(row["url"] for row in brands)
    slots = top_n - len(overflows) - len(brands)
    protocols = fill_protocols(pool_protocol(index["results"], dead, exclude), slots)
    tagged = (
        [(CAT_OVERFLOW, row) for row in overflows]
        + [(CAT_BROWSER, row) for row in brands]
        + [(CAT_PROTOCOL, row) for row in protocols]
    )
    if len(tagged) != top_n:
        raise ValueError(f"expected {top_n} rows, got {len(tagged)}")
    urls = [row["url"] for _category, row in tagged]
    if len(urls) != len(set(urls)):
        raise ValueError("duplicate url in selection")
    return tagged, audit_map


def noncommercial_line_overflows(index):
    dead_urls = {item.get("url") for item in index.get("filtered_dead_hosts") or []}
    not_live_urls = {item.get("url") for item in index.get("filtered_not_live") or []}
    chosen = []
    for row in index["results"]:
        if row.get("protocol") != "x402" or row.get("commercial_cors"):
            continue
        if row.get("verdict") != "FAIL":
            continue
        if dead_or_parked(row, dead_urls, not_live_urls):
            continue
        line = line_of(row)
        if isinstance(line, int) and line > CAP:
            chosen.append(row)
    return sort_desc(chosen, lambda row: line_of(row) or 0)


def action_for(category, row):
    if row.get("protocol") == "mpp":
        return MPP_ACTION
    if category == CAT_PROTOCOL and row.get("protocol") == "a2a":
        return "a2a-card-lint"
    if category == CAT_PROTOCOL and row.get("protocol") == "mcp":
        return "mcp-wire-check"
    return "x402-cors-and-tags-check"


def check_command(slug, url):
    spec = ACTIONS[slug]
    quoted = json.dumps(url, ensure_ascii=True)
    command = (
        f'- {{uses: "{spec["uses"]}", with: {{{spec["input"]}: {quoted}}}}} # {spec["url"]}'
    )
    if "\n" in command or "\r" in command:
        raise ValueError(f"check command is not one line for {url}")
    return command


def bool_word(value):
    if value is True:
        return "true"
    if value is False:
        return "false"
    return "absent"


def sentence(text):
    text = text.strip()
    if not text:
        return ""
    if text[-1] not in ".!?":
        text += "."
    return text


def label_for(category, row, vendor):
    if category == CAT_OVERFLOW:
        label = "Commercial x402 header over 8190"
    elif category == CAT_BROWSER:
        label = "Commercial bazaar browser_readable_402 fail"
    elif row.get("protocol") == "mpp":
        label = "Failing MPP endpoint"
    elif row.get("protocol") == "a2a":
        label = "Failing A2A endpoint"
    else:
        label = "Failing MCP endpoint"
    if vendor:
        label = f"{label} for {vendor}"
    return label


def build_body(rank, row, category, command, badge, vendor):
    head = [
        sentence(
            f"Rank {rank}. {label_for(category, row, vendor)}. "
            f"Unpaid Tier-1 {row.get('response_http_version')} GET {row['url']} "
            f"at {row.get('fetched_at')} returned HTTP {row.get('status')}"
        )
    ]
    line = line_of(row)
    value = row.get("payment_required_value_bytes")
    full = row.get("full_response_header_bytes")
    if isinstance(line, int):
        head.append(
            sentence(
                f"Tier-1 wire: raw PAYMENT-REQUIRED line {line} bytes, "
                f"value {value} bytes, full header {full} bytes"
            )
        )
        if line > CAP:
            head.append(sentence(f"The line is {line - CAP} bytes over the 8190 cap"))
    else:
        head.append(
            sentence(f"Tier-1 wire: no PAYMENT-REQUIRED line, full header {full} bytes")
        )
    codes = finding_codes(row)
    expose_missing = "cors_expose_headers_missing" in codes or row.get(
        "exposes_payment_required"
    ) is False
    if category == CAT_BROWSER or (
        expose_missing and row.get("exposes_payment_required") is False
    ):
        if row.get("browser_readable_402") is False:
            head.append(sentence("browser_readable_402 is false"))
        head.append(sentence("Access-Control-Expose-Headers does not name PAYMENT-REQUIRED and PAYMENT-RESPONSE"))
        if category == CAT_BROWSER and row.get("bazaar_header_ready") is True:
            head.append(sentence("bazaar_header_ready is true"))
    elif category in (CAT_OVERFLOW, CAT_PROTOCOL) and isinstance(
        row.get("browser_readable_402"), bool
    ):
        head.append(
            sentence(
                "browser_readable_402 is "
                + bool_word(row.get("browser_readable_402"))
            )
        )
        if isinstance(row.get("exposes_payment_required"), bool):
            head.append(
                sentence(
                    "exposes_payment_required is "
                    + bool_word(row.get("exposes_payment_required"))
                )
            )
    if category == CAT_PROTOCOL and row.get("protocol") == "mcp":
        init = row.get("mcp_initialize") or {}
        if init.get("outcome"):
            head.append(sentence(f"MCP initialize outcome is {init.get('outcome')}"))
        elif init.get("attempted") is False:
            head.append(sentence("MCP initialize was not attempted"))
        code = error_code(row)
        if code:
            head.append(sentence(f"Finding code: {code}"))
    elif category == CAT_PROTOCOL and row.get("protocol") == "a2a":
        code = error_code(row)
        if code:
            head.append(sentence(f"Finding code: {code}"))
    optional = []
    if row.get("bazaar_header_ready") is True and category != CAT_BROWSER:
        optional.append(sentence("bazaar_header_ready is true"))
    if row.get("acao_covers_probe_origin") is True and row.get(
        "exposes_payment_required"
    ) is False:
        optional.append(
            sentence("Access-Control-Allow-Origin covers the probe origin")
        )
    if "tags_over_cap" in codes:
        optional.append("Resource tags exceed five.")
    tail = [
        sentence(f"Verdict {row.get('verdict')}"),
        sentence(f"CI recheck: {command}"),
        sentence(f"Re-check: {badge}"),
        "posted=false.",
    ]
    while True:
        text = " ".join(part for part in (head + optional + tail) if part)
        if word_count(text) < 120 or not optional:
            if word_count(text) >= 120:
                raise ValueError(f"card {rank} is {word_count(text)} words")
            return text
        optional.pop()


def measurement_bool(value):
    return value if isinstance(value, bool) else None


def card_from(rank, category, row, audit_map):
    endpoint = audit_map.get(row["url"])
    vendor = endpoint.get("vendor") if endpoint else None
    if vendor is not None and not isinstance(vendor, str):
        vendor = None
    host = hostname(row["url"])
    badge = BADGE + host
    slug = action_for(category, row)
    command = check_command(slug, row["url"])
    score, reasons = impact_score(row, category, endpoint)
    version = row.get("response_http_version")
    if version != "HTTP/1.1":
        raise ValueError(f"{row['url']} response version is {version}")
    body = build_body(rank, row, category, command, badge, vendor)
    count = word_count(body)
    sha = row.get("payment_required_line_sha256")
    outcome = (row.get("mcp_initialize") or {}).get("outcome")
    tags = row.get("tags_count")
    return {
        "rank": rank,
        "id": f"fixscore-v2-{rank:02d}",
        "category": category,
        "source_id": row.get("id"),
        "protocol": row.get("protocol"),
        "url": row["url"],
        "host": host,
        "vendor": vendor,
        "required_brand": bool(endpoint and endpoint.get("required_brand")),
        "commercial_cohort": bool(row.get("commercial_cors")),
        "verdict": row.get("verdict"),
        "http_status": row.get("status"),
        "http_version": version,
        "method": row.get("method") or "GET",
        "fetched_at": row.get("fetched_at"),
        "dead_host": False,
        "parked": False,
        "posted": False,
        "external_posts": 0,
        "tier": 1,
        "impact_score": score,
        "impact_reasons": reasons,
        "word_count": count,
        "measurements": {
            "raw_payment_required_line_bytes": line_of(row),
            "payment_required_value_bytes": (
                row.get("payment_required_value_bytes")
                if isinstance(row.get("payment_required_value_bytes"), int)
                else None
            ),
            "full_response_header_bytes": (
                row.get("full_response_header_bytes")
                if isinstance(row.get("full_response_header_bytes"), int)
                else None
            ),
            "payment_required_line_sha256": sha if isinstance(sha, str) else None,
            "bazaar_header_ready": measurement_bool(row.get("bazaar_header_ready")),
            "browser_readable_402": measurement_bool(row.get("browser_readable_402")),
            "exposes_payment_required": measurement_bool(
                row.get("exposes_payment_required")
            ),
            "expose_token_payment_required": measurement_bool(
                row.get("expose_token_payment_required")
            ),
            "access_control_allow_origin": (
                row.get("access_control_allow_origin")
                if isinstance(row.get("access_control_allow_origin"), str)
                else None
            ),
            "acao_covers_probe_origin": measurement_bool(
                row.get("acao_covers_probe_origin")
            ),
            "finding_codes": finding_codes(row),
            "tags_count": tags if isinstance(tags, int) and not isinstance(tags, bool) else None,
            "listed_amount": listed_amount(endpoint),
            "mcp_initialize_outcome": outcome if isinstance(outcome, str) else None,
        },
        "check_ref": ACTIONS[slug]["uses"].rsplit("@", 1)[1],
        "check_source_url": ACTIONS[slug]["url"],
        "marketplace_slug": slug if slug != MPP_ACTION else None,
        "marketplace_url": ACTIONS[slug]["url"] if slug != MPP_ACTION else None,
        "marketplace_tag": ACTIONS[slug].get("tag"),
        "check_command": command,
        "badge_url": badge,
        "body": body,
    }


def claim_note(measured):
    if measured == CLAIMED_TARGETS:
        return (
            f"Root claimed {CLAIMED_TARGETS} targets. "
            f"counts.targets is {measured}. "
            f"The results array length is {measured}. "
            "The claim matches the measured count."
        )
    return (
        f"Root claimed {CLAIMED_TARGETS} targets. "
        f"counts.targets is {measured}. "
        f"The results array length is {measured}. "
        "This report uses the measured count."
    )


def build_report():
    index, index_sha, index_bytes = load_bytes(INDEX_PATH)
    audit, audit_sha, audit_bytes = load_bytes(AUDIT_PATH)
    prior_raw = PRIOR_INDEX_PATH.read_bytes()
    prior_sha = hashlib.sha256(prior_raw).hexdigest()
    prior_bytes = len(prior_raw)
    return _report_from(
        index,
        audit,
        index_sha,
        index_bytes,
        audit_sha,
        audit_bytes,
        prior_sha,
        prior_bytes,
    )


def _report_from(index, audit, index_sha, index_bytes, audit_sha, audit_bytes, prior_sha, prior_bytes):
    counts = index["counts"]
    measured = counts.get("targets")
    results_n = len(index["results"])
    if measured != results_n:
        raise ValueError(f"counts.targets {measured} != results {results_n}")
    endpoints = audit.get("endpoints") or []
    audit_counts = audit.get("counts") or {}
    if audit_counts.get("endpoints") != len(endpoints):
        raise ValueError("commercial audit endpoint count does not match the array")
    if index.get("artifact") == "2026-12-03-v5":
        commercial_urls = Counter(
            row["url"] for row in index["results"] if row.get("commercial_cors")
        )
        audit_urls = Counter(audit_display_url(endpoint["url"]) for endpoint in endpoints)
        if commercial_urls != audit_urls:
            raise ValueError("v5 commercial_cors URLs do not match the audit URLs")
        recorded_prior = (audit.get("index_input") or {}).get("sha256")
        if prior_sha and recorded_prior and prior_sha != recorded_prior:
            raise ValueError("audit v4 sha256 does not match the merged index bytes")
    tagged, audit_map = choose_rows(index, audit)
    ranked = []
    for category, row in tagged:
        score, reasons = impact_score(row, category, audit_map.get(row["url"]))
        ranked.append((score, row["url"], category, row, reasons))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    cards = [
        card_from(rank, category, row, audit_map)
        for rank, (_score, _url, category, row, _reasons) in enumerate(ranked, start=1)
    ]
    excluded = []
    if index.get("artifact") == "2026-12-03-v5":
        excluded = noncommercial_line_overflows(index)
    by_category = {category: 0 for category in CATEGORIES}
    by_protocol = {}
    for card in cards:
        by_category[card["category"]] += 1
        by_protocol[card["protocol"]] = by_protocol.get(card["protocol"], 0) + 1
    probe = index.get("probe") or {}
    longest = excluded[0] if excluded else None
    listings = []
    for slug, spec in ACTIONS.items():
        if slug == MPP_ACTION:
            continue
        listings.append(
            {
                "slug": slug,
                "url": spec["url"],
                "uses": spec["uses"],
                "tag": spec["tag"],
                "http_status_observed": spec["http_status_observed"],
            }
        )
    report = {
        "schema": "fix-your-score-v2.top25",
        "schema_file": "experiments/fix-your-score-v2/handback-cards.schema.json",
        "title": "Top 25 Fix-Your-Score handback cards",
        "contact": CONTACT,
        "posted": False,
        "external_posts": 0,
        "posts": [],
        "tier": 1,
        "research_method": probe.get("research_method"),
        "claim": {
            "root_claimed_targets": CLAIMED_TARGETS,
            "measured_targets": measured,
            "measured_results": results_n,
            "claim_matches_file": measured == CLAIMED_TARGETS,
            "note": claim_note(measured),
        },
        "source_index": {
            "url": INDEX_URL,
            "local_path": "experiments/fix-your-score-v2/index-2026-12-03-v5.json",
            "artifact": index.get("artifact"),
            "sha256": index_sha,
            "bytes": index_bytes,
            "http_request_version": probe.get("http_request_version"),
            "probe_started_at": probe.get("started_at"),
            "probe_finished_at": probe.get("finished_at"),
            "research_method": probe.get("research_method"),
            "posted": index.get("posted"),
        },
        "commercial_audit": {
            "path": "experiments/commercial-cors-audit-v1/results-2026-12-03.json",
            "sha256": audit_sha,
            "bytes": audit_bytes,
            "endpoints": len(endpoints),
            "counts_endpoints": audit_counts.get("endpoints"),
            "http_402": audit_counts.get("http_402"),
            "bazaar_ready": audit_counts.get("bazaar_ready"),
            "silent_expose_fail": audit_counts.get("silent_expose_fail"),
            "expose_pass": audit_counts.get("expose_pass"),
            "required_brand_bazaar_ready": audit_counts.get("required_brand_bazaar_ready"),
            "required_brand_silent_expose_fail": audit_counts.get(
                "required_brand_silent_expose_fail"
            ),
            "prior_index_sha256_recorded": (audit.get("index_input") or {}).get("sha256"),
            "prior_index_path": "conformance-index/index-2026-12-03-v4.json",
            "prior_index_sha256_from_bytes": prior_sha,
            "prior_index_bytes": prior_bytes,
            "prior_index_sha256_matches": (
                prior_sha == (audit.get("index_input") or {}).get("sha256")
                if prior_sha
                else None
            ),
            "posted": audit.get("posted"),
        },
        "marketplace": {
            "fetched_by_generator": False,
            "observed_on": "2026-12-03",
            "listings": listings,
        },
        "selection": {
            "cards_emitted": len(cards),
            "by_category": by_category,
            "by_protocol": by_protocol,
            "excluded_noncommercial_x402_line_overflows": len(excluded),
            "longest_excluded_noncommercial_line_bytes": (
                line_of(longest) if longest else None
            ),
            "longest_excluded_noncommercial_url": longest["url"] if longest else None,
        },
        "filters": [
            "drop dead_host",
            "drop parked domain and x-vercel-error DEPLOYMENT_DISABLED",
            "drop filtered_not_live",
            "drop rows with no HTTP status",
            "drop photo, video, pic.x.com, and twimg hosts",
            "category payment_required_over_8190 keeps commercial_cors x402 FAIL rows whose PAYMENT-REQUIRED line or value is over 8190",
            "category commercial_bazaar_browser_readable_402 keeps required-brand commercial rows with bazaar_header_ready true, HTTP 402, browser_readable_402 false, and exposes_payment_required false",
            "category protocol_mpp_a2a_mcp keeps verdict FAIL rows for mpp, a2a, and mcp",
        ],
        "impact_model": [
            "A PAYMENT-REQUIRED line or value over 8190 scores 100000000000 plus the overage times 1000000. That class outranks every card at or under 8190.",
            "Inside that class, a longer overage ranks higher. The commercial x402 overflows are the commercial_cors set. An MPP row over 8190 stays in the protocol category and still sorts with the overflows.",
            "Commercial bazaar cards add 50000000, plus 20000000 when Access-Control-Allow-Origin covers the probe origin, plus listed_amount capped at 100000000 and divided by 100, plus the line length.",
            "Other MPP cards add 40000000. MCP cards add 30000000, plus 10000 when status is 500 or higher. A2A cards add 20000000, plus 20000 on status 500 or higher, or 10000 on status 400 through 499. Non-overflow protocol cards also add the full header length.",
            "Selection keeps every commercial x402 overflow up to 12, then required-brand expose failures, and reserves at least 3 protocol slots. Protocol fill takes one MPP, one A2A, and one MCP, then a second of each, then remaining MCP fails, then remaining MPP, then remaining A2A.",
            "A2A order prefers HTTP 5xx, then the current agent-card.json path, then other HTTP 4xx.",
            "Tie break is the URL in ascending order.",
            "Longer non-commercial x402 lines stay out of this commercial handback.",
        ],
        "qa_header": probe.get("qa_header"),
        "qa_probes_count_as_outside_demand": False,
        "qa_probes_count_as_outside_revenue": False,
        "qa_note": (
            "X-Pilot-QA: 1 marks synthetic QA traffic. These observations establish availability only. "
            "posted=false. external_posts=0."
        ),
        "cards": cards,
    }
    assert_report_clean(report)
    return report


def iter_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from iter_strings(key)
            yield from iter_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from iter_strings(item)


def assert_clean(text):
    lowered = text.lower()
    for dash in DASHES:
        if dash in text or dash.encode("unicode_escape").decode("ascii") in text:
            raise ValueError("banned dash in output")
    if "abuse@" in lowered:
        raise ValueError("banned mailbox in output")
    if "neomorphic llc" in lowered:
        raise ValueError("banned legal name in output")
    for pitch in PITCH:
        if pitch in lowered:
            raise ValueError(f"pitch text in output: {pitch}")
    text.encode("ascii")


def assert_report_clean(report):
    for item in iter_strings(report):
        assert_clean(item)


def render_markdown(report):
    claim = report["claim"]
    source = report["source_index"]
    audit = report["commercial_audit"]
    selection = report["selection"]
    lines = [
        "# Top 25 Fix-Your-Score handback cards",
        "",
        f"Contact: {report['contact']}",
        "",
        "posted: false",
        "",
        "external_posts: 0",
        "",
        (
            "Generated by `experiments/fix-your-score-v2/generate_fix_cards_v2.py`. "
            "The generator posts nothing and opens no socket."
        ),
        "",
        "## Measured inputs",
        "",
        "The cards use the accepted historical public projection. Display URLs omit original query strings. A recheck of a displayed route can differ when the original request depended on its query.",
        "",
        "MCP initialize outcomes are historical classifications with successful correlation unverified. WebMCP labels in the source describe lexical checks.",
        "",
        f"v5 index URL: {source['url']}",
        "",
        f"Local bytes: `{source['local_path']}`",
        "",
        f"SHA-256: `{source['sha256']}`",
        "",
        f"Bytes: {source['bytes']}",
        "",
        claim["note"],
        "",
        f"Artifact: {source['artifact']}.",
        "",
        (
            f"Probe window: {source['probe_started_at']} to {source['probe_finished_at']}. "
            f"Research method: {source['research_method']}. "
            f"HTTP request version: {source['http_request_version']}."
        ),
        "",
        "The ranking uses commercial audit details only when a public display URL maps to one audit row and one index row.",
        "",
        f"Commercial audit: `{audit['path']}`",
        "",
        f"SHA-256: `{audit['sha256']}`",
        "",
        f"Bytes: {audit['bytes']}",
        "",
        (
            f"Endpoints: {audit['endpoints']}. "
            f"HTTP 402: {audit['http_402']}. "
            f"Bazaar-ready: {audit['bazaar_ready']}. "
            f"Silent expose fail: {audit['silent_expose_fail']}. "
            f"Expose pass: {audit['expose_pass']}. "
            f"Required-brand bazaar rows: {audit['required_brand_bazaar_ready']}. "
            f"Required-brand silent expose fails: {audit['required_brand_silent_expose_fail']}."
        ),
        "",
        (
            f"The audit records prior index SHA-256 `{audit['prior_index_sha256_recorded']}` "
            f"for `{audit['prior_index_path']}`. "
            f"SHA-256 from those merged bytes is `{audit['prior_index_sha256_from_bytes']}`. "
            "The recorded hash matches the file."
        ),
        "",
        "## Marketplace tags observed on 2026-12-03",
        "",
        "The generator does not refetch these listings. Each listing returned HTTP 200 on that read.",
        "",
    ]
    for listing in report["marketplace"]["listings"]:
        lines.append(
            f"- {listing['url']} latest tag {listing['tag']}. One-line uses: `{listing['uses']}`."
        )
    lines.extend(["", f"- MPP source-pinned recheck: `{ACTIONS[MPP_ACTION]['uses']}`."])
    lines.extend(
        [
            "",
            "## Selection",
            "",
            (
                f"Cards emitted: {selection['cards_emitted']}. "
                f"Header overflow: {selection['by_category'][CAT_OVERFLOW]}. "
                f"Commercial bazaar browser_readable_402: {selection['by_category'][CAT_BROWSER]}. "
                f"MPP, A2A, and MCP fails: {selection['by_category'][CAT_PROTOCOL]}."
            ),
            "",
            (
                "Rank is impact. A PAYMENT-REQUIRED line or value over 8190 outranks every "
                "card whose line and value are at or under 8190. Commercial x402 overflows are the commercial_cors cohort. "
                "Required-brand rows are the commercial bazaar cards whose "
                "Access-Control-Expose-Headers omits PAYMENT-REQUIRED, which makes "
                "browser_readable_402 false. Protocol cards are verdict FAIL for MPP, A2A, and MCP. "
                "An MPP row that is also over 8190 stays in the protocol category and sorts with the long lines."
            ),
            "",
            (
                f"Non-commercial x402 lines over 8190 left out of this handback: "
                f"{selection['excluded_noncommercial_x402_line_overflows']}. "
                f"Longest excluded line: {selection['longest_excluded_noncommercial_line_bytes']} bytes "
                f"at {selection['longest_excluded_noncommercial_url']}."
            ),
            "",
            report["qa_note"],
            "",
            "## Cards",
            "",
        ]
    )
    for card in report["cards"]:
        lines.append(f"## Card {card['rank']}")
        lines.append("")
        lines.append(card["body"])
        lines.append("")
    lines.append(f"Contact: {report['contact']}")
    lines.append("")
    text = "\n".join(lines)
    assert_clean(text)
    return text


def write_outputs(report, json_path=JSON_PATH, markdown_path=MARKDOWN_PATH):
    json_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, indent=2, ensure_ascii=True) + "\n"
    assert_clean(payload)
    json_path.write_text(payload, encoding="ascii")
    markdown_path.write_text(render_markdown(report), encoding="ascii")


def main():
    report = build_report()
    write_outputs(report)
    longest = max(card["word_count"] for card in report["cards"])
    print(
        f"wrote {len(report['cards'])} cards, longest {longest} words, "
        f"targets {report['claim']['measured_targets']}, "
        f"claim_matches {report['claim']['claim_matches_file']}"
    )


if __name__ == "__main__":
    main()
