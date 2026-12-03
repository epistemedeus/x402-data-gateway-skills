#!/usr/bin/env python3
"""Checks for the four generic SOFA TILs.

The notes stay unpublished (posted: false), ASCII, and free of typographic
dashes, mailbox addresses at abuse, secrets, private paths, and project identifiers.
sofa-tils.json must validate against sofa-tils.schema.json.
"""

import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT / "sofa-tils.schema.json"
DATA_PATH = ROOT / "sofa-tils.json"
EM = "\u2014"
EN = "\u2013"
ABUSE = "abuse" + "@"

EXPECTED_IDS = (
    "fetch-402-payment-required",
    "mcp-get-405-allow-post",
    "chrome-152-navigator-modelcontext",
    "mpp-401-receipt-required",
)

REQUIRED_PHRASES = {
    "fetch-402-payment-required": (
        "Access-Control-Expose-Headers",
        "PAYMENT-REQUIRED",
        "credentials",
        "include",
        "fetch(",
        "curl --http1.1",
        "example-challenge",
        "Chrome 157.0.8103.50",
        "HTTP/1.1",
    ),
    "mcp-get-405-allow-post": (
        "405",
        "Allow: POST",
        "2025-03-26",
        "initialize",
        "tools/call",
        "text/event-stream",
        "application/json",
        "HTTP/1.1",
    ),
    "chrome-152-navigator-modelcontext": (
        "document.modelContext.registerTool",
        "navigator.modelContext",
        "AbortController",
        "readOnlyHint",
        "consequentialHint",
        "8806158",
        "window.toolManager",
        "152.0.7943.0",
        "WebMCPv2",
        "HTTP/1.1",
    ),
    "mpp-401-receipt-required": (
        "WWW-Authenticate",
        "receipt_required",
        "PAYMENT-REQUIRED",
        "401",
        "402",
        "Payment",
        "not a broken x402 response",
        "HTTP/1.1",
    ),
}

FORBIDDEN = (
    "epistemedeus",
    "neomorphic",
    "samedaydesk",
    "ein.llc",
    "ein llc",
    ABUSE,
    "/agent/",
    "/home/",
    "/users/",
    "/opt/",
    "/tmp/",
    "conformance-index",
    "experiments/",
    "research/",
    "actions/",
    "skills/",
    "ghp_",
    "github_pat_",
    "akia",
    "begin private",
    "begin rsa",
    "sk_live",
    "sk_test",
    "x-pilot-qa",
    "customer revenue",
    "sign up",
    "buy now",
    "limited time",
    "revolutionary",
    "game-changing",
    "best-in-class",
)

SECRET_RES = (
    re.compile(r"(?i)api[_-]?key\s*[:=]"),
    re.compile(r"(?i)bearer\s+[a-z0-9._\-]{8,}"),
    re.compile(r"(?i)password\s*[:=]"),
    re.compile(r"ghp_[A-Za-z0-9]"),
    re.compile(r"github_pat_[A-Za-z0-9_]"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"sk_(live|test)_[A-Za-z0-9]"),
)

URL_RE = re.compile(r"https?://[^\s)>'\"]+")
ALLOWED_HOSTS = {"127.0.0.1", "api.example", "example", "example.com"}

SCHEMA_KEYWORDS = {
    "$id",
    "$defs",
    "$ref",
    "type",
    "additionalProperties",
    "required",
    "properties",
    "const",
    "minItems",
    "maxItems",
    "minLength",
    "maxLength",
    "pattern",
    "items",
    "uniqueItems",
}


