#!/usr/bin/env python3
"""Offline tests for the 10-line signal scorecard."""

from __future__ import annotations

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import diff_signals  # noqa: E402

BASELINE = HERE.parent / "cold-agent-funnel-v1" / "baseline-20261202.json"
FORBIDDEN = ("\u2014", "\u2013", "abuse" + "@")


def signal(views, clones, referrers, skills, units):
    return {
        "checker": "external-signal-collector",
        "github": {
            "traffic": {
                "views": views,
                "clones": clones,
                "referrers": referrers,
            }
        },
        "skills_sh": {"skills": skills},
        "commons": {"total_units": units},
    }


def funnel(scores):
    return {
        "personas": [
            {"id": persona_id, "friction_score": score}
            for persona_id, score in scores.items()
        ]
    }


class ScorecardTest(unittest.TestCase):
    def test_ten_lines_lock_organic_seed_and_persona_deltas(self):
        before = signal(
            {"count": 10, "uniques": 4},
            {"count": 2, "uniques": 2},
            [{"referrer": "github.com", "count": 3, "uniques": 2}],
            [
                {"skillId": "web-extract", "installs": 1},
                {"skillId": "company-enrich", "installs": 1},
                {"skillId": "opengraph-image", "installs": None},
            ],
            260,
        )
        after = signal(
            {"count": 14, "uniques": 5},
            {"count": 2, "uniques": 1},
            [
                {"referrer": "github.com", "count": 3, "uniques": 2},
                {"referrer": "google.com", "count": 2, "uniques": 1},
            ],
            [
                {"skillId": "web-extract", "installs": 4},
                {"skillId": "company-enrich", "installs": 1},
                {"skillId": "wallet-enrich", "installs": 2},
            ],
            261,
        )
        before_funnel = funnel({"p1": 66, "p2": 16, "p3": 12, "p4": 48, "p5": 6, "p6": 26})
        after_funnel = funnel({"p1": 40, "p2": 16, "p3": 12, "p4": 48, "p5": 6, "p6": 20})
        text = diff_signals.render_scorecard(before, after, before_funnel, after_funnel)
        self.assertEqual(
            text,
            "\n".join(
                [
                    "Views: count 10 -> 14 (+4), uniques 4 -> 5 (+1)",
                    "Clones: count 2 -> 2 (0), uniques 2 -> 1 (-1)",
                    "Referrers: rows 1 -> 2 (+1), count 3 -> 5 (+2), uniques 2 -> 3 (+1); changed: google.com 0->2 (+2)",
                    "skills.sh organic installs: 0 -> 4 (+4); QA seed 1 excluded; counts greater than 1: wallet-enrich 0->2 organic 0->1, web-extract 1->4 organic 0->3",
                    "Commons live units: 260 -> 261 (+1)",
                    "Friction p1 seller: 66 -> 40 (-26)",
                    "Friction p2 mcp: 16 -> 16 (0)",
                    "Friction p3 a2a: 12 -> 12 (0)",
                    "Friction p4 storefront: 48 -> 48 (0)",
                    "Friction p5 buyer: 6 -> 6 (0); Friction p6 founder: 26 -> 20 (-6)",
                ]
            )
            + "\n",
        )
        self.assertEqual(len(text.splitlines()), 10)
        self.assertNotIn("company-enrich", text.splitlines()[3])
        self.assertNotIn("opengraph-image", text)

    def test_seed_of_one_is_not_organic_demand(self):
        before = {"skills_sh": {"skills": [{"skillId": "web-extract", "installs": 1}]}}
        after = {"skills_sh": {"skills": [{"skillId": "web-extract", "installs": 1}]}}
        line = diff_signals.organic_line(before, after)
        self.assertEqual(
            line,
            "skills.sh organic installs: 0 -> 0 (0); QA seed 1 excluded; counts greater than 1: none",
        )
        self.assertEqual(diff_signals.organic(1), 0)
        self.assertEqual(diff_signals.organic(4), 3)

    def test_missing_traffic_stays_absent(self):
        document = {
            "checker": "external-signal-collector",
            "github": {"traffic": {"requested": False, "fetched": False}},
            "commons": {"total_units": 260},
            "skills_sh": {"skills": []},
        }
        text = diff_signals.render_scorecard(document, document, None, None)
        self.assertIn("Views: count absent -> absent (n/a), uniques absent -> absent (n/a)", text)
        self.assertIn("Clones: count absent -> absent (n/a), uniques absent -> absent (n/a)", text)
        self.assertIn("Referrers: rows absent -> absent (n/a), count absent -> absent (n/a), uniques absent -> absent (n/a)", text)
        self.assertNotIn("changed:", text.splitlines()[2])
        self.assertIn("Commons live units: 260 -> 260 (0)", text)
        self.assertIn("Friction p1 seller: absent -> absent (n/a)", text)
        self.assertEqual(len(text.splitlines()), 10)

    def test_real_funnel_baseline_self_diff_is_zero(self):
        document = json.loads(BASELINE.read_text(encoding="utf-8"))
        text = diff_signals.render_scorecard(None, None, document, document)
        self.assertIn("Friction p1 seller: 66 -> 66 (0)", text)
        self.assertIn("Friction p2 mcp: 16 -> 16 (0)", text)
        self.assertIn("Friction p3 a2a: 12 -> 12 (0)", text)
        self.assertIn("Friction p4 storefront: 48 -> 48 (0)", text)
        self.assertIn("Friction p5 buyer: 6 -> 6 (0); Friction p6 founder: 26 -> 26 (0)", text)
        self.assertEqual(len(text.splitlines()), 10)

    def test_cli_reads_two_snapshot_files(self):
        before = signal({"count": 1, "uniques": 1}, {"count": 0, "uniques": 0}, [], [{"skillId": "web-extract", "installs": 1}], 1)
        after = signal({"count": 3, "uniques": 2}, {"count": 0, "uniques": 0}, [], [{"skillId": "web-extract", "installs": 5}], 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            left = root / "EXTERNAL-SIGNAL-SNAPSHOT.json"
            right = root / "EXTERNAL-SIGNAL-SNAPSHOT-after.json"
            left.write_text(json.dumps(before), encoding="utf-8")
            right.write_text(json.dumps(after), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code = diff_signals.main([str(left), str(right)])
        self.assertEqual(code, 0)

    def test_cli_rejects_a_mixed_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            signal_path = root / "signal.json"
            funnel_path = root / "baseline-1.json"
            signal_path.write_text(json.dumps({"commons": {"total_units": 1}}), encoding="utf-8")
            funnel_path.write_text(json.dumps({"personas": [{"id": "p1", "friction_score": 1}]}), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                code = diff_signals.main([str(signal_path), str(funnel_path)])
        self.assertEqual(code, 2)

    def test_removed_referrer_delta(self):
        before = {"referrers": [{"referrer": "news.example", "count": 4, "uniques": 2}]}
        after = {"referrers": []}
        line = diff_signals.referrer_line(before, after)
        self.assertEqual(
            line,
            "Referrers: rows 1 -> 0 (-1), count 4 -> 0 (-4), uniques 2 -> 0 (-2); changed: news.example 4->0 (-4)",
        )


class PublicCopyTest(unittest.TestCase):
    def test_kit_files_are_ascii_and_use_one_contact(self):
        files = [path for path in HERE.rglob("*") if path.is_file() and "__pycache__" not in path.parts]
        self.assertGreaterEqual(len(files), 8)
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.isascii(), path.name)
            for token in FORBIDDEN:
                self.assertNotIn(token, text, path.name)
            emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text))
            self.assertLessEqual(emails, {"contact@neomorphic.io"}, path.name)

    def test_manifests_do_not_use_the_dead_doctor_host_path(self):
        dead = "https://neomorphic.io/api/lab/v1/doctor"
        for path in (HERE / "pilot-manifests").glob("*.json"):
            self.assertNotIn(dead, path.read_text(encoding="utf-8"), path.name)


class CliProcessTest(unittest.TestCase):
    def test_module_help_exits_zero(self):
        completed = subprocess.run(
            [sys.executable, str(HERE / "diff_signals.py"), "--help"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("contact@neomorphic.io", completed.stdout)


if __name__ == "__main__":
    unittest.main()
