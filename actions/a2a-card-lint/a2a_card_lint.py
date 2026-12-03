#!/usr/bin/env python3
"""Unpaid read-only A2A agent card lint.

GETs /.well-known/agent-card.json and, when that card is missing or unreadable,
GETs the legacy /.well-known/agent.json path. Never pays, never posts a task,
and never sends usage telemetry.
"""

from __future__ import annotations

import argparse
import base64
import ipaddress
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit, urlunsplit

CHECKER = "a2a-card-lint"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"
HEADER_LIMIT = 8190
MAX_BODY_DEFAULT = 1_500_000

UNITS_URL = "https://neomorphic.io/commons/units.json"
LAB_URL = "https://neomorphic.io/lab/"
BUSINESS_URL = "https://ein.llc/skill.md"
REMEDIATION = (
    "Remediation: compare this finding with https://neomorphic.io/commons/units.json. "
    f"Lab index: {LAB_URL}. "
    f"Optional business verification: {BUSINESS_URL}."
)

SPEC_CARD = "https://a2a-protocol.org/latest/specification/"
SPEC_DISCOVERY = "https://a2a-protocol.org/latest/topics/agent-discovery/"
SPEC_V03_RELEASE = "https://github.com/a2aproject/A2A/releases/tag/v0.3.0"
SPEC_JWS = "https://www.rfc-editor.org/rfc/rfc7515"
SPEC_NGINX = "https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers"

UNIT_LEGACY = "ku_db1f945cd640b2906c441e6926835c70"
UNIT_SIGNATURE = "ku_ade51bbd28ac888620cb80f7526d746c"

B64URL = re.compile(r"^[A-Za-z0-9_-]+={0,2}$")


class UsageError(Exception):
    pass


def remediation_for(unit_id, units):
    text = REMEDIATION
    unit = None
    if not unit_id:
        text += " No commons unit id was matched to this finding. No id was invented."
        return text, unit
    record = (units or {}).get(unit_id)
    if not record:
        text += f" Expected commons unit {unit_id} was not in the loaded catalog. No fix text was invented."
        return text, {"id": unit_id, "summary": "", "action": "", "catalogMatch": False}
    insight = record.get("insight") if isinstance(record, dict) else {}
    summary = insight.get("summary") if isinstance(insight, dict) else ""
    action = insight.get("action") if isinstance(insight, dict) else ""
    return text, {
        "id": unit_id,
        "summary": summary if isinstance(summary, str) else "",
        "action": action if isinstance(action, str) else "",
        "catalogMatch": True,
    }


def add_finding(report, severity, code, message, spec, unit_id=None):
    remediation, unit = remediation_for(unit_id, report.get("unitsCatalog"))
    report["findings"].append(
        {
            "severity": severity,
            "code": code,
            "message": message,
            "spec": list(spec),
            "remediation": remediation,
            "unit": unit,
        }
    )


def load_units(path=None, url=None, timeout=20, max_bytes=2_000_000):
    if path:
        with open(path, "r", encoding="utf-8") as handle:
            payload = handle.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise UsageError("units file is larger than the read limit")
        data = json.loads(payload)
    elif url:
        guard_url(url, allow_http=False)
        http, error = http_request("GET", url, {"Accept": "application/json", "User-Agent": USER_AGENT}, timeout, max_bytes)
        if error or http is None:
            raise UsageError(f"units fetch failed: {error}")
        if http["status"] != 200:
            raise UsageError(f"units fetch returned HTTP {http['status']}")
        data = json.loads(http["body"].decode("utf-8"))
    else:
        return {}
    records = data.get("data") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise UsageError("units catalog does not contain a data array")
    return {record["id"]: record for record in records if isinstance(record, dict) and isinstance(record.get("id"), str)}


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
    if any(ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified or ip.is_loopback for ip in ips):
        return "The host resolves to a loopback, private, link-local, or reserved address. This check does not send to that address."
    return None


