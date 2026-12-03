#!/usr/bin/env python3
"""Unpaid read-only lint for an OpenAI product feed.

Accepts a local JSON, JSONL, TSV, or CSV file, or one HTTPS GET.
Validates the nine required basic fields, target_countries, store_country,
enable_search / enable_checkout, HTTPS URLs, and ISO 4217 prices.
Does not pay, does not invent a price, and does not fetch product pages.
"""

from __future__ import annotations

import argparse
import csv
import io
import ipaddress
import json
import math
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urljoin

CHECKER = "acp-feed-lint"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"
MAX_BODY = 5_000_000
MAX_FINDINGS = 200
MAX_HOPS = 5

SPEC_URL = "https://developers.openai.com/commerce/specs/file-upload/products"
LAB_URL = "https://neomorphic.io/lab/"
START_URL = "https://samedaydesk.com/start.md"
SHOPIFY_URL = "https://help.shopify.com/en/manual/online-sales-channels/agentic-storefronts/chatgpt"

# Active ISO 4217 alphabetic codes and minor units. Withdrawn codes, and codes
# with no numeric minor unit, are omitted.
CURRENCY_DIGITS = {"AED":2,"AFN":2,"ALL":2,"AMD":2,"AOA":2,"ARS":2,"AUD":2,"AWG":2,"AZN":2,"BAM":2,"BBD":2,"BDT":2,"BHD":3,"BIF":0,"BMD":2,"BND":2,"BOB":2,"BOV":2,"BRL":2,"BSD":2,"BTN":2,"BWP":2,"BYN":2,"BZD":2,"CAD":2,"CDF":2,"CHE":2,"CHF":2,"CHW":2,"CLF":4,"CLP":0,"CNY":2,"COP":2,"COU":2,"CRC":2,"CUP":2,"CVE":2,"CZK":2,"DJF":0,"DKK":2,"DOP":2,"DZD":2,"EGP":2,"ERN":2,"ETB":2,"EUR":2,"FJD":2,"FKP":2,"GBP":2,"GEL":2,"GHS":2,"GIP":2,"GMD":2,"GNF":0,"GTQ":2,"GYD":2,"HKD":2,"HNL":2,"HTG":2,"HUF":2,"IDR":2,"ILS":2,"INR":2,"IQD":3,"IRR":2,"ISK":0,"JMD":2,"JOD":3,"JPY":0,"KES":2,"KGS":2,"KHR":2,"KMF":0,"KPW":2,"KRW":0,"KWD":3,"KYD":2,"KZT":2,"LAK":2,"LBP":2,"LKR":2,"LRD":2,"LSL":2,"LYD":3,"MAD":2,"MDL":2,"MGA":2,"MKD":2,"MMK":2,"MNT":2,"MOP":2,"MRU":2,"MUR":2,"MVR":2,"MWK":2,"MXN":2,"MXV":2,"MYR":2,"MZN":2,"NAD":2,"NGN":2,"NIO":2,"NOK":2,"NPR":2,"NZD":2,"OMR":3,"PAB":2,"PEN":2,"PGK":2,"PHP":2,"PKR":2,"PLN":2,"PYG":0,"QAR":2,"RON":2,"RSD":2,"RUB":2,"RWF":0,"SAR":2,"SBD":2,"SCR":2,"SDG":2,"SEK":2,"SGD":2,"SHP":2,"SLE":2,"SOS":2,"SRD":2,"SSP":2,"STN":2,"SVC":2,"SYP":2,"SZL":2,"THB":2,"TJS":2,"TMT":2,"TND":3,"TOP":2,"TRY":2,"TTD":2,"TWD":2,"TZS":2,"UAH":2,"UGX":0,"USD":2,"USN":2,"UYI":0,"UYU":2,"UYW":4,"UZS":2,"VED":2,"VES":2,"VND":0,"VUV":0,"WST":2,"XAD":2,"XAF":0,"XCD":2,"XCG":2,"XOF":0,"XPF":0,"YER":2,"ZAR":2,"ZMW":2,"ZWG":2}

