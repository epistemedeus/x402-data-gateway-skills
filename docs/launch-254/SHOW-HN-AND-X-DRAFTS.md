# Show HN and X drafts

Contact: contact@neomorphic.io

Status: ready to approve. Not posted. This file performs no network write. Figures are Tier 1 rows from `conformance-index/INDEX-2026-12-03-V3.md` at `6a50a86bed7e06c4ef07ff98d68a2a075200b091` and `experiments/cold-agent-funnel-v3/BASELINE-V3-20261203.md` at `52eedb8f8717c0ecf6b91557068e232990b586c2`.

## Show HN title

Show HN: 254 agent endpoints probed, 87.5% of x402 APIs fail unpaid wire checks

## Opening paragraphs

### Paragraph 1

On 2026-12-03 an unpaid probe used GET, HEAD, and OPTIONS only. No payment was sent and no POST was sent. The three saved runs report retained targets, including transport failures without an HTTP status. Dead hosts filtered in the v3 run: 0. The target counts are 140, 186, and 254. The runs observed HTTP status on 139, 185, and 253 targets respectively. The v3 probe started at 2026-12-03T06:15:59Z and finished at 2026-12-03T06:16:23Z. On 254 targets the verdicts are PASS 50 (19.7%), WARN 95 (37.4%), and FAIL 109 (42.9%).

### Paragraph 2

The v3 x402 row is 88 targets, 10 PASS, 1 WARN, and 77 FAIL, which is 87.5% FAIL. Among 82 live HTTP 402 x402 endpoints, 76 (92.7%) have extensions.bazaar with both an info object and a schema object inside the PAYMENT-REQUIRED header. A 402 body does not count, and that percentage does not change PASS, WARN, or FAIL. MCP is 79 targets and 74 WARN (93.7%). A2A is 61 targets and 16 FAIL (26.2%). Storefronts are 26 targets and 12 FAIL (46.2%). The unpaid x402 check is `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json <URL>`. The v3 index names eight MIT actions: a2a-card-lint, acp-feed-lint, agent-storefront-lint, mcp-registry-lint, mcp-wire-check, x402-bazaar-check, x402-cors-and-tags-check, and x402-wire-watch. x402-bazaar-check reads the unpaid 402 header and does not settle a payment. That action directory was absent at the historical source pin 0c310e8d859ba4e35f5c376c1c8a602bedd95b0e.

### Paragraph 3

Cold-Agent Funnel v3, run 2026-12-03T06:00:49Z to 2026-12-03T06:01:22Z, scored our own pages. Friction moved p1 66->16, p3 12->0, p4 48->8, and p6 26->6. p6 was 26 in v1, 12 in v2, and 6 in v3. p5 moved 6->8 and p10 moved 0->8. A v3 score is not a rescore of the v2 hop list. Static Lab `https://neomorphic.io/lab/conformance-index/` returned HTTP 200, 24518 bytes. The House API `https://api.neomorphic.io/api/lab/v1/conformance-index` returned HTTP 404, 444 bytes. Static receipt verifier returned HTTP 200, 24793 bytes. The House API receipt verifier returned HTTP 404, 440 bytes. Static status was not copied onto either House API row. The funnel names deploy reference neomorphic-io PR 572 and records that the run did not fetch that PR. The 254-endpoint table is the v3 index file, finished later at 2026-12-03T06:16:23Z. It is not the House API body. Remediation contact: contact@neomorphic.io.

## X thread

Status: not posted. Three posts. Each post is one block under its heading.

### Post 1

254 agent endpoints probed, unpaid GET/HEAD/OPTIONS, finished 2026-12-03T06:16:23Z. HTTP status observed on 253 targets. x402: 88 live, 77 FAIL (87.5%). bazaar header: 76 of 82 HTTP 402 (92.7%). A 402 body does not count.

### Post 2

MCP: 79 probed, 74 WARN (93.7%). A2A: 61 targets, 16 FAIL (26.2%). Storefronts: 26 targets, 12 FAIL (46.2%). Eight MIT actions include x402-bazaar-check. Unpaid check: curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json URL

### Post 3

Funnel v3 on our pages: p1 66->16, p3 12->0, p4 48->8, p6 26->6. Same run: p5 6->8, p10 0->8. Static Lab conformance index HTTP 200. House API twin HTTP 404. Static status was not copied. Contact: contact@neomorphic.io

Contact: contact@neomorphic.io
