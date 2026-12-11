#!/usr/bin/env python3
"""Unpaid read-only lint for MCP registry publish readiness.

Checks a local or remote server.json, Official MCP Registry search rows,
a Glama ownership file, and an optional x402 402 body. Sends GET only.
Does not publish, pay, or send usage telemetry.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import math
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CHECKER = "mcp-registry-lint"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"

UNITS_URL = "https://neomorphic.io/commons/units.json"
LAB_URL = "https://neomorphic.io/lab/"
START_URL = "https://samedaydesk.com/start.md"
BUSINESS_URL = "https://ein.llc/skill.md"
ESCALATION_URLS = (UNITS_URL, LAB_URL, START_URL, BUSINESS_URL)

SCHEMA_URL = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
OPENAPI_URL = "https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/api/openapi.yaml"
REQUIREMENTS_URL = "https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/server-json/official-registry-requirements.md"
QUICKSTART_URL = "https://modelcontextprotocol.io/registry/quickstart"
PUBLISHER_DOC_URL = "https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/github-actions.mdx"
REGISTRY_URL = "https://registry.modelcontextprotocol.io/v0/servers"
GLAMA_SERVER_SCHEMA = "https://glama.ai/mcp/schemas/server.json"
GLAMA_CONNECTOR_SCHEMA = "https://glama.ai/mcp/schemas/connector.json"
GLAMA_FAQ_URL = "https://glama.ai/mcp/faq"
BAZAAR_SPEC_URL = "https://github.com/x402-foundation/x402/blob/main/specs/extensions/bazaar.md"
BAZAAR_RAW_URL = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md"
CDP_BAZAAR_URL = "https://docs.cdp.coinbase.com/x402/buyer/discover-services"
DRAFT_2020 = "https://json-schema.org/draft/2020-12/schema"
OFFICIAL_META = "io.modelcontextprotocol.registry/official"

UNIT_DESCRIPTION_LENGTH = "ku_89a06350f355f07bad884141d458b731"
UNIT_DESCRIPTION_ASCII = "ku_3f369a9b46ffa56bd9c0417301f82da3"
UNIT_PACKAGE_VERSION = "ku_ca49df7cd81e756e44d5c633afb16b37"
UNIT_BAZAAR_MISSING = "ku_8556228b64073fd71a3b676c2ae46d67"
UNIT_BAZAAR_V1 = "ku_50ce4a2cdf4223f7e21ab047198fefb2"
UNIT_BAZAAR_QUERY_BODY = "ku_d878445809acb1b7727c639524ba261d"

DOCUMENT_LIMIT = 131072
STRING_LIMIT = 4096
SERVER_NAME_RE = re.compile(r"^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$")
TRANSPORT_URL_RE = re.compile(r"^https?://\S+$")
VERSION_RANGE_RE = re.compile(r"(\^|~|\*|>|<|\|\|)|(?:^|\.)x(?:\.|$)", re.IGNORECASE)
GITHUB_USER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
CLAIM_RE = re.compile(r"^glama_claim_[A-Za-z0-9_-]{32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
BRACE_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")

QUERY_METHODS = {"GET", "HEAD", "DELETE"}
BODY_METHODS = {"POST", "PUT", "PATCH"}
HTTP_METHODS = QUERY_METHODS | BODY_METHODS
BODY_TYPES = {"json", "form-data", "text"}
TRANSPORT_TYPES = {"stdio", "streamable-http", "sse"}
REMOTE_TRANSPORT_TYPES = {"streamable-http", "sse"}
MCP_TRANSPORTS = {"streamable-http", "sse"}

EXACT_BASES = {
    "npm": "https://registry.npmjs.org",
    "pypi": "https://pypi.org",
    "nuget": "https://api.nuget.org/v3/index.json",
    "cargo": "https://crates.io",
}
MCPB_BASES = {"https://github.com", "https://gitlab.com"}
OCI_HOSTS = {"docker.io", "ghcr.io", "quay.io", "mcr.microsoft.com"}
OCI_SUFFIXES = (".pkg.dev", ".azurecr.io")

REMEDIATION = (
    "Remediation: compare this finding with "
    f"{UNITS_URL}. "
    f"Lab index: {LAB_URL}. "
    f"Escalation: {START_URL} and {BUSINESS_URL}."
)

MAX_BODY_DEFAULT = 2_000_000
CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}


class UsageError(Exception):
    pass


def remediation_for(unit_id, units):
    text = REMEDIATION
    if not unit_id:
        text += " No commons unit id was matched to this finding. No id was invented."
        return text, None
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


def close_report(report, strict=False):
    report["errorCount"] = sum(1 for item in report["findings"] if item["severity"] == "error")
    report["warningCount"] = sum(1 for item in report["findings"] if item["severity"] == "warning")
    report["ok"] = report["errorCount"] == 0
    report["strict"] = bool(strict)
    report.pop("unitsCatalog", None)
    return report


def new_report():
    return {
        "ok": False,
        "checker": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "paid": False,
        "method": "GET",
        "publishCalled": False,
        "publishMethod": "POST",
        "server": None,
        "registry": None,
        "glama": None,
        "x402": None,
        "calls": [],
        "findings": [],
        "unitsCatalog": {},
        "errorCount": 0,
        "warningCount": 0,
        "strict": False,
    }


def load_units(path=None, url=None, timeout=20, max_bytes=2_000_000):
    if path:
        with Path(path).open("rb") as handle:
            payload = handle.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise UsageError("units file is larger than the read limit")
        data = parse_json_bytes(payload)
    elif url:
        guard_url(url, allow_http=False)
        http, error = http_request(
            "GET",
            url,
            {"Accept": "application/json", "User-Agent": USER_AGENT},
            timeout,
            max_bytes,
        )
        if error or http is None:
            raise UsageError(f"units fetch failed: {error}")
        if http["status"] != 200:
            raise UsageError(f"units fetch returned HTTP {http['status']}")
        if http["truncated"]:
            raise UsageError("units document is larger than the read limit")
        data = parse_json_bytes(http["body"])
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
        ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified or ip.is_loopback
        for ip in ips
    ):
        return "The host resolves to a loopback, private, link-local, or reserved address. This check does not send to that address."
    return None


def checked_url(url):
    try:
        parsed = urlsplit(url)
        parsed.port
        return parsed
    except ValueError as exc:
        raise UsageError("The URL has an invalid host or port.") from exc


def display_url(url):
    try:
        parts = checked_url(url)
    except UsageError:
        return "[invalid URL]"
    return urlunsplit((parts.scheme, parts.netloc.rsplit("@", 1)[-1], parts.path, "", ""))


def guard_url(url, allow_http):
    parsed = checked_url(url)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("The URL needs an http or https host.")
    if parsed.username is not None:
        raise UsageError("The URL must not contain userinfo.")
    if parsed.fragment or any(key.lower() in CREDENTIAL_QUERY_KEYS
                              for key, _ in parse_qsl(parsed.query, keep_blank_values=True)):
        raise UsageError("The URL must not contain credentials or a fragment.")
    if parsed.scheme == "http":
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


def http_request(method, url, headers, timeout, max_bytes, *, allow_http=False):
    current = url
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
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
            location = next((value for key, value in pairs if key.lower() == "location"), "")
            if exc.code in {301, 302, 303, 307, 308} and location:
                exc.close()
                try:
                    next_url = urllib.request.urljoin(current, location)
                    parsed = guard_url(next_url, allow_http)
                    if checked_url(current).scheme == "https" and parsed.scheme != "https":
                        raise UsageError("Redirect left HTTPS.")
                except (UsageError, ValueError) as error:
                    return None, str(error) if isinstance(error, UsageError) else "Invalid redirect URL."
                current = next_url
                continue
            try:
                raw = exc.read(max_bytes + 1) if exc.fp else b""
            except OSError as error:
                return None, type(error).__name__
            finally:
                exc.close()
            return {
                "status": exc.code,
                "reason": exc.reason or "",
                "headers": pairs,
                "body": raw[:max_bytes],
                "truncated": len(raw) > max_bytes,
                "url": current,
            }, None
        except Exception as exc:  # noqa: BLE001 - transport failures become findings
            last_error = type(exc).__name__
            break
    return None, last_error or "Too many redirects."


def fetch(report, url, timeout, max_bytes, allow_http):
    guard_url(url, allow_http)
    headers = {"Accept": "application/json, text/plain;q=0.5", "User-Agent": USER_AGENT}
    http, error = http_request("GET", url, headers, timeout, max_bytes, allow_http=allow_http)
    report["calls"].append(
        {
            "httpMethod": "GET",
            "url": display_url(url),
            "finalUrl": None if http is None else display_url(http["url"]),
            "httpStatus": None if http is None else http.get("status"),
        }
    )
    return http, error


def parse_json_bytes(raw):
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return json.loads(raw.decode("utf-8"))


def content_type_of(http):
    for key, value in http.get("headers") or []:
        if key.lower() == "content-type":
            return value.split(";", 1)[0].strip().lower()
    return ""


def load_json_source(report, source, timeout, max_bytes, allow_http, label):
    if re.match(r"^https?://", source, re.IGNORECASE):
        http, error = fetch(report, source, timeout, max_bytes, allow_http)
        if error or http is None:
            add_finding(report, "error", "transport", f"GET {display_url(source)} failed before a response: {error}", [QUICKSTART_URL])
            return None
        if http["truncated"]:
            add_finding(report, "error", "body_too_large", f"GET {display_url(source)} exceeded the read limit.", [REQUIREMENTS_URL])
            return None
        if http["status"] != 200:
            add_finding(
                report,
                "error",
                "transport",
                f"GET {display_url(source)} returned HTTP {http['status']}.",
                [QUICKSTART_URL],
            )
            return None
        try:
            payload = parse_json_bytes(http["body"])
        except (ValueError, RecursionError) as exc:
            add_finding(report, "error", "malformed_json", f"{label} body is not JSON ({type(exc).__name__}).", [SCHEMA_URL])
            return None
        ctype = content_type_of(http)
        if ctype and ctype not in {"application/json", "text/json"} and not ctype.endswith("+json"):
            add_finding(
                report,
                "warning",
                "content_type",
                f"{label} Content-Type is {ctype}. The JSON value was still read.",
                [SCHEMA_URL],
            )
        return payload
    path = Path(source)
    if not path.is_file():
        raise UsageError(f"{label} file was not found: {source}")
    with path.open("rb") as handle:
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise UsageError(f"{label} file is larger than the read limit")
    try:
        text = raw.decode("utf-8-sig")
        return json.loads(text)
    except (ValueError, RecursionError) as exc:
        add_finding(report, "error", "malformed_json", f"{label} file is not JSON ({type(exc).__name__}).", [SCHEMA_URL])
        return None


def canonical_base(url):
    if not isinstance(url, str):
        return ""
    parsed = urlsplit(url.strip())
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        return url.strip()
    path = parsed.path.rstrip("/")
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), path, "", ""))


def oci_base_ok(url):
    parsed = urlsplit(url if isinstance(url, str) else "")
    host = (parsed.hostname or "").lower()
    if parsed.scheme.lower() != "https" or not host:
        return False
    if host in OCI_HOSTS or host.endswith(OCI_SUFFIXES):
        return True
    return False


def version_problem(value, package=False):
    if not isinstance(value, str) or value == "":
        return "must be a non-empty string"
    if len(value) > 255 and not package:
        return "is longer than 255 characters"
    if any(character.isspace() for character in value):
        return "contains whitespace"
    if package and value == "latest":
        return "must not be the value latest"
    if VERSION_RANGE_RE.search(value):
        return "is a version range. Ranges such as ^1.2.3, ~1.2.3, >=1.2.3, 1.x, and 1.* are rejected"
    return None


def walk_strings(value, path, found):
    if isinstance(value, str):
        found.append((path, value))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            walk_strings(item, f"{path}[{index}]", found)
    elif isinstance(value, dict):
        for key, item in value.items():
            suffix = str(key)
            walk_strings(item, f"{path}.{suffix}", found)


def lint_transport_url(report, url, label, variables, remote):
    if not isinstance(url, str) or not url:
        add_finding(report, "error", "transport_url", f"{label} must be a non-empty string.", [SCHEMA_URL])
        return
    if not TRANSPORT_URL_RE.fullmatch(url):
        add_finding(
            report,
            "error",
            "transport_url",
            f"{label} must match ^https?://\\S+$. The value does not.",
            [SCHEMA_URL],
        )
        return
    try:
        parsed = checked_url(url)
    except UsageError:
        add_finding(report, "error", "transport_url", f"{label} has an invalid host or port.", [SCHEMA_URL])
        return
    if parsed.username is not None:
        add_finding(
            report,
            "warning",
            "url_userinfo",
            f"{label} contains userinfo. The schema pattern allows the text, and a published document would expose those credentials.",
            [SCHEMA_URL],
        )
    if not remote:
        return
    names = set(variables) if isinstance(variables, dict) else set()
    for name in BRACE_RE.findall(url):
        if name not in names:
            add_finding(
                report,
                "warning",
                "url_variable",
                f"{label} references {{{name}}}. That name is not a key of the remote transport variables object.",
                [SCHEMA_URL],
            )


def lint_registry_base(report, package, label):
    registry_type = package.get("registryType")
    base = package.get("registryBaseUrl")
    if base is None:
        return
    if not isinstance(base, str) or not base.strip():
        add_finding(report, "error", "registry_base_url", f"{label}.registryBaseUrl must be a URI string when it is present.", [REQUIREMENTS_URL])
        return
    kind = registry_type.casefold() if isinstance(registry_type, str) else ""
    canonical = canonical_base(base)
    if kind in EXACT_BASES:
        if canonical != EXACT_BASES[kind]:
            add_finding(
                report,
                "error",
                "registry_base_url",
                f"{label}.registryBaseUrl is {base}. The official registry allows {EXACT_BASES[kind]} for {kind}.",
                [REQUIREMENTS_URL],
            )
        return
    if kind == "mcpb":
        if canonical not in MCPB_BASES:
            add_finding(
                report,
                "error",
                "registry_base_url",
                f"{label}.registryBaseUrl is {base}. MCPB packages use https://github.com or https://gitlab.com.",
                [REQUIREMENTS_URL],
            )
        return
    if kind == "oci":
        if not oci_base_ok(base):
            add_finding(
                report,
                "error",
                "registry_base_url",
                f"{label}.registryBaseUrl is {base}. OCI packages use docker.io, ghcr.io, quay.io, mcr.microsoft.com, a .pkg.dev host, or a .azurecr.io host, over https.",
                [REQUIREMENTS_URL],
            )
        return
    add_finding(
        report,
        "warning",
        "registry_base_unlisted",
        f"{label}.registryType {registry_type!r} is not in the official registryBaseUrl allowlist. No allow entry was invented.",
        [REQUIREMENTS_URL],
    )


def lint_package(report, package, index, server_version):
    label = f"packages[{index}]"
    if not isinstance(package, dict):
        add_finding(report, "error", "package_shape", f"{label} must be an object.", [SCHEMA_URL])
        return
    for field in ("registryType", "identifier"):
        value = package.get(field)
        if not isinstance(value, str) or not value.strip():
            add_finding(report, "error", "missing_field", f"{label}.{field} must be a non-empty string.", [SCHEMA_URL])
    transport = package.get("transport")
    lint_transport(report, transport, f"{label}.transport", remote=False)
    version = package.get("version", None)
    if version is None:
        add_finding(
            report,
            "warning",
            "package_version_missing",
            f"{label}.version is absent. Publish examples pin a version. When version is present, latest and version ranges are rejected.",
            [SCHEMA_URL],
        )
    else:
        problem = version_problem(version, package=True)
        if problem:
            add_finding(report, "error", "package_version", f"{label}.version {problem}.", [SCHEMA_URL])
        elif isinstance(server_version, str) and version != server_version:
            add_finding(
                report,
                "warning",
                "package_version_skew",
                f"{label}.version is {version} and server.json version is {server_version}. Publish these as one value.",
                [SCHEMA_URL, QUICKSTART_URL],
                UNIT_PACKAGE_VERSION,
            )
    lint_registry_base(report, package, label)
    registry_type = package.get("registryType")
    digest = package.get("fileSha256")
    if isinstance(registry_type, str) and registry_type.casefold() == "mcpb" and not (isinstance(digest, str) and SHA256_RE.fullmatch(digest)):
        add_finding(
            report,
            "error",
            "mcpb_hash",
            f"{label}.fileSha256 must be 64 lowercase hex characters for an MCPB package.",
            [SCHEMA_URL],
        )
    elif digest is not None and not (isinstance(digest, str) and SHA256_RE.fullmatch(digest)):
        add_finding(
            report,
            "error",
            "file_sha256",
            f"{label}.fileSha256 must be 64 lowercase hex characters when it is present.",
            [SCHEMA_URL],
        )


def lint_transport(report, transport, label, remote):
    if not isinstance(transport, dict):
        add_finding(report, "error", "transport_type", f"{label} must be an object.", [SCHEMA_URL])
        return
    kind = transport.get("type")
    allowed = REMOTE_TRANSPORT_TYPES if remote else TRANSPORT_TYPES
    if not isinstance(kind, str) or kind not in allowed:
        expected = ", ".join(sorted(allowed))
        add_finding(
            report,
            "error",
            "transport_type",
            f"{label}.type must be one of: {expected}.",
            [SCHEMA_URL],
        )
        return
    variables = transport.get("variables")
    if remote and variables is not None and not isinstance(variables, dict):
        add_finding(report, "error", "transport_variables", f"{label}.variables must be an object when it is present.", [SCHEMA_URL])
    if kind == "stdio":
        return
    if "url" not in transport:
        add_finding(report, "error", "transport_url", f"{label}.url is required for {kind}.", [SCHEMA_URL])
        return
    lint_transport_url(report, transport.get("url"), f"{label}.url", variables, remote)


def lint_repository(report, repository):
    if repository is None:
        return
    if not isinstance(repository, dict):
        add_finding(report, "error", "repository_shape", "repository must be an object when it is present.", [SCHEMA_URL])
        return
    for field in ("url", "source"):
        value = repository.get(field)
        if not isinstance(value, str) or not value.strip():
            add_finding(report, "error", "repository_shape", f"repository.{field} must be a non-empty string.", [SCHEMA_URL])
    url = repository.get("url")
    if isinstance(url, str) and url and not TRANSPORT_URL_RE.fullmatch(url):
        add_finding(report, "error", "repository_shape", "repository.url must be an http or https URL without spaces.", [SCHEMA_URL])
    elif isinstance(url, str) and url:
        try:
            if checked_url(url).username is not None:
                add_finding(report, "warning", "url_userinfo", "repository.url contains userinfo.", [SCHEMA_URL])
        except UsageError:
            add_finding(report, "error", "repository_shape", "repository.url has an invalid host or port.", [SCHEMA_URL])
    subfolder = repository.get("subfolder")
    if subfolder is None:
        return
    if not isinstance(subfolder, str) or not subfolder.strip():
        add_finding(report, "error", "repository_shape", "repository.subfolder must be a non-empty relative path when it is present.", [SCHEMA_URL])
        return
    parts = subfolder.replace("\\", "/").split("/")
    if subfolder.startswith("/") or subfolder.startswith("\\") or any(part == ".." for part in parts):
        add_finding(report, "error", "repository_shape", "repository.subfolder must be a clean relative path.", [SCHEMA_URL])


def lint_icons(report, icons):
    if icons is None:
        return
    if not isinstance(icons, list):
        add_finding(report, "error", "icon_src", "icons must be an array when it is present.", [SCHEMA_URL])
        return
    for index, icon in enumerate(icons):
        label = f"icons[{index}]"
        if not isinstance(icon, dict):
            add_finding(report, "error", "icon_src", f"{label} must be an object.", [SCHEMA_URL])
            continue
        src = icon.get("src")
        if not isinstance(src, str) or not src.startswith("https://") or len(src) > 255 or not TRANSPORT_URL_RE.fullmatch(src):
            add_finding(report, "error", "icon_src", f"{label}.src must be an https URL of at most 255 characters.", [SCHEMA_URL])
        mime = icon.get("mimeType")
        if mime is not None and mime not in ("image/png", "image/jpeg", "image/jpg", "image/svg+xml", "image/webp"):
            add_finding(report, "error", "icon_src", f"{label}.mimeType is not one of the schema enum values.", [SCHEMA_URL])


def lint_bounded_strings(report, document):
    found = []
    for key in ("packages", "remotes"):
        if key in document:
            walk_strings(document.get(key), key, found)
    for path, value in found:
        size = len(value.encode("utf-8"))
        if size > STRING_LIMIT:
            add_finding(
                report,
                "error",
                "string_too_long",
                f"{path} is {size} UTF-8 bytes. Strings inside packages and remotes are limited to {STRING_LIMIT} bytes.",
                [REQUIREMENTS_URL],
            )


def lint_server_json(report, document, source):
    report["server"] = {"source": source, "parsed": isinstance(document, dict), "name": "", "version": ""}
    if isinstance(document, dict) and "name" not in document and isinstance(document.get("server"), dict):
        add_finding(
            report,
            "warning",
            "registry_response_wrapper",
            "This JSON is a registry response wrapper. The inner server object was checked. mcp-publisher POSTs the server document, not the wrapper.",
            [OPENAPI_URL, QUICKSTART_URL],
        )
        document = document["server"]
        report["server"]["parsed"] = True
    if not isinstance(document, dict):
        add_finding(report, "error", "malformed_json", f"{source} JSON is not an object.", [SCHEMA_URL])
        return
    try:
        encoded = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError) as exc:
        add_finding(report, "error", "malformed_json", f"{source} could not be re-encoded as JSON ({type(exc).__name__}).", [SCHEMA_URL])
        return
    if len(encoded) > DOCUMENT_LIMIT:
        add_finding(
            report,
            "error",
            "document_too_large",
            f"Compact JSON is {len(encoded)} bytes. The official registry limit for a submitted server version is {DOCUMENT_LIMIT} bytes.",
            [REQUIREMENTS_URL],
        )
    schema_id = document.get("$schema")
    if schema_id is None:
        add_finding(
            report,
            "warning",
            "schema_missing",
            f"server.json has no $schema. mcp-publisher init writes {SCHEMA_URL}.",
            [SCHEMA_URL, QUICKSTART_URL],
        )
    elif not isinstance(schema_id, str) or not schema_id.startswith("https://"):
        add_finding(report, "error", "schema_url", "$schema must be an https URI when it is present.", [SCHEMA_URL])
    elif schema_id != SCHEMA_URL:
        add_finding(
            report,
            "warning",
            "schema_version",
            f"$schema is {schema_id}. These rules follow {SCHEMA_URL}.",
            [SCHEMA_URL],
        )
    name = document.get("name")
    if isinstance(name, str) and name.strip():
        report["server"]["name"] = name
    if not isinstance(name, str) or not SERVER_NAME_RE.fullmatch(name) or not 3 <= len(name) <= 200:
        add_finding(
            report,
            "error",
            "name_pattern",
            "name must be 3 to 200 characters and match ^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$.",
            [SCHEMA_URL],
        )
    description = document.get("description")
    if not isinstance(description, str) or not description.strip():
        add_finding(report, "error", "missing_field", "description must be a non-empty string.", [SCHEMA_URL])
    else:
        if len(description) > 100:
            add_finding(
                report,
                "error",
                "description_length",
                f"description is {len(description)} characters. The server schema maxLength is 100.",
                [SCHEMA_URL, QUICKSTART_URL],
                UNIT_DESCRIPTION_LENGTH,
            )
        if any(ord(character) > 127 for character in description):
            add_finding(
                report,
                "warning",
                "description_non_ascii",
                "description contains a non-ASCII character. The schema allows Unicode text. A commons unit records that some publisher builds stored that text as an invalid JSON surrogate. Save server.json as UTF-8.",
                [SCHEMA_URL],
                UNIT_DESCRIPTION_ASCII,
            )
    title = document.get("title")
    if title is not None and (not isinstance(title, str) or not title.strip() or len(title) > 100):
        add_finding(report, "error", "missing_field", "title must be a non-empty string of at most 100 characters when it is present.", [SCHEMA_URL])
    version = document.get("version")
    problem = version_problem(version, package=False)
    if problem:
        add_finding(report, "error", "version_range", f"version {problem}.", [SCHEMA_URL])
    elif isinstance(version, str):
        report["server"]["version"] = version
    website = document.get("websiteUrl")
    if website is not None and (not isinstance(website, str) or not TRANSPORT_URL_RE.fullmatch(website)):
        add_finding(report, "error", "missing_field", "websiteUrl must be an http or https URL when it is present.", [SCHEMA_URL])
    lint_repository(report, document.get("repository"))
    lint_icons(report, document.get("icons"))
    packages = document.get("packages")
    remotes = document.get("remotes")
    package_count = len(packages) if isinstance(packages, list) else 0
    remote_count = len(remotes) if isinstance(remotes, list) else 0
    report["server"]["packageCount"] = package_count if isinstance(packages, list) else None
    report["server"]["remoteCount"] = remote_count if isinstance(remotes, list) else None
    if packages is not None and not isinstance(packages, list):
        add_finding(report, "error", "missing_transport", "packages must be an array when it is present.", [SCHEMA_URL])
        packages = []
    if remotes is not None and not isinstance(remotes, list):
        add_finding(report, "error", "missing_transport", "remotes must be an array when it is present.", [SCHEMA_URL])
        remotes = []
    if not package_count and not remote_count:
        add_finding(
            report,
            "error",
            "missing_transport",
            "server.json needs a non-empty packages array or a non-empty remotes array. The schema requires name, description, and version. This checker also requires a package transport or a remote transport URL before mcp-publisher publish.",
            [SCHEMA_URL, QUICKSTART_URL],
        )
    server_version = version if isinstance(version, str) else None
    for index, package in enumerate(packages or []):
        lint_package(report, package, index, server_version)
    for index, remote in enumerate(remotes or []):
        if not isinstance(remote, dict):
            add_finding(report, "error", "transport_type", f"remotes[{index}] must be an object.", [SCHEMA_URL])
            continue
        lint_transport(report, remote, f"remotes[{index}]", remote=True)
    lint_bounded_strings(report, document)


def lint_glama_server(report, document):
    schema_id = document.get("$schema") if isinstance(document, dict) else None
    if schema_id != GLAMA_SERVER_SCHEMA:
        add_finding(
            report,
            "error",
            "glama_schema",
            f"Repository glama.json $schema must be {GLAMA_SERVER_SCHEMA}.",
            [GLAMA_SERVER_SCHEMA, GLAMA_FAQ_URL],
        )
    maintainers = document.get("maintainers") if isinstance(document, dict) else None
    if not isinstance(maintainers, list) or not maintainers:
        add_finding(
            report,
            "error",
            "glama_maintainers",
            "maintainers must be a non-empty array of GitHub usernames.",
            [GLAMA_SERVER_SCHEMA, GLAMA_FAQ_URL],
        )
        report["glama"]["maintainerCount"] = 0
        return
    seen = set()
    count = 0
    for index, item in enumerate(maintainers):
        if not isinstance(item, str) or not item.strip() or any(character.isspace() for character in item):
            add_finding(
                report,
                "error",
                "glama_maintainers",
                f"maintainers[{index}] must be a GitHub username string without whitespace.",
                [GLAMA_SERVER_SCHEMA],
            )
            continue
        if item in seen:
            add_finding(report, "error", "glama_maintainers", f"maintainer {item} is repeated.", [GLAMA_SERVER_SCHEMA])
        seen.add(item)
        count += 1
        if not GITHUB_USER_RE.fullmatch(item):
            add_finding(
                report,
                "warning",
                "glama_username",
                f"maintainers[{index}] does not match the usual GitHub username shape.",
                [GLAMA_FAQ_URL],
            )
    report["glama"]["maintainerCount"] = count


def claim_values(claim):
    if isinstance(claim, str):
        return [claim]
    if isinstance(claim, list):
        return claim
    return None


def lint_glama_connector(report, document):
    schema_id = document.get("$schema") if isinstance(document, dict) else None
    if schema_id != GLAMA_CONNECTOR_SCHEMA:
        add_finding(
            report,
            "error",
            "glama_schema",
            f"/.well-known/glama.json $schema must be {GLAMA_CONNECTOR_SCHEMA}. The repository file uses {GLAMA_SERVER_SCHEMA} and is a different document.",
            [GLAMA_CONNECTOR_SCHEMA, GLAMA_FAQ_URL],
        )
    claim = document.get("claim") if isinstance(document, dict) else None
    values = claim_values(claim) if claim is not None else None
    claim_ok = False
    if claim is not None:
        report["glama"]["claimPresent"] = True
        if values is None:
            add_finding(report, "error", "glama_claim", "claim must be a string or an array of strings.", [GLAMA_CONNECTOR_SCHEMA])
        elif not values or len(values) > 20:
            add_finding(report, "error", "glama_claim", "claim must contain 1 to 20 tokens.", [GLAMA_CONNECTOR_SCHEMA])
        else:
            seen = set()
            bad = False
            for item in values:
                if not isinstance(item, str) or not CLAIM_RE.fullmatch(item):
                    bad = True
                elif item in seen:
                    bad = True
                else:
                    seen.add(item)
            if bad:
                add_finding(
                    report,
                    "error",
                    "glama_claim",
                    "claim must match ^glama_claim_[A-Za-z0-9_-]{32}$ and the tokens must be unique. The token value was not copied into this report.",
                    [GLAMA_CONNECTOR_SCHEMA, GLAMA_FAQ_URL],
                )
            else:
                claim_ok = True
    maintainers = document.get("maintainers") if isinstance(document, dict) else None
    maintainers_ok = False
    if maintainers is not None:
        if not isinstance(maintainers, list) or not maintainers:
            add_finding(
                report,
                "error",
                "glama_maintainers",
                "Legacy connector maintainers must be a non-empty array of objects with email.",
                [GLAMA_CONNECTOR_SCHEMA],
            )
        else:
            emails = []
            shape_ok = True
            for index, item in enumerate(maintainers):
                email = item.get("email") if isinstance(item, dict) else None
                if not isinstance(email, str) or not EMAIL_RE.fullmatch(email):
                    shape_ok = False
                    add_finding(
                        report,
                        "error",
                        "glama_maintainers",
                        f"maintainers[{index}].email is missing or is not an email shape. The address was not copied into this report.",
                        [GLAMA_CONNECTOR_SCHEMA],
                    )
                else:
                    emails.append(email.casefold())
            if len(emails) != len(set(emails)):
                shape_ok = False
                add_finding(report, "error", "glama_maintainers", "Legacy maintainer emails are not unique.", [GLAMA_CONNECTOR_SCHEMA])
            if shape_ok and emails:
                maintainers_ok = True
                add_finding(
                    report,
                    "warning",
                    "glama_legacy_maintainers",
                    "maintainers is the legacy connector ownership field. The current well-known document uses a claim token. The schema marks the email list deprecated.",
                    [GLAMA_CONNECTOR_SCHEMA, GLAMA_FAQ_URL],
                )
        report["glama"]["maintainerCount"] = len(maintainers) if isinstance(maintainers, list) else 0
    if not claim_ok and not maintainers_ok and claim is None and maintainers is None:
        add_finding(
            report,
            "error",
            "glama_claim",
            "Connector ownership needs a claim token or the legacy maintainers email list.",
            [GLAMA_CONNECTOR_SCHEMA, GLAMA_FAQ_URL],
        )


def lint_glama(report, document, source, mode):
    chosen = mode
    if mode != "connector" and isinstance(document, dict) and document.get("$schema") == GLAMA_CONNECTOR_SCHEMA:
        chosen = "connector"
    if mode == "auto":
        chosen = "connector" if isinstance(document, dict) and document.get("$schema") == GLAMA_CONNECTOR_SCHEMA else "server"
    report["glama"] = {
        "source": source,
        "mode": chosen,
        "schema": document.get("$schema") if isinstance(document, dict) else None,
        "maintainerCount": 0,
        "claimPresent": False,
    }
    if not isinstance(document, dict):
        add_finding(report, "error", "malformed_json", f"{source} JSON is not an object.", [GLAMA_FAQ_URL])
        return
    if chosen == "connector":
        lint_glama_connector(report, document)
    else:
        lint_glama_server(report, document)


def glama_request(source):
    if not re.match(r"^https?://", source, re.IGNORECASE):
        return source, "auto"
    parsed = checked_url(source)
    path = parsed.path or ""
    if path in {"", "/"}:
        url = urlunsplit((parsed.scheme, parsed.netloc, "/.well-known/glama.json", parsed.query, ""))
        return url, "connector"
    if path.rstrip("/").endswith("/.well-known/glama.json"):
        return source, "connector"
    return source, "auto"


def split_registry_row(item):
    if not isinstance(item, dict):
        return {}, {}
    if isinstance(item.get("server"), dict):
        meta = item.get("_meta") if isinstance(item.get("_meta"), dict) else {}
        return item["server"], meta
    meta = item.get("_meta") if isinstance(item.get("_meta"), dict) else {}
    return item, meta


def registry_flag(meta, field):
    if not isinstance(meta, dict):
        return None
    official = meta.get(OFFICIAL_META)
    if isinstance(official, dict) and field in official:
        return official.get(field)
    if field in meta:
        return meta.get(field)
    return None


def registry_query(base, name, limit, cursor):
    parsed = urlsplit(base)
    path = parsed.path or "/v0/servers"
    if path == "/":
        path = "/v0/servers"
    params = {"search": name, "limit": str(limit)}
    if cursor:
        params["cursor"] = cursor
    return urlunsplit((parsed.scheme, parsed.netloc, path, urlencode(params), ""))


def lint_registry(report, name, pages, server_version):
    rows = []
    shape_ok = False
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("servers"), list):
            add_finding(
                report,
                "error",
                "registry_shape",
                "Registry search JSON must be an object with a servers array.",
                [OPENAPI_URL],
            )
            continue
        shape_ok = True
        rows.extend(page["servers"])
    matched = []
    for item in rows:
        server, meta = split_registry_row(item)
        if isinstance(server, dict) and server.get("name") == name:
            matched.append((server, meta))
    versions = []
    latest_true = 0
    latest_false = 0
    latest_missing = 0
    latest_version = None
    for server, meta in matched:
        flag = registry_flag(meta, "isLatest")
        status = registry_flag(meta, "status")
        version = server.get("version") if isinstance(server.get("version"), str) else ""
        if flag is True:
            latest_true += 1
            latest_version = version
        elif flag is False:
            latest_false += 1
        else:
            latest_missing += 1
        versions.append(
            {
                "version": version,
                "isLatest": flag if isinstance(flag, bool) else None,
                "status": status if isinstance(status, str) else None,
            }
        )
        if flag is False:
            add_finding(
                report,
                "warning",
                "stale_registry_duplicate",
                f"Registry search returned {name} version {version or '(missing)'} with isLatest false. GET /v0/servers returns superseded versions unless version=latest is set. This row is a stale duplicate.",
                [OPENAPI_URL, REGISTRY_URL],
            )
        elif flag is None:
            add_finding(
                report,
                "warning",
                "registry_meta_missing",
                f"Registry row {name} version {version or '(missing)'} has no boolean isLatest under {OFFICIAL_META}.",
                [OPENAPI_URL],
            )
        if status == "deleted":
            add_finding(
                report,
                "error",
                "registry_status",
                f"Registry row {name} version {version or '(missing)'} has status deleted.",
                [OPENAPI_URL],
            )
        elif isinstance(status, str) and status != "active":
            add_finding(
                report,
                "warning",
                "registry_status",
                f"Registry row {name} version {version or '(missing)'} has status {status}. isLatest does not by itself mean the row is active.",
                [OPENAPI_URL, REQUIREMENTS_URL],
            )
    if shape_ok and not matched:
        add_finding(
            report,
            "warning",
            "registry_name_absent",
            f"Registry search returned no server whose name is exactly {name}.",
            [OPENAPI_URL, REGISTRY_URL],
        )
    if latest_true > 1:
        add_finding(
            report,
            "error",
            "registry_multiple_latest",
            f"Registry search returned {latest_true} rows for {name} with isLatest true.",
            [OPENAPI_URL],
        )
    if matched and latest_true == 0:
        add_finding(
            report,
            "error",
            "registry_latest_missing",
            f"Registry search returned {len(matched)} rows for {name} and none have isLatest true.",
            [OPENAPI_URL],
        )
    if latest_true == 1 and isinstance(server_version, str) and server_version and latest_version != server_version:
        add_finding(
            report,
            "warning",
            "registry_version_skew",
            f"server.json version is {server_version}. The registry row with isLatest true is version {latest_version or '(missing)'}.",
            [OPENAPI_URL, QUICKSTART_URL],
            UNIT_PACKAGE_VERSION,
        )
    report["registry"] = {
        "searchedName": name,
        "fetched": True,
        "matched": len(matched),
        "isLatestTrue": latest_true,
        "isLatestFalse": latest_false,
        "isLatestMissing": latest_missing,
        "pages": len(pages),
        "versions": versions,
    }


def collect_registry(report, base, name, timeout, max_bytes, allow_http, max_pages, limit):
    cursor = None
    seen = set()
    pages = []
    exhausted = True
    urls = []
    for _page in range(max_pages):
        url = registry_query(base, name, limit, cursor)
        urls.append(url)
        try:
            http, error = fetch(report, url, timeout, max_bytes, allow_http)
        except UsageError as exc:
            add_finding(report, "error", "transport", str(exc), [REGISTRY_URL])
            exhausted = False
            break
        if error or http is None:
            add_finding(report, "error", "transport", f"GET {display_url(url)} failed before a response: {error}", [REGISTRY_URL])
            exhausted = False
            break
        if http["status"] != 200:
            add_finding(report, "error", "registry_http", f"GET {display_url(url)} returned HTTP {http['status']}.", [OPENAPI_URL, REGISTRY_URL])
            exhausted = False
            break
        if http["truncated"]:
            add_finding(report, "error", "body_too_large", f"GET {display_url(url)} exceeded the read limit.", [OPENAPI_URL])
            exhausted = False
            break
        try:
            payload = parse_json_bytes(http["body"])
        except (ValueError, RecursionError) as exc:
            add_finding(report, "error", "malformed_json", f"Registry search body is not JSON ({type(exc).__name__}).", [OPENAPI_URL])
            exhausted = False
            break
        pages.append(payload)
        next_cursor = ""
        if isinstance(payload, dict):
            meta = payload.get("metadata")
            if isinstance(meta, dict) and isinstance(meta.get("nextCursor"), str):
                next_cursor = meta["nextCursor"]
        if not next_cursor:
            exhausted = False
            break
        if next_cursor in seen or len(next_cursor) > 2000:
            add_finding(report, "warning", "registry_cursor", "Registry nextCursor was repeated or longer than 2000 characters. Later pages were not requested.", [OPENAPI_URL])
            exhausted = False
            break
        seen.add(next_cursor)
        cursor = next_cursor
    if exhausted and cursor:
        add_finding(
            report,
            "warning",
            "registry_truncated",
            f"Stopped after {max_pages} registry pages while nextCursor was still set.",
            [OPENAPI_URL],
        )
    report["registry"] = {
        "searchedName": name,
        "fetched": bool(pages),
        "requestUrl": display_url(urls[0]) if urls else "",
        "matched": 0,
        "isLatestTrue": 0,
        "isLatestFalse": 0,
        "isLatestMissing": 0,
        "pages": len(pages),
        "versions": [],
    }
    if pages:
        lint_registry(report, name, pages, report.get("_serverVersion"))
        report["registry"]["requestUrl"] = urls[0] if urls else ""
        report["registry"]["pages"] = len(pages)


def x402_version(document):
    value = document.get("x402Version") if isinstance(document, dict) else None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def has_output_schema(document):
    if isinstance(document.get("outputSchema"), dict):
        return True
    accepts = document.get("accepts")
    if isinstance(accepts, list):
        for item in accepts:
            if isinstance(item, dict) and isinstance(item.get("outputSchema"), dict):
                return True
    return False


def lint_bazaar_input(report, info):
    if not isinstance(info, dict):
        add_finding(report, "error", "bazaar_info", "extensions.bazaar.info must be an object.", [BAZAAR_SPEC_URL, CDP_BAZAAR_URL], UNIT_BAZAAR_MISSING)
        return None
    payload = info.get("input")
    if not isinstance(payload, dict):
        add_finding(report, "error", "bazaar_input", "extensions.bazaar.info.input must be an object.", [BAZAAR_SPEC_URL], UNIT_BAZAAR_MISSING)
        return None
    kind = payload.get("type")
    if kind == "http":
        method = payload.get("method")
        if not isinstance(method, str) or method not in HTTP_METHODS:
            add_finding(
                report,
                "error",
                "bazaar_input",
                "extensions.bazaar.info.input.method must be GET, HEAD, DELETE, POST, PUT, or PATCH.",
                [BAZAAR_SPEC_URL],
            )
            return payload
        if method in QUERY_METHODS and ("bodyType" in payload or "body" in payload):
            add_finding(
                report,
                "error",
                "bazaar_query_body",
                f"info.input.method is {method} and the object also has a body field. Query methods do not use bodyType or body.",
                [BAZAAR_SPEC_URL],
                UNIT_BAZAAR_QUERY_BODY,
            )
        if method in BODY_METHODS:
            body_type = payload.get("bodyType")
            if not isinstance(body_type, str) or body_type not in BODY_TYPES or "body" not in payload:
                add_finding(
                    report,
                    "error",
                    "bazaar_input",
                    f"info.input.method is {method}. Body methods require bodyType (json, form-data, or text) and body.",
                    [BAZAAR_SPEC_URL],
                )
        return payload
    if kind == "mcp":
        if not isinstance(payload.get("toolName"), str) or not payload.get("toolName").strip():
            add_finding(report, "error", "bazaar_input", "MCP bazaar input requires a non-empty toolName.", [BAZAAR_SPEC_URL])
        if not isinstance(payload.get("inputSchema"), dict):
            add_finding(report, "error", "bazaar_input", "MCP bazaar input requires an inputSchema object.", [BAZAAR_SPEC_URL])
        transport = payload.get("transport")
        if transport is not None and (not isinstance(transport, str) or transport not in MCP_TRANSPORTS):
            add_finding(
                report,
                "error",
                "bazaar_input",
                "MCP bazaar input.transport must be streamable-http or sse when it is present.",
                [BAZAAR_SPEC_URL],
            )
        return payload
    add_finding(
        report,
        "error",
        "bazaar_input",
        "extensions.bazaar.info.input.type must be http or mcp.",
        [BAZAAR_SPEC_URL],
    )
    return payload


def lint_x402(report, status, body, headers, source):
    summary = {
        "url": source,
        "httpStatus": status,
        "bazaar": False,
        "ready": False,
        "x402Version": None,
        "inputType": None,
        "inputMethod": None,
        "toolName": None,
        "schemaPresent": False,
    }
    report["x402"] = summary
    if status != 402:
        add_finding(
            report,
            "error",
            "x402_status",
            f"Unpaid GET returned HTTP {status}. extensions.bazaar is read from a 402 response. No payment was sent.",
            [BAZAAR_SPEC_URL, CDP_BAZAAR_URL],
        )
        return
    ctype = ""
    for key, value in headers or []:
        if str(key).lower() == "content-type":
            ctype = str(value).split(";", 1)[0].strip().lower()
            break
    try:
        document = parse_json_bytes(body or b"")
    except (ValueError, RecursionError) as exc:
        add_finding(report, "error", "x402_body", f"402 body is not JSON ({type(exc).__name__}).", [BAZAAR_SPEC_URL])
        return
    if ctype and ctype not in {"application/json", "text/json"} and not ctype.endswith("+json"):
        add_finding(
            report,
            "warning",
            "content_type",
            f"402 Content-Type is {ctype}. The JSON object was still read.",
            [BAZAAR_SPEC_URL],
        )
    if not isinstance(document, dict):
        add_finding(report, "error", "x402_body", "402 JSON is not an object.", [BAZAAR_SPEC_URL])
        return
    version = x402_version(document)
    summary["x402Version"] = version
    extensions = document.get("extensions")
    bazaar = extensions.get("bazaar") if isinstance(extensions, dict) else None
    if not isinstance(bazaar, dict):
        if version == 1 and has_output_schema(document):
            add_finding(
                report,
                "error",
                "bazaar_v1",
                "The 402 is x402Version 1 and carries outputSchema without extensions.bazaar. Current Bazaar indexing reads extensions.bazaar on an x402 v2 402.",
                [BAZAAR_SPEC_URL, CDP_BAZAAR_URL],
                UNIT_BAZAAR_V1,
            )
        else:
            add_finding(
                report,
                "error",
                "bazaar_missing",
                "402 response has no extensions.bazaar object. Coinbase Bazaar indexing reads that discovery metadata.",
                [BAZAAR_SPEC_URL, CDP_BAZAAR_URL],
                UNIT_BAZAAR_MISSING,
            )
        return
    summary["bazaar"] = True
    if version == 1:
        add_finding(
            report,
            "error",
            "bazaar_v1",
            "The 402 says x402Version 1 and also carries extensions.bazaar. That mix stays unindexed. Declare discovery on x402 v2.",
            [BAZAAR_SPEC_URL, CDP_BAZAAR_URL],
            UNIT_BAZAAR_V1,
        )
    info = bazaar.get("info")
    payload = lint_bazaar_input(report, info)
    if isinstance(payload, dict):
        summary["inputType"] = payload.get("type") if payload.get("type") in ("http", "mcp") else None
        if isinstance(payload.get("method"), str):
            summary["inputMethod"] = payload.get("method")
        if isinstance(payload.get("toolName"), str):
            summary["toolName"] = payload.get("toolName")
    output = info.get("output") if isinstance(info, dict) else None
    if output is not None and not isinstance(output, dict):
        add_finding(report, "error", "bazaar_info", "extensions.bazaar.info.output must be an object when it is present.", [BAZAAR_SPEC_URL])
    schema = bazaar.get("schema")
    if not isinstance(schema, dict):
        add_finding(report, "error", "bazaar_schema", "extensions.bazaar.schema must be a JSON Schema object.", [BAZAAR_SPEC_URL, DRAFT_2020])
    else:
        summary["schemaPresent"] = True
        required = schema.get("required")
        props = schema.get("properties")
        has_input = (isinstance(required, list) and "input" in required) or (isinstance(props, dict) and "input" in props)
        if not has_input:
            add_finding(
                report,
                "error",
                "bazaar_schema",
                "extensions.bazaar.schema must define input.",
                [BAZAAR_SPEC_URL, DRAFT_2020],
            )
        draft = schema.get("$schema")
        if draft != DRAFT_2020:
            add_finding(
                report,
                "warning",
                "bazaar_schema_draft",
                f"extensions.bazaar.schema $schema must be {DRAFT_2020}.",
                [BAZAAR_SPEC_URL, DRAFT_2020],
            )
    error_codes = {
        "x402_status",
        "x402_body",
        "bazaar_missing",
        "bazaar_v1",
        "bazaar_info",
        "bazaar_input",
        "bazaar_query_body",
        "bazaar_schema",
    }
    summary["ready"] = not any(item["code"] in error_codes and item["severity"] == "error" for item in report["findings"])


def check(
    server_json="",
    glama="",
    x402_url="",
    name="",
    registry=True,
    registry_url=REGISTRY_URL,
    timeout=20,
    units=None,
    allow_http=False,
    strict=False,
    max_bytes=MAX_BODY_DEFAULT,
    max_pages=5,
    limit=100,
):
    report = new_report()
    report["unitsCatalog"] = units or {}
    report["_serverVersion"] = None
    if server_json:
        document = load_json_source(report, server_json, timeout, max_bytes, allow_http, "server.json")
        if document is not None:
            lint_server_json(report, document, display_url(server_json))
            if isinstance(report.get("server"), dict) and isinstance(report["server"].get("version"), str):
                report["_serverVersion"] = report["server"]["version"]
    search_name = name.strip() if isinstance(name, str) else ""
    parsed_name = ""
    if isinstance(report.get("server"), dict) and isinstance(report["server"].get("name"), str):
        parsed_name = report["server"]["name"]
    if registry and search_name and parsed_name and search_name != parsed_name:
        add_finding(
            report,
            "warning",
            "registry_name_override",
            f"Registry search name is {search_name}. server.json name is {parsed_name}.",
            [OPENAPI_URL],
        )
    if not search_name:
        search_name = parsed_name
    if registry and search_name:
        collect_registry(report, registry_url, search_name, timeout, max_bytes, allow_http, max_pages, limit)
    elif registry and server_json and not search_name:
        report["registry"] = {
            "searchedName": "",
            "fetched": False,
            "matched": 0,
            "isLatestTrue": 0,
            "isLatestFalse": 0,
            "isLatestMissing": 0,
            "pages": 0,
            "versions": [],
        }
    if glama:
        target, mode = glama_request(glama)
        document = load_json_source(report, target, timeout, max_bytes, allow_http, "glama.json")
        if document is not None:
            lint_glama(report, document, display_url(target), mode)
        elif report.get("glama") is None:
            report["glama"] = {"source": display_url(target), "mode": mode, "schema": None, "maintainerCount": 0, "claimPresent": False}
    if x402_url:
        try:
            http, error = fetch(report, x402_url, timeout, max_bytes, allow_http)
        except UsageError as exc:
            add_finding(report, "error", "transport", str(exc), [BAZAAR_SPEC_URL])
            http, error = None, str(exc)
        if error or http is None:
            if not any(item["code"] == "transport" for item in report["findings"]):
                add_finding(report, "error", "transport", f"GET {display_url(x402_url)} failed before a response: {error}", [BAZAAR_SPEC_URL])
            report["x402"] = {
                "url": display_url(x402_url),
                "httpStatus": None,
                "bazaar": False,
                "ready": False,
                "x402Version": None,
                "inputType": None,
                "inputMethod": None,
                "toolName": None,
                "schemaPresent": False,
            }
        else:
            if http["truncated"]:
                add_finding(report, "error", "body_too_large", f"GET {display_url(x402_url)} exceeded the read limit.", [BAZAAR_SPEC_URL])
            else:
                lint_x402(report, http["status"], http["body"], http["headers"], display_url(http["url"]))
    report.pop("_serverVersion", None)
    return close_report(report, strict)


def format_human(report):
    lines = [
        f"{CHECKER} {VERSION}",
        f"ok: {str(report['ok']).lower()}",
        "paid: false",
        "method: GET",
        "publish_method: POST",
        "publish_called: false",
        f"errors: {report['errorCount']}",
        f"warnings: {report['warningCount']}",
    ]
    server = report.get("server") or {}
    if server:
        lines.append(f"server: {server.get('name') or ''}")
        lines.append(f"server_version: {server.get('version') or ''}")
        lines.append(f"server_source: {server.get('source') or ''}")
    registry = report.get("registry") or {}
    if registry:
        lines.append(f"registry_matched: {registry.get('matched')}")
        lines.append(f"registry_is_latest_true: {registry.get('isLatestTrue')}")
        lines.append(f"registry_is_latest_false: {registry.get('isLatestFalse')}")
        lines.append(f"registry_pages: {registry.get('pages')}")
    glama = report.get("glama") or {}
    if glama:
        lines.append(f"glama_mode: {glama.get('mode')}")
        lines.append(f"glama_maintainers: {glama.get('maintainerCount')}")
        lines.append(f"glama_claim_present: {str(bool(glama.get('claimPresent'))).lower()}")
    x402 = report.get("x402") or {}
    if x402:
        lines.append(f"x402_status: {x402.get('httpStatus')}")
        lines.append(f"x402_bazaar: {str(bool(x402.get('bazaar'))).lower()}")
        lines.append(f"x402_ready: {str(bool(x402.get('ready'))).lower()}")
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
        handle.write("json<<MCP_REGISTRY_JSON\n")
        handle.write(payload)
        if not payload.endswith("\n"):
            handle.write("\n")
        handle.write("MCP_REGISTRY_JSON\n")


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


def truthy(value):
    return str(value).strip().lower() in {"1", "true", "yes"}


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="mcp_registry_lint.py",
        description=f"Unpaid read-only MCP registry lint. Contact: {CONTACT}",
    )
    parser.add_argument("--server-json", default="")
    parser.add_argument("--glama", default="")
    parser.add_argument("--x402-url", default="")
    parser.add_argument("--name", default="")
    parser.add_argument("--registry-url", default="")
    parser.add_argument("--no-registry", action="store_true")
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--annotations", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--units-url", default="")
    parser.add_argument("--units-file", default="")
    parser.add_argument("--no-units", action="store_true")
    parser.add_argument("--allow-http", action="store_true")
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--from-env", action="store_true")
    args = parser.parse_args(argv)
    if args.from_env:
        args.server_json = args.server_json or os.environ.get("INPUT_SERVER_JSON", "")
        args.glama = args.glama or os.environ.get("INPUT_GLAMA", "")
        args.x402_url = args.x402_url or os.environ.get("INPUT_X402_URL", "")
        args.name = args.name or os.environ.get("INPUT_NAME", "")
        args.registry_url = args.registry_url or os.environ.get("INPUT_REGISTRY_URL", "")
        if args.timeout is None and os.environ.get("INPUT_TIMEOUT_SECONDS"):
            args.timeout = float(os.environ["INPUT_TIMEOUT_SECONDS"])
        if os.environ.get("INPUT_MAX_PAGES"):
            args.max_pages = int(os.environ["INPUT_MAX_PAGES"])
        if truthy(os.environ.get("INPUT_STRICT", "")):
            args.strict = True
        if os.environ.get("INPUT_REGISTRY", "true").strip().lower() in {"0", "false", "no"}:
            args.no_registry = True
        if truthy(os.environ.get("INPUT_ALLOW_HTTP", "")):
            args.allow_http = True
        args.units_url = args.units_url or os.environ.get("INPUT_UNITS_URL", "")
        if not truthy(os.environ.get("INPUT_UNITS", "true")):
            args.no_units = True
        args.annotations = True
    if args.timeout is None:
        args.timeout = 20
    if args.max_pages is None:
        args.max_pages = 5
    if args.limit is None:
        args.limit = 100
    if not args.registry_url:
        args.registry_url = REGISTRY_URL
    if not args.units_url:
        args.units_url = UNITS_URL
    if not math.isfinite(args.timeout) or not 0 < args.timeout <= 120:
        raise UsageError("Timeout must be positive and at most 120 seconds.")
    if not 1 <= args.max_pages <= 20 or not 1 <= args.limit <= 1000:
        raise UsageError("Max pages must be 1 to 20, and limit must be 1 to 1000.")
    return args


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parse_args(argv)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except ValueError:
        sys.stderr.write("Timeout and page settings must be numbers.\n")
        return 2
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    if not any([args.server_json, args.glama, args.x402_url, args.name]):
        sys.stderr.write(f"Pass --server-json, --glama, --x402-url, or --name. Contact: {CONTACT}\n")
        return 2
    units = {}
    units_error = ""
    try:
        if args.units_file:
            units = load_units(path=args.units_file)
        elif not args.no_units:
            units = load_units(url=args.units_url, timeout=min(args.timeout, 20))
    except (UsageError, OSError, ValueError, RecursionError) as exc:
        if args.units_file:
            sys.stderr.write(f"units file: {exc}\n")
            return 2
        units_error = str(exc)
    try:
        report = check(
            server_json=args.server_json,
            glama=args.glama,
            x402_url=args.x402_url,
            name=args.name,
            registry=not args.no_registry,
            registry_url=args.registry_url,
            timeout=args.timeout,
            units=units,
            allow_http=args.allow_http,
            strict=args.strict,
            max_pages=args.max_pages,
            limit=args.limit,
        )
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    if units_error:
        report["unitsCatalog"] = {}
        add_finding(
            report,
            "warning",
            "units_unavailable",
            f"The commons catalog was not loaded ({units_error}).",
            [UNITS_URL],
        )
        close_report(report, args.strict)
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
