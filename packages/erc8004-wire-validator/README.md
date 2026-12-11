# ERC-8004 wire validator

Deterministic read-only checks for an ERC-8004 registration file and the wire surfaces it declares. The package is MIT or CC0-1.0. Runtime dependencies: none. Node.js 22 or newer.

Contact: contact@neomorphic.io

## Commands

```bash
node bin/erc8004-wire-validator.mjs validate https://example.com/.well-known/agent-registration.json
node bin/erc8004-wire-validator.mjs encode-calldata input.json
node bin/erc8004-wire-validator.mjs verify-receipt bundle.json
node scripts/run-benchmark.mjs
node scripts/verify.mjs
```

`validate` prints `receiptBytes`, `receiptJson`, `responseHash`, and `calldata`. `responseHash` is Ethereum Keccak-256 of the exact UTF-8 receipt bytes. That hash is not a field inside those bytes.

`encode-calldata` returns unsigned ABI calldata for `validationResponse(bytes32,uint8,string,bytes32,string)`. `broadcast` is false. `unsigned` is true. `to` is null unless `--registry` is set to a contract address. The command holds no private key and sends no transaction.

`verify-receipt` checks `keccak256(receiptBytes)` against `responseHash`.

## Score

The score is an integer from 0 through 100.

| Check | Points |
| --- | ---: |
| Registration type `eip-8004#registration-v1` | 8 |
| Registration name | 4 |
| Registration services | 4 |
| Registrations array | 4 |
| AI Catalog document | 4 |
| AI Catalog `specVersion` `0.9` | 6 |
| `host.displayName` when `host` is present | 4 |
| Catalog entries | 6 |
| MCP server card | 6 |
| Server card omits `specVersion` | 6 |
| Every tool `readOnlyHint` is true | 8 |
| `payment-required` value at most 6500 bytes | 8 |
| x402 bazaar object | 6 |
| CORS exposes `payment-required` | 6 |
| MPP `Payment` challenge | 6 |
| CORS exposes `www-authenticate` | 4 |
| A2A card | 6 |
| A2A URL uses HTTPS | 4 |

Catalog `specVersion` `1.0` does not pass. An MCP server card that carries `specVersion` does not pass that check. A catalog entry needs `identifier`, `type`, and exactly one of `url` or `data`.

## Benchmark

`scripts/run-benchmark.mjs` reads the public ERC-8004 agent index with GET, then probes HTTPS agent URIs. Probes use GET, HEAD, OPTIONS, and the MCP methods `initialize` and `tools/list`. The sealed file `data/dec11-erc8004-benchmark.json` stores sha256 agent hashes, scores, failure codes, and integer latencies.

Funnel identities:

- harvested = attempted + not_attempted
- attempted = checked + unreachable
- unreachable = ssrf_blocked + dns_unresolved + tls_failed + timeout + connect_failed + non_http_uri

`receipt.score` is the rounded mean of checked scores. Each receipt check `earned` value is the minimum earned by a checked agent. `response_hash` is Keccak-256 of the canonical receipt, stored outside that receipt.

## Keccak

`keccak256("")` is `0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470`. Padding uses the byte `0x01`. Node.js `sha3-256` uses `0x06` and does not match this function.