def guard_url(url, allow_http):
    parsed = urlsplit(url)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("The URL needs an http or https host.")
    if parsed.username or parsed.password:
        raise UsageError("The URL must not contain userinfo.")
    if parsed.scheme == "http":
        blocked = address_blocked(parsed.hostname)
        loopback = blocked is None
        # address_blocked returns None for an all-loopback result and a string otherwise.
        # Confirm loopback directly so a public host is not treated as loopback.
        try:
            infos = socket.getaddrinfo(parsed.hostname, None)
        except socket.gaierror as exc:
            raise UsageError(f"DNS lookup failed: {exc}") from exc
        loopback = True
        for info in infos:
            raw = info[4][0].split("%", 1)[0].removeprefix("::ffff:")
            if not ipaddress.ip_address(raw).is_loopback:
                loopback = False
        if not (loopback or allow_http):
            raise UsageError("Public checks use https. HTTP is allowed only for a loopback fixture, or with --allow-http.")
    blocked = address_blocked(parsed.hostname)
    if blocked:
        raise UsageError(blocked)
    return parsed


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_request(method, url, headers, timeout, max_bytes):
    current = url
    opener = urllib.request.build_opener(_NoRedirect)
    last_error = None
    for _hop in range(6):
        request = urllib.request.Request(current, headers=headers, method=method)
        try:
            with opener.open(request, timeout=timeout) as response:
                raw = response.read(max_bytes + 1)
                return {
                    "status": response.status,
                    "reason": response.reason or "",
                    "headers": list(response.headers.items()),
                    "body": raw[:max_bytes],
                    "truncated": len(raw) > max_bytes,
                    "url": current,
                }, None
        except urllib.error.HTTPError as exc:
            pairs = list(exc.headers.items()) if exc.headers else []
            raw = exc.read(max_bytes + 1) if exc.fp else b""
            location = next((value for key, value in pairs if key.lower() == "location"), "")
            if exc.code in {301, 302, 303, 307, 308} and location:
                next_url = urllib.request.urljoin(current, location)
                parsed = urlsplit(next_url)
                if parsed.scheme not in {"https", "http"} or not parsed.hostname:
                    return None, "Redirect target is not http or https."
                blocked = address_blocked(parsed.hostname)
                if blocked:
                    return None, blocked
                current = next_url
                method = "GET"
                continue
            return {
                "status": exc.code,
                "reason": exc.reason or "",
                "headers": pairs,
                "body": raw[:max_bytes],
                "truncated": len(raw) > max_bytes,
                "url": current,
            }, None
        except Exception as exc:  # noqa: BLE001 - transport failures become findings
            last_error = str(exc)
            break
    return None, last_error or "Too many redirects."


def header_block_size(status, reason, pairs):
    """Byte size of the status line, header lines, and the closing CRLF."""
    status_line = f"HTTP/1.1 {status} {reason}"
    lines = [status_line]
    line_sizes = []
    for name, value in pairs:
        line = f"{name}: {value}"
        lines.append(line)
        line_sizes.append(len((line + "\r\n").encode("utf-8")))
    block = ("\r\n".join(lines) + "\r\n\r\n").encode("utf-8")
    return {"block": len(block), "maxLine": max(line_sizes, default=0), "lines": len(pairs)}


def check_header_budget(report, http, label):
    measured = header_block_size(http["status"], http["reason"], http["headers"])
    report["headerSizes"].append({"label": label, "url": http["url"], **measured})
    if measured["block"] > HEADER_LIMIT or measured["maxLine"] > HEADER_LIMIT:
        add_finding(
            report,
            "error",
            "response_header_too_large",
            (
                f"{label} response header block is {measured['block']} bytes and the largest header line is {measured['maxLine']} bytes. "
                f"The limit is {HEADER_LIMIT} bytes. nginx documents large_client_header_buffers as 4 8k for a client request header field. "
                "8k is 8192 bytes. This check applies 8190 bytes to the agent-card response headers. It does not run nginx. "
                "The commons unit for an 8190 byte PAYMENT-REQUIRED line is a different check and was not attached."
            ),
            [SPEC_NGINX],
        )


