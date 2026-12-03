#!/usr/bin/env python3
"""Marketplace branding lock for the ten public composite actions."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = ROOT / "actions"
EXPECTED = {
    "a2a-card-lint",
    "acp-feed-lint",
    "agent-storefront-lint",
    "mcp-registry-lint",
    "mcp-wire-check",
    "mpp-and-ucp-check",
    "webmcp-lint",
    "x402-bazaar-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
}
REPORT_TO_COMMONS = {
    "a2a-card-lint",
    "mcp-wire-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
}
COLORS = {"white", "yellow", "blue", "green", "orange", "red", "purple", "gray-dark"}
ICONS = {
    "activity", "alert-circle", "archive", "award", "bell", "book", "bookmark", "box",
    "briefcase", "calendar", "check", "check-circle", "clipboard", "clock", "cloud", "code",
    "compass", "cpu", "database", "download", "eye", "file", "file-text", "filter", "flag",
    "folder", "git-branch", "git-commit", "git-merge", "git-pull-request", "globe", "hash",
    "heart", "home", "info", "layers", "link", "list", "lock", "mail", "map", "package",
    "search", "server", "settings", "shield", "star", "tag", "terminal", "tool", "upload",
    "user", "users", "watch", "zap",
}


def branding(text):
    icon = color = None
    in_block = False
    for line in text.splitlines():
        if line.startswith("branding:"):
            in_block = True
            continue
        if in_block:
            if not line.startswith("  "):
                break
            if line.startswith("  icon:"):
                icon = line.split(":", 1)[1].strip().strip("'\"")
            if line.startswith("  color:"):
                color = line.split(":", 1)[1].strip().strip("'\"")
    return icon, color


class ActionBrandingTest(unittest.TestCase):
    def test_every_action_has_marketplace_branding(self):
        files = sorted(ACTIONS.glob("*/action.yml"))
        names = [path.parent.name for path in files]
        self.assertEqual(names, sorted(EXPECTED))
        for path in files:
            text = path.read_text(encoding="utf-8")
            icon, color = branding(text)
            self.assertIn(icon, ICONS, path.name)
            self.assertIn(color, COLORS, path.name)
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn("\u2013", text, path.name)
            if path.parent.name in REPORT_TO_COMMONS:
                self.assertIn("report_to_commons:", text)
                self.assertIn('default: "false"', text)
                self.assertIn("INPUT_REPORT_TO_COMMONS:", text)


if __name__ == "__main__":
    unittest.main()
