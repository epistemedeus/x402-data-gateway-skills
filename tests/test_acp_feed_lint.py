#!/usr/bin/env python3
"""Local checks for the unpaid product feed linter.

Prices in these fixtures are format samples, not offers.
"""

from __future__ import annotations

import importlib.util
import io
import json
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "actions" / "acp-feed-lint"
SKILL = ROOT / "skills" / "acp-feed-lint" / "SKILL.md"


def load_checker():
    spec = importlib.util.spec_from_file_location("acp_feed_lint", ACTION / "acp_feed_lint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LINT = load_checker()


def sample(**overrides):
    row = {
        "item_id": "MUG-1",
        "title": "Blue mug",
        "description": "A glazed mug.",
        "url": "https://example.com/mug",
        "brand": "Example",
        "seller_name": "Example Home",
        "image_url": "https://example.com/mug.jpg",
        "availability": "in_stock",
        "price": "1.00 USD",
        "target_countries": ["US"],
        "store_country": "US",
    }
    row.update(overrides)
    return row


def check(rows, fmt="json"):
    if fmt == "json":
        text = json.dumps(rows)
    elif fmt == "jsonl":
        text = "\n".join(json.dumps(row) for row in rows) + "\n"
    else:
        text = rows
    return LINT.check_text(text, fmt, "fixture", "local")


def run_cli(args):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = LINT.main(args)
    return code, stdout.getvalue(), stderr.getvalue()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.server.calls.append(self.path.split("?", 1)[0])
        body = self.server.body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/jsonl")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.server.posts.append(self.path)
        self.send_response(500)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, fmt, *args):
        return


