#!/usr/bin/env python3
"""Write state-fees.json and STATE-FEES.md from verified quotes."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
quotes = json.loads((ROOT / "quote-check.json").read_text())
snap = json.loads(Path("/tmp/ein5472/fee-snapshot.json").read_text())
by_snap = {row["state"]: row for row in snap["formation"]}

# fee_class is LIVE when at least one formation amount is tied to a verified quote.
# insufficient-evidence means this audit did not lock a current formation amount.
ROWS = [
    ("AL", "LIVE", "200 USD domestic LLC filing fee. Name reservation 25 USD. The LLC page requires the reservation before formation. 225 USD is the sum of those two quotes, not a total printed on one line.", "22500", "sum of two quotes matches snapshot", ["AL-fee", "AL-res"]),
    ("AK", "LIVE", "250 USD for articles of organization, form 08-0484.", "25000", "matches", ["AK"]),
    ("AZ", "LIVE", "50 USD filing fee on the articles of organization instructions. Expedite fees on the same PDF are additional.", "5000", "matches", ["AZ"]),
    ("AR", "LIVE", "Certificate of organization LL-01 is 45 USD online and 50 USD on paper.", "4500", "matches the online figure", ["AR"]),
    ("CA", "LIVE", "70 USD LLC-1 filing fee. The form also points to a separate California franchise-tax minimum.", "7000", "matches", ["CA"]),
    ("CO", "insufficient-evidence", "The only snapshot URL returned HTTP 403, a Cloudflare challenge page. That body is not a fee schedule. No formation amount is asserted.", "5000", "not checked against a fee page", []),
    ("CT", "LIVE", "120 USD filing fee on the certificate of organization form.", "12000", "matches", ["CT"]),
    ("DE", "LIVE", "Two official texts disagree. The formation PDF and the August 2026 fee schedule say domestic LLC formation is 110 USD. The fetched code text says the certificate of formation fee is 70 USD. This audit does not collapse those into one number. Annual tax on the Division page is 400 USD.", "11000", "matches the SOS schedule and form, not the 70 USD statute sentence", ["DE-form", "DE-sched", "DE-statute", "DE-tax"]),
    ("DC", "LIVE", "99 USD certificate of organization for a domestic limited liability company.", "9900", "matches", ["DC"]),
    ("FL", "LIVE", "2026 statute: 100 USD to file original articles of organization. Sunbiz fee page: 100 USD filing fee, 25 USD registered-agent fee, and a printed total of 125 USD for a new LLC.", "12500", "matches the printed Sunbiz total", ["FL-statute", "FL-total", "FL-ra"]),
    ("GA", "LIVE", "georgia.gov: 100 USD online and 110 USD by mail or in person. The snapshot figure is neither of those.", "10500", "differs", ["GA-online", "GA-mail"]),
    ("HI", "LIVE", "50 USD to file domestic articles of organization (Form LLC-1). The snapshot figure is 51 USD.", "5100", "differs", ["HI"]),
    ("ID", "insufficient-evidence", "The only fetched form is on archive.sos.idaho.gov. It says a 100 USD base filing fee and a 120 USD fee line for the typed paper form. Those sentences are real text in that PDF. They are not established here as the current fee.", "10000", "matches the archived base line only", ["ID", "ID-paper"]),
    ("IL", "LIVE", "805 ILCS 180/50-10: 150 USD to file domestic articles of organization. The Secretary of State HTML URLs returned curl exit 92 and no body.", "15000", "matches", ["IL"]),
    ("IN", "insufficient-evidence", "The inbiz page text did not contain a fee, and the forms download URL returned a short HTML page rather than the form.", None, "no live amount", []),
    ("IA", "LIVE", "Iowa Code 2026 section 489.122: 50 USD for a certificate of organization. The Secretary of State fee pages returned HTTP 403.", "5000", "matches", ["IA"]),
    ("KS", "LIVE", "Form DL: 85 USD online articles of organization and 90 USD on paper.", "8500", "matches the online figure", ["KS", "KS-paper"]),
    ("KY", "LIVE", "40 USD filing fee on the articles of organization form.", "4000", "matches", ["KY"]),
    ("LA", "LIVE", "Articles of organization form 365 is 125 USD. The same page says Commercial Division fees increased effective October 1, 2026. The snapshot figure is 100 USD.", "10000", "differs", ["LA", "LA-date"]),
    ("ME", "LIVE", "175 USD to file a certificate of formation under the cited Maine statute.", "17500", "matches", ["ME"]),
    ("MD", "insufficient-evidence", "Both SDAT PDF URLs returned HTTP 403. No fee amount is asserted.", "10000", "not checked against a fee page", []),
    ("MA", "LIVE", "500 USD to file the certificate of organization, on the mass.gov LLC page.", "50000", "matches", ["MA"]),
    ("MI", "LIVE", "MCL 450.5101: 50 USD for articles of organization. The SOS forms URL returned HTTP 403.", "5000", "matches", ["MI"]),
    ("MN", "insufficient-evidence", "The fee-schedule URL returned HTTP 200, but the extracted text did not contain a limited-liability filing amount.", "15500", "not checked against a fee sentence", []),
    ("MS", "LIVE", "The fee PDF text extraction is columnar. One extracted line reads Certificate of Formation of MS LLC followed by .$50. Treat 50 USD as the amount on that line, and re-open the PDF before relying on column alignment.", "5000", "matches that extracted line", ["MS"]),
    ("MO", "LIVE", "RSMo 347.179: 100 USD for original articles of organization, and 45 USD for the original articles filed online. The snapshot figure is 50 USD.", "5000", "differs", ["MO-paper", "MO-online"]),
    ("MT", "insufficient-evidence", "The Secretary of State fee URL returned HTTP 403. No formation amount is asserted.", "3500", "not checked against a fee page", []),
    ("NE", "LIVE", "Certificate of organization is 110 USD in office and 100 USD online.", "11000", "matches the in-office figure", ["NE"]),
    ("NV", "LIVE", "NRS text: 75 USD for filing the original articles of organization. The host is leg.state.nv.us, not .gov. nvsos.gov returned an Incapsula shell, so a .gov fee amount was not obtained. The snapshot 425 USD total is not this articles sentence.", "42500", "does not match the articles sentence", ["NV"]),
    ("NH", "insufficient-evidence", "The form PDF returned HTTP 503 and the fee page returned HTTP 403. No formation amount is asserted.", "10000", "not checked against a fee page", []),
    ("NJ", "LIVE", "The Division of Revenue page says the certificate of formation fee is 100 USD for for-profit entities. The snapshot figure is 125 USD.", "12500", "differs", ["NJ"]),
    ("NM", "insufficient-evidence", "The hashed .gov pages did not yield a current LLC formation dollar amount. The 2008 revenue index was fetched and was not used as a current fee. The portal response was an application shell.", "5000", "not checked against a current fee sentence", []),
    ("NY", "LIVE", "200 USD to file articles of organization.", "20000", "matches", ["NY"]),
    ("NC", "LIVE", "125 USD for articles of organization on the Secretary of State fee page.", "12500", "matches", ["NC"]),
    ("ND", "LIVE", "135 USD registration for a domestic or foreign LLC on the Secretary of State LLC page.", "13500", "matches", ["ND"]),
    ("OH", "LIVE", "ORC 111.16: ninety-nine dollars to file articles of organization of a limited liability company. The SOS forms URL returned HTTP 403 and a maintenance page.", "9900", "matches", ["OH"]),
    ("OK", "LIVE", "100 USD filing fee on the articles of organization instructions.", "10000", "matches", ["OK"]),
    ("OR", "LIVE", "100 USD for articles of organization on the business-registry fee schedule.", "10000", "matches", ["OR"]),
    ("PA", "LIVE", "125 USD for a certificate of organization.", "12500", "matches", ["PA"]),
    ("RI", "LIVE", "The extracted text places 150 USD after the Limited Liability Company row that cites R.I. Gen. Laws Chapter 7-16.", "15000", "matches", ["RI"]),
    ("SC", "insufficient-evidence", "The fetched chapter discusses filing fees being paid and does not state an articles-of-organization dollar amount in the verified text.", "11000", "not checked against a dollar sentence", []),
    ("SD", "LIVE", "Domestic articles of organization: 150 USD filed electronically and 165 USD on paper.", "15000", "matches the electronic figure", ["SD", "SD-paper"]),
    ("TN", "insufficient-evidence", "sos.tn.gov and the snapshot CDN PDF returned HTTP 403. A 2007 commission docket was fetched and is not used as the current fee.", None, "snapshot uses a per-member formula, not one cent amount", []),
    ("TX", "LIVE", "300 USD for a certificate of formation on forms that include Form 205, on the sos.texas.gov fee schedule.", "30000", "matches", ["TX"]),
    ("UT", "LIVE", "59 USD for an LLC certificate of organization in currentfees.pdf. The URL path contains 2023/04.", "5900", "matches", ["UT"]),
    ("VT", "LIVE", "155 USD for articles of organization in the fetched statute section.", "15500", "matches", ["VT"]),
    ("VA", "LIVE", "100 USD to form a new Virginia LLC on the SCC forms-and-fees page.", "10000", "matches", ["VA"]),
    ("WA", "LIVE", "180 USD to file a certificate of formation on the form whose URL path contains 6.2025. The snapshot figure is 200 USD.", "20000", "differs", ["WA"]),
    ("WV", "insufficient-evidence", "The snapshot PDF returned HTTP 404. The tax registration page did not state a formation fee. code.wvlegislature.gov timed out. No formation amount is asserted.", "10000", "not checked against a fee page", []),
    ("WI", "insufficient-evidence", "The DFI fee page returned HTTP 200, but an LLC formation amount was not isolated in the text.", "13000", "not checked against an LLC fee sentence", []),
    ("WY", "LIVE", "100 USD filing fee on the articles of organization form. The business fee schedule also places articles of organization under limited liability companies.", "10000", "matches", ["WY", "WY-sched"]),
]


def qref(key):
    q = quotes[key]
    return {
        "key": key,
        "url": q["url"],
        "sha256": q["sha256"],
        "body_bytes": q["body_bytes"],
        "http_status": q["http_status"],
        "quote": q["quote"],
        "evidence_class": "LIVE",
    }


def main():
    states = []
    for code, fee_class, summary, cents, snap_note, keys in ROWS:
        row = by_snap[code]
        item = {
            "state": code,
            "name": row["name"],
            "fee_evidence_class": fee_class,
            "summary": summary,
            "quotes": [qref(k) for k in keys],
            "snapshot_source_claim": {
                "evidence_class": "source_claim",
                "repo": "epistemedeus/ein-llc",
                "path": "lib/fee-snapshot.json",
                "commit": "3ea36fbaeed57ccb3a99260624a49a433a921f50",
                "commit_date": "2026-11-25T14:42:04Z",
                "as_of": "2026-11-25",
                "content_sha256": "e8afc119081ea755cf615097b9d05f6024a989786c4dd56d1b45f8b9344137a9",
                "git_blob_sha": "ba3d02004abb0ec3fccfa2d3f77f5928b3994a4c",
                "cents": row.get("cents"),
                "per_member": row.get("perMember"),
                "comparison": snap_note,
            },
        }
        states.append(item)
    if len(states) != 51:
        raise SystemExit("expected 51 states, got %s" % len(states))
    payload = {
        "evidence_note": "LIVE quotes were checked against fetched bodies by tools/build_state_fees.py. Snapshot cents are source_claim from the public ein-llc fee snapshot and are not live fees.",
        "state_count": 51,
        "live_amount_count": sum(1 for s in states if s["fee_evidence_class"] == "LIVE"),
        "insufficient_count": sum(1 for s in states if s["fee_evidence_class"] == "insufficient-evidence"),
        "states": states,
    }
    (ROOT / "state-fees.json").write_text(json.dumps(payload, indent=2) + "\n")
    lines = []
    lines.append("# State formation fees")
    lines.append("")
    lines.append("Fifty states and the District of Columbia. A formation amount is LIVE only when the quote below was found in a fetched body. Snapshot cents are source_claim from epistemedeus/ein-llc lib/fee-snapshot.json at commit 3ea36fbaeed57ccb3a99260624a49a433a921f50 (2026-11-25T14:42:04Z), content SHA-256 e8afc119081ea755cf615097b9d05f6024a989786c4dd56d1b45f8b9344137a9. They are not reused as the live fee.")
    lines.append("")
    lines.append("LIVE amount rows: %s. Insufficient-evidence rows: %s." % (payload["live_amount_count"], payload["insufficient_count"]))
    lines.append("")
    lines.append("| State | Class | What the fetched text supports | Snapshot source_claim |")
    lines.append("| --- | --- | --- | --- |")
    for s in states:
        cents = s["snapshot_source_claim"]["cents"]
        per = s["snapshot_source_claim"]["per_member"]
        if cents is None:
            snap_cell = "per-member formula"
        else:
            snap_cell = "%s cents; %s" % (cents, s["snapshot_source_claim"]["comparison"])
        if per:
            snap_cell += "; per-member keys present"
        summary = s["summary"].replace("|", "/")
        lines.append("| %s | %s | %s | %s |" % (s["state"], s["fee_evidence_class"], summary, snap_cell))
    lines.append("")
    lines.append("## Verified quotes")
    lines.append("")
    for s in states:
        if not s["quotes"]:
            continue
        lines.append("### %s" % s["state"])
        lines.append("")
        for q in s["quotes"]:
            lines.append("- %s" % q["url"])
            lines.append("  - SHA-256 `%s`" % q["sha256"])
            lines.append("  - HTTP %s, %s bytes" % (q["http_status"], q["body_bytes"]))
            lines.append("  - Quote: %s" % q["quote"])
        lines.append("")
    text = "\n".join(lines)
    if any(ord(ch) > 127 for ch in text):
        raise SystemExit("non-ascii in STATE-FEES.md")
    (ROOT / "STATE-FEES.md").write_text(text)
    print(payload["live_amount_count"], payload["insufficient_count"])


SNAP_COMMIT = "3ea36fbaeed57ccb3a99260624a49a433a921f50"

if __name__ == "__main__":
    main()