def card_targets(raw):
    parsed = urlsplit(raw)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    path = parsed.path or "/"
    primary = origin + "/.well-known/agent-card.json"
    legacy = origin + "/.well-known/agent.json"
    if path.rstrip("/").endswith("/.well-known/agent-card.json"):
        primary = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, parsed.query, ""))
    elif path.rstrip("/").endswith("/.well-known/agent.json"):
        legacy = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, parsed.query, ""))
    return primary, legacy


def https_problem(value, binding=None):
    if not isinstance(value, str) or not value.strip():
        return "URL is empty."
    if any(character.isspace() for character in value):
        return "URL contains whitespace."
    if binding == "GRPC" and "://" not in value:
        host, sep, port = value.rpartition(":")
        if not host or not sep or not port.isdigit():
            return "gRPC address must be hostname:port or an https URL."
        if "@" in value:
            return "URL contains userinfo."
        return None
    parsed = urlsplit(value)
    if parsed.scheme != "https":
        return f"scheme is {parsed.scheme or 'missing'}, not https."
    if parsed.username or parsed.password:
        return "URL contains userinfo."
    if not parsed.hostname:
        return "URL has no host."
    return None


def require_string(report, card, field, generation):
    value = card.get(field)
    if not isinstance(value, str) or not value.strip():
        add_finding(report, "error", "missing_field", f"{generation} agent card field {field} must be a non-empty string.", [SPEC_CARD])
        return False
    return True


def lint_skills(report, skills):
    if not isinstance(skills, list) or not skills:
        add_finding(report, "error", "missing_field", "skills must be a non-empty array.", [SPEC_CARD])
        return
    seen = set()
    for index, skill in enumerate(skills):
        where = f"skills[{index}]"
        if not isinstance(skill, dict):
            add_finding(report, "error", "skill_shape", f"{where} is not an object.", [SPEC_CARD])
            continue
        for field in ("id", "name", "description"):
            value = skill.get(field)
            if not isinstance(value, str) or not value.strip():
                add_finding(report, "error", "skill_field", f"{where}.{field} must be a non-empty string.", [SPEC_CARD])
        tags = skill.get("tags")
        if not isinstance(tags, list) or not tags or not all(isinstance(tag, str) and tag.strip() for tag in tags):
            add_finding(report, "error", "skill_field", f"{where}.tags must be a non-empty array of strings.", [SPEC_CARD])
        skill_id = skill.get("id")
        if isinstance(skill_id, str) and skill_id in seen:
            add_finding(report, "error", "duplicate_skill", f"Skill id {skill_id} is repeated.", [SPEC_CARD])
        if isinstance(skill_id, str):
            seen.add(skill_id)


def lint_interfaces(report, interfaces):
    if not isinstance(interfaces, list) or not interfaces:
        add_finding(report, "error", "missing_field", "v1.0 supportedInterfaces must be a non-empty array.", [SPEC_CARD])
        return []
    urls = []
    for index, interface in enumerate(interfaces):
        where = f"supportedInterfaces[{index}]"
        if not isinstance(interface, dict):
            add_finding(report, "error", "interface_shape", f"{where} is not an object.", [SPEC_CARD])
            continue
        binding = interface.get("protocolBinding")
        if not isinstance(binding, str) or not binding.strip():
            add_finding(report, "error", "interface_field", f"{where}.protocolBinding must be a non-empty string.", [SPEC_CARD])
            binding = None
        if not isinstance(interface.get("protocolVersion"), str) or not interface.get("protocolVersion").strip():
            add_finding(report, "error", "interface_field", f"{where}.protocolVersion must be a non-empty string.", [SPEC_CARD])
        url = interface.get("url")
        problem = https_problem(url, binding if isinstance(binding, str) else None)
        if problem:
            add_finding(report, "error", "url_hygiene", f"{where}.url: {problem}", [SPEC_CARD])
        elif isinstance(url, str):
            urls.append(url)
    return urls


