#!/usr/bin/env python3
"""Verify formation-fee quotes against fetched bodies and write the fee dataset.

A quote is accepted only when the anchor and the following text both occur
in the normalized body of the named URL. Amounts are not copied from the
public fee snapshot. That snapshot is recorded only as source_claim.
"""

import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "fetch-manifest.jsonl"
RAW = ROOT / "raw"
SNAP_SHA256 = "e8afc119081ea755cf615097b9d05f6024a989786c4dd56d1b45f8b9344137a9"
SNAP_COMMIT = "3ea36fbaeed57ccb3a99260624a49a433a921f50"
SNAP_BLOB = "ba3d02004abb0ec3fccfa2d3f77f5928b3994a4c"
SNAP_DATE = "2026-11-25T14:42:04Z"
SNAP_ASOF = "2026-11-25"


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.skip += 1
        if tag in ("p", "li", "tr", "br", "td", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def norm(text):
    repl = {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
        "\u200b": "",
        "\u00ad": "",
    }
    for src, dst in repl.items():
        text = text.replace(src, dst)
    out = []
    for ch in text:
        if ch == "\n" or ch == "\t" or ch == "\r":
            out.append(" ")
        elif ord(ch) < 128:
            out.append(ch)
        else:
            out.append(" ")
    return " ".join("".join(out).split())


def body_text(rec):
    path = RAW / rec["body_file"]
    raw = path.read_bytes()
    ctype = (rec.get("content_type") or "").lower()
    if raw[:5] == b"%PDF" or "pdf" in ctype:
        proc = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"],
            capture_output=True,
            timeout=90,
        )
        return proc.stdout.decode("utf-8", "replace")
    parser = Parser()
    parser.feed(raw.decode("utf-8", "replace"))
    return "".join(parser.parts)


def load_manifest():
    by = {}
    order = []
    for line in MANIFEST.read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        by[rec["url"]] = rec
        order.append(rec)
    return by, order


