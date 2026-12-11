---
title: 2,590,732 ERC-8004 agents, 0 validators, mean wire score 25
published: false
tags: ethereum, mcp, api, webdev
canonical_url: https://github.com/epistemedeus/x402-data-gateway-skills/tree/84fd91862013c3256a35fd652b9fb271f4831b08/packages/erc8004-wire-validator
---

# 2,590,732 ERC-8004 agents, 0 validators, mean wire score 25

The public ERC-8004 stats body we saved at Fri, 11 Dec 2026 14:28:37 GMT was HTTP 200, 21,113 bytes, SHA-256 `35f1e6762633304df640ba22f03b8fc6bc7bce2e01a4fde81c059d279b83674f`.

| Field | Value |
| --- | ---: |
| agents | 2,590,732 |
| feedbacks | 5,593,165 |
| validators | 0 |
| validations | 0 |
| chains | 60 |
| protocol label mcp | 56,600 |
| protocol label a2a | 1,708,141 |
| protocol label unknown | 825,990 |

The protocol labels are what that body reported. This note does not add them up into the agent total.

The validator leaderboard on an earlier read the same morning was `{"total":0,"limit":5,"offset":0,"items":[]}`. `/api/v1/validators` and `/api/v1/validations` were HTTP 404 on that read. Ranks 1 to 3 of the agent leaderboard used registration type `https://eips.ethereum.org/EIPS/eip-8004#registration-v1` and `x402Support: false`.

## What 104 checked agents scored

Read-only GET harvest, then GET, HEAD, OPTIONS, MCP `initialize`, and `tools/list`. Wall clock 180,584 ms. Sealed `2026-12-11T14:31:37.603Z`.

| Funnel | Count |
| --- | ---: |
| harvested | 246 |
| not attempted (per-host cap) | 136 |
| attempted | 110 |
| checked | 104 |
| unreachable (timeout) | 6 |

Score sum 2,634. Minimum 0. Maximum 64. Receipt score, the rounded mean, is 25. 2,634 / 104 = 25.33, which rounds to 25.

Full section passes. A full pass means every check in the section earned its points.

| Section | Full pass of 104 | Points summed across checked agents |
| --- | ---: | ---: |
| Registration file | 64 | 1,488 |
| A2A | 43 | 430 |
| x402 | 8 | 342 |
| MCP | 2 | 316 |
| SEP-2127 | 1 | 58 |
| MPP | 0 | 0 |

Registration files are the section that clears: 64 of 104 full passes. Full SEP-2127 passes: 1. Full MCP passes: 2. Full x402 passes: 8. Full MPP passes: 0. Overlapping failure codes: MPP challenge and MPP expose on all 104, AI catalog missing on 99, canonical server card missing on 93, payment header missing on 88, bazaar extension missing on 91, CORS for `payment-required` missing on 80, a tool missing `readOnlyHint` on 68, A2A card invalid on 61.

The sealed receipt's per-check `earned` values are the minimum across checked agents, so every line on that receipt is 0. That receipt is the floor. The mean is a different number. Both are in `data/dec11-erc8004-benchmark.json`.

## The 100 points

| Check | Points |
| --- | ---: |
| Registration type `eip-8004#registration-v1` | 8 |
| Registration name | 4 |
| Registration services | 4 |
| Registrations array | 4 |
| AI catalog document | 4 |
| AI catalog `specVersion` `0.9` | 6 |
| `host.displayName` when `host` is present | 4 |
| Catalog entries (`identifier`, `type`, and exactly one of `url` or `data`) | 6 |
| MCP server card | 6 |
| Server card omits `specVersion` | 6 |
| Every tool `readOnlyHint` is true | 8 |
| `payment-required` value at most 6,500 bytes | 8 |
| x402 bazaar object | 6 |
| CORS exposes `payment-required` | 6 |
| MPP `Payment` challenge | 6 |
| CORS exposes `www-authenticate` | 4 |
| A2A card | 6 |
| A2A URL is HTTPS | 4 |

Catalog `specVersion` `1.0` does not earn the 6 spec-version points. That is a writer rule on this scorer. A same-day registry pulse found 140 of 154 live catalogs on `1.0` and 8 on `0.9`, and 0 server cards carrying `specVersion`. If you are scoring the wire the way this package does, emit `0.9` on the catalog and omit `specVersion` on the card. If you are reading other people's catalogs, accept `0.9` and `1.0`.

Latency on the benchmark: p50 1,558 ms, p95 4,609 ms, max 8,884 ms.

## A registration file the scorer accepts

```json
{
  "type": "https://eips.ethereum.org/EIPS/eip-8004#registration-v1",
  "name": "Example",
  "services": [],
  "registrations": []
}
```

Keep a real `registrations` array when one is already minted. The scorer awards the 4 points for an array that is present. Deleting a minted entry to tidy the file drops the points and the on-chain link.

The response hash is Keccak-256 of the raw registration body when you send `X-ERC8004-Response-Hash`. All-zero hashes are rejected. Keccak padding uses `0x01`:

```text
keccak256("") = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470
```

Node's `sha3-256` uses `0x06` and will not verify this header. The benchmark receipt hash, stored outside the receipt body, is `443b86651297e10bedd0871ad15fbb05ce1623e807f82e68c548809d482b9bad`.

## Unsigned calldata

```bash
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills
git checkout 84fd91862013c3256a35fd652b9fb271f4831b08
cd packages/erc8004-wire-validator
node scripts/verify.mjs
node bin/erc8004-wire-validator.mjs validate \
  https://example.com/.well-known/agent-registration.json
node bin/erc8004-wire-validator.mjs encode-calldata input.json
```

`encode-calldata` returns ABI calldata for `validationResponse(bytes32,uint8,string,bytes32,string)`. `unsigned` is true. `broadcast` is false. `to` is null unless `--registry` is set. The process has no private key and sends no transaction.

## The other Dec 11 cut

Of 959 MCP hosts checked at 7:04 AM Pacific from 1,812 Dec 11 registry versions, 8 served `/.well-known/agent-registration.json`. 2,590,732 is the index. 8 is how many of those registry hosts published the file. 0 is the validator count on the index.

SameDayDesk, "One line for your customers' AI", $249: https://buy.stripe.com/9B6bJ2gwyaHJ899h2WeZ20I

contact@neomorphic.io
