#!/usr/bin/env python3
"""Schema, dedup, cohort, and copy checks for Commons batch 18.

The catalog fetch and the host probes are unpaid GETs. Each request sends
X-Pilot-QA: 1 and a User-Agent that cites contact@neomorphic.io.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
UNITS_URL = "https://neomorphic.io/commons/units.json"
UA = "x402-commons-batch18-readonly/1.0 (unpaid GET; contact@neomorphic.io)"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
COPY_DIRS = (
    ROOT / "research" / "commons-batch-18",
    ROOT / "research" / "x-cohort-v4",
    ROOT / "docs" / "marketplace-webmcp-lint-v2",
)
PARKED = (
    b"this domain is parked",
    b"domain is for sale",
    b"buy this domain",
    b"this webpage is parked",
    b"sedoparking",
    b"hugedomains.com",
    b"parkingcrew",
    b"domainparking",
)
ACCOUNTING = (
    "raw_payment_required_line_bytes",
    "payment_required_value_bytes",
    "full_response_header_bytes",
)
REQUIRED_CODES = (
    "payment-required-line-over-8190",
    "full-response-header-over-8190",
    "browser-exposable-bazaar-header",
    "initialize-not-jsonrpc",
    "initialize-origin-rejected",
    "initialize-auth-rejected",
    "agent-card-version-missing",
    "agent-card-url-not-top-level",
)
FORBIDDEN = (
    "outside agent traffic",
    "not recorded as customer revenue",
    "excluded from demand",
    "abuse@",
    "Neomorphic" + " LLC",
)


def load_candidate():
    path = ROOT / "tools" / "commons_candidate.py"
    spec = importlib.util.spec_from_file_location("commons_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def curl(url):
    command = [
        "curl", "--http1.1", "--max-redirs", "0", "--silent", "--show-error",
        "--max-time", "25", "-A", UA, "-H", "X-Pilot-QA: 1",
        "-H", "Accept-Encoding: identity", "-H", "Origin: https://example.com",
        "-D", "-", "-o", "-", url,
    ]
    last = None
    for _ in range(2):
        proc = subprocess.run(command, capture_output=True)
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
        last = proc.stderr.decode()[:240]
    raise AssertionError(f"{url} failed: {last}")


def split_response(raw):
    marker = b"\r\n\r\n"
    if marker not in raw:
        raise AssertionError("response has no header terminator")
    header, body = raw.split(marker, 1)
    status = header.split(b"\r\n", 1)[0].decode("latin-1", "replace")
    headers = {}
    for line in header.split(b"\r\n")[1:]:
        if b":" not in line:
            continue
        name, value = line.split(b":", 1)
        if value.startswith(b" "):
            value = value[1:]
        headers[name.decode("latin-1", "replace").lower()] = value.decode("latin-1", "replace")
    return status, headers, body


def dead_reason(headers, body):
    vercel = headers.get("x-vercel-error") or ""
    if "deployment_disabled" in vercel.lower():
        return "DEPLOYMENT_DISABLED"
    sample = body[:12000].lower()
    if b"<html" in sample or b"<!doctype" in sample or b"sedoparking" in sample:
        for marker in PARKED:
            if marker in sample:
                return "parked"
    return None


def catalog_index(payload):
    if isinstance(payload, dict):
        records = payload.get("data") or payload.get("units") or []
    else:
        records = payload
    ids, hosts, urls, keys = set(), set(), set(), set()
    for record in records:
        ids.add(record["id"])
        signature = (record.get("extensions") or {}).get("neomorphic:signature") or {}
        if signature.get("key"):
            keys.add(signature["key"])
        provider = str(signature.get("provider") or "").lower()
        if "." in provider:
            hosts.add(provider)
        for match in re.findall(r"https://[^\s\"'\\<>]+", json.dumps(record)):
            match = match.rstrip(".,);]")
            urls.add(match)
            urls.add(match.split("?")[0])
            host = urlsplit(match).hostname
            if host:
                hosts.add(host.lower())
    return records, ids, hosts, urls, keys


def public_files():
    found = []
    for directory in COPY_DIRS:
        for path in sorted(directory.rglob("*")):
            if path.is_file() and path.suffix in {".md", ".json", ".py", ".template", ".yml"}:
                found.append(path)
    return found


def walk_source_claim(obj, path="$"):
    errors = []
    if isinstance(obj, dict):
        if "total" in obj and ("offset" in obj or "limit" in obj):
            if obj.get("label") != "source_claim":
                errors.append(f"{path} pagination.total missing source_claim")
        if "values_copied" in obj and "keys_observed" in obj:
            if obj.get("label") != "source_claim":
                errors.append(f"{path} quality missing source_claim")
            if obj.get("values_copied") is not False:
                errors.append(f"{path} quality values were copied")
        for key, value in obj.items():
            errors.extend(walk_source_claim(value, f"{path}.{key}"))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            errors.extend(walk_source_claim(value, f"{path}[{index}]"))
    return errors


class Batch18Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.envelope = json.loads((HERE / "batch-18-units.json").read_text())
        cls.report = (HERE / "BATCH-18-REPORT.md").read_text()
        cls.batch17 = json.loads((ROOT / "research" / "commons-batch-17" / "batch-17-units.json").read_text())
        cls.cohort = json.loads((ROOT / "research" / "x-cohort-v4" / "cohort-v4-cards.json").read_text())
        cls.cohort_report = (ROOT / "research" / "x-cohort-v4" / "COHORT-V4-REPORT.md").read_text()
        cls.candidate = load_candidate()

    def test_schema_uniqueness_and_copy_rules(self):
        self.assertEqual(self.candidate.validate_envelope(self.envelope), [])
        self.assertIs(self.envelope["publish"], False)
        self.assertIs(self.envelope["network_write"], False)
        self.assertIs(self.envelope["posted"], False)
        self.assertEqual(self.envelope["contact"], "contact@neomorphic.io")
        self.assertEqual(self.envelope["verified_receipts_at_or_above_10_usd"], 0)
        self.assertIs(self.envelope["paid"], False)
        self.assertEqual(self.envelope["tools_call_sent"], 0)
        self.assertEqual(self.envelope["pipeline_if_batch_17_published"], {"from": 330, "to": 355})
        units = self.envelope["units"]
        self.assertEqual(len(units), 25)
        ids = [unit["id"] for unit in units]
        providers = [unit["extensions"]["neomorphic:signature"]["provider"] for unit in units]
        keys = [unit["extensions"]["neomorphic:signature"]["key"] for unit in units]
        observations = [unit["extensions"]["neomorphic:sources"][0]["url"] for unit in units]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(providers), len(set(providers)))
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(observations), len(set(observations)))
        codes = {unit["extensions"]["neomorphic:signature"]["code"] for unit in units}
        for code in REQUIRED_CODES:
            self.assertIn(code, codes)
        for unit in units:
            signature = unit["extensions"]["neomorphic:signature"]
            self.assertEqual(unit["id"], self.candidate.candidate_id(signature["key"]))
            note = unit["extensions"]["neomorphic:sources"][0]["note"]
            self.assertIn("dead_host none", note)
            self.assertRegex(note, r"body_sha256 [0-9a-f]{64}")
            self.assertRegex(note, r"status \d{3}")
            command = unit["extensions"]["neomorphic:fix"]["steps"][0]
            self.assertNotIn("\n", command)
            self.assertTrue(
                "x402-doctor.py" in command
                or command.startswith("python3 actions/")
                or command.startswith("node actions/"),
                command,
            )
            if signature["http"] == 402:
                for name in ACCOUNTING:
                    self.assertIn(name, note)
                    self.assertIn(name, unit["insight"]["detail"])
        self.assertIn("posted: false", self.report)
        self.assertIn("330", self.report)
        self.assertIn("355", self.report)

    def test_zero_overlap_with_live_catalog_and_batch_17(self):
        raw = curl(UNITS_URL)
        status, _headers, body = split_response(raw)
        self.assertTrue(status.startswith("HTTP/1.1 "))
        payload = json.loads(body)
        records, ids, hosts, urls, keys = catalog_index(payload)
        self.assertGreaterEqual(len(records), 305)
        prior_records, prior_ids, prior_hosts, prior_urls, prior_keys = catalog_index(self.batch17)
        self.assertEqual(len(prior_records), 25)
        for unit in self.envelope["units"]:
            signature = unit["extensions"]["neomorphic:signature"]
            observation = unit["extensions"]["neomorphic:sources"][0]["url"]
            host = urlsplit(observation).hostname.lower()
            for blocked_ids, blocked_keys, blocked_hosts, blocked_urls in (
                (ids, keys, hosts, urls),
                (prior_ids, prior_keys, prior_hosts, prior_urls),
            ):
                self.assertNotIn(unit["id"], blocked_ids)
                self.assertNotIn(signature["key"], blocked_keys)
                self.assertNotIn(signature["provider"], blocked_hosts)
                self.assertNotIn(host, blocked_hosts)
                self.assertNotIn(observation, blocked_urls)
                self.assertNotIn(observation.split("?")[0], blocked_urls)

    def test_observation_hosts_are_not_dead(self):
        urls = [unit["extensions"]["neomorphic:sources"][0]["url"] for unit in self.envelope["units"]]
        failures = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(curl, url): url for url in urls}
            for future in as_completed(futures):
                url = futures[future]
                try:
                    raw = future.result()
                    status, headers, body = split_response(raw)
                    reason = dead_reason(headers, body)
                    if reason:
                        failures.append(f"{url} {reason} {status}")
                    if not status.startswith("HTTP/1.1 "):
                        failures.append(f"{url} bad status {status}")
                except AssertionError as exc:
                    failures.append(str(exc))
        self.assertEqual(failures, [])

    def test_cohort_cards(self):
        self.assertEqual(self.cohort["schema"], "x-research-cohort-v4/cards/1")
        self.assertIs(self.cohort["posted"], False)
        self.assertIs(self.cohort["paid"], False)
        self.assertEqual(self.cohort["tools_call_sent"], 0)
        self.assertEqual(self.cohort["verified_receipts_at_or_above_10_usd"], 0)
        self.assertEqual(self.cohort["contact"], "contact@neomorphic.io")
        self.assertIn("v1.7", self.cohort["research_method"])
        self.assertIn("Lane A", self.cohort["lane_frame"])
        self.assertIn("Lane B", self.cohort["lane_frame"])
        self.assertGreaterEqual(len(self.cohort["sites"]), 25)
        self.assertGreaterEqual(len(self.cohort["cards"]), 8)
        lanes = {card["lane"] for card in self.cohort["cards"]}
        self.assertEqual(lanes, {"A", "B"})
        self.assertEqual(self.cohort["x_posts_used_as_counts"], 0)
        self.assertIn("posted: false", self.cohort_report)
        conclusions = self.cohort["conclusions"]
        self.assertEqual(conclusions["verified_receipts_at_or_above_10_usd"], 0)
        commercial = [
            site["url"] for site in self.cohort["sites"]
            if site["role"] == "commercial" and site["classification"]["register_tool_fetched_script"] > 0
        ]
        tool_manager = [
            site["url"] for site in self.cohort["sites"]
            if site["classification"]["window_tool_manager_fetched_script"] > 0
        ]
        self.assertEqual(conclusions["third_party_production_register_tool_urls"], commercial)
        self.assertEqual(conclusions["window_tool_manager_fetched_script_urls"], tool_manager)
        self.assertEqual(conclusions["third_party_production_register_tool_count"], len(commercial))
        self.assertEqual(conclusions["window_tool_manager_fetched_script_count"], len(tool_manager))
        self.assertEqual(walk_source_claim(self.cohort), [])
        for site in self.cohort["sites"]:
            self.assertTrue(site["url"].startswith("https://"), site["url"])
            self.assertIs(site["paid"], False)
            self.assertEqual(site["redirects_followed"], 0)
            if site["status"] is None:
                self.assertTrue(site.get("error"))
        self.assertGreaterEqual(len(conclusions["mpp_manifest_http_200"]), 1)
        self.assertGreaterEqual(len(conclusions["ucp_profile_http_200"]), 1)

    def test_public_copy(self):
        files = public_files()
        blob = "\n".join(path.read_text() for path in files)
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)
        published = "\n".join(
            path.read_text() for path in files if path.name != "test_batch_18.py"
        )
        for phrase in FORBIDDEN:
            self.assertNotIn(phrase, published)
        emails = set(EMAIL.findall(blob))
        self.assertEqual(emails, {"contact@neomorphic.io"})
        template = (ROOT / "docs" / "marketplace-webmcp-lint-v2" / "action.yml.template").read_text()
        for needle in ("document.modelContext", "navigator.modelContext", "window.toolManager", "info_count"):
            self.assertIn(needle, template)
        checklist = (ROOT / "docs" / "marketplace-webmcp-lint-v2" / "PACKAGING-CHECKLIST.md").read_text()
        self.assertIn("posted: false", checklist)
        self.assertIn("v0.2.0", checklist)
        self.assertIn("does not accept", checklist)


if __name__ == "__main__":
    unittest.main()
