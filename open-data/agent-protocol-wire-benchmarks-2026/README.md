# Agent protocol wire benchmarks, 11 December 2026

Four read-only measurements from 11 December 2026, fused into one citable dataset. License: [CC0 1.0](LICENSE-CC0) or [MIT](LICENSE-MIT). Use either.

Cite the lab at <https://neomorphic.io/lab/> and the companion notes at <https://samedaydesk.com/>.

```bibtex
@misc{neomorphic2026agentprotocolwire,
  title        = {Agent Protocol Wire Benchmarks, 11 December 2026},
  author       = {{Neomorphic}},
  year         = {2026},
  howpublished = {\url{https://neomorphic.io/lab/}},
  note         = {CC0-1.0 or MIT. Companion notes at \url{https://samedaydesk.com/}}
}
```

This folder does not re-probe the network. `scripts/validate-dataset.mjs` checks that the JSON, CSV, and Context7 files agree with each other.

## Studies

The four samples overlap. Adding their attempt rows gives 3,738 probe attempts. That sum is not a unique host count.

| Study | When (UTC) | What was attempted | Headline |
| --- | --- | ---: | --- |
| Wire census | 12:36:22 to 12:38:16 | 2,546 targets | 261 pass, 10 warn, 2,214 fail, 61 unreachable |
| MCP registry pulse | generated 15:04:29 | 962 HTTPS hosts | 1,812 registry versions updated that day |
| ChatGPT plugin preflight | 15:12:21 to 15:12:39 | 120 HTTPS hosts | 61 scanner-unreachable, 33 pre-dispatch blocks, 8 bidi or control |
| ERC-8004 wire | sealed 14:31:37 | 110 HTTPS probes, 104 checked | Registry reported 2,590,732 agents, 0 validators; mean score 25 |

The prior public index at <https://api.neomorphic.io/api/lab/v1/conformance-index> returned HTTP 200 for artifact `2026-12-03-v4` with 386 rows.

## Wire census

Sample, not the full catalogs. MCP registry: 18 pages, 1,800 rows, 1,643 remote HTTPS endpoints, 1,200 probed after a per-host cap. Coinbase Bazaar: `pagination.total` 48,569, 140 pages, 2,800 items, 2,794 unique endpoints, 800 probed. Tempo MPP: 141 services, 141 routes. A2A: 1,761 origins seen, 405 card URLs probed. 1,200 + 800 + 141 + 405 = 2,546.

| Counter | Count |
| --- | ---: |
| harvested | 2546 |
| attempted | 2546 |
| protocol checked | 2485 |
| pass | 261 |
| warn | 10 |
| fail | 2214 |
| unreachable | 61 |

Of 2,485 checked responses, 10.5% passed, 0.4% warned, and 89.1% failed. 61 of 2,546 attempts never returned HTTP (2.4%). Unreachable splits as 1 SSRF block, 48 DNS misses, 6 TLS failures, and 6 timeouts.

| Protocol | Targets | HTTP | Pass | Warn | Fail | Unreachable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| x402 | 800 | 786 | 198 | 10 | 578 | 14 |
| mcp | 1200 | 1169 | 21 | 0 | 1148 | 31 |
| mpp | 141 | 137 | 4 | 0 | 133 | 4 |
| a2a | 405 | 393 | 38 | 0 | 355 | 12 |

x402: 648 of 786 HTTP responses were 402. 198 of those 402s were header-ready (30.6%). Ready means HTTP 402, a payment header present, valid base64 or raw JSON, a bazaar extension, `Access-Control-Allow-Origin`, `payment-required` exposed, value bytes at most 6,500, and a header block at most 8,192. 647 payment headers decoded: 541 at most 6,500 value bytes (83.6%), 28 in the 6,501-8,192 band (4.3%), and 78 overflowing 8,192 value bytes or the header block (12.1%). The 10 warnings are the 6,501-8,192 responses that otherwise match the pass shape. The other 18 in that band miss another condition. 395 of 648 HTTP 402 responses miss CORS allow-origin or an expose list containing `payment-required` (61.0%). 9 decoded 402 payloads have no bazaar extension.

MCP, out of 1,200 targets: initialize accepted 450, protocol version `2025-11-25` matched 353, canonical server card HTTP 200 on 172 (fully ok on 57), `/.well-known/ai-catalog.json` HTTP 200 on 155 (fully ok on 71), legacy `/.well-known/mcp/server-card.json` HTTP 200 on 263. A pass needs initialize success and an empty failure list. `tools/list` returned 4,548 tools across 404 endpoints: 3,827 had the hint (84.1%) and 721 did not (15.9%). Fully ok on a canonical card means media type, schema, name, remotes, an ETag, and `Access-Control-Allow-Origin: *`.

