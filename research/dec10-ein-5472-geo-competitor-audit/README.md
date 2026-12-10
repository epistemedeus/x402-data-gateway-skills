# EIN 5472 GEO audit, 2026-12-10

Public-source dataset for a Cash and 5472 Engineer and a GEO and Open-Data Author. Nothing here edits ein.llc or samedaydesk.com. No Pilot key, credential, or customer record was read.

Fetches ran on this machine from 2026-12-10T10:00:03Z through 2026-12-10T10:15:28Z. The manifest has 128 records. User-Agent: `EIN-5472-GEO-Auditor/1.0 (+https://github.com/epistemedeus/x402-data-gateway-skills; contact@neomorphic.io)`. One eCFR request used a browser User-Agent that also names contact@neomorphic.io, because the auditor User-Agent received a Federal Register access page. The Illinois statute request added the Sectigo intermediate named in the leaf AIA URI, because the server omitted it. Set-Cookie values in saved headers are redacted. SHA-256 values are of the decoded response bodies.

This audit did not send `X-Pilot-QA`. It did not classify any probe as outside demand or revenue.

## Evidence classes

- LIVE: a fetched response body, or a quote checked against that body.
- FILE_ON_MAIN: a search of this repo at origin/main `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`.
- source_claim: a statement in another public file, not re-fetched as the fact it asserts.
- insufficient-evidence: the audit did not obtain the fact. No number or URL was filled in to replace it.

PR-FILE, ADMIT-ONLY, and DEMAND were not used. No pull request was opened.

## Files

- `IRS-FORM-5472.md` and `CCA-202617012.md`: IRS Form 5472, its instructions, 26 CFR 1.6038A-4, and CCA 202617012.
- `STATE-FEES.md` and `state-fees.json`: 51 jurisdictions. 39 rows have a LIVE formation amount. 12 rows are insufficient-evidence.
- `WIN-ONLY-COMPARISONS.md`: hashed public pricing pages. One verified price win. Other fetched offers are not wins.
- `CITATION-GAP.md`: the seven zero-CTR ein.llc GSC AI URLs were not in this repo or in a fetched source. The list is insufficient-evidence. No URLs were invented.
- `fetch-manifest.jsonl`: status, final URL, byte length, SHA-256, and body file name for every request.
- `raw/`: response bodies. Re-hash a body to check the manifest.
- `quote-check.json`: fee quotes that `tools/build_state_fees.py` found in those bodies.
- `ein-llc-tree.json`: public file tree of epistemedeus/ein-llc commit `186f5db4e326d9228469cd4a320074d1f4cc40ff`. SHA-256 `f098cecb07ccead06ab4bba8bcba13e102ef597fcd824e56b9d3f82a6745e0e3`.

## Snapshot used only as a URL lead

Formation source URLs, and the source_claim cent amounts in `state-fees.json`, come from epistemedeus/ein-llc `lib/fee-snapshot.json` at commit `3ea36fbaeed57ccb3a99260624a49a433a921f50` (2026-11-25T14:42:04Z). Downloaded content SHA-256 `e8afc119081ea755cf615097b9d05f6024a989786c4dd56d1b45f8b9344137a9`, 19498 bytes. Git blob sha from the contents API: `ba3d02004abb0ec3fccfa2d3f77f5928b3994a4c`. Those cents are not live fees.
