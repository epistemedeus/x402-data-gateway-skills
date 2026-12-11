#!/usr/bin/env python3
"""Build the live-fetch receipt from bodies saved by this research run.

The script reads /tmp/aah-fetch. It writes status, byte count, SHA-256, and
whether predefined ASCII needles occur. It does not copy response bodies.
"""

from __future__ import annotations

import hashlib
import json
import re
import ssl
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "receipts" / "live-fetch-receipt.json"
CACHE = Path("/tmp/aah-fetch")

NEEDLES = {
    0: [
        "generativeAi",
        "AI Overviews",
        "AI Mode",
        "May 18, 2026",
        "Wednesday, December 9, 2026",
        "https://example.com/guide",
        "query-level breakdowns",
    ],
    1: [
        "generativeAi",
        "webMultimodal",
        "May 18, 2026",
        "Last updated 2026-12-09 UTC.",
        "Not returned when",
    ],
    2: [
        "AI Overviews",
        "AI Mode",
        "August 31, 2026",
    ],
    3: [
        "Introducing Search Generative AI performance reports",
    ],
    4: [
        "both client- and server-side",
        "8.3.73",
        "Last updated 2026-11-13 UTC.",
    ],
    5: [
        "com.android.installreferrer:installreferrer:2.2",
        "90 days",
        "referrerClickTimestampSeconds",
        "installBeginTimestampSeconds",
        "googlePlayInstantParam",
    ],
    6: [
        "getInstallReferrer",
        "getReferrerClickTimestampSeconds",
        "getInstallBeginTimestampSeconds",
        "getGooglePlayInstantParam",
    ],
    7: [
        "DEVELOPER_ERROR",
        "FEATURE_NOT_SUPPORTED",
        "SERVICE_DISCONNECTED",
        "SERVICE_UNAVAILABLE",
    ],
    8: [
        "Signature-Agent",
        "web-bot-auth",
        "MUST NOT attach policy",
        "/.well-known/http-message-signatures-directory",
        "bare String",
    ],
    9: [
        "draft-ietf-webbotauth-httpsig-protocol",
        "\"rev\": \"01\"",
        "2026-10-29T10:32:27Z",
    ],
    10: [
        "Mcp-Session-Id",
        "ignore it, and do not mint or echo",
        "2025-11-25",
    ],
    11: [
        "Mcp-Session-Id",
        "SEP-2567",
    ],
    12: [
        "MCP-Session-Id",
        "MCP-Protocol-Version",
    ],
    15: [
        "SettlementResponse",
        "Session handling mechanisms",
        "Correlation tracking",
    ],
    16: [
        "PAYMENT-RESPONSE",
        "PAYMENT-REQUIRED",
        "PAYMENT-SIGNATURE",
    ],
    20: [
        "`receipt_url`",
        "`payment_intent`",
        "`status` (enum)",
    ],
    21: [
        "`latest_charge`",
        "requires_payment_method",
        "succeeded",
    ],
    23: [
        "/api/v1.0/attribution",
        "last_click, scientific, first_click",
        "scientificDaysRange",
        "U_SHAPED",
    ],
    24: [
        "hyros_get_lead_journey",
        "hyros_get_conversion_paths",
        "LAST_CLICK",
        "FIRST_CLICK",
        "SCIENTIFIC",
    ],
}

ABSENT = {
    6: ["getInstallVersion", "ServerSeconds"],
    23: ["Signature-Agent", "PAYMENT-RESPONSE", "generativeAi", "x402"],
    24: ["Signature-Agent", "PAYMENT-RESPONSE", "generativeAi", "x402"],
}

TAG_STRIP = {0, 1, 2, 4, 5, 6, 7, 8}


