---
title: What 2,546 live agent endpoints and 1,812 Dec 11 MCP registry versions returned
published: false
tags: mcp, http, api, webdev
canonical_url: https://github.com/epistemedeus/x402-data-gateway-skills/tree/ed336cc463409b29ddb38b0cc18bd24a1070ea78/packages/wire-conformance-census
---

# What 2,546 live agent endpoints and 1,812 Dec 11 MCP registry versions returned

Two reads, same morning, different populations. The first is a mixed-protocol sample. The second is every distinct HTTPS host behind the MCP registry versions updated on Dec 11, 2026.

## Census, 4:36 AM Pacific

Started `2026-12-11T12:36:22.431Z`. Finished probing `2026-12-11T12:38:16.201Z`. 2,546 harvested, 2,546 attempted, 0 not attempted.

| Protocol | Targets | HTTP | Pass | Warn | Fail | Unreachable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MCP | 1,200 | 1,169 | 21 | 0 | 1,148 | 31 |
| x402 | 800 | 786 | 198 | 10 | 578 | 14 |
| MPP | 141 | 137 | 4 | 0 | 133 | 4 |
| A2A | 405 | 393 | 38 | 0 | 355 | 12 |
| All | 2,546 | 2,485 | 261 | 10 | 2,214 | 61 |

2,214 / 2,546 = 87.0% fail. Of the 2,485 HTTP responses, 10.5% passed, 0.4% warned, 89.1% failed. 61 of 2,546 never returned HTTP (2.4%): 48 DNS, 6 TLS, 6 timeout, 1 SSRF block after DNS. The blocked address is not stored.

How the 2,546 were chosen:

- MCP registry: 18 pages, 1,800 rows, 1,643 remote HTTPS endpoints, then 1,200 after a per-host cap.
- x402 bazaar: `pagination.total` 48,569, 2,794 unique endpoints, 800 strided and capped per host.
- MPP: all 141 services.
- A2A: 405 card URLs from 1,761 origins seen.

User agent: `neomorphic-conformance-probe/1.0 (contact@neomorphic.io)`. GET, HEAD, OPTIONS, MCP `initialize` for protocol version `2025-11-25`, and `tools/list` when initialize succeeded. No payment. No tool call. Manual redirects, two hops max. An HTTPS to HTTP downgrade is rejected.

### MCP

21 of 1,200 passed. A pass needs initialize success and an empty failure list.

| Measure | Of 1,200 |
| --- | ---: |
| initialize accepted | 450 |
| protocol `2025-11-25` | 353 |
| canonical server card HTTP 200 | 172 |
| canonical card fully ok | 57 |
| `/.well-known/ai-catalog.json` HTTP 200 | 155 |
| catalog fully ok | 71 |
| legacy server card HTTP 200 | 263 |

`tools/list` returned 4,548 tools across 404 endpoints. 3,827 have boolean `readOnlyHint` (84.1%). 721 do not (15.9%). A missing hint is failure code `mcp_missing_readonly_hint` on 72 targets. Clients that follow the December 2026 custom MCP rule treat a missing hint as a write.

A legacy card is recorded and does not fail a target by itself.

### x402

648 of 786 HTTP responses were 402. 198 of those 402s were header-ready (30.6%). Ready means: 402, a payment header, valid base64 or raw JSON, `extensions.bazaar`, `Access-Control-Allow-Origin`, `payment-required` exposed, value bytes at most 6,500, header block at most 8,192.

647 headers decoded. 541 were at or under 6,500 value bytes (83.6%). 28 were in 6,501 through 8,192 (4.3%). 78 overflowed 8,192 value bytes or the header block (12.1%). The 10 warnings are the targets in the 6,501 to 8,192 band that otherwise match the pass shape. The other 18 in that band miss another condition and fail. 395 of 648 HTTP 402s miss ACAO or the expose list (61.0%). 9 decoded 402 payloads have no bazaar extension.

The expose token is matched with `toLowerCase()`, so `PAYMENT-REQUIRED` and `payment-required` are the same token.

### MPP and A2A

17 of 137 MPP HTTP responses were 402. 16 carried `WWW-Authenticate` scheme `Payment`. 4 passed, which also requires the expose list to contain `WWW-Authenticate` and `Payment-Receipt`.

38 of 405 A2A card requests passed: HTTP 200 JSON with `name`, `url` or `supportedInterfaces`, and a `skills` array. 355 failed with `a2a_invalid_or_missing_card`.

### Failure codes