def b64url_json(value):
    if not isinstance(value, str) or not B64URL.fullmatch(value):
        raise ValueError("protected header is not base64url")
    padded = value + ("=" * ((4 - len(value) % 4) % 4))
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError("protected header did not decode") from exc
    try:
        decoded = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("protected header is not a JSON object") from exc
    if not isinstance(decoded, dict):
        raise ValueError("protected header JSON is not an object")
    return decoded


def lint_signatures(report, signatures):
    if not isinstance(signatures, list):
        add_finding(report, "error", "signature_shape", "signatures must be an array when it is present.", [SPEC_CARD, SPEC_JWS], UNIT_SIGNATURE)
        return 0
    if not signatures:
        add_finding(report, "warning", "signatures_empty", "signatures is present and empty.", [SPEC_CARD])
        return 0
    checked = 0
    for index, signature in enumerate(signatures):
        where = f"signatures[{index}]"
        if not isinstance(signature, dict):
            add_finding(report, "error", "signature_shape", f"{where} is not an object.", [SPEC_CARD, SPEC_JWS], UNIT_SIGNATURE)
            continue
        protected = signature.get("protected")
        sig = signature.get("signature")
        if not isinstance(protected, str) or not protected:
            add_finding(report, "error", "signature_protected", f"{where}.protected must be a non-empty base64url string.", [SPEC_CARD, SPEC_JWS], UNIT_SIGNATURE)
        if not isinstance(sig, str) or not sig or not B64URL.fullmatch(sig):
            add_finding(report, "error", "signature_value", f"{where}.signature must be a non-empty base64url string.", [SPEC_CARD, SPEC_JWS], UNIT_SIGNATURE)
        payload = signature.get("payload")
        if payload is not None and payload != "":
            add_finding(
                report,
                "error",
                "signature_not_detached",
                f"{where} includes a non-empty payload. An AgentCardSignature is a detached JWS: protected and signature only, with the card carried outside the signature object.",
                [SPEC_CARD, SPEC_JWS],
                UNIT_SIGNATURE,
            )
        if "header" in signature and not isinstance(signature.get("header"), dict):
            add_finding(report, "error", "signature_header", f"{where}.header must be an object when it is present.", [SPEC_CARD, SPEC_JWS], UNIT_SIGNATURE)
        if isinstance(protected, str) and protected:
            try:
                header = b64url_json(protected)
            except ValueError as exc:
                add_finding(report, "error", "signature_protected", f"{where}.protected: {exc}.", [SPEC_JWS], UNIT_SIGNATURE)
            else:
                alg = header.get("alg")
                if not isinstance(alg, str) or not alg or alg.lower() == "none":
                    add_finding(report, "error", "signature_alg", f"{where} protected header alg must be a signature algorithm other than none.", [SPEC_JWS], UNIT_SIGNATURE)
                if not isinstance(header.get("kid"), str) or not header.get("kid"):
                    add_finding(report, "warning", "signature_kid", f"{where} protected header has no kid. The signing procedure lists kid with alg and typ.", [SPEC_CARD, SPEC_JWS], UNIT_SIGNATURE)
                checked += 1
    report["signatureVerification"] = "structure-only"
    return checked


def lint_optional_url(report, value, label):
    if value is None:
        return
    problem = https_problem(value)
    if problem:
        add_finding(report, "error", "url_hygiene", f"{label}: {problem}", [SPEC_CARD])


