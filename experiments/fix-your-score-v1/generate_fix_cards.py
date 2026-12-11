#!/usr/bin/env python3
"""EXP-016 weekly Fix-Your-Score loop.

Reads the merged 386-target index and writes 20 handback cards.
Standard library only. This program does not open a socket and does not post.
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
OUT_DIR = Path(__file__).resolve().parent
JSON_PATH = OUT_DIR / "top-20-handback-cards.json"
MARKDOWN_PATH = OUT_DIR / "TOP-20-HANDBACK-CARDS.md"

CAP = 8190
TOP_N = 20
PROTOCOLS = ("x402", "mcp", "a2a")
CONTACT = "contact@neomorphic.io"
BADGE = "https://api.neomorphic.io/api/lab/v1/conformance-index/badge.svg?host="
DOCTOR = (
    "curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py"
    " && python3 x402-doctor.py --json "
)
FORBIDDEN = (
    "\u2010",
    "\u2011",
    "\u2012",
    "\u2013",
    "\u2014",
    "\u2015",
    "\u2212",
    "abuse@",
    "Neomorphic" + " LLC",
    "signup",
    "sign up",
    "subscribe",
)


def load_index(path=INDEX_PATH):
    return json.loads(path.read_text(encoding="utf-8"))


def word_count(text):
    return len(text.split())


def hostname(url):
    host = urlparse(url).hostname
    if not host:
        raise ValueError(f"missing host in {url}")
    return host


def finding_codes(row):
    return [item.get("code") for item in (row.get("findings") or []) if item.get("code")]


def payers_of(row):
    catalog = row.get("catalog_quality") or {}
    if not isinstance(catalog, dict):
        return 0
    value = catalog.get("l30_days_unique_payers")
    return value if isinstance(value, int) and value > 0 else 0


def dead_or_parked(row, dead_urls, not_live_urls):
    url = row.get("url") or ""
    if url in dead_urls or url in not_live_urls:
        return True
    if row.get("dead_host"):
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


def streamable_error(row):
    outcome = (row.get("mcp_initialize") or {}).get("outcome")
    return outcome in ("http_error", "jsonrpc_error")


def failing(row):
    return row.get("verdict") == "FAIL" or streamable_error(row)


def impact_parts(row):
    """Higher points rank first.

    A longer raw PAYMENT-REQUIRED line above 8190 always outranks a shorter one.
    Added findings never reorder two different line lengths. Below that class,
    a full header over 8190 outranks an MCP Streamable HTTP error, which outranks
    bazaar_header_ready false, which outranks a missing CORS expose list.
    """
    score = 0
    reasons = []
    line = row.get("raw_payment_required_line_bytes")
    value = row.get("payment_required_value_bytes")
    full = row.get("full_response_header_bytes")
    codes = finding_codes(row)
    line_over = isinstance(line, int) and line > CAP
    if line_over:
        # One extra byte of line is 100000000 points, above every other term.
        score += line * 100_000_000
        reasons.append("payment_required_line_over_8190")
    if isinstance(value, int) and value > CAP:
        score += value * 1_000
        reasons.append("payment_required_value_over_8190")
    if isinstance(full, int) and full > CAP:
        reasons.append("header_block_over_8190")
        score += full if line_over else 50_000_000_000 + full
    if streamable_error(row):
        reasons.append("mcp_streamable_http_error")
        score += 4 if line_over else 9_000_000_000
    bazaar_false = (
        row.get("protocol") == "x402"
        and row.get("status") == 402
        and row.get("bazaar_header_ready") is False
        and row.get("verdict") == "FAIL"
    )
    if bazaar_false:
        reasons.append("bazaar_header_ready_false")
        score += 3 if line_over else 8_000_000_000
    if "cors_expose_headers_missing" in codes:
        reasons.append("cors_expose_headers_missing")
        score += 2 if line_over else 5_000_000_000
    if "tags_over_cap" in codes:
        reasons.append("tags_over_cap")
        score += 1 if line_over else 1_000_000_000
    if score == 0 and row.get("verdict") == "FAIL":
        score += 100
        reasons.append("other_fail")
    return score, reasons


def eligible_rows(index):
    dead_urls = {item.get("url") for item in index.get("filtered_dead_hosts") or []}
    not_live_urls = {item.get("url") for item in index.get("filtered_not_live") or []}
    chosen = []
    for row in index["results"]:
        if row.get("protocol") not in PROTOCOLS:
            continue
        if not isinstance(row.get("status"), int):
            continue
        if dead_or_parked(row, dead_urls, not_live_urls):
            continue
        if not failing(row):
            continue
        score, reasons = impact_parts(row)
        if score <= 0:
            continue
        chosen.append((score, payers_of(row), row.get("url") or "", reasons, row))
    chosen.sort(key=lambda item: (-item[0], -item[1], item[2]))
    return chosen


def check_command(row, reasons):
    quoted = shlex.quote(row["url"])
    doctor = DOCTOR + quoted
    if any(
        reason in {
            "payment_required_line_over_8190",
            "payment_required_value_over_8190",
            "header_block_over_8190",
        }
        for reason in reasons
    ):
        return doctor
    if "mcp_streamable_http_error" in reasons or row.get("protocol") == "mcp":
        return f"python3 actions/mcp-wire-check/mcp_wire_check.py --url {quoted} --json"
    if "bazaar_header_ready_false" in reasons:
        return f"python3 actions/x402-bazaar-check/x402_bazaar_check.py --urls {quoted} --json"
    if "cors_expose_headers_missing" in reasons:
        return (
            "node actions/x402-cors-and-tags-check/bin/check.mjs "
            f"--url {quoted} --no-preflight --json"
        )
    if row.get("protocol") == "a2a":
        return f"python3 actions/a2a-card-lint/a2a_card_lint.py --url {quoted} --json"
    return doctor


def wire_sentence(row):
    line = row.get("raw_payment_required_line_bytes")
    value = row.get("payment_required_value_bytes")
    full = row.get("full_response_header_bytes")
    bits = []
    if isinstance(line, int):
        bits.append(f"raw PAYMENT-REQUIRED line {line} bytes")
    if isinstance(value, int):
        bits.append(f"value {value} bytes")
    if isinstance(full, int):
        bits.append(f"full header {full} bytes")
    if not bits:
        return f"HTTP {row.get('status')} stored no PAYMENT-REQUIRED lengths."
    text = "Tier-1 wire: " + ", ".join(bits) + "."
    if isinstance(line, int) and line > CAP:
        text += f" The line is {line - CAP} bytes over the 8190 fail cap."
    elif isinstance(value, int) and value > CAP:
        text += f" The value is {value - CAP} bytes over the 8190 fail cap."
    elif isinstance(full, int) and full > CAP:
        text += f" The full header is {full - CAP} bytes over the 8190 fail cap."
    return text


def build_body(rank, row, reasons, command, badge):
    bazaar = row.get("bazaar_header_ready")
    bazaar_text = "true" if bazaar is True else "false" if bazaar is False else "absent"
    required = [
        (
            f"Rank {rank}. Unpaid Tier-1 {row.get('method') or 'GET'} {row['url']} "
            f"at {row.get('fetched_at')} returned HTTP {row.get('status')}."
        ),
        wire_sentence(row),
        f"bazaar_header_ready is {bazaar_text}.",
        f"Verdict {row.get('verdict')}.",
        f"Unpaid one-line check: {command}.",
        f"Re-check: {badge}.",
        "posted=false.",
    ]
    optional = []
    if "cors_expose_headers_missing" in reasons:
        optional.append(
            "Access-Control-Expose-Headers does not name PAYMENT-REQUIRED and PAYMENT-RESPONSE."
        )
    if "tags_over_cap" in reasons and isinstance(row.get("tags_count"), int):
        optional.append(
            f"resource.tags has {row['tags_count']} entries. The cap is 5."
        )
    if "mcp_streamable_http_error" in reasons:
        outcome = (row.get("mcp_initialize") or {}).get("outcome")
        optional.append(
            f"MCP Streamable HTTP initialize outcome is {outcome} for protocolVersion 2025-03-26."
        )
    # Keep the measured findings. Drop from the end of the optional list if needed.
    while True:
        parts = required[:3] + optional + required[3:]
        text = " ".join(parts)
        if word_count(text) < 120 or not optional:
            return text
        optional.pop()


def card_from(rank, packed):
    score, payers, _url, reasons, row = packed
    host = hostname(row["url"])
    badge = BADGE + host
    command = check_command(row, reasons)
    if "\n" in command or "\r" in command:
        raise ValueError(f"check command is not one line for {row['url']}")
    body = build_body(rank, row, reasons, command, badge)
    for token in FORBIDDEN:
        if token in body or token in command:
            raise ValueError(f"forbidden text in card {rank}: {token!r}")
    count = word_count(body)
    if count >= 120:
        raise ValueError(f"card {rank} is {count} words")
    return {
        "rank": rank,
        "id": f"exp016-{rank:02d}",
        "source_id": row.get("id"),
        "protocol": row.get("protocol"),
        "url": row["url"],
        "host": host,
        "verdict": row.get("verdict"),
        "http_status": row.get("status"),
        "fetched_at": row.get("fetched_at"),
        "dead_host": False,
        "parked": False,
        "posted": False,
        "external_posts": 0,
        "tier": 1,
        "impact_score": score,
        "impact_reasons": reasons,
        "l30_days_unique_payers": payers,
        "word_count": count,
        "measurements": {
            "raw_payment_required_line_bytes": row.get("raw_payment_required_line_bytes"),
            "payment_required_value_bytes": row.get("payment_required_value_bytes"),
            "full_response_header_bytes": row.get("full_response_header_bytes"),
            "payment_required_line_sha256": row.get("payment_required_line_sha256"),
            "bazaar_header_ready": row.get("bazaar_header_ready"),
            "finding_codes": finding_codes(row),
            "tags_count": row.get("tags_count"),
            "mcp_initialize_outcome": (row.get("mcp_initialize") or {}).get("outcome"),
        },
        "check_command": command,
        "badge_url": badge,
        "body": body,
    }


def build_report(index=None):
    index = load_index() if index is None else index
    ranked = eligible_rows(index)
    cards = [card_from(rank, packed) for rank, packed in enumerate(ranked[:TOP_N], start=1)]
    if len(cards) != TOP_N:
        raise ValueError(f"expected {TOP_N} cards, got {len(cards)}")
    probe = index["probe"]
    counts = index["counts"]
    return {
        "schema": "fix-your-score-v1.top20",
        "experiment": "EXP-016",
        "title": "Weekly Fix-Your-Score handback cards",
        "contact": CONTACT,
        "posted": False,
        "external_posts": 0,
        "posts": [],
        "research_method_loop": "x-twitter-agentic-research v1.6",
        "research_method_index": probe.get("research_method"),
        "source_index": "conformance-index/index-2026-12-03-v4.json",
        "source_artifact": index.get("artifact"),
        "source_probe_started_at": probe.get("started_at"),
        "source_probe_finished_at": probe.get("finished_at"),
        "targets_in_index": counts.get("targets"),
        "eligible_failing_rows": len(ranked),
        "cards_emitted": len(cards),
        "filters": [
            "drop dead_host",
            "drop parked domain and x-vercel-error DEPLOYMENT_DISABLED",
            "drop filtered_not_live",
            "drop rows with no HTTP status",
            "keep protocols x402, mcp, and a2a",
            "keep verdict FAIL or an MCP Streamable HTTP initialize error",
        ],
        "impact_model": [
            "payment_required_line_over_8190: line bytes times 100000000",
            "payment_required_value_over_8190: value bytes times 1000",
            "header_block_over_8190: 50000000000 plus the full header bytes, or the full header bytes when the line is already over 8190",
            "mcp_streamable_http_error: 9000000000 when the line is not over 8190",
            "bazaar_header_ready_false on HTTP 402 FAIL: 8000000000 when the line is not over 8190",
            "cors_expose_headers_missing: 5000000000 when the line is not over 8190",
            "tags_over_cap: 1000000000 when the line is not over 8190",
            "tie break: higher l30_days_unique_payers, then URL",
        ],
        "qa_note": (
            "Probes that send X-Pilot-QA: 1 stay in the record. "
            "This file does not move them outside agent traffic or outside customer revenue."
        ),
        "cards": cards,
    }


def render_markdown(report):
    lines = [
        "# EXP-016 Top 20 handback cards",
        "",
        f"Contact: {report['contact']}",
        "",
        "posted=false",
        "",
        "external_posts=0",
        "",
        (
            "Generated by `experiments/fix-your-score-v1/generate_fix_cards.py` "
            f"from `{report['source_index']}` "
            f"({report['targets_in_index']} targets, artifact {report['source_artifact']}). "
            "The generator posts nothing."
        ),
        "",
        (
            f"Index research method: {report['research_method_index']}. "
            f"Loop rule: {report['research_method_loop']}. "
            "v1.6 on these cards means each card is self-contained, unpaid, and posted=false."
        ),
        "",
        (
            f"Probe window: {report['source_probe_started_at']} to "
            f"{report['source_probe_finished_at']}. "
            f"Eligible failing rows after the dead and parked filter: "
            f"{report['eligible_failing_rows']}. Cards emitted: {report['cards_emitted']}."
        ),
        "",
        (
            "Rank is impact. A longer raw PAYMENT-REQUIRED line above 8190 bytes outranks "
            "a shorter one. A line over 8190 outranks a full header over 8190, an MCP "
            "Streamable HTTP initialize error, bazaar_header_ready false, and a missing "
            "CORS expose list. Ties break on catalog l30_days_unique_payers, then the URL."
        ),
        "",
        report["qa_note"],
        "",
        "## Cards",
        "",
    ]
    for card in report["cards"]:
        lines.append(f"## Card {card['rank']}")
        lines.append("")
        lines.append(card["body"])
        lines.append("")
    lines.append(f"Contact: {report['contact']}")
    lines.append("")
    text = "\n".join(lines)
    for token in FORBIDDEN:
        if token in text:
            raise ValueError(f"forbidden text in markdown: {token!r}")
    return text


def write_outputs(report, json_path=JSON_PATH, markdown_path=MARKDOWN_PATH):
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")


def main():
    report = build_report()
    write_outputs(report)
    longest = max(card["word_count"] for card in report["cards"])
    print(
        f"wrote {len(report['cards'])} cards, longest {longest} words, "
        f"eligible {report['eligible_failing_rows']}"
    )


if __name__ == "__main__":
    main()