COUNTRY_CODES = frozenset({"AD","AE","AF","AG","AI","AL","AM","AO","AQ","AR","AS","AT","AU","AW","AX","AZ","BA","BB","BD","BE","BF","BG","BH","BI","BJ","BL","BM","BN","BO","BQ","BR","BS","BT","BV","BW","BY","BZ","CA","CC","CD","CF","CG","CH","CI","CK","CL","CM","CN","CO","CR","CU","CV","CW","CX","CY","CZ","DE","DJ","DK","DM","DO","DZ","EC","EE","EG","EH","ER","ES","ET","FI","FJ","FK","FM","FO","FR","GA","GB","GD","GE","GF","GG","GH","GI","GL","GM","GN","GP","GQ","GR","GS","GT","GU","GW","GY","HK","HM","HN","HR","HT","HU","ID","IE","IL","IM","IN","IO","IQ","IR","IS","IT","JE","JM","JO","JP","KE","KG","KH","KI","KM","KN","KP","KR","KW","KY","KZ","LA","LB","LC","LI","LK","LR","LS","LT","LU","LV","LY","MA","MC","MD","ME","MF","MG","MH","MK","ML","MM","MN","MO","MP","MQ","MR","MS","MT","MU","MV","MW","MX","MY","MZ","NA","NC","NE","NF","NG","NI","NL","NO","NP","NR","NU","NZ","OM","PA","PE","PF","PG","PH","PK","PL","PM","PN","PR","PS","PT","PW","PY","QA","RE","RO","RS","RU","RW","SA","SB","SC","SD","SE","SG","SH","SI","SJ","SK","SL","SM","SN","SO","SR","SS","ST","SV","SX","SY","SZ","TC","TD","TF","TG","TH","TJ","TK","TL","TM","TN","TO","TR","TT","TV","TW","TZ","UA","UG","UM","US","UY","UZ","VA","VC","VE","VG","VI","VN","VU","WF","WS","YE","YT","ZA","ZM","ZW"})

AVAILABILITY = {"in_stock", "out_of_stock", "pre_order", "backorder", "unknown"}
PLACEHOLDERS = {"null", "unknown", "n/a"}
PRICE_RE = re.compile(r"^([0-9]+)(?:\.([0-9]+))? ([A-Z]{3})$")
OPTIONAL_URLS = ("seller_url", "return_policy", "seller_privacy_policy", "seller_tos")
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
        raw = info[4][0].split("%", 1)[0].removeprefix("::ffff:")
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


def is_loopback(hostname):
    blocked = address_blocked(hostname)
    if blocked:
        return False
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    saw = False
    for info in infos:
        raw = info[4][0].split("%", 1)[0].removeprefix("::ffff:")
        if not ipaddress.ip_address(raw).is_loopback:
            return False
        saw = True
    return saw


def parse_url(url):
    try:
        parsed = urlsplit(url)
        parsed.port
        return parsed
    except ValueError as exc:
        raise UsageError("The URL has an invalid host or port.") from exc


def guard_url(url, allow_http):
    parsed = parse_url(url)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise UsageError("The URL needs an http or https host.")
    if parsed.username is not None:
        raise UsageError("The URL must not contain userinfo.")
    blocked = address_blocked(parsed.hostname)
    if blocked:
        raise UsageError(blocked)
    if parsed.scheme == "http" and not (is_loopback(parsed.hostname) or allow_http):
        raise UsageError("Public checks use https. HTTP is allowed for a loopback fixture, or with --allow-http.")
    return parsed


