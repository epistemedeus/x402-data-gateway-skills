#!/usr/bin/env python3
"""Static checks for the Phase 1 compendium."""

import hashlib
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
EM = "\u2014"
EN = "\u2013"
ABUSE = "abuse" + "@"
LLC = "Neomorphic " + "LLC"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>)\]\"'`]+")
ALLOWED_HOSTS = {
    "github.com",
    "raw.githubusercontent.com",
    "neomorphic.io",
    "api.neomorphic.io",
    "ein.llc",
    "samedaydesk.com",
    "agents.samedaydesk.com",
    "registry.modelcontextprotocol.io",
    "skills.sh",
    "www.skills.sh",
    "webmachinelearning.github.io",
    "developer.chrome.com",
    "mpp.dev",
    "example.com",
}


def one_dp(numerator, denominator):
    return f"{(numerator / denominator) * 100:.1f}"


class CompendiumTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md_path = ROOT / "STATE-OF-AGENTIC-COMMERCE-2026-12-03.md"
        cls.json_path = ROOT / "COMPENDIUM-INDEX.json"
        cls.md = cls.md_path.read_text(encoding="utf-8")
        cls.raw = cls.json_path.read_text(encoding="utf-8")
        cls.doc = json.loads(cls.raw)

    def test_json_parses_and_posted_false(self):
        self.assertIsInstance(self.doc, dict)
        self.assertIs(self.doc["posted"], False)
        self.assertIn("posted: false", self.md)
        self.assertEqual(self.doc["contact"], "contact@neomorphic.io")
        self.assertEqual(self.doc["verified_receipts_at_or_above_10_usd"], 0)
        self.assertIs(self.doc["qa_probes_are_customer_revenue"], False)
        self.assertIs(self.doc["qa_probes_count_as_outside_demand"], False)
        self.assertIs(self.doc["qa_probes_count_as_agent_traffic"], True)

    def test_dashes_contact_and_brand(self):
        for label, text in (("markdown", self.md), ("json", self.raw)):
            self.assertNotIn(EM, text, label)
            self.assertNotIn(EN, text, label)
            self.assertNotIn(ABUSE, text, label)
            self.assertNotIn(LLC, text, label)
            emails = set(EMAIL_RE.findall(text))
            self.assertEqual(emails, {"contact@neomorphic.io"}, label)

    def test_parity_lanes_stay_distinct(self):
        parity = self.doc["parity"]
        self.assertEqual(parity["v5_targets"], 905)
        self.assertEqual(parity["v5_pass"], 392)
        self.assertEqual(parity["v5_warn"], 165)
        self.assertEqual(parity["v5_fail"], 348)
        self.assertEqual(
            parity["v5_pass"] + parity["v5_warn"] + parity["v5_fail"],
            905,
        )
        self.assertEqual(parity["live_api_entries"], 386)
        self.assertEqual(parity["live_api_totals_measured"], 386)
        self.assertEqual(parity["live_api_pass"], 117)
        self.assertEqual(parity["live_api_warn"], 112)
        self.assertEqual(parity["live_api_fail"], 157)
        self.assertEqual(parity["live_api_live_http"], 383)
        self.assertEqual(parity["live_api_http_status_observed"], 383)
        self.assertEqual(parity["live_api_artifact"], "2026-12-03-v4")
        self.assertEqual(parity["live_commons_records"], 330)
        self.assertEqual(parity["file_on_main_v4_results"], 386)
        self.assertNotEqual(parity["v5_targets"], parity["live_api_entries"])
        self.assertNotEqual(parity["live_api_entries"], parity["live_commons_records"])
        self.assertNotEqual(parity["live_api_live_http"], parity["live_api_entries"])
        self.assertEqual(parity["v5_bytes"], 2767474)
        self.assertEqual(
            parity["v5_sha256"],
            "2f9431baefcec3b613fe8e3560d97f757e8e7e1b1976a5f2743a0e34f610cf5c",
        )
        self.assertEqual(
            parity["live_commons_sha256"],
            "62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3",
        )
        self.assertEqual(
            parity["file_on_main_v4_sha256"],
            "8d7ce318dbc60d46132df5806f43fc21838548388afa8e2dcd865a455a5331c6",
        )
        pr77 = self.doc["lanes"]["accepted_pull_request_77"]
        self.assertEqual(pr77["targets"], 905)
        self.assertEqual(pr77["state"], "MERGED")
        self.assertEqual(pr77["source_commit"], "d041282b12a6e8943e8b679b89c8b9849deae824")
        self.assertEqual(pr77["merge_commit"], "d57d4f3d9a1240519a163584e4ab1840f4acce80")
        archive = (Path(__file__).resolve().parents[2] / "conformance-index" / "index-2026-12-03-v5.json").read_bytes()
        self.assertEqual(hashlib.sha256(archive).hexdigest(), pr77["sha256"])
        actual = json.loads(archive)
        mcp = self.doc["stack"]["layer_2_capabilities_and_skills"]["mcp_v5"]
        self.assertEqual(mcp["parsed_offered_version_matches"], actual["mcp_initialize_summary"]["parsed_offered_version_matches"])
        self.assertIsNone(mcp["verified_correlated_initializes"])
        self.assertEqual(pr77["evidence"], actual["evidence"])
        self.assertEqual(self.doc["lanes"]["open_pull_request_578"]["public_total_count"], 0)
        self.assertIsNone(self.doc["lanes"]["open_pull_request_578"]["measured_targets"])

    def test_markdown_repeats_the_measured_lanes(self):
        parity = self.doc["parity"]
        required = [
            "live_production",
            "file_on_main",
            "The accepted PR 77 historical projection contains 905 targets, 392 PASS, 165 WARN, 348 FAIL.",
            "Live production API entries: 386.",
            "Live HTTP status observed: 383.",
            "Live Commons catalog records: 330.",
            "qa_probes_are_customer_revenue` is false",
            "qa_probes_count_as_outside_demand` is false",
            "qa_probes_count_as_agent_traffic` is true",
            "Verified receipts at or above 10 USD: 0.",
            "X-Pilot-QA: 1",
            parity["v5_sha256"],
            parity["live_commons_sha256"],
            parity["file_on_main_v4_sha256"],
            "projects 355 if its candidates are integrated",
            "the pipeline reaches 380",
            "The measured directory count is 9.",
            "9 of 9",
            "31 skill directories",
            "count` 0",
        ]
        for needle in required:
            self.assertIn(needle, self.md, needle)
        self.assertIn(str(parity["v5_targets"]), self.md)
        self.assertIn(str(parity["live_api_entries"]), self.md)
        self.assertIn(str(parity["live_commons_records"]), self.md)

    def test_stack_fractions_match_the_v5_counts(self):
        protocols = self.doc["lanes"]["accepted_pull_request_77"]["by_protocol"]
        total = 0
        passed = 0
        warned = 0
        failed = 0
        for row in protocols.values():
            total += row["targets"]
            passed += row["pass"]
            warned += row["warn"]
            failed += row["fail"]
            self.assertEqual(row["pass"] + row["warn"] + row["fail"], row["targets"])
        self.assertEqual((total, passed, warned, failed), (905, 392, 165, 348))
        x402 = protocols["x402"]
        a2a = protocols["a2a"]
        mpp = protocols["mpp"]
        ucp = protocols["ucp"]
        self.assertEqual(one_dp(x402["fail"], x402["targets"]), "75.2")
        self.assertEqual(one_dp(a2a["fail"], a2a["targets"]), "24.6")
        self.assertEqual(one_dp(mpp["fail"], mpp["targets"]), "69.2")
        self.assertEqual(ucp["pass"], 20)
        self.assertEqual(ucp["fail"], 0)
        layer3 = self.doc["stack"]["layer_3_payment_and_settlement"]
        self.assertEqual(layer3["x402_v5"]["bazaar_header_ready_percent_1dp"], "97.2")
        self.assertEqual(one_dp(278, 286), "97.2")
        self.assertEqual(layer3["browser_402_v5"]["browser_readable_402_percent_1dp"], "41.3")
        self.assertEqual(one_dp(125, 303), "41.3")
        commercial = layer3["commercial_rows_in_v5"]
        self.assertEqual(commercial["rows"], 60)
        self.assertEqual(commercial["exposes_payment_required_false"], 42)
        self.assertEqual(commercial["required_brand_rows"], 8)
        self.assertEqual(commercial["required_brand_exposes_payment_required_false"], 8)
        self.assertEqual(commercial["samedaydesk_verdict"], "PASS")
        self.assertIs(commercial["reprobed_in_this_compendium_run"], False)
        self.assertEqual(one_dp(42, 60), "70.0")
        self.assertIn("42 of 60 is 70.0%.", self.md)
        self.assertIn("8 of 8", self.md)

    def test_inventory_counts(self):
        self.assertEqual(len(self.doc["mit_actions"]), 9)
        self.assertEqual(self.doc["combined_source_projection"]["mit_action_count_with_pr78"], 10)
        self.assertEqual(self.doc["combined_source_projection"]["skill_directory_count_with_pr78"], 32)
        self.assertEqual(len(self.doc["marketplace_repositories"]), 4)
        self.assertTrue(all(row["marketplace_http"] == 200 for row in self.doc["marketplace_repositories"]))
        self.assertTrue(all(row["license"] == "MIT" for row in self.doc["marketplace_repositories"]))
        self.assertEqual(len(self.doc["mcp_registry_servers"]), 3)
        for server in self.doc["mcp_registry_servers"]:
            self.assertEqual(server["status"], "active")
            self.assertIs(server["is_latest"], True)
            self.assertEqual(server["http"], 200)
        self.assertEqual(len(self.doc["webmcp_pilot_brands"]), 3)
        self.assertEqual(len(self.doc["skills"]), 31)
        downloads = [row["skills_sh_download"]["http"] for row in self.doc["skills"]]
        self.assertEqual(downloads.count(200), 17)
        self.assertEqual(downloads.count(404), 14)
        action_ok = [
            row for row in self.doc["skills"]
            if row["pairs_with_action"] and row["skills_sh_download"]["http"] == 200
        ]
        self.assertEqual(len(action_ok), 9)
        self.assertEqual(self.doc["skills_sh"]["visible_skill_count"], 17)
        self.assertEqual(self.doc["skills_sh"]["search"][0]["count"], 0)
        self.assertIs(self.doc["skills_sh"]["installs_counted_as_receipts"], False)
        pipeline = self.doc["commons_pipeline"]
        self.assertEqual(pipeline["live_records"], 330)
        self.assertEqual(pipeline["batch_17_ids_in_live"], 25)
        self.assertEqual(pipeline["batch_18_ids_in_live"], 0)
        self.assertIn("Archived catalog body unavailable", pipeline["batch_17_and_18_id_membership_evidence"])
        self.assertEqual(pipeline["pipeline_if_batch_18_published"], 355)
        self.assertEqual(pipeline["conditional_pipeline_if_batch_18_and_19_integrated"], 380)
        self.assertEqual(pipeline["full_330_seed_id_disjointness"], "UNVERIFIED")
        self.assertEqual(
            pipeline["live_records"] + pipeline["batch_18_units"],
            355,
        )
        cited = [row["id"] for row in self.doc["experiments_cited"]]
        self.assertEqual(cited, ["EXP-001", "EXP-013", "EXP-014", "EXP-016"])
        self.assertIs(self.doc["exp_001_through_017_complete_roster"], False)
        self.assertIs(self.doc["research_method_v1_0_stamp_found"], False)
        self.assertIs(self.doc["research_method_v1_8_stamp_found"], False)
        stamps = [row["stamp"] for row in self.doc["research_method_stamps"]]
        self.assertEqual(stamps, ["v1.1", "v1.2", "v1.3", "v1.4", "v1.5", "v1.6", "v1.7"])
        survey = self.doc["stack"]["layer_1_discovery_and_browser_tools"]["v5_survey"]
        self.assertEqual(survey["real_script"], 3)
        self.assertEqual(survey["live_http_200"], 58)
        self.assertEqual(survey["window_tool_manager_real_script"], 0)
        ucp = self.doc["stack"]["layer_1_discovery_and_browser_tools"]["ucp_v5"]
        self.assertEqual((ucp["targets"], ucp["pass"]), (20, 20))

    def test_links_stay_on_allowed_hosts(self):
        for label, text in (("markdown", self.md), ("json", self.raw)):
            for match in URL_RE.findall(text):
                dest = match.rstrip(".,;")
                parsed = urlparse(dest)
                self.assertIn(parsed.hostname, ALLOWED_HOSTS, f"{label} {dest}")
                self.assertNotIn(ABUSE, dest)


if __name__ == "__main__":
    unittest.main()