def validate(instance, schema, root=None, path="$"):
    if root is None:
        root = schema
    errors = []
    unknown = set(schema) - SCHEMA_KEYWORDS
    if unknown:
        errors.append(f"{path}: unknown schema keywords {sorted(unknown)}")
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            return [f"{path}: unsupported ref {ref}"]
        target = root
        for part in ref[2:].split("/"):
            target = target[part]
        return errors + validate(instance, target, root, path)
    expected = schema.get("type")
    if expected == "object":
        if not isinstance(instance, dict):
            return [f"{path}: expected object"]
        allowed = set(schema.get("properties", {}))
        if schema.get("additionalProperties") is False:
            extra = set(instance) - allowed
            for key in sorted(extra):
                errors.append(f"{path}: unexpected property {key}")
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing {key}")
        for key, sub in schema.get("properties", {}).items():
            if key in instance:
                errors.extend(validate(instance[key], sub, root, f"{path}.{key}"))
        return errors
    if expected == "array":
        if not isinstance(instance, list):
            return [f"{path}: expected array"]
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: minItems {schema['minItems']}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: maxItems {schema['maxItems']}")
        if schema.get("uniqueItems") and len(instance) != len(set(json.dumps(item, sort_keys=True) for item in instance)):
            errors.append(f"{path}: uniqueItems failed")
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(instance):
                errors.extend(validate(item, item_schema, root, f"{path}[{index}]"))
        return errors
    if expected == "string":
        if not isinstance(instance, str):
            return [f"{path}: expected string"]
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: minLength")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: maxLength")
        if "pattern" in schema and re.fullmatch(schema["pattern"], instance) is None:
            errors.append(f"{path}: pattern {schema['pattern']!r} rejected {instance!r}")
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: const expected {schema['const']!r} got {instance!r}")
    return errors


def assert_ascii_and_dashes(testcase, label, raw):
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as exc:
        testcase.fail(f"{label} is not ASCII: {exc}")
    testcase.assertNotIn(EM, text, label)
    testcase.assertNotIn(EN, text, label)
    return text


class SofaTilsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="ascii"))
        cls.data = json.loads(DATA_PATH.read_text(encoding="ascii"))

    def test_schema(self):
        errors = validate(self.data, self.schema)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_bundle_is_unpublished_and_complete(self):
        self.assertIs(self.data["posted"], False)
        self.assertEqual(self.data["schema_version"], "sofa-tils-1")
        tils = self.data["tils"]
        self.assertEqual([item["id"] for item in tils], list(EXPECTED_IDS))
        files = [item["file"] for item in tils]
        self.assertEqual(len(files), len(set(files)))
        on_disk = sorted(path.name for path in ROOT.glob("*.md"))
        self.assertEqual(on_disk, sorted(files))

    def test_each_til_is_generic_unpublished_and_matches_json(self):
        for item in self.data["tils"]:
            path = ROOT / item["file"]
            raw = path.read_bytes()
            text = assert_ascii_and_dashes(self, path.name, raw)
            self.assertTrue(text.startswith(f"# {item['title']}\n"), path.name)
            self.assertIn("\nposted: false\n", text, path.name)
            self.assertNotIn("posted: true", text, path.name)
            self.assertIs(item["posted"], False)
            self.assertEqual(item["content_type"], "til")
            self.assertEqual(item["verified_on"], "HTTP/1.1")
            self.assert_strictly_generic(path.name, text)
            for phrase in REQUIRED_PHRASES[item["id"]]:
                self.assertIn(phrase, text, f"{path.name} missing {phrase}")

    def test_json_and_schema_are_ascii_and_unpublished(self):
        for path in (DATA_PATH, SCHEMA_PATH):
            text = assert_ascii_and_dashes(self, path.name, path.read_bytes())
            self.assertNotIn(ABUSE, text, path.name)
            self.assertNotIn("posted: true", text, path.name)
            self.assertNotIn('"posted": true', text, path.name)
        posted_values = re.findall(r'"posted":\s*(true|false)', DATA_PATH.read_text(encoding="ascii"))
        self.assertEqual(posted_values, ["false"] * 5)

    def assert_strictly_generic(self, label, text):
        folded = text.casefold()
        for token in FORBIDDEN:
            self.assertNotIn(token.casefold(), folded, f"{label} contains {token}")
        for pattern in SECRET_RES:
            self.assertIsNone(pattern.search(text), f"{label} matched {pattern.pattern}")
        for match in URL_RE.finditer(text):
            host = urlparse(match.group(0)).hostname
            self.assertIn(host, ALLOWED_HOSTS, f"{label} url host {host}")
        self.assertNotIn("file://", folded, label)
        self.assertNotIn("javascript:", folded, label)
        self.assertNotIn("data:", folded, label)


if __name__ == "__main__":
    unittest.main()