def canonical(url):
    parts = parse_url(url)
    host = (parts.hostname or "").lower()
    port = parts.port
    if (parts.scheme == "https" and port == 443) or (parts.scheme == "http" and port == 80):
        port = None
    netloc = f"[{host}]" if ":" in host else host
    if port:
        netloc = f"{netloc}:{port}"
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", parts.query, ""))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_once(url, timeout, allow_http):
    guard_url(url, allow_http)
    request = urllib.request.Request(url, headers={"Accept": "*/*", "User-Agent": USER_AGENT}, method="GET")
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_BODY + 1)
            return response.status, list(response.headers.items()), raw[:MAX_BODY], len(raw) > MAX_BODY, ""
    except urllib.error.HTTPError as exc:
        pairs = list(exc.headers.items()) if exc.headers else []
        exc.close()
        return exc.code, pairs, b"", False, ""
    except UsageError:
        raise
    except Exception as exc:
        return None, [], b"", False, str(exc)


def fetch_url(url, timeout, allow_http):
    seen = []
    current = url
    for _hop in range(MAX_HOPS + 1):
        key = canonical(current)
        if key in seen:
            raise UsageError("The feed URL entered a redirect loop.")
        seen.append(key)
        status, headers, body, truncated, error = http_once(current, timeout, allow_http)
        if error:
            raise UsageError(error)
        if status not in REDIRECTS:
            if status != 200:
                raise UsageError(f"The feed URL returned HTTP {status}.")
            if truncated:
                raise UsageError("The feed is larger than the read limit.")
            content_type = ""
            for key_name, value in headers:
                if key_name.lower() == "content-type":
                    content_type = value
                    break
            return body.decode("utf-8", "replace"), content_type, current
        location = ""
        for key_name, value in headers:
            if key_name.lower() == "location":
                location = value
                break
        if not location:
            raise UsageError("Redirect had no Location header.")
        try:
            nxt = urljoin(current, location)
        except ValueError as exc:
            raise UsageError("The redirect URL is invalid.") from exc
        if parse_url(url).scheme == "https" and parse_url(nxt).scheme != "https":
            raise UsageError("Redirect left https.")
        guard_url(nxt, allow_http)
        current = nxt
    raise UsageError("The feed URL followed more than 5 redirects.")


def present(value):
    if value is None:
        return False
    if isinstance(value, str) and value.strip() == "":
        return False
    return True


def placeholder(value):
    return isinstance(value, str) and value.strip().lower() in PLACEHOLDERS


def https_problem(value):
    if not isinstance(value, str) or not value.strip():
        return "missing"
    if any(char.isspace() for char in value):
        return "whitespace"
    try:
        parsed = parse_url(value)
    except UsageError:
        return "invalid"
    if parsed.username is not None:
        return "userinfo"
    if parsed.scheme != "https" or not parsed.hostname:
        return "not_https"
    return ""


def price_problem(value, field):
    if not isinstance(value, str):
        return f"{field} must be a string with an amount and an ISO 4217 code."
    match = PRICE_RE.fullmatch(value)
    if not match:
        return f"{field} must be a positive decimal, a space, and an uppercase ISO 4217 code."
    whole, frac, code = match.group(1), match.group(2), match.group(3)
    if len(whole) > 1 and whole.startswith("0"):
        return f"{field} must not use a leading zero."
    if code not in CURRENCY_DIGITS:
        return f"{field} uses {code}, which is not an active ISO 4217 alphabetic code with a numeric minor unit."
    digits = CURRENCY_DIGITS[code]
    frac_len = len(frac) if frac is not None else 0
    if code == "USD" and frac_len != 2:
        return "USD prices must use two decimal places."
    if digits == 0 and frac is not None:
        return f"{code} does not use a decimal minor unit."
    if frac_len > digits:
        return f"{field} has more fractional digits than ISO 4217 allows for {code}."
    amount = Decimal(whole + (("." + frac) if frac else ""))
    if amount <= 0:
        return f"{field} must be greater than zero."
    return ""


def parse_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value in {"true", "false"}:
        return value == "true"
    return None


