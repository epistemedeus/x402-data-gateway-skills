#!/usr/bin/env python3
"""Static checks for the Pilot Agent Commerce Skill Pack."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
EM = "\u2014"
EN = "\u2013"
ABUSE = "abuse" + "@"
LLC = "Neomorphic " + "LLC"
EXPECTED_FILES = {
    "PILOT-SKILL-PACK.md",
    "skills-pack-manifest.json",
    "test_skills_pack.py",
}


def pack_files():
    return sorted(path for path in ROOT.iterdir() if path.is_file() and path.suffix != ".pyc")


def load_manifest():
    return json.loads((ROOT / "skills-pack-manifest.json").read_text(encoding="utf-8"))


def action_meta(path):
    name = description = author = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("name:"):
            name = line.split(":", 1)[1].strip()
        elif line.startswith("description:"):
            description = line.split(":", 1)[1].strip()
        elif line.startswith("author:"):
            author = line.split(":", 1)[1].strip()
        if line.startswith("runs:"):
            break
    return name, description, author


def skill_version(path):
    in_meta = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("metadata:"):
            in_meta = True
            continue
        if in_meta and line.startswith("  version:"):
            return line.split(":", 1)[1].strip().strip('"')
        if in_meta and line and not line.startswith(" "):
            break
    raise AssertionError(f"no skill version in {path}")


def mit_action_slugs():
    found = []
    for folder in sorted((REPO / "actions").iterdir()):
        license_path = folder / "LICENSE"
        manifest_path = folder / "action.yml"
        if not license_path.is_file() or not manifest_path.is_file():
            continue
        if license_path.read_text(encoding="utf-8").startswith("MIT License"):
            found.append(folder.name)
    return found


class SkillsPackPilotTest(unittest.TestCase):
    def test_public_copy(self):
        files = pack_files()
        self.assertEqual({path.name for path in files}, EXPECTED_FILES)
        guide = (ROOT / "PILOT-SKILL-PACK.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(guide.count("posted: false"), 2)
        self.assertIn("contact@neomorphic.io", guide)
        self.assertIn("Count it as agent traffic. Do not count it as customer revenue.", guide)
        self.assertNotIn("outside demand", guide)
        self.assertNotIn("outside customer revenue", guide)
        self.assertNotIn("outside agent traffic", guide)
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn(EM, text, path.name)
            self.assertNotIn(EN, text, path.name)
            self.assertNotIn(ABUSE, text.lower(), path.name)
            self.assertNotIn(LLC, text, path.name)
            if "ein.llc" in text.lower() or "samedaydesk" in text.lower():
                self.assertNotIn(LLC, text, path.name)

    def test_checkout_actions_match_the_manifest(self):
        manifest = load_manifest()
        self.assertIs(manifest["posted"], False)
        self.assertEqual(manifest["contact"], "contact@neomorphic.io")
        self.assertEqual(
            manifest["installAll"],
            "npx skills add epistemedeus/x402-data-gateway-skills --all --yes",
        )
        self.assertIs(manifest["probe"]["customerRevenue"], False)
        self.assertEqual(manifest["probe"]["header"], "X-Pilot-QA: 1")
        slugs = mit_action_slugs()
        recorded = [item["slug"] for item in manifest["actionsInCheckout"]]
        self.assertEqual(recorded, slugs)
        self.assertEqual(len(recorded), 9)
        self.assertNotIn("mpp-and-ucp-check", recorded)
        guide = (ROOT / "PILOT-SKILL-PACK.md").read_text(encoding="utf-8")
        self.assertIn(manifest["installAll"], guide)
        for item in manifest["actionsInCheckout"]:
            folder = REPO / item["actionPath"]
            skill = REPO / item["skillPath"] / "SKILL.md"
            self.assertTrue(folder.is_dir(), item["slug"])
            self.assertTrue((folder / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))
            name, description, author = action_meta(folder / "action.yml")
            self.assertEqual(item["name"], name)
            self.assertEqual(item["description"], description)
            self.assertEqual(item["author"], author)
            self.assertTrue(item["inCheckout"])
            self.assertEqual(item["license"], "MIT")
            self.assertEqual(item["skillVersion"], skill_version(skill))
            self.assertIn("license: MIT", skill.read_text(encoding="utf-8"))
            self.assertEqual(
                item["install"],
                f"npx skills add epistemedeus/x402-data-gateway-skills --skill {item['slug']} --yes",
            )
            self.assertIn(item["install"], guide)
            self.assertIn(item["uses"], guide)
            self.assertIn("@MAIN_OR_TAG", item["uses"])

    def test_action_10_is_recorded_and_not_copied(self):
        manifest = load_manifest()
        action = manifest["action10"]
        self.assertEqual(action["slug"], "mpp-and-ucp-check")
        self.assertEqual(action["pullRequest"], 78)
        self.assertIs(action["inCheckout"], False)
        self.assertFalse((REPO / action["actionPath"]).exists())
        self.assertFalse((REPO / action["skillPath"]).exists())
        self.assertEqual(action["skillsShDownload"]["status"], 404)
        self.assertIs(action["skillsShSearch"]["indexed"], False)
        guide = (ROOT / "PILOT-SKILL-PACK.md").read_text(encoding="utf-8")
        self.assertIn("https://github.com/epistemedeus/x402-data-gateway-skills/pull/78", guide)
        self.assertIn(action["installShape"], guide)
        self.assertIn(action["uses"], guide)
        self.assertIn("HTTP 404", guide)

    def test_skills_sh_9_of_9_download_and_0_of_9_search(self):
        manifest = load_manifest()
        block = manifest["skillsSh"]
        checks = block["checks"]
        self.assertEqual(len(checks), 9)
        self.assertEqual([item["slug"] for item in checks], [item["slug"] for item in manifest["actionsInCheckout"]])
        self.assertEqual(block["download200"], "9/9")
        self.assertEqual(block["searchIndexed"], "0/9")
        self.assertEqual(block["searchVersion"], "algolia")
        self.assertEqual(sum(1 for item in checks if item["download"]["status"] == 200), 9)
        self.assertEqual(sum(1 for item in checks if item["search"]["indexed"] is False), 9)
        for item in checks:
            self.assertEqual(item["download"]["status"], 200)
            self.assertEqual(item["download"]["skillName"], item["slug"])
            self.assertIs(item["download"]["licenseMIT"], True)
            self.assertEqual(item["search"]["status"], 200)
            self.assertEqual(item["search"]["searchVersion"], "algolia")
            self.assertEqual(item["search"]["count"], 0)
            self.assertEqual(item["search"]["skillsLength"], 0)
            self.assertIs(item["search"]["indexed"], False)
            self.assertIn("/api/download/", item["download"]["url"])
            self.assertIn("q=" + item["slug"], item["search"]["url"])
        controls = block["controls"]
        self.assertEqual([item["slug"] for item in controls], ["wallet-enrich", "company-enrich"])
        self.assertTrue(all(item["indexed"] for item in controls))
        self.assertTrue(all(item["inCohort"] is False for item in controls))
        self.assertTrue(all(item["installsCopied"] is False for item in controls))
        page = block["directoryPage"]
        self.assertEqual(page["status"], 200)
        self.assertEqual(page["visibleTotalInstalls"], 17)
        self.assertTrue(all(page["htmlContainsSlug"][item["slug"]] for item in checks))
        self.assertIs(page["htmlContainsSlug"]["mpp-and-ucp-check"], False)
        guide = (ROOT / "PILOT-SKILL-PACK.md").read_text(encoding="utf-8")
        self.assertIn("download_200: 9/9", guide)
        self.assertIn("search_indexed: 0/9", guide)
        self.assertIn("17 total installs", guide)
        self.assertIn("17 is not customer revenue.", guide)
        self.assertIn("v2.0", guide)
        self.assertIn("2.1.0", guide)
        self.assertIn("default-branch skill text that says v2.0", guide)
        self.assertIn("2026-12-03T13:29:08Z", block["webmcpDefaultBranchNote"])

    def test_registry_pairing(self):
        manifest = load_manifest()
        rows = []
        for entry in manifest["mcpRegistry"]:
            self.assertEqual(entry["status"], 200)
            rows.extend(entry["matches"])
        by_name = {}
        for row in rows:
            by_name.setdefault(row["name"], []).append(row)
        commons = by_name["io.github.epistemedeus/neomorphic-commons"]
        self.assertEqual(len(commons), 1)
        self.assertEqual(commons[0]["version"], "1.0.0")
        self.assertIs(commons[0]["isLatest"], True)
        self.assertEqual(commons[0]["remotes"][0]["url"], "https://api.neomorphic.io/commons/mcp")
        task = by_name["com.samedaydesk/task-evidence"]
        self.assertEqual(len(task), 1)
        self.assertEqual(task[0]["version"], "1.2.0")
        self.assertIs(task[0]["isLatest"], True)
        self.assertEqual(task[0]["remotes"][0]["url"], "https://samedaydesk.com/mcp")
        ein = by_name["io.github.epistemedeus/ein-llc"]
        latest = [row for row in ein if row["isLatest"] is True]
        stale = [row for row in ein if row["isLatest"] is False]
        self.assertEqual([row["version"] for row in latest], ["2026.11.24"])
        self.assertEqual(sorted(row["version"] for row in stale), ["2026.09.24", "2026.11.23"])
        self.assertTrue(all(row["remotes"][0]["url"] == "https://ein.llc/mcp" for row in ein))
        self.assertTrue(all(row["officialStatus"] == "active" for row in rows))
        pairing = {item["slug"]: item for item in manifest["skillsSh"]["pairingSkills"]}
        self.assertEqual(pairing["neomorphic-lab-doctor"]["download"]["status"], 404)
        self.assertEqual(pairing["neomorphic-lab-doctor"]["search"]["count"], 0)
        self.assertIs(pairing["neomorphic-lab-doctor"]["installLineInSkill"], True)
        self.assertEqual(pairing["samedaydesk-task-result"]["search"]["followUpHit"]["source"], "epistemedeus/samedaydesk-skill")
        self.assertEqual(pairing["samedaydesk-task-result"]["search"]["followUpHit"]["installs"], 1)
        self.assertIs(pairing["samedaydesk-task-result"]["search"]["exactSourceMatch"], False)
        self.assertEqual(pairing["ein-llc-activation-continuation"]["search"]["followUpHit"]["source"], "epistemedeus/ein-llc-skill")
        self.assertEqual(pairing["ein-llc-activation-continuation"]["download"]["status"], 404)
        guide = (ROOT / "PILOT-SKILL-PACK.md").read_text(encoding="utf-8")
        for item in pairing.values():
            self.assertIn(item["install"], guide)
            self.assertIn(item["pairsWith"], guide)
        for url in (
            "https://api.neomorphic.io/commons/mcp",
            "https://samedaydesk.com/mcp",
            "https://ein.llc/mcp",
        ):
            self.assertIn(url, guide)
        self.assertIn("does not pay, sign, or settle", guide)
        self.assertIn("does not claim, pay, or file", guide)
        self.assertIn("does not collect that price and does not change it", guide)


if __name__ == "__main__":
    unittest.main()
