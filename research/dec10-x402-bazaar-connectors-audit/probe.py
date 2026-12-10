#!/usr/bin/env python3
"""Unpaid read-only probe for the x402 Bazaar and Claude connector audit.

Sends GET, HEAD, and OPTIONS. Sends JSON-RPC initialize, notifications/initialized,
and tools/list. Sends tools/call only for search_resources and validate_endpoint
on the CDP discovery MCP, and only after tools/list shows that name and the
description says the tool does not take payment. Never sends proxy_tool_call,
a payment header, or a wallet.

This run is a synthetic read. It is not a demand count and not a revenue count.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import socket
import ssl
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

HERE = Path(__file__).resolve().parent
OUT = HERE / "receipts" / "live-probe.json"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"x402-bazaar-connectors-audit/1.0 ({CONTACT})"
DISCOVERY_MCP = "https://api.cdp.coinbase.com/platform/v2/x402/discovery/mcp"
CALL_ALLOW = {"search_resources", "validate_endpoint"}
HOST_SUFFIXES = ("ein.llc", "samedaydesk.com", "neomorphic.io")
MAX_BYTES = 1_500_000
UNITS_MAX_BYTES = 3_000_000
PROTOCOL_TRY = ("2025-11-25", "2025-06-18")

SEED_GETS = [
    "https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md",
    "https://docs.x402.org/extensions/bazaar.md",
    "https://docs.x402.org/extensions/bazaar",
    "https://docs.cdp.coinbase.com/llms.txt",
    "https://docs.cloud.coinbase.com/llms.txt",
    "https://docs.cdp.coinbase.com/x402/buyer/mcp-payments.md",
    "https://docs.cdp.coinbase.com/x402/buyer/mcp-payments",
    "https://docs.cdp.coinbase.com/x402/seller/get-discovered.md",
    "https://docs.cdp.coinbase.com/x402/seller/get-discovered",
    "https://claude.com/docs/connectors/building.md",
    "https://claude.com/docs/connectors/building",
    "https://claude.com/docs/connectors/building/submission.md",
    "https://claude.com/docs/connectors/building/submission",
    "https://claude.com/docs/connectors/building/review-criteria.md",
    "https://claude.com/docs/connectors/building/review-criteria",
    "https://claude.com/docs/connectors/building/authentication.md",
    "https://claude.com/docs/connectors/building/authentication",
    "https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization",
    "https://modelcontextprotocol.io/specification/2025-06-18/basic/transports",
    DISCOVERY_MCP,
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=20&offset=0",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=mcp&limit=20&offset=0",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?urlSubstring=ein.llc&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?urlSubstring=samedaydesk.com&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?urlSubstring=neomorphic.io&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?urlSubstring=agents.samedaydesk.com&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?urlSubstring=api.neomorphic.io&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?type=mcp&urlSubstring=ein.llc&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?type=mcp&urlSubstring=samedaydesk.com&limit=20",
    "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?type=mcp&urlSubstring=neomorphic.io&limit=20",
    "https://ein.llc/skill.md",
    "https://ein.llc/llms.txt",
    "https://ein.llc/.well-known/agent-card.json",
    "https://ein.llc/.well-known/oauth-protected-resource",
    "https://ein.llc/.well-known/oauth-protected-resource/mcp",
    "https://ein.llc/.well-known/oauth-authorization-server",
    "https://ein.llc/.well-known/openid-configuration",
    "https://samedaydesk.com/start.md",
    "https://samedaydesk.com/llms.txt",
    "https://samedaydesk.com/.well-known/agent-card.json",
    "https://samedaydesk.com/.well-known/oauth-protected-resource",
    "https://samedaydesk.com/.well-known/oauth-protected-resource/mcp",
    "https://samedaydesk.com/.well-known/oauth-authorization-server",
    "https://samedaydesk.com/.well-known/openid-configuration",
    "https://agents.samedaydesk.com/.well-known/x402",
    "https://agents.samedaydesk.com/.well-known/agent-card.json",
    "https://agents.samedaydesk.com/llms.txt",
    "https://agents.samedaydesk.com/.well-known/oauth-protected-resource",
    "https://agents.samedaydesk.com/.well-known/oauth-protected-resource/mcp",
    "https://agents.samedaydesk.com/.well-known/oauth-authorization-server",
    "https://agents.samedaydesk.com/.well-known/openid-configuration",
    "https://neomorphic.io/llms.txt",
    "https://neomorphic.io/commons/units.json",
    "https://neomorphic.io/.well-known/agent-card.json",
    "https://neomorphic.io/.well-known/oauth-protected-resource",
    "https://neomorphic.io/.well-known/oauth-authorization-server",
    "https://neomorphic.io/.well-known/openid-configuration",
    "https://api.neomorphic.io/api/lab/v1/doctor",
    "https://api.neomorphic.io/api/lab/v1/doctor/mcp.json",
    "https://api.neomorphic.io/.well-known/oauth-protected-resource",
    "https://api.neomorphic.io/.well-known/oauth-protected-resource/api/lab/v1/doctor",
    "https://api.neomorphic.io/.well-known/oauth-protected-resource/commons/mcp",
    "https://api.neomorphic.io/.well-known/oauth-authorization-server",
    "https://api.neomorphic.io/.well-known/openid-configuration",
]

MCP_ENDPOINTS = [
    DISCOVERY_MCP,
    "https://ein.llc/mcp",
    "https://samedaydesk.com/mcp",
    "https://agents.samedaydesk.com/mcp",
    "https://api.neomorphic.io/commons/mcp",
    "https://api.neomorphic.io/api/lab/v1/doctor",
]

FILE_ON_MAIN = [
    ".mcp.json",
    "plugins/samedaydesk-antigravity/mcp_config.json",
    "plugins/samedaydesk-antigravity/README.md",
    "plugins/samedaydesk-antigravity/skills/samedaydesk-remote-mcp/SKILL.md",
    "experiments/distribution-activation-v1/pilot-manifests/ein-llc-server.json",
    "experiments/distribution-activation-v1/pilot-manifests/samedaydesk-server.json",
    "experiments/distribution-activation-v1/pilot-manifests/neomorphic-commons-server.json",
]

PHRASES = (
    "readOnlyHint",
    "destructiveHint",
    "Streamable HTTP",
    "OAuth 2.1",
    "OAuth 2.0",
    "no authentication",
    "search_resources",
    "validate_endpoint",
    "proxy_tool_call",
    "extensions.bazaar",
    "2020-12",
    "Transfer money",
    "2025-11-25",
    "HTTP 405",
)

DROP_KEYS = {
    "payto",
    "pay_to",
    "asset",
    "signature",
    "extra",
    "paymentpayload",
    "payment_payload",
    "token",
    "secret",
    "authorization",
    "privatekey",
    "private_key",
    "apikey",
    "api_key",
    "client_secret",
    "access_token",
    "refresh_token",
    "amount",
    "maxamountrequired",
    "max_amount_required",
    "value",
}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ascii_text(value):
    if not isinstance(value, str):
        return value
    out = []
    for char in value:
        code = ord(char)
        if char in "\n\r\t" or 32 <= code <= 126:
            out.append(char)
        elif code in {0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2212}:
            out.append("-")
        else:
            out.append("?")
    text = "".join(out)
    text = re.sub(r"0x[a-fA-F0-9]{40,}", "[hex]", text)
    text = re.sub(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{8,}", "bearer [redacted]", text)
    return text


def walk_ascii(value):
    if isinstance(value, str):
        return ascii_text(value)
    if isinstance(value, list):
        return [walk_ascii(item) for item in value]
    if isinstance(value, dict):
        return {ascii_text(str(key)): walk_ascii(item) for key, item in value.items()}
    return value


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def host_allowed(hostname):
    if not hostname:
        return False
    host = hostname.lower().rstrip(".")
    for suffix in HOST_SUFFIXES:
        if host == suffix or host.endswith("." + suffix):
            return True
    allowed = {
        "api.cdp.coinbase.com",
        "docs.cdp.coinbase.com",
        "docs.cloud.coinbase.com",
        "docs.x402.org",
        "raw.githubusercontent.com",
        "claude.com",
        "modelcontextprotocol.io",
    }
    return host in allowed


def address_blocked(hostname):
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        return f"DNS lookup failed: {exc}"
    ips = []
    for info in infos:
        ip_text = info[4][0]
        if ip_text.startswith("::ffff:"):
            ip_text = ip_text.split(":", 3)[-1]
        try:
            parsed = ipaddress.ip_address(ip_text.split("%", 1)[0])
        except ValueError:
            return "Unreadable address."
        ips.append(parsed)
    if not ips:
        return "DNS returned no addresses."
    if any(
        ip.is_private
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_loopback
        for ip in ips
    ):
        return "The host resolves to a non-public address. This probe does not send to that address."
    return None


def guard(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return "The URL is not https."
    if parsed.username or parsed.password:
        return "The URL contains userinfo."
    if not host_allowed(parsed.hostname):
        return "The host is outside the probe allowlist."
    return address_blocked(parsed.hostname)


def header_map(pairs):
    found = {}
    for key, value in pairs:
        found.setdefault(key.lower(), [])
        found[key.lower()].append(value)
    return found


def first_header(mapped, name):
    values = mapped.get(name.lower()) or []
    return values[0] if values else ""


def media_type(value):
    if not value:
        return ""
    return value.split(";", 1)[0].strip().lower()


def one_request(method, url, body, headers, timeout, max_bytes):
    data = body if method == "POST" else None
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(_NoRedirect)
    started = time.monotonic()
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(max_bytes + 1)
            elapsed = int((time.monotonic() - started) * 1000)
            return {
                "status": response.status,
                "reason": response.reason or "",
                "headers": list(response.headers.items()),
                "body": raw[:max_bytes],
                "truncated": len(raw) > max_bytes,
                "url": url,
                "elapsed_ms": elapsed,
                "error": None,
            }
    except urllib.error.HTTPError as exc:
        raw = exc.read(max_bytes + 1) if exc.fp else b""
        elapsed = int((time.monotonic() - started) * 1000)
        pairs = list(exc.headers.items()) if exc.headers else []
        return {
            "status": exc.code,
            "reason": exc.reason or "",
            "headers": pairs,
            "body": raw[:max_bytes],
            "truncated": len(raw) > max_bytes,
            "url": url,
            "elapsed_ms": elapsed,
            "error": None,
        }
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, OSError) as exc:
        elapsed = int((time.monotonic() - started) * 1000)
        return {
            "status": None,
            "reason": "",
            "headers": [],
            "body": b"",
            "truncated": False,
            "url": url,
            "elapsed_ms": elapsed,
            "error": ascii_text(str(exc))[:300],
        }


def exchange(method, url, body=None, headers=None, timeout=20, max_bytes=MAX_BYTES, follow=False):
    hops = []
    current = url
    verb = method
    payload = body
    for _ in range(5):
        problem = guard(current)
        if problem:
            hops.append({"url": current, "method": verb, "blocked": problem})
            break
        result = one_request(verb, current, payload, headers or {}, timeout, max_bytes)
        mapped = header_map(result["headers"])
        location = first_header(mapped, "location")
        hops.append(result | {"location": location})
        if not follow or result["status"] not in {301, 302, 303, 307, 308} or not location:
            break
        nxt = urljoin(current, location)
        if guard(nxt):
            hops.append({"url": nxt, "method": verb, "blocked": guard(nxt)})
            break
        if verb == "POST" and result["status"] not in {307, 308}:
            break
        if verb == "POST" and urlsplit(nxt).netloc != urlsplit(current).netloc:
            break
        if result["status"] in {301, 302, 303} and verb in {"POST", "HEAD"}:
            verb = "GET"
            payload = None
        current = nxt
        if verb != "POST":
            payload = None
    return hops


def kept_header(mapped):
    keep = {}
    for name in (
        "content-type",
        "allow",
        "www-authenticate",
        "access-control-allow-origin",
        "access-control-allow-methods",
        "access-control-allow-headers",
        "access-control-expose-headers",
        "mcp-protocol-version",
        "location",
        "date",
        "last-modified",
        "server",
        "cache-control",
    ):
        value = first_header(mapped, name)
        if value:
            keep[name] = ascii_text(value)[:400]
    session = first_header(mapped, "mcp-session-id")
    if session:
        visible = all(0x21 <= ord(char) <= 0x7E for char in session)
        keep["mcp-session-id"] = {"present": True, "length": len(session), "visible_ascii": visible}
    payment = first_header(mapped, "payment-required")
    if payment:
        keep["payment-required"] = {"present": True, "value_bytes": len(payment.encode("utf-8", "replace"))}
    return keep


def summarize_accepts(accepts):
    rows = []
    if not isinstance(accepts, list):
        return rows
    for item in accepts[:8]:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "scheme": item.get("scheme") if isinstance(item.get("scheme"), str) else None,
                "network": item.get("network") if isinstance(item.get("network"), str) else None,
                "amount_present": any(key in item for key in ("amount", "maxAmountRequired", "max_amount_required")),
                "asset_present": "asset" in item,
                "payTo_present": any(key in item for key in ("payTo", "pay_to")),
                "outputSchema_present": "outputSchema" in item,
                "keys": sorted(str(key) for key in item.keys()),
            }
        )
    return rows


def bazaar_summary(document):
    if not isinstance(document, dict):
        return None
    extensions = document.get("extensions")
    bazaar = None
    if isinstance(extensions, dict):
        bazaar = extensions.get("bazaar")
    summary = {
        "top_keys": sorted(str(key) for key in document.keys()),
        "x402Version": document.get("x402Version") if isinstance(document.get("x402Version"), int) else None,
        "resource_keys": sorted(document.get("resource").keys()) if isinstance(document.get("resource"), dict) else [],
        "resource_url": None,
        "accepts": summarize_accepts(document.get("accepts")),
        "bazaar_present": isinstance(bazaar, dict),
    }
    resource = document.get("resource")
    if isinstance(resource, dict) and isinstance(resource.get("url"), str):
        summary["resource_url"] = resource.get("url")
    elif isinstance(resource, str):
        summary["resource_url"] = resource
    if isinstance(bazaar, dict):
        info = bazaar.get("info") if isinstance(bazaar.get("info"), dict) else {}
        schema = bazaar.get("schema") if isinstance(bazaar.get("schema"), dict) else {}
        input_info = info.get("input") if isinstance(info.get("input"), dict) else {}
        output = info.get("output") if isinstance(info.get("output"), dict) else {}
        schema_input = {}
        properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        if isinstance(properties.get("input"), dict):
            schema_input = properties.get("input")
        summary["bazaar"] = {
            "keys": sorted(str(key) for key in bazaar.keys()),
            "info_keys": sorted(str(key) for key in info.keys()),
            "input_type": input_info.get("type") if isinstance(input_info.get("type"), str) else None,
            "input_method": input_info.get("method") if isinstance(input_info.get("method"), str) else None,
            "input_keys": sorted(str(key) for key in input_info.keys()),
            "query_param_keys": sorted(str(key) for key in input_info.get("queryParams").keys())[:20]
            if isinstance(input_info.get("queryParams"), dict)
            else None,
            "bodyType": input_info.get("bodyType") if isinstance(input_info.get("bodyType"), str) else None,
            "toolName": input_info.get("toolName") if isinstance(input_info.get("toolName"), str) else None,
            "transport": input_info.get("transport") if isinstance(input_info.get("transport"), str) else None,
            "inputSchema_type": input_info.get("inputSchema", {}).get("type")
            if isinstance(input_info.get("inputSchema"), dict)
            else None,
            "output_keys": sorted(str(key) for key in output.keys()),
            "output_type": output.get("type") if isinstance(output.get("type"), str) else None,
            "schema_dollar": schema.get("$schema") if isinstance(schema.get("$schema"), str) else None,
            "schema_required": schema.get("required") if isinstance(schema.get("required"), list) else None,
            "schema_input_required": schema_input.get("required") if isinstance(schema_input.get("required"), list) else None,
            "schema_input_additional": schema_input.get("additionalProperties")
            if "additionalProperties" in schema_input
            else None,
            "routeTemplate_present": "routeTemplate" in bazaar,
        }
    return summary


def parse_json(raw):
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def parse_sse(raw):
    messages = []
    data_lines = []

    def flush():
        if not data_lines:
            return
        text = "\n".join(data_lines)
        data_lines.clear()
        try:
            messages.append(json.loads(text))
        except json.JSONDecodeError:
            messages.append({"_unparsed": True})

    for line in raw.decode("utf-8", "replace").splitlines():
        if line == "":
            flush()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip(" "))
    flush()
    return messages


def rpc_message(result, request_id):
    mapped = header_map(result["headers"])
    content = media_type(first_header(mapped, "content-type"))
    if content == "text/event-stream":
        messages = parse_sse(result["body"])
    else:
        payload = parse_json(result["body"])
        messages = [payload] if isinstance(payload, dict) else []
    for message in messages:
        if isinstance(message, dict) and message.get("id") == request_id and ("result" in message or "error" in message):
            return message, content
    for message in messages:
        if isinstance(message, dict) and ("result" in message or "error" in message):
            return message, content
    return None, content


def phrase_hits(raw):
    if not raw:
        return []
    text = raw.decode("utf-8", "replace")
    hits = []
    for phrase in PHRASES:
        index = text.find(phrase)
        if index < 0:
            continue
        start = max(0, index - 60)
        end = min(len(text), index + len(phrase) + 80)
        hits.append({"phrase": phrase, "excerpt": ascii_text(text[start:end])[:180]})
    return hits


def urls_in_text(raw):
    if not raw:
        return []
    text = raw.decode("utf-8", "replace")
    found = re.findall(r"https://[A-Za-z0-9._~:/?#\[\]@!$&*+,=%-]+", text)
    cleaned = []
    for url in found:
        url = url.rstrip(").,]}>\"'")
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme != "https" or not host_allowed(parsed.hostname):
            continue
        if any(parsed.path.lower().endswith(suffix) for suffix in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico")):
            continue
        cleaned.append(url.split("#", 1)[0])
    return cleaned


def catalog_rows(document):
    if not isinstance(document, dict):
        return []
    items = document.get("items")
    if not isinstance(items, list):
        items = document.get("resources")
    if not isinstance(items, list):
        return []
    rows = []
    for item in items[:20]:
        if not isinstance(item, dict):
            continue
        resource = item.get("resource")
        url = resource.get("url") if isinstance(resource, dict) else resource if isinstance(resource, str) else None
        metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        description = item.get("description") if isinstance(item.get("description"), str) else ""
        if not description and isinstance(metadata.get("description"), str):
            description = metadata.get("description")
        tags = item.get("tags") if isinstance(item.get("tags"), list) else []
        quality = item.get("quality") if isinstance(item.get("quality"), dict) else None
        bazaar = None
        extensions = item.get("extensions")
        if isinstance(extensions, dict) and isinstance(extensions.get("bazaar"), dict):
            bazaar = bazaar_summary({"extensions": extensions, "resource": resource, "accepts": item.get("accepts")})
        rows.append(
            {
                "resource": url if isinstance(url, str) else None,
                "type": item.get("type") if isinstance(item.get("type"), str) else None,
                "x402Version": item.get("x402Version") if isinstance(item.get("x402Version"), int) else None,
                "metadata_keys": sorted(str(key) for key in metadata.keys()),
                "description_chars": len(description),
                "service_name": ascii_text(item.get("serviceName"))[:40] if isinstance(item.get("serviceName"), str) else None,
                "tags": [ascii_text(tag)[:40] for tag in tags if isinstance(tag, str)][:5],
                "quality_keys": sorted(str(key) for key in quality.keys()) if isinstance(quality, dict) else None,
                "last_updated": item.get("lastUpdated") if isinstance(item.get("lastUpdated"), str) and len(item.get("lastUpdated")) <= 40 else None,
                "accepts": summarize_accepts(item.get("accepts")),
                "bazaar": bazaar.get("bazaar") if isinstance(bazaar, dict) else None,
                "keys": sorted(str(key) for key in item.keys()),
            }
        )
    return rows


def discovery_summary(document):
    if not isinstance(document, dict):
        return {"json": False}
    pagination = document.get("pagination") if isinstance(document.get("pagination"), dict) else None
    page = None
    if isinstance(pagination, dict):
        page = {
            key: pagination.get(key)
            for key in ("limit", "offset", "total", "cursor")
            if key in pagination and isinstance(pagination.get(key), (int, str, type(None)))
        }
    return {
        "json": True,
        "top_keys": sorted(str(key) for key in document.keys()),
        "x402Version": document.get("x402Version") if isinstance(document.get("x402Version"), int) else None,
        "pagination": page,
        "partialResults": document.get("partialResults") if isinstance(document.get("partialResults"), bool) else None,
        "item_count": len(document.get("items")) if isinstance(document.get("items"), list) else None,
        "resource_count": len(document.get("resources")) if isinstance(document.get("resources"), list) else None,
        "rows": catalog_rows(document),
    }


def tool_card(tool):
    if not isinstance(tool, dict):
        return {"unreadable": True}
    annotations = tool.get("annotations") if isinstance(tool.get("annotations"), dict) else {}
    schema = tool.get("inputSchema") if isinstance(tool.get("inputSchema"), dict) else {}
    properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
    method_enum = None
    method_prop = properties.get("method")
    if isinstance(method_prop, dict) and isinstance(method_prop.get("enum"), list):
        method_enum = [item for item in method_prop.get("enum") if isinstance(item, str)]
    meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else {}
    payment_flags = {}
    for key, value in meta.items():
        if isinstance(value, dict) and "paymentRequired" in value and isinstance(value.get("paymentRequired"), bool):
            payment_flags[str(key)] = value.get("paymentRequired")
    description = tool.get("description") if isinstance(tool.get("description"), str) else ""
    return {
        "name": tool.get("name") if isinstance(tool.get("name"), str) else None,
        "title": tool.get("title") if isinstance(tool.get("title"), str) else None,
        "annotation_title": annotations.get("title") if isinstance(annotations.get("title"), str) else None,
        "description_chars": len(description),
        "description_excerpt": ascii_text(description)[:160],
        "readOnlyHint": annotations.get("readOnlyHint") if "readOnlyHint" in annotations else None,
        "destructiveHint": annotations.get("destructiveHint") if "destructiveHint" in annotations else None,
        "idempotentHint": annotations.get("idempotentHint") if "idempotentHint" in annotations else None,
        "openWorldHint": annotations.get("openWorldHint") if "openWorldHint" in annotations else None,
        "annotation_keys": sorted(str(key) for key in annotations.keys()),
        "input_schema_type": schema.get("type") if isinstance(schema.get("type"), str) else None,
        "input_properties": sorted(str(key) for key in properties.keys()),
        "input_required": [item for item in schema.get("required", []) if isinstance(item, str)]
        if isinstance(schema.get("required"), list)
        else [],
        "method_enum": method_enum,
        "meta_keys": sorted(str(key) for key in meta.keys()),
        "payment_required_flags": payment_flags,
        "name_length": len(tool.get("name")) if isinstance(tool.get("name"), str) else None,
        "description_has_paid": "paid" in description.lower(),
        "description_has_important": "important" in description.lower(),
        "description_has_do_not": "do not" in description.lower() or "don't" in description.lower(),
    }


def compact_hop(result):
    if "blocked" in result:
        return {"url": result.get("url"), "method": result.get("method"), "blocked": result.get("blocked")}
    mapped = header_map(result["headers"])
    body = result["body"]
    return {
        "url": result["url"],
        "status": result["status"],
        "elapsed_ms": result["elapsed_ms"],
        "error": result["error"],
        "truncated": result["truncated"],
        "bytes": len(body),
        "sha256": sha256(body),
        "sha256_scope": "bytes_read",
        "content_type": media_type(first_header(mapped, "content-type")),
        "headers": kept_header(mapped),
    }


class Probe:
    def __init__(self):
        self.requests = []
        self.docs = []
        self.pages = []
        self.discovery = []
        self.mcp = []
        self.calls = []
        self.files = []
        self.extra_gets = []
        self.seen = set()
        self.proxy_tool_call_sent = False
        self.tools_call_sent = []

    def record_http(self, method, hops, kind):
        final = hops[-1] if hops else {}
        entry = {
            "id": f"h{len(self.requests) + 1}",
            "kind": kind,
            "method": method,
            "hops": [compact_hop(hop) if "status" in hop or "blocked" in hop else hop for hop in hops],
            "final_status": final.get("status"),
            "final_url": final.get("url"),
        }
        self.requests.append(entry)
        return entry, final if "status" in final else None

    def public_get(self, url, kind, timeout=20, max_bytes=MAX_BYTES):
        if url in self.seen:
            return None, None
        self.seen.add(url)
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/markdown, text/plain, */*",
            "Accept-Encoding": "identity",
            "X-Pilot-QA": "1",
            "Connection": "close",
        }
        hops = exchange("GET", url, headers=headers, timeout=timeout, max_bytes=max_bytes, follow=True)
        entry, final = self.record_http("GET", hops, kind)
        status = None if final is None else final.get("status")
        print(f"GET {status} {url}", flush=True)
        return entry, final

    def method_only(self, method, url):
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            "Accept-Encoding": "identity",
            "X-Pilot-QA": "1",
            "Connection": "close",
        }
        hops = exchange(method, url, headers=headers, timeout=12, max_bytes=64_000, follow=False)
        return self.record_http(method, hops, method.lower())

    def post_rpc(self, url, payload, session, protocol):
        headers = {
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Accept-Encoding": "identity",
            "MCP-Protocol-Version": protocol,
            "X-Pilot-QA": "1",
            "Connection": "close",
        }
        if session:
            headers["Mcp-Session-Id"] = session
        body = json.dumps(payload).encode("utf-8")
        hops = exchange("POST", url, body=body, headers=headers, timeout=25, max_bytes=MAX_BYTES, follow=True)
        entry, final = self.record_http("POST", hops, payload.get("method") or "notification")
        entry["rpc_method"] = payload.get("method")
        entry["rpc_id"] = payload.get("id")
        if payload.get("method") == "tools/call":
            name = ((payload.get("params") or {}).get("name"))
            self.tools_call_sent.append(name)
            if name == "proxy_tool_call":
                self.proxy_tool_call_sent = True
        return entry, final

    def run(self):
        started = now_iso()
        self.files = file_on_main()
        for url in SEED_GETS:
            max_bytes = UNITS_MAX_BYTES if url.endswith("/commons/units.json") else MAX_BYTES
            entry, final = self.public_get(url, "seed", max_bytes=max_bytes)
            if final is None:
                continue
            self.attach_body(entry, final, url)
        self.follow_discovered()
        for url in MCP_ENDPOINTS:
            self.probe_mcp(url)
        finished = now_iso()
        report = {
            "probe": "x402-bazaar-connectors-audit",
            "contact": CONTACT,
            "user_agent": USER_AGENT,
            "started_at": started,
            "finished_at": finished,
            "paid": False,
            "demand_count": False,
            "revenue_count": False,
            "mutating_business_request": False,
            "proxy_tool_call_sent": self.proxy_tool_call_sent,
            "tools_call_sent": self.tools_call_sent,
            "tools_call_allowlist": sorted(CALL_ALLOW),
            "base": git_base(),
            "file_on_main": self.files,
            "requests": self.requests,
            "docs": self.docs,
            "pages": self.pages,
            "discovery": self.discovery,
            "mcp": self.mcp,
            "calls": self.calls,
            "extra_gets": self.extra_gets,
        }
        report = walk_ascii(report)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="ascii")
        return report

    def attach_body(self, entry, final, original_url):
        raw = final["body"]
        document = parse_json(raw)
        content = media_type(first_header(header_map(final["headers"]), "content-type"))
        hits = phrase_hits(raw) if len(raw) <= MAX_BYTES else []
        record = {
            "request_id": entry["id"],
            "original_url": original_url,
            "final_url": final["url"],
            "status": final["status"],
            "content_type": content,
            "bytes": len(raw),
            "sha256": sha256(raw),
            "truncated": final["truncated"],
            "phrase_hits": hits,
        }
        doc_host = original_url.startswith(
            (
                "https://docs.",
                "https://claude.com",
                "https://modelcontextprotocol.io",
                "https://raw.githubusercontent.com",
            )
        ) or original_url.endswith("/llms.txt") or original_url.endswith("bazaar.md")
        if "discovery/" in original_url and "/discovery/mcp" not in original_url and document is not None:
            record["discovery"] = discovery_summary(document)
            self.discovery.append(record)
        elif doc_host:
            self.docs.append(record)
        else:
            page = {
                "request_id": entry["id"],
                "original_url": original_url,
                "status": final["status"],
                "content_type": content,
                "bytes": len(raw),
                "sha256": sha256(raw),
                "truncated": final["truncated"],
                "json_keys": sorted(str(key) for key in document.keys()) if isinstance(document, dict) else [],
                "phrase_hits": hits,
            }
            if isinstance(document, dict):
                if original_url.endswith("/commons/units.json"):
                    data = document.get("data")
                    page["units_count"] = len(data) if isinstance(data, list) else None
                page["bazaar"] = bazaar_summary(document)
                if original_url.endswith("/.well-known/x402") and isinstance(document.get("items"), list):
                    urls = []
                    for item in document.get("items"):
                        if not isinstance(item, dict):
                            continue
                        resource = item.get("resource")
                        found_url = resource.get("url") if isinstance(resource, dict) else resource if isinstance(resource, str) else None
                        if isinstance(found_url, str):
                            urls.append(found_url)
                    page["x402_item_count"] = len(document.get("items"))
                    page["x402_resource_urls"] = urls[:40]
                    page["x402_resource_urls_truncated"] = len(urls) > 40
                if isinstance(document.get("endpointUrl"), str):
                    page["endpoint_url"] = document.get("endpointUrl")
                if isinstance(document.get("protocolVersions"), list):
                    page["protocol_versions"] = [item for item in document.get("protocolVersions") if isinstance(item, str)][:8]
                declared = document.get("tools")
                if isinstance(declared, list):
                    names = []
                    for item in declared:
                        if isinstance(item, str):
                            names.append(item)
                        elif isinstance(item, dict) and isinstance(item.get("name"), str):
                            names.append(item.get("name"))
                    page["declared_tool_names"] = names[:40]
                if isinstance(document.get("error"), dict):
                    error = document.get("error")
                    page["rpc_error"] = {
                        "code": error.get("code") if isinstance(error.get("code"), int) else None,
                        "message": ascii_text(error.get("message"))[:180] if isinstance(error.get("message"), str) else None,
                    }
                if content == "application/problem+json" or document.get("type") or document.get("title"):
                    page["problem"] = {
                        "status": document.get("status") if isinstance(document.get("status"), int) else None,
                        "title": ascii_text(document.get("title"))[:120] if isinstance(document.get("title"), str) else None,
                        "detail": ascii_text(document.get("detail"))[:180] if isinstance(document.get("detail"), str) else None,
                    }
                if isinstance(document.get("remotes"), list):
                    page["remote_urls"] = [
                        item.get("url")
                        for item in document.get("remotes")
                        if isinstance(item, dict) and isinstance(item.get("url"), str)
                    ]
            if final["status"] == 402 or (isinstance(document, dict) and isinstance(document.get("extensions"), dict)):
                page["payment_challenge"] = bazaar_summary(document) if isinstance(document, dict) else {"json": False}
            if content.startswith("text/") and len(raw) <= 2000:
                page["text_excerpt"] = ascii_text(raw.decode("utf-8", "replace"))[:240]
            self.pages.append(page)
        found = urls_in_text(raw)
        if found:
            self.extra_gets.extend(found[:40])

    def follow_discovered(self):
        ranked = []
        seen = set(self.seen)
        for url in self.extra_gets:
            if url in seen:
                continue
            seen.add(url)
            parsed = urlsplit(url)
            host = (parsed.hostname or "").lower()
            if not any(host == suffix or host.endswith("." + suffix) for suffix in HOST_SUFFIXES):
                continue
            score = 0
            path = parsed.path.lower()
            for token, weight in (
                ("/mcp", 5),
                ("x402", 4),
                ("skill.md", 4),
                ("agent-card", 3),
                ("llms.txt", 3),
                ("oauth", 3),
                ("doctor", 2),
            ):
                if token in path:
                    score += weight
            if score == 0:
                continue
            ranked.append((score, url))
        for record in self.discovery:
            for row in (record.get("discovery") or {}).get("rows") or []:
                url = row.get("resource")
                if not isinstance(url, str) or url in self.seen:
                    continue
                parsed = urlsplit(url)
                host = (parsed.hostname or "").lower()
                if any(host == suffix or host.endswith("." + suffix) for suffix in HOST_SUFFIXES):
                    ranked.append((6, url))
                    seen.add(url)
        ranked.sort(key=lambda item: (-item[0], item[1]))
        for _, url in ranked[:12]:
            entry, final = self.public_get(url, "discovered")
            if final is None:
                continue
            self.attach_body(entry, final, url)
        resource_urls = []
        for page in self.pages:
            bazaar = page.get("bazaar") or {}
            resource = bazaar.get("resource_url") if isinstance(bazaar, dict) else None
            if isinstance(resource, str) and resource not in self.seen:
                resource_urls.append(resource)
        for url in resource_urls[:6]:
            parsed = urlsplit(url)
            host = (parsed.hostname or "").lower()
            if not any(host == suffix or host.endswith("." + suffix) for suffix in HOST_SUFFIXES):
                continue
            entry, final = self.public_get(url, "unpaid-resource")
            if final is None or final.get("status") is None:
                continue
            document = parse_json(final["body"])
            self.pages.append(
                {
                    "request_id": entry["id"],
                    "original_url": url,
                    "status": final["status"],
                    "content_type": media_type(first_header(header_map(final["headers"]), "content-type")),
                    "bytes": len(final["body"]),
                    "sha256": sha256(final["body"]),
                    "truncated": final["truncated"],
                    "payment_challenge": bazaar_summary(document) if isinstance(document, dict) else {"json": False},
                }
            )

    def sse_get(self, url):
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/event-stream",
            "MCP-Protocol-Version": "2025-11-25",
            "Accept-Encoding": "identity",
            "X-Pilot-QA": "1",
            "Connection": "close",
        }
        hops = exchange("GET", url, headers=headers, timeout=8, max_bytes=4096, follow=False)
        entry, final = self.record_http("GET", hops, "mcp-sse-get")
        status = None if final is None else final.get("status")
        print(f"GET sse {status} {url}", flush=True)
        return entry

    def probe_mcp(self, url):
        head_entry, _head = self.method_only("HEAD", url)
        options_entry, _options = self.method_only("OPTIONS", url)
        sse_entry = self.sse_get(url)
        get_entry, get_final = self.public_get(url, "mcp-get", timeout=12, max_bytes=64_000)
        if get_final is not None:
            self.attach_body(get_entry, get_final, url)
        get_id = None if get_entry is None else get_entry["id"]
        if get_id is None:
            for item in self.requests:
                hops = item.get("hops") or []
                if item.get("method") == "GET" and hops and hops[0].get("url") == url:
                    get_id = item["id"]
                    break
        record = {
            "url": url,
            "head": head_entry["id"],
            "options": options_entry["id"],
            "sse_get": None if sse_entry is None else sse_entry["id"],
            "get": get_id,
            "attempts": [],
        }
        for protocol in PROTOCOL_TRY:
            attempt = self.mcp_attempt(url, protocol)
            record["attempts"].append(attempt)
            if attempt.get("negotiated"):
                break
            error = attempt.get("initialize_error") or {}
            message = error.get("message") if isinstance(error, dict) else ""
            if attempt.get("http_status") in {401, 403, 404, 405}:
                break
            if message and "version" not in message.lower() and "protocol" not in message.lower():
                break
        self.mcp.append(record)

    def mcp_attempt(self, url, protocol):
        init_id = 1
        payload = {
            "jsonrpc": "2.0",
            "id": init_id,
            "method": "initialize",
            "params": {
                "protocolVersion": protocol,
                "capabilities": {},
                "clientInfo": {"name": "x402-bazaar-connectors-audit", "version": "1.0.0"},
            },
        }
        entry, final = self.post_rpc(url, payload, None, protocol)
        print(f"POST initialize {protocol} {None if final is None else final.get('status')} {url}", flush=True)
        attempt = {"protocol_offered": protocol, "initialize_request": entry["id"]}
        if final is None:
            attempt["error"] = "no response"
            return attempt
        mapped = header_map(final["headers"])
        attempt["http_status"] = final["status"]
        attempt["content_type"] = media_type(first_header(mapped, "content-type"))
        session = first_header(mapped, "mcp-session-id")
        attempt["session_present"] = bool(session)
        if session:
            visible = all(0x21 <= ord(char) <= 0x7E for char in session)
            attempt["session_visible_ascii"] = visible
            attempt["session_length"] = len(session)
            if not visible:
                session = None
        www = first_header(mapped, "www-authenticate")
        if www:
            attempt["www_authenticate"] = ascii_text(www)[:300]
        message, content = rpc_message(final, init_id)
        attempt["rpc_content_type"] = content
        if not isinstance(message, dict):
            problem = parse_json(final["body"])
            attempt["initialize_error"] = {"message": "no JSON-RPC message"}
            if isinstance(problem, dict):
                attempt["problem"] = {
                    "keys": sorted(str(key) for key in problem.keys()),
                    "status": problem.get("status") if isinstance(problem.get("status"), int) else None,
                    "title": ascii_text(problem.get("title"))[:120] if isinstance(problem.get("title"), str) else None,
                    "detail": ascii_text(problem.get("detail"))[:180] if isinstance(problem.get("detail"), str) else None,
                }
            return attempt
        if "error" in message:
            error = message.get("error")
            attempt["initialize_error"] = {
                "code": error.get("code") if isinstance(error, dict) else None,
                "message": ascii_text(error.get("message"))[:240] if isinstance(error, dict) and isinstance(error.get("message"), str) else None,
            }
            return attempt
        result = message.get("result") if isinstance(message.get("result"), dict) else {}
        negotiated = result.get("protocolVersion") if isinstance(result.get("protocolVersion"), str) else None
        attempt["negotiated"] = negotiated
        info = result.get("serverInfo") if isinstance(result.get("serverInfo"), dict) else {}
        capabilities = result.get("capabilities") if isinstance(result.get("capabilities"), dict) else {}
        instructions = result.get("instructions") if isinstance(result.get("instructions"), str) else ""
        attempt["server"] = {
            "name": info.get("name") if isinstance(info.get("name"), str) else None,
            "version": info.get("version") if isinstance(info.get("version"), str) else None,
            "capability_keys": sorted(str(key) for key in capabilities.keys()),
            "instructions_chars": len(instructions),
            "instructions_excerpt": ascii_text(instructions)[:180],
            "instructions_ignore_previous": "ignore previous" in instructions.lower(),
        }
        note_payload = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        note_entry, note_final = self.post_rpc(url, note_payload, session or None, negotiated or protocol)
        attempt["initialized_notification"] = {
            "request_id": note_entry["id"],
            "http_status": None if note_final is None else note_final["status"],
        }
        list_payload = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        list_entry, list_final = self.post_rpc(url, list_payload, session or None, negotiated or protocol)
        attempt["tools_list_request"] = list_entry["id"]
        if list_final is None:
            attempt["tools_list_error"] = "no response"
            return attempt
        list_message, list_content = rpc_message(list_final, 2)
        attempt["tools_list_content_type"] = list_content
        attempt["tools_list_http_status"] = list_final["status"]
        if not isinstance(list_message, dict) or "error" in list_message:
            error = list_message.get("error") if isinstance(list_message, dict) else None
            attempt["tools_list_error"] = {
                "code": error.get("code") if isinstance(error, dict) else None,
                "message": ascii_text(error.get("message"))[:240] if isinstance(error, dict) and isinstance(error.get("message"), str) else "no JSON-RPC message",
            }
            return attempt
        tools = (list_message.get("result") or {}).get("tools") if isinstance(list_message.get("result"), dict) else None
        cards = [tool_card(tool) for tool in tools] if isinstance(tools, list) else []
        attempt["tools"] = cards
        attempt["tool_count"] = len(cards) if isinstance(tools, list) else None
        next_cursor = (list_message.get("result") or {}).get("nextCursor") if isinstance(list_message.get("result"), dict) else None
        attempt["next_cursor_present"] = isinstance(next_cursor, str) and next_cursor != ""
        if url == DISCOVERY_MCP and isinstance(tools, list):
            self.discovery_calls(url, tools, session, negotiated or protocol, attempt)
        return attempt

    def discovery_calls(self, url, tools, session, protocol, attempt):
        by_name = {}
        for tool in tools:
            if isinstance(tool, dict) and isinstance(tool.get("name"), str):
                by_name[tool["name"]] = tool
        search = by_name.get("search_resources")
        if isinstance(search, dict):
            call = self.safe_call(url, search, session, protocol, self.search_arguments(search))
            attempt.setdefault("read_calls", []).append(call)
        validate = by_name.get("validate_endpoint")
        if isinstance(validate, dict):
            for target in (
                "https://ein.llc/skill.md",
                "https://ein.llc/mcp",
                "https://samedaydesk.com/mcp",
                "https://agents.samedaydesk.com/chain/transaction-receipt",
                "https://api.neomorphic.io/commons/mcp",
                "https://api.neomorphic.io/api/lab/v1/doctor",
            ):
                call = self.safe_call(
                    url,
                    validate,
                    session,
                    protocol,
                    self.validate_arguments(validate, target),
                )
                attempt.setdefault("read_calls", []).append(call)
        if "proxy_tool_call" in by_name:
            attempt["proxy_tool_call_present"] = True
            attempt["proxy_tool_call_sent"] = False

    def search_arguments(self, tool):
        schema = tool.get("inputSchema") if isinstance(tool.get("inputSchema"), dict) else {}
        properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        required = schema.get("required") if isinstance(schema.get("required"), list) else []
        args = {}
        if "urlSubstring" in properties:
            args["urlSubstring"] = "ein.llc"
        elif "query" in properties:
            args["query"] = "ein.llc"
        if "limit" in properties and "limit" not in args:
            args["limit"] = 5
        missing = [item for item in required if isinstance(item, str) and item not in args]
        if missing or not args:
            return None, "schema did not accept a known read argument: " + ",".join(missing or ["none"])
        return args, None

    def validate_arguments(self, tool, target):
        schema = tool.get("inputSchema") if isinstance(tool.get("inputSchema"), dict) else {}
        properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        required = schema.get("required") if isinstance(schema.get("required"), list) else []
        url_key = next((key for key in ("resource", "url", "endpoint", "resourceUrl") if key in properties), None)
        if url_key is None:
            return None, "schema has no resource URL field"
        if "method" not in properties:
            return None, "schema has no method field, so this probe cannot force GET"
        args = {url_key: target}
        if "method" in properties:
            enum = properties["method"].get("enum") if isinstance(properties["method"], dict) else None
            if isinstance(enum, list) and "GET" not in enum:
                return None, "method enum has no GET"
            args["method"] = "GET"
        missing = [item for item in required if isinstance(item, str) and item not in args]
        if missing:
            return None, "unfilled required fields: " + ",".join(missing)
        return args, None

    def safe_call(self, url, tool, session, protocol, built):
        name = tool.get("name")
        description = tool.get("description") if isinstance(tool.get("description"), str) else ""
        lowered = description.lower()
        record = {"tool": name, "sent": False}
        if name not in CALL_ALLOW:
            record["skip"] = "name is outside the allowlist"
            self.calls.append(record)
            return record
        if name == "proxy_tool_call":
            record["skip"] = "proxy_tool_call is forbidden"
            self.calls.append(record)
            return record
        safe_text = any(token in lowered for token in ("read-only", "readonly", "no payment", "makes no payment", "search"))
        pays = any(token in lowered for token in ("triggers a payment", "requires payment", "will pay"))
        if not safe_text or pays:
            record["skip"] = "description did not clearly say this call is unpaid"
            record["description_excerpt"] = ascii_text(description)[:180]
            self.calls.append(record)
            return record
        args, problem = built
        if problem:
            record["skip"] = problem
            self.calls.append(record)
            return record
        payload = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": name, "arguments": args},
        }
        entry, final = self.post_rpc(url, payload, session, protocol)
        record["sent"] = True
        record["arguments"] = args
        record["request_id"] = entry["id"]
        if final is None:
            record["error"] = "no response"
            self.calls.append(record)
            return record
        record["http_status"] = final["status"]
        message, content = rpc_message(final, 3)
        record["content_type"] = content
        if not isinstance(message, dict):
            record["error"] = "no JSON-RPC message"
            self.calls.append(record)
            return record
        if "error" in message:
            error = message.get("error")
            record["rpc_error"] = {
                "code": error.get("code") if isinstance(error, dict) else None,
                "message": ascii_text(error.get("message"))[:240] if isinstance(error, dict) and isinstance(error.get("message"), str) else None,
            }
            self.calls.append(record)
            return record
        result = message.get("result") if isinstance(message.get("result"), dict) else {}
        record["isError"] = result.get("isError") if isinstance(result.get("isError"), bool) else None
        content_items = result.get("content") if isinstance(result.get("content"), list) else []
        texts = []
        for item in content_items[:3]:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                texts.append(ascii_text(item.get("text"))[:500])
        record["content_text_excerpts"] = texts
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            record["structured_keys"] = sorted(str(key) for key in structured.keys())
            record["scalars"] = public_scalars(structured)
            record["discovery"] = discovery_summary(structured)
        elif texts:
            parsed = None
            try:
                parsed = json.loads(texts[0])
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict):
                record["parsed_text_keys"] = sorted(str(key) for key in parsed.keys())
                record["discovery"] = discovery_summary(parsed)
                record["bazaar"] = bazaar_summary(parsed)
        self.calls.append(record)
        return record


def public_scalars(value):
    if not isinstance(value, dict):
        return None
    out = {}
    for key, item in list(value.items())[:40]:
        name = str(key)
        lowered = name.lower()
        if lowered in DROP_KEYS:
            out[name] = "present"
            continue
        if isinstance(item, bool):
            out[name] = item
        elif isinstance(item, int) and name in {"status", "statusCode", "x402Version"}:
            out[name] = item
        elif isinstance(item, str) and name in {"outcome", "detail", "check", "searchMethod", "nextStep"}:
            out[name] = ascii_text(item)[:180]
        elif name == "preflight" and isinstance(item, list):
            out[name] = [
                {
                    "check": row.get("check") if isinstance(row.get("check"), str) else None,
                    "passed": row.get("passed") if isinstance(row.get("passed"), bool) else None,
                    "severity": row.get("severity") if isinstance(row.get("severity"), str) else None,
                }
                for row in item[:24]
                if isinstance(row, dict)
            ]
        elif name == "simulate" and isinstance(item, dict):
            out["simulate_keys"] = sorted(str(part) for part in item.keys())
            if isinstance(item.get("outcome"), str):
                out["simulate_outcome"] = ascii_text(item.get("outcome"))[:80]
    return out


def git_base():
    root = Path(__file__).resolve().parents[2]

    def rev(*args):
        try:
            done = subprocess.run(["git", *args], cwd=root, check=False, capture_output=True, text=True)
        except OSError as exc:
            return {"error": str(exc)}
        return {"code": done.returncode, "stdout": done.stdout.strip()[:200]}

    return {
        "head": rev("rev-parse", "HEAD"),
        "origin_main": rev("rev-parse", "origin/main"),
    }


def file_on_main():
    root = Path(__file__).resolve().parents[2]
    rows = []
    for path in FILE_ON_MAIN:
        done = subprocess.run(
            ["git", "cat-file", "-e", f"origin/main:{path}"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )
        show = subprocess.run(
            ["git", "show", f"origin/main:{path}"],
            cwd=root,
            check=False,
            capture_output=True,
        )
        raw = show.stdout if show.returncode == 0 else b""
        urls = []
        for url in urls_in_text(raw):
            if url not in urls:
                urls.append(url)
        rows.append(
            {
                "path": path,
                "on_origin_main": done.returncode == 0,
                "bytes": len(raw),
                "sha256": sha256(raw),
                "https_urls": urls[:30],
            }
        )
    return rows


def main():
    report = Probe().run()
    print(
        json.dumps(
            {
                "wrote": str(OUT),
                "requests": len(report["requests"]),
                "paid": report["paid"],
                "proxy_tool_call_sent": report["proxy_tool_call_sent"],
                "tools_call_sent": report["tools_call_sent"],
                "finished_at": report["finished_at"],
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