# Each quote is an anchor plus a short following string that must appear
# within `within` normalized characters after the anchor.
QUOTES = {
    "AL-fee": ("https://www.sos.alabama.gov/business-entities/llcs", "Domestic LLC", "Secretary of State: $200.00", 80),
    "AL-res": ("https://www.sos.alabama.gov/sites/default/files/form-files/FeeSchedule.pdf", "Name Reservations", "$25.00", 40),
    "AK": ("https://www.commerce.alaska.gov/web/cbpl/Corporations/CorporationFormsFees.aspx", "08-0484", "$250.00", 20),
    "AZ": ("https://azcc.gov/docs/default-source/corps-files/instructions/l010i-instructions-articles-of-organization.pdf", "The filing fee is", "$50.00", 20),
    "AR": ("https://www.sos.arkansas.gov/business-commercial-services-bcs/forms-fees/llc", "LL-01", "$45.00 $50.00", 30),
    "CA": ("https://bpd.cdn.sos.ca.gov/llc/forms/llc-1.pdf", "Filing Fee -", "$70.00", 20),
    "CT": ("https://business.ct.gov/-/media/businessonestop/bsd_forms/certificate_of_organization-fillable.pdf", "Filing Fee:", "$120", 15),
    "DE-form": ("https://corpfiles.delaware.gov/LLC_Forms/LLC%20Formation.pdf", "The fee to file the Certificate is", "$110", 10),
    "DE-sched": ("https://corpfiles.delaware.gov/Fee_Schedule/AugustFee2026.pdf", "Limited Liability Companies", "Formation - domestic $110.00", 80),
    "DE-statute": ("https://delcode.delaware.gov/title6/c018/sc11/index.html", "certificate of formation under", "a fee in the amount of $70", 220),
    "DE-tax": ("https://corp.delaware.gov/alt-entitytaxinstructions/", "annual tax of", "$400.00", 20),
    "DC": ("https://dlcp.dc.gov/page/corporations-division-fees-limited-liability-company", "Certificate of organization", "$99.00", 30),
    "FL-statute": ("https://www.flsenate.gov/Laws/Statutes/2026/605.0213", "original articles of organization", "$100", 80),
    "FL-total": ("https://dos.fl.gov/sunbiz/forms/fees/llc-fees/", "Total Fee For New Florida/Foreign LLC", "$ 125.00", 30),
    "GA-online": ("https://georgia.gov/register-llc", "Pay the", "$100 filing fee", 20),
    "GA-mail": ("https://georgia.gov/register-llc", "Articles of Organization, transmittal, form, and", "$110 filing fee", 30),
    "HI": ("https://cca.hawaii.gov/breg/registration/dllc/0/", "Form LLC-1) for a Domestic Limited Liability Company is", "$50.00", 20),
    "ID": ("https://archive.sos.idaho.gov/CORP/forms/LLC/LLC%20Cert%20Org.pdf", "Base Filing fee:", "$100.00", 20),
    "ID-paper": ("https://archive.sos.idaho.gov/CORP/forms/LLC/LLC%20Cert%20Org.pdf", "The fee is", "$120.00", 15),
    "IL": ("https://ilga.gov/Documents/legislation/ilcs/documents/080501800K50-10.htm", "Filing articles of organization (domestic)", "$150", 180),
    "IA": ("https://www.legis.iowa.gov/docs/code/2026/489.122.pdf", "Certificate of organization", "$ 50", 160),
    "KS": ("https://sos.ks.gov/forms/business_services/DL.pdf", "Online Articles of Organization:", "$85", 50),
    "KS-paper": ("https://sos.ks.gov/forms/business_services/DL.pdf", "Paper Articles of Organization:", "$90", 60),
    "KY": ("https://web.sos.ky.gov/forms/corp/KLC-Articles%20of%20Organization-Profit%20Limited%20Liability%20Company.pdf", "The filing fee for the document is", "$40.00", 15),
    "LA": ("https://www.sos.la.gov/business-services/forms-fee-schedule", "Articles of Organization-Louisiana Limited Liability Company", "$125", 40),
    "LA-date": ("https://www.sos.la.gov/business-services/forms-fee-schedule", "Effective October 1, 2026", "Act 921", 160),
    "ME": ("https://legislature.maine.gov/statutes/31/title31sec1680.html", "Certificate of formation", "a fee of $175", 80),
    "MA": ("https://www.mass.gov/info-details/starting-a-limited-liability-company-llc-in-massachusetts", "The filing fee for the Certificate is", "$500", 15),
    "MI": ("https://legislature.mi.gov/Laws/MCL?objectName=MCL-450-5101", "Articles of organization,", "$50.00", 20),
    "MO-paper": ("https://revisor.mo.gov/main/OneSection.aspx?section=347.179", "original articles of organization, a fee of", "one hundred dollars", 30),
    "MO-online": ("https://revisor.mo.gov/main/OneSection.aspx?section=347.179", "original articles of organization online", "forty-five dollars", 120),
    "MS": ("https://www.sos.ms.gov/sites/default/files/fees_and_forms/Services%20%26%20Fees%20Document.pdf", "Certificate of Formation of MS LLC", ".$50", 80),
    "NE": ("https://sos.nebraska.gov/business-services/forms-and-fee-information", "Certificate of Organization", "$110 (In-Office) / $100 (Online)", 40),
    "NV": ("https://www.leg.state.nv.us/nrs/nrs-086.html", "original articles of organization", "$75", 80),
    "NJ": ("https://www.nj.gov/treasury/revenue/gettingregistered.shtml", "Certificate of formation/authorization. The fee is", "$100", 20),
    "NY": ("https://dos.ny.gov/forming-limited-liability-company-new-york", "The fee for filing the Articles of Organization is", "$200", 15),
    "NC": ("https://www.sosnc.gov/fees/", "Articles of Organization", "$125.00", 25),
    "ND": ("https://www.sos.nd.gov/business/business-services/business-structures/limited-liability-company-llc", "Registration (domestic and foreign) -", "$135", 15),
    "OH": ("https://codes.ohio.gov/ohio-revised-code/section-111.16", "articles of organization of a limited liability company", "ninety-nine dollars", 420),
    "OK": ("https://oklahoma.gov/content/dam/ok/en/sos/documents/businesses/forms/Fm0074.pdf", "a filing fee of", "$100.00", 15),
    "OR": ("https://sos.oregon.gov/business/Documents/business-registry-forms/br-fee-schedule.pdf", "Articles of Organization", "$100.00", 25),
    "PA": ("https://www.pa.gov/agencies/dos/programs/business/fees-and-payments", "Certificate of Organization", "$125", 20),
    "RI": ("https://www.sos.ri.gov/divisions/business-services/ri-business/start-your-rhode-island-business", "Chapter 7-16", "$150", 80),
    "SD": ("https://sdsos.gov/general-information/filing-fees.aspx", "Domestic Articles of Organization Filed Electronically online", "$150", 20),
    "SD-paper": ("https://sdsos.gov/general-information/filing-fees.aspx", "Filed via Paper (includes paper filing fee)", "$165", 20),
    "TX": ("https://www.sos.texas.gov/business/fee-schedule", "Forms 201, 203, 205, 206", "$300", 20),
    "UT": ("https://commerce.utah.gov/wp-content/uploads/2023/04/currentfees.pdf", "Limited liability company (LLC) - certificate of organization", "$59", 30),
    "VT": ("https://legislature.vermont.gov/statutes/section/11/025/04012", "Articles of organization", "$155.00", 20),
    "VA": ("https://www.scc.virginia.gov/businesses/forms-and-fees/virginia-limited-liability-companies/", "Form a new Virginia LLC", "$100", 30),
    "WA": ("https://www.sos.wa.gov/sites/default/files/2025-06/6.2025%20-%20LLC%20-%20COF_0.pdf", "Certificate of Formation of a Limited Liability Company is", "$180.00", 15),
    "WY": ("https://sos.wyo.gov/forms/business/llc/llc-articlesorganization.pdf", "Filing fee of", "$100.00", 15),
    "WY-sched": ("https://sos.wyo.gov/Business/docs/BusinessFees.pdf", "Limited Liability Companies:", "Articles of Organization", 40),
    "FL-ra": ("https://dos.fl.gov/sunbiz/forms/fees/llc-fees/", "Registered Agent Fee (Required)", "$ 25.00", 20),
}


