#!/usr/bin/env python3
"""Live and copy checks for the post-deploy operator kit.

Catalog, index, skill, registry, and marketplace reads are unpaid GETs.
Each request sends X-Pilot-QA: 1. These probes stay inside the agent traffic
record and inside the customer revenue record. This file states no revenue total.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UA = "x402-commons-batch19-readonly/1.0 (unpaid GET; contact@neomorphic.io)"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
FORBIDDEN = (
    "outside agent traffic",
    "not recorded as customer revenue",
    "excluded from demand",
    "abuse@",
    "Neomorphic LLC",
    "254/305",
    "Open PR #74",
)
BRANDS = (
    "https://agi.apify.com/protocols/x402/prepaid-tokens",
    "https://api.bitrefill.com/x402/gift-cards/search",
    "https://api.bitrefill.com/x402/invoice/pay",
    "https://search.agent.s.brave.app/res/v1/llm/context?q=rust",
    "https://search.agent.s.brave.app/res/v1/web/search?q=rust",
    "https://pro-api.coingecko.com/api/v3/x402/onchain/search/pools",
    "https://agent.massive.com/v2/reference/news",
    "https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers",
)
PASS_URL = (
    "https://agents.samedaydesk.com/commerce/seller-integrity-audit"
    "?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com"
    "&requireBazaar=true&requiredPaths=decision%2Coffers"
    "&route=%2Fcommerce%2Fpayment-offer-preflight"
)
SKILLS = (
    "a2a-card-lint",
    "acp-feed-lint",
    "agent-storefront-lint",
    "mcp-registry-lint",
    "mcp-wire-check",
    "webmcp-lint",
    "x402-bazaar-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
)
ACTIONS = (
    "a2a-card-lint",
    "mcp-wire-check",
    "x402-cors-and-tags-check",
    "x402-wire-watch",
    "agent-storefront-lint",
    "acp-feed-lint",
    "mcp-registry-lint",
    "x402-bazaar-check",
    "webmcp-lint",
)
MARKET = {
    "https://github.com/marketplace/actions/x402-cors-and-tags-check": "v0.2.0",
    "https://github.com/marketplace/actions/webmcp-lint": "v0.2.0",
    "https://github.com/marketplace/actions/a2a-card-lint": "v0.1.0",
    "https://github.com/marketplace/actions/mcp-wire-check": "v0.1.0",
}
REGISTRY = {
    "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.epistemedeus/neomorphic-commons&version=latest": "1.0.0",
    "https://registry.modelcontextprotocol.io/v0.1/servers?search=com.samedaydesk/task-evidence&version=latest": "1.2.0",
    "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.epistemedeus/ein-llc&version=latest": "2026.11.24",
}


def markdown_files():
    files = sorted(ROOT.glob("*.md"))
    if len(files) != 2:
        raise AssertionError("expected 2 markdown files, found %s" % len(files))
    return files


def curl(url):
    command = [
        "curl", "--http1.1", "--max-redirs", "0", "--silent", "--show-error",
        "--max-time", "30", "-A", UA, "-H", "X-Pilot-QA: 1",
        "-H", "Accept-Encoding: identity", "-H", "Origin: https://example.com",
        "-D", "-", "-o", "-", url,
    ]
    last = ""
    for _ in range(2):
        proc = subprocess.run(command, capture_output=True)
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
        last = proc.stderr.decode()[:240]
    raise AssertionError("%s failed: %s" % (url, last))


def split_response(raw):
    marker = b"\r\n\r\n"
    if marker not in raw:
        raise AssertionError("response has no header terminator")
    header, body = raw.split(marker, 1)
    status = header.split(b"\r\n", 1)[0].decode("latin-1", "replace")
    headers = {}
    for line in header.split(b"\r\n")[1:]:
        if b":" not in line:
            continue
        name, value = line.split(b":", 1)
        if value.startswith(b" "):
            value = value[1:]
        headers[name.decode("latin-1", "replace").lower()] = value.decode("latin-1", "replace")
    return status, headers, body


def expose_names(headers):
    value = headers.get("access-control-expose-headers") or ""
    return {part.strip().strip('"').lower() for part in value.split(",") if part.strip()}


def has_payment_header(headers):
    return any(name.lower() == "payment-required" for name in headers)


class LaunchLive386Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brief = (ROOT / "OPERATOR-LAUNCH-BRIEF.md").read_text(encoding="utf-8")
        cls.posts = (ROOT / "SHOW-HN-AND-X-POSTS-LIVE-386.md").read_text(encoding="utf-8")
        match = re.search(r"```json\n(\{.*?\n\})\n```", cls.brief, re.DOTALL)
        if not match:
            raise AssertionError("missing live_measurements json")
        cls.measured = json.loads(match.group(1))

    def test_copy_rules(self):
        self.assertEqual(self.measured["label"], "live_measurements")
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            self.assertIn("posted: false", text)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)
            for phrase in FORBIDDEN:
                self.assertNotIn(phrase, text, path.name)
            emails = set(EMAIL.findall(text))
            self.assertEqual(emails, {"contact@neomorphic.io"}, path.name)
            self.assertIn("inside the agent traffic record", text)
            self.assertIn("inside the customer revenue record", text)
            self.assertIn("no revenue total", text)
        self.assertIn("2026-12-03-v4", self.posts)
        self.assertIn("42 of 60", self.posts)
        self.assertIn("114 of 139", self.posts)
        self.assertIn("330", self.posts)
        self.assertIn("v0.2.0", self.posts)
        self.assertIn("isPrerelease false", self.posts)
        self.assertIn("1.2.0", self.posts)
        self.assertIn("x_thread_posted: false", self.posts)
        self.assertIn("show_hn_posted: false", self.posts)
        self.assertNotIn("lab_status", self.posts)
        for name in ACTIONS:
            self.assertIn(name, self.brief)

    def test_live_index_and_catalog_match_the_brief(self):
        index_raw = curl("https://api.neomorphic.io/api/lab/v1/conformance-index")
        status, _headers, body = split_response(index_raw)
        self.assertTrue(status.startswith("HTTP/1.1 200"), status)
        self.assertEqual(len(body), self.measured["index_bytes"])
        self.assertEqual(hashlib.sha256(body).hexdigest(), self.measured["index_sha256"])
        payload = json.loads(body)
        self.assertEqual(payload["artifact"], self.measured["index_artifact"])
        self.assertEqual(payload["totals"]["measured"], self.measured["index_measured"])
        self.assertEqual(payload["totals"]["pass"], self.measured["index_pass"])
        self.assertEqual(payload["totals"]["warn"], self.measured["index_warn"])
        self.assertEqual(payload["totals"]["fail"], self.measured["index_fail"])
        self.assertEqual(payload["byProtocol"]["x402"]["fail"], self.measured["x402_fail"])
        self.assertEqual(payload["byProtocol"]["x402"]["measured"], self.measured["x402_measured"])
        self.assertEqual(payload["bazaarHeaderReady"]["http402"], self.measured["bazaar_http402"])
        self.assertEqual(payload["bazaarHeaderReady"]["ready"], self.measured["bazaar_ready"])
        self.assertEqual(payload["bazaarHeaderReady"]["percent"], self.measured["bazaar_percent"])
        self.assertEqual(payload["mcpInitialize"]["accepted"], self.measured["mcp_initialize_accepted"])
        self.assertEqual(payload["mcpInitialize"]["protocolVersion"], self.measured["mcp_protocol_version"])
        self.assertEqual(payload["mcpInitialize"]["toolsCallSent"], 0)
        self.assertIs(payload["mcpInitialize"]["paid"], False)
        self.assertEqual(payload["webmcpDetected"]["fetched"], self.measured["webmcp_fetched"])
        self.assertEqual(payload["webmcpDetected"]["liveHttp200"], self.measured["webmcp_live_http_200"])
        self.assertEqual(payload["webmcpDetected"]["absent"], self.measured["webmcp_absent"])
        self.assertEqual(payload["contact"], "contact@neomorphic.io")

        catalog_raw = curl("https://neomorphic.io/commons/units.json")
        status, _headers, body = split_response(catalog_raw)
        self.assertTrue(status.startswith("HTTP/1.1 200"), status)
        self.assertEqual(len(body), self.measured["catalog_bytes"])
        self.assertEqual(hashlib.sha256(body).hexdigest(), self.measured["catalog_sha256"])
        catalog = json.loads(body)
        self.assertEqual(len(catalog["data"]), self.measured["catalog_records"])

    def test_brand_expose_and_sameday_pass(self):
        urls = list(BRANDS) + [PASS_URL]
        found = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {pool.submit(curl, url): url for url in urls}
            for future in as_completed(futures):
                url = futures[future]
                status, headers, _body = split_response(future.result())
                found[url] = (status, headers)
        for url in BRANDS:
            status, headers = found[url]
            self.assertTrue(status.startswith("HTTP/1.1 402"), "%s %s" % (url, status))
            self.assertTrue(has_payment_header(headers), url)
            self.assertNotIn("payment-required", expose_names(headers), url)
        status, headers = found[PASS_URL]
        self.assertTrue(status.startswith("HTTP/1.1 402"), status)
        self.assertIn("payment-required", expose_names(headers))
        self.assertIn("payment-response", expose_names(headers))
        self.assertEqual(self.measured["commercial_ready"], 60)
        self.assertEqual(self.measured["commercial_silent_fail"], 42)
        self.assertEqual(self.measured["commercial_brand_silent_fail"], 8)

    def test_pilots_marketplace_registry_and_skills(self):
        lab = split_response(curl("https://neomorphic.io/lab/index.md"))[2].decode("utf-8", "replace")
        for name in ACTIONS:
            self.assertIn(name, lab)
        tools = split_response(curl("https://neomorphic.io/lab/webmcp-tools/"))[2].decode("utf-8", "replace")
        self.assertEqual(tools.lower().count("proposed"), 0)
        self.assertIn("registerTool", tools)
        self.assertIn("document.modelContext", tools)

        ein = split_response(curl("https://ein.llc/_astro/capabilities.astro_astro_type_script_index_0_lang.4yJkA6m3.js"))
        self.assertTrue(ein[0].startswith("HTTP/1.1 200"), ein[0])
        self.assertEqual(hashlib.sha256(ein[2]).hexdigest(), self.measured["ein_script_sha256"])
        script = ein[2].decode("utf-8", "replace")
        self.assertIn("registerTool", script)
        self.assertIn("modelContext", script)
        self.assertNotIn("Neomorphic LLC", script)

        sameday = split_response(curl("https://samedaydesk.com/webmcp/samedaydesk.mjs"))
        self.assertTrue(sameday[0].startswith("HTTP/1.1 200"), sameday[0])
        self.assertEqual(hashlib.sha256(sameday[2]).hexdigest(), self.measured["sameday_mjs_sha256"])
        module = sameday[2].decode("utf-8", "replace")
        self.assertIn("registerSameDayDeskWebMcp", module)
        self.assertIn("registerTool", module)
        self.assertNotIn("Neomorphic LLC", module)

        laso = split_response(curl("https://laso.finance/assets/index-B2YoPWlD.js"))
        self.assertTrue(laso[0].startswith("HTTP/1.1 200"), laso[0])
        self.assertEqual(hashlib.sha256(laso[2]).hexdigest(), self.measured["laso_bundle_sha256"])
        bundle = laso[2].decode("utf-8", "replace")
        self.assertGreater(bundle.count("registerTool"), 0)
        self.assertEqual(bundle.count("window.toolManager"), 0)

        for url, tag in MARKET.items():
            status, _headers, body = split_response(curl(url))
            self.assertTrue(status.startswith("HTTP/1.1 200"), status)
            text = body.decode("utf-8", "replace")
            self.assertRegex(text, r'"latestRelease":\{"tagName":"%s"' % tag)
            self.assertIn('"isPrerelease":false', text)

        for url, version in REGISTRY.items():
            status, _headers, body = split_response(curl(url))
            self.assertTrue(status.startswith("HTTP/1.1 200"), status)
            payload = json.loads(body)
            server = payload["servers"][0]
            self.assertEqual(server["server"]["version"], version)
            self.assertIs(server["_meta"]["io.modelcontextprotocol.registry/official"]["isLatest"], True)
            blob = json.dumps(server)
            self.assertNotIn("Neomorphic LLC", blob)

        for name in SKILLS:
            url = "https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/" + name
            status, _headers, body = split_response(curl(url))
            self.assertTrue(status.startswith("HTTP/1.1 200"), "%s %s" % (name, status))
            self.assertGreater(len(body), 100, name)
        self.assertEqual(self.measured["action_skill_download_http_200"], 9)

        empty = split_response(curl("https://skills.sh/api/search?q=a2a-card-lint"))
        self.assertTrue(empty[0].startswith("HTTP/1.1 200"), empty[0])
        self.assertEqual(json.loads(empty[2])["count"], 0)
        fuzzy = split_response(curl("https://skills.sh/api/search?q=webmcp-lint"))
        payload = json.loads(fuzzy[2])
        self.assertGreater(payload["count"], 0)
        sources = [item.get("source") for item in payload.get("skills") or []]
        self.assertNotIn("epistemedeus/x402-data-gateway-skills", sources)


if __name__ == "__main__":
    unittest.main()