class FeedLintTest(unittest.TestCase):
    def test_minimal_jsonl_passes_without_escalation_links(self):
        report = check([sample()], "jsonl")
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["rows"], 1)
        self.assertEqual(report["errorCount"], 0)
        self.assertFalse(report["paid"])
        blob = json.dumps(report)
        self.assertNotIn("https://neomorphic.io/lab/", blob)
        self.assertNotIn("https://samedaydesk.com/start.md", blob)
        self.assertNotIn("https://neomorphic.io/commons/units.json", blob)

    def test_missing_required_field_links_the_failure(self):
        row = sample()
        del row["seller_name"]
        report = check([row])
        self.assertFalse(report["ok"])
        finding = next(item for item in report["findings"] if item["field"] == "seller_name")
        self.assertEqual(finding["code"], "missing_field")
        self.assertIn("https://neomorphic.io/lab/", finding["remediation"])
        self.assertIn("https://samedaydesk.com/start.md", finding["remediation"])
        self.assertIn("https://developers.openai.com/commerce/specs/file-upload/products", finding["remediation"])

    def test_https_availability_and_countries(self):
        http_row = sample(url="http://example.com/mug")
        report = check([http_row])
        self.assertTrue(any(item["code"] == "url_not_https" and item["field"] == "url" for item in report["findings"]))
        bad_country = sample(target_countries=["us"], store_country="USA")
        report = check([bad_country])
        codes = {item["code"] for item in report["findings"]}
        self.assertIn("target_countries", codes)
        self.assertIn("store_country", codes)
        empty = sample(target_countries=[])
        report = check([empty])
        self.assertTrue(any(item["code"] == "target_countries" for item in report["findings"]))
        bad_stock = sample(availability="available")
        report = check([bad_stock])
        self.assertTrue(any(item["code"] == "availability" for item in report["findings"]))

    def test_price_formats(self):
        self.assertTrue(check([sample(price="1.00 USD")])["ok"])
        self.assertTrue(check([sample(price="500 JPY")])["ok"])
        self.assertTrue(check([sample(price="1.234 KWD")])["ok"])
        self.assertTrue(check([sample(price="1.2 KWD")])["ok"])
        for price in ("1 USD", "1.0 USD", "1.000 USD", "0.00 USD", "01.00 USD", "1,000.00 USD", "500.00 JPY", "1.00 usd", "1.00 ZZZ"):
            report = check([sample(price=price)])
            self.assertFalse(report["ok"], price)
            self.assertTrue(any(item["code"] == "price_format" for item in report["findings"]), price)

    def test_boolean_hygiene(self):
        self.assertTrue(check([sample(enable_search=True, enable_checkout=False)])["ok"])
        self.assertTrue(check([sample()])["ok"])
        report = check([sample(enable_search="TRUE")])
        self.assertTrue(any(item["code"] == "boolean_hygiene" for item in report["findings"]))
        report = check([sample(enable_search=1)])
        self.assertTrue(any(item["code"] == "boolean_hygiene" for item in report["findings"]))
        report = check([sample(enable_search=False, enable_checkout=True)])
        self.assertTrue(any(item["code"] == "checkout_without_search" for item in report["findings"]))
        report = check([sample(enable_search=True, is_eligible_search=True)])
        self.assertTrue(any(item["code"] == "duplicate_boolean_name" for item in report["findings"]))
        report = check([sample(enable_search="false", enable_checkout="false")], "json")
        self.assertTrue(report["ok"], report["findings"])

    def test_alias_warns_and_duplicate_id_fails(self):
        row = sample()
        del row["item_id"]
        row["id"] = "MUG-1"
        report = check([row])
        self.assertTrue(report["ok"], report["findings"])
        self.assertTrue(any(item["code"] == "alias_field" for item in report["findings"]))
        self.assertIsNone(report["findings"][0]["remediation"])
        report = check([sample(), sample()])
        self.assertTrue(any(item["code"] == "duplicate_item_id" for item in report["findings"]))
        report = check([sample(item_id="A", id="B")])
        self.assertTrue(any(item["code"] == "duplicate_field_name" for item in report["findings"]))

    def test_csv_and_tsv_files(self):
        header = "item_id,title,description,url,brand,seller_name,image_url,availability,price,target_countries,store_country,enable_search"
        row = 'MUG-1,Blue mug,A glazed mug.,https://example.com/mug,Example,Example Home,https://example.com/mug.jpg,in_stock,1.00 USD,"[""US""]",US,true'
        report = check(header + "\n" + row + "\n", "csv")
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["rows"], 1)
        tsv = header.replace(",", "\t") + "\n" + row.replace(",", "\t").replace('"[""US""]"', '["US"]') + "\n"
        # The JSON array contains commas, so build the TSV explicitly.
        fields = [
            "MUG-1", "Blue mug", "A glazed mug.", "https://example.com/mug", "Example", "Example Home",
            "https://example.com/mug.jpg", "in_stock", "1.00 USD", '["US"]', "US", "true",
        ]
        tsv = header.replace(",", "\t") + "\n" + "\t".join(fields) + "\n"
        report = check(tsv, "tsv")
        self.assertTrue(report["ok"], report["findings"])

    def test_cli_file_url_and_annotations(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.jsonl"
            path.write_text(json.dumps(sample(url="http://example.com/mug")) + "\n", encoding="utf-8")
            code, stdout, stderr = run_cli(["--file", str(path), "--json", "--annotations"])
            report = json.loads(stdout)
            self.assertEqual(code, 1)
            self.assertIn("::error", stderr)
            self.assertIn("file=", stderr)
            self.assertIn("https://neomorphic.io/lab/", stdout)
            self.assertEqual(report["method"], "local")

            good = Path(directory) / "good.json"
            good.write_text(json.dumps([sample()]), encoding="utf-8")
            code, stdout, _stderr = run_cli(["--file", str(good), "--json"])
            self.assertEqual(code, 0, stdout)
            self.assertNotIn("https://neomorphic.io/lab/", stdout)

            body = json.dumps(sample()) + "\n"
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            httpd.body = body
            httpd.calls = []
            httpd.posts = []
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(httpd.shutdown)
            self.addCleanup(httpd.server_close)
            url = f"http://127.0.0.1:{httpd.server_address[1]}/feed.jsonl"
            code, stdout, _stderr = run_cli(["--url", url, "--json", "--format", "jsonl"])
            report = json.loads(stdout)
            self.assertEqual(code, 0, stdout)
            self.assertEqual(report["method"], "GET")
            self.assertEqual(httpd.posts, [])
            self.assertEqual(httpd.calls, ["/feed.jsonl"])

        code, _stdout, stderr = run_cli([])
        self.assertEqual(code, 2)
        self.assertIn("contact@neomorphic.io", stderr)

    def test_malformed_row_url_is_a_finding_and_ids_stay_private(self):
        item = sample(url="https://[invalid", item_id="fixture-private-id")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            path.write_text(json.dumps([item, item]), encoding="utf-8")
            args = ["--file", str(path), "--json"]
            code, stdout, stderr = run_cli(args)
            self.assertEqual(code, 1)
            self.assertIn("url_not_https", stdout)
            self.assertIn("duplicate_item_id", stdout)
            self.assertNotIn("fixture-private-id", stdout + stderr)
            path.write_text(json.dumps(sample()), encoding="utf-8")
            code, stdout, _stderr = run_cli(args)
            self.assertEqual(code, 0, stdout)

    def test_cli_local_feed_reads_only_the_configured_limit(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            path.write_bytes(b" " * 64)
            with patch.object(Path, "read_bytes", side_effect=AssertionError("unbounded read")), \
                    patch.object(LINT, "MAX_BODY", 32):
                code, stdout, stderr = run_cli(["--file", str(path), "--json"])
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            self.assertIn("read limit", stderr)

    def test_public_files_avoid_forbidden_marks(self):
        files = [
            path
            for path in ACTION.rglob("*")
            if path.is_file() and path.suffix != ".pyc" and "__pycache__" not in path.parts
        ]
        files.append(SKILL)
        self.assertGreater(len(files), 3)
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, str(path))
            self.assertNotIn("\u2013", text, str(path))
            self.assertNotIn("abuse@", text, str(path))
            self.assertNotIn("seller-integrity-audit", text, str(path))
            self.assertNotIn("Neomorphic" + " LLC", text, str(path))
        action = (ACTION / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", action)
        self.assertIn("acp_feed_lint.py", action)
        skill = SKILL.read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\n"))
        self.assertIn("\nname: acp-feed-lint\n", skill)
        self.assertIn("\ndescription: ", skill)
        self.assertNotIn("internal: true", skill)
        self.assertIn("https://neomorphic.io/commons/units.json", skill)
        self.assertIn("actions/acp-feed-lint/acp_feed_lint.py", skill)
        self.assertIn("MIT License", (ACTION / "LICENSE").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
