#!/usr/bin/env python3
"""Second public fetch: alternate .gov fee pages, CFR, and competitor pricing.

Appends JSON lines to fetch-manifest.jsonl. Does not replace wave 1.
The Illinois host omitted its intermediate certificate. That one request
uses a CA bundle of the system store plus the intermediate named in the
leaf AIA URI. Other requests use the system store.
"""

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
MANIFEST = ROOT / "fetch-manifest.jsonl"
CA_BUNDLE = "/tmp/ein5472/ca-bundle.pem"
UA = (
    "EIN-5472-GEO-Auditor/1.0 "
    "(+https://github.com/epistemedeus/x402-data-gateway-skills; "
    "contact@neomorphic.io)"
)
UA_BROWSER = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 "
    "EIN-5472-GEO-Auditor/1.0 (contact@neomorphic.io)"
)

ITEMS = [
    {
        "url": "https://georgia.gov/register-llc",
        "state": "GA",
        "role": "alternate_gov_page",
        "note": "Web search result after sos.ga.gov fee PDFs returned HTTP 403.",
        "ua": "auditor",
    },
    {
        "url": "https://www.sos.la.gov/business-services/forms-fee-schedule",
        "state": "LA",
        "role": "alternate_gov_page",
        "note": "Web search result after the snapshot Louisiana URLs returned HTTP 404.",
        "ua": "auditor",
    },
    {
        "url": "https://legislature.mi.gov/Laws/MCL?objectName=MCL-450-5101",
        "state": "MI",
        "role": "alternate_gov_page",
        "note": "Web search result. Michigan SOS forms URL returned HTTP 403.",
        "ua": "auditor",
    },
    {
        "url": "https://revisor.mo.gov/main/OneSection.aspx?section=347.179",
        "state": "MO",
        "role": "alternate_gov_page",
        "note": "Web search result. Missouri SOS fee URLs returned HTTP 403.",
        "ua": "auditor",
    },
    {
        "url": "https://www.legis.iowa.gov/docs/code/2026/489.122.pdf",
        "state": "IA",
        "role": "alternate_gov_page",
        "note": "Web search result for Iowa Code 2026 section 489.122. SOS fee pages returned HTTP 403.",
        "ua": "auditor",
    },
    {
        "url": "https://dat.maryland.gov/SDAT%20Forms/artorgan.pdf",
        "state": "MD",
        "role": "alternate_gov_page",
        "note": "Web search result for an SDAT articles form. The snapshot PDF URL returned HTTP 403.",
        "ua": "auditor",
    },
    {
        "url": "https://codes.ohio.gov/ohio-revised-code/section-111.16",
        "state": "OH",
        "role": "alternate_gov_page",
        "note": "Web search result. Ohio SOS filing-forms URL returned HTTP 403 and a maintenance page.",
        "ua": "auditor",
    },
    {
        "url": "https://code.wvlegislature.gov/59-1-2/",
        "state": "WV",
        "role": "alternate_gov_page",
        "note": "Web search result. Snapshot West Virginia PDF URL returned HTTP 404.",
        "ua": "auditor",
    },
    {
        "url": "https://ilga.gov/Documents/legislation/ilcs/documents/080501800K50-10.htm",
        "state": "IL",
        "role": "alternate_gov_page",
        "note": "Web search result for 805 ILCS 180/50-10. Fetched with the Sectigo intermediate from the leaf AIA URI because the server omitted it. Illinois SOS HTML returned curl exit 92.",
        "ua": "auditor",
        "cacert": True,
    },
    {
        "url": "https://www.govinfo.gov/content/pkg/CFR-2025-title26-vol15/xhtml/CFR-2025-title26-vol15-sec1-6038A-4.html",
        "state": "CFR",
        "role": "primary_cfr",
        "note": "Web search result for 26 CFR 1.6038A-4 in the 2025 CFR edition on GovInfo.",
        "ua": "auditor",
    },
    {
        "url": "https://www.ecfr.gov/current/title-26/section-1.6038A-4",
        "state": "CFR",
        "role": "primary_cfr_browser_ua",
        "note": "Shorter eCFR URL. The auditor User-Agent received a Federal Register access interstitial on a probe. This request uses a browser User-Agent that also names contact@neomorphic.io.",
        "ua": "browser",
    },
    {
        "url": "https://sos.wyo.gov/Business/docs/BusinessFees.pdf",
        "state": "WY",
        "role": "guide_linked_gov",
        "note": "Linked from the fetched ein.llc guide us-llc-ein-cost.",
        "ua": "auditor",
    },
    {
        "url": "https://stripe.com/atlas",
        "state": "COMP",
        "role": "competitor_pricing_page",
        "note": "Outbound link on the fetched ein.llc guide us-llc-ein-cost.",
        "ua": "auditor",
    },
    {
        "url": "https://www.firstbase.io/pricing",
        "state": "COMP",
        "role": "competitor_pricing_page",
        "note": "Outbound link on the fetched ein.llc guide us-llc-ein-cost.",
        "ua": "auditor",
    },
    {
        "url": "https://www.doola.com/pricing/",
        "state": "COMP",
        "role": "competitor_pricing_page",
        "note": "Outbound link on the fetched ein.llc guide us-llc-ein-cost.",
        "ua": "auditor",
    },
    {
        "url": "https://www.northwestregisteredagent.com/llc",
        "state": "COMP",
        "role": "competitor_pricing_page",
        "note": "Outbound link on the fetched ein.llc guide us-llc-ein-cost.",
        "ua": "auditor",
    },
    {
        "url": "https://bizee.com/pricing",
        "state": "COMP",
        "role": "competitor_pricing_page",
        "note": "Outbound link on the fetched ein.llc guide us-llc-ein-cost.",
        "ua": "auditor",
    },
]


