#!/usr/bin/env python3
"""Injected-fetch tests for the read-only external signal collector."""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import tempfile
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


SOURCE = "epistemedeus/x402-data-gateway-skills"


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


def support_routes():
    return {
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

    def test_q_parameter_exact_token_ignores_trending_rows(self):
        trending = [
            {
                "id": "vercel-labs/agent-skills/find-skills",
                "name": "find-skills",
                "source": "vercel-labs/agent-skills",
                "installs": 16683,
            },
            {
                "skillId": "other-skill",
                "name": "other-skill",
                "source": SOURCE,
                "installs": 50,
            },
        ]
        exact = {
            "id": "epistemedeus/x402-data-gateway-skills/web-extract",
            "skillId": "web-extract",
            "name": "web-extract",
            "source": SOURCE,
            "installs": 3,
        }
        routes = support_routes()
        routes["https://skills.sh/api/search?q=web-extract&owner=epistemedeus"] = (
            200, json.dumps({"count": 3, "skills": trending + [exact]}), {},
        )
        routes["https://skills.sh/api/search?q=opengraph-image&owner=epistemedeus"] = (
            200, json.dumps({"count": 2, "skills": trending}), {},
        )
        fetch = ScriptedFetch(routes)
        report = COLLECTOR.collect(
            fetch=fetch,
            token="secret-token",
            with_traffic=False,
            now=NOW,
            skill_names=["web-extract", "opengraph-image"],
        )
        urls = [call["url"] for call in fetch.calls]
        self.assertEqual(urls[0], "https://skills.sh/api/search?q=web-extract&owner=epistemedeus")
        self.assertNotIn(COLLECTOR.SKILLS_OWNER_URL, urls)
        self.assertFalse(any("www.skills.sh" in url for url in urls))
        self.assertTrue(all("q=" in url and "owner=epistemedeus" in url for url in urls if "skills.sh" in url))
        self.assertFalse(any("download" in url or "/api/install" in url for url in urls))
        self.assertFalse(any("/traffic/" in url for url in urls))
        by_id = {row["skillId"]: row for row in report["skills_sh"]["skills"]}
        self.assertEqual(by_id["web-extract"]["installs"], 3)
        self.assertIsNone(by_id["opengraph-image"]["installs"])
        self.assertIn("id or name", by_id["opengraph-image"]["note"])
        self.assertNotIn("16683", json.dumps(by_id))
        self.assertNotEqual(by_id["web-extract"]["installs"], 50)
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
        addresses = [
            token.strip("()[]<>.,")
            for token in report["scorecard_markdown"].split()
            if "@" in token
        ]
        self.assertTrue(addresses)
        self.assertTrue(all(token == "contact@neomorphic.io" for token in addresses))
        github_calls = [call for call in fetch.calls if "api.github.com" in call["url"]]
        self.assertNotIn("Authorization", github_calls[0]["headers"])
        skill_calls = [call for call in fetch.calls if "skills.sh" in call["url"]]
        self.assertTrue(all("Authorization" not in call["headers"] for call in skill_calls))

    def test_missing_q_does_not_attach_installs(self):
        document = {
            "count": 1,
            "skills": [{
                "id": "web-extract",
                "name": "web-extract",
                "skillId": "web-extract",
                "source": SOURCE,
                "installs": 9,
            }],
        }
        bare = "https://skills.sh/api/search?owner=epistemedeus"
        self.assertIsNone(COLLECTOR.installs_for_query(bare, "web-extract", document))
        self.assertIsNone(COLLECTOR.installs_for_query(bare + "&q=", "web-extract", document))
        self.assertIsNone(COLLECTOR.installs_for_query(
            "https://skills.sh/api/search?q=other-skill&owner=epistemedeus",
            "web-extract",
            document,
        ))
        self.assertEqual(COLLECTOR.installs_for_query(
            "https://skills.sh/api/search?q=web-extract&owner=epistemedeus",
            "web-extract",
            document,
        ), 9)
        self.assertFalse(COLLECTOR.row_matches_skill(
            {"id": "find-skills", "name": "find-skills", "source": "vercel-labs/agent-skills", "installs": 99},
            "web-extract",
        ))
        self.assertFalse(COLLECTOR.row_matches_skill(
            {"skillId": "other-skill", "name": "other-skill", "source": SOURCE, "installs": 50},
            "web-extract",
        ))

    def test_listing_requires_repository_scope_and_a_usable_response(self):
        def fetch(url, _headers):
            name = COLLECTOR.query_token(url)
            if name == "unscoped":
                return 200, json.dumps({"skills": [{"name": name, "installs": 42}]}), {}
            if name == "conflicting":
                return 200, json.dumps({"skills": [{"name": name, "skillId": "other", "source": SOURCE}]}), {}
            if name == "unavailable":
                return 503, json.dumps({"skills": [{"skillId": name, "source": SOURCE}]}), {}
            return 200, json.dumps({"skills": [{"skillId": name, "source": SOURCE}]}), {}

        names = ["unscoped", "conflicting", "unavailable", "valid"]
        rows = COLLECTOR.collect_skills(fetch, {}, names)["skills"]
        self.assertEqual([row["listing_status"] for row in rows], ["unlisted", "unlisted", "unknown", "listed"])
        self.assertTrue(all(row["installs"] is None for row in rows))

    def test_dynamic_discovery_reads_main_skill_md_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("alpha-skill", "beta-skill"):
                folder = root / "skills" / name
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text("---\nname: " + name + "\n---\n", encoding="utf-8")
            loose = root / "skills" / "notes-only"
            loose.mkdir()
            (loose / "README.md").write_text("no skill file\n", encoding="utf-8")
            hidden = root / "plugins" / "extra" / "skills" / "hidden-skill"
            hidden.mkdir(parents=True)
            (hidden / "SKILL.md").write_text("# hidden\n", encoding="utf-8")
            self.assertEqual(COLLECTOR.discover_skill_names(root), ["alpha-skill", "beta-skill"])

            subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "contact@neomorphic.io"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "signal-test"], cwd=root, check=True)
            subprocess.run(["git", "add", "skills/alpha-skill", "skills/beta-skill"], cwd=root, check=True)
            subprocess.run(
                ["git", "commit", "-m", "skills on main"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            extra = root / "skills" / "not-on-main"
            extra.mkdir()
            (extra / "SKILL.md").write_text("# not on main\n", encoding="utf-8")
            self.assertEqual(COLLECTOR.discover_skill_names(root), ["alpha-skill", "beta-skill"])

        routes = support_routes()
        for name, installs in (("alpha-skill", 2), ("beta-skill", None)):
            body = {"count": 1, "skills": []}
            if installs is not None:
                body["skills"].append({
                    "name": name,
                    "id": name,
                    "source": SOURCE,
                    "installs": installs,
                })
            else:
                body["skills"].append({
                    "name": "unrelated-trending",
                    "id": "unrelated-trending",
                    "source": "other/repo",
                    "installs": 1000,
                })
            routes[f"https://skills.sh/api/search?q={name}&owner=epistemedeus"] = (
                200, json.dumps(body), {},
            )
        fetch = ScriptedFetch(routes)
        report = COLLECTOR.collect(
            fetch=fetch,
            token="",
            with_traffic=False,
            now=NOW,
            skill_names=["beta-skill", "alpha-skill", "alpha-skill"],
        )
        queried = [call["url"] for call in fetch.calls if "skills.sh" in call["url"]]
        self.assertEqual(queried, [
            "https://skills.sh/api/search?q=beta-skill&owner=epistemedeus",
            "https://skills.sh/api/search?q=alpha-skill&owner=epistemedeus",
        ])
        by_id = {row["skillId"]: row for row in report["skills_sh"]["skills"]}
        self.assertEqual(by_id["alpha-skill"]["installs"], 2)
        self.assertIsNone(by_id["beta-skill"]["installs"])
        self.assertEqual(report["skills_sh"]["discovered_from"], "skills/*/SKILL.md on main")
        live = COLLECTOR.discover_skill_names(ROOT)
        self.assertIn("mcp-wire-check", live)
        self.assertIn("a2a-card-lint", live)
        self.assertIn("x402-cors-and-tags-check", live)
        self.assertNotIn("samedaydesk-remote-mcp", live)
        self.assertGreaterEqual(len(live), 29)
        for name in live:
            self.assertTrue((ROOT / "skills" / name / "SKILL.md").is_file())

    def test_owner_array_skips_directory_and_traffic_needs_push(self):
        routes = {
            "https://skills.sh/api/search?q=web-extract&owner=epistemedeus": (
                200,
                json.dumps({
                    "count": 2,
                    "skills": [{
                        "id": "find-skills",
                        "name": "find-skills",
                        "source": "someone/else",
                        "installs": 9,
                    }, {
                        "skillId": "web-extract",
                        "name": "web-extract",
                        "source": "epistemedeus/x402-data-gateway-skills",
                        "installs": 1,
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
        report = COLLECTOR.collect(
            fetch=fetch,
            token="token",
            with_traffic=False,
            now=NOW,
            skill_names=["web-extract"],
        )
        urls = [call["url"] for call in fetch.calls]
        self.assertNotIn(COLLECTOR.SKILLS_OWNER_URL, urls)
        self.assertFalse(any("www.skills.sh" in url for url in urls))
        self.assertEqual(urls[0], "https://skills.sh/api/search?q=web-extract&owner=epistemedeus")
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
        with_traffic = COLLECTOR.collect(
            fetch=pushed, token="token", with_traffic=True, now=NOW, skill_names=["web-extract"],
        )
        self.assertTrue(with_traffic["github"]["traffic"]["fetched"])
        self.assertEqual(with_traffic["github"]["traffic"]["views"]["count"], 1)
        denied_routes = dict(routes)
        denied_routes["https://api.github.com/repos/epistemedeus/x402-data-gateway-skills"] = (
            200, json.dumps(github_body(push=False)), {},
        )
        denied = ScriptedFetch(denied_routes)
        denied_report = COLLECTOR.collect(
            fetch=denied, token="token", with_traffic=True, now=NOW, skill_names=["web-extract"],
        )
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

        report = COLLECTOR.collect(
            fetch=fetch, token="", with_traffic=True, now=NOW, skill_names=["web-extract"],
        )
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
            if url.startswith("https://skills.sh/api/search?"):
                if "q=" not in url or "owner=epistemedeus" not in url:
                    raise AssertionError(url)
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
        skill_calls = [url for url in calls if url.startswith("https://skills.sh/")]
        self.assertEqual(skill_calls, [
            COLLECTOR.skill_search_url(name) for name in COLLECTOR.discover_skill_names(ROOT)
        ])
        self.assertNotIn(COLLECTOR.SKILLS_OWNER_URL, calls)
        self.assertGreaterEqual(payload["skills_sh"]["discovered_count"], 29)
        self.assertNotIn("\u2014", stdout.getvalue())
        self.assertNotIn("\u2013", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