def country_list(value, delimited):
    if isinstance(value, list):
        return value, ""
    if delimited and isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                return None, "target_countries must be a JSON array of ISO 3166-1 alpha-2 codes."
            if isinstance(parsed, list):
                return parsed, ""
    return None, "target_countries must be an array of uppercase ISO 3166-1 alpha-2 codes."


def additional_images(value, delimited):
    if not present(value):
        return [], ""
    if isinstance(value, list):
        return value, ""
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                return None, "additional_image_urls is not a JSON array."
            if isinstance(parsed, list):
                return parsed, ""
        if delimited:
            return [part.strip() for part in text.split(",") if part.strip()], ""
    return None, "additional_image_urls must be an array of HTTPS URLs."


def normalize_delimited(raw):
    return {((key or "").strip().lower()): value for key, value in raw.items()}


def add(report, severity, code, message, row=None, line=None, field=None):
    if severity == "error":
        report["errorCount"] += 1
    else:
        report["warningCount"] += 1
    if len(report["findings"]) >= MAX_FINDINGS:
        report["findingsTruncated"] = True
        return
    report["findings"].append({
        "severity": severity,
        "code": code,
        "message": message,
        "row": row,
        "line": line,
        "field": field,
        "spec": [SPEC_URL],
        "remediation": f"Spec: {SPEC_URL}. Lab index: {LAB_URL}. Handoff: {START_URL}." if severity == "error" else None,
    })


