#!/usr/bin/env python3
"""Validate and correlate synthetic agentic-attribution fixtures.

The JSON files under fixtures/ are generated from the documents in this
file. They are fixtures. demand_units is 0. revenue_units is 0. No hop
carries a settlement value. Correlation is string matching over those
fixtures. It does not observe demand, revenue, or a settlement event.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schema" / "agentic-attribution-journey.schema.json"
VALID_DIR = ROOT / "fixtures" / "valid"
INVALID_DIR = ROOT / "fixtures" / "invalid"
RECEIPT_PATH = ROOT / "receipts" / "ci-receipt.json"

PLAY_CODES = {
    "OK": 0,
    "SERVICE_UNAVAILABLE": 1,
    "FEATURE_NOT_SUPPORTED": 2,
    "DEVELOPER_ERROR": 3,
    "SERVICE_DISCONNECTED": -1,
}
SEARCH_DIMENSIONS = {"page", "country", "device", "date"}
SURFACES = ["AI Overviews", "AI Mode"]
METRICS = ["clicks", "impressions", "ctr"]
X402_FIELDS = [
    "success",
    "errorReason",
    "errorMessage",
    "payer",
    "transaction",
    "network",
    "amount",
    "extensions",
]
STRIPE_CHARGE_FIELDS = [
    "id",
    "object",
    "amount",
    "amount_captured",
    "amount_refunded",
    "currency",
    "captured",
    "paid",
    "status",
    "payment_intent",
    "receipt_email",
    "receipt_number",
    "receipt_url",
    "balance_transaction",
    "created",
]
STRIPE_PAYMENT_INTENT_FIELDS = [
    "id",
    "object",
    "amount",
    "currency",
    "status",
    "latest_charge",
]
CHARGE_STATUS = ["succeeded", "pending", "failed"]
PAYMENT_INTENT_STATUS = [
    "requires_payment_method",
    "requires_confirmation",
    "requires_action",
    "processing",
    "requires_capture",
    "canceled",
    "succeeded",
]
LIBRARY = "com.android.installreferrer:installreferrer:2.2"
WELL_KNOWN = "/.well-known/http-message-signatures-directory"
DRAFT_NAME = "draft-ietf-webbotauth-httpsig-protocol-01"
MODERN_REVISIONS = {"2026-07-28", "draft"}

JOURNEY_KEYS = {
    "schema_version",
    "record_class",
    "demand_units",
    "revenue_units",
    "settlement_event_observed",
    "journey_id",
    "note",
    "hops",
}
JOURNEY_RE = re.compile(r"^fixture-[a-z0-9-]{1,64}$")
HOP_RE = re.compile(r"^hop-[a-z0-9-]{1,40}$")
URL_RE = re.compile(r"^https://fixture\.example/[a-z0-9./-]{1,120}$")
REFERRER_RE = re.compile(
    r"^utm_source=fixture&utm_medium=fixture&fixture_click_id=(fixture-click-[a-z0-9-]{1,32})$"
)
CLICK_RE = re.compile(r"^fixture-click-[a-z0-9-]{1,32}$")
SESSION_RE = re.compile(r"^fixture-session-[a-z0-9-]{1,32}$")
HANDLE_RE = re.compile(r"^fixture-handle-[a-z0-9-]{1,32}$")


def ascii_text(value):
    return isinstance(value, str) and value.isascii() and value != ""


def fixture_url(value):
    return isinstance(value, str) and URL_RE.fullmatch(value) is not None and ".." not in value and "//" not in value[8:]


def journey(journey_id, hops, note):
    return {
        "schema_version": 1,
        "record_class": "fixture",
        "demand_units": 0,
        "revenue_units": 0,
        "settlement_event_observed": False,
        "journey_id": journey_id,
        "note": note,
        "hops": hops,
    }


def gsc(hop_id, sequence, search_type, dimensions, page, dimension_list_source, surfaces):
    return {
        "hop_id": hop_id,
        "kind": "gsc_generative_ai",
        "sequence": sequence,
        "synthetic": True,
        "scope": "generativeAi",
        "type": search_type,
        "dimensions": dimensions,
        "dimension_list_source": dimension_list_source,
        "metrics": list(METRICS),
        "position_included": False,
        "query_dimension_included": False,
        "split_control_found": False,
        "counts": None,
        "counts_are_measurements": False,
        "page": page,
        "surfaces_named": surfaces,
    }


def play(hop_id, sequence, response_name, click_id=None, click_ts=None, install_ts=None, instant=None):
    ok = response_name == "OK"
    return {
        "hop_id": hop_id,
        "kind": "play_install_referrer",
        "sequence": sequence,
        "synthetic": True,
        "library": LIBRARY,
        "retention_days_on_library_page": 90,
        "response_name": response_name,
        "response_value": PLAY_CODES[response_name],
        "server_timestamp_method_on_referrer_details_page": False,
        "install_version_method_on_referrer_details_page": False,
        "install_referrer": (
            f"utm_source=fixture&utm_medium=fixture&fixture_click_id={click_id}" if ok else None
        ),
        "referrer_click_timestamp_seconds": click_ts if ok else None,
        "install_begin_timestamp_seconds": install_ts if ok else None,
        "google_play_instant_param": instant if ok else None,
    }


def bot(hop_id, sequence, form, member_url):
    return {
        "hop_id": hop_id,
        "kind": "web_bot_auth",
        "sequence": sequence,
        "synthetic": True,
        "draft_name": DRAFT_NAME,
        "header_name": "Signature-Agent",
        "form": form,
        "member_url": member_url,
        "tag": "web-bot-auth",
        "keyid_present": False,
        "signature_bytes_included": False,
        "verification_status": "not_performed",
        "identity_attached": False,
        "well_known_path_documented": WELL_KNOWN,
    }


def mcp(hop_id, sequence, revision, session_header, explicit_handle, landing_page, click_id):
    spelling = "MCP-Session-Id" if revision == "2025-11-25" else "Mcp-Session-Id"
    used = bool(session_header) if revision == "2025-11-25" else False
    return {
        "hop_id": hop_id,
        "kind": "mcp_correlation",
        "sequence": sequence,
        "synthetic": True,
        "protocol_revision": revision,
        "header_spelling": spelling,
        "session_header": session_header,
        "session_header_used_for_join": used,
        "explicit_handle": explicit_handle,
        "landing_page": landing_page,
        "click_id": click_id,
    }


def settlement(hop_id, sequence, rail, field_set):
    fields = {
        "settle_response": X402_FIELDS,
        "charge": STRIPE_CHARGE_FIELDS,
        "payment_intent": STRIPE_PAYMENT_INTENT_FIELDS,
        "empty": [],
    }[field_set]
    return {
        "hop_id": hop_id,
        "kind": "settlement_shape",
        "sequence": sequence,
        "synthetic": True,
        "rail": rail,
        "field_set": field_set,
        "event_observed": False,
        "values_included": False,
        "http_header": "PAYMENT-RESPONSE" if rail == "x402" else None,
        "public_fields": list(fields),
    }


def valid_documents():
    guide = "https://fixture.example/guide"
    other = "https://fixture.example/other"
    return [
        journey(
            "fixture-five-hop-open",
            [
                gsc("hop-gsc-guide", 1, "web", ["page"], guide, "search_help_page", list(SURFACES)),
                play("hop-play-ok", 2, "OK", "fixture-click-1", 100, 200, False),
                bot("hop-bot-dictionary", 3, "dictionary", "https://fixture.example/.well-known/http-message-signatures-directory"),
                mcp("hop-mcp-handle", 4, "2026-07-28", "fixture-session-ignored", "fixture-handle-guide", guide, "fixture-click-1"),
                settlement("hop-x402-shape", 5, "x402", "settle_response"),
            ],
            "Synthetic fixture. Page strings and click id strings match. Signature-Agent is unverified. Settlement values are absent.",
        ),
        journey(
            "fixture-page-mismatch",
            [
                gsc("hop-gsc-guide-b", 1, "web", ["page"], guide, "search_help_page", list(SURFACES)),
                mcp("hop-mcp-other", 2, "2026-07-28", None, "fixture-handle-other", other, None),
            ],
            "Synthetic fixture. The GSC page string and the MCP landing page string differ.",
        ),
        journey(
            "fixture-mcp-modern-session-only",
            [mcp("hop-mcp-modern-session", 1, "2026-07-28", "fixture-session-modern", None, None, None)],
            "Synthetic fixture. Revision 2026-07-28 ignores a session header. This hop has no explicit handle.",
        ),
        journey(
            "fixture-mcp-legacy-session",
            [mcp("hop-mcp-legacy", 1, "2025-11-25", "fixture-session-legacy", None, None, None)],
            "Synthetic fixture. Revision 2025-11-25 correlates on the session header spelled MCP-Session-Id in that revision.",
        ),
        journey(
            "fixture-mcp-draft-session-only",
            [mcp("hop-mcp-draft", 1, "draft", "fixture-session-draft", None, None, None)],
            "Synthetic fixture. The draft transport text says a server ignores Mcp-Session-Id. This hop has no explicit handle.",
        ),
        journey(
            "fixture-signature-bare-string",
            [bot("hop-bot-bare", 1, "bare_string", "https://fixture.example/jwks.json")],
            "Synthetic fixture. Bare-string Signature-Agent is the legacy wire form. Verification was not performed.",
        ),
        journey(
            "fixture-gsc-country-device",
            [gsc("hop-gsc-country", 1, "web", ["country", "device"], None, "search_help_page", list(SURFACES))],
            "Synthetic fixture. Search generative AI dimensions are country and device. Counts are null.",
        ),
        journey(
            "fixture-gsc-discover",
            [gsc("hop-gsc-discover", 1, "discover", [], None, "not_fetched", [])],
            "Synthetic fixture. Discover generative AI dimension names were not fetched. The dimension list is empty.",
        ),
        journey(
            "fixture-gsc-web-multimodal",
            [gsc("hop-gsc-lens", 1, "webMultimodal", ["device"], None, "search_help_page", list(SURFACES))],
            "Synthetic fixture. Web multimodal uses the device dimension from the Search help page. Counts are null.",
        ),
        journey(
            "fixture-play-service-unavailable",
            [play("hop-play-unavailable", 1, "SERVICE_UNAVAILABLE")],
            "Synthetic fixture. SERVICE_UNAVAILABLE has response value 1 and no referrer fields.",
        ),
        journey(
            "fixture-play-service-disconnected",
            [play("hop-play-disconnected", 1, "SERVICE_DISCONNECTED")],
            "Synthetic fixture. SERVICE_DISCONNECTED has response value -1 and no referrer fields.",
        ),
        journey(
            "fixture-settlement-shapes",
            [
                settlement("hop-shape-x402", 1, "x402", "settle_response"),
                settlement("hop-shape-charge", 2, "stripe", "charge"),
                settlement("hop-shape-intent", 3, "stripe", "payment_intent"),
                settlement("hop-shape-none", 4, "none", "empty"),
            ],
            "Synthetic fixture. Field names only. No settlement values are present.",
        ),
    ]


def invalid_documents():
    """Fixtures that must fail validation. They are still labeled as files under fixtures/invalid."""

    def gsc_base():
        return journey(
            "fixture-invalid-gsc",
            [gsc("hop-invalid-gsc", 1, "web", ["page"], "https://fixture.example/guide", "search_help_page", list(SURFACES))],
            "Synthetic fixture used to show a rejected shape.",
        )

    demand = gsc_base()
    demand["demand_units"] = 1
    revenue = gsc_base()
    revenue["revenue_units"] = 1
    record = gsc_base()
    record["record_class"] = "demand"
    observed = gsc_base()
    observed["settlement_event_observed"] = True
    counts = gsc_base()
    counts["hops"][0]["counts"] = {"clicks": 1}
    query_dim = gsc_base()
    query_dim["hops"][0]["query_dimension_included"] = True
    position = gsc_base()
    position["hops"][0]["position_included"] = True
    http_agent = journey(
        "fixture-invalid-http-agent",
        [bot("hop-invalid-bot", 1, "dictionary", "http://fixture.example/jwks.json")],
        "Synthetic fixture used to show a rejected Signature-Agent URL.",
    )
    modern = journey(
        "fixture-invalid-modern-session",
        [mcp("hop-invalid-modern", 1, "2026-07-28", "fixture-session-modern", "fixture-handle-guide", None, None)],
        "Synthetic fixture used to show a rejected session join.",
    )
    modern["hops"][0]["session_header_used_for_join"] = True
    event = journey(
        "fixture-invalid-settlement-event",
        [settlement("hop-invalid-settle", 1, "x402", "settle_response")],
        "Synthetic fixture used to show a rejected settlement flag.",
    )
    event["hops"][0]["event_observed"] = True
    values = journey(
        "fixture-invalid-settlement-values",
        [settlement("hop-invalid-values", 1, "stripe", "charge")],
        "Synthetic fixture used to show rejected settlement values.",
    )
    values["hops"][0]["values_included"] = True
    return [
        ("demand-units.json", demand, "demand_units"),
        ("revenue-units.json", revenue, "revenue_units"),
        ("record-class.json", record, "record_class"),
        ("settlement-flag.json", observed, "settlement_event_observed"),
        ("gsc-counts.json", counts, "counts"),
        ("gsc-query-dimension.json", query_dim, "query_dimension_included"),
        ("gsc-position.json", position, "position_included"),
        ("http-signature-agent.json", http_agent, "member_url"),
        ("modern-session-join.json", modern, "session_header_used_for_join"),
        ("settlement-event.json", event, "event_observed"),
        ("settlement-values.json", values, "values_included"),
    ]


def validate_hop(hop):
    errors = []
    if not isinstance(hop, dict):
        return ["hop_type"]
    kind = hop.get("kind")
    if hop.get("synthetic") is not True:
        errors.append("synthetic")
    if not (isinstance(hop.get("hop_id"), str) and HOP_RE.fullmatch(hop["hop_id"])):
        errors.append("hop_id")
    if not isinstance(hop.get("sequence"), int) or hop["sequence"] < 0:
        errors.append("sequence")
    if kind == "gsc_generative_ai":
        errors.extend(validate_gsc(hop))
    elif kind == "play_install_referrer":
        errors.extend(validate_play(hop))
    elif kind == "web_bot_auth":
        errors.extend(validate_bot(hop))
    elif kind == "mcp_correlation":
        errors.extend(validate_mcp(hop))
    elif kind == "settlement_shape":
        errors.extend(validate_settlement(hop))
    else:
        errors.append("kind")
    return errors


def expect_keys(hop, allowed, errors):
    extra = set(hop) - allowed
    missing = allowed - set(hop)
    if extra:
        errors.append("hop_extra_keys")
    if missing:
        errors.append("hop_missing_keys")


def validate_gsc(hop):
    errors = []
    allowed = {
        "hop_id", "kind", "sequence", "synthetic", "scope", "type", "dimensions",
        "dimension_list_source", "metrics", "position_included", "query_dimension_included",
        "split_control_found", "counts", "counts_are_measurements", "page", "surfaces_named",
    }
    expect_keys(hop, allowed, errors)
    if hop.get("scope") != "generativeAi":
        errors.append("scope")
    if hop.get("type") not in {"web", "webMultimodal", "discover"}:
        errors.append("type")
    if hop.get("metrics") != METRICS:
        errors.append("metrics")
    if hop.get("position_included") is not False:
        errors.append("position_included")
    if hop.get("query_dimension_included") is not False:
        errors.append("query_dimension_included")
    if hop.get("split_control_found") is not False:
        errors.append("split_control_found")
    if hop.get("counts") is not None:
        errors.append("counts")
    if hop.get("counts_are_measurements") is not False:
        errors.append("counts_are_measurements")
    dimensions = hop.get("dimensions")
    surfaces = hop.get("surfaces_named")
    if not isinstance(dimensions, list) or len(dimensions) != len(set(dimensions)):
        errors.append("dimensions")
        dimensions = []
    if hop.get("type") == "discover":
        if dimensions != []:
            errors.append("dimensions")
        if hop.get("page") is not None:
            errors.append("page")
        if surfaces != []:
            errors.append("surfaces_named")
        if hop.get("dimension_list_source") != "not_fetched":
            errors.append("dimension_list_source")
    elif hop.get("type") in {"web", "webMultimodal"}:
        if hop.get("dimension_list_source") != "search_help_page":
            errors.append("dimension_list_source")
        if surfaces != SURFACES:
            errors.append("surfaces_named")
        if any(item not in SEARCH_DIMENSIONS for item in dimensions):
            errors.append("dimensions")
        page = hop.get("page")
        if "page" in dimensions:
            if not fixture_url(page):
                errors.append("page")
        elif page is not None:
            errors.append("page")
    return errors


def validate_play(hop):
    errors = []
    allowed = {
        "hop_id", "kind", "sequence", "synthetic", "library", "retention_days_on_library_page",
        "response_name", "response_value", "server_timestamp_method_on_referrer_details_page",
        "install_version_method_on_referrer_details_page", "install_referrer",
        "referrer_click_timestamp_seconds", "install_begin_timestamp_seconds",
        "google_play_instant_param",
    }
    expect_keys(hop, allowed, errors)
    name = hop.get("response_name")
    if name not in PLAY_CODES or hop.get("response_value") != PLAY_CODES.get(name):
        errors.append("response_value")
    if hop.get("library") != LIBRARY:
        errors.append("library")
    if hop.get("retention_days_on_library_page") != 90:
        errors.append("retention_days_on_library_page")
    if hop.get("server_timestamp_method_on_referrer_details_page") is not False:
        errors.append("server_timestamp_method_on_referrer_details_page")
    if hop.get("install_version_method_on_referrer_details_page") is not False:
        errors.append("install_version_method_on_referrer_details_page")
    if name == "OK":
        match = REFERRER_RE.fullmatch(hop.get("install_referrer") or "")
        click_ts = hop.get("referrer_click_timestamp_seconds")
        install_ts = hop.get("install_begin_timestamp_seconds")
        if match is None:
            errors.append("install_referrer")
        if not isinstance(click_ts, int) or click_ts < 0:
            errors.append("referrer_click_timestamp_seconds")
        if not isinstance(install_ts, int) or not isinstance(click_ts, int) or install_ts < click_ts:
            errors.append("install_begin_timestamp_seconds")
        if not isinstance(hop.get("google_play_instant_param"), bool):
            errors.append("google_play_instant_param")
    else:
        for key in (
            "install_referrer",
            "referrer_click_timestamp_seconds",
            "install_begin_timestamp_seconds",
            "google_play_instant_param",
        ):
            if hop.get(key) is not None:
                errors.append(key)
    return errors


def validate_bot(hop):
    errors = []
    allowed = {
        "hop_id", "kind", "sequence", "synthetic", "draft_name", "header_name", "form",
        "member_url", "tag", "keyid_present", "signature_bytes_included",
        "verification_status", "identity_attached", "well_known_path_documented",
    }
    expect_keys(hop, allowed, errors)
    if hop.get("draft_name") != DRAFT_NAME:
        errors.append("draft_name")
    if hop.get("header_name") != "Signature-Agent":
        errors.append("header_name")
    if hop.get("form") not in {"dictionary", "bare_string"}:
        errors.append("form")
    if not fixture_url(hop.get("member_url")):
        errors.append("member_url")
    if hop.get("tag") != "web-bot-auth":
        errors.append("tag")
    if hop.get("keyid_present") is not False:
        errors.append("keyid_present")
    if hop.get("signature_bytes_included") is not False:
        errors.append("signature_bytes_included")
    if hop.get("verification_status") != "not_performed":
        errors.append("verification_status")
    if hop.get("identity_attached") is not False:
        errors.append("identity_attached")
    if hop.get("well_known_path_documented") != WELL_KNOWN:
        errors.append("well_known_path_documented")
    return errors


def validate_mcp(hop):
    errors = []
    allowed = {
        "hop_id", "kind", "sequence", "synthetic", "protocol_revision", "header_spelling",
        "session_header", "session_header_used_for_join", "explicit_handle",
        "landing_page", "click_id",
    }
    expect_keys(hop, allowed, errors)
    revision = hop.get("protocol_revision")
    if revision not in {"2025-11-25", "2026-07-28", "draft"}:
        errors.append("protocol_revision")
    expected_spelling = "MCP-Session-Id" if revision == "2025-11-25" else "Mcp-Session-Id"
    if hop.get("header_spelling") != expected_spelling:
        errors.append("header_spelling")
    session_header = hop.get("session_header")
    if session_header is not None and (not isinstance(session_header, str) or SESSION_RE.fullmatch(session_header) is None):
        errors.append("session_header")
    handle = hop.get("explicit_handle")
    if handle is not None and (not isinstance(handle, str) or HANDLE_RE.fullmatch(handle) is None):
        errors.append("explicit_handle")
    landing = hop.get("landing_page")
    if landing is not None and not fixture_url(landing):
        errors.append("landing_page")
    click_id = hop.get("click_id")
    if click_id is not None and (not isinstance(click_id, str) or CLICK_RE.fullmatch(click_id) is None):
        errors.append("click_id")
    used = hop.get("session_header_used_for_join")
    if revision in MODERN_REVISIONS:
        if used is not False:
            errors.append("session_header_used_for_join")
    elif revision == "2025-11-25":
        if used is not bool(session_header):
            errors.append("session_header_used_for_join")
    return errors


def validate_settlement(hop):
    errors = []
    allowed = {
        "hop_id", "kind", "sequence", "synthetic", "rail", "field_set", "event_observed",
        "values_included", "http_header", "public_fields",
    }
    expect_keys(hop, allowed, errors)
    pairs = {
        ("x402", "settle_response"): X402_FIELDS,
        ("stripe", "charge"): STRIPE_CHARGE_FIELDS,
        ("stripe", "payment_intent"): STRIPE_PAYMENT_INTENT_FIELDS,
        ("none", "empty"): [],
    }
    key = (hop.get("rail"), hop.get("field_set"))
    if key not in pairs:
        errors.append("field_set")
        expected = None
    else:
        expected = pairs[key]
    if hop.get("public_fields") != expected:
        errors.append("public_fields")
    if hop.get("event_observed") is not False:
        errors.append("event_observed")
    if hop.get("values_included") is not False:
        errors.append("values_included")
    header = "PAYMENT-RESPONSE" if hop.get("rail") == "x402" else None
    if hop.get("http_header") != header:
        errors.append("http_header")
    return errors


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["journey_type"]
    if set(doc) - JOURNEY_KEYS:
        errors.append("journey_extra_keys")
    if set(JOURNEY_KEYS) - set(doc):
        errors.append("journey_missing_keys")
    if doc.get("schema_version") != 1:
        errors.append("schema_version")
    if doc.get("record_class") != "fixture":
        errors.append("record_class")
    if doc.get("demand_units") != 0:
        errors.append("demand_units")
    if doc.get("revenue_units") != 0:
        errors.append("revenue_units")
    if doc.get("settlement_event_observed") is not False:
        errors.append("settlement_event_observed")
    if not (isinstance(doc.get("journey_id"), str) and JOURNEY_RE.fullmatch(doc["journey_id"])):
        errors.append("journey_id")
    note = doc.get("note")
    if not ascii_text(note) or len(note) > 400:
        errors.append("note")
    hops = doc.get("hops")
    if not isinstance(hops, list) or not 1 <= len(hops) <= 8:
        errors.append("hops")
        return errors
    sequences = []
    for hop in hops:
        errors.extend(validate_hop(hop))
        if isinstance(hop, dict) and isinstance(hop.get("sequence"), int):
            sequences.append(hop["sequence"])
    if len(sequences) != len(set(sequences)):
        errors.append("sequence_unique")
    return errors


def correlate(doc):
    errors = validate(doc)
    if errors:
        raise ValueError(errors)
    hops = sorted(doc["hops"], key=lambda hop: (hop["sequence"], hop["hop_id"]))
    touches = []
    gsc_pages = []
    mcp_pages = []
    play_clicks = []
    mcp_clicks = []
    claims = 0
    bare = 0
    ignored_sessions = 0
    identity = 0
    settlement_events = 0
    gsc_present = False
    for hop in hops:
        kind = hop["kind"]
        if kind == "gsc_generative_ai":
            gsc_present = True
            if hop["page"]:
                gsc_pages.append(hop["page"])
        elif kind == "play_install_referrer" and hop["response_name"] == "OK":
            click_id = REFERRER_RE.fullmatch(hop["install_referrer"]).group(1)
            play_clicks.append(click_id)
            touches.append({
                "hop_id": hop["hop_id"],
                "key_kind": "play_click",
                "key": click_id,
                "sequence": hop["sequence"],
            })
        elif kind == "web_bot_auth":
            claims += 1
            if hop["form"] == "bare_string":
                bare += 1
            if hop["identity_attached"]:
                identity += 1
        elif kind == "settlement_shape" and hop["event_observed"]:
            settlement_events += 1
        elif kind == "mcp_correlation":
            if hop["landing_page"]:
                mcp_pages.append(hop["landing_page"])
            if hop["click_id"]:
                mcp_clicks.append(hop["click_id"])
            if hop["protocol_revision"] == "2025-11-25" and hop["session_header"]:
                touches.append({
                    "hop_id": hop["hop_id"],
                    "key_kind": "mcp_legacy_session",
                    "key": hop["session_header"],
                    "sequence": hop["sequence"],
                })
            elif hop["protocol_revision"] in MODERN_REVISIONS and hop["explicit_handle"]:
                touches.append({
                    "hop_id": hop["hop_id"],
                    "key_kind": "mcp_explicit_handle",
                    "key": hop["explicit_handle"],
                    "sequence": hop["sequence"],
                })
            if hop["protocol_revision"] in MODERN_REVISIONS and hop["session_header"]:
                ignored_sessions += 1
    page_applicable = bool(gsc_pages) and bool(mcp_pages)
    page_match = bool(set(gsc_pages) & set(mcp_pages)) if page_applicable else None
    click_applicable = bool(play_clicks) and bool(mcp_clicks)
    click_match = bool(set(play_clicks) & set(mcp_clicks)) if click_applicable else None
    count = len(touches)
    return {
        "journey_id": doc["journey_id"],
        "touch_count": count,
        "earliest_touch": touches[0]["hop_id"] if touches else None,
        "latest_touch": touches[-1]["hop_id"] if touches else None,
        "equal_weight": [
            {"hop_id": touch["hop_id"], "numerator": 1, "denominator": count}
            for touch in touches
        ],
        "page_string_match": page_match,
        "gsc_page_is_aggregate": gsc_present,
        "click_id_string_match": click_match,
        "signature_agent_claims": claims,
        "signature_agent_bare_string": bare,
        "identity_attached": identity,
        "settlement_events": settlement_events,
        "session_headers_ignored": ignored_sessions,
        "demand_units": doc["demand_units"],
        "revenue_units": doc["revenue_units"],
        "closed_attribution": bool(identity and settlement_events and count and doc["revenue_units"]),
    }


def schema_document():
    string = {"type": "string"}
    nullable_string = {"type": ["string", "null"]}
    gsc = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "hop_id", "kind", "sequence", "synthetic", "scope", "type", "dimensions",
            "dimension_list_source", "metrics", "position_included", "query_dimension_included",
            "split_control_found", "counts", "counts_are_measurements", "page", "surfaces_named",
        ],
        "properties": {
            "hop_id": {"type": "string", "pattern": HOP_RE.pattern},
            "kind": {"const": "gsc_generative_ai"},
            "sequence": {"type": "integer", "minimum": 0},
            "synthetic": {"const": True},
            "scope": {"const": "generativeAi"},
            "type": {"enum": ["web", "webMultimodal", "discover"]},
            "dimensions": {
                "type": "array",
                "uniqueItems": True,
                "items": {"enum": ["page", "country", "device", "date"]},
            },
            "dimension_list_source": {"enum": ["search_help_page", "not_fetched"]},
            "metrics": {"const": METRICS},
            "position_included": {"const": False},
            "query_dimension_included": {"const": False},
            "split_control_found": {"const": False},
            "counts": {"type": "null"},
            "counts_are_measurements": {"const": False},
            "page": {"type": ["string", "null"], "pattern": URL_RE.pattern},
            "surfaces_named": {"type": "array", "items": {"type": "string"}},
        },
        "allOf": [
            {
                "if": {"properties": {"type": {"const": "discover"}}, "required": ["type"]},
                "then": {
                    "properties": {
                        "dimensions": {"maxItems": 0},
                        "page": {"type": "null"},
                        "surfaces_named": {"maxItems": 0},
                        "dimension_list_source": {"const": "not_fetched"},
                    }
                },
            },
            {
                "if": {"properties": {"type": {"enum": ["web", "webMultimodal"]}}, "required": ["type"]},
                "then": {
                    "properties": {
                        "dimension_list_source": {"const": "search_help_page"},
                        "surfaces_named": {"const": SURFACES},
                    }
                },
            },
            {
                "if": {
                    "properties": {"dimensions": {"contains": {"const": "page"}}},
                    "required": ["dimensions"],
                },
                "then": {"properties": {"page": {"type": "string", "pattern": URL_RE.pattern}}},
            },
            {
                "if": {
                    "not": {
                        "properties": {"dimensions": {"contains": {"const": "page"}}},
                        "required": ["dimensions"],
                    }
                },
                "then": {"properties": {"page": {"type": "null"}}},
            },
        ],
    }
    play_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "hop_id", "kind", "sequence", "synthetic", "library", "retention_days_on_library_page",
            "response_name", "response_value", "server_timestamp_method_on_referrer_details_page",
            "install_version_method_on_referrer_details_page", "install_referrer",
            "referrer_click_timestamp_seconds", "install_begin_timestamp_seconds",
            "google_play_instant_param",
        ],
        "properties": {
            "hop_id": {"type": "string", "pattern": HOP_RE.pattern},
            "kind": {"const": "play_install_referrer"},
            "sequence": {"type": "integer", "minimum": 0},
            "synthetic": {"const": True},
            "library": {"const": LIBRARY},
            "retention_days_on_library_page": {"const": 90},
            "response_name": {"enum": list(PLAY_CODES)},
            "response_value": {"type": "integer"},
            "server_timestamp_method_on_referrer_details_page": {"const": False},
            "install_version_method_on_referrer_details_page": {"const": False},
            "install_referrer": nullable_string,
            "referrer_click_timestamp_seconds": {"type": ["integer", "null"], "minimum": 0},
            "install_begin_timestamp_seconds": {"type": ["integer", "null"], "minimum": 0},
            "google_play_instant_param": {"type": ["boolean", "null"]},
        },
        "allOf": [
            {
                "if": {"properties": {"response_name": {"const": "OK"}}, "required": ["response_name"]},
                "then": {
                    "properties": {
                        "response_value": {"const": 0},
                        "install_referrer": {"type": "string", "pattern": REFERRER_RE.pattern},
                        "google_play_instant_param": {"type": "boolean"},
                        "referrer_click_timestamp_seconds": {"type": "integer"},
                        "install_begin_timestamp_seconds": {"type": "integer"},
                    },
                    "required": [
                        "install_referrer",
                        "referrer_click_timestamp_seconds",
                        "install_begin_timestamp_seconds",
                        "google_play_instant_param",
                    ],
                },
            },
            {
                "if": {"properties": {"response_name": {"const": "SERVICE_UNAVAILABLE"}}, "required": ["response_name"]},
                "then": {"properties": {"response_value": {"const": 1}}},
            },
            {
                "if": {"properties": {"response_name": {"const": "FEATURE_NOT_SUPPORTED"}}, "required": ["response_name"]},
                "then": {"properties": {"response_value": {"const": 2}}},
            },
            {
                "if": {"properties": {"response_name": {"const": "DEVELOPER_ERROR"}}, "required": ["response_name"]},
                "then": {"properties": {"response_value": {"const": 3}}},
            },
            {
                "if": {"properties": {"response_name": {"const": "SERVICE_DISCONNECTED"}}, "required": ["response_name"]},
                "then": {"properties": {"response_value": {"const": -1}}},
            },
            {
                "if": {
                    "not": {
                        "properties": {"response_name": {"const": "OK"}},
                        "required": ["response_name"],
                    }
                },
                "then": {
                    "properties": {
                        "install_referrer": {"type": "null"},
                        "referrer_click_timestamp_seconds": {"type": "null"},
                        "install_begin_timestamp_seconds": {"type": "null"},
                        "google_play_instant_param": {"type": "null"},
                    }
                },
            },
        ],
    }
    bot_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "hop_id", "kind", "sequence", "synthetic", "draft_name", "header_name", "form",
            "member_url", "tag", "keyid_present", "signature_bytes_included",
            "verification_status", "identity_attached", "well_known_path_documented",
        ],
        "properties": {
            "hop_id": {"type": "string", "pattern": HOP_RE.pattern},
            "kind": {"const": "web_bot_auth"},
            "sequence": {"type": "integer", "minimum": 0},
            "synthetic": {"const": True},
            "draft_name": {"const": DRAFT_NAME},
            "header_name": {"const": "Signature-Agent"},
            "form": {"enum": ["dictionary", "bare_string"]},
            "member_url": {"type": "string", "pattern": URL_RE.pattern},
            "tag": {"const": "web-bot-auth"},
            "keyid_present": {"const": False},
            "signature_bytes_included": {"const": False},
            "verification_status": {"const": "not_performed"},
            "identity_attached": {"const": False},
            "well_known_path_documented": {"const": WELL_KNOWN},
        },
    }
    mcp_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "hop_id", "kind", "sequence", "synthetic", "protocol_revision", "header_spelling",
            "session_header", "session_header_used_for_join", "explicit_handle",
            "landing_page", "click_id",
        ],
        "properties": {
            "hop_id": {"type": "string", "pattern": HOP_RE.pattern},
            "kind": {"const": "mcp_correlation"},
            "sequence": {"type": "integer", "minimum": 0},
            "synthetic": {"const": True},
            "protocol_revision": {"enum": ["2025-11-25", "2026-07-28", "draft"]},
            "header_spelling": {"enum": ["MCP-Session-Id", "Mcp-Session-Id"]},
            "session_header": nullable_string,
            "session_header_used_for_join": {"type": "boolean"},
            "explicit_handle": nullable_string,
            "landing_page": {"type": ["string", "null"], "pattern": URL_RE.pattern},
            "click_id": nullable_string,
        },
        "allOf": [
            {
                "if": {"properties": {"protocol_revision": {"const": "2025-11-25"}}, "required": ["protocol_revision"]},
                "then": {"properties": {"header_spelling": {"const": "MCP-Session-Id"}}},
            },
            {
                "if": {"properties": {"protocol_revision": {"enum": ["2026-07-28", "draft"]}}, "required": ["protocol_revision"]},
                "then": {
                    "properties": {
                        "header_spelling": {"const": "Mcp-Session-Id"},
                        "session_header_used_for_join": {"const": False},
                    }
                },
            },
        ],
    }
    settlement_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "hop_id", "kind", "sequence", "synthetic", "rail", "field_set", "event_observed",
            "values_included", "http_header", "public_fields",
        ],
        "properties": {
            "hop_id": {"type": "string", "pattern": HOP_RE.pattern},
            "kind": {"const": "settlement_shape"},
            "sequence": {"type": "integer", "minimum": 0},
            "synthetic": {"const": True},
            "rail": {"enum": ["x402", "stripe", "none"]},
            "field_set": {"enum": ["settle_response", "charge", "payment_intent", "empty"]},
            "event_observed": {"const": False},
            "values_included": {"const": False},
            "http_header": {"type": ["string", "null"]},
            "public_fields": {"type": "array", "items": string},
        },
        "allOf": [
            {
                "if": {"properties": {"rail": {"const": "x402"}}, "required": ["rail"]},
                "then": {
                    "properties": {
                        "field_set": {"const": "settle_response"},
                        "http_header": {"const": "PAYMENT-RESPONSE"},
                        "public_fields": {"const": X402_FIELDS},
                    }
                },
            },
            {
                "if": {"properties": {"field_set": {"const": "charge"}}, "required": ["field_set"]},
                "then": {
                    "properties": {
                        "rail": {"const": "stripe"},
                        "http_header": {"type": "null"},
                        "public_fields": {"const": STRIPE_CHARGE_FIELDS},
                    }
                },
            },
            {
                "if": {"properties": {"field_set": {"const": "payment_intent"}}, "required": ["field_set"]},
                "then": {
                    "properties": {
                        "rail": {"const": "stripe"},
                        "http_header": {"type": "null"},
                        "public_fields": {"const": STRIPE_PAYMENT_INTENT_FIELDS},
                    }
                },
            },
            {
                "if": {"properties": {"rail": {"const": "none"}}, "required": ["rail"]},
                "then": {
                    "properties": {
                        "field_set": {"const": "empty"},
                        "http_header": {"type": "null"},
                        "public_fields": {"const": []},
                    }
                },
            },
        ],
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "urn:epistemedeus:x402-data-gateway-skills:agentic-attribution-journey:1",
        "title": "Agentic attribution journey fixture",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "schema_version",
            "record_class",
            "demand_units",
            "revenue_units",
            "settlement_event_observed",
            "journey_id",
            "note",
            "hops",
        ],
        "properties": {
            "schema_version": {"const": 1},
            "record_class": {"const": "fixture"},
            "demand_units": {"const": 0},
            "revenue_units": {"const": 0},
            "settlement_event_observed": {"const": False},
            "journey_id": {"type": "string", "pattern": JOURNEY_RE.pattern},
            "note": {"type": "string", "minLength": 1, "maxLength": 400},
            "hops": {
                "type": "array",
                "minItems": 1,
                "maxItems": 8,
                "items": {
                    "oneOf": [
                        {"$ref": "#/$defs/gsc_generative_ai"},
                        {"$ref": "#/$defs/play_install_referrer"},
                        {"$ref": "#/$defs/web_bot_auth"},
                        {"$ref": "#/$defs/mcp_correlation"},
                        {"$ref": "#/$defs/settlement_shape"},
                    ]
                },
            },
        },
        "$defs": {
            "gsc_generative_ai": gsc,
            "play_install_referrer": play_schema,
            "web_bot_auth": bot_schema,
            "mcp_correlation": mcp_schema,
            "settlement_shape": settlement_schema,
            "documented_enums": {
                "play_response_values": PLAY_CODES,
                "stripe_charge_status": CHARGE_STATUS,
                "stripe_payment_intent_status": PAYMENT_INTENT_STATUS,
            },
        },
    }


def write_json(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="ascii")


def write_fixtures():
    write_json(SCHEMA_PATH, schema_document())
    VALID_DIR.mkdir(parents=True, exist_ok=True)
    INVALID_DIR.mkdir(parents=True, exist_ok=True)
    for stale in list(VALID_DIR.glob("*.json")) + list(INVALID_DIR.glob("*.json")):
        stale.unlink()
    for doc in valid_documents():
        write_json(VALID_DIR / f"{doc['journey_id']}.json", doc)
    for name, doc, _code in invalid_documents():
        write_json(INVALID_DIR / name, doc)


def load_valid():
    docs = []
    for path in sorted(VALID_DIR.glob("*.json")):
        docs.append(json.loads(path.read_text(encoding="ascii")))
    return docs


def schema_pass(docs):
    try:
        import jsonschema
    except ImportError:
        return {"ran": False, "package": "jsonschema", "errors": None, "elapsed_ms": None}
    started = time.perf_counter()
    validator = jsonschema.Draft202012Validator(schema_document())
    error_count = 0
    for doc in docs:
        error_count += sum(1 for _ in validator.iter_errors(doc))
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "ran": True,
        "package": "jsonschema",
        "version": importlib.metadata.version("jsonschema"),
        "errors": error_count,
        "elapsed_ms": round(elapsed_ms, 3),
    }


def run_benchmark(docs, iterations):
    started = time.perf_counter()
    cases = None
    for _ in range(iterations):
        cases = [correlate(doc) for doc in docs]
    elapsed_ms = (time.perf_counter() - started) * 1000
    return cases, elapsed_ms


def build_receipt(iterations=1000):
    docs = sorted(load_valid(), key=lambda doc: doc["journey_id"])
    expected = sorted(valid_documents(), key=lambda doc: doc["journey_id"])
    if docs != expected:
        raise SystemExit("Valid fixture files differ from benchmark.valid_documents().")
    for doc in docs:
        errors = validate(doc)
        if errors:
            raise SystemExit(f"{doc['journey_id']} failed validation: {errors}")
    schema_result = schema_pass(docs)
    if schema_result["ran"] and schema_result["errors"] != 0:
        raise SystemExit(f"JSON Schema errors: {schema_result['errors']}")
    started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cases, elapsed_ms = run_benchmark(docs, iterations)
    finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    hop_count = sum(len(doc["hops"]) for doc in docs)
    receipt = {
        "record_class": "ci_receipt",
        "suite": "agentic-attribution-journey",
        "schema_version": 1,
        "base_commit": "1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a",
        "iterations": iterations,
        "fixture_count": len(docs),
        "hop_count": hop_count,
        "validation_errors": 0,
        "schema_validation": schema_result,
        "demand_units": sum(doc["demand_units"] for doc in docs),
        "revenue_units": sum(doc["revenue_units"] for doc in docs),
        "settlement_events": sum(case["settlement_events"] for case in cases),
        "identity_attached": sum(case["identity_attached"] for case in cases),
        "closed_attribution_journeys": sum(1 for case in cases if case["closed_attribution"]),
        "cases": cases,
        "elapsed_ms": round(elapsed_ms, 3),
        "per_iteration_ms": round(elapsed_ms / iterations, 6),
        "python": sys.version.split()[0],
        "started_at": started_at,
        "finished_at": finished_at,
    }
    if sum(case["demand_units"] for case in cases) != 0:
        raise SystemExit("Benchmark summed demand.")
    if sum(case["revenue_units"] for case in cases) != 0:
        raise SystemExit("Benchmark summed revenue.")
    if sum(case["settlement_events"] for case in cases) != 0:
        raise SystemExit("Benchmark counted a settlement event.")
    if any(case["closed_attribution"] for case in cases):
        raise SystemExit("Benchmark closed an attribution.")
    return receipt


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-fixtures", action="store_true")
    parser.add_argument("--write-receipt", action="store_true")
    parser.add_argument("--iterations", type=int, default=1000)
    args = parser.parse_args(argv)
    if args.write_fixtures:
        write_fixtures()
    if args.write_receipt:
        receipt = build_receipt(args.iterations)
        write_json(RECEIPT_PATH, receipt)
        print(json.dumps({
            "receipt": str(RECEIPT_PATH),
            "elapsed_ms": receipt["elapsed_ms"],
            "fixtures": receipt["fixture_count"],
            "settlement_events": receipt["settlement_events"],
            "demand_units": receipt["demand_units"],
            "revenue_units": receipt["revenue_units"],
        }, indent=2))
    if not args.write_fixtures and not args.write_receipt:
        parser.error("Pass --write-fixtures, --write-receipt, or both.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
