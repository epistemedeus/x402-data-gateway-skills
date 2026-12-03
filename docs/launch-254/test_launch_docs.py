#!/usr/bin/env python3
"""Static checks for the launch drafts in this directory."""

import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
EM = "\u2014"
EN = "\u2013"
STALE_STATUS = "40" + "4"
STALE_BYTES = "24" + "518"
STALE_BYTES_COMMA = "24," + "518"
ABUSE = "abuse" + "@"
LLC = "Neomorphic " + "LLC"

FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
REF_USE_RE = re.compile(r"(?<!!)\[([^\]]+)\]\[([^\]]*)\]")
REF_DEF_RE = re.compile(r"(?m)^\[([^\]]+)\]:[ \t]+(\S+)")
AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+)>")
EMPTY_LINK_RE = re.compile(r"\]\(\s*\)")


def markdown_files():
    files = sorted(ROOT.glob("*.md"))
    if len(files) < 4:
        raise AssertionError(f"expected at least 4 markdown files, found {len(files)}")
    return files


def visible_markdown(text):
    return FENCE_RE.sub("", text)


def destination_target(dest):
    dest = dest.strip()
    if dest.startswith("<") and ">" in dest:
        dest = dest[1:dest.index(">")]
    return dest.split()[0] if dest else dest


class LaunchDocsTest(unittest.TestCase):
    def test_forbidden_strings(self):
        needles = (EM, EN, STALE_STATUS, STALE_BYTES, STALE_BYTES_COMMA, ABUSE, LLC)
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            for needle in needles:
                self.assertNotIn(needle, text, path.name)

    def test_posted_false_markers(self):
        for path in markdown_files():
            self.assertIn("posted=false", path.read_text(encoding="utf-8"), path.name)
        channel = (ROOT / "WEBMCP-FIRST-MOVER-AND-CHANNELS.md").read_text(encoding="utf-8")
        for marker in (
            "show_hn_posted=false",
            "x_thread_posted=false",
            "devto_posted=false",
            "communities_posted=false",
        ):
            self.assertIn(marker, channel)

    def test_count_classes_and_gate(self):
        channel = (ROOT / "WEBMCP-FIRST-MOVER-AND-CHANNELS.md").read_text(encoding="utf-8")
        for needle in (
            "live_production",
            "file_on_main",
            "conformance-index/badge.svg?host=",
            "badge.svg?target=",
            "status=pass",
            "count == 254",
            "87.5",
            "92.7",
            "0/30",
            "webmcp-lint",
            "305",
            "4636",
            "6500",
            "disk-daily-rollup",
            "2025-03-26",
            "streamable-http",
        ):
            self.assertIn(needle, channel, needle)
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            self.assertIn("live_production", text, path.name)
            self.assertIn("file_on_main", text, path.name)

    def test_markdown_links(self):
        for path in markdown_files():
            text = visible_markdown(path.read_text(encoding="utf-8"))
            self.assertIsNone(EMPTY_LINK_RE.search(text), path.name)
            definitions = {}
            for match in REF_DEF_RE.finditer(text):
                definitions[match.group(1).casefold()] = match.group(2)
            for match in REF_USE_RE.finditer(text):
                label, ident = match.group(1), match.group(2)
                key = (ident or label).casefold()
                self.assertIn(key, definitions, f"{path.name} missing [{key}]")
                self.check_destination(path, definitions[key])
            for match in INLINE_LINK_RE.finditer(text):
                self.check_destination(path, match.group(1))
            for match in AUTOLINK_RE.finditer(text):
                self.check_destination(path, match.group(1))

    def check_destination(self, path, raw_dest):
        dest = destination_target(raw_dest)
        self.assertTrue(dest, path.name)
        self.assertNotIn(" ", dest, f"{path.name} {raw_dest}")
        self.assertNotIn(EM, dest, path.name)
        self.assertNotIn(EN, dest, path.name)
        if dest.startswith("#"):
            return
        lowered = dest.lower()
        self.assertFalse(lowered.startswith("javascript:"), dest)
        self.assertFalse(lowered.startswith("data:"), dest)
        if lowered.startswith("mailto:"):
            self.assertEqual(dest, "mailto:contact@neomorphic.io", dest)
            return
        if dest.startswith(("http://", "https://")):
            parsed = urlparse(dest)
            self.assertIn(parsed.scheme, ("http", "https"), dest)
            self.assertTrue(parsed.netloc, dest)
            self.assertNotIn(ABUSE, dest, dest)
            return
        relative = dest.split("#", 1)[0].split("?", 1)[0]
        self.assertTrue(relative, dest)
        target = (path.parent / relative).resolve()
        self.assertTrue(target.is_file(), f"{path.name} links to missing {dest}")


if __name__ == "__main__":
    unittest.main()
