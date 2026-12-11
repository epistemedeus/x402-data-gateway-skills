#!/usr/bin/env python3
"""Unpaid read-only watch for x402, MCP, and A2A HTTP responses.

The probe is a GET. It does not send a wallet, a payment header, or a body.
A Commons unit id and the locked escalation links are printed only when an
error finding matches one record in the loaded units catalog.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import ssl
import sys
import urllib.parse
import uuid
from http import client as http_client

CHECKER_NAME = "x402-wire-watch"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER_NAME}/{VERSION} (unpaid read-only; {CONTACT})"

LINE_LIMIT = 8190
LINE_WARN = 6500
TAG_CAP = 5
MAX_TARGETS = 32
MAX_REDIRECTS = 5
MAX_BODY = 65536
MAX_UNITS_BYTES = 4_000_000
DEFAULT_UNITS_URL = "https://neomorphic.io/commons/units.json"
DEFAULT_ORIGIN = "https://example.com"
BAZAAR_URL = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md"
HTTP_SPEC_URL = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md"
ISSUE_3803_URL = "https://github.com/x402-foundation/x402/issues/3803"
NGINX_HEADER_DOC = "https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers"
PAYMENT_NAME = "PAYMENT-REQUIRED"
EXPOSE_NAMES = ("PAYMENT-REQUIRED", "PAYMENT-RESPONSE")
ESCALATION = (
    {"role": "seller_remediation", "url": "https://samedaydesk.com/start.md"},
    {"role": "business_verification", "url": "https://ein.llc/skill.md"},
)
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}


class UsageError(Exception):
    """The command line or a target file cannot be used."""


def tags_catalog_match(blob):
    cap = any(
        phrase in blob
        for phrase in ("at most 5", "more than 5", "5 entries", "tag cap", "first 5")
    )
    return "resource.tags" in blob and cap


# Preferred signature codes are hints. A record is used only when its text
# also contains the needles, and keyword fallback is refused when more than
# one record matches. That keeps a unit id tied to the loaded file.
UNIT_RULES = {
    "payment_required_line_over_limit": {
        "codes": ("payment-required-header-too-large",),
        "needles": ("payment-required", "8190"),
        "allow_keyword": False,
    },
    "header_line_over_limit": {
        "codes": ("und_err_headers_overflow",),
        "needles": ("8190", "header"),
        "allow_keyword": False,
    },
    "response_header_block_over_limit": {
        "codes": ("und_err_headers_overflow",),
        "needles": ("8190", "header"),
        "allow_keyword": False,
    },
    "cors_expose_headers_missing": {
        "codes": ("cors-payment-headers-not-exposed",),
        "needles": ("payment-required", "expose"),
        "allow_keyword": False,
    },
    "tags_over_cap": {
        "codes": ("resource-tags-over-cap", "tags-over-cap"),
        "needles": ("resource.tags",),
        "allow_keyword": True,
        "extra": tags_catalog_match,
    },
    "tags_not_array": {
        "codes": ("resource-tags-over-cap", "tags-over-cap"),
        "needles": ("resource.tags",),
        "allow_keyword": True,
        "extra": tags_catalog_match,
    },
    "status_drift_402_200": {
        "codes": ("status-drift",),
        "needles": ("status", "drift"),
        "allow_keyword": False,
    },
    "status_drift_5xx": {
        "codes": ("status-drift", "status-drift-5xx"),
        "needles": ("status", "drift"),
        "allow_keyword": False,
    },
    "status_drift": {
        "codes": ("status-drift",),
        "needles": ("status", "drift"),
        "allow_keyword": False,
    },
}


def band(size):
    if size > LINE_LIMIT:
        return "error"
    if size > LINE_WARN:
        return "warning"
    return None


def github_escape(text):
    return (
        str(text)
        .replace("%", "%25")
        .replace("\r", "%0D")
        .replace("\n", "%0A")
    )


def split_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        parts = []
        for item in value:
            parts.extend(split_list(item))
        return parts
    out = []
    for part in str(value).replace("\n", ",").split(","):
        item = part.strip()
        if item:
            out.append(item)
    return out


def validate_url(value, allow_loopback):
    try:
        parsed = urllib.parse.urlsplit(value)
        parsed.port
    except ValueError as exc:
        raise UsageError("URL has an invalid host or port.") from exc
    if parsed.username is not None or any(
        key.lower() in CREDENTIAL_QUERY_KEYS
        for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    ):
        raise UsageError("Refusing a URL that contains credentials.")
    if parsed.fragment:
        raise UsageError("Refusing a URL that contains a fragment.")
    host = (parsed.hostname or "").lower()
    if not host:
        raise UsageError("URL has no host.")
    loopback = host in LOOPBACK_HOSTS
    if parsed.scheme == "https":
        return parsed
    if parsed.scheme == "http" and allow_loopback and loopback:
        return parsed
    raise UsageError("Only https URLs are probed. Loopback http is available with --allow-loopback.")


def request_target(parsed):
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"
    return path


def header_pairs(message):
    pairs = []
    for name, value in message.raw_items():
        if name is None:
            if pairs:
                previous, earlier = pairs[-1]
                pairs[-1] = (previous, f"{earlier} {value}")
            continue
        pairs.append((str(name), "" if value is None else str(value)))
    return pairs


def measure_payment(pairs):
    found = [(name, value) for name, value in pairs if name.lower() == "payment-required"]
    if not found:
        return {
            "present": False,
            "valueBytes": 0,
            "fieldBytes": 0,
            "lineBytes": 0,
            "value": None,
        }
    # http.client decodes the response header octets with ISO-8859-1.
    name, value = max(found, key=lambda item: len(item[1]))
    value_bytes = len(value)
    field_bytes = len(PAYMENT_NAME) + 2 + value_bytes
    return {
        "present": True,
        "observedName": name,
        "valueBytes": value_bytes,
        "fieldBytes": field_bytes,
        "lineBytes": field_bytes + 2,
        "value": value,
    }


def header_block_bytes(status_line, pairs):
    total = len(status_line)
    lines = []
    for name, value in pairs:
        line_bytes = len(name) + len(value) + 4
        total += line_bytes
        lines.append({
            "name": name,
            "lineBytes": line_bytes,
            "valueBytes": len(value),
        })
    total += len(b"\r\n")
    return total, lines


def decode_payment_required(value):
    text = str(value).strip().lstrip("\ufeff")
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        text = text[1:-1]
    if not text:
        raise ValueError("PAYMENT-REQUIRED is empty.")
    if text.startswith("{"):
        parsed = json.loads(text)
    else:
        padded = text.replace("-", "+").replace("_", "/")
        padded += "=" * ((4 - len(padded) % 4) % 4)
        decoded = base64.b64decode(padded, validate=True)
        parsed = json.loads(decoded.decode("utf-8").lstrip("\ufeff").strip())
    if not isinstance(parsed, dict):
        raise ValueError("PAYMENT-REQUIRED did not decode to an object.")
    resource = parsed.get("resource")
    if isinstance(resource, dict) and "tags" in resource:
        return resource.get("tags")
    return None


def tags_from_body(body):
    if not body:
        return None, False
    stripped = body.lstrip()
    if not stripped.startswith(b"{") and not stripped.startswith(b"["):
        return None, False
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError):
        return None, False
    if isinstance(parsed, dict):
        resource = parsed.get("resource")
        if isinstance(resource, dict) and "tags" in resource:
            return resource.get("tags"), True
    return None, False


def read_limited(response, limit):
    chunks = []
    remaining = limit
    while remaining > 0:
        block = response.read(min(4096, remaining))
        if not block:
            break
        chunks.append(block)
        remaining -= len(block)
    return b"".join(chunks)


def http_get_once(parsed, timeout, origin):
    if parsed.scheme == "https":
        connection = http_client.HTTPSConnection(
            parsed.hostname,
            parsed.port or 443,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
    else:
        connection = http_client.HTTPConnection(
            parsed.hostname,
            parsed.port or 80,
            timeout=timeout,
        )
    try:
        connection.request(
            "GET",
            request_target(parsed),
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain;q=0.9, */*;q=0.1",
                "Origin": origin,
                "Connection": "close",
            },
        )
        response = connection.getresponse()
        pairs = header_pairs(response.headers)
        version = response.version or 11
        major, minor = divmod(version, 10)
        reason = response.reason or ""
        status_line = f"HTTP/{major}.{minor} {response.status} {reason}\r\n"
        block_bytes, lines = header_block_bytes(status_line, pairs)
        payment = measure_payment(pairs)
        expose = None
        location = None
        for name, value in pairs:
            lowered = name.lower()
            if lowered == "access-control-expose-headers" and expose is None:
                expose = value
            elif lowered == "location" and location is None:
                location = value
        body = b""
        if response.status == 402 and not payment["present"]:
            body = read_limited(response, MAX_BODY)
        else:
            response.read(1)
        return {
            "status": response.status,
            "reason": reason,
            "headerBlockBytes": block_bytes,
            "headerLines": lines,
            "payment": payment,
            "expose": expose,
            "location": location,
            "body": body,
        }
    finally:
        connection.close()


def follow_get(url, timeout, origin, allow_loopback):
    current = url
    for _hop in range(MAX_REDIRECTS + 1):
        parsed = validate_url(current, allow_loopback)
        observed = http_get_once(parsed, timeout, origin)
        if observed["status"] in {301, 302, 303, 307, 308} and observed["location"]:
            current = urllib.parse.urljoin(current, observed["location"])
            validate_url(current, allow_loopback)
            continue
        observed["finalUrl"] = current
        return observed
    raise UsageError(f"More than {MAX_REDIRECTS} redirects from {url}.")


def empty_payment():
    return {"present": False, "valueBytes": 0, "fieldBytes": 0, "lineBytes": 0, "value": None}


def probe_target(target, timeout, origin, allow_loopback):
    url = target["url"]
    kind = target["kind"]
    base = {
        "url": url,
        "finalUrl": url,
        "kind": kind,
        "status": None,
        "reason": "",
        "headerBlockBytes": 0,
        "headerLines": [],
        "payment": empty_payment(),
        "expose": None,
        "tags": None,
        "tagsChecked": False,
        "decodeError": None,
        "error": None,
    }
    try:
        observed = follow_get(url, timeout, origin, allow_loopback)
    except Exception as exc:
        base["error"] = type(exc).__name__
        return base
    payment = observed["payment"]
    tags = None
    tags_checked = False
    decode_error = None
    if payment["present"]:
        try:
            tags = decode_payment_required(payment["value"])
            tags_checked = tags is not None
        except (ValueError, RecursionError) as exc:
            decode_error = type(exc).__name__
    elif observed["status"] == 402:
        tags, tags_checked = tags_from_body(observed.get("body") or b"")
    payment = dict(payment)
    payment.pop("value", None)
    return {
        "url": url,
        "finalUrl": observed["finalUrl"],
        "kind": kind,
        "status": observed["status"],
        "reason": observed["reason"],
        "headerBlockBytes": observed["headerBlockBytes"],
        "headerLines": observed["headerLines"],
        "payment": payment,
        "expose": observed["expose"],
        "tags": tags,
        "tagsChecked": tags_checked,
        "decodeError": decode_error,
        "error": None,
    }


def finding(severity, code, url, message, **extra):
    item = {
        "severity": severity,
        "code": code,
        "url": url,
        "message": message,
        "unit": None,
        "escalation": [],
    }
    item.update(extra)
    return item


def missing_expose(value):
    if value is None:
        return list(EXPOSE_NAMES), False
    names = []
    for part in str(value).split(","):
        item = part.strip().strip('"').strip()
        if item:
            names.append(item)
    lowered = {name.lower() for name in names}
    missing = [name for name in EXPOSE_NAMES if name.lower() not in lowered]
    return missing, "*" in lowered


def payment_surface(snapshot):
    if snapshot.get("error"):
        return False
    if snapshot.get("status") == 402:
        return True
    payment = snapshot.get("payment") or {}
    return bool(payment.get("present"))


def evaluate(snapshot, baseline_status, previous_drift, records):
    url = snapshot["url"]
    findings = []
    if snapshot.get("error"):
        findings.append(finding(
            "error",
            "probe_failed",
            url,
            f"Unpaid GET failed before an HTTP status ({snapshot['error']}).",
        ))
        return apply_units(findings, records)

    payment = snapshot.get("payment") or empty_payment()
    if payment.get("present"):
        line_bytes = int(payment.get("lineBytes") or 0)
        level = band(line_bytes)
        if level == "error":
            findings.append(finding(
                "error",
                "payment_required_line_over_limit",
                url,
                (
                    f"PAYMENT-REQUIRED line is {line_bytes} bytes "
                    f"(field {payment.get('fieldBytes')} bytes, value {payment.get('valueBytes')} bytes). "
                    f"The reconstructed line exceeds this monitor's {LINE_LIMIT}-byte budget. "
                    f"Client parser limits vary ({ISSUE_3803_URL})."
                ),
                lineBytes=line_bytes,
                fieldBytes=payment.get("fieldBytes"),
                valueBytes=payment.get("valueBytes"),
                limit=LINE_LIMIT,
            ))
        elif level == "warning":
            findings.append(finding(
                "warning",
                "payment_required_line_near_limit",
                url,
                (
                    f"PAYMENT-REQUIRED line is {line_bytes} bytes, above {LINE_WARN} and at or under "
                    f"{LINE_LIMIT}."
                ),
                lineBytes=line_bytes,
                fieldBytes=payment.get("fieldBytes"),
                valueBytes=payment.get("valueBytes"),
                limit=LINE_WARN,
            ))

    for line in snapshot.get("headerLines") or []:
        name = str(line.get("name") or "")
        if name.lower() == "payment-required":
            continue
        line_bytes = int(line.get("lineBytes") or 0)
        level = band(line_bytes)
        if level == "error":
            findings.append(finding(
                "error",
                "header_line_over_limit",
                url,
                (
                    f"Response header {name} line is {line_bytes} bytes, over this monitor's "
                    f"{LINE_LIMIT}-byte budget. Client parser limits vary ({ISSUE_3803_URL})."
                ),
                header=name,
                lineBytes=line_bytes,
                limit=LINE_LIMIT,
            ))
        elif level == "warning":
            findings.append(finding(
                "warning",
                "header_line_near_limit",
                url,
                f"Response header {name} line is {line_bytes} bytes, above {LINE_WARN} and at or under {LINE_LIMIT}.",
                header=name,
                lineBytes=line_bytes,
                limit=LINE_WARN,
            ))

    block = int(snapshot.get("headerBlockBytes") or 0)
    block_level = band(block)
    if block_level == "error":
        findings.append(finding(
            "error",
            "response_header_block_over_limit",
            url,
            f"Response header block is {block} bytes, over {LINE_LIMIT}.",
            headerBlockBytes=block,
            limit=LINE_LIMIT,
        ))
    elif block_level == "warning":
        findings.append(finding(
            "warning",
            "response_header_block_near_limit",
            url,
            f"Response header block is {block} bytes, above {LINE_WARN} and at or under {LINE_LIMIT}.",
            headerBlockBytes=block,
            limit=LINE_WARN,
        ))

    if snapshot.get("decodeError"):
        findings.append(finding(
            "error",
            "payment_required_undecodable",
            url,
            "PAYMENT-REQUIRED was present and did not decode as a JSON object.",
        ))

    if payment_surface(snapshot):
        missing, wildcard = missing_expose(snapshot.get("expose"))
        if missing:
            shown = "(absent)" if not snapshot.get("expose") else "(present)"
            wildcard_note = " A value of * does not name the payment headers." if wildcard else ""
            findings.append(finding(
                "error",
                "cors_expose_headers_missing",
                url,
                (
                    f"Access-Control-Expose-Headers is {shown} and does not name "
                    f"{' and '.join(missing)}.{wildcard_note} Spec: {HTTP_SPEC_URL}."
                ),
                missing=missing,
            ))
        if snapshot.get("tagsChecked"):
            tags = snapshot.get("tags")
            if not isinstance(tags, list):
                findings.append(finding(
                    "error",
                    "tags_not_array",
                    url,
                    f"resource.tags is not an array. Spec: {BAZAAR_URL}.",
                ))
            elif len(tags) > TAG_CAP:
                findings.append(finding(
                    "error",
                    "tags_over_cap",
                    url,
                    f"resource.tags has {len(tags)} entries. The bazaar cap is {TAG_CAP}. Spec: {BAZAAR_URL}.",
                    count=len(tags),
                    cap=TAG_CAP,
                ))

    findings.extend(drift_findings(snapshot, baseline_status, previous_drift))
    return apply_units(findings, records)


def drift_findings(snapshot, baseline_status, previous_drift):
    if baseline_status is None or snapshot.get("status") is None:
        return []
    live = int(snapshot["status"])
    baseline = int(baseline_status)
    url = snapshot["url"]
    if live == baseline:
        if previous_drift:
            return [finding(
                "info",
                "status_recovered",
                url,
                f"HTTP status {live} matches the baseline again.",
                status=live,
                baseline=baseline,
            )]
        return []
    if live >= 500:
        code = "status_drift_5xx"
        message = f"HTTP status moved from {baseline} to {live}, a 5xx response."
    elif {live, baseline} == {200, 402}:
        code = "status_drift_402_200"
        message = f"HTTP status moved between 402 and 200: baseline {baseline}, observed {live}."
    else:
        code = "status_drift"
        message = f"HTTP status {live} does not match the baseline status {baseline}."
    return [finding("error", code, url, message, status=live, baseline=baseline)]


def record_blob(record):
    return json.dumps(record, ensure_ascii=False).lower()


def needles_match(blob, needles):
    for needle in needles:
        if needle == "8190":
            if "8190" not in blob and "8,190" not in blob:
                return False
        elif needle not in blob:
            return False
    return True


def summarize_unit(record):
    extensions = record.get("extensions") if isinstance(record.get("extensions"), dict) else {}
    fix = extensions.get("neomorphic:fix") if isinstance(extensions.get("neomorphic:fix"), dict) else {}
    insight = record.get("insight") if isinstance(record.get("insight"), dict) else {}
    signature = extensions.get("neomorphic:signature") if isinstance(extensions.get("neomorphic:signature"), dict) else {}
    summary = fix.get("summary") if isinstance(fix.get("summary"), str) else ""
    if not summary and isinstance(insight.get("action"), str):
        summary = insight["action"]
    steps = [step for step in fix.get("steps", []) if isinstance(step, str)] if isinstance(fix.get("steps"), list) else []
    return {
        "id": record.get("id"),
        "code": signature.get("code") if isinstance(signature.get("code"), str) else "",
        "title": extensions.get("neomorphic:title") if isinstance(extensions.get("neomorphic:title"), str) else "",
        "fix": summary,
        "steps": steps,
    }


def match_unit(code, records):
    rule = UNIT_RULES.get(code)
    if not rule:
        return None
    preferred = []
    keyword = []
    for record in records or []:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record.get("id"):
            continue
        extensions = record.get("extensions") if isinstance(record.get("extensions"), dict) else {}
        signature = extensions.get("neomorphic:signature") if isinstance(extensions.get("neomorphic:signature"), dict) else {}
        sig_code = signature.get("code") if isinstance(signature.get("code"), str) else ""
        blob = record_blob(record)
        if not needles_match(blob, rule["needles"]):
            continue
        extra = rule.get("extra")
        if extra and not extra(blob):
            continue
        if sig_code in rule["codes"]:
            preferred.append(record)
        elif rule.get("allow_keyword"):
            keyword.append(record)
    chosen = preferred if preferred else keyword
    if len(chosen) != 1:
        return None
    return summarize_unit(chosen[0])


def apply_units(findings, records):
    for item in findings:
        item["unit"] = None
        item["escalation"] = []
        if item["severity"] != "error":
            continue
        item["unit"] = match_unit(item["code"], records)
    line_matched = any(
        item["code"] in {"payment_required_line_over_limit", "header_line_over_limit"} and item.get("unit")
        for item in findings
    )
    for item in findings:
        if line_matched and item["code"] == "response_header_block_over_limit":
            item["unit"] = None
            item["unitNote"] = (
                "A single header line in this response already matched a catalog record. "
                "No second unit id was attached to the header block."
            )
        if item["severity"] == "error" and item.get("unit"):
            item["escalation"] = [dict(entry) for entry in ESCALATION]
        elif item["severity"] == "error" and not item.get("unitNote"):
            item["unitNote"] = (
                "No Commons unit in the loaded catalog matched this failure. No unit id was assigned."
            )
    return findings


def previous_was_drift(previous, url):
    if not isinstance(previous, dict):
        return False
    for item in previous.get("findings") or []:
        if not isinstance(item, dict):
            continue
        if item.get("url") == url and item.get("severity") == "error" and str(item.get("code", "")).startswith("status_drift"):
            return True
    return False


def count_severity(findings, severity):
    return sum(1 for item in findings if item.get("severity") == severity)


def public_snapshot(snapshot):
    payment = dict(snapshot.get("payment") or empty_payment())
    payment.pop("value", None)
    tags = snapshot.get("tags")
    expose = snapshot.get("expose")
    missing, wildcard = missing_expose(expose)
    exposed = [name for name in EXPOSE_NAMES if name not in missing]
    if wildcard:
        exposed.append("*")
    return {
        "url": snapshot["url"],
        "finalUrl": snapshot.get("finalUrl") or snapshot["url"],
        "kind": snapshot.get("kind") or "auto",
        "status": snapshot.get("status"),
        "headerBlockBytes": snapshot.get("headerBlockBytes") or 0,
        "paymentRequired": payment,
        "exposeHeaders": ", ".join(exposed) if expose is not None else None,
        "tagCount": len(tags) if isinstance(tags, list) else None,
        "tagsChecked": bool(snapshot.get("tagsChecked")),
        "error": snapshot.get("error"),
    }


def build_report(snapshots, findings, units_meta, strict):
    errors = count_severity(findings, "error")
    warnings = count_severity(findings, "warning")
    ok = errors == 0 and not (strict and warnings > 0)
    matched = []
    for item in findings:
        unit = item.get("unit")
        if unit and unit.get("id") and unit["id"] not in matched:
            matched.append(unit["id"])
    return {
        "name": CHECKER_NAME,
        "version": VERSION,
        "ok": ok,
        "paid": False,
        "readOnly": True,
        "contact": CONTACT,
        "errorCount": errors,
        "warningCount": warnings,
        "infoCount": count_severity(findings, "info"),
        "strict": bool(strict),
        "matchedUnitIds": matched,
        "units": units_meta,
        "targets": [public_snapshot(snapshot) for snapshot in snapshots],
        "findings": findings,
    }


def build_badge(report):
    errors = report["errorCount"]
    warnings = report["warningCount"]
    if errors:
        message = "1 failing" if errors == 1 else f"{errors} failing"
        color = "red"
    elif warnings:
        message = "1 warning" if warnings == 1 else f"{warnings} warnings"
        color = "yellow"
    else:
        message = "passing"
        color = "brightgreen"
    return {
        "schemaVersion": 1,
        "label": "x402 wire watch",
        "message": message,
        "color": color,
    }


def render_text(report):
    units = report.get("units") or {}
    lines = [
        f"{CHECKER_NAME} {VERSION}",
        (
            f"ok={str(report['ok']).lower()} errors={report['errorCount']} "
            f"warnings={report['warningCount']} paid=false read_only=true"
        ),
        f"catalog={units.get('source')} records={units.get('records')}",
    ]
    for target in report["targets"]:
        payment = target.get("paymentRequired") or {}
        lines.append(
            "target {url} status={status} kind={kind} headerBlockBytes={block} "
            "paymentFieldBytes={field} paymentLineBytes={line}".format(
                url=target["url"],
                status=target.get("status"),
                kind=target.get("kind"),
                block=target.get("headerBlockBytes"),
                field=payment.get("fieldBytes"),
                line=payment.get("lineBytes"),
            )
        )
    for item in report["findings"]:
        lines.append(f"{item['severity']} {item['code']} {item.get('url') or ''} {item['message']}")
        unit = item.get("unit")
        if unit:
            lines.append(f"Commons unit {unit['id']}")
            if unit.get("fix"):
                lines.append(f"Fix: {unit['fix']}")
            for step in unit.get("steps") or []:
                lines.append(f"Fix step: {step}")
            for entry in item.get("escalation") or []:
                lines.append(f"{entry['role']}: {entry['url']}")
        elif item.get("unitNote"):
            lines.append(item["unitNote"])
    return "\n".join(lines) + "\n"


def render_summary(report):
    lines = [
        "## x402 wire watch",
        "",
        f"Paid: false. Read-only GET. Errors: {report['errorCount']}. Warnings: {report['warningCount']}.",
        "",
        "| Target | Status | Header block | PAYMENT-REQUIRED field | PAYMENT-REQUIRED line |",
        "| --- | --- | --- | --- | --- |",
    ]
    for target in report["targets"]:
        payment = target.get("paymentRequired") or {}
        lines.append(
            f"| {target['url']} | {target.get('status')} | {target.get('headerBlockBytes')} | "
            f"{payment.get('fieldBytes')} | {payment.get('lineBytes')} |"
        )
    lines.append("")
    if report["findings"]:
        lines.append("### Findings")
        lines.append("")
        for item in report["findings"]:
            lines.append(f"- {item['severity']} `{item['code']}` {item['message']}")
            unit = item.get("unit")
            if unit:
                lines.append(f"  Commons unit `{unit['id']}`.")
                if unit.get("fix"):
                    lines.append(f"  Fix: {unit['fix']}")
                for entry in item.get("escalation") or []:
                    lines.append(f"  {entry['role']}: {entry['url']}")
            elif item.get("unitNote"):
                lines.append(f"  {item['unitNote']}")
    else:
        lines.append("No findings.")
    lines.append("")
    return "\n".join(lines)


def render_annotations(report):
    lines = []
    for item in report["findings"]:
        if item["severity"] == "error":
            command = "error"
        elif item["severity"] == "warning":
            command = "warning"
        elif item["severity"] == "info":
            command = "notice"
        else:
            continue
        parts = [item["message"]]
        unit = item.get("unit")
        if unit:
            parts.append(f"Commons unit {unit['id']}.")
            if unit.get("fix"):
                parts.append(f"Fix: {unit['fix']}")
            for entry in item.get("escalation") or []:
                parts.append(f"{entry['role']} {entry['url']}")
        title = github_escape(item["code"])
        message = github_escape(" ".join(parts))
        lines.append(f"::{command} title={title}::{message}")
    return "\n".join(lines) + ("\n" if lines else "")


def write_json(path, payload):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def append_text(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text)
        if not text.endswith("\n"):
            handle.write("\n")


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True, separators=(",", ":"))
    marker = f"WIREWATCH_{uuid.uuid4().hex}"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write(f"json<<{marker}\n{payload}\n{marker}\n")


def load_json_file(path, label):
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_UNITS_BYTES + 1)
        if len(raw) > MAX_UNITS_BYTES:
            raise UsageError(f"The {label} is larger than the read limit.")
        return json.loads(raw)
    except (OSError, ValueError, RecursionError) as exc:
        raise UsageError(f"Could not read {label}: {type(exc).__name__}.") from exc


def records_from_units(document):
    if isinstance(document, list):
        records = document
    elif isinstance(document, dict) and isinstance(document.get("data"), list):
        records = document["data"]
    else:
        raise UsageError("Units document has no data array.")
    return [record for record in records if isinstance(record, dict)]


def fetch_units(url, timeout, allow_loopback):
    current = url
    status = None
    body = b""
    for _hop in range(MAX_REDIRECTS + 1):
        parsed = validate_url(current, allow_loopback)
        if parsed.scheme == "https":
            connection = http_client.HTTPSConnection(
                parsed.hostname,
                parsed.port or 443,
                timeout=timeout,
                context=ssl.create_default_context(),
            )
        else:
            connection = http_client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
        try:
            connection.request(
                "GET",
                request_target(parsed),
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/json",
                    "Connection": "close",
                },
            )
            response = connection.getresponse()
            status = response.status
            location = response.getheader("Location")
            if status in {301, 302, 303, 307, 308} and location:
                current = urllib.parse.urljoin(current, location)
                response.read(1)
                continue
            body = read_limited(response, MAX_UNITS_BYTES + 1)
            break
        finally:
            connection.close()
    else:
        raise UsageError(f"More than {MAX_REDIRECTS} redirects from {url}.")
    if status != 200:
        raise UsageError(f"Units URL returned HTTP {status}.")
    if len(body) > MAX_UNITS_BYTES:
        raise UsageError("Units document is larger than the read limit.")
    try:
        document = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UsageError(f"Units document is not JSON ({type(exc).__name__}).") from exc
    return records_from_units(document)


def load_units(units_file, units_url, timeout, allow_loopback):
    if units_file:
        document = load_json_file(units_file, "units file")
        records = records_from_units(document)
        return records, {"source": units_file, "records": len(records), "error": None}
    try:
        records = fetch_units(units_url, timeout, allow_loopback)
    except UsageError as exc:
        return [], {"source": units_url, "records": 0, "error": str(exc)}
    except Exception as exc:
        return [], {"source": units_url, "records": 0, "error": f"Units catalog was not loaded ({type(exc).__name__})."}
    return records, {"source": units_url, "records": len(records), "error": None}


def parse_targets(urls, document):
    targets = []
    for url in urls:
        targets.append({"url": url, "kind": "auto"})
    if document is None:
        return dedupe_targets(targets)
    raw = document
    if isinstance(document, dict):
        raw = document.get("targets", document.get("urls"))
    if isinstance(raw, dict):
        for url, meta in raw.items():
            kind = "auto"
            if isinstance(meta, dict) and isinstance(meta.get("kind"), str):
                kind = meta["kind"]
            targets.append({"url": str(url), "kind": kind})
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                targets.append({"url": item, "kind": "auto"})
            elif isinstance(item, dict) and isinstance(item.get("url"), str):
                kind = item.get("kind") if isinstance(item.get("kind"), str) else "auto"
                targets.append({"url": item["url"], "kind": kind})
            else:
                raise UsageError("A target must be a URL string or an object with a url field.")
    elif raw is not None:
        raise UsageError("Target file must be a list or an object with targets.")
    return dedupe_targets(targets)


def dedupe_targets(targets):
    allowed = {"auto", "x402", "mcp", "a2a"}
    seen = set()
    out = []
    for target in targets:
        kind = target["kind"].lower()
        if kind not in allowed:
            raise UsageError(f"Unknown target kind {target['kind']}.")
        url = target["url"].strip()
        if url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "kind": kind})
    if not out:
        raise UsageError("Pass at least one URL with --urls or --targets.")
    if len(out) > MAX_TARGETS:
        raise UsageError(f"Refusing more than {MAX_TARGETS} targets.")
    return out


def baseline_map(document):
    if document is None:
        return {}
    raw = document.get("targets", document) if isinstance(document, dict) else document
    found = {}
    if isinstance(raw, dict):
        items = []
        for url, meta in raw.items():
            if url in {"version", "targets"}:
                continue
            items.append((url, meta))
    elif isinstance(raw, list):
        items = [(item.get("url"), item) for item in raw if isinstance(item, dict)]
    else:
        raise UsageError("Baseline file must map URLs to a status.")
    for url, meta in items:
        if not isinstance(url, str):
            continue
        status = meta.get("status") if isinstance(meta, dict) else meta
        if isinstance(status, bool) or not isinstance(status, int):
            raise UsageError(f"Baseline status for {url} must be an integer.")
        found[url] = status
    return found


def write_baseline(path, snapshots):
    payload = {
        "version": 1,
        "targets": {
            snapshot["url"]: {"status": snapshot.get("status")}
            for snapshot in snapshots
            if snapshot.get("status") is not None
        },
    }
    write_json(path, payload)


def build_parser():
    parser = argparse.ArgumentParser(
        prog=CHECKER_NAME,
        description=(
            "Unpaid read-only watch of x402, MCP, and A2A URLs. "
            "Fails a response header line or header block over 8190 bytes, warns above 6500 bytes, "
            "fails a missing CORS expose list on a payment response, fails resource.tags over 5, "
            "and compares status with an optional baseline."
        ),
    )
    parser.add_argument("--urls", action="append", default=[], help="Comma or newline separated https URLs.")
    parser.add_argument("--targets", help="JSON file of targets.")
    parser.add_argument("--baseline", help="JSON status snapshot. Drift is checked only when this is set.")
    parser.add_argument("--previous", help="Earlier JSON report, used to mark a return to the baseline.")
    parser.add_argument("--units-url", default=DEFAULT_UNITS_URL)
    parser.add_argument("--units-file", help="Local units JSON. Skips the units URL.")
    parser.add_argument("--origin", default=DEFAULT_ORIGIN)
    parser.add_argument("--timeout-seconds", type=float, default=20)
    parser.add_argument("--strict", action="store_true", help="Warnings fail the process.")
    parser.add_argument("--json", action="store_true", help="Write the JSON report to stdout.")
    parser.add_argument("--badge", default="wire-watch-badge.json")
    parser.add_argument("--summary")
    parser.add_argument("--write-baseline")
    parser.add_argument("--allow-loopback", action="store_true")
    parser.add_argument("--github", action="store_true", help="Emit GitHub workflow commands.")
    parser.add_argument("--from-env", action="store_true", help="Read INPUT_* variables.")
    parser.add_argument(
        "--report-to-commons",
        action="store_true",
        help="Emit a publish false Commons candidate for an unmatched error. No network write.",
    )
    return parser


def load_commons_candidate():
    import importlib.util

    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools", "commons_candidate.py"))
    spec = importlib.util.spec_from_file_location("commons_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def args_from_env(argv):
    if "--from-env" not in argv and os.environ.get("X402_WIRE_WATCH_FROM_ENV") != "1":
        return argv
    mapped = []
    def add(flag, name):
        value = os.environ.get(name, "").strip()
        if value:
            mapped.extend([flag, value])
    add("--urls", "INPUT_URLS")
    add("--targets", "INPUT_TARGETS")
    add("--baseline", "INPUT_BASELINE")
    add("--previous", "INPUT_PREVIOUS")
    add("--units-url", "INPUT_UNITS_URL")
    add("--units-file", "INPUT_UNITS_FILE")
    add("--origin", "INPUT_ORIGIN")
    add("--timeout-seconds", "INPUT_TIMEOUT_SECONDS")
    add("--badge", "INPUT_BADGE")
    if os.environ.get("INPUT_STRICT", "").strip().lower() == "true":
        mapped.append("--strict")
    if os.environ.get("INPUT_REPORT_TO_COMMONS", "").strip().lower() in {"1", "true", "yes"}:
        mapped.append("--report-to-commons")
    if os.environ.get("INPUT_ALLOW_LOOPBACK", "").strip().lower() == "true":
        mapped.append("--allow-loopback")
    if "--json" in argv:
        mapped.append("--json")
    mapped.append("--github")
    return mapped


def run(argv):
    parser = build_parser()
    try:
        args = parser.parse_args(args_from_env(argv))
        if not math.isfinite(args.timeout_seconds) or not 0 < args.timeout_seconds <= 120:
            raise UsageError("Timeout must be greater than 0 and at most 120 seconds.")
        origin = args.origin.strip() or DEFAULT_ORIGIN
        try:
            origin_parts = urllib.parse.urlsplit(origin)
            origin_parts.port
        except ValueError as exc:
            raise UsageError("Origin has an invalid host or port.") from exc
        if (origin_parts.scheme not in {"http", "https"} or not origin_parts.hostname
                or origin_parts.username is not None or origin_parts.path
                or origin_parts.query or origin_parts.fragment or origin != origin_parts.geturl()):
            raise UsageError("Origin must be an http or https origin without credentials, path, query, or fragment.")
        document = load_json_file(args.targets, "target file") if args.targets else None
        targets = parse_targets(split_list(args.urls), document)
        for target in targets:
            validate_url(target["url"], args.allow_loopback)
        baseline = baseline_map(load_json_file(args.baseline, "baseline file") if args.baseline else None)
        previous = load_json_file(args.previous, "previous report") if args.previous else None
        if args.previous and (not isinstance(previous, dict) or not isinstance(previous.get("findings"), list)):
            raise UsageError("Previous report must contain a findings array.")
        records, units_meta = load_units(args.units_file, args.units_url, args.timeout_seconds, args.allow_loopback)
        snapshots = [
            probe_target(target, args.timeout_seconds, origin or DEFAULT_ORIGIN, args.allow_loopback)
            for target in targets
        ]
        findings = []
        for snapshot in snapshots:
            findings.extend(evaluate(
                snapshot,
                baseline.get(snapshot["url"]),
                previous_was_drift(previous, snapshot["url"]),
                records,
            ))
        if units_meta.get("error"):
            findings.append(finding(
                "warning",
                "units_unreadable",
                "",
                units_meta["error"],
            ))
            findings = apply_units(findings, records)
        report = build_report(snapshots, findings, units_meta, args.strict)
        if args.report_to_commons:
            kind_by_url = {item.get("url"): item.get("kind") for item in report.get("targets") or []}
            load_commons_candidate().attach_report(
                report,
                checker=CHECKER_NAME,
                surface="x402",
                records=records,
                kind_by_url=kind_by_url,
                spec_urls=[HTTP_SPEC_URL, BAZAAR_URL, ISSUE_3803_URL],
            )
        badge = build_badge(report)
        if args.badge:
            write_json(args.badge, badge)
        summary_path = args.summary or os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_path:
            append_text(summary_path, render_summary(report))
        if args.write_baseline:
            write_baseline(args.write_baseline, snapshots)
        annotations = render_annotations(report) if (args.github or os.environ.get("GITHUB_ACTIONS") == "true") else ""
        if args.json:
            sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
            if annotations:
                sys.stderr.write(annotations)
        else:
            text = render_text(report)
            if report.get("commonsCandidates") is not None:
                text += "\ncommons_candidates publish false\n"
                text += json.dumps(report["commonsCandidates"], indent=2, sort_keys=True) + "\n"
            sys.stdout.write(text)
            if annotations:
                sys.stdout.write(annotations)
        write_github_output(report)
    except UsageError as exc:
        sys.stderr.write(f"{CHECKER_NAME}: {exc}\n")
        return 2
    return 0 if report["ok"] else 1


def main(argv=None):
    return run(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