def strip_tags(raw):
    text = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", raw)
    text = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", text)
    text = re.sub(r"(?is)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text)


def needle_report(index, raw):
    haystacks = [("raw", raw)]
    if index in TAG_STRIP:
        haystacks.append(("tag_stripped", strip_tags(raw)))
    found = []
    for needle in NEEDLES.get(index, []):
        mode = None
        for name, haystack in haystacks:
            if needle in haystack:
                mode = name
                break
        found.append({"needle": needle, "found": mode is not None, "match": mode})
    absent = []
    for needle in ABSENT.get(index, []):
        present = any(needle in haystack for _name, haystack in haystacks)
        absent.append({"needle": needle, "absent_from_fetched_bytes": not present})
    return found, absent


def commit_summary(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        return None
    commit = data[0]
    message = (commit.get("commit") or {}).get("message") or ""
    subject = message.splitlines()[0]
    if not subject.isascii():
        subject = None
    return {
        "sha": commit.get("sha"),
        "committer_date": ((commit.get("commit") or {}).get("committer") or {}).get("date"),
        "subject": subject,
    }


def main():
    meta = json.loads((CACHE / "fetch-meta.json").read_text(encoding="utf-8"))
    extra = json.loads((CACHE / "extra-meta.json").read_text(encoding="utf-8"))
    fetches = []
    for row in meta["results"]:
        item = {
            "url": row["url"],
            "status": row.get("status"),
            "final_url": row.get("final_url"),
            "content_type": row.get("content_type"),
            "bytes": row.get("bytes"),
            "sha256": row.get("sha256"),
            "truncated": row.get("truncated"),
            "elapsed_ms": row.get("elapsed_ms"),
            "error_type": row.get("error_type"),
        }
        body_name = row.get("body_file")
        if body_name:
            body_path = CACHE / body_name
            digest = hashlib.sha256(body_path.read_bytes()).hexdigest()
            item["sha256_recomputed"] = digest
            item["sha256_matches_body"] = digest == row.get("sha256")
            raw = body_path.read_text(encoding="utf-8", errors="replace")
            found, absent = needle_report(row["index"], raw)
            if found:
                item["needles"] = found
            if absent:
                item["absent_needles"] = absent
        fetches.append(item)

    extras = []
    labels = [
        "x402_spec_path_commit",
        "x402_http_path_commit",
        "mcp_2026_07_28_transport_path_commit",
        "mcp_2026_07_28_changelog_path_commit",
        "mcp_2025_11_25_transport_path_commit",
        "mcp_draft_transport_listing",
        "mcp_draft_streamable_http",
    ]
    for label, row in zip(labels, extra):
        body = CACHE / row["body"]
        digest = hashlib.sha256(body.read_bytes()).hexdigest()
        entry = {
            "label": label,
            "url": row["url"],
            "status": row["status"],
            "bytes": row["bytes"],
            "sha256": row["sha256"],
            "sha256_matches_body": digest == row["sha256"],
            "elapsed_ms": row["elapsed_ms"],
        }
        if label.endswith("path_commit"):
            entry["commit"] = commit_summary(body)
        if label == "mcp_draft_streamable_http":
            text = body.read_text(encoding="utf-8", errors="replace")
            entry["needles"] = [
                {
                    "needle": "ignore it, and do not mint or echo",
                    "found": "ignore it, and do not mint or echo" in text,
                    "match": "raw",
                },
                {
                    "needle": "Mcp-Session-Id",
                    "found": "Mcp-Session-Id" in text,
                    "match": "raw",
                },
            ]
        extras.append(entry)

    probe = {"url": "https://fixture.example/jwks.json"}
    started = datetime.now(timezone.utc)
    try:
        request = urllib.request.Request(
            probe["url"],
            headers={"User-Agent": meta["user_agent"]},
        )
        with urllib.request.urlopen(request, timeout=8, context=ssl.create_default_context()) as response:
            probe["status"] = response.status
            probe["bytes"] = len(response.read(1000))
    except Exception as exc:
        probe["error_type"] = type(exc).__name__
        probe["status"] = getattr(exc, "code", None)
        probe["error"] = str(exc)[:300]
    probe["elapsed_ms"] = round((datetime.now(timezone.utc) - started).total_seconds() * 1000, 3)
    probe["identity_attached"] = False

    search = {"repo": "epistemedeus/samedaydesk", "queries": []}
    for query in ("x402", "PAYMENT-RESPONSE"):
        entry = {"query": query}
        for attempt in (1, 2):
            completed = subprocess.run(
                [
                    "gh", "api",
                    "-H", "Accept: application/vnd.github+json",
                    f"/search/code?q=repo:epistemedeus/samedaydesk+{query}",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            entry = {"query": query, "attempt": attempt, "exit_code": completed.returncode}
            try:
                payload = json.loads(completed.stdout)
            except json.JSONDecodeError:
                entry["stdout_is_json"] = False
                break
            entry["status"] = payload.get("status")
            entry["total_count"] = payload.get("total_count")
            entry["incomplete_results"] = payload.get("incomplete_results")
            message = payload.get("message")
            if isinstance(message, str) and message.isascii():
                entry["message"] = message
            if payload.get("status") != 429 and completed.returncode == 0:
                break
            time.sleep(1)
        search["queries"].append(entry)

    receipt = {
        "record_class": "live_fetch_receipt",
        "evidence_class": "LIVE",
        "fetched_at": meta["fetched_at"],
        "user_agent": meta["user_agent"],
        "bodies_committed": False,
        "private_repositories_not_opened": [
            "epistemedeus/ein-llc-app",
            "epistemedeus/ein-llc-lean",
            "epistemedeus/neomorphic-io",
        ],
        "public_code_search": search,
        "fetches": fetches,
        "follow_up_fetches": extras,
        "unresolved_signature_agent_probe": probe,
        "file_on_main": {
            "evidence_class": "FILE_ON_MAIN",
            "repository": "epistemedeus/x402-data-gateway-skills",
            "commit": "1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a",
            "commit_subject": "Merge pull request #83 from epistemedeus/codex/connector-install-parity-20261204",
            "paths": [
                "conformance-index/run_index.py",
                "consumers/blockchainiq-vercel/payment-contract.mjs",
                "consumers/blockchainiq-vercel/README.md",
            ],
        },
    }
    encoded = json.dumps(receipt, indent=2)
    if not encoded.isascii():
        raise SystemExit("Live receipt is not ASCII.")
    for banned in ("apps.googleusercontent.com", "sk_live", "sk_test", "receipts/payment"):
        if banned in encoded:
            raise SystemExit(f"Live receipt contains {banned}.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(encoded + "\n", encoding="ascii")
    print(OUT)


if __name__ == "__main__":
    main()