| Code | Observed |
| --- | ---: |
| `sep2127_missing_canonical_server_card` | 1,112 |
| `sep2127_missing_ai_catalog` | 1,098 |
| `cors_missing_payment_required` | 395 |
| `a2a_invalid_or_missing_card` | 355 |
| `x402_header_overflow_8192` | 78 |
| `mcp_missing_readonly_hint` | 72 |
| `x402_header_over_6500` | 28 |
| `x402_missing_bazaar_extension` | 9 |

The public file stores a 16-hex SHA-256 prefix, the protocol, the verdict, the codes, and integers. The predecessor index at `https://api.neomorphic.io/api/lab/v1/conformance-index` was artifact `2026-12-03-v4`, HTTP 200, 386 rows. This run is artifact `2026-12-11-v5-candidate`.

```bash
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills
git checkout ed336cc463409b29ddb38b0cc18bd24a1070ea78
cd packages/wire-conformance-census
node scripts/verify.mjs
```

`data/` and `schema/` are CC0-1.0. `src/` is MIT.

## Registry pulse, 7:04 AM Pacific

Sealed `2026-12-11T15:04:29.836Z`. Wall clock 62,222 ms. Package tree `bb5de879cf0007d0d577abc10c58ff0eb5f95fb7`.

| Counter | Value |
| --- | ---: |
| Dec 11 registry versions | 1,812 |
| Registry pages | 19 |
| HTTPS remotes | 1,255 |
| Remotes collapsed to one host | 293 |
| Query strings dropped | 225 |
| Template placeholders skipped | 18 |
| Distinct HTTPS hosts | 962 |
| Checked | 959 |
| Unreachable | 3 |

1,255 = 962 + 293. Unreachable is 2 DNS and 1 timeout. One probe session per origin.

| Adoption | Value |
| --- | ---: |
| `ai-catalog.json` found | 154 |
| catalog `specVersion` `1.0` | 140 |
| catalog `specVersion` `0.9` | 8 |
| catalog spec other | 6 |
| canonical `/mcp/server-card` HTTP 200 | 213 |
| legacy server card HTTP 200 | 186 |
| server card has `specVersion` | 0 |
| MCP `initialize` ok | 594 |
| `tools/list` ok | 556 |
| every tool has `readOnlyHint` | 470 |
| A2A `agent-card.json` HTTP 200 | 90 |
| ERC-8004 `agent-registration.json` HTTP 200 | 8 |

154 = 8 + 140 + 6. Initialize is ahead of discovery documents: 594 hosts completed `initialize`, 213 served the canonical card, 154 served a catalog. A server that answers `initialize` and skips the well-known documents is the common shape today.

The public A2A registry reported 2,383 agents during this read. The newest page held 2 rows with `createdAt` on Dec 11. 24 newest HTTPS cards were probed. All 24 returned JSON HTTP 200.

```bash
git checkout bb5de879cf0007d0d577abc10c58ff0eb5f95fb7
cd packages/mcp-registry-pulse
node bin/mcp-registry-pulse.mjs pulse
node bin/mcp-registry-pulse.mjs verify
```

## One command against your own URL

```bash
git checkout 4303326618ddee47e0bef38468d51fa0a00d4f98
cd packages/wire-conformance-doctor
node bin/wire-conformance-doctor.mjs check https://example.com/mcp \
  --protocols mcp,x402,mpp,a2a,erc8004 \
  --format text
```

Exit 0 on pass, exit 0 on warn unless `--fail-on warn`, exit 1 on fail or unreachable. The doctor does not call target tools and does not send a payment. A closed-loop test covers 17 failure codes: boot a failing server, assert the code, boot the Express, Cloudflare, and Vercel patches, assert pass.

Catalog and card, the shape the census patch emits:

```nginx
location = /.well-known/ai-catalog.json {
  default_type application/ai-catalog+json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header ETag '"catalog-v1"' always;
  return 200 '{"specVersion":"0.9","host":{"displayName":"Replace Me"},"entries":[{"identifier":"urn:air:example.invalid:mcp:replace-me","type":"application/mcp-server-card+json","url":"https://example.invalid/mcp/server-card"}]}';
}
```

Replace `example.invalid` and the display name. The matching server card omits `specVersion`, uses `application/mcp-server-card+json`, and sends ETag `"card-v1"`.

Check it:

```bash
curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 \
  -H "Accept: application/ai-catalog+json, application/json" \
  "$ORIGIN/.well-known/ai-catalog.json"
```

SameDayDesk will put the customer-facing line up for $249: https://buy.stripe.com/9B6bJ2gwyaHJ899h2WeZ20I

contact@neomorphic.io