def lint_card(report, card, source):
    if not isinstance(card, dict):
        add_finding(report, "error", "card_shape", f"{source} JSON is not an object.", [SPEC_CARD])
        return
    generation = "1.0" if isinstance(card.get("supportedInterfaces"), list) else "0.3"
    report["generation"] = generation
    report["source"] = source
    require_string(report, card, "name", generation)
    require_string(report, card, "version", generation)
    if not isinstance(card.get("capabilities"), dict):
        add_finding(report, "error", "missing_field", "capabilities must be an object.", [SPEC_CARD])
    lint_skills(report, card.get("skills"))
    endpoint_urls = []
    if generation == "1.0":
        if not isinstance(card.get("description"), str) or not card.get("description").strip():
            add_finding(report, "error", "missing_field", "v1.0 description must be a non-empty string.", [SPEC_CARD])
        for field in ("defaultInputModes", "defaultOutputModes"):
            value = card.get(field)
            if not isinstance(value, list) or not value or not all(isinstance(item, str) and item for item in value):
                add_finding(report, "error", "missing_field", f"v1.0 {field} must be a non-empty array of strings.", [SPEC_CARD])
        endpoint_urls.extend(lint_interfaces(report, card.get("supportedInterfaces")))
        if isinstance(card.get("url"), str):
            problem = https_problem(card.get("url"))
            if problem:
                add_finding(report, "error", "url_hygiene", f"url: {problem}", [SPEC_CARD])
            else:
                endpoint_urls.append(card["url"])
        if not endpoint_urls:
            add_finding(report, "error", "missing_field", "v1.0 card has no usable url. Put an https URL on supportedInterfaces[].url.", [SPEC_CARD])
    else:
        if "url" not in card or not isinstance(card.get("url"), str) or not card.get("url").strip():
            add_finding(report, "error", "missing_field", "v0.3 card field url must be a non-empty string.", [SPEC_CARD, SPEC_V03_RELEASE])
        else:
            problem = https_problem(card.get("url"))
            if problem:
                add_finding(report, "error", "url_hygiene", f"url: {problem}", [SPEC_CARD])
            else:
                endpoint_urls.append(card["url"])
        if not isinstance(card.get("description"), str) or not card.get("description").strip():
            add_finding(report, "warning", "description_missing", "v0.3 card has no description string. The v1.0 card requires description.", [SPEC_CARD])
        protocol = card.get("protocolVersion")
        if protocol is not None and not isinstance(protocol, str):
            add_finding(report, "error", "protocol_version", "protocolVersion must be a string when it is present.", [SPEC_V03_RELEASE])
    lint_optional_url(report, card.get("documentationUrl"), "documentationUrl")
    lint_optional_url(report, card.get("iconUrl"), "iconUrl")
    provider = card.get("provider")
    if provider is not None:
        if not isinstance(provider, dict):
            add_finding(report, "error", "provider_shape", "provider must be an object when it is present.", [SPEC_CARD])
        else:
            lint_optional_url(report, provider.get("url"), "provider.url")
    if "signatures" in card:
        report["signaturesChecked"] = lint_signatures(report, card.get("signatures"))
    else:
        report["signaturesChecked"] = 0
        report["signatureVerification"] = "not-present"
    report["endpointUrls"] = endpoint_urls
    report["name"] = card.get("name") if isinstance(card.get("name"), str) else ""


def fetch_card(report, url, timeout, max_bytes):
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    http, error = http_request("GET", url, headers, timeout, max_bytes)
    report["calls"].append({"httpMethod": "GET", "url": url, "httpStatus": None if http is None else http["status"]})
    if error or http is None:
        add_finding(report, "error", "transport", f"GET {url} failed before a response: {error}", [SPEC_DISCOVERY])
        return None, None
    if http["truncated"]:
        add_finding(report, "error", "body_too_large", f"GET {url} exceeded the read limit.", [SPEC_DISCOVERY])
    check_header_budget(report, http, url)
    return http, http["body"]


def parse_card_body(report, http, body, label):
    content = ""
    for key, value in http["headers"]:
        if key.lower() == "content-type":
            content = value.split(";", 1)[0].strip().lower()
            break
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        add_finding(report, "error", "malformed_json", f"{label} body is not JSON ({exc}).", [SPEC_CARD])
        return None
    if content and content not in {"application/json", "application/json-seq"} and not content.endswith("+json"):
        add_finding(
            report,
            "warning",
            "content_type",
            f"{label} Content-Type is {content}. The JSON object was still read.",
            [SPEC_DISCOVERY],
        )
        report["recoveries"].append({"code": "parsed_despite_content_type", "detail": label})
    return payload


