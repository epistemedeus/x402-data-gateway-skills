# Show HN 3

posted: false

## Title

Show HN: 2.59M ERC-8004 agents, 0 validators, 104 wire-tested

## Target URL

https://github.com/epistemedeus/x402-data-gateway-skills/tree/84fd91862013c3256a35fd652b9fb271f4831b08/packages/erc8004-wire-validator

## Post

At 6:28:37 AM Pacific on Friday, Dec 11, 2026, the public ERC-8004 stats endpoint returned HTTP 200, 21,113 bytes. The body reported:

- agents: 2,590,732
- feedbacks: 5,593,165
- validators: 0
- validations: 0
- chains: 60
- protocol labels: mcp 56,600, a2a 1,708,141, unknown 825,990

We then wire-tested registration URLs from that index. Harvested 246, attempted 110, checked 104, unreachable 6 (all timeouts). The other 136 were skipped by a per-host cap. Wall clock 180.6 seconds. Sealed 6:31:37 AM Pacific.

Checked scores sum to 2,634. Minimum 0. Maximum 64. Rounded mean 25/100.

Full section passes out of 104 checked agents:

| Section | Full pass |
| --- | ---: |
| Registration file | 64 |
| A2A card | 43 |
| x402 | 8 |
| MCP | 2 |
| SEP-2127 catalog | 1 |
| MPP | 0 |

A full pass means every check in that section. Partial credit is why the mean is 25 and the max is 64, while MPP is 0 for 0.

The validator is deterministic and read-only. `validationResponse` calldata is unsigned. `broadcast` is false. It holds no private key.

Same morning, a separate probe of 959 Dec 11 MCP registry hosts found 8 serving `/.well-known/agent-registration.json`. The on-chain count and the live wire are different numbers. Both are from Dec 11.

## First comment

Score, out of 100. Each row is the points for that check. The sealed receipt stores the minimum earned on each check across the 104, which is why every receipt line is 0 even though the mean is 25. The mean is `round(2634 / 104)`.

| Check | Points |
| --- | ---: |
| Registration type `eip-8004#registration-v1` | 8 |
| Registration name | 4 |
| Registration services | 4 |
| Registrations array | 4 |
| AI catalog document | 4 |
| AI catalog `specVersion` `0.9` | 6 |
| `host.displayName` when `host` is present | 4 |
| Catalog entries | 6 |
| MCP server card | 6 |
| Server card omits `specVersion` | 6 |
| Every tool `readOnlyHint` is true | 8 |
| `payment-required` value at most 6,500 bytes | 8 |
| x402 bazaar object | 6 |
| CORS exposes `payment-required` | 6 |
| MPP `Payment` challenge | 6 |
| CORS exposes `www-authenticate` | 4 |
| A2A card | 6 |
| A2A URL uses HTTPS | 4 |

Catalog `specVersion` `1.0` does not earn the spec-version points. A server card that carries `specVersion` misses that check. A catalog entry needs `identifier`, `type`, and exactly one of `url` or `data`.

Failure codes on the 104 (overlapping):

| Code | Count |
| --- | ---: |
| `sep2127_missing_ai_catalog` | 99 |
| `sep2127_missing_canonical_server_card` | 93 |
| `x402_missing_bazaar_extension` | 91 |
| `x402_missing_payment_required` | 88 |
| `cors_missing_payment_required` | 80 |
| `mcp_missing_readonly_hint` | 68 |
| `a2a_invalid_or_missing_card` | 61 |
| `a2a_transport` | 61 |
| `registration_registrations` | 39 |
| `registration_services` | 31 |
| `registration_name` | 26 |
| `registration_type` | 26 |
| `mcp_readonly_hint_false` | 13 |
| `sep2127_spec_version` | 4 |
| `sep2127_entries` | 3 |
| `x402_header_over_6500` | 1 |
| `mpp_missing_challenge` | 104 |
| `mpp_missing_expose` | 104 |

Probes were GET, HEAD, OPTIONS, plus MCP `initialize` and `tools/list`. HTTPS only. Latency on the checked set: p50 1,558 ms, p95 4,609 ms, max 8,884 ms.

`responseHash` is Keccak-256 of the exact UTF-8 receipt bytes, stored outside the receipt. Padding uses the byte `0x01`. Node's `sha3-256` uses `0x06` and does not match. Empty-string Keccak-256 is `0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470`. The sealed receipt hash for this benchmark, also outside the body, is `443b86651297e10bedd0871ad15fbb05ce1623e807f82e68c548809d482b9bad`.

`encode-calldata` returns unsigned ABI calldata for `validationResponse(bytes32,uint8,string,bytes32,string)`. `to` is null unless you pass `--registry`. The command sends no transaction.

Repro, Node 22:

```bash
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills
git checkout 84fd91862013c3256a35fd652b9fb271f4831b08
cd packages/erc8004-wire-validator
node scripts/verify.mjs
node bin/erc8004-wire-validator.mjs validate \
  https://example.com/.well-known/agent-registration.json
```

`data/dec11-erc8004-benchmark.json` stores agent hashes, scores, failure codes, and latencies. The public file has no raw URL.
