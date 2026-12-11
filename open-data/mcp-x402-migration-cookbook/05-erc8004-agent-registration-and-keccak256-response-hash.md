# ERC-8004 registration and Keccak-256 response hash

Queries this page answers: Ethereum Keccak-256 padding `0x01`, NIST SHA3-256 padding `0x06`, `X-ERC8004-Response-Hash`, `ValidationRegistryUpgradeable` six-function ABI.

Hash the bytes you send. Put the digest in a header. The registry stats on 11 December 2026 reported validators and validations at zero, so a response that claims an on-chain validation it cannot show is easy to spot.

## Keccak-256 is not SHA3-256

Ethereum Keccak-256 uses padding byte `0x01`. NIST SHA3-256 uses padding byte `0x06`. Node's `crypto.createHash("sha3-256")` is the NIST function. It will not match an on-chain `keccak256`.

| Input | Keccak-256 (`0x01`) | SHA3-256 (`0x06`) |
| --- | --- | --- |
| empty string | `c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470` | (different) |
| `abc` | `4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45` | `3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532` |
| `The quick brown fox jumps over the lazy dog` | `4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15` | (different) |

Any implementation you ship has to match the Keccak column and miss the SHA3 column on `abc`. Compare digests as lowercase hex.

## Hash outside the body

`X-ERC8004-Response-Hash` is the Keccak-256 of the exact response bytes, prefixed with `0x`. It is not a JSON field. If you add the hash to the object and then stringify, the hash is of a different document.

```js
export function writeHashedJson(res, document, keccak256Hex) {
  const body = JSON.stringify(document);
  const hash = keccak256Hex(Buffer.from(body, "utf8"));
  res.status(200);
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("X-ERC8004-Response-Hash", `0x${hash}`);
  res.setHeader("Access-Control-Expose-Headers", "X-ERC8004-Response-Hash");
  res.end(body);
}
```

`keccak256Hex` returns 64 lowercase hex characters and does not include the `0x` prefix. Expose the header or a browser page cannot read it. Pre-pay HTTP 400 responses that are not the registration document stay ordinary JSON and omit the header.

The bytes under the hash are the bytes on the wire. Do not hash a pretty-printed copy, and do not re-serialize after setting the header.

## ValidationRegistryUpgradeable

Six calls. Selectors are the first four bytes of Keccak-256 of the canonical signature, which is the same `0x01` hash as above.

| Call | Selector |
| --- | --- |
| `validationRequest(address,uint256,string,bytes32)` | `0xaaf400c4` |
| `validationResponse(bytes32,uint8,string,bytes32,string)` | `0x3d659a96` |
| `getValidationStatus(bytes32)` | `0xff2febfc` |
| `getSummary(uint256,address[],string)` | `0x1b7cabd6` |
| `getAgentValidations(uint256)` | `0x8d5d0c2d` |
| `getValidatorRequests(address)` | `0x4bf3158c` |

Build the calldata from those selectors. A read path sets no broadcast and no private key. Pass the registry address only when the caller has one. If you do not have a registry address, leave `to` empty and return the encoded call for the caller to send.

`getSummary` takes the agent id, the validator address list, and a tag string. `validationResponse` takes the request hash, a `uint8` score, a URI, a response hash, and a tag.

## What the registry reported on 11 December 2026

Stats document: HTTP 200, 21,113 bytes, `Date: Fri, 11 Dec 2026 14:28:37 GMT`, sha256 `35f1e6762633304df640ba22f03b8fc6bc7bce2e01a4fde81c059d279b83674f`.

| Field | Value |
| --- | ---: |
| agents | 2590732 |
| feedbacks | 5593165 |
| validators | 0 |
| validations | 0 |
| chains | 60 |

Protocol counters on that document: mcp 56,600, a2a 1,708,141, unknown 825,990. Those three sum to 2,590,731, one below the agent total. Store them as reported.

A read-only check of 104 hosts the same morning scored a sum of 2,634, minimum 0, maximum 64, rounded mean 25. 6 further probes timed out. 136 harvested rows were skipped by a per-host cap. With `validators` and `validations` at 0, `onchain_validator_active` is false unless you have just observed a transaction the stats document does not list yet. Say so. An empty `registrations` array is an honest document.

The response hash lets a caller prove you served this JSON. It does not create a validation the registry does not have.

Counts: `../agent-protocol-wire-benchmarks-2026/data/dec11-unified-summary.json`.

Further reading: <https://neomorphic.io/lab/> and <https://samedaydesk.com/>.