def validate_row(report, row, number, line, delimited):
    if not isinstance(row, dict):
        add(report, "error", "row_type", f"Row {number} is not an object.", number, line)
        return
    data = normalize_delimited(row) if delimited else row
    item_names = [name for name in ("item_id", "id", "sku") if present(data.get(name))]
    item_id = None
    if not item_names:
        add(report, "error", "missing_field", "item_id is required.", number, line, "item_id")
    elif len(item_names) > 1:
        add(report, "error", "duplicate_field_name", "Send only one of item_id, id, and sku.", number, line, "item_id")
    else:
        name = item_names[0]
        value = data.get(name)
        if name != "item_id":
            add(report, "warning", "alias_field", f"{name} is accepted as item_id. Prefer item_id.", number, line, name)
        if not isinstance(value, str):
            add(report, "error", "field_type", f"{name} must be a string.", number, line, name)
        elif placeholder(value) or not value.strip():
            add(report, "error", "placeholder_value", f"{name} must not be a placeholder.", number, line, name)
        else:
            item_id = value
    if item_id is not None:
        prior = report["seenIds"].get(item_id)
        if prior is not None:
            add(report, "error", "duplicate_item_id", f"item_id repeats row {prior}.", number, line, "item_id")
        else:
            report["seenIds"][item_id] = number

    for field in ("title", "description", "brand", "seller_name"):
        value = data.get(field)
        if not present(value):
            add(report, "error", "missing_field", f"{field} is required.", number, line, field)
            continue
        if not isinstance(value, str):
            add(report, "error", "field_type", f"{field} must be a string.", number, line, field)
            continue
        if placeholder(value):
            add(report, "error", "placeholder_value", f"{field} must not be a placeholder.", number, line, field)
            continue
        if field == "title" and len(value) > 150:
            add(report, "warning", "title_length", "title is longer than 150 characters. The spec says to aim for at most 150.", number, line, field)
        if field == "description" and len(value) > 5000:
            add(report, "warning", "description_length", "description is longer than 5000 characters. The spec says to aim for at most 5000.", number, line, field)

    for field in ("url", "image_url"):
        value = data.get(field)
        if not present(value):
            add(report, "error", "missing_field", f"{field} is required.", number, line, field)
            continue
        problem = https_problem(value)
        if problem:
            add(report, "error", "url_not_https", f"{field} must be an absolute HTTPS URL.", number, line, field)

    availability = data.get("availability")
    if not present(availability):
        add(report, "error", "missing_field", "availability is required.", number, line, "availability")
    elif not isinstance(availability, str) or availability not in AVAILABILITY:
        add(report, "error", "availability", "availability must be in_stock, out_of_stock, pre_order, backorder, or unknown.", number, line, "availability")

    price = data.get("price")
    if delimited and isinstance(price, str):
        price = price.strip()
    if not present(price):
        add(report, "error", "missing_field", "price is required.", number, line, "price")
    else:
        problem = price_problem(price, "price")
        if problem:
            add(report, "error", "price_format", problem, number, line, "price")

    countries, country_error = country_list(data.get("target_countries"), delimited)
    if not present(data.get("target_countries")):
        add(report, "error", "missing_field", "target_countries is required. An empty value does not mean worldwide.", number, line, "target_countries")
    elif country_error:
        add(report, "error", "target_countries", country_error, number, line, "target_countries")
    elif not countries:
        add(report, "error", "target_countries", "target_countries is empty. An empty list does not mean worldwide.", number, line, "target_countries")
    else:
        for code in countries:
            if delimited and isinstance(code, str):
                code = code.strip()
            if not isinstance(code, str) or code not in COUNTRY_CODES:
                add(report, "error", "target_countries", "Each target_countries entry must be an uppercase ISO 3166-1 alpha-2 code.", number, line, "target_countries")
                break

    store = data.get("store_country")
    if delimited and isinstance(store, str):
        store = store.strip()
    if not present(store):
        add(report, "error", "missing_field", "store_country is required.", number, line, "store_country")
    elif not isinstance(store, str) or store not in COUNTRY_CODES:
        add(report, "error", "store_country", "store_country must be an uppercase ISO 3166-1 alpha-2 code.", number, line, "store_country")

    flags = {}
    for primary, alias in (("enable_search", "is_eligible_search"), ("enable_checkout", "is_eligible_checkout")):
        primary_on = present(data.get(primary))
        alias_on = present(data.get(alias))
        if primary_on and alias_on:
            add(report, "error", "duplicate_boolean_name", f"Send only one of {primary} and {alias}.", number, line, primary)
            flags[primary] = "invalid"
            continue
        chosen = primary if primary_on else alias if alias_on else None
        if chosen is None:
            flags[primary] = None
            continue
        raw_flag = data.get(chosen)
        if delimited and isinstance(raw_flag, str):
            raw_flag = raw_flag.strip()
        parsed = parse_bool(raw_flag)
        if parsed is None:
            add(report, "error", "boolean_hygiene", f"{chosen} must be true or false.", number, line, chosen)
            flags[primary] = "invalid"
        else:
            flags[primary] = parsed
    search = flags["enable_search"]
    checkout = flags["enable_checkout"]
    effective_search = True if search is None else search
    if effective_search is False and checkout is True:
        add(report, "error", "checkout_without_search", "enable_search false overrides enable_checkout. Do not set checkout true when search is false.", number, line, "enable_checkout")

    for field in OPTIONAL_URLS:
        if not present(data.get(field)):
            continue
        if https_problem(data.get(field)):
            add(report, "error", "url_not_https", f"{field} must be an absolute HTTPS URL when it is present.", number, line, field)

    images, image_error = additional_images(data.get("additional_image_urls"), delimited)
    if image_error:
        add(report, "error", "additional_image_urls", image_error, number, line, "additional_image_urls")
    else:
        for image in images:
            if https_problem(image if isinstance(image, str) else ""):
                add(report, "error", "url_not_https", "Each additional_image_urls entry must be an absolute HTTPS URL.", number, line, "additional_image_urls")
                break


