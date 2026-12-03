#!/usr/bin/env python3
"""Checks for the 254-endpoint launch pack. Standard library only."""

import os
import pathlib
import re
import stat
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "launch-254"
PACK = ROOT / "distribution" / "zero-cost-directory-pack"

PACK_FILES = (
    DOCS / "STATE-OF-AGENT-PROTOCOLS-2026-12.md",
    DOCS / "AGENTS-MD-SNIPPET.md",
    DOCS / "SHOW-HN-AND-X-DRAFTS.md",
    PACK / "GLAMA-AND-AWESOME-MCP.md",
    PACK / "A2A-DIRECTORY-AND-CLAWHUB.md",
    PACK / "SKILLS-SH-SEED-DRYRUN.sh",
    PACK / "test_launch_pack.py",
)

ALLOWED_PREFIXES = (
    "docs/launch-254/",
    "distribution/zero-cost-directory-pack/",
)

FIGURES = {
    "targets_2026_12_02": "140",
    "targets_2026_12_03": "186",
    "targets_v3": "254",
    "pass_v3": "50",
    "warn_v3": "95",
    "fail_v3": "109",
    "pass_pct_v3": "19.7",
    "warn_pct_v3": "37.4",
    "fail_pct_v3": "42.9",
    "x402_targets": "88",
    "x402_pass": "10",
    "x402_warn": "1",
    "x402_fail": "77",
    "x402_fail_pct": "87.5",
    "mcp_targets": "79",
    "mcp_pass": "1",
    "mcp_warn": "74",
    "mcp_fail": "4",
    "mcp_warn_pct": "93.7",
    "a2a_targets": "61",
    "a2a_pass": "39",
    "a2a_warn": "6",
    "a2a_fail": "16",
    "a2a_fail_pct": "26.2",
    "storefront_targets": "26",
    "storefront_pass": "0",
    "storefront_warn": "14",
    "storefront_fail": "12",
    "storefront_fail_pct": "46.2",
    "bazaar_402": "82",
    "bazaar_ready": "76",
    "bazaar_pct": "92.7",
    "p1_v1": "66",
    "p1_v2": "66",
    "p1_v3": "16",
    "p3_v1": "12",
    "p3_v2": "12",
    "p3_v3": "0",
    "p4_v1": "48",
    "p4_v2": "48",
    "p4_v3": "8",
    "p5_v1": "6",
    "p5_v2": "6",
    "p5_v3": "8",
    "p6_v1": "26",
    "p6_v2": "12",
    "p6_v3": "6",
    "p10_v2": "0",
    "p10_v3": "8",
    "static_conformance_status": "200",
    "house_conformance_status": "404",
    "static_receipt_status": "200",
    "house_receipt_status": "404",
    "skills_directories": "29",
    "skills_listed_installs_1": "8",
    "skills_unseeded_actions": "7",
    "skills_other_unlisted": "14",
    "catalog_records": "280",
}

MIT_FIRST = (
    "a2a-card-lint",
    "acp-feed-lint",
    "agent-storefront-lint",
    "mcp-registry-lint",
    "mcp-wire-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
)

OTHER_UNLISTED = (
    "agent-discoverability-audit",
    "contract-qualified-search",
    "deep-audit",
    "ein-llc-activation-continuation",
    "lockfile-defect-report",
    "morpho-risk",
    "neomorphic-lab-doctor",
    "opportunity-preflight",
    "payment-offer-preflight",
    "public-careers-board",
    "received-useful-work",
    "samedaydesk-machine-commerce",
    "samedaydesk-task-result",
    "settlement-proof",
)

LISTED = (
    "agent-surface-budget-audit",
    "company-enrich",
    "repo-security-scan",
    "schema-generate",
    "transaction-receipt",
    "wallet-enrich",
    "wallet-policy-safety",
    "web-extract",
)

DOCTOR = (
    "curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py "
    "-o x402-doctor.py && python3 x402-doctor.py --json <URL>"
)

EIN_OR_SDS = re.compile(r"EIN|ein\.llc|SameDayDesk|samedaydesk", re.IGNORECASE)


def read_text(path):
    return path.read_text(encoding="utf-8")


