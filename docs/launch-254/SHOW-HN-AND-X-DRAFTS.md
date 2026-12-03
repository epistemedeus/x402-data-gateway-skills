# Show HN and X drafts

Contact: contact@neomorphic.io

posted=false

This file performs no network write and no directory submission. `live_production` figures below are unpaid reads on 2026-12-03. `file_on_main` figures are files at `eede53366aaac74778debcd6916e22c6db1dab08`. Full channel drafts, Dev.to, community notes, and the pre-post commands are in [the channel file](WEBMCP-FIRST-MOVER-AND-CHANNELS.md).

## Two counts

| Class | Where it lives | Count on this writing |
| --- | --- | ---: |
| live_production | [Lab page](https://neomorphic.io/lab/conformance-index/) and [API twin](https://api.neomorphic.io/api/lab/v1/conformance-index) `totals.measured` | 186 |
| file_on_main | [Index v3](../../conformance-index/INDEX-2026-12-03-V3.md) target rows | 254 |

Publish the posts in this file only after the live count gate equals 254. Until that gate passes, both drafts stay `posted=false`.

## file_on_main findings the posts may use

The v3 index finished at 2026-12-03T06:16:23Z. Methods were GET, HEAD, and OPTIONS. No payment was sent. Targets: 254. HTTP status observed on 253 targets. PASS 50 (19.7%), WARN 95 (37.4%), FAIL 109 (42.9%).

x402 is 88 targets, 10 PASS, 1 WARN, 77 FAIL, which is 87.5% FAIL. Live HTTP 402 x402 endpoints in that file: 82. `bazaar_header_ready`: 76 (92.7%). A 402 body does not count. A ready bazaar header does not change PASS, WARN, or FAIL.

[The WebMCP survey](../../research/erc8004-webmcp-v1/WEBMCP-SURVEY-2026-12-03.md) merged in pull request 65 records 0 executable `document.modelContext` calls and 0 executable `navigator.modelContext` calls across 30 pages (0/30). Main has nine MIT actions, including [webmcp-lint](../../actions/webmcp-lint/README.md). The copy-paste block is [the AGENTS.md snippet](AGENTS-MD-SNIPPET.md).

[Funnel v4](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md), merged in pull request 66, scores 10 personas. All 10 are under 15 friction. Five are at 0 friction: p3, p5, p6, p7, and p10.

## live_production readings that block the post

The unpaid catalog GET at 2026-12-03T08:41:36Z returned 305 object records. The four shard GETs at 2026-12-03T08:41:37Z each returned a body under 100000 bytes. The API twin returned HTTP 200 with `totals.measured` 186 and 186 entries. That body is the 186-target index. It is a different document from the 254-target file.

The unpaid seller GET on `agents.samedaydesk.com` returned `extensions.bazaar` with both an info object and a schema object. The raw `PAYMENT-REQUIRED` line was 4636 bytes, which is inside the 6500 byte pass band. Gateway #306 is the name of that live header. An unpaid `initialize` to `https://ein.llc/mcp` returned `protocolVersion` `2025-03-26` on the manifest transport `streamable-http`.

Probes that send `X-Pilot-QA: 1` stay in the record. This file states no revenue figure, and it does not move those probes outside agent traffic or outside customer revenue.

## Show HN title

Show HN: 87.5% of 88 probed x402 APIs fail unpaid wire checks

show_hn_posted=false

## Show HN body

The committed index records 254 agent endpoints, probed with unpaid GET, HEAD, and OPTIONS, finished 2026-12-03T06:16:23Z. x402: 88 targets, 77 FAIL (87.5%). Among 82 HTTP 402 x402 endpoints, 76 (92.7%) have extensions.bazaar info and schema inside the PAYMENT-REQUIRED header. A 402 body does not count, and that ready flag does not change the FAIL.

A separate survey of the first 30 MCP Registry website URLs found 0 executable WebMCP registrations (0/30). The same main tree has nine MIT GitHub Actions, including webmcp-lint, plus a 15-line AGENTS.md checklist.

Cold-agent funnel v4 on our own pages: 10 of 10 personas under 15 friction, and 5 of 10 at 0 friction.

Contact: contact@neomorphic.io

## X thread

x_thread_posted=false

Three posts. Each post is one block. Post them as one thread, once, after the live count gate prints 254.

### Post 1

254 endpoints in the committed unpaid index, finished 2026-12-03T06:16:23Z. x402 FAIL 77 of 88 (87.5%). bazaar header ready 76 of 82 HTTP 402 (92.7%). A ready bazaar header is a separate column from PASS.

### Post 2

WebMCP on the first 30 MCP Registry sites: 0 executable document.modelContext calls (0/30). Nine MIT actions on main, including webmcp-lint. The checklist is the AGENTS.md snippet in the repo.

### Post 3

Live Commons catalog on 2026-12-03: 305 units and 4 shards under 100000 bytes. Seller header on agents.samedaydesk.com: extensions.bazaar, 4636 bytes, inside 6500. ein.llc/mcp initialize returned 2025-03-26 on Streamable HTTP. The live lab count I read was 186, so this stays a draft until that live count is 254. Contact: contact@neomorphic.io

Contact: contact@neomorphic.io
