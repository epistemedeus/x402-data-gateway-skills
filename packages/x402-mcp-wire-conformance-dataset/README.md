# x402, MCP, and MPP wire conformance dataset

Anonymized measurements of three wire limits that decide whether a machine client can finish an HTTP 402:

- the `PAYMENT-REQUIRED` value, the field line, and the whole response header block
- the CORS expose list a browser needs before it can read that header
- the Final SEP-2127 server-card paths, next to the legacy card path that already answers

The same directory records public registry counts taken on 11 Dec 2026: ERC-8004 validators, MPP services, and x402 Bazaar resources.

## License

| Path | License |
| --- | --- |
| `data/`, `schema/`, `SHA256SUMS.json` | CC0-1.0 (`LICENSE-CC0`) |
| `scripts/`, `test/` | MIT (`LICENSE-MIT`) |

`package.json` uses the SPDX expression `(MIT OR CC0-1.0)`. The split above is the dedication: the measurements are CC0-1.0, and the verifier is MIT.

## Verify

Node.js 22.

```bash
npm test
```

`npm test` checks every JSON file against its schema, recomputes `SHA256SUMS.json`, rejects personal data and 17 field names inside `data/`, and checks that `npm pack --dry-run` ships only the public files.

```bash
node scripts/verify.mjs
```

That command reruns the schema, hash, and record checks.

## Files

| File | What it records |
| --- | --- |
| `data/header-bytes.json` | Value, line, and header-block cohorts, plus five gateway routes measured on 11 Dec 2026 |
| `data/cors-expose.json` | Expose-header omission counts and the five header names |
| `data/sep-2127-migration.json` | Canonical `<mcp-url>/server-card`, `/.well-known/ai-catalog.json`, and the legacy card path |
| `data/cross-protocol-benchmark.json` | ERC-8004, MPP, Bazaar, the MCP registry, and the conformance index aggregate |

Host names of other operators are not in the cohort rows. The five hosts in the server-card file are the hosts that were checked on 11 Dec 2026.

## Header budget

Count three lengths.

- **Value.** Bytes of the `PAYMENT-REQUIRED` field after the colon, with one leading space removed when it is present.
- **Line.** `PAYMENT-REQUIRED: <value>` plus CRLF. That is the value plus 20 bytes.
- **Block.** The status line, every field line, and the blank line that ends the headers.

The safe budget is 6,500 bytes, applied to the value and to the line. A value of 6,500 bytes is a line of 6,520 bytes, which is over that budget and still under the 8,190 byte field-line fail point. The value that keeps both the value and the line at or under 6,500 is 6,480 bytes.

The header block fails at 8,192 bytes even when the value is smaller. On 11 Dec 2026 the five gateway routes were inside both limits: values 4,608 to 4,924, blocks 6,142 to 6,437, with `extensions.bazaar` present.

A block under 8,192 also fits the Node 22.24.0 default `http.maxHeaderSize` of 16,384. Nginx `large_client_header_buffers` still defaults to `4 8k`, and `proxy_buffer_size` defaults to one memory page (4k or 8k). Those are the buffers that drop the header.

## Registry snapshot, 11 Dec 2026

| Registry | Count |
| --- | --- |
| ERC-8004 validators | 0 |
| MPP services | 141 |
| x402 Bazaar resources | 48,532 |

The Bazaar total is the resources page at 2026-12-11T10:56:18Z. An earlier read the same morning was 48,528. The conformance index artifact is `2026-12-03-v4` (386 entries), refetched the same day at 2026-12-11T11:16:26Z.

## Field names the records reject

`data/` has no email address, no IP address, no wallet address, and no checkout URL. Object keys and string values also reject these names: `ip`, `email`, `phone`, `wallet`, `payer`, `payTo`, `fromAddress`, `toAddress`, `source_ips`, `creation_ip`, `user_agent`, `raw_query`, `kya_sub`, `kya_hid`, `traceparent`, `nonce`, `userId`.

Contact: contact@neomorphic.io