def locate(text, anchor, must, within):
    folded = norm(text)
    start = 0
    while True:
        i = folded.find(anchor, start)
        if i < 0:
            return None
        window = folded[i:i + len(anchor) + within]
        if must in window:
            return window
        start = i + len(anchor)


def main():
    by, order = load_manifest()
    cache = {}
    verified = {}
    missing = []
    for key, (url, anchor, must, within) in QUOTES.items():
        rec = by[url]
        if url not in cache:
            cache[url] = norm(body_text(rec))
        window = locate(cache[url], anchor, must, within)
        if window is None:
            folded = cache[url]
            i = folded.find(anchor)
            nearby = folded[i:i + 240] if i >= 0 else "ANCHOR_ABSENT"
            missing.append((key, nearby))
            continue
        verified[key] = {
            "url": url,
            "sha256": rec["sha256"],
            "body_bytes": rec["body_bytes"],
            "http_status": rec["http_status"],
            "final_url": rec["final_url"],
            "quote": window,
        }
    if missing:
        for key, nearby in missing:
            print("MISSING", key)
            print(" ", nearby[:240])
        raise SystemExit(1)
    print("verified", len(verified))
    (ROOT / "quote-check.json").write_text(json.dumps(verified, indent=2) + "\n")


if __name__ == "__main__":
    main()
