#!/usr/bin/env python3
"""Checks for the EXP-016 handback cards and the launch-386 drafts."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LAUNCH = ROOT / "docs" / "launch-386"
INDEX_PATH = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
JSON_PATH = HERE / "top-20-handback-cards.json"
MARKDOWN_PATH = HERE / "TOP-20-HANDBACK-CARDS.md"

EM = "\u2014"
EN = "\u2013"
EXTRA_DASHES = ("\u2010", "\u2011", "\u2012", "\u2015", "\u2212")
ABUSE = "abuse" + "@"
LLC = "Neomorphic " + "LLC"
STALE_RES = (
    re.compile(r"\b404\b"),
    re.compile(r"\b186\b"),
    re.compile(r"\b24518\b"),
    re.compile(r"\b24,518\b"),
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
PITCH = ("signup", "sign up", "subscribe", "buy now", "book a demo")
CARD_FIELDS = (
    "rank",
    "id",
    "source_id",
    "protocol",
    "url",
    "host",
    "verdict",
    "http_status",
    "fetched_at",
    "dead_host",
    "parked",
    "posted",
    "external_posts",
    "tier",
    "impact_score",
    "impact_reasons",
    "word_count",
    "measurements",
    "check_command",
    "badge_url",
    "body",
)
MEASUREMENT_FIELDS = (
    "raw_payment_required_line_bytes",
    "payment_required_value_bytes",
    "full_response_header_bytes",
    "bazaar_header_ready",
    "finding_codes",
)


def load_module():
    spec = importlib.util.spec_from_file_location(
        "generate_fix_cards", HERE / "generate_fix_cards.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FixYourScoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()
        cls.index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        cls.report = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        cls.markdown = MARKDOWN_PATH.read_text(encoding="utf-8")
        cls.by_url = {row["url"]: row for row in cls.index["results"]}

    def test_outputs_match_a_fresh_run(self):
        fresh = self.mod.build_report(self.index)
        self.assertEqual(fresh, self.report)
        self.assertEqual(self.mod.render_markdown(fresh), self.markdown)
        again = self.mod.build_report(self.index)
        self.assertEqual(fresh, again)

    def test_schema_and_twenty_cards(self):
        self.assertEqual(self.report["schema"], "fix-your-score-v1.top20")
        self.assertEqual(self.report["experiment"], "EXP-016")
        self.assertEqual(self.report["contact"], "contact@neomorphic.io")
        self.assertIs(self.report["posted"], False)
        self.assertEqual(self.report["external_posts"], 0)
        self.assertEqual(self.report["posts"], [])
        self.assertEqual(self.report["targets_in_index"], 386)
        self.assertEqual(self.index["counts"]["targets"], 386)
        self.assertEqual(self.report["source_artifact"], "2026-12-03-v4")
        self.assertEqual(
            self.report["research_method_index"], "x-twitter-agentic-research v1.5"
        )
        self.assertEqual(
            self.report["research_method_loop"], "x-twitter-agentic-research v1.6"
        )
        self.assertGreaterEqual(self.report["eligible_failing_rows"], 20)
        cards = self.report["cards"]
        self.assertEqual(len(cards), 20)
        self.assertEqual([card["rank"] for card in cards], list(range(1, 21)))
        ids = [card["id"] for card in cards]
        self.assertEqual(len(ids), len(set(ids)))
        urls = [card["url"] for card in cards]
        self.assertEqual(len(urls), len(set(urls)))

    def test_each_card_is_a_live_measurement(self):
        dead_urls = {item.get("url") for item in self.index.get("filtered_dead_hosts") or []}
        not_live = {item.get("url") for item in self.index.get("filtered_not_live") or []}
        scores = []
        lines = []
        for card in self.report["cards"]:
            for field in CARD_FIELDS:
                self.assertIn(field, card)
            for field in MEASUREMENT_FIELDS:
                self.assertIn(field, card["measurements"])
            self.assertIn(card["protocol"], ("x402", "mcp", "a2a"))
            self.assertIs(card["posted"], False)
            self.assertIs(card["dead_host"], False)
            self.assertIs(card["parked"], False)
            self.assertEqual(card["external_posts"], 0)
            self.assertEqual(card["tier"], 1)
            self.assertIsInstance(card["http_status"], int)
            self.assertNotIn(card["url"], dead_urls)
            self.assertNotIn(card["url"], not_live)
            row = self.by_url[card["url"]]
            self.assertFalse(row.get("dead_host"))
            self.assertEqual(card["http_status"], row["status"])
            self.assertEqual(card["verdict"], row["verdict"])
            self.assertEqual(card["fetched_at"], row["fetched_at"])
            self.assertEqual(card["host"], urlparse(card["url"]).hostname)
            self.assertEqual(
                card["badge_url"],
                "https://api.neomorphic.io/api/lab/v1/conformance-index/badge.svg?host="
                + card["host"],
            )
            measured = card["measurements"]
            for key in (
                "raw_payment_required_line_bytes",
                "payment_required_value_bytes",
                "full_response_header_bytes",
                "bazaar_header_ready",
                "payment_required_line_sha256",
            ):
                self.assertEqual(measured[key], row.get(key))
            self.assertGreater(measured["raw_payment_required_line_bytes"], 8190)
            self.assertEqual(card["word_count"], len(card["body"].split()))
            self.assertLess(card["word_count"], 120)
            self.assertIn(card["url"], card["body"])
            self.assertIn(str(measured["raw_payment_required_line_bytes"]), card["body"])
            self.assertIn(f"HTTP {card['http_status']}", card["body"])
            self.assertIn("posted=false", card["body"])
            self.assertIn(card["body"], self.markdown)
            command = card["check_command"]
            self.assertNotIn("\n", command)
            self.assertTrue(
                "x402-doctor.py" in command or "actions/" in command,
                command,
            )
            self.assertIn(card["url"], command)
            scores.append(card["impact_score"])
            lines.append(measured["raw_payment_required_line_bytes"])
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(lines, sorted(lines, reverse=True))
        self.assertEqual(len(lines), len(set(lines)))

    def test_top_20_are_the_longest_lines(self):
        overflow = []
        for row in self.index["results"]:
            line = row.get("raw_payment_required_line_bytes")
            if row.get("protocol") not in ("x402", "mcp", "a2a"):
                continue
            if not isinstance(row.get("status"), int) or row.get("dead_host"):
                continue
            if isinstance(line, int) and line > 8190:
                overflow.append((line, row["url"]))
        overflow.sort(key=lambda item: (-item[0], item[1]))
        self.assertGreaterEqual(len(overflow), 20)
        self.assertEqual(
            [card["url"] for card in self.report["cards"]],
            [url for _line, url in overflow[:20]],
        )

    def test_public_copy_on_cards(self):
        blobs = {
            "json": JSON_PATH.read_text(encoding="utf-8"),
            "markdown": self.markdown,
        }
        for name, text in blobs.items():
            self.assert_clean(name, text)
        for card in self.report["cards"]:
            lowered = card["body"].lower()
            for pitch in PITCH:
                self.assertNotIn(pitch, lowered)

    def test_impact_examples_keep_their_order(self):
        overflow = {
            "protocol": "x402",
            "status": 402,
            "verdict": "FAIL",
            "bazaar_header_ready": True,
            "findings": [],
            "mcp_initialize": {},
            "raw_payment_required_line_bytes": 8212,
            "payment_required_value_bytes": 8192,
            "full_response_header_bytes": 9000,
        }
        full_only = {
            "protocol": "x402",
            "status": 402,
            "verdict": "FAIL",
            "bazaar_header_ready": True,
            "findings": [{"code": "header_block_over_8190"}],
            "mcp_initialize": {},
            "raw_payment_required_line_bytes": 7000,
            "payment_required_value_bytes": 6980,
            "full_response_header_bytes": 11000,
        }
        streamable = {
            "protocol": "mcp",
            "status": 405,
            "verdict": "WARN",
            "bazaar_header_ready": None,
            "findings": [],
            "mcp_initialize": {"outcome": "jsonrpc_error"},
            "raw_payment_required_line_bytes": None,
            "payment_required_value_bytes": None,
            "full_response_header_bytes": 400,
        }
        bazaar = {
            "protocol": "x402",
            "status": 402,
            "verdict": "FAIL",
            "bazaar_header_ready": False,
            "findings": [],
            "mcp_initialize": {},
            "raw_payment_required_line_bytes": 852,
            "payment_required_value_bytes": 832,
            "full_response_header_bytes": 1506,
        }
        cors = {
            "protocol": "x402",
            "status": 402,
            "verdict": "FAIL",
            "bazaar_header_ready": True,
            "findings": [{"code": "cors_expose_headers_missing"}],
            "mcp_initialize": {},
            "raw_payment_required_line_bytes": 2000,
            "payment_required_value_bytes": 1980,
            "full_response_header_bytes": 2500,
        }
        scores = [
            self.mod.impact_parts(row)[0]
            for row in (overflow, full_only, streamable, bazaar, cors)
        ]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(len(scores), len(set(scores)))

    def test_dead_and_parked_rows_drop_out(self):
        def row(url, **extra):
            base = {
                "protocol": "x402",
                "status": 402,
                "verdict": "FAIL",
                "url": url,
                "bazaar_header_ready": True,
                "findings": [],
                "mcp_initialize": {},
                "raw_payment_required_line_bytes": 9000,
                "payment_required_value_bytes": 8980,
                "full_response_header_bytes": 9400,
                "dead_host": None,
            }
            base.update(extra)
            return base

        index = {
            "filtered_dead_hosts": [{"url": "https://dead.example/x"}],
            "filtered_not_live": [{"url": "https://notlive.example/x"}],
            "results": [
                row("https://dead.example/x"),
                row("https://notlive.example/x"),
                row("https://parked.example/x", dead_host="parked domain"),
                row("https://vercel.example/x", error="x-vercel-error DEPLOYMENT_DISABLED"),
                row("https://timeout.example/x", status=None),
                row("https://store.example/x", protocol="storefront"),
                row("https://photo.example/video/x"),
                row("https://ok.example/x"),
            ],
        }
        ranked = self.mod.eligible_rows(index)
        self.assertEqual([item[2] for item in ranked], ["https://ok.example/x"])

    def test_launch_package(self):
        files = sorted(LAUNCH.glob("*.md"))
        names = {path.name for path in files}
        self.assertEqual(
            names,
            {
                "72H-CHANNEL-CHECKLIST.md",
                "SHOW-HN-AND-X-LAUNCH-386.md",
                "STATE-OF-AGENT-PROTOCOLS-386.md",
            },
        )
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assert_clean(path.name, text)
            self.assertIn("posted=false", text)
            self.assertIn("live_production", text)
            self.assertIn("file_on_main", text)
            self.assertIn("contact@neomorphic.io", text)
            self.assertIn("x-twitter-agentic-research v1.6", text)
            emails = set(EMAIL_RE.findall(text))
            self.assertEqual(emails, {"contact@neomorphic.io"}, path.name)
            self.check_links(path, text)
        show = (LAUNCH / "SHOW-HN-AND-X-LAUNCH-386.md").read_text(encoding="utf-8")
        checklist = (LAUNCH / "72H-CHANNEL-CHECKLIST.md").read_text(encoding="utf-8")
        state = (LAUNCH / "STATE-OF-AGENT-PROTOCOLS-386.md").read_text(encoding="utf-8")
        for needle in (
            "show_hn_posted=false",
            "x_thread_posted=false",
            "82.0",
            "95.5",
            "386",
            "254",
            "EXP-013",
        ):
            self.assertIn(needle, show, needle)
        for needle in (
            "show_hn_posted=false",
            "x_thread_posted=false",
            "devto_posted=false",
            "communities_posted=false",
            "external_posts=0",
        ):
            self.assertIn(needle, checklist, needle)
        for needle in (
            "82.0",
            "95.5",
            "114 of 139",
            "127 of 133",
            "2025-03-26",
            "1.1%",
            "82 of 89",
            "1 of 89",
            "10 of 10",
            "disk-daily-rollup",
            "4634",
            "4636",
            "glim.sh",
            "attestation/preview?host=glim.sh",
            "305",
            "v0.1.0",
            "nine MIT",
            "https://neomorphic.io/lab/",
            "https://ein.llc/agents/capabilities",
            "unsigned_snapshot",
            "continuousHistory",
        ):
            self.assertIn(needle, state, needle)
        self.assertIn("false", state)
        self.assertNotIn("continuousHistory` is true", state)
        self.assertNotIn("continuousHistory is true", state)

    def assert_clean(self, name, text):
        for token in (EM, EN, *EXTRA_DASHES, ABUSE, LLC):
            self.assertNotIn(token, text, f"{name} contains {token!r}")
        for pattern in STALE_RES:
            self.assertIsNone(pattern.search(text), f"{name} matches {pattern.pattern}")

    def check_links(self, path, text):
        visible = FENCE_RE.sub("", text)
        for match in LINK_RE.finditer(visible):
            dest = match.group(1).strip().split()[0]
            self.assertTrue(dest, path.name)
            self.assertNotIn(" ", dest)
            if dest.startswith(("http://", "https://")):
                parsed = urlparse(dest)
                self.assertTrue(parsed.netloc, dest)
                self.assertNotIn(ABUSE, dest)
                continue
            if dest.startswith("mailto:"):
                self.assertEqual(dest, "mailto:contact@neomorphic.io")
                continue
            if dest.startswith("#"):
                continue
            relative = dest.split("#", 1)[0].split("?", 1)[0]
            target = (path.parent / relative).resolve()
            self.assertTrue(target.is_file(), f"{path.name} missing {dest}")


if __name__ == "__main__":
    unittest.main()
