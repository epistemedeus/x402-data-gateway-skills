#!/usr/bin/env python3
"""Offline tests for the manifest dry-run verifier."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent / "pilot-manifests"
sys.path.insert(0, str(HERE))

import validate_manifests as checker  # noqa: E402


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


class ManifestStaticTest(unittest.TestCase):
    def test_committed_files_pass_offline(self):
        errors, lines = checker.run(HERE, checker.BAKED_RULES, fetch=None)
        self.assertEqual(errors, [])
        self.assertIn("result: pass", lines)
        self.assertIn("neomorphic-commons-server.json: schema ok, urls 4", lines)
        self.assertIn("samedaydesk-server.json: schema ok, urls 5", lines)
        self.assertIn("ein-llc-server.json: schema ok, urls 3", lines)
        self.assertIn("glama.json: repository template, maintainer placeholder", lines)
        self.assertIn("glama.well-known.json: claim template unfilled", lines)

    def test_required_live_urls_are_the_recorded_rows(self):
        doctor = load("neomorphic-commons-server.json")
        self.assertEqual(doctor["remotes"][0]["url"], "https://api.neomorphic.io/api/lab/v1/doctor")
        self.assertEqual(doctor["websiteUrl"], "https://neomorphic.io/commons/units.json")
        self.assertEqual(len(doctor["description"]), 88)
        sameday = load("samedaydesk-server.json")
        self.assertEqual(sameday["websiteUrl"], "https://samedaydesk.com/start.md")
        self.assertEqual(sameday["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["links"]["x402WellKnown"], "https://agents.samedaydesk.com/.well-known/x402")
        self.assertEqual(sameday["version"], "1.23.55")
        ein = load("ein-llc-server.json")
        self.assertEqual(ein["websiteUrl"], "https://ein.llc/skill.md")
        self.assertEqual(ein["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["links"]["agentCard"], "https://ein.llc/.well-known/agent-card.json")
        remote = [row for row in ein["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["verified"] if row["role"] == "remote"][0]
        self.assertEqual(remote["url"], "https://ein.llc/mcp")
        self.assertEqual(remote["getStatus"], 405)
        self.assertEqual(remote["headStatus"], 405)
        self.assertEqual(remote["allow"], "POST")
        for document in (doctor, sameday, ein):
            block = document["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]
            self.assertFalse(block["submitted"])
            self.assertFalse(block["network_write"])
            self.assertEqual(block["contact"], "contact@neomorphic.io")

    def test_long_description_and_missing_verification_fail(self):
        document = load("neomorphic-commons-server.json")
        broken = copy.deepcopy(document)
        broken["description"] = "x" * 101
        errors = checker.check_server(broken, checker.BAKED_RULES)
        self.assertTrue(any("description" in item for item in errors))
        dropped = copy.deepcopy(document)
        dropped["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["verified"] = [
            row for row in dropped["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["verified"]
            if row["url"] != document["websiteUrl"]
        ]
        errors = checker.check_server(dropped, checker.BAKED_RULES)
        self.assertTrue(any(document["websiteUrl"] in item for item in errors))

    def test_filled_claim_token_is_refused(self):
        document = load("glama.well-known.json")
        document["claim"] = "glama_claim_" + ("a" * 32)
        errors = checker.check_glama_claim(document)
        self.assertTrue(errors)

    def test_live_row_uses_the_injected_fetch(self):
        document = load("ein-llc-server.json")
        rows = document["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["verified"]

        def fetch(url, method):
            row = [item for item in rows if item["url"] == url][0]
            status = row["getStatus"] if method == "GET" else row["headStatus"]
            return {"status": status, "content_type": row["contentType"] + "; charset=utf-8", "allow": row.get("allow")}

        errors = []
        for row in rows:
            errors.extend(checker.check_live_row(row, fetch))
        self.assertEqual(errors, [])

        def mismatch(url, method):
            return {"status": 500, "content_type": "text/plain", "allow": None}

        errors = checker.check_live_row(rows[-1], mismatch)
        self.assertTrue(any("405" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