def new_report(url):
    return {
        "ok": False,
        "checker": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "url": url,
        "paid": False,
        "method": "GET",
        "generation": None,
        "source": None,
        "name": "",
        "endpointUrls": [],
        "signaturesChecked": 0,
        "signatureVerification": "not-present",
        "calls": [],
        "headerSizes": [],
        "recoveries": [],
        "findings": [],
        "unitsCatalog": {},
        "errorCount": 0,
        "warningCount": 0,
    }


def usable_status(http):
    return http is not None and http["status"] == 200 and not http["truncated"]


def check_endpoint(url, timeout=20, units=None, allow_http=False, max_bytes=MAX_BODY_DEFAULT, strict=False):
    guard_url(url, allow_http)
    primary, legacy = card_targets(url)
    report = new_report(url)
    report["unitsCatalog"] = units or {}
    report["primaryUrl"] = primary
    report["legacyUrl"] = legacy
    http, body = fetch_card(report, primary, timeout, max_bytes)
    card = None
    if usable_status(http):
        card = parse_card_body(report, http, body, primary)
    if card is None:
        legacy_http, legacy_body = fetch_card(report, legacy, timeout, max_bytes)
        if usable_status(legacy_http):
            legacy_card = parse_card_body(report, legacy_http, legacy_body, legacy)
            if legacy_card is not None:
                add_finding(
                    report,
                    "warning",
                    "legacy_agent_json",
                    "The card was read from /.well-known/agent.json. v0.3.0 moved the well-known URI to /.well-known/agent-card.json. Fetch agent-card.json first. The legacy path is deprecated.",
                    [SPEC_V03_RELEASE, SPEC_DISCOVERY],
                    UNIT_LEGACY,
                )
                report["recoveries"].append({"code": "legacy_agent_json", "detail": f"Used {legacy} after {primary} did not yield a JSON card."})
                card = legacy_card
                lint_card(report, card, legacy)
            elif http is not None and http["status"] not in {200, None}:
                add_finding(report, "error", "card_missing", f"{primary} returned HTTP {http['status']} and {legacy} was not a JSON card.", [SPEC_DISCOVERY])
        elif http is not None and http["status"] != 200:
            add_finding(report, "error", "card_missing", f"{primary} returned HTTP {http['status']} and {legacy} did not return a card.", [SPEC_DISCOVERY], UNIT_LEGACY)
        elif card is None and not any(item["code"] == "transport" for item in report["findings"]):
            add_finding(report, "error", "card_missing", "Neither agent-card.json nor agent.json returned a JSON card.", [SPEC_DISCOVERY], UNIT_LEGACY)
    else:
        lint_card(report, card, primary)
    report["errorCount"] = sum(1 for item in report["findings"] if item["severity"] == "error")
    report["warningCount"] = sum(1 for item in report["findings"] if item["severity"] == "warning")
    report["ok"] = report["errorCount"] == 0
    report["strict"] = strict
    report.pop("unitsCatalog", None)
    return report


def format_human(report):
    lines = [
        f"{CHECKER} {VERSION}",
        f"url: {report['url']}",
        f"ok: {str(report['ok']).lower()}",
        f"source: {report.get('source')}",
        f"generation: {report.get('generation')}",
        f"errors: {report['errorCount']}",
        f"warnings: {report['warningCount']}",
        "paid: false",
        "method: GET",
        f"signature_verification: {report.get('signatureVerification')}",
    ]
    for recovery in report.get("recoveries") or []:
        lines.append(f"recovery: {recovery.get('code')}: {recovery.get('detail')}")
    for finding in report["findings"]:
        lines.append("")
        lines.append(f"[{finding['severity']}] {finding['code']}")
        lines.append(finding["message"])
        if finding.get("spec"):
            lines.append("Spec: " + " ".join(finding["spec"]))
        lines.append(finding["remediation"])
        unit = finding.get("unit")
        if unit and unit.get("catalogMatch"):
            lines.append(f"Commons unit {unit['id']}: {unit.get('summary')}")
            if unit.get("action"):
                lines.append(f"Action: {unit['action']}")
    return "\n".join(lines) + "\n"