def fetch_one(item):
    url = item["url"]
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    RAW.mkdir(parents=True, exist_ok=True)
    token = hashlib.sha256(("wave2\n" + url).encode("utf-8")).hexdigest()[:16]
    body_path = RAW / ("%s.body.tmp" % token)
    hdr_path = RAW / ("%s.headers" % token)
    ua = UA_BROWSER if item.get("ua") == "browser" else UA
    cmd = [
        "curl", "-sS", "-L", "--http1.1", "--compressed",
        "--max-redirs", "5", "--max-time", "50",
        "--retry", "1", "--retry-delay", "2",
        "-A", ua,
        "-H", "Accept: text/html,application/pdf,application/xhtml+xml,application/xml,text/plain,*/*;q=0.8",
        "-D", str(hdr_path),
        "-o", str(body_path),
        "-w", "%{http_code}\t%{url_effective}\t%{size_download}\t%{content_type}\t%{num_redirects}\t%{time_total}",
        url,
    ]
    if item.get("cacert"):
        cmd[1:1] = ["--cacert", CA_BUNDLE]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=70)
        exit_code = proc.returncode
        stderr = (proc.stderr or "").strip()
        parts = (proc.stdout or "").rstrip("\n").split("\t")
        error = ""
    except subprocess.TimeoutExpired:
        exit_code = 124
        stderr = "curl timeout"
        parts = []
        error = "timeout"
    body = body_path.read_bytes() if body_path.exists() else b""
    digest = hashlib.sha256(body).hexdigest() if body else ""
    stored = ""
    if body:
        stored_path = RAW / (digest + ".body")
        if not stored_path.exists():
            stored_path.write_bytes(body)
        stored = stored_path.name
    if body_path.exists():
        body_path.unlink()
    if hdr_path.exists():
        lines = []
        for line in hdr_path.read_text(errors="replace").splitlines():
            if line.lower().startswith("set-cookie:"):
                lines.append("set-cookie: [redacted]")
            else:
                lines.append(line)
        hdr_path.write_text("\n".join(lines) + "\n")
    return {
        "url": url,
        "role": item.get("role"),
        "note": item.get("note"),
        "state": item.get("state"),
        "wave": 2,
        "user_agent": "browser_plus_contact" if item.get("ua") == "browser" else "auditor",
        "used_explicit_ca_bundle": bool(item.get("cacert")),
        "fetched_at": started,
        "curl_exit": exit_code,
        "http_status": parts[0] if len(parts) > 0 else "",
        "final_url": parts[1] if len(parts) > 1 else "",
        "content_type": parts[3] if len(parts) > 3 else "",
        "curl_size_download": parts[2] if len(parts) > 2 else "",
        "body_bytes": len(body),
        "sha256": digest,
        "num_redirects": parts[4] if len(parts) > 4 else "",
        "time_total": parts[5] if len(parts) > 5 else "",
        "body_file": stored,
        "header_file": hdr_path.name if hdr_path.exists() else "",
        "curl_stderr": stderr[:500],
        "error": error if "error" in dir() else "",
    }


def main():
    with MANIFEST.open("a") as fh:
        for item in ITEMS:
            rec = fetch_one(item)
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
            print("%s %s %s %s" % (rec["http_status"], rec["body_bytes"], rec["sha256"][:12], rec["url"]), flush=True)


if __name__ == "__main__":
    main()
