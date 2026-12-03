#!/usr/bin/env python3
"""Checks for the v2 handback cards. No network. No posts."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
INDEX_PATH = HERE / "index-2026-12-03-v5.json"
AUDIT_PATH = ROOT / "experiments" / "commercial-cors-audit-v1" / "results-2026-12-03.json"
PRIOR_PATH = ROOT / "conformance-index" / "index-2026-12-03-v4.json"
JSON_PATH = HERE / "top-25-handback-cards.json"
MARKDOWN_PATH = HERE / "TOP-25-HANDBACK-CARDS.md"
SCHEMA_PATH = HERE / "handback-cards.schema.json"

V5_SHA = "2f9431baefcec3b613fe8e3560d97f757e8e7e1b1976a5f2743a0e34f610cf5c"
V5_BYTES = 2767474
AUDIT_SHA = "0103d9f4ac96930b46504b5af8382f758434008ea296d9896bcda938c8298de8"
AUDIT_BYTES = 273107
PRIOR_SHA = "8d7ce318dbc60d46132df5806f43fc21838548388afa8e2dcd865a455a5331c6"

EM = "\u2014"
EN = "\u2013"
EXTRA_DASHES = ("\u2010", "\u2011", "\u2012", "\u2015", "\u2212")
ABUSE = "abuse" + "@"
LLC = "Neomorphic " + "LLC"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PITCH = ("signup", "sign up", "subscribe", "buy now", "book a demo")
CAP = 8190

PROTOCOL_URLS = {
    "https://stabletravel.dev/api/google-flights/search",
    "https://laso.finance/get-card",
    "https://stableenrich.dev/api/google-maps/place-details/full",
    "https://mcp.kaswari.ag/ag",
    "https://avioverse.aero/mcp",
    "https://mcp.snag.ac/mcp",
    "https://readfetch.com/.well-known/agent-card.json",
    "https://a2a.loppee.com/.well-known/agent-card.json",
}


def load_module():
    spec = importlib.util.spec_from_file_location(
        "generate_fix_cards_v2", HERE / "generate_fix_cards_v2.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def matches_type(value, name):
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    return False


def resolve_schema(schema, root):
    if isinstance(schema, dict) and "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise ValueError(f"unsupported ref {ref}")
        node = root
        for part in ref[2:].split("/"):
            node = node[part]
        return node
    return schema


def schema_errors(instance, schema, path="$", root=None):
    if root is None:
        root = schema
    schema = resolve_schema(schema, root)
    errors = []
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path} const {schema['const']!r} got {instance!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path} enum got {instance!r}")
    types = schema.get("type")
    if isinstance(types, str):
        types = [types]
    if types and not any(matches_type(instance, name) for name in types):
        errors.append(f"{path} type {types} got {type(instance).__name__}")
        return errors
    if instance is None:
        return errors
    if isinstance(instance, dict) and (not types or "object" in types):
        required = schema.get("required") or []
        for key in required:
            if key not in instance:
                errors.append(f"{path} missing {key}")
        properties = schema.get("properties") or {}
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            if key in properties:
                errors.extend(schema_errors(value, properties[key], f"{path}.{key}", root))
            elif additional is False:
                errors.append(f"{path} additional {key}")
            elif isinstance(additional, dict):
                errors.extend(schema_errors(value, additional, f"{path}.{key}", root))
    if isinstance(instance, list) and (not types or "array" in types):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path} minItems {schema['minItems']} got {len(instance)}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path} maxItems {schema['maxItems']} got {len(instance)}")
        if schema.get("uniqueItems"):
            blobs = [json.dumps(item, sort_keys=True) for item in instance]
            if len(blobs) != len(set(blobs)):
                errors.append(f"{path} uniqueItems")
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(instance):
                errors.extend(schema_errors(item, item_schema, f"{path}[{index}]", root))
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path} minLength")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path} maxLength")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append(f"{path} pattern {schema['pattern']}")
    if isinstance(instance, int) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path} minimum {schema['minimum']} got {instance}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path} maximum {schema['maximum']} got {instance}")
    return errors


def row_template(url, **extra):
    base = {
        "id": url,
        "protocol": "x402",
        "url": url,
        "status": 402,
        "verdict": "FAIL",
        "commercial_cors": True,
        "bazaar_header_ready": True,
        "browser_readable_402": False,
        "exposes_payment_required": False,
        "acao_covers_probe_origin": False,
        "raw_payment_required_line_bytes": 1000,
        "payment_required_value_bytes": 980,
        "full_response_header_bytes": 1500,
        "findings": [
            {
                "severity": "error",
                "code": "cors_expose_headers_missing",
                "message": "Access-Control-Expose-Headers does not name PAYMENT-REQUIRED and PAYMENT-RESPONSE.",
            }
        ],
        "dead_host": None,
        "response_http_version": "HTTP/1.1",
        "method": "GET",
        "fetched_at": "2026-12-03T12:05:15Z",
        "mcp_initialize": {},
    }
    base.update(extra)
    return base


class FixYourScoreV2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()
        cls.index_bytes = INDEX_PATH.read_bytes()
        cls.audit_bytes = AUDIT_PATH.read_bytes()
        cls.prior_bytes = PRIOR_PATH.read_bytes()
        cls.index = json.loads(cls.index_bytes.decode("utf-8"))
        cls.audit = json.loads(cls.audit_bytes.decode("utf-8"))
        cls.report = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        cls.markdown = MARKDOWN_PATH.read_text(encoding="utf-8")
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.by_url = {row["url"]: row for row in cls.index["results"]}

    def test_measured_bytes_and_counts(self):
        self.assertEqual(hashlib.sha256(self.index_bytes).hexdigest(), V5_SHA)
        self.assertEqual(len(self.index_bytes), V5_BYTES)
        self.assertEqual(self.index["counts"]["targets"], 905)
        self.assertEqual(len(self.index["results"]), 905)
        self.assertEqual(self.report["claim"]["measured_targets"], 905)
        self.assertEqual(self.report["claim"]["measured_results"], 905)
        self.assertIs(self.report["claim"]["claim_matches_file"], True)
        self.assertIn("matches the measured count", self.report["claim"]["note"])
        self.assertEqual(self.report["source_index"]["sha256"], V5_SHA)
        self.assertEqual(self.report["source_index"]["bytes"], V5_BYTES)
        self.assertEqual(self.report["source_index"]["artifact"], "2026-12-03-v5")
        self.assertEqual(hashlib.sha256(self.audit_bytes).hexdigest(), AUDIT_SHA)
        self.assertEqual(len(self.audit_bytes), AUDIT_BYTES)
        self.assertEqual(len(self.audit["endpoints"]), 60)
        self.assertEqual(self.audit["counts"]["endpoints"], 60)
        self.assertEqual(self.audit["counts"]["http_402"], 60)
        self.assertEqual(self.audit["counts"]["bazaar_ready"], 60)
        self.assertEqual(self.audit["counts"]["silent_expose_fail"], 42)
        self.assertEqual(self.report["commercial_audit"]["sha256"], AUDIT_SHA)
        self.assertEqual(self.report["commercial_audit"]["endpoints"], 60)
        self.assertEqual(self.report["commercial_audit"]["silent_expose_fail"], 42)
        self.assertEqual(hashlib.sha256(self.prior_bytes).hexdigest(), PRIOR_SHA)
        self.assertEqual(self.audit["index_input"]["sha256"], PRIOR_SHA)
        self.assertEqual(self.report["commercial_audit"]["prior_index_sha256_from_bytes"], PRIOR_SHA)
        self.assertIs(self.report["commercial_audit"]["prior_index_sha256_matches"], True)
        commercial = Counter(
            row["url"] for row in self.index["results"] if row.get("commercial_cors")
        )
        audited = Counter(
            self.mod.audit_display_url(endpoint["url"]) for endpoint in self.audit["endpoints"]
        )
        self.assertEqual(commercial, audited)
        self.assertEqual(sum(commercial.values()), 60)
        self.assertEqual(len(commercial), 58)

    def test_audit_matches_require_unique_public_routes(self):
        url = "https://cards.example/path"
        rows = [{"url": url}]
        endpoint = {"url": url + "?fixture=1"}
        audit = {"endpoints": [endpoint]}
        self.assertEqual(self.mod.unambiguous_audit_rows(audit, rows), {url: endpoint})
        self.assertEqual(self.mod.unambiguous_audit_rows(audit, rows * 2), {})
        collision = {"endpoints": [endpoint, {"url": url + "?fixture=2"}]}
        self.assertEqual(self.mod.unambiguous_audit_rows(collision, rows), {})
        self.assertEqual(self.mod.unambiguous_audit_rows(audit, rows), {url: endpoint})

    def test_public_projection_keeps_measurements_without_remote_text(self):
        merged_source = ROOT / "conformance-index" / INDEX_PATH.name
        self.assertEqual(self.index_bytes, merged_source.read_bytes())
        for row in self.index["results"]:
            for url in (row["url"], row.get("final_url")):
                if url:
                    parsed = urlparse(url)
                    self.assertFalse(parsed.username or parsed.password or parsed.query or parsed.fragment)
            mcp = row.get("mcp_initialize") or {}
            self.assertFalse({"error", "error_message", "server_name", "result"} & mcp.keys())
            challenge = row.get("challenge") or {}
            self.assertFalse({"resource", "resource_url", "url", "payment_url"} & challenge.keys())
            if mcp.get("post_url"):
                parsed = urlparse(mcp["post_url"])
                self.assertFalse(parsed.username or parsed.password or parsed.query or parsed.fragment)
        self.assertIn("successful correlation unverified", self.markdown)
        self.assertIn("describe lexical checks", self.markdown)

    def test_outputs_match_a_fresh_run(self):
        fresh = self.mod.build_report()
        self.assertEqual(fresh, self.report)
        self.assertEqual(self.mod.render_markdown(fresh), self.markdown)
        self.assertEqual(self.mod.build_report(), fresh)

    def test_schema(self):
        errors = schema_errors(self.report, self.schema)
        self.assertEqual(errors, [], "\n".join(errors))
        posted = copy.deepcopy(self.report)
        posted["posted"] = True
        self.assertTrue(schema_errors(posted, self.schema))
        long_card = copy.deepcopy(self.report)
        long_card["cards"][0]["word_count"] = 120
        self.assertTrue(schema_errors(long_card, self.schema))
        self.assertEqual(self.schema["$id"], "fix-your-score-v2.top25")

    def test_twenty_five_unique_non_dead_cards(self):
        cards = self.report["cards"]
        self.assertEqual(len(cards), 25)
        self.assertEqual([card["rank"] for card in cards], list(range(1, 26)))
        self.assertEqual(len({card["id"] for card in cards}), 25)
        self.assertEqual(len({card["url"] for card in cards}), 25)
        dead_urls = {item.get("url") for item in self.index.get("filtered_dead_hosts") or []}
        not_live = {item.get("url") for item in self.index.get("filtered_not_live") or []}
        scores = []
        for card in cards:
            self.assertIs(card["posted"], False)
            self.assertIs(card["dead_host"], False)
            self.assertIs(card["parked"], False)
            self.assertEqual(card["external_posts"], 0)
            self.assertEqual(card["tier"], 1)
            self.assertEqual(card["verdict"], "FAIL")
            self.assertEqual(card["http_version"], "HTTP/1.1")
            self.assertLess(card["word_count"], 120)
            self.assertEqual(card["word_count"], len(card["body"].split()))
            self.assertNotIn("\n", card["body"])
            self.assertNotIn(card["url"], dead_urls)
            self.assertNotIn(card["url"], not_live)
            row = self.by_url[card["url"]]
            self.assertFalse(row.get("dead_host"))
            lowered = card["url"].lower()
            self.assertNotIn("/photo/", lowered)
            self.assertNotIn("/video/", lowered)
            self.assertNotIn("pic.x.com", lowered)
            self.assertNotIn("twimg.com", lowered)
            self.assertEqual(card["http_status"], row["status"])
            self.assertEqual(card["fetched_at"], row["fetched_at"])
            self.assertEqual(card["host"], urlparse(card["url"]).hostname)
            self.assertEqual(
                card["badge_url"],
                "https://api.neomorphic.io/api/lab/v1/conformance-index/badge.svg?host="
                + card["host"],
            )
            scores.append((card["impact_score"], card["url"]))
        self.assertEqual(scores, sorted(scores, key=lambda item: (-item[0], item[1])))
        self.assertEqual(len({item[0] for item in scores}), 25)

    def test_three_categories_are_the_measured_sets(self):
        cards = self.report["cards"]
        by_category = {}
        for card in cards:
            by_category.setdefault(card["category"], set()).add(card["url"])
        overflows = {
            row["url"]
            for row in self.index["results"]
            if row.get("commercial_cors")
            and row.get("protocol") == "x402"
            and row.get("verdict") == "FAIL"
            and isinstance(row.get("raw_payment_required_line_bytes"), int)
            and row["raw_payment_required_line_bytes"] > CAP
            and not row.get("dead_host")
        }
        brands = set()
        for endpoint in self.audit["endpoints"]:
            if not endpoint.get("required_brand"):
                continue
            row = self.by_url[self.mod.audit_display_url(endpoint["url"])]
            self.assertIs(row.get("bazaar_header_ready"), True)
            self.assertIs(row.get("browser_readable_402"), False)
            self.assertIs(row.get("exposes_payment_required"), False)
            self.assertEqual(row.get("status"), 402)
            self.assertEqual(row.get("verdict"), "FAIL")
            brands.add(self.mod.audit_display_url(endpoint["url"]))
        mcp_fails = {
            row["url"]
            for row in self.index["results"]
            if row.get("protocol") == "mcp" and row.get("verdict") == "FAIL"
        }
        self.assertEqual(len(overflows), 9)
        self.assertEqual(len(brands), 8)
        self.assertEqual(len(mcp_fails), 3)
        self.assertEqual(by_category["payment_required_over_8190"], overflows)
        self.assertEqual(by_category["commercial_bazaar_browser_readable_402"], brands)
        self.assertEqual(by_category["protocol_mpp_a2a_mcp"], PROTOCOL_URLS)
        self.assertTrue(mcp_fails <= PROTOCOL_URLS)
        self.assertEqual(self.report["selection"]["by_category"]["payment_required_over_8190"], 9)
        self.assertEqual(
            self.report["selection"]["by_category"]["commercial_bazaar_browser_readable_402"],
            8,
        )
        self.assertEqual(self.report["selection"]["by_category"]["protocol_mpp_a2a_mcp"], 8)
        self.assertEqual(cards[0]["url"], "https://api.geoprimitives.dev/v1/marine/depth")
        self.assertEqual(cards[0]["measurements"]["raw_payment_required_line_bytes"], 12656)
        self.assertEqual(cards[1]["url"], "https://stabletravel.dev/api/google-flights/search")
        self.assertEqual(cards[1]["protocol"], "mpp")
        excluded = "https://solpulsedata.duckdns.org/v1/dipscan"
        self.assertNotIn(excluded, {card["url"] for card in cards})
        self.assertEqual(self.report["selection"]["excluded_noncommercial_x402_line_overflows"], 16)
        self.assertEqual(self.report["selection"]["longest_excluded_noncommercial_url"], excluded)
        self.assertEqual(self.report["selection"]["longest_excluded_noncommercial_line_bytes"], 12992)
        snapshot = "https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers"
        card = next(item for item in cards if item["url"] == snapshot)
        audit_line = next(
            endpoint["get"]["raw_payment_required_line_bytes"]
            for endpoint in self.audit["endpoints"]
            if endpoint["url"] == snapshot
        )
        self.assertEqual(
            card["measurements"]["raw_payment_required_line_bytes"],
            self.by_url[snapshot]["raw_payment_required_line_bytes"],
        )
        self.assertEqual(card["measurements"]["raw_payment_required_line_bytes"], 3148)
        self.assertNotEqual(card["measurements"]["raw_payment_required_line_bytes"], audit_line)
        self.assertIn("3148", card["body"])
        self.assertNotIn(str(audit_line), card["body"])

    def test_each_card_cites_the_measurement_and_the_live_fix(self):
        for card in self.report["cards"]:
            row = self.by_url[card["url"]]
            measured = card["measurements"]
            for key in (
                "raw_payment_required_line_bytes",
                "payment_required_value_bytes",
                "full_response_header_bytes",
                "bazaar_header_ready",
                "browser_readable_402",
                "exposes_payment_required",
                "payment_required_line_sha256",
            ):
                expected = row.get(key)
                if key == "payment_required_line_sha256" and not isinstance(expected, str):
                    expected = None
                if key in (
                    "bazaar_header_ready",
                    "browser_readable_402",
                    "exposes_payment_required",
                ) and not isinstance(expected, bool):
                    expected = None
                if key in (
                    "raw_payment_required_line_bytes",
                    "payment_required_value_bytes",
                    "full_response_header_bytes",
                ) and not isinstance(expected, int):
                    expected = None
                self.assertEqual(measured[key], expected, card["url"])
            body = card["body"]
            self.assertNotIn("Initialize error:", body)
            self.assertIn(card["url"], body)
            self.assertIn("HTTP/1.1", body)
            self.assertIn(f"HTTP {card['http_status']}", body)
            self.assertIn(str(measured["full_response_header_bytes"]), body)
            if isinstance(measured["raw_payment_required_line_bytes"], int):
                self.assertIn(str(measured["raw_payment_required_line_bytes"]), body)
            self.assertIn(card["badge_url"], body)
            self.assertIn(card["check_source_url"], body)
            self.assertIn(card["check_command"], body)
            self.assertIn("CI recheck:", body)
            self.assertIn("posted=false.", body)
            self.assertIn(body, self.markdown)
            command = card["check_command"]
            self.assertNotIn("\n", command)
            self.assertNotIn("\r", command)
            self.assertIn(card["url"], command)
            if card["protocol"] == "mpp":
                self.assertIsNone(card["marketplace_slug"])
                self.assertIsNone(card["marketplace_tag"])
                self.assertEqual(card["check_ref"], "8ada9206239a7423eaa2ec4d38b1410d873f8110")
                self.assertIn("x402-data-gateway-skills/actions/mpp-and-ucp-check@" + card["check_ref"], command)
                self.assertIn("with: {url:", command)
                continue
            self.assertNotIn("x402-data-gateway-skills/actions", command)
            self.assertIn("github.com/marketplace/actions/", command)
            if card["protocol"] == "a2a":
                self.assertEqual(card["marketplace_slug"], "a2a-card-lint")
                self.assertEqual(card["marketplace_tag"], "v0.1.0")
                self.assertIn("a2a-card-lint@v0.1.0", command)
            elif card["protocol"] == "mcp":
                self.assertEqual(card["marketplace_slug"], "mcp-wire-check")
                self.assertEqual(card["marketplace_tag"], "v0.1.0")
                self.assertIn("mcp-wire-check@v0.1.0", command)
            else:
                self.assertEqual(card["marketplace_slug"], "x402-cors-and-tags-check")
                self.assertEqual(card["marketplace_tag"], "v0.2.0")
                self.assertIn("x402-cors-and-tags-check@v0.2.0", command)
            if measured["exposes_payment_required"] is False:
                self.assertIn("does not name PAYMENT-REQUIRED", body)
                self.assertIn("browser_readable_402 is false", body)
            if measured["exposes_payment_required"] is True:
                self.assertNotIn("does not name PAYMENT-REQUIRED", body)
                self.assertIn("exposes_payment_required is true", body)
            self.assertNotIn(ABUSE, body.lower())
            self.assertNotIn(LLC, body)

    def test_public_copy(self):
        blobs = {
            "json": JSON_PATH.read_text(encoding="utf-8"),
            "markdown": self.markdown,
        }
        for name, text in blobs.items():
            for token in (EM, EN, *EXTRA_DASHES, ABUSE, LLC):
                self.assertNotIn(token, text, f"{name} contains {token!r}")
            lowered = text.lower()
            for pitch in PITCH:
                self.assertNotIn(pitch, lowered, name)
            self.assertNotIn("not customer revenue", lowered, name)
            self.assertNotIn("outside demand", lowered, name)
            self.assertNotIn("outside revenue", lowered, name)
            emails = set(EMAIL_RE.findall(text))
            self.assertEqual(emails, {"contact@neomorphic.io"}, name)
            text.encode("ascii")
        self.assertIn("marks synthetic QA traffic", self.report["qa_note"])
        self.assertIn("establish availability only", self.report["qa_note"])
        self.assertIs(self.report["posted"], False)
        self.assertEqual(self.report["external_posts"], 0)
        self.assertEqual(self.report["posts"], [])
        self.assertIs(self.report["qa_probes_count_as_outside_demand"], False)
        self.assertIs(self.report["qa_probes_count_as_outside_revenue"], False)
        self.assertEqual(self.report["qa_header"], "X-Pilot-QA: 1")
        self.assertIn("posted: false", self.markdown)
        self.assertIn("external_posts: 0", self.markdown)
        self.assertEqual(self.markdown.count("\n## Card "), 25)
        source = (HERE / "generate_fix_cards_v2.py").read_text(encoding="utf-8")
        for token in ("urlopen", "urllib.request", "requests.", "http.client", "smtplib"):
            self.assertNotIn(token, source)

    def test_impact_examples_keep_overflow_first(self):
        overflow = row_template(
            "https://overflow.example/x",
            raw_payment_required_line_bytes=9000,
            payment_required_value_bytes=8980,
            full_response_header_bytes=9400,
        )
        longer = row_template(
            "https://longer.example/x",
            raw_payment_required_line_bytes=9100,
            payment_required_value_bytes=9080,
            full_response_header_bytes=9500,
        )
        value_only = row_template(
            "https://value.example/x",
            raw_payment_required_line_bytes=8000,
            payment_required_value_bytes=8300,
            full_response_header_bytes=9000,
        )
        browser = row_template(
            "https://browser.example/x",
            raw_payment_required_line_bytes=6664,
            payment_required_value_bytes=6644,
            full_response_header_bytes=7797,
            acao_covers_probe_origin=True,
        )
        quiet = row_template(
            "https://quiet.example/x",
            raw_payment_required_line_bytes=2000,
            payment_required_value_bytes=1980,
            full_response_header_bytes=2500,
            acao_covers_probe_origin=False,
        )
        mpp = row_template(
            "https://mpp.example/x",
            protocol="mpp",
            commercial_cors=False,
            raw_payment_required_line_bytes=3188,
            payment_required_value_bytes=3168,
            full_response_header_bytes=6052,
        )
        audit_ep = {"required_brand": True, "get": {"listed_amount": "1000000000"}}
        scores = [
            self.mod.impact_score(longer, self.mod.CAT_OVERFLOW, audit_ep)[0],
            self.mod.impact_score(overflow, self.mod.CAT_OVERFLOW, audit_ep)[0],
            self.mod.impact_score(value_only, self.mod.CAT_OVERFLOW, audit_ep)[0],
            self.mod.impact_score(browser, self.mod.CAT_BROWSER, audit_ep)[0],
            self.mod.impact_score(quiet, self.mod.CAT_BROWSER, audit_ep)[0],
            self.mod.impact_score(mpp, self.mod.CAT_PROTOCOL, None)[0],
        ]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(len(scores), len(set(scores)))
        self.assertGreater(scores[2], scores[3])

    def test_dead_and_parked_rows_drop_out(self):
        rows = [
            row_template("https://dead.example/x", raw_payment_required_line_bytes=20000),
            row_template(
                "https://parked.example/x",
                raw_payment_required_line_bytes=19000,
                dead_host="parked domain",
            ),
            row_template("https://notlive.example/x", raw_payment_required_line_bytes=18000),
            row_template(
                "https://disabled.example/x",
                raw_payment_required_line_bytes=17000,
                error="x-vercel-error DEPLOYMENT_DISABLED",
            ),
            row_template("https://photo.example/photo/x", raw_payment_required_line_bytes=16000),
            row_template("https://live-a.example/x", raw_payment_required_line_bytes=12000),
            row_template("https://live-b.example/x", raw_payment_required_line_bytes=11000),
            row_template("https://live-c.example/x", raw_payment_required_line_bytes=10000),
            row_template("https://live-d.example/x", raw_payment_required_line_bytes=9000),
            row_template("https://brand-high.example/x", raw_payment_required_line_bytes=5000),
            row_template("https://brand-mid.example/x", raw_payment_required_line_bytes=4000),
            row_template("https://brand-low.example/x", raw_payment_required_line_bytes=3000),
            row_template(
                "https://brand-pass.example/x",
                verdict="PASS",
                browser_readable_402=True,
                exposes_payment_required=True,
                findings=[],
            ),
            row_template(
                "https://mpp-high.example/x",
                protocol="mpp",
                commercial_cors=False,
                raw_payment_required_line_bytes=3500,
            ),
            row_template(
                "https://mpp-low.example/x",
                protocol="mpp",
                commercial_cors=False,
                raw_payment_required_line_bytes=2500,
            ),
            row_template(
                "https://a2a-bad.example/.well-known/agent-card.json",
                protocol="a2a",
                commercial_cors=False,
                status=502,
                bazaar_header_ready=None,
                browser_readable_402=None,
                exposes_payment_required=None,
                raw_payment_required_line_bytes=None,
                payment_required_value_bytes=None,
                full_response_header_bytes=447,
                findings=[{"severity": "error", "code": "http_status", "message": "HTTP status is 502."}],
            ),
            row_template(
                "https://a2a-okish.example/.well-known/agent-card.json",
                protocol="a2a",
                commercial_cors=False,
                status=200,
                bazaar_header_ready=None,
                browser_readable_402=None,
                exposes_payment_required=None,
                raw_payment_required_line_bytes=None,
                payment_required_value_bytes=None,
                full_response_header_bytes=100,
                findings=[{"severity": "error", "code": "missing_field", "message": "Missing url."}],
            ),
            row_template(
                "https://mcp-bad.example/mcp",
                protocol="mcp",
                commercial_cors=False,
                status=502,
                bazaar_header_ready=None,
                browser_readable_402=None,
                exposes_payment_required=None,
                raw_payment_required_line_bytes=None,
                payment_required_value_bytes=None,
                full_response_header_bytes=161,
                findings=[{"severity": "error", "code": "http_server_error", "message": "HTTP status is 502."}],
                mcp_initialize={"outcome": "http_error", "attempted": True},
            ),
            row_template(
                "https://mcp-low.example/mcp",
                protocol="mcp",
                commercial_cors=False,
                status=404,
                bazaar_header_ready=None,
                browser_readable_402=None,
                exposes_payment_required=None,
                raw_payment_required_line_bytes=None,
                payment_required_value_bytes=None,
                full_response_header_bytes=100,
                findings=[{"severity": "error", "code": "mcp_not_found", "message": "HTTP status is 404."}],
            ),
        ]
        index = {
            "artifact": "synthetic",
            "results": rows,
            "filtered_dead_hosts": [{"url": "https://dead.example/x"}],
            "filtered_not_live": [{"url": "https://notlive.example/x"}],
        }
        audit = {
            "endpoints": [
                {
                    "url": "https://brand-high.example/x",
                    "required_brand": True,
                    "vendor": "High",
                    "get": {"listed_amount": "5000"},
                },
                {
                    "url": "https://brand-mid.example/x",
                    "required_brand": True,
                    "vendor": "Mid",
                    "get": {"listed_amount": "5000"},
                },
                {
                    "url": "https://brand-low.example/x",
                    "required_brand": True,
                    "vendor": "Low",
                    "get": {"listed_amount": "100"},
                },
                {
                    "url": "https://brand-pass.example/x",
                    "required_brand": True,
                    "vendor": "Pass",
                    "get": {"listed_amount": "9000"},
                },
            ]
        }
        tagged, _audit_map = self.mod.choose_rows(
            index, audit, top_n=8, max_overflow=3, min_protocol=3
        )
        urls = [row["url"] for _category, row in tagged]
        self.assertEqual(
            urls,
            [
                "https://live-a.example/x",
                "https://live-b.example/x",
                "https://live-c.example/x",
                "https://brand-high.example/x",
                "https://brand-mid.example/x",
                "https://mpp-high.example/x",
                "https://a2a-bad.example/.well-known/agent-card.json",
                "https://mcp-bad.example/mcp",
            ],
        )
        for dropped in (
            "https://dead.example/x",
            "https://parked.example/x",
            "https://notlive.example/x",
            "https://disabled.example/x",
            "https://photo.example/photo/x",
            "https://live-d.example/x",
            "https://brand-low.example/x",
            "https://brand-pass.example/x",
            "https://mpp-low.example/x",
            "https://a2a-okish.example/.well-known/agent-card.json",
            "https://mcp-low.example/mcp",
        ):
            self.assertNotIn(dropped, urls)


if __name__ == "__main__":
    unittest.main()
