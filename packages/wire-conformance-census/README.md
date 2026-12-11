# Wire conformance census

Read-only measurements for public HTTPS endpoints: x402 payment headers, MCP server cards, AI catalogs, MPP payment challenges, and agent cards.

Code under `src/`, `scripts/`, and `test/` is MIT (`LICENSE-MIT`). The files under `data/` and `schema/`, plus `SHA256SUMS.json`, are CC0-1.0 (`LICENSE-CC0`). `package.json` declares `(MIT OR CC0-1.0)`.

## Run

```bash
node scripts/run-census.mjs
node scripts/verify.mjs
npm test
```

Node 22 or newer. The package has no runtime dependencies.

`node scripts/run-census.mjs --seal-only` recomputes `SHA256SUMS.json` after a local text edit that does not change measurements.

## Requests

Each request uses the user agent `neomorphic-conformance-probe/1.0 (contact@neomorphic.io)` and the QA header named in `src/probe.mjs`. Methods are GET, HEAD, and OPTIONS, plus one MCP `initialize` for protocol `2025-11-25`, and `tools/list` when initialize succeeds. The probe does not send a payment and does not invoke a tool.

Connections are HTTPS. DNS answers are checked before the socket opens. Redirects are manual, at most two hops, and a downgrade from HTTPS to HTTP is rejected. Loopback is rejected unless a unit test passes `allowLoopbackForTests`.

## Budgets

A `PAYMENT-REQUIRED` value at or under 6500 bytes is a pass. 6501 through 8192 bytes is a warning. Above 8192 bytes, or a response header block above 8192 bytes, is an overflow. The value is base64 JSON, or raw JSON when the field starts with `{`. The probe records whether `extensions.bazaar` is present and whether `Access-Control-Allow-Origin` and `Access-Control-Expose-Headers` are present. The expose list must name `PAYMENT-REQUIRED`.

MCP checks cover `<mcp-url>/server-card` (`application/mcp-server-card+json`), `/.well-known/ai-catalog.json` (`application/ai-catalog+json`), and the legacy `/.well-known/mcp/server-card.json` path. A tool without boolean `annotations.readOnlyHint` is counted. Clients that follow the December 2026 custom MCP rule treat a missing hint as a write action.

## Public data

`data/` stores hashes, protocol labels, status codes, verdicts, failure codes, and integer metrics. The hash is the first 16 hex characters of SHA-256 over `neomorphic-census-2026-12-11:` plus the origin plus the pathname. Domain names, network addresses, mailboxes, and payment account fields are not written.

`nonzero` on every receipt template is false. A true value requires a verified settlement between two distinct parties. This census does not collect settlements.

## Layout

`src/ssrf.mjs` guards addresses. `src/harvest.mjs` reads the public registries. `src/probe.mjs` measures wire facts. `src/fix-bundle.mjs` emits Express, Cloudflare Worker, and nginx patches plus a curl check and a `neomorphic.lab.conformance-receipt.v1` template. `src/anonymize.mjs` hashes targets and rejects forbidden keys. `scripts/run-census.mjs` writes the data files and the checksum list. `scripts/verify.mjs` checks schemas, checksums, and the public-data rules.
