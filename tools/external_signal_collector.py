#!/usr/bin/env python3
"""Read-only scorecard for skills.sh, GitHub, Commons, and Lab telemetry.

No install. No POST. No file write. Contact: contact@neomorphic.io
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

CHECKER = "external-signal-collector"
VERSION = "0.1.0"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"

OWNER = "epistemedeus"
REPO = "x402-data-gateway-skills"
SOURCE = f"{OWNER}/{REPO}"
SKILLS_OWNER_URL = "https://skills.sh/api/search?owner=epistemedeus"
DIRECTORY_URL = "https://www.skills.sh/epistemedeus/x402-data-gateway-skills"
GITHUB_URL = f"https://api.github.com/repos/{OWNER}/{REPO}"
UNITS_URL = "https://neomorphic.io/commons/units.json"
TELEMETRY_URL = "https://api.neomorphic.io/api/lab/v1/telemetry/summary"

SLUG_RE = re.compile(r"/epistemedeus/x402-data-gateway-skills/([a-z0-9][a-z0-9-]*)")
TOTAL_RE = re.compile(r"(\d+)\s*(?:<!--\s*-->)?\s*total installs")


def decode(body):
    if isinstance(body, bytes):
        return body.decode("utf-8", "replace")
    return str(body or "")


def try_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def http_get(url, headers, timeout=30):
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read()
            response_headers = {key.lower(): value for key, value in response.headers.items()}
            return response.status, payload, response_headers
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        response_headers = {key.lower(): value for key, value in exc.headers.items()}
        return exc.code, payload, response_headers


def base_headers():
    return {"Accept": "application/json", "User-Agent": USER_AGENT}


def directory_slugs(text):
    found = []
    for slug in SLUG_RE.findall(text):
        if slug not in found:
            found.append(slug)
    return sorted(found)


def directory_total(text):
    match = TOTAL_RE.search(text)
    return match.group(0).replace("<!-- -->", "").replace("  ", " ").strip() if match else ""


def exact_rows(items):
    rows = []
    seen = set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        if item.get("source") != SOURCE:
            continue
        skill_id = item.get("skillId") or item.get("name")
        if not isinstance(skill_id, str) or skill_id in seen:
            continue
        seen.add(skill_id)
        installs = item.get("installs") if isinstance(item.get("installs"), int) else None
        rows.append({
            "skillId": skill_id,
            "source": SOURCE,
            "installs": installs,
            "search_status": 200,
        })
    return rows


def collect_skills(fetch, headers):
    status, body, _headers = fetch(SKILLS_OWNER_URL, headers)
    document = try_json(decode(body))
    result = {"url": SKILLS_OWNER_URL, "status": status, "skills": []}
    if status == 200 and isinstance(document, dict) and isinstance(document.get("skills"), list):
        result["skills"] = exact_rows(document["skills"])
        result["count"] = document.get("count")
        result["method"] = "The owner search URL returned a skills array."
        return result
    error = document.get("error") if isinstance(document, dict) and isinstance(document.get("error"), str) else ""
    result["error"] = error
    result["method"] = (
        "The owner search URL did not return a skills array. "
        "Skill ids were read from the public directory page, then each id was queried "
        "on the same search endpoint with owner=epistemedeus. "
        "installs is set only for an exact source and skillId match."
    )
    page_headers = dict(headers)
    page_headers["Accept"] = "text/html"
    page_status, page_body, _page_headers = fetch(DIRECTORY_URL, page_headers)
    page = decode(page_body)
    result["directory_url"] = DIRECTORY_URL
    result["directory_status"] = page_status
    result["directory_total_installs_text"] = directory_total(page)
    skills = []
    for slug in directory_slugs(page):
        url = "https://skills.sh/api/search?q=" + urllib.parse.quote(slug) + "&owner=epistemedeus"
        search_status, search_body, _search_headers = fetch(url, headers)
        search = try_json(decode(search_body))
        match = None
        count = None
        if isinstance(search, dict):
            count = search.get("count")
            for item in search.get("skills") or []:
                if not isinstance(item, dict) or item.get("source") != SOURCE:
                    continue
                if item.get("skillId") == slug or item.get("name") == slug:
                    match = item
                    break
        installs = match.get("installs") if isinstance(match, dict) and isinstance(match.get("installs"), int) else None
        row = {
            "skillId": slug,
            "source": SOURCE,
            "search_url": url,
            "search_status": search_status,
            "search_count": count,
            "installs": installs,
        }
        if match is None:
            row["note"] = "The directory lists this slug. The owner search returned no exact match."
        skills.append(row)
    result["skills"] = skills
    return result


def push_access(document, response_headers):
    permissions = document.get("permissions") if isinstance(document, dict) and isinstance(document.get("permissions"), dict) else {}
    if permissions.get("push") is True:
        return True
    raw = ""
    for key, value in (response_headers or {}).items():
        if str(key).lower() == "x-oauth-scopes":
            raw = value
            break
    scopes = {part.strip() for part in str(raw).split(",") if part.strip()}
    return "repo" in scopes or "public_repo" in scopes


def collect_github(fetch, headers, token, with_traffic):
    github_headers = dict(headers)
    github_headers["Accept"] = "application/vnd.github+json"
    if token:
        github_headers["Authorization"] = "Bearer " + token
    status, body, response_headers = fetch(GITHUB_URL, github_headers)
    document = try_json(decode(body)) or {}
    if not isinstance(document, dict):
        document = {}
    has_push = push_access(document, response_headers)
    traffic = {"requested": bool(with_traffic), "fetched": False, "reason": ""}
    result = {
        "url": GITHUB_URL,
        "status": status,
        "stars": document.get("stargazers_count"),
        "forks": document.get("forks_count"),
        "open_issues_count": document.get("open_issues_count"),
        "watchers_count": document.get("watchers_count"),
        "subscribers_count": document.get("subscribers_count"),
        "open_issues_count_includes_pull_requests": True,
        "push_access": has_push,
        "traffic": traffic,
    }
    if not with_traffic:
        traffic["reason"] = "Traffic stays unread unless --with-traffic is passed and the token has push access."
        return result
    if not token:
        traffic["reason"] = "GITHUB_TOKEN is unset."
        return result
    if not has_push:
        traffic["reason"] = "GITHUB_TOKEN does not have push access on this repository."
        return result
    views_url = GITHUB_URL + "/traffic/views"
    clones_url = GITHUB_URL + "/traffic/clones"
    views_status, views_body, _views_headers = fetch(views_url, github_headers)
    clones_status, clones_body, _clones_headers = fetch(clones_url, github_headers)
    traffic["views_status"] = views_status
    traffic["clones_status"] = clones_status
    traffic["fetched"] = views_status == 200 and clones_status == 200
    traffic["views"] = try_json(decode(views_body)) if views_status == 200 else None
    traffic["clones"] = try_json(decode(clones_body)) if clones_status == 200 else None
    if not traffic["fetched"]:
        traffic["reason"] = "Traffic read did not return HTTP 200."
    return result


def collect_commons(fetch, headers):
    status, body, _headers = fetch(UNITS_URL, headers)
    document = try_json(decode(body)) or {}
    data = document.get("data") if isinstance(document, dict) else None
    if not isinstance(data, list):
        return {
            "url": UNITS_URL,
            "status": status,
            "total_units": None,
            "latest_batch_ids": [],
            "error": "units document has no data array",
        }
    dates = []
    for record in data:
        extensions = record.get("extensions") if isinstance(record, dict) else {}
        observed = extensions.get("neomorphic:observed_at") if isinstance(extensions, dict) else None
        if isinstance(observed, str) and observed:
            dates.append(observed)
    latest = max(dates) if dates else None
    ids = []
    if latest:
        for record in data:
            extensions = record.get("extensions") if isinstance(record, dict) else {}
            if isinstance(extensions, dict) and extensions.get("neomorphic:observed_at") == latest and isinstance(record.get("id"), str):
                ids.append(record["id"])
    return {
        "url": UNITS_URL,
        "status": status,
        "total_units": len(data),
        "latest_observed_on": latest,
        "latest_batch_ids": sorted(ids),
        "batch_note": "The live file has no batch id. latest_batch_ids are the unit ids whose neomorphic:observed_at equals the newest date.",
    }


def collect_telemetry(fetch, headers):
    try:
        status, body, _headers = fetch(TELEMETRY_URL, headers)
    except Exception as exc:
        return {
            "url": TELEMETRY_URL,
            "deployed": False,
            "status": None,
            "fallback": f"The telemetry summary was not reached ({type(exc).__name__}).",
        }
    document = try_json(decode(body))
    if status != 200:
        title = document.get("title") if isinstance(document, dict) and isinstance(document.get("title"), str) else ""
        return {
            "url": TELEMETRY_URL,
            "deployed": False,
            "status": status,
            "fallback": "The telemetry summary is not deployed. The scorecard continues without it.",
            "title": title,
        }
    return {"url": TELEMETRY_URL, "deployed": True, "status": 200, "summary": document}


def render_markdown(report):
    skills = report["skills_sh"]
    lines = [
        "# External signal scorecard",
        "",
        f"Collected at: {report['collected_at']}",
        "Read only. No install. No network write.",
        "",
        "## skills.sh",
        "",
        f"- URL: {skills['url']}",
        f"- HTTP: {skills['status']}",
    ]
    if skills.get("error"):
        lines.append(f"- Owner search error: {skills['error']}")
    if skills.get("directory_url"):
        lines.append(f"- Directory: {skills['directory_url']} HTTP {skills.get('directory_status')}")
    if skills.get("directory_total_installs_text"):
        lines.append(f"- Directory text: {skills['directory_total_installs_text']}")
    lines.append(f"- Method: {skills.get('method', '')}")
    lines.append("")
    if skills["skills"]:
        for row in skills["skills"]:
            installs = "absent" if row.get("installs") is None else str(row["installs"])
            lines.append(f"- {row['skillId']}: installs {installs}")
    else:
        lines.append("- No skills were listed.")
    github = report["github"]
    lines.extend([
        "",
        "## GitHub",
        "",
        f"- URL: {github['url']}",
        f"- HTTP: {github['status']}",
        f"- stars: {github['stars']}",
        f"- forks: {github['forks']}",
        f"- open_issues_count: {github['open_issues_count']} (this GitHub field includes pull requests)",
        f"- watchers_count: {github['watchers_count']}",
        f"- subscribers_count: {github['subscribers_count']}",
        f"- traffic requested: {str(github['traffic']['requested']).lower()}",
        f"- traffic fetched: {str(github['traffic']['fetched']).lower()}",
    ])
    if github["traffic"].get("reason"):
        lines.append(f"- traffic note: {github['traffic']['reason']}")
    commons = report["commons"]
    lines.extend([
        "",
        "## Commons",
        "",
        f"- URL: {commons['url']}",
        f"- HTTP: {commons['status']}",
        f"- total live units: {commons.get('total_units')}",
        f"- latest observed on: {commons.get('latest_observed_on')}",
        f"- latest batch id count: {len(commons.get('latest_batch_ids') or [])}",
        f"- note: {commons.get('batch_note', commons.get('error', ''))}",
    ])
    telemetry = report["telemetry"]
    lines.extend([
        "",
        "## Lab telemetry",
        "",
        f"- URL: {telemetry['url']}",
        f"- deployed: {str(telemetry['deployed']).lower()}",
        f"- HTTP: {telemetry.get('status')}",
    ])
    if telemetry.get("fallback"):
        lines.append(f"- fallback: {telemetry['fallback']}")
    if telemetry.get("title"):
        lines.append(f"- title: {telemetry['title']}")
    lines.extend(["", f"Contact: {CONTACT}", ""])
    return "\n".join(lines)


def collect(fetch=None, token="", with_traffic=False, now=None):
    getter = fetch or http_get
    headers = base_headers()
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc).replace(microsecond=0)
    report = {
        "checker": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "read_only": True,
        "network_write": False,
        "installs_performed": 0,
        "collected_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skills_sh": collect_skills(getter, headers),
        "github": collect_github(getter, headers, token, with_traffic),
        "commons": collect_commons(getter, headers),
        "telemetry": collect_telemetry(getter, headers),
    }
    report["scorecard_markdown"] = render_markdown(report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="external_signal_collector.py",
        description=f"Read-only external signal scorecard. Contact: {CONTACT}",
    )
    parser.add_argument("--json", action="store_true", help="Print the JSON scorecard.")
    parser.add_argument(
        "--with-traffic",
        action="store_true",
        help="Read GitHub traffic views and clones only when GITHUB_TOKEN has push access.",
    )
    args = parser.parse_args(argv)
    report = collect(token=os.environ.get("GITHUB_TOKEN", ""), with_traffic=args.with_traffic)
    if args.json:
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(report["scorecard_markdown"])
        if not report["scorecard_markdown"].endswith("\n"):
            sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
