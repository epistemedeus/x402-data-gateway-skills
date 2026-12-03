#!/usr/bin/env python3
"""Schema, dedup, and copy checks for Commons batch 19.

The catalog fetch and the host probes are unpaid GETs. Each request sends
X-Pilot-QA: 1 and a User-Agent that cites contact@neomorphic.io.
X-Pilot-QA: 1 marks synthetic QA traffic. These observations establish availability only.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
UNITS_URL = "https://neomorphic.io/commons/units.json"
UA = "x402-commons-batch19-readonly/1.0 (unpaid GET; contact@neomorphic.io)"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
COPY_DIRS = (HERE,)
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
    "mpp-challenge-not-exposed",
    "mpp-www-authenticate-payment-no-x402",
    "mpp-payment-challenge-cors-absent",
    "mpp-402-without-payment-required-header",
    "mpp-401-receipt-required",
    "mpp-x402-dual-challenge",
    "ucp-shopping-binding-empty",
    "ucp-profile-cors-absent",
    "ucp-well-known-html",
    "browser-exposable-bazaar-header",
    "initialize-not-jsonrpc",
    "initialize-origin-rejected",
    "initialize-auth-rejected",
    "agent-card-url-not-top-level",
)
FORBIDDEN = (
    "outside agent traffic",
    "inside the customer revenue record",
    "excluded from demand",
    "abuse@",
    "Neomorphic LLC",
    "254/305",
    "Open PR #74",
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
        raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if not raw.endswith(b"\r\n"):
            raw += b"\r\n"
        if b"\r\n\r\n" not in raw:
            raw += b"\r\n"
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
            if path.is_file() and path.suffix in {".md", ".json", ".py"}:
                found.append(path)
    return found


class Batch19Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.envelope = json.loads((HERE / "batch-19-units.json").read_text())
        cls.report = (HERE / "BATCH-19-REPORT.md").read_text()
        cls.batch18 = json.loads((ROOT / "research" / "commons-batch-18" / "batch-18-units.json").read_text())
        cls.candidate = load_candidate()

    def test_schema_uniqueness_and_copy_rules(self):
        self.assertEqual(self.candidate.validate_envelope(self.envelope), [])
        self.assertIs(self.envelope["publish"], False)
        self.assertIs(self.envelope["network_write"], False)
        self.assertIs(self.envelope["posted"], False)
        self.assertIs(self.envelope["paid"], False)
        self.assertEqual(self.envelope["tools_call_sent"], 0)
        self.assertEqual(self.envelope["x_posts_used_as_counts"], 0)
        self.assertEqual(self.envelope["verified_receipts_at_or_above_10_usd"], 0)
        self.assertEqual(self.envelope["contact"], "contact@neomorphic.io")
        self.assertIn("v1.8", self.envelope["research_method"])
        self.assertEqual(self.envelope["pipeline_if_batch_18_published"], {"from": 355, "to": 380})
        self.assertEqual(self.envelope["wildcard_star_402_count"], 0)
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
            self.assertEqual(unit["created_by"], "research:commons-batch-19")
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
            self.assertNotIn("\u2014", unit["insight"]["detail"])
            self.assertNotIn("\u2013", unit["insight"]["detail"])
        self.assertIn("posted: false", self.report)
        self.assertIn("355", self.report)
        self.assertIn("380", self.report)
        self.assertIn("v1.8", self.report)

    @unittest.skipUnless(os.environ.get("PILOT_VERIFY_LIVE_READS") == "1", "live reads require explicit opt-in")
    def test_zero_overlap_with_live_catalog_and_batch_18(self):
        raw = curl(UNITS_URL)
        status, _headers, body = split_response(raw)
        self.assertTrue(status.startswith("HTTP/1.1 "))
        payload = json.loads(body)
        records, ids, hosts, urls, keys = catalog_index(payload)
        self.assertGreaterEqual(len(records), 330)
        self.assertEqual(self.envelope["catalog_records_checked"], len(records))
        prior_records, prior_ids, prior_hosts, prior_urls, prior_keys = catalog_index(self.batch18)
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

    @unittest.skipUnless(os.environ.get("PILOT_VERIFY_LIVE_READS") == "1", "live reads require explicit opt-in")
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

    def test_public_copy(self):
        files = public_files()
        blob = "\n".join(path.read_text() for path in files)
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)
        published = "\n".join(
            path.read_text() for path in files if path.name != "test_batch_19.py"
        )
        for phrase in FORBIDDEN:
            self.assertNotIn(phrase, published)
        emails = set(EMAIL.findall(published))
        self.assertEqual(emails, {"contact@neomorphic.io"})
        self.assertIn("marks synthetic QA traffic", published)
        self.assertIn("establish availability only", published)


if __name__ == "__main__":
    unittest.main()