MPP: 17 of 137 HTTP responses were 402, and 16 of those used a `WWW-Authenticate` scheme token of `Payment`. 4 targets passed, which also requires the CORS expose list to contain `WWW-Authenticate` and `Payment-Receipt`.

A2A: 38 of 405 agent-card requests passed. 355 failed with `a2a_invalid_or_missing_card`.

## MCP registry pulse

Every one of the 1,812 registry versions in this pull was updated on 11 December, across 19 pages. 1,255 HTTPS remotes collapsed to 962 distinct hosts (293 duplicates). 18 template placeholders were skipped and 225 query strings were dropped. 1,255 = 962 + 293. 959 hosts answered and 3 did not (2 DNS, 1 timeout).

| Adoption check | Hosts |
| --- | ---: |
| `ai-catalog.json` found | 154 |
| specVersion 0.9 | 8 |
| specVersion 1.0 | 140 |
| specVersion other | 6 |
| canonical server card HTTP 200 | 213 |
| legacy server card HTTP 200 | 186 |
| server card carried specVersion | 0 |
| MCP initialize ok | 594 |
| MCP tools/list ok | 556 |
| every tool had readOnlyHint | 470 |
| A2A agent card HTTP 200 | 90 |
| ERC-8004 registration HTTP 200 | 8 |

154 = 8 + 140 + 6. A separate newest-first A2A agents feed reported `registry_total` 2,383. Page 1 already ended before 11 December. 2 agents had `createdAt` on that day. 24 newest HTTPS cards were probed and all 24 returned JSON 200. That 2,383 is not the ERC-8004 agent total below.

## ChatGPT plugin preflight

Registry window `updated_since=2026-12-11T00:00:00Z`. Inventory: 2 pages, 200 versions, 185 HTTPS remotes, 13 collapsed, 2 template placeholders skipped, 25 command MCP definitions seen. 172 harvested hosts = 120 attempted + 52 not attempted. 185 = 172 + 13. All 120 attempts returned HTTP.

Finding codes are host counts and can overlap.

| Code | Hosts |
| --- | ---: |
| `chatgpt_bidi_or_control_char` | 8 |
| `chatgpt_command_mcp_detected` | 0 |
| `chatgpt_scanner_unreachable` | 61 |
| `chatgpt_oauth_review_gap` | 5 |
| `chatgpt_predispatch_safety_block` | 33 |
| `sep2127_reader` | 13 |

`initialize_ok` 61. `tools_list_ok` 60. Catalog reads: specVersion 0.9 on 1 host, 1.0 on 12, other on 2. The 25 command definitions were counted in the harvest and were not probed as HTTPS hosts, which is why the probed-host command code is 0.

## ERC-8004

Stats document: HTTP 200, 21,113 bytes, `Date: Fri, 11 Dec 2026 14:28:37 GMT`, sha256 `35f1e6762633304df640ba22f03b8fc6bc7bce2e01a4fde81c059d279b83674f`.

| Registry field | Count |
| --- | ---: |
| agents | 2590732 |
| feedbacks | 5593165 |
| validators | 0 |
| validations | 0 |
| chains | 60 |
| protocol mcp | 56600 |
| protocol a2a | 1708141 |
| protocol unknown | 825990 |

The three protocol counters sum to 2,590,731, which is 1 below the reported agent total. Both figures are stored as reported.

List harvest: 6 pages, 300 rows. 246 harvested = 110 attempted + 136 not attempted, and every skip was a host cap. 110 = 104 checked + 6 timeouts. Checked scores sum to 2,634, minimum 0, maximum 64. The rounded mean is 25.

## Data dictionary

`data/dec11-unified-summary.json` is the source of the counts. Each study has its own funnel. `protocol_checked` means an HTTP response arrived and the read-only checks finished. It is not a pass count.

`data/failure-taxonomy.csv` lists the wire-census failure codes, the preflight finding codes, the catalog specVersion split, and the ERC-8004 validator and score rows. Codes overlap, so they do not sum to the fail count.

`context7.json` is the Context7 index for this directory.

## Check

From the repository root:

```bash
node open-data/agent-protocol-wire-benchmarks-2026/scripts/validate-dataset.mjs
```
