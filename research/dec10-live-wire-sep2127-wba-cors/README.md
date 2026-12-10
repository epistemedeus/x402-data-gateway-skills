# Live wire: SEP-2127, Web Bot Auth, and 8192-byte headers

Unpaid GET-only probe for the Graph and Hyros Engineer and the GEO and Open-Data Author.

Contact: contact@neomorphic.io

This directory is the dataset. The probe does not pay, does not POST, and does not send a Signature-Agent request header. Every request sends `X-Pilot-QA: 1`. These QA probes are not demand and are not revenue.

## Files

- `FINDINGS.md` is the rollup, with an evidence class on each claim.
- `dataset.json` is the endpoint index, the counts, and every probe summary.
- `probes.jsonl` is one HTTP exchange per line.
- `rollup.csv` is the same probe table for import.
- `selection.json` is the 100 URLs taken from this checkout, plus the template URLs that were not probed.
- `MANIFEST.json` is the byte size and SHA-256 of those outputs.
- `probe.py` is the measurement program. `test_probe.py` covers selection, header byte flags, and redaction. The tests do not open a socket.

## What each row records

- HTTP status, or `insufficient-evidence` when no status line was parsed.
- Header block bytes, longest header field line bytes, and PAYMENT-REQUIRED line and value bytes.
- SHA-256 of the header block, of the PAYMENT-REQUIRED line and value, and of the body bytes actually read.
- `Access-Control-Expose-Headers` when the value is short enough to store.
- Whether the response included `Signature-Agent`, `Signature`, or `Signature-Input`.

PAYMENT-REQUIRED values, long payment challenges, `Set-Cookie`, and session ids are stored as lengths and hashes. Amounts, assets, and payees are not copied.

## Paths

- MCP only: `<mcp-url>/server-card`
- Every origin: `/.well-known/ai-catalog.json`
- Every origin, the path named by this task: `/.well-known/mcp/server-card.json`
- Every origin, the unsuffixed path named in the discovery document: `/.well-known/mcp/server-card`
- Every origin: `/.well-known/http-message-signatures-directory`

The 8192-byte fail line is the task rule. `conformance-index/run_index.py` on this checkout uses 8190 as its fail line and 6500 as its warn line. Both comparisons are in the dataset. They are not the same threshold.

HTTP/2 header size was not measured. Server Card JSON Schema validation was not run.

## Reproduce

From the repository root:

```bash
python3 research/dec10-live-wire-sep2127-wba-cors/probe.py
python3 -m unittest discover -s research/dec10-live-wire-sep2127-wba-cors -p 'test_probe.py'
```

The probe speaks HTTP/1.1, sends `Origin: https://example.com`, and does not follow redirects.
