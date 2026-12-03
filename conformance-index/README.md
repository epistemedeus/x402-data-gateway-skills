# Live Public Agent Protocol Conformance Index

Unpaid, read-only measurements of public x402, MCP, A2A, and agent-storefront endpoints. The probe engine is Python 3 standard library only. License: MIT. Contact: contact@neomorphic.io.

The engine sends `GET`, `HEAD`, and `OPTIONS` only. Every request includes `X-Pilot-QA: 1` and `User-Agent: NeomorphicConformanceIndex/1.0 (contact@neomorphic.io)`. It also sends `Origin: https://example.com` so a cross-origin expose list can appear, and `Accept-Encoding: identity` so body byte counts are the wire entity. It does not send a payment header, a wallet, or a request body. `POST` is rejected before a socket opens.

## Checks

x402 size uses three stored counts. The raw `PAYMENT-REQUIRED` line includes its CRLF. The value is the bytes after the colon and one space. The reconstructed line is the 18 byte prefix `PAYMENT-REQUIRED: `, plus the value, plus CRLF. That reconstructed length is the one the public checker compares with 8,190.

- 6,500 bytes or fewer: PASS
- 6,501 through 8,190 bytes: WARN
- more than 8,190 bytes: FAIL

The same bands apply to the raw line and to the reconstructed line. A value over 8,190 bytes fails. A full header block over 8,190 bytes fails. A 402 also needs `Access-Control-Expose-Headers` to name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A bare `*` does not name them. `resource.tags`, when present, must be an array of at most 5 entries. The header value, amount, and payee are not written to the report. The report keeps the three lengths and the SHA-256 of the raw line.

A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or an HTML parked-domain body, is left out of the rates. For each new host that does not already have the path, the run sends one sibling GET of `/.well-known/agent-card.json` and keeps the URL when the body is HTTP 200 JSON with a name and a non-empty skills array.

MCP records the HTTP status, whether the GET or OPTIONS body is a JSON-RPC object or a `text/event-stream` body, and the registry `isLatest` flag copied onto the target. This index does not send the JSON-RPC initialize POST.

A2A reads the target card and requires `name`, `url`, `version`, object `capabilities`, and a non-empty `skills` array. Header block and header line size use the same 6,500 / 8,190 bands.

Storefront GETs `/auth.md`, `/AUTH.md`, `/billing.md`, `/BILLING.md`, and `/llms.txt` on the origin. Case checks use the first response and do not follow redirects. `/llms.txt` may follow up to three GET redirects.

## Run

```bash
python3 conformance-index/test_run_index.py
python3 conformance-index/run_index.py
```

`run_index.py` reads `conformance-index/targets.json` and writes:

- `conformance-index/index-2026-12-03.json`
- `conformance-index/INDEX-2026-12-03.md`
- `conformance-index/badges/`

`index-2026-12-02.json` and `INDEX-2026-12-02.md` stay in place as the 140 endpoint baseline. The 2026-12-03 markdown includes that Before vs After comparison. Host badges are the aggregate file plus the 40 hosts with the most FAIL results. A manual refresh, with no schedule and no push, is `.github/workflows/refresh-conformance-index.yml`.

Targets are URLs copied from the wave 9 packet in this repository, the public discovery catalog, the official MCP registry, and public A2A and storefront documents named in `targets.json`. The baseline JSON is the probe output. A URL is live there only when that run recorded an HTTP status.

Useful flags: `--timeout`, `--concurrency`, `--host-interval`, `--units-file`, `--no-units`, `--strict`. `--strict` exits 1 when any target is FAIL. The default exit is 0 after a finished run, including when individual hosts fail.

One-line checks from this repository, all unpaid reads except where the named tool's own README says it also sends OPTIONS:

```bash
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://host/path'
python3 actions/x402-wire-watch/x402_wire_watch.py --urls 'https://host/path' --json
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://host/path' --no-preflight --json
python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://host/.well-known/agent-card.json' --json
python3 actions/mcp-registry-lint/mcp_registry_lint.py --name 'server/name' --json
python3 actions/agent-storefront-lint/agent_storefront_lint.py --url 'https://host' --json
```

`x402-doctor.py` defaults to GET. This index does not pass `--method POST`.
