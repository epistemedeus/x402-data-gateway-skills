#!/usr/bin/env python3
"""Unpaid read-only lint for a machine-readable agent storefront.

Checks AUTH.md and auth.md, BILLING.md and billing.md, /llms.txt,
/.well-known/agent-card.json, and /.well-known/x402. Sends GET only.
Does not pay, does not send a payment header, and does not copy a
PAYMENT-REQUIRED value, a price, or a payee into the report.
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import math
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from urllib.parse import parse_qsl, urlsplit, urlunsplit, urljoin

CHECKER = "agent-storefront-lint"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"
MAX_BODY = 1_500_000
MAX_HOPS = 5

UNITS_URL = "https://neomorphic.io/commons/units.json"
LAB_URL = "https://neomorphic.io/lab/"
START_URL = "https://samedaydesk.com/start.md"
BUSINESS_URL = "https://ein.llc/skill.md"

SPEC_HTTP = "https://www.rfc-editor.org/rfc/rfc9110"
SPEC_X402 = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md"
SPEC_LLMS = "https://llmstxt.org/"
SPEC_A2A = "https://a2a-protocol.org/latest/specification/"
SPEC_WELL_KNOWN = "https://www.rfc-editor.org/rfc/rfc8615"
SPEC_X402_WK = "https://datatracker.ietf.org/doc/html/draft-hawkins-x402-dns-discovery-03"

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
FREE_HEADING_RE = re.compile(
    r"(?i)(\bfree\b|\bno auth\b|\bunpaid\b|\bno payment\b|\bno credentials\b|\$0\b)"
)
URL_RE = re.compile(r"https?://[^\s<>\]\)\"']+")
METHOD_RE = re.compile(r"\b(GET|HEAD|POST|PUT|PATCH|DELETE|OPTIONS|CONNECT|TRACE)\b", re.IGNORECASE)
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}
HTML_RE = re.compile(r"(?is)^\s*(?:<!doctype html|<html)\b")

PAIRS = (
    ("auth", "/auth.md", "/AUTH.md"),
    ("billing", "/billing.md", "/BILLING.md"),
)
REDIRECTS = {301, 302, 303, 307, 308}


class UsageError(Exception):
    pass


def address_blocked(hostname):
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        return f"DNS lookup failed: {exc}"
    ips = []
    for info in infos:
        raw = info[4][0].split("%", 1)[0]
        if raw.startswith("::ffff:"):
            raw = raw.removeprefix("::ffff:")
        try:
            ips.append(ipaddress.ip_address(raw))
        except ValueError:
            return f"Unreadable address {raw}."
    if not ips:
        return "DNS returned no addresses."
    if all(ip.is_loopback for ip in ips):
        return None
    if any(
        ip.is_private
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_loopback
        for ip in ips
    ):
        return "The host resolves to a loopback, private, link-local, or reserved address. This check does not send to that address."
    return None


def is_loopback(hostname):
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    saw = False
    for info in infos:
        raw = info[4][0].split("%", 1)[0].removeprefix("::ffff:")
        try:
            ip = ipaddress.ip_address(raw)
        except ValueError:
            return False
        saw = True
        if not ip.is_loopback:
            return False
    return saw


def parse_url(url):
    try:
        parsed = urlsplit(url)
        parsed.port
    except ValueError as exc:
        raise UsageError("The URL has an invalid host or port.") from exc
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("The URL needs an http or https host.")
    if parsed.username is not None or any(
        key.lower() in CREDENTIAL_QUERY_KEYS for key, _ in parse_qsl(parsed.query, keep_blank_values=True)
    ):
        raise UsageError("The URL must not contain credentials.")
    if parsed.fragment:
        raise UsageError("The URL must not contain a fragment.")
    return parsed


def guard_url(url, allow_http):
    parsed = parse_url(url)
    blocked = address_blocked(parsed.hostname)
    if blocked:
        raise UsageError(blocked)
    if parsed.scheme == "http" and not (is_loopback(parsed.hostname) or allow_http):
        raise UsageError("Public checks use https. HTTP is allowed for a loopback fixture, or with --allow-http.")
    return parsed


def origin_of(url, allow_http):
    parsed = guard_url(url, allow_http)
    host = parsed.hostname
    netloc = f"[{host}]" if ":" in host else host
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"
    return f"{parsed.scheme}://{netloc}"


def canonical(url):
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    port = parts.port
    if (parts.scheme == "https" and port == 443) or (parts.scheme == "http" and port == 80):
        port = None
    netloc = f"[{host}]" if ":" in host else host
    if port:
        netloc = f"{netloc}:{port}"
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), netloc, path, parts.query, ""))


def same_host(left, right):
    a = urlsplit(left)
    b = urlsplit(right)
    return (a.scheme.lower(), (a.hostname or "").lower(), a.port) == (
        b.scheme.lower(),
        (b.hostname or "").lower(),
        b.port,
    )


def header_value(headers, name):
    for key, value in headers:
        if key.lower() == name.lower():
            return value
    return None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_once(url, timeout, max_bytes, allow_http):
    guard_url(url, allow_http)
    request = urllib.request.Request(
        url,
        headers={"Accept": "*/*", "User-Agent": USER_AGENT},
        method="GET",
    )
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(max_bytes + 1)
            return {
                "status": response.status,
                "headers": list(response.headers.items()),
                "body": raw[:max_bytes],
                "truncated": len(raw) > max_bytes,
                "url": url,
                "error": "",
            }
    except urllib.error.HTTPError as exc:
        pairs = list(exc.headers.items()) if exc.headers else []
        raw = exc.read(max_bytes + 1) if exc.fp else b""
        return {
            "status": exc.code,
            "headers": pairs,
            "body": raw[:max_bytes],
            "truncated": len(raw) > max_bytes,
            "url": url,
            "error": "",
        }
    except UsageError:
        raise
    except Exception as exc:
        return {
            "status": None,
            "headers": [],
            "body": b"",
            "truncated": False,
            "url": url,
            "error": str(exc),
        }


def http_follow(url, timeout, max_bytes, allow_http, origin):
    seen = []
    current = url
    for _hop in range(MAX_HOPS + 1):
        key = canonical(current)
        if key in seen:
            return {
                "status": None,
                "headers": [],
                "body": b"",
                "truncated": False,
                "url": current,
                "error": "",
                "loop": True,
                "hops": len(seen),
            }
        seen.append(key)
        try:
            result = http_once(current, timeout, max_bytes, allow_http)
        except UsageError as exc:
            return {
                "status": None,
                "headers": [],
                "body": b"",
                "truncated": False,
                "url": current,
                "error": str(exc),
                "loop": False,
                "hops": len(seen),
            }
        result["loop"] = False
        result["hops"] = len(seen)
        if result["error"] or result["status"] not in REDIRECTS:
            return result
        location = header_value(result["headers"], "location") or ""
        if not location:
            result["error"] = "Redirect had no Location header."
            return result
        try:
            nxt = urljoin(current, location)
            parsed = parse_url(nxt)
        except (UsageError, ValueError):
            result["error"] = "Redirect target is not a usable credential-free URL."
            return result
        if urlsplit(origin).scheme == "https" and parsed.scheme != "https":
            result["error"] = "Redirect left https."
            result["redirect"] = nxt
            return result
        if not same_host(origin, nxt) and not same_host(current, nxt):
            result["error"] = "Redirect left the storefront host."
            result["redirect"] = nxt
            return result
        try:
            guard_url(nxt, allow_http)
        except UsageError as exc:
            result["error"] = str(exc)
            return result
        current = nxt
    return {
        "status": None,
        "headers": [],
        "body": b"",
        "truncated": False,
        "url": current,
        "error": "",
        "loop": False,
        "hops": MAX_HOPS + 1,
        "limit": True,
    }


def looks_like_html(body, content_type):
    if content_type and "html" in content_type.lower():
        return True
    text = body.decode("utf-8", "replace")[:200]
    return bool(HTML_RE.match(text))


def content_type_of(result):
    return header_value(result["headers"], "content-type") or ""


def payment_required_bytes(result):
    value = header_value(result["headers"], "payment-required")
    if value is None or value == "":
        return None
    return len(value)


def document_view(path, result):
    return {
        "path": path,
        "url": result.get("url"),
        "status": result.get("status"),
        "contentType": content_type_of(result),
        "bytes": len(result.get("body") or b""),
        "truncated": bool(result.get("truncated")),
        "error": result.get("error") or "",
    }


def match_unit(units, code):
    matches = []
    for record in units.values():
        if not isinstance(record, dict):
            continue
        extensions = record.get("extensions")
        if not isinstance(extensions, dict):
            continue
        if extensions.get("neomorphic:code") == code:
            matches.append(record)
    if len(matches) != 1:
        return None
    record = matches[0]
    insight = record.get("insight") if isinstance(record.get("insight"), dict) else {}
    summary = insight.get("summary") if isinstance(insight.get("summary"), str) else ""
    action = insight.get("action") if isinstance(insight.get("action"), str) else ""
    unit_id = record.get("id")
    if not isinstance(unit_id, str) or not unit_id:
        return None
    return {"id": unit_id, "summary": summary, "action": action, "catalogMatch": True}


def remediation_text(units_meta, unit):
    if unit and unit.get("catalogMatch"):
        catalog = f"Commons unit {unit['id']} matched this finding."
    elif units_meta.get("loaded"):
        catalog = (
            f"The catalog had {units_meta.get('records', 0)} records. "
            "No unit id matched this finding. No id was invented."
        )
    else:
        catalog = "The catalog was not loaded. No unit id was invented."
    return (
        f"Compared with {UNITS_URL}. {catalog} "
        f"Lab index: {LAB_URL}. "
        f"Handoff documents: {START_URL} and {BUSINESS_URL}."
    )


def add_finding(report, severity, code, message, spec, url=None):
    unit = match_unit(report.get("unitsCatalog") or {}, code) if severity == "error" else None
    item = {
        "severity": severity,
        "code": code,
        "message": message,
        "spec": list(spec),
        "url": url,
        "unit": unit,
        "remediation": remediation_text(report["unitsMeta"], unit) if severity == "error" else None,
    }
    report["findings"].append(item)


def strip_url(raw):
    return raw.rstrip(".,;:")


def has_placeholder(url):
    return any(mark in url for mark in ("{", "}", "<", ">"))


def extract_free_gets(text, origin):
    free_level = None
    found = []
    seen = set()
    for line in text.splitlines():
        heading = HEADING_RE.match(line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2)
            if free_level is not None and level <= free_level:
                free_level = None
            if FREE_HEADING_RE.search(title):
                free_level = level
            continue
        if free_level is None:
            continue
        end = 0
        for match in URL_RE.finditer(line):
            methods = METHOD_RE.findall(line[end:match.start()])
            end = match.end()
            if not methods or methods[-1].upper() != "GET":
                continue
            url = strip_url(match.group())
            if url in seen:
                continue
            seen.add(url)
            try:
                parse_url(url)
            except UsageError:
                found.append({"url": None, "action": "rejected"})
                continue
            if has_placeholder(url):
                found.append({"url": url, "action": "template"})
                continue
            try:
                guard_url(url, allow_http=True)
            except UsageError:
                found.append({"url": None, "action": "rejected"})
                continue
            if not same_host(origin, url):
                found.append({"url": url, "action": "off_host"})
                continue
            found.append({"url": url, "action": "probe"})
    return found


def routes_from_body(body, origin, allow_http):
    if not body:
        return []
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return []
    if not isinstance(payload, dict):
        return []
    values = []
    routes = payload.get("routes")
    if isinstance(routes, list):
        values.extend(item for item in routes if isinstance(item, str))
    for key in ("first", "examples", "freeTools"):
        block = payload.get(key)
        if not isinstance(block, list):
            continue
        for item in block:
            if not isinstance(item, dict):
                continue
            if "method" in item and item["method"] != "GET":
                continue
            for field in ("free", "url"):
                value = item.get(field)
                if isinstance(value, str):
                    values.append(value)
    resolved = []
    seen = set()
    for value in values:
        if has_placeholder(value):
            continue
        if value.startswith("/"):
            url = origin + value
        elif value.startswith("http://") or value.startswith("https://"):
            url = value
        else:
            continue
        if url in seen:
            continue
        seen.add(url)
        try:
            guard_url(url, allow_http)
        except UsageError:
            continue
        if not same_host(origin, url):
            continue
        resolved.append(url)
    return resolved


def classify_probe(report, result, url):
    if result.get("loop"):
        add_finding(
            report,
            "error",
            "free_get_redirect_loop",
            f"GET {url} entered a redirect loop.",
            [SPEC_HTTP],
            url,
        )
        return
    if result.get("limit"):
        add_finding(
            report,
            "error",
            "free_get_redirect_limit",
            f"GET {url} followed more than {MAX_HOPS} redirects.",
            [SPEC_HTTP],
            url,
        )
        return
    if result.get("error"):
        add_finding(
            report,
            "error",
            "free_get_transport",
            f"GET {url} failed: {result['error']}",
            [SPEC_HTTP],
            url,
        )
        return
    status = result.get("status")
    pay_bytes = payment_required_bytes(result)
    if status == 402 and pay_bytes is None:
        add_finding(
            report,
            "error",
            "free_get_402_missing_payment_required",
            f"GET {url} was advertised as free and returned HTTP 402 without a PAYMENT-REQUIRED header. The response body was not copied.",
            [SPEC_X402],
            url,
        )
        return
    if status == 402:
        add_finding(
            report,
            "error",
            "free_get_returns_402",
            f"GET {url} was advertised as free and returned HTTP 402. PAYMENT-REQUIRED is present ({pay_bytes} bytes). The header value was not copied.",
            [SPEC_X402],
            url,
        )
        return
    if status == 404:
        add_finding(
            report,
            "error",
            "free_get_not_found",
            f"GET {url} was advertised as free and returned HTTP 404.",
            [SPEC_HTTP],
            url,
        )
        return
    if status is not None and 500 <= status <= 599:
        add_finding(
            report,
            "error",
            "free_get_server_error",
            f"GET {url} was advertised as free and returned HTTP {status}.",
            [SPEC_HTTP],
            url,
        )
        return
    if status == 429:
        add_finding(
            report,
            "warning",
            "free_get_rate_limited",
            f"GET {url} returned HTTP 429. The free claim was not confirmed.",
            [SPEC_HTTP],
            url,
        )
        return
    if status == 405:
        add_finding(
            report,
            "warning",
            "free_get_method_not_allowed",
            f"GET {url} returned HTTP 405.",
            [SPEC_HTTP],
            url,
        )
        return
    if status == 401:
        add_finding(
            report,
            "warning",
            "free_get_unauthorized",
            f"GET {url} was advertised as free and returned HTTP 401.",
            [SPEC_HTTP],
            url,
        )
        return
    if status not in {200, 204}:
        add_finding(
            report,
            "warning",
            "free_get_unexpected_status",
            f"GET {url} returned HTTP {status}.",
            [SPEC_HTTP],
            url,
        )


def probe_view(url, result):
    pay_bytes = payment_required_bytes(result) if result.get("headers") else None
    return {
        "url": url,
        "status": result.get("status"),
        "paymentRequired": pay_bytes is not None,
        "paymentRequiredBytes": pay_bytes if pay_bytes is not None else 0,
        "error": result.get("error") or "",
        "loop": bool(result.get("loop")),
    }


def check_pair(report, origin, name, lower_path, upper_path, timeout, allow_http):
    lower_url = origin + lower_path
    upper_url = origin + upper_path
    lower = http_once(lower_url, timeout, MAX_BODY, allow_http)
    upper = http_once(upper_url, timeout, MAX_BODY, allow_http)
    report["documents"].append(document_view(lower_path, lower))
    report["documents"].append(document_view(upper_path, upper))
    if lower.get("error") and upper.get("error"):
        add_finding(
            report,
            "error",
            f"{name}_transport",
            f"GET {lower_path} and {upper_path} failed: {lower['error']}",
            [SPEC_HTTP],
            lower_url,
        )
        return ""
    low = lower.get("status")
    high = upper.get("status")
    if low == 200 and high == 404:
        add_finding(
            report,
            "error",
            f"{name}_case_mismatch",
            f"{lower_path} returned HTTP 200 and {upper_path} returned HTTP 404.",
            [SPEC_HTTP],
            lower_url,
        )
    elif high == 200 and low == 404:
        add_finding(
            report,
            "error",
            f"{name}_case_mismatch",
            f"{upper_path} returned HTTP 200 and {lower_path} returned HTTP 404.",
            [SPEC_HTTP],
            upper_url,
        )
    elif low == 404 and high == 404:
        add_finding(
            report,
            "warning",
            f"{name}_absent",
            f"Both {lower_path} and {upper_path} returned HTTP 404.",
            [SPEC_HTTP],
            lower_url,
        )
    elif low in REDIRECTS or high in REDIRECTS:
        if (low == 200 and high in REDIRECTS) or (high == 200 and low in REDIRECTS):
            add_finding(
                report,
                "warning",
                f"{name}_case_redirect",
                f"{lower_path} returned HTTP {low} and {upper_path} returned HTTP {high}. A 404 case mismatch was not observed.",
                [SPEC_HTTP],
                lower_url,
            )
    elif low != 200 or high != 200:
        add_finding(
            report,
            "error",
            f"{name}_unreachable",
            f"{lower_path} returned HTTP {low} and {upper_path} returned HTTP {high}.",
            [SPEC_HTTP],
            lower_url,
        )
    bodies = []
    for result, path in ((lower, lower_path), (upper, upper_path)):
        if result.get("status") != 200:
            continue
        if result.get("truncated"):
            add_finding(
                report,
                "warning",
                f"{name}_truncated",
                f"{path} was longer than the read limit. The unread bytes were not parsed.",
                [SPEC_HTTP],
                origin + path,
            )
            continue
        if looks_like_html(result["body"], content_type_of(result)):
            add_finding(
                report,
                "error",
                f"{name}_html",
                f"{path} returned HTML rather than the markdown document.",
                [SPEC_HTTP],
                origin + path,
            )
            continue
        bodies.append(result["body"])
    if len(bodies) == 2 and hashlib.sha256(bodies[0]).digest() != hashlib.sha256(bodies[1]).digest():
        add_finding(
            report,
            "warning",
            f"{name}_case_body_differs",
            f"{lower_path} and {upper_path} both returned HTTP 200 and the bodies differ.",
            [SPEC_HTTP],
            lower_url,
        )
    if name != "auth":
        return ""
    if not bodies:
        return ""
    return bodies[0].decode("utf-8", "replace")


def check_llms(report, origin, timeout, allow_http):
    url = origin + "/llms.txt"
    result = http_follow(url, timeout, MAX_BODY, allow_http, origin)
    report["documents"].append(document_view("/llms.txt", result))
    if result.get("loop"):
        add_finding(report, "error", "llms_txt_redirect_loop", "GET /llms.txt entered a redirect loop.", [SPEC_LLMS], url)
        return
    if result.get("limit"):
        add_finding(
            report,
            "error",
            "llms_txt_redirect_limit",
            f"GET /llms.txt followed more than {MAX_HOPS} redirects.",
            [SPEC_LLMS],
            url,
        )
        return
    if result.get("error"):
        add_finding(report, "error", "llms_txt_broken", f"GET /llms.txt failed: {result['error']}", [SPEC_LLMS], url)
        return
    status = result.get("status")
    if status != 200:
        add_finding(report, "error", "llms_txt_broken", f"GET /llms.txt returned HTTP {status}.", [SPEC_LLMS], url)
        return
    if not result.get("body"):
        add_finding(report, "error", "llms_txt_empty", "GET /llms.txt returned an empty body.", [SPEC_LLMS], url)
        return
    if looks_like_html(result["body"], content_type_of(result)):
        add_finding(report, "error", "llms_txt_html", "GET /llms.txt returned HTML.", [SPEC_LLMS], url)
        return
    text = result["body"].decode("utf-8", "replace").lstrip("\ufeff")
    if not any(line.startswith("# ") for line in text.splitlines()):
        add_finding(
            report,
            "warning",
            "llms_txt_missing_h1",
            "GET /llms.txt returned HTTP 200 and the body has no H1. The llms.txt format requires an H1.",
            [SPEC_LLMS],
            url,
        )


def check_agent_card(report, origin, timeout, allow_http):
    path = "/.well-known/agent-card.json"
    url = origin + path
    result = http_once(url, timeout, MAX_BODY, allow_http)
    report["documents"].append(document_view(path, result))
    if result.get("error"):
        add_finding(report, "error", "agent_card_transport", f"GET {path} failed: {result['error']}", [SPEC_A2A], url)
        return
    status = result.get("status")
    if status == 404:
        add_finding(report, "warning", "agent_card_absent", f"GET {path} returned HTTP 404.", [SPEC_A2A, SPEC_WELL_KNOWN], url)
        return
    if status != 200:
        add_finding(report, "warning", "agent_card_status", f"GET {path} returned HTTP {status}.", [SPEC_A2A], url)
        return
    try:
        payload = json.loads(result["body"].decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        add_finding(report, "error", "agent_card_not_json", f"GET {path} returned HTTP 200 and the body is not JSON.", [SPEC_A2A], url)
        return
    if not isinstance(payload, dict):
        add_finding(report, "error", "agent_card_not_object", f"GET {path} returned JSON that is not an object.", [SPEC_A2A], url)


def check_x402_well_known(report, origin, timeout, allow_http):
    path = "/.well-known/x402"
    url = origin + path
    result = http_once(url, timeout, MAX_BODY, allow_http)
    report["documents"].append(document_view(path, result))
    if result.get("error"):
        add_finding(report, "error", "x402_well_known_transport", f"GET {path} failed: {result['error']}", [SPEC_X402_WK], url)
        return
    status = result.get("status")
    pay_bytes = payment_required_bytes(result)
    if status == 402 and pay_bytes is None:
        add_finding(
            report,
            "error",
            "x402_well_known_402_missing_payment_required",
            f"GET {path} returned HTTP 402 without a PAYMENT-REQUIRED header. The response body was not copied.",
            [SPEC_X402, SPEC_X402_WK],
            url,
        )
        return
    if status == 404:
        add_finding(report, "warning", "x402_well_known_absent", f"GET {path} returned HTTP 404.", [SPEC_X402_WK, SPEC_WELL_KNOWN], url)
        return
    if status != 200:
        add_finding(report, "warning", "x402_well_known_status", f"GET {path} returned HTTP {status}.", [SPEC_X402_WK], url)
        return
    try:
        payload = json.loads(result["body"].decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        add_finding(report, "error", "x402_well_known_not_json", f"GET {path} returned HTTP 200 and the body is not JSON.", [SPEC_X402_WK], url)
        return
    if not isinstance(payload, dict):
        add_finding(report, "error", "x402_well_known_not_object", f"GET {path} returned JSON that is not an object.", [SPEC_X402_WK], url)
        return
    kind = payload.get("kind")
    draft = type(payload.get("x402Version")) is int and kind in ("facilitator", "resource-server", "both")
    legacy = isinstance(payload.get("version"), int) and isinstance(payload.get("resources"), list)
    if not draft and not legacy:
        add_finding(
            report,
            "warning",
            "x402_well_known_shape",
            "GET /.well-known/x402 returned a JSON object without the draft fields or the version and resources fields. Resource URLs in the document were not fetched.",
            [SPEC_X402_WK],
            url,
        )


def check_origin(url, timeout, units, units_meta, allow_http, max_probes):
    origin = origin_of(url, allow_http)
    report = {
        "checker": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "url": url,
        "origin": origin,
        "paid": False,
        "readOnly": True,
        "method": "GET",
        "documents": [],
        "probes": [],
        "skipped": [],
        "findings": [],
        "unitsCatalog": units,
        "unitsMeta": units_meta,
    }
    auth_text = ""
    for name, lower_path, upper_path in PAIRS:
        text = check_pair(report, origin, name, lower_path, upper_path, timeout, allow_http)
        if name == "auth":
            auth_text = text or ""
    check_llms(report, origin, timeout, allow_http)
    check_agent_card(report, origin, timeout, allow_http)
    check_x402_well_known(report, origin, timeout, allow_http)

    extracted = extract_free_gets(auth_text, origin) if auth_text else []
    initial = []
    for item in extracted:
        if item["action"] == "probe":
            initial.append(item["url"])
        elif item["action"] == "template":
            report["skipped"].append({"url": item["url"], "reason": "template"})
        elif item["action"] == "off_host":
            report["skipped"].append({"url": item["url"], "reason": "off_host"})
            add_finding(
                report,
                "warning",
                "free_get_off_host_skipped",
                f"{item['url']} is on another host and was not requested.",
                [SPEC_HTTP],
                item["url"],
            )
        else:
            report["skipped"].append({"url": item["url"], "reason": "rejected"})
    extras = []
    probed = set()
    for target in initial:
        if len(probed) >= max_probes:
            break
        if target in probed:
            continue
        probed.add(target)
        result = http_follow(target, timeout, MAX_BODY, allow_http, origin)
        report["probes"].append(probe_view(target, result))
        classify_probe(report, result, target)
        if not result.get("error") and result.get("status") == 200 and not result["truncated"]:
            extras.extend(routes_from_body(result.get("body") or b"", origin, allow_http))
    pending = [target for target in extras if target not in probed]
    for target in pending:
        if len(probed) >= max_probes:
            add_finding(
                report,
                "warning",
                "free_get_probe_cap",
                f"Stopped after {max_probes} free GET probes. Later advertised routes were not requested.",
                [SPEC_HTTP],
            )
            break
        probed.add(target)
        result = http_follow(target, timeout, MAX_BODY, allow_http, origin)
        report["probes"].append(probe_view(target, result))
        classify_probe(report, result, target)

    report["errorCount"] = sum(1 for item in report["findings"] if item["severity"] == "error")
    report["warningCount"] = sum(1 for item in report["findings"] if item["severity"] == "warning")
    report["ok"] = report["errorCount"] == 0
    report.pop("unitsCatalog", None)
    report.pop("unitsMeta", None)
    report["unitsLoaded"] = bool(units_meta.get("loaded"))
    report["unitsRecords"] = int(units_meta.get("records") or 0)
    return report


def load_units(path=None, url=None, timeout=20, max_bytes=2_000_000):
    if path:
        with open(path, "rb") as handle:
            payload = handle.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise UsageError("units file is larger than the read limit")
        data = json.loads(payload)
    elif url:
        guard_url(url, allow_http=False)
        result = http_once(url, timeout, max_bytes, allow_http=False)
        if result["error"]:
            raise UsageError(result["error"])
        if result["status"] != 200:
            raise UsageError(f"units fetch returned HTTP {result['status']}")
        if result["truncated"]:
            raise UsageError("units document is larger than the read limit")
        data = json.loads(result["body"].decode("utf-8"))
    else:
        return {}
    records = data.get("data") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise UsageError("units catalog does not contain a data array")
    return {
        record["id"]: record
        for record in records
        if isinstance(record, dict) and isinstance(record.get("id"), str)
    }


def format_human(report):
    lines = [
        f"{CHECKER} {VERSION}",
        f"url: {report['url']}",
        f"origin: {report['origin']}",
        f"ok: {str(report['ok']).lower()}",
        f"errors: {report['errorCount']}",
        f"warnings: {report['warningCount']}",
        "paid: false",
        "method: GET",
    ]
    for finding in report["findings"]:
        lines.append("")
        lines.append(f"[{finding['severity']}] {finding['code']}")
        lines.append(finding["message"])
        if finding.get("spec"):
            lines.append("Spec: " + " ".join(finding["spec"]))
        if finding.get("remediation"):
            lines.append(finding["remediation"])
        unit = finding.get("unit")
        if unit and unit.get("catalogMatch"):
            lines.append(f"Commons unit {unit['id']}: {unit.get('summary')}")
            if unit.get("action"):
                lines.append(f"Action: {unit['action']}")
    return "\n".join(lines) + "\n"


def format_annotation(finding):
    message = finding["message"]
    if finding.get("remediation"):
        message += " " + finding["remediation"]

    def escape_message(value):
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    def escape_prop(value):
        return escape_message(value).replace(":", "%3A").replace(",", "%2C")

    level = "warning" if finding["severity"] == "warning" else "error"
    return f"::{level} title={escape_prop(finding['code'])}::{escape_message(message)}"


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write("json<<AGENT_STOREFRONT_JSON\n")
        handle.write(payload)
        if not payload.endswith("\n"):
            handle.write("\n")
        handle.write("AGENT_STOREFRONT_JSON\n")


def emit(report, as_json, annotations, github):
    if as_json:
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(format_human(report))
    if annotations or github:
        for finding in report["findings"]:
            line = format_annotation(finding) + "\n"
            sys.stderr.write(line)
            if github and not as_json:
                sys.stdout.write(line)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="agent_storefront_lint.py",
        description=f"Unpaid read-only agent storefront lint. Contact: {CONTACT}",
    )
    parser.add_argument("--url", default="")
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--annotations", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--units-url", default="")
    parser.add_argument("--units-file", default="")
    parser.add_argument("--no-units", action="store_true")
    parser.add_argument("--allow-http", action="store_true")
    parser.add_argument("--max-probes", type=int, default=None)
    parser.add_argument("--from-env", action="store_true")
    args = parser.parse_args(argv)
    if args.from_env:
        args.url = args.url or os.environ.get("INPUT_URL", "")
        if args.timeout is None and os.environ.get("INPUT_TIMEOUT_SECONDS"):
            args.timeout = float(os.environ["INPUT_TIMEOUT_SECONDS"])
        if os.environ.get("INPUT_STRICT", "").strip().lower() in {"1", "true", "yes"}:
            args.strict = True
        args.units_url = args.units_url or os.environ.get("INPUT_UNITS_URL", "")
        if args.max_probes is None and os.environ.get("INPUT_MAX_PROBES"):
            args.max_probes = int(os.environ["INPUT_MAX_PROBES"])
        args.annotations = True
    if args.timeout is None:
        args.timeout = 20
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise UsageError("Timeout must be a positive, finite number of seconds.")
    if args.max_probes is None:
        args.max_probes = 40
    if args.max_probes < 0 or args.max_probes > 40:
        raise UsageError("--max-probes must be from 0 to 40.")
    if not args.units_url:
        args.units_url = UNITS_URL
    return args


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parse_args(argv)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except ValueError:
        sys.stderr.write("Timeout and probe count must be numbers.\n")
        return 2
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    if not args.url:
        sys.stderr.write(f"Pass --url. Contact: {CONTACT}\n")
        return 2
    units = {}
    units_meta = {"loaded": False, "records": 0}
    units_error = ""
    try:
        if args.units_file:
            units = load_units(path=args.units_file)
            units_meta = {"loaded": True, "records": len(units)}
        elif not args.no_units:
            units = load_units(url=args.units_url, timeout=min(args.timeout, 20))
            units_meta = {"loaded": True, "records": len(units)}
    except (UsageError, OSError, ValueError, RecursionError) as exc:
        if args.units_file:
            sys.stderr.write(f"units file: {exc}\n")
            return 2
        units_error = str(exc)
    try:
        report = check_origin(
            args.url,
            timeout=args.timeout,
            units=units,
            units_meta=units_meta,
            allow_http=args.allow_http,
            max_probes=args.max_probes,
        )
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    if units_error:
        add_finding(
            report,
            "warning",
            "units_unavailable",
            "The commons catalog was not loaded. No unit id was invented.",
            [SPEC_HTTP],
        )
        report["errorCount"] = sum(1 for item in report["findings"] if item["severity"] == "error")
        report["warningCount"] = sum(1 for item in report["findings"] if item["severity"] == "warning")
        report["ok"] = report["errorCount"] == 0
    report["strict"] = bool(args.strict)
    github = args.from_env or os.environ.get("GITHUB_ACTIONS") == "true"
    emit(report, args.json, args.annotations or github, github)
    if github:
        write_github_output(report)
    if report["errorCount"]:
        return 1
    if args.strict and report["warningCount"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
