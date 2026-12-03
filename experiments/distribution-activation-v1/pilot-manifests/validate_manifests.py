#!/usr/bin/env python3
"""Dry-run verifier for Pilot manifests in this directory.

Stdlib only. Default mode sends unpaid GET and HEAD and does not follow
redirects. It does not POST, publish, pay, or install.
Contact: contact@neomorphic.io
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONTACT = "contact@neomorphic.io"
CHECKER = "distribution-activation-v1"
USER_AGENT = f"{CHECKER}/0.1.0 (unpaid read-only; {CONTACT})"
HERE = Path(__file__).resolve().parent
SERVER_SCHEMA_URL = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
GLAMA_SERVER_SCHEMA = "https://glama.ai/mcp/schemas/server.json"
GLAMA_CONNECTOR_SCHEMA = "https://glama.ai/mcp/schemas/connector.json"
META_KEY = "io.modelcontextprotocol.registry/publisher-provided"
CLAIM_RE = re.compile(r"^glama_claim_[A-Za-z0-9_-]{32}$")
STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
VERSION_RANGE_RE = re.compile(r"(\^|~|\*|>|<|\|\|)|(?:^|\.)x(?:\.|$)", re.IGNORECASE)
PLACEHOLDER_MAINTAINER = "YOUR-GITHUB-USERNAME"
BAKED_RULES = {
    "name_pattern": r"^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$",
    "url_pattern": r"^https?://[^\s]+$",
    "max_description": 100,
    "transport_enum": ["sse", "streamable-http"],
    "icon_mime": ["image/jpeg", "image/jpg", "image/png", "image/svg+xml", "image/webp"],
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def media_type(value):
    return str(value or "").split(";", 1)[0].strip().lower()


def publisher(document):
    meta = document.get("_meta") if isinstance(document, dict) else None
    if not isinstance(meta, dict):
        return {}
    block = meta.get(META_KEY)
    return block if isinstance(block, dict) else {}


def verified_rows(document):
    rows = publisher(document).get("verified")
    return rows if isinstance(rows, list) else []


def declared_urls(document):
    found = []

    def add(url):
        if isinstance(url, str) and url.startswith("https://") and url not in found:
            found.append(url)

    add(document.get("websiteUrl"))
    repository = document.get("repository")
    if isinstance(repository, dict):
        add(repository.get("url"))
    for remote in document.get("remotes") or []:
        if isinstance(remote, dict):
            add(remote.get("url"))
    for icon in document.get("icons") or []:
        if isinstance(icon, dict):
            add(icon.get("src"))
    links = publisher(document).get("links")
    if isinstance(links, dict):
        for value in links.values():
            add(value)
    return found


def version_problem(value):
    if not isinstance(value, str) or not value:
        return "version must be a non-empty string"
    if len(value) > 255:
        return "version is longer than 255 characters"
    if any(character.isspace() for character in value):
        return "version contains whitespace"
    if VERSION_RANGE_RE.search(value):
        return "version is a range"
    return None


def rules_from_schema(document):
    definitions = document.get("definitions") if isinstance(document, dict) else None
    if not isinstance(definitions, dict):
        raise ValueError("server schema has no definitions object")
    detail = definitions.get("ServerDetail")
    streamable = definitions.get("StreamableHttpTransport")
    sse = definitions.get("SseTransport")
    icon = definitions.get("Icon")
    if not all(isinstance(item, dict) for item in (detail, streamable, sse, icon)):
        raise ValueError("server schema is missing ServerDetail or transport definitions")
    detail_props = detail.get("properties") if isinstance(detail.get("properties"), dict) else {}
    description = detail_props.get("description") if isinstance(detail_props.get("description"), dict) else {}
    name = detail_props.get("name") if isinstance(detail_props.get("name"), dict) else {}
    stream_props = streamable.get("properties") if isinstance(streamable.get("properties"), dict) else {}
    sse_props = sse.get("properties") if isinstance(sse.get("properties"), dict) else {}
    icon_props = icon.get("properties") if isinstance(icon.get("properties"), dict) else {}
    url_rule = stream_props.get("url") if isinstance(stream_props.get("url"), dict) else {}
    type_rule = stream_props.get("type") if isinstance(stream_props.get("type"), dict) else {}
    sse_type = sse_props.get("type") if isinstance(sse_props.get("type"), dict) else {}
    mime_rule = icon_props.get("mimeType") if isinstance(icon_props.get("mimeType"), dict) else {}
    rules = {
        "name_pattern": name.get("pattern"),
        "url_pattern": url_rule.get("pattern"),
        "max_description": description.get("maxLength"),
        "transport_enum": list(type_rule.get("enum") or []) + list(sse_type.get("enum") or []),
        "icon_mime": list(mime_rule.get("enum") or []),
    }
    if not isinstance(rules["name_pattern"], str) or not isinstance(rules["url_pattern"], str):
        raise ValueError("server schema patterns are missing")
    if type(rules["max_description"]) is not int:
        raise ValueError("server schema description maxLength is missing")
    if "streamable-http" not in rules["transport_enum"] or "sse" not in rules["transport_enum"]:
        raise ValueError("server schema transport enum changed")
    re.compile(rules["name_pattern"])
    re.compile(rules["url_pattern"])
    return rules


def check_server(document, rules):
    errors = []
    if not isinstance(document, dict):
        return ["server document is not an object"]
    if document.get("$schema") != SERVER_SCHEMA_URL:
        errors.append(f"$schema must be {SERVER_SCHEMA_URL}")
    name = document.get("name")
    if not isinstance(name, str) or not re.fullmatch(rules["name_pattern"], name) or not 3 <= len(name) <= 200:
        errors.append("name does not match the server schema")
    description = document.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append("description must be a non-empty string")
    elif len(description) > rules["max_description"]:
        errors.append(f"description is longer than {rules['max_description']}")
    elif any(ord(character) > 127 for character in description):
        errors.append("description must stay ASCII")
    problem = version_problem(document.get("version"))
    if problem:
        errors.append(problem)
    title = document.get("title")
    if title is not None and (not isinstance(title, str) or not title.strip() or len(title) > 100):
        errors.append("title must be 1 to 100 characters when present")
    website = document.get("websiteUrl")
    if website is not None and (not isinstance(website, str) or not re.fullmatch(rules["url_pattern"], website)):
        errors.append("websiteUrl must be an http or https URL")
    repository = document.get("repository")
    if repository is not None:
        if not isinstance(repository, dict):
            errors.append("repository must be an object")
        else:
            repo_url = repository.get("url")
            source = repository.get("source")
            if not isinstance(repo_url, str) or not re.fullmatch(rules["url_pattern"], repo_url):
                errors.append("repository.url must be an http or https URL")
            if not isinstance(source, str) or not source.strip():
                errors.append("repository.source must be a non-empty string")
    remotes = document.get("remotes")
    if not isinstance(remotes, list) or not remotes:
        errors.append("remotes must be a non-empty array")
        remotes = []
    for index, remote in enumerate(remotes):
        if not isinstance(remote, dict):
            errors.append(f"remotes[{index}] must be an object")
            continue
        if remote.get("type") not in rules["transport_enum"]:
            errors.append(f"remotes[{index}].type is not in the schema enum")
        url = remote.get("url")
        if not isinstance(url, str) or not re.fullmatch(rules["url_pattern"], url):
            errors.append(f"remotes[{index}].url must be an http or https URL")
    icons = document.get("icons")
    if icons is not None:
        if not isinstance(icons, list):
            errors.append("icons must be an array")
        else:
            for index, icon in enumerate(icons):
                if not isinstance(icon, dict):
                    errors.append(f"icons[{index}] must be an object")
                    continue
                src = icon.get("src")
                if not isinstance(src, str) or not src.startswith("https://") or len(src) > 255:
                    errors.append(f"icons[{index}].src must be an https URL of at most 255 characters")
                mime = icon.get("mimeType")
                if mime is not None and mime not in rules["icon_mime"]:
                    errors.append(f"icons[{index}].mimeType is not in the schema enum")
    block = publisher(document)
    if block.get("contact") != CONTACT:
        errors.append(f"contact must be {CONTACT}")
    if block.get("submitted") is not False:
        errors.append("submitted must be false")
    if block.get("network_write") is not False:
        errors.append("network_write must be false")
    checked_at = block.get("checkedAt")
    if not isinstance(checked_at, str) or not STAMP_RE.fullmatch(checked_at):
        errors.append("checkedAt must be a UTC timestamp")
    rows = verified_rows(document)
    seen = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"verified[{index}] must be an object")
            continue
        url = row.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            errors.append(f"verified[{index}].url must be https")
            continue
        if url in seen:
            errors.append(f"verified url repeated: {url}")
        seen.append(url)
        if type(row.get("getStatus")) is not int or type(row.get("headStatus")) is not int:
            errors.append(f"verified[{index}] needs integer getStatus and headStatus")
        if not isinstance(row.get("contentType"), str) or "/" not in row.get("contentType"):
            errors.append(f"verified[{index}].contentType must be a media type")
        allow = row.get("allow")
        if allow is not None and (not isinstance(allow, str) or not allow.strip()):
            errors.append(f"verified[{index}].allow must be a method token")
    for url in declared_urls(document):
        if url not in seen:
            errors.append(f"declared URL has no verified row: {url}")
    return errors


def check_glama_repository(document):
    errors = []
    if not isinstance(document, dict):
        return ["glama repository template is not an object"]
    if document.get("$schema") != GLAMA_SERVER_SCHEMA:
        errors.append(f"$schema must be {GLAMA_SERVER_SCHEMA}")
    maintainers = document.get("maintainers")
    if maintainers != [PLACEHOLDER_MAINTAINER]:
        errors.append("repository glama.json must keep the unfilled YOUR-GITHUB-USERNAME placeholder")
    return errors


def check_glama_claim(document):
    errors = []
    if not isinstance(document, dict):
        return ["glama claim template is not an object"]
    if document.get("$schema") != GLAMA_CONNECTOR_SCHEMA:
        errors.append(f"$schema must be {GLAMA_CONNECTOR_SCHEMA}")
    claim = document.get("claim")
    if not isinstance(claim, str) or "TEMPLATE" not in claim:
        errors.append("claim template must contain TEMPLATE")
    elif CLAIM_RE.fullmatch(claim):
        errors.append("claim template must not be a 32 character Glama token")
    if "maintainers" in document:
        errors.append("claim template must not include a legacy email list")
    return errors


def classify(document):
    schema = document.get("$schema") if isinstance(document, dict) else None
    if schema == SERVER_SCHEMA_URL:
        return "server"
    if schema == GLAMA_SERVER_SCHEMA:
        return "glama-repository"
    if schema == GLAMA_CONNECTOR_SCHEMA:
        return "glama-claim"
    return "unknown"


def load_directory(directory):
    files = []
    for path in sorted(directory.glob("*.json")):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            files.append((path, None, [f"cannot parse JSON: {exc.__class__.__name__}"]))
            continue
        files.append((path, document, []))
    return files


def static_errors(document, rules):
    kind = classify(document)
    if kind == "server":
        return check_server(document, rules)
    if kind == "glama-repository":
        return check_glama_repository(document)
    if kind == "glama-claim":
        return check_glama_claim(document)
    return ["$schema is not a server.json or Glama template schema"]


def allow_has(header, token):
    parts = [part.strip().upper() for part in str(header or "").split(",") if part.strip()]
    return token.strip().upper() in parts


def check_live_row(row, fetch):
    errors = []
    url = row["url"]
    for method, field in (("GET", "getStatus"), ("HEAD", "headStatus")):
        result = fetch(url, method)
        if result.get("error"):
            errors.append(f"{method} {url} failed before a status: {result['error']}")
            continue
        if result.get("status") != row[field]:
            errors.append(f"{method} {url} returned {result.get('status')}, recorded {row[field]}")
        if method == "GET" and media_type(result.get("content_type")) != media_type(row["contentType"]):
            errors.append(
                f"GET {url} content type {result.get('content_type') or 'absent'}, recorded {row['contentType']}"
            )
        if row.get("allow") and not allow_has(result.get("allow"), row["allow"]):
            errors.append(f"{method} {url} Allow is {result.get('allow') or 'absent'}, recorded {row['allow']}")
    return errors


def http_fetch(url, method, timeout=30):
    if not isinstance(url, str) or not url.startswith("https://") or " " in url:
        return {"error": "refusing a non-https URL"}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    request = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        with opener.open(request, timeout=timeout) as response:
            response.read(2_000_000)
            return {
                "status": response.status,
                "content_type": response.headers.get("content-type", ""),
                "allow": response.headers.get("allow"),
            }
    except urllib.error.HTTPError as exc:
        exc.read(4096)
        return {
            "status": exc.code,
            "content_type": exc.headers.get("content-type", "") if exc.headers else "",
            "allow": exc.headers.get("allow") if exc.headers else None,
        }
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"error": exc.__class__.__name__}


def fetch_json(url, fetch):
    result = fetch(url, "GET")
    if result.get("error") or result.get("status") != 200:
        raise ValueError(f"GET {url} returned {result.get('status') or result.get('error')}")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with opener.open(request, timeout=30) as response:
        body = response.read(2_000_000)
    return json.loads(body.decode("utf-8"))


def live_schema_rules(fetch):
    document = fetch_json(SERVER_SCHEMA_URL, fetch)
    if document.get("$id") != SERVER_SCHEMA_URL:
        raise ValueError("official server schema $id changed")
    glama_server = fetch_json(GLAMA_SERVER_SCHEMA, fetch)
    glama_claim = fetch_json(GLAMA_CONNECTOR_SCHEMA, fetch)
    if glama_server.get("$id") != GLAMA_SERVER_SCHEMA:
        raise ValueError("Glama server schema $id changed")
    if glama_claim.get("$id") != GLAMA_CONNECTOR_SCHEMA:
        raise ValueError("Glama connector schema $id changed")
    if glama_server.get("required") != ["maintainers"]:
        raise ValueError("Glama server schema required fields changed")
    return rules_from_schema(document)


def run(directory, rules, fetch=None):
    lines = []
    errors = []
    files = load_directory(directory)
    if not files:
        return ["no JSON manifests found"], ["result: fail"]
    for path, document, parse_errors in files:
        file_errors = list(parse_errors)
        if document is not None:
            file_errors.extend(static_errors(document, rules))
        kind = classify(document) if document is not None else "unknown"
        if file_errors:
            errors.extend(f"{path.name}: {item}" for item in file_errors)
            lines.append(f"{path.name}: fail ({kind})")
            continue
        if kind == "server" and fetch is not None:
            url_errors = []
            for row in verified_rows(document):
                url_errors.extend(check_live_row(row, fetch))
            if url_errors:
                errors.extend(f"{path.name}: {item}" for item in url_errors)
                lines.append(f"{path.name}: live fail")
                continue
            lines.append(f"{path.name}: schema ok, urls {len(verified_rows(document))}")
            for row in verified_rows(document):
                allow = f" allow {row['allow']}" if row.get("allow") else ""
                lines.append(
                    f"  GET {row['getStatus']} HEAD {row['headStatus']} {row['contentType']}{allow} {row['url']}"
                )
        elif kind == "server":
            lines.append(f"{path.name}: schema ok, urls {len(verified_rows(document))}")
        elif kind == "glama-repository":
            lines.append(f"{path.name}: repository template, maintainer placeholder")
        elif kind == "glama-claim":
            lines.append(f"{path.name}: claim template unfilled")
        else:
            lines.append(f"{path.name}: ok")
    lines.append("result: fail" if errors else "result: pass")
    return errors, lines


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="validate_manifests.py",
        description=f"Dry-run manifest check. No POST. Contact: {CONTACT}",
    )
    parser.add_argument("--offline", action="store_true", help="Schema and template checks only. No HTTP.")
    parser.add_argument("--directory", default=str(HERE), help="Directory of manifest JSON files")
    args = parser.parse_args(argv)
    directory = Path(args.directory)
    rules = BAKED_RULES
    fetch = None
    if not args.offline:
        try:
            rules = live_schema_rules(http_fetch)
        except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError) as exc:
            sys.stdout.write(f"schema fetch failed: {exc.__class__.__name__}: {exc}\nresult: fail\n")
            return 1
        fetch = http_fetch
        sys.stdout.write(
            f"schema: 200 {SERVER_SCHEMA_URL}\n"
            f"schema: 200 {GLAMA_SERVER_SCHEMA}\n"
            f"schema: 200 {GLAMA_CONNECTOR_SCHEMA}\n"
        )
    errors, lines = run(directory, rules, fetch)
    sys.stdout.write("\n".join(lines) + "\n")
    if errors:
        sys.stdout.write("\n".join(errors) + "\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