def detect_format(name, content_type, text):
    suffix = Path(name or "").suffix.lower()
    ctype = (content_type or "").split(";", 1)[0].strip().lower()
    if suffix in {".jsonl", ".ndjson"} or ctype in {"application/x-ndjson", "application/jsonl", "application/ndjson"}:
        return "jsonl"
    if suffix == ".tsv" or ctype in {"text/tab-separated-values", "text/tsv"}:
        return "tsv"
    if suffix == ".csv" or ctype == "text/csv":
        return "csv"
    if suffix == ".json" or ctype == "application/json":
        stripped = text.lstrip("\ufeff").lstrip()
        lines = [line for line in stripped.splitlines() if line.strip()]
        if len(lines) > 1 and all(line.lstrip().startswith("{") for line in lines[:5]):
            return "jsonl"
        return "json"
    stripped = text.lstrip("\ufeff").lstrip()
    lines = [line for line in stripped.splitlines() if line.strip()]
    if lines and all(line.lstrip().startswith("{") for line in lines[:5]) and (len(lines) > 1 or stripped.startswith("{")):
        if len(lines) > 1:
            return "jsonl"
        return "json"
    if stripped.startswith("[") or stripped.startswith("{"):
        return "json"
    first = lines[0] if lines else ""
    if "\t" in first:
        return "tsv"
    return "csv"


def iter_rows(text, fmt):
    body = text.lstrip("\ufeff")
    if fmt == "json":
        data = json.loads(body)
        if isinstance(data, list):
            for index, item in enumerate(data, start=1):
                yield index, index, item
            return
        if isinstance(data, dict):
            yield 1, 1, data
            return
        raise UsageError("A JSON feed must be an object or an array.")
    if fmt == "jsonl":
        seen = 0
        for number, line in enumerate(body.splitlines(), start=1):
            if not line.strip():
                continue
            seen += 1
            yield seen, number, json.loads(line)
        return
    delimiter = "\t" if fmt == "tsv" else ","
    reader = csv.DictReader(io.StringIO(body), delimiter=delimiter)
    if not reader.fieldnames:
        raise UsageError("The delimited feed needs a header row.")
    for index, raw in enumerate(reader, start=1):
        yield index, index + 1, raw


def check_text(text, fmt, source, method):
    report = {
        "checker": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "source": source,
        "format": fmt,
        "paid": False,
        "readOnly": True,
        "method": method,
        "rows": 0,
        "errorCount": 0,
        "warningCount": 0,
        "findingsTruncated": False,
        "findings": [],
        "seenIds": {},
    }
    try:
        for number, line, row in iter_rows(text, fmt):
            report["rows"] += 1
            validate_row(report, row, number, line, fmt in {"csv", "tsv"})
    except json.JSONDecodeError as exc:
        add(report, "error", "feed_parse", f"The feed is not valid {fmt}: {exc.msg}.", None, getattr(exc, "lineno", None))
    except (ValueError, RecursionError):
        add(report, "error", "feed_parse", f"The feed contains an unsupported {fmt} value.")
    except csv.Error as exc:
        add(report, "error", "feed_parse", f"The feed is not valid {fmt}: {exc}.")
    except UsageError as exc:
        add(report, "error", "feed_parse", str(exc))
    if report["rows"] == 0 and report["errorCount"] == 0:
        add(report, "error", "feed_empty", "The feed has no rows.")
    report["ok"] = report["errorCount"] == 0
    report.pop("seenIds", None)
    return report


def format_human(report):
    lines = [
        f"{CHECKER} {VERSION}",
        f"source: {report['source']}",
        f"format: {report['format']}",
        f"rows: {report['rows']}",
        f"ok: {str(report['ok']).lower()}",
        f"errors: {report['errorCount']}",
        f"warnings: {report['warningCount']}",
        "paid: false",
        f"method: {report['method']}",
    ]
    shown = report["findings"][:50]
    for finding in shown:
        where = ""
        if finding.get("row") is not None:
            where = f" row {finding['row']}"
        lines.append("")
        lines.append(f"[{finding['severity']}] {finding['code']}{where}")
        lines.append(finding["message"])
        if finding.get("remediation"):
            lines.append(finding["remediation"])
    hidden = report["errorCount"] + report["warningCount"] - len(shown)
    if hidden > 0:
        lines.append("")
        lines.append(f"{hidden} more findings are omitted from this text. Use --json for up to {MAX_FINDINGS}.")
    return "\n".join(lines) + "\n"