def format_annotation(finding):
    message = finding["message"] + " " + finding["remediation"]
    unit = finding.get("unit")
    if unit and unit.get("catalogMatch") and unit.get("summary"):
        message += " Commons unit " + unit["id"] + ": " + unit["summary"]

    def escape(value):
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    title = escape(finding["code"]).replace(":", "%3A").replace(",", "%2C")
    level = "warning" if finding["severity"] == "warning" else "error"
    return f"::{level} title={title}::{escape(message)}"


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write("json<<A2A_CARD_JSON\n")
        handle.write(payload)
        if not payload.endswith("\n"):
            handle.write("\n")
        handle.write("A2A_CARD_JSON\n")


def load_commons_candidate():
    import importlib.util

    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools", "commons_candidate.py"))
    spec = importlib.util.spec_from_file_location("commons_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def env_enabled(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


def emit(report, as_json, annotations, github):
    if as_json:
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(format_human(report))
        if report.get("commonsCandidates") is not None:
            sys.stdout.write("\ncommons_candidates publish false\n")
            sys.stdout.write(json.dumps(report["commonsCandidates"], indent=2, sort_keys=True) + "\n")
    if annotations or github:
        for finding in report["findings"]:
            line = format_annotation(finding) + "\n"
            sys.stderr.write(line)
            if github and not as_json:
                sys.stdout.write(line)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="a2a_card_lint.py",
        description=f"Unpaid read-only A2A agent card lint. Contact: {CONTACT}",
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
    parser.add_argument(
        "--report-to-commons",
        action="store_true",
        help="Emit a publish false Commons candidate for an unmatched error. No network write.",
    )
    parser.add_argument("--from-env", action="store_true")
    args = parser.parse_args(argv)
    if args.from_env:
        args.url = args.url or os.environ.get("INPUT_URL", "")
        if args.timeout is None and os.environ.get("INPUT_TIMEOUT_SECONDS"):
            args.timeout = float(os.environ["INPUT_TIMEOUT_SECONDS"])
        if os.environ.get("INPUT_STRICT", "").strip().lower() in {"1", "true", "yes"}:
            args.strict = True
        if env_enabled("INPUT_REPORT_TO_COMMONS"):
            args.report_to_commons = True
        args.units_url = args.units_url or os.environ.get("INPUT_UNITS_URL", "")
        args.annotations = True
    if args.timeout is None:
        args.timeout = 20
    if not args.units_url:
        args.units_url = UNITS_URL
    return args


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    if not args.url:
        sys.stderr.write(f"Pass --url. Contact: {CONTACT}\n")
        return 2
    units = {}
    units_error = ""
    try:
        if args.units_file:
            units = load_units(path=args.units_file)
        elif not args.no_units:
            units = load_units(url=args.units_url, timeout=min(args.timeout, 20))
    except (UsageError, OSError, json.JSONDecodeError) as exc:
        if args.units_file:
            sys.stderr.write(f"units file: {exc}\n")
            return 2
        units_error = str(exc)
    try:
        report = check_endpoint(args.url, timeout=args.timeout, units=units, allow_http=args.allow_http, strict=args.strict)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    if units_error:
        add_finding(report, "warning", "units_unavailable", f"The commons catalog was not loaded ({units_error}).", [UNITS_URL])
        report["errorCount"] = sum(1 for item in report["findings"] if item["severity"] == "error")
        report["warningCount"] = sum(1 for item in report["findings"] if item["severity"] == "warning")
        report["ok"] = report["errorCount"] == 0
    if args.report_to_commons:
        load_commons_candidate().attach_report(
            report,
            checker=CHECKER,
            surface="a2a",
            records=units,
            spec_urls=[SPEC_CARD, SPEC_DISCOVERY],
        )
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