def git_output(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


class LaunchPackTests(unittest.TestCase):
    def test_pack_files_exist(self):
        for path in PACK_FILES:
            self.assertTrue(path.is_file(), path)

    def test_zero_em_en_dashes_and_abuse_address(self):
        banned_address = "ab" + "use@"
        banned_legal = "Neomorphic " + "LLC"
        for path in PACK_FILES:
            text = read_text(path)
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)
            self.assertNotIn(banned_address, text.lower(), path)
            self.assertNotIn(banned_legal, text, path)

    def test_ein_and_samedaydesk_lines_have_no_llc_legal_name(self):
        for path in PACK_FILES:
            for line in read_text(path).splitlines():
                if EIN_OR_SDS.search(line):
                    self.assertNotIn("Neomorphic " + "LLC", line, f"{path}: {line}")

    def test_contact_is_the_public_address(self):
        for path in PACK_FILES:
            if path.name == "test_launch_pack.py":
                continue
            text = read_text(path)
            self.assertIn("contact@neomorphic.io", text, path)
            emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", text))
            self.assertEqual(emails, {"contact@neomorphic.io"}, path)

    def test_verified_figures_match_source_documents(self):
        state = read_text(DOCS / "STATE-OF-AGENT-PROTOCOLS-2026-12.md")
        found = dict(re.findall(r"^verified_figure ([a-z0-9_]+): (.+)$", state, re.M))
        self.assertEqual(found, FIGURES)
        for key, value in FIGURES.items():
            self.assertIn(value, state)
        self.assertIn(DOCTOR, state)
        self.assertIn("76 (92.7%)", state)
        self.assertIn("p1 66->16", state)
        self.assertIn("p3 12->0", state)
        self.assertIn("p4 48->8", state)
        self.assertIn("p6 26->6", state)
        self.assertIn("https://api.neomorphic.io/api/lab/v1/conformance-index", state)
        self.assertIn("x402-bazaar-check", state)
        self.assertIn("0c310e8d859ba4e35f5c376c1c8a602bedd95b0e", state)
        self.assertIn("6a50a86bed7e06c4ef07ff98d68a2a075200b091", state)
        self.assertIn("52eedb8f8717c0ecf6b91557068e232990b586c2", state)

    def test_show_hn_and_x_drafts_are_unposted_and_grounded(self):
        text = read_text(DOCS / "SHOW-HN-AND-X-DRAFTS.md")
        self.assertIn("Not posted", text)
        self.assertEqual(len(re.findall(r"^### Paragraph [123]$", text, re.M)), 3)
        title = re.search(r"^## Show HN title\n\n(.+)\n", text, re.M).group(1)
        self.assertTrue(title.startswith("Show HN: "), title)
        for value in ("254", "140", "186", "87.5", "92.7", "93.7", "46.2", "66->16", "12->0", "48->8", "26->6"):
            self.assertIn(value, text)
        self.assertIn("HTTP 200", text)
        self.assertIn("HTTP 404", text)
        self.assertIn(DOCTOR, text)
        posts = re.findall(r"^### Post ([123])\n\n(.+)\n", text, re.M)
        self.assertEqual([number for number, _ in posts], ["1", "2", "3"])
        for number, body in posts:
            self.assertLessEqual(len(body), 280, f"post {number} is {len(body)} chars")
            self.assertNotIn("\u2014", body)
            self.assertNotIn("\u2013", body)

    def test_agents_snippet_is_15_lines(self):
        text = read_text(DOCS / "AGENTS-MD-SNIPPET.md")
        match = re.search(r"```text\n(.*)\n```", text, re.S)
        self.assertIsNotNone(match)
        lines = match.group(1).split("\n")
        self.assertEqual(len(lines), 15, lines)
        blob = "\n".join(lines)
        for needle in (
            "x402-doctor.py",
            "x402-bazaar-check",
            "mcp-wire-check",
            "a2a-card-lint",
            "contact@neomorphic.io",
            "House API",
            "PAYMENT-REQUIRED",
        ):
            self.assertIn(needle, blob)
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)

    def test_directory_pack_is_specified_not_submitted(self):
        glama = read_text(PACK / "GLAMA-AND-AWESOME-MCP.md")
        a2a = read_text(PACK / "A2A-DIRECTORY-AND-CLAWHUB.md")
        self.assertIn("submitted: false", glama)
        self.assertIn("Not opened", glama)
        self.assertIn("glama.ai/mcp/servers/GLAMA_OWNER/GLAMA_REPO/badges/score.svg", glama)
        self.assertIn("submitted: false", a2a)
        self.assertIn("### Discovery Card URL", a2a)
        self.assertIn("https://ein.llc/.well-known/agent-card.json", a2a)
        self.assertIn("https://samedaydesk.com/.well-known/agent-card.json", a2a)
        self.assertIn("clawhub skill publish", a2a)
        self.assertIn("--dry-run", a2a)
        self.assertNotIn("clh_", a2a)
        for text in (glama, a2a):
            self.assertNotRegex(text, r"(?i)\b(gh issue create|curl -[^\n]*-X POST|npx skills add[^\n]*--all)")

    def test_shell_dry_run_syntax_and_exact_21(self):
        script = PACK / "SKILLS-SH-SEED-DRYRUN.sh"
        mode = script.stat().st_mode
        self.assertTrue(mode & stat.S_IXUSR, "seed script is executable")
        syntax = subprocess.run(["bash", "-n", str(script)], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(syntax.returncode, 0, syntax.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            log_path = pathlib.Path(tmp) / "npx.log"
            fake = pathlib.Path(tmp) / "bin"
            fake.mkdir()
            npx = fake / "npx"
            npx.write_text(
                "#!/bin/sh\n"
                f"echo npx-was-called >> {log_path}\n"
                "exit 99\n",
                encoding="utf-8",
            )
            npx.chmod(0o755)
            env = os.environ.copy()
            env["PATH"] = str(fake) + os.pathsep + env.get("PATH", "")
            dry = subprocess.run(
                ["bash", str(script)],
                cwd=ROOT,
                text=True,
                capture_output=True,
                env=env,
            )
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertFalse(log_path.exists(), dry.stdout)
            self.assertIn("mode: dry-run", dry.stdout)
            self.assertIn("verification: repo-scoped-v1.4", dry.stdout)
            self.assertIn("QA seed = 1. It is excluded from demand.", dry.stdout)
            self.assertIn("This script never sends a payment demand.", dry.stdout)
            self.assertIn("mit_action 8 x402-bazaar-check seed=no reason=not_a_skill_directory_on_main", dry.stdout)
            seeds = re.findall(r"^seed (\d+) (\S+) group=(\S+) qa_seed=1$", dry.stdout, re.M)
            names = [name for _, name, _ in seeds]
            self.assertEqual(names, list(MIT_FIRST) + list(OTHER_UNLISTED))
            self.assertEqual([group for _, _, group in seeds[:7]], ["mit-action"] * 7)
            self.assertEqual([group for _, _, group in seeds[7:]], ["other"] * 14)
            self.assertEqual(len(re.findall(r"^would_run:", dry.stdout, re.M)), 21)
            self.assertNotIn("\nrun:", "\n" + dry.stdout)
            for listed in LISTED:
                self.assertNotRegex(dry.stdout, rf"--skill {listed}\b")
            self.assertNotIn("--all", dry.stdout)

            executed = subprocess.run(
                ["bash", str(script), "--execute-qa-seed"],
                cwd=ROOT,
                text=True,
                capture_output=True,
                env=env,
            )
            self.assertNotEqual(executed.returncode, 0)
            self.assertIn("mode: execute-qa-seed", executed.stdout)
            self.assertIn("npx-was-called", log_path.read_text(encoding="utf-8"))
            self.assertIn("QA seed = 1. It is excluded from demand.", executed.stdout)

    def test_changes_stay_inside_the_two_directories(self):
        base = subprocess.check_output(
            ["git", "merge-base", "origin/main", "HEAD"],
            cwd=ROOT,
            text=True,
        ).strip()
        names = []
        for args in (
            ["diff", "--name-only", base],
            ["diff", "--cached", "--name-only"],
            ["ls-files", "--others", "--exclude-standard"],
        ):
            names.extend(line for line in git_output(*args).splitlines() if line)
        self.assertTrue(names, "expected the launch pack files to be present")
        for name in names:
            self.assertTrue(
                name.startswith(ALLOWED_PREFIXES),
                name,
            )

    def test_origin_main_is_an_ancestor(self):
        probe = subprocess.run(
            ["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"],
            cwd=ROOT,
        )
        self.assertEqual(probe.returncode, 0)


if __name__ == "__main__":
    unittest.main()
