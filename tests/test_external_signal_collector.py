#!/usr/bin/env python3
"""Injected-fetch tests for the read-only external signal collector."""

from __future__ import annotations

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 3, 1, 23, tzinfo=timezone.utc)


def load():
    path = ROOT / "tools" / "external_signal_collector.py"
    spec = importlib.util.spec_from_file_location("external_signal_collector", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


COLLECTOR = load()


class ScriptedFetch:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def __call__(self, url, headers):
        self.calls.append({"url": url, "headers": dict(headers)})
        matches = [prefix for prefix in self.routes if url == prefix or url.startswith(prefix)]
        if not matches:
            raise AssertionError(f"unexpected URL {url}")
        prefix = max(matches, key=len)
        status, body, response_headers = self.routes[prefix]
        if isinstance(body, str):
            body = body.encode()
        return status, body, response_headers


def github_body(push=False):
    return {
        "stargazers_count": 0,
        "forks_count": 0,
        "open_issues_count": 9,
        "watchers_count": 0,
        "subscribers_count": 0,
        "permissions": {"push": push, "pull": True},
    }


def units_body():
    def row(unit_id, observed):
        return {
            "id": unit_id,
            "extensions": {"neomorphic:observed_at": observed},
        }
    return {"data": [
        row("ku_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "2026-12-01"),
        row("ku_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "2026-12-02"),
        row("ku_cccccccccccccccccccccccccccccccc", "2026-12-02"),
    ]}


class ExternalSignalCollectorTest(unittest.TestCase):
    def test_telemetry_output_only_copies_supported_aggregate_fields(self):
        def get(_url, _headers):
            return 200, json.dumps({
                "schema": "neomorphic.lab.demand-telemetry.summary.v1",
                "qaExcludedCount": 2,
                "windows": {"d7": {"knowledgeQueries": [{"query": "fixture-private-query"}]}},
                "coverage": {"storage": "memory", "observedSince": "2026-12-03T00:00:00Z"},
            }), {}

        telemetry = COLLECTOR.collect_telemetry(get, {})
        self.assertTrue(telemetry["deployed"])
        self.assertEqual(telemetry["summary"], {
            "qaExcludedCount": 2, "storage": "memory", "observedSince": "2026-12-03T00:00:00Z",
        })
        self.assertNotIn("fixture-private-query", json.dumps(telemetry))

    def test_redirect_is_bound_to_the_public_source_and_never_forwards_auth(self):
        url = COLLECTOR.GITHUB_URL
        self.assertIsNone(COLLECTOR.next_url(url, "https://skills.sh/elsewhere", {}))
        self.assertIsNone(COLLECTOR.next_url(url, "/next", {"Authorization": "Bearer fixture"}))
        self.assertIsNone(COLLECTOR.next_url(url, "https://user@api.github.com/next", {}))
        self.assertEqual(COLLECTOR.next_url(COLLECTOR.SKILLS_OWNER_URL, "https://www.skills.sh/next", {}),
                         "https://www.skills.sh/next")

    def test_owner_search_fallback_is_read_only_and_exact(self):
        page = (
            '<a href="/epistemedeus/x402-data-gateway-skills/web-extract">web-extract</a>'
            '<a href="/epistemedeus/x402-data-gateway-skills/opengraph-image">opengraph-image</a>'
            "8<!-- --> total installs"
        )
        routes = {
            "https://skills.sh/api/search?owner=epistemedeus": (
                400, '{"error":"Query must be at least 2 characters"}', {},
            ),
            "https://www.skills.sh/epistemedeus/x402-data-gateway-skills": (200, page, {}),
            "https://skills.sh/api/search?q=web-extract&owner=epistemedeus": (
                200,
                json.dumps({
                    "count": 1,
                    "skills": [{
                        "skillId": "web-extract",
                        "name": "web-extract",
                        "source": "epistemedeus/x402-data-gateway-skills",
                        "installs": 3,
                    }],
                }),
                {},
            ),
            "https://skills.sh/api/search?q=opengraph-image&owner=epistemedeus": (
                200, '{"count":0,"skills":[]}', {},
            ),
            "https://api.github.com/repos/epistemedeus/x402-data-gateway-skills": (
                200, json.dumps(github_body()), {},
            ),
            "https://neomorphic.io/commons/units.json": (200, json.dumps(units_body()), {}),
            "https://api.neomorphic.io/api/lab/v1/telemetry/summary": (
                404,
                '{"title":"Experiment Not Found","detail":"no experiment slug telemetry"}',
                {},
            ),
        }
        fetch = ScriptedFetch(routes)
        report = COLLECTOR.collect(fetch=fetch, token="secret-token", with_traffic=False, now=NOW)
        urls = [call["url"] for call in fetch.calls]
        self.assertEqual(urls[0], "https://skills.sh/api/search?owner=epistemedeus")
        self.assertTrue(any(url.startswith("https://skills.sh/api/search?q=") for url in urls))
        self.assertFalse(any("download" in url or "/api/install" in url for url in urls))
        self.assertFalse(any("/traffic/" in url for url in urls))
        by_id = {row["skillId"]: row for row in report["skills_sh"]["skills"]}
        self.assertEqual(by_id["web-extract"]["installs"], 3)
        self.assertIsNone(by_id["opengraph-image"]["installs"])
        self.assertIn("no exact match", by_id["opengraph-image"]["note"])
        self.assertEqual(report["skills_sh"]["directory_total_installs_text"], "8 total installs")
        self.assertEqual(report["github"]["stars"], 0)
        self.assertEqual(report["github"]["forks"], 0)
        self.assertEqual(report["github"]["open_issues_count"], 9)
        self.assertEqual(report["github"]["watchers_count"], 0)
        self.assertTrue(report["github"]["open_issues_count_includes_pull_requests"])
        self.assertFalse(report["github"]["traffic"]["fetched"])
        self.assertEqual(report["commons"]["total_units"], 3)
        self.assertEqual(report["commons"]["latest_observed_on"], "2026-12-02")
        self.assertEqual(report["commons"]["latest_batch_ids"], [
            "ku_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            "ku_cccccccccccccccccccccccccccccccc",
        ])
        self.assertFalse(report["telemetry"]["deployed"])
        self.assertEqual(report["telemetry"]["status"], 404)
        self.assertIs(report["network_write"], False)
        self.assertEqual(report["installs_performed"], 0)
        self.assertNotIn("secret-token", json.dumps(report))
        self.assertNotIn("\u2014", report["scorecard_markdown"])
        self.assertNotIn("\u2013", report["scorecard_markdown"])
        self.assertIn("web-extract", report["scorecard_markdown"])
        self.assertIn("contact@neomorphic.io", report["scorecard_markdown"])
        github_calls = [call for call in fetch.calls if "api.github.com" in call["url"]]
        self.assertNotIn("Authorization", github_calls[0]["headers"])
        skill_calls = [call for call in fetch.calls if "skills.sh" in call["url"]]
        self.assertTrue(all("Authorization" not in call["headers"] for call in skill_calls))

    def test_owner_array_skips_directory_and_traffic_needs_push(self):
        routes = {
            "https://skills.sh/api/search?owner=epistemedeus": (
                200,
                json.dumps({
                    "count": 1,
                    "skills": [{
                        "skillId": "web-extract",
                        "source": "epistemedeus/x402-data-gateway-skills",
                        "installs": 1,
                    }, {
                        "skillId": "other",
                        "source": "someone/else",
                        "installs": 9,
                    }],
                }),
                {},
            ),
            "https://api.github.com/repos/epistemedeus/x402-data-gateway-skills": (
                200, json.dumps(github_body(push=False)), {"x-oauth-scopes": "public_repo"},
            ),
            "https://neomorphic.io/commons/units.json": (200, json.dumps(units_body()), {}),
            "https://api.neomorphic.io/api/lab/v1/telemetry/summary": (
                200, '{"schema":"neomorphic.lab.demand-telemetry.summary.v1","qaExcludedCount":0}', {},
            ),
        }
        fetch = ScriptedFetch(routes)
        report = COLLECTOR.collect(fetch=fetch, token="token", with_traffic=False, now=NOW)
        urls = [call["url"] for call in fetch.calls]
        self.assertFalse(any("www.skills.sh" in url for url in urls))
        self.assertEqual(len(report["skills_sh"]["skills"]), 1)
        self.assertEqual(report["skills_sh"]["skills"][0]["installs"], 1)
        self.assertTrue(report["telemetry"]["deployed"])
        self.assertTrue(report["github"]["push_access"])
        self.assertFalse(report["github"]["traffic"]["fetched"])

        pushed = ScriptedFetch({
            **routes,
            "https://api.github.com/repos/epistemedeus/x402-data-gateway-skills/traffic/views": (
                200, '{"count":1,"uniques":1}', {},
            ),
            "https://api.github.com/repos/epistemedeus/x402-data-gateway-skills/traffic/clones": (
                200, '{"count":2,"uniques":1}', {},
            ),
        })
        pushed.routes["https://api.github.com/repos/epistemedeus/x402-data-gateway-skills"] = (
            200, json.dumps(github_body(push=True)), {},
        )
        with_traffic = COLLECTOR.collect(fetch=pushed, token="token", with_traffic=True, now=NOW)
        self.assertTrue(with_traffic["github"]["traffic"]["fetched"])
        self.assertEqual(with_traffic["github"]["traffic"]["views"]["count"], 1)
        denied_routes = dict(routes)
        denied_routes["https://api.github.com/repos/epistemedeus/x402-data-gateway-skills"] = (
            200, json.dumps(github_body(push=False)), {},
        )
        denied = ScriptedFetch(denied_routes)
        denied_report = COLLECTOR.collect(fetch=denied, token="token", with_traffic=True, now=NOW)
        self.assertFalse(any("/traffic/" in call["url"] for call in denied.calls))
        self.assertIn("push access", denied_report["github"]["traffic"]["reason"])

    def test_telemetry_failure_does_not_drop_the_scorecard(self):
        def fetch(url, headers):
            if url.endswith("/telemetry/summary"):
                raise TimeoutError("timed out")
            if "github.com" in url:
                return 200, json.dumps(github_body()).encode(), {}
            if "units.json" in url:
                return 200, json.dumps(units_body()).encode(), {}
            return 400, b'{"error":"Query must be at least 2 characters"}', {}

        report = COLLECTOR.collect(fetch=fetch, token="", with_traffic=True, now=NOW)
        self.assertFalse(report["telemetry"]["deployed"])
        self.assertIn("TimeoutError", report["telemetry"]["fallback"])
        self.assertEqual(report["commons"]["total_units"], 3)
        self.assertIn("GITHUB_TOKEN is unset", report["github"]["traffic"]["reason"])

    def test_cli_json_uses_get_and_writes_nothing(self):
        source = (ROOT / "tools" / "external_signal_collector.py").read_text(encoding="utf-8")
        self.assertIn('method="GET"', source)
        self.assertNotIn('method="POST"', source)
        self.assertIn("contact@neomorphic.io", source)
        calls = []

        def http_get(url, headers, timeout=30):
            calls.append(url)
            if url == COLLECTOR.SKILLS_OWNER_URL:
                return 200, b'{"skills":[],"count":0}', {}
            if url == COLLECTOR.GITHUB_URL:
                return 200, json.dumps(github_body()).encode(), {}
            if url == COLLECTOR.UNITS_URL:
                return 200, json.dumps({"data": []}).encode(), {}
            if url == COLLECTOR.TELEMETRY_URL:
                return 404, b'{"title":"Experiment Not Found"}', {}
            raise AssertionError(url)

        original = COLLECTOR.http_get
        COLLECTOR.http_get = http_get
        try:
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = COLLECTOR.main(["--json"])
        finally:
            COLLECTOR.http_get = original
        self.assertEqual(code, 0)
        payload = json.loads(stdout.getvalue())
        self.assertIn("scorecard_markdown", payload)
        self.assertEqual(payload["commons"]["total_units"], 0)
        self.assertFalse(any("/traffic/" in url for url in calls))


if __name__ == "__main__":
    unittest.main()