def format_annotation(finding, source):
    message = finding["message"]
    if finding.get("remediation"):
        message += " " + finding["remediation"]

    def escape_message(value):
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    def escape_prop(value):
        return escape_message(value).replace(":", "%3A").replace(",", "%2C")

    props = [f"title={escape_prop(finding['code'])}"]
    if source and not source.startswith("http://") and not source.startswith("https://") and finding.get("line"):
        props.insert(0, f"file={escape_prop(source)}")
        props.insert(1, f"line={finding['line']}")
    level = "warning" if finding["severity"] == "warning" else "error"
    return f"::{level} {','.join(props)}::{escape_message(message)}"


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write("json<<ACP_FEED_JSON\n")
        handle.write(payload)
        if not payload.endswith("\n"):
            handle.write("\n")
        handle.write("ACP_FEED_JSON\n")


def emit(report, as_json, annotations, github, source):
    if as_json:
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(format_human(report))
    if annotations or github:
        for finding in report["findings"]:
            line = format_annotation(finding, source) + "\n"
            sys.stderr.write(line)
            if github and not as_json:
                sys.stdout.write(line)


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="acp_feed_lint.py", description=f"Unpaid read-only product feed lint. Contact: {CONTACT}")
    parser.add_argument("--file", default="")
    parser.add_argument("--url", default="")
    parser.add_argument("--format", default="", choices=["", "json", "jsonl", "csv", "tsv"])
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--annotations", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--allow-http", action="store_true")
    parser.add_argument("--from-env", action="store_true")
    args = parser.parse_args(argv)
    if args.from_env:
        args.file = args.file or os.environ.get("INPUT_FILE", "")
        args.url = args.url or os.environ.get("INPUT_URL", "")
        if args.timeout is None and os.environ.get("INPUT_TIMEOUT_SECONDS"):
            args.timeout = float(os.environ["INPUT_TIMEOUT_SECONDS"])
        if os.environ.get("INPUT_STRICT", "").strip().lower() in {"1", "true", "yes"}:
            args.strict = True
        if not args.format:
            args.format = os.environ.get("INPUT_FORMAT", "")
        args.annotations = True
    if args.timeout is None:
        args.timeout = 20
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise UsageError("Timeout must be a positive, finite number of seconds.")
    if bool(args.file) == bool(args.url):
        raise UsageError(f"Pass exactly one of --file or --url. Contact: {CONTACT}")
    if args.format not in {"", "json", "jsonl", "csv", "tsv"}:
        raise UsageError("--format must be json, jsonl, csv, or tsv.")
    return args


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parse_args(argv)
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except ValueError:
        sys.stderr.write("Timeout must be a number.\n")
        return 2
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    content_type = ""
    method = "local"
    try:
        if args.file:
            path = Path(args.file)
            if not path.is_file():
                sys.stderr.write(f"Feed file not found. Contact: {CONTACT}\n")
                return 2
            with path.open("rb") as handle:
                raw = handle.read(MAX_BODY + 1)
            if len(raw) > MAX_BODY:
                sys.stderr.write("The feed is larger than the read limit.\n")
                return 2
            text = raw.decode("utf-8", "replace")
            source = str(path)
        else:
            text, content_type, source = fetch_url(args.url, args.timeout, args.allow_http)
            method = "GET"
    except UsageError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except OSError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    fmt = args.format or detect_format(source, content_type, text)
    report_source = source if args.file else parse_url(source)._replace(query="", fragment="").geturl()
    report = check_text(text, fmt, report_source, method)
    report["strict"] = bool(args.strict)
    github = args.from_env or os.environ.get("GITHUB_ACTIONS") == "true"
    emit(report, args.json, args.annotations or github, github, source if args.file else "")
    if github:
        write_github_output(report)
    if report["errorCount"]:
        return 1
    if args.strict and report["warningCount"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
