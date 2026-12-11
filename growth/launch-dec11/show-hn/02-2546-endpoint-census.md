# Show HN 2

posted: false

## Title

Show HN: 2,546 live agent endpoints probed, 2,214 failed

## Target URL

https://github.com/epistemedeus/x402-data-gateway-skills/tree/ed336cc463409b29ddb38b0cc18bd24a1070ea78/packages/wire-conformance-census

## Post

On Friday, Dec 11, 2026, from 4:36:22 AM to 4:38:16 AM Pacific, we probed 2,546 live HTTPS endpoints drawn from public MCP, x402, MPP, and A2A catalogs.

| | Targets | HTTP | Pass | Warn | Fail | Unreachable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MCP | 1,200 | 1,169 | 21 | 0 | 1,148 | 31 |
| x402 | 800 | 786 | 198 | 10 | 578 | 14 |
| MPP | 141 | 137 | 4 | 0 | 133 | 4 |
| A2A | 405 | 393 | 38 | 0 | 355 | 12 |
| All | 2,546 | 2,485 | 261 | 10 | 2,214 | 61 |

2,214 of 2,546 failed, which is 87.0%. Of the 2,485 that returned HTTP, 261 passed (10.5%), 10 warned (0.4%), and 2,214 failed (89.1%). 61 attempts never returned HTTP (2.4%): 48 DNS, 6 TLS, 6 timeout, 1 blocked after DNS returned an address we refuse to dial. `not_attempted` is 0.

Failure codes, a target can carry more than one:

| Code | Count |
| --- | ---: |
| `sep2127_missing_canonical_server_card` | 1,112 |
| `sep2127_missing_ai_catalog` | 1,098 |
| `cors_missing_payment_required` | 395 |
| `a2a_invalid_or_missing_card` | 355 |
| `x402_header_overflow_8192` | 78 |
| `mcp_missing_readonly_hint` | 72 |
| `x402_header_over_6500` | 28 |
| `x402_missing_bazaar_extension` | 9 |

A second read the same morning, sealed 7:04:29 AM Pacific, walked the MCP registry's Dec 11 versions only: 1,812 versions, 962 distinct HTTPS hosts, 959 checked in 62.2 seconds. 154 served `ai-catalog.json` (140 at `specVersion` `1.0`, 8 at `0.9`, 6 other). 213 served canonical `/mcp/server-card`. 594 passed MCP `initialize`. 556 passed `tools/list`. 470 set `readOnlyHint` on every tool. 90 served an A2A agent card. 8 served an ERC-8004 registration file. Zero server cards in that set carried `specVersion`.

The census rows are CC0. They store a hash, the protocol, the verdict, the failure codes, and integer metrics. Hostnames are not in the file. The checker is one command:

```bash
node bin/wire-conformance-doctor.mjs check https://example.com/mcp --protocols mcp,x402,mpp,a2a,erc8004 --format text
```

Source: https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor

## First comment

Method.

Harvest, then a cap, then a probe. Every harvested row was attempted.

- MCP registry: 18 pages, 1,800 rows, 1,643 remote HTTPS endpoints, then 1,200 after a per-host cap.
- x402 bazaar: `pagination.total` 48,569, 140 pages, 2,800 items, 2,794 unique endpoints, then 800 strided across the catalog and capped per host.
- MPP: all 141 services.
- A2A: 1,761 origins seen, 405 card URLs probed.

1,200 + 800 + 141 + 405 = 2,546.

Each request used user agent `neomorphic-conformance-probe/1.0 (contact@neomorphic.io)`. Methods were GET, HEAD, and OPTIONS, plus MCP `initialize` for protocol `2025-11-25`, and `tools/list` when initialize succeeded. The probe sends no payment and calls no tool. Redirects are manual, at most two hops, and an HTTPS to HTTP downgrade is rejected. DNS answers are checked before the socket opens.

What "pass" means, by protocol:

- MCP: initialize succeeded and the failure list is empty. A canonical server card is HTTP 200 `application/mcp-server-card+json` with schema, name, remotes, a quoted ETag, and `Access-Control-Allow-Origin: *`. `/.well-known/ai-catalog.json` is HTTP 200 with `specVersion` and `entries`. Every tool has boolean `annotations.readOnlyHint`. A legacy `/.well-known/mcp/server-card.json` is recorded and does not fail a target by itself.
- x402: HTTP 402, a payment header that decodes as base64 JSON or raw JSON, `extensions.bazaar` present, `Access-Control-Allow-Origin` present, `payment-required` listed in `Access-Control-Expose-Headers` (compared case-insensitively), value bytes at or under 6,500, header block at or under 8,192. The 6,501 to 8,192 band is a warning when the rest of the shape passes. That warning is the 10 warns in the table. The other 18 in that band miss another condition and are fails. Both groups carry `x402_header_over_6500`.
- MPP: HTTP 402, `WWW-Authenticate` scheme `Payment`, plus CORS exposing `WWW-Authenticate` and `Payment-Receipt`.
- A2A: HTTP 200 JSON with `name`, `url` or `supportedInterfaces`, and a `skills` array.

x402 detail on the 786 HTTP responses: 648 were 402. 198 of those 402s were header-ready (30.6%). 647 payment headers decoded: 541 at or under 6,500 value bytes (83.6%), 28 in the 6,501 to 8,192 band (4.3%), 78 over 8,192 value bytes or over the header block (12.1%). 395 of 648 HTTP 402 responses miss ACAO or an expose list that includes `payment-required` (61.0%). 9 decoded 402 payloads have no bazaar extension.

MCP detail on 1,200 targets: initialize accepted 450, protocol `2025-11-25` matched 353, canonical card HTTP 200 on 172, canonical card fully ok on 57, AI catalog HTTP 200 on 155, catalog fully ok on 71, legacy card HTTP 200 on 263. `tools/list` returned 4,548 tools across 404 endpoints. 3,827 have the hint (84.1%) and 721 do not (15.9%).

The registry pulse is a different cut. It keeps one probe per origin. 1,255 HTTPS remotes collapsed to 962 hosts (293 duplicates removed, 225 query strings dropped, 18 template placeholders skipped). 959 checked, 3 unreachable (2 DNS, 1 timeout). Wall clock 62,222 ms. It reads catalogs at `0.9` and `1.0`. Entry `displayName` is optional. Server cards are read with no `specVersion` field, and none of the cards that answered had one.

The predecessor public index, fetched before this run, was artifact `2026-12-03-v4` with 386 measured rows. This run's artifact is `2026-12-11-v5-candidate`.

Repro for the rows and the checksums, Node 22:

```bash
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills
git checkout ed336cc463409b29ddb38b0cc18bd24a1070ea78
cd packages/wire-conformance-census
node scripts/verify.mjs
```

`data/dec11-live-census.json` is CC0. Code under `src/` is MIT. The hash is the first 16 hex characters of SHA-256 over a fixed prefix plus origin plus pathname. Emails, wallet strings, and URLs are rejected in the public file.

One target, after you have the doctor tree `4303326618ddee47e0bef38468d51fa0a00d4f98`:

```bash
node bin/wire-conformance-doctor.mjs check "$URL" \
  --protocols mcp,x402,mpp,a2a,erc8004 \
  --format json
```

Exit 0 on pass. Exit 0 on warn unless `--fail-on warn`. Exit 1 on fail or unreachable. Exit 2 when the arguments are not usable. `patch --framework express|hono|fastify|nextjs|cloudflare|vercel|nginx --codes <code>` prints a drop-in. Replace the example host, payee, amount, and network with the server's own terms.
