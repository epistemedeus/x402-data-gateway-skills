#!/usr/bin/env python3
"""Schema, dedup, and dead-host checks for Commons batch 17.

The catalog fetch and the host probes are unpaid GETs. Each request sends
X-Pilot-QA: 1 and a User-Agent that cites contact@neomorphic.io.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
UNITS_URL = "https://neomorphic.io/commons/units.json"
UA = "x402-commons-batch17-readonly/1.0 (unpaid GET; contact@neomorphic.io)"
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
    "resource-tags-over-5",
    "expose-headers-omit-payment",
    "bazaar-header-not-ready",
    "initialize-origin-rejected",
    "initialize-not-jsonrpc",
    "registry-remote-mismatch",
    "agent-card-version-missing",
    "agent-card-capabilities-not-object",
    "agent-card-signatures-absent",
    "auth-md-case-mismatch",
    "navigator-modelcontext-still-published",
    "navigator-modelcontext-removal",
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
    records = payload["data"] if isinstance(payload, dict) else payload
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


class Batch17Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.envelope = json.loads((HERE / "batch-17-units.json").read_text())
        cls.report = (HERE / "BATCH-17-REPORT.md").read_text()
        cls.candidate = load_candidate()

    def test_schema_uniqueness_and_copy_rules(self):
        self.assertEqual(self.candidate.validate_envelope(self.envelope), [])
        self.assertIs(self.envelope["publish"], False)
        self.assertIs(self.envelope["network_write"], False)
        self.assertEqual(self.envelope["contact"], "contact@neomorphic.io")
        self.assertEqual(self.envelope["verified_receipts_at_or_above_10_usd"], 0)
        self.assertIs(self.envelope["paid"], False)
        self.assertEqual(self.envelope["tools_call_sent"], 0)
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
        blob = json.dumps(self.envelope) + self.report
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)
        self.assertNotIn("abuse@", blob.lower())
        self.assertNotIn("Neomorphic" + " LLC", blob)
        for unit in units:
            note = unit["extensions"]["neomorphic:sources"][0]["note"]
            self.assertIn("dead_host none", note)
            self.assertIn("body_sha256", note)
            self.assertRegex(note, r"body_sha256 [0-9a-f]{64}")
            self.assertRegex(note, r"status \d{3}")
            command = unit["extensions"]["neomorphic:fix"]["steps"][0]
            self.assertNotIn("\n", command)
            self.assertTrue(
                "x402-doctor.py" in command or command.startswith("python3 actions/") or command.startswith("node actions/"),
                command,
            )
            http = unit["extensions"]["neomorphic:signature"]["http"]
            if http == 402:
                for name in ACCOUNTING:
                    self.assertIn(name, note)
                    self.assertIn(name, unit["insight"]["detail"])

    def test_zero_overlap_with_live_catalog(self):
        raw = curl(UNITS_URL)
        _status, _headers, body = split_response(raw)
        payload = json.loads(body)
        records, ids, hosts, urls, keys = catalog_index(payload)
        self.assertGreaterEqual(len(records), 305)
        for unit in self.envelope["units"]:
            signature = unit["extensions"]["neomorphic:signature"]
            observation = unit["extensions"]["neomorphic:sources"][0]["url"]
            host = urlsplit(observation).hostname.lower()
            self.assertNotIn(unit["id"], ids)
            self.assertNotIn(signature["key"], keys)
            self.assertNotIn(signature["provider"], hosts)
            self.assertNotIn(host, hosts)
            self.assertNotIn(observation, urls)
            self.assertNotIn(observation.split("?")[0], urls)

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


if __name__ == "__main__":
    unittest.main()
