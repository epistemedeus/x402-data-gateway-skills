#!/usr/bin/env python3
"""Static checks for the commercial CORS launch kit."""

import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
EM = "\u2014"
EN = "\u2013"
ABUSE = "abuse" + "@"
LLC = "Neomorphic " + "LLC"
FENCE_RE = re.compile(r"```yaml\n(.*?)```", re.DOTALL)
INLINE_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+)>")
BARE_URL_RE = re.compile(r"(?<!\()https?://[^\s<>)\]`]+")
ALLOWED_HOSTS = {
    "github.com",
    "neomorphic.io",
    "api.neomorphic.io",
    "ein.llc",
    "samedaydesk.com",
    "agents.samedaydesk.com",
    "registry.modelcontextprotocol.io",
    "fetch.spec.whatwg.org",
    "raw.githubusercontent.com",
    "example.com",
}
PENDING_MARKERS = (
    "pull/73",
    "pull/74",
    "webmcp-lint v2.0",
    "42/60 = 70.0%",
    "16/60 = 26.7%",
    "8/8 = 100%",
    "neomorphic-io#577",
    "386-target",
    "330 Commons",
)
USES = (
    "epistemedeus/x402-cors-and-tags-check@v0.1.0",
    "epistemedeus/a2a-card-lint@v0.1.0",
    "epistemedeus/mcp-wire-check@v0.1.0",
)


def markdown_files():
    files = sorted(ROOT.glob("*.md"))
    if len(files) != 2:
        raise AssertionError(f"expected 2 markdown files, found {len(files)}")
    return files


def split_lanes(text):
    marker = "## file_on_main and pending PR"
    if marker not in text:
        raise AssertionError("missing pending heading")
    live, pending = text.split(marker, 1)
    return live, pending


def destinations(text):
    found = []
    for match in INLINE_LINK_RE.finditer(text):
        found.append(match.group(1).split()[0])
    for match in AUTOLINK_RE.finditer(text):
        found.append(match.group(1))
    fenced = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    for match in BARE_URL_RE.finditer(fenced):
        found.append(match.group(0).rstrip(".,;:`"))
    return found


class LaunchCommercialCorsTest(unittest.TestCase):
    def test_publication_rules(self):
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            self.assertIn("posted: false", text, path.name)
            self.assertNotIn(EM, text, path.name)
            self.assertNotIn(EN, text, path.name)
            self.assertNotIn(ABUSE, text, path.name)
            self.assertNotIn(LLC, text, path.name)
            self.assertIn("contact@neomorphic.io", text, path.name)
            self.assertIn("live_production", text, path.name)
            self.assertIn("file_on_main", text, path.name)
            self.assertIn("X-Pilot-QA: 1", text, path.name)
            self.assertIn("Count unpaid probes as agent traffic.", text, path.name)
            self.assertIn("Do not count them as customer revenue.", text, path.name)
            self.assertNotIn("outside agent traffic", text, path.name)

    def test_lanes_keep_pending_figures_out_of_live(self):
        kit = (ROOT / "COMMERCIAL-CORS-LAUNCH-KIT.md").read_text(encoding="utf-8")
        live, pending = split_lanes(kit)
        for marker in PENDING_MARKERS:
            self.assertNotIn(marker, live, marker)
            self.assertIn(marker, pending, marker)
        for needle in (
            "3/3",
            "https://neomorphic.io/lab/",
            "https://ein.llc/agents/capabilities",
            "https://samedaydesk.com/webmcp/samedaydesk.mjs",
            "1/89 = 1.1%",
            "https://github.com/marketplace/actions/x402-cors-and-tags-check",
            "https://github.com/marketplace/actions/a2a-card-lint",
            "https://github.com/marketplace/actions/mcp-wire-check",
            "io.github.epistemedeus/neomorphic-commons",
            "com.samedaydesk/task-evidence",
            "ein-llc",
            "EXP-013",
            "totals.measured` is 254",
            "data` length 305",
            "Gateway #306",
            "coverage.continuousHistory` is true",
            "https://samedaydesk.com/start.md",
            "not the published Marketplace tag",
            "v0.1.0",
            "0.2.0",
        ):
            self.assertIn(needle, live, needle)
        guide_live, _guide_pending = split_lanes(
            (ROOT / "MARKETPLACE-ACTIONS-V010-GUIDE.md").read_text(encoding="utf-8")
        )
        for marker in ("42/60", "70.0%", "16/60", "26.7%", "386-target", "330 Commons"):
            self.assertNotIn(marker, guide_live, marker)

    def test_workflow_snippets_are_ten_lines(self):
        seen = set()
        for path in markdown_files():
            fences = FENCE_RE.findall(path.read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(fences), 3, path.name)
            for fence in fences:
                lines = fence.split("\n")
                if lines and lines[-1] == "":
                    lines = lines[:-1]
                self.assertEqual(len(lines), 10, path.name + "\n" + fence)
                for uses in USES:
                    if uses in fence:
                        seen.add(uses)
        self.assertEqual(set(USES), seen)

    def test_links_and_checker_version(self):
        constants = (REPO / "actions/x402-cors-and-tags-check/lib/constants.mjs").read_text(encoding="utf-8")
        self.assertIn("export const CHECKER_VERSION = '0.2.0';", constants)
        skill = (REPO / "skills/x402-cors-and-tags-check/SKILL.md").read_text(encoding="utf-8")
        self.assertIn('version: "0.2.0"', skill)
        for path in markdown_files():
            for dest in destinations(path.read_text(encoding="utf-8")):
                self.assertNotIn(EM, dest, dest)
                self.assertNotIn(EN, dest, dest)
                self.assertNotIn(ABUSE, dest, dest)
                if dest.startswith("#"):
                    continue
                if dest.startswith("mailto:"):
                    self.assertEqual(dest, "mailto:contact@neomorphic.io", dest)
                    continue
                if dest.startswith(("http://", "https://")):
                    parsed = urlparse(dest)
                    self.assertIn(parsed.hostname, ALLOWED_HOSTS, dest)
                    continue
                relative = dest.split("#", 1)[0].split("?", 1)[0]
                target = (path.parent / relative).resolve()
                self.assertTrue(target.is_file(), f"{path.name} missing {dest}")


if __name__ == "__main__":
    unittest.main()
