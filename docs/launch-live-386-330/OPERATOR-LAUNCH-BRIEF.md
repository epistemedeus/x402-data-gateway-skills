# Operator launch brief, live 386 and live 330

posted: false

Contact: contact@neomorphic.io

paid: false

tools_call_sent: 0

verified_receipts_at_or_above_10_usd: 0

external_posts: 0

show_hn_posted: false

x_thread_posted: false

This file posts nothing. Every live figure below comes from an unpaid HTTP/1.1 GET in this run. User-Agent: x402-commons-batch19-readonly/1.0 (unpaid GET; contact@neomorphic.io). Header: X-Pilot-QA: 1. Redirects were not followed. No payment header was sent. No tools/call was sent.

Probes that send X-Pilot-QA: 1 stay inside the agent traffic record and inside the customer revenue record. This file states no revenue total.

`live_production` is a response this run fetched from a public host. A file in this repository is not live until that same GET returns it. Batch 19 sets publish to false.

## Live conformance index

live_production GET https://api.neomorphic.io/api/lab/v1/conformance-index returned HTTP/1.1 200 OK. Body bytes 28254. SHA-256 427ba79595a98b4c1e6d778906a242cf7cb8a0293744e8b4d0a892d00375b297. Header block bytes 479.

The JSON schema is neomorphic.lab.conformance-index.v1. artifact is 2026-12-03-v4. indexDate is 2026-12-03. generatedAt is 2026-12-03T08:46:20Z. contact is contact@neomorphic.io. httpStatusObserved is 383. liveHttp is 383.

totals.measured is 386. totals.pass is 117. totals.warn is 112. totals.fail is 157. totals.unmeasured is 0.

byProtocol on that same body:

| protocol | measured | pass | warn | fail | status |
| --- | ---: | ---: | ---: | ---: | --- |
| x402 | 139 | 24 | 1 | 114 | FAIL |
| mcp | 117 | 30 | 82 | 5 | FAIL |
| a2a | 95 | 63 | 6 | 26 | FAIL |
| storefront | 35 | 0 | 23 | 12 | FAIL |

x402FailPercent is 82. That field is the integer on the body. The fraction in the same body is 114 fail of 139 measured.

bazaarHeaderReady.http402 is 133. ready is 127. notReady is 6. percent is 95.5. A JSON body is not an input to that ready count.

mcpInitialize.accepted is 38. protocolVersion is 2025-03-26. method is Streamable HTTP POST initialize. toolsCallSent is 0. paid is false.

webmcpDetected.fetched is 100. liveHttp200 is 89. canonicalDocument is 2. deprecatedNavigator is 0. both is 5. absent is 82. unimplementedPercent is 92.1. This run uses those fields and does not add a separate commercial-page census.

The same body lists progression. The current row is artifact 2026-12-03-v4 with 386 targets. Earlier rows in that array are 2026-12-02 with 140 targets, 2026-12-03 with 186 targets, and 2026-12-03-v3 with 254 targets. delta.beforeTargets is 254. delta.afterTargets is 386. delta.addedTargets is 132. Those earlier rows are history inside the current document. They are not the current artifact.

## Live Commons catalog

live_production GET https://neomorphic.io/commons/units.json at 2026-12-03T12:18:55Z returned HTTP/1.1 200 OK, Content-Type application/json; charset=UTF-8. Last-Modified was Thu, 03 Dec 2026 11:56:36 GMT. Body bytes 1198203. SHA-256 62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3. The data array length is 330. A later GET in this run, at 2026-12-03T12:50:46Z, returned the same byte count, the same SHA-256, and the same 330 records.

research/commons-batch-18/batch-18-units.json holds 25 units that are not in that catalog. research/commons-batch-19/batch-19-units.json holds 25 further units that are not in that catalog and not in Batch 18. The file pipeline is 355 if Batch 18 is published, then 380 if Batch 19 is published after it. publish is false on Batch 19. Those 50 units are not part of the live 330.

## Lab actions and WebMCP

live_production GET https://neomorphic.io/lab/index.md returned HTTP/1.1 200 OK. Body bytes 12521. SHA-256 11b05edbf6cd9c5948f50a5323d1699a0b46ec83ee30e394b490f60463c94ee8. The MIT checks section names all nine actions: a2a-card-lint, mcp-wire-check, x402-cors-and-tags-check, x402-wire-watch, agent-storefront-lint, acp-feed-lint, mcp-registry-lint, x402-bazaar-check, and webmcp-lint.

live_production GET https://neomorphic.io/lab/webmcp-tools/ returned HTTP/1.1 200 OK. Body bytes 16136. SHA-256 c5d49c47b4100c7a1abad779d668f6cad40e2909a4a4cde29cd74e0c9473d695. document.modelContext occurs 5 times. registerTool occurs 5 times. navigator.modelContext occurs 0 times. The word proposed occurs 0 times. The page text says the laboratory page registers lab_status with document.modelContext.registerTool.

live_production GET https://neomorphic.io/lab/webmcp-tools/index.md returned HTTP/1.1 200 OK. Body bytes 1119. SHA-256 14560999eec867318fb35e74221addb81b29c3a01437bf8b95ccb88ffa94701c. It repeats the lab_status sentence. proposed occurs 0 times.

live_production GET https://neomorphic.io/lab/ returned HTTP/1.1 200 OK. Body bytes 25881. SHA-256 53c16ab7cfc16187e2c019051bf1e647d5444fed3b4f85e522146a8e006489a2. The page calls its registrar with document. The registrar returns unless modelContext is in that object and registerTool is a function. registerTool occurs 3 times. The tool names in the HTML are neomorphic_search_commons and neomorphic_lookup_conformance. The string lab_status occurs 0 times. The contiguous string document.modelContext occurs 0 times because the script reads the property from the object it was given. The word proposed occurs 7 times on this homepage, in other status stamps. proposed is absent on the webmcp-tools document and still present on the homepage.

live_production GET https://ein.llc/agents/capabilities returned HTTP/1.1 200 OK. Body bytes 83978. SHA-256 e1b8622f1b6795c7db9505a6b2e70277f7fd52aeda1143c5f2116ab06db7bcb3. That HTML contains registerTool 0 times. It loads https://ein.llc/_astro/capabilities.astro_astro_type_script_index_0_lang.4yJkA6m3.js. That script returned HTTP/1.1 200 OK. Body bytes 18217. SHA-256 637bf4976230079f2f99e289477feeab9689bf060787a3d722377ab1b0602dd1. The script calls its registrar with document. The registrar returns unless modelContext is in that object and registerTool is a function. registerTool occurs 2 times. window.toolManager occurs 0 times. This surface is EIN.LLC.

live_production GET https://samedaydesk.com/webmcp/samedaydesk.mjs returned HTTP/1.1 200 OK. Body bytes 2674. SHA-256 aa3ec65c9658f1fefd54a740b24c298a7983ad9b8243996313992d107f290e41. export function registerSameDayDeskWebMcp(page) returns unless modelContext is in page and registerTool is a function. The tool names are samedaydesk_check_seller_audit_requirements and samedaydesk_get_agent_discovery_routes. The contiguous string document.modelContext occurs 0 times. This surface is SameDayDesk.

Three pilot WebMCP surfaces still ship a modelContext registrar: https://neomorphic.io/lab/, the EIN.LLC capabilities script, and https://samedaydesk.com/webmcp/samedaydesk.mjs.

live_production GET https://laso.finance/ returned HTTP/1.1 200 OK. Body bytes 42163. SHA-256 e2b5b4c53ec5aee080e8e24c961a62d1753d99d1630358f96c89b719351f260e. The HTML names document.modelContext and navigator.modelContext once each. registerTool occurs 0 times in the HTML. The page loads https://laso.finance/assets/index-B2YoPWlD.js. That script returned HTTP/1.1 200 OK. Body bytes 1420510. SHA-256 45d3d6b99a30b7b05f8d5bec483706dfd3ac6d3c37dac1d75dabc6ca24d5636c. registerTool occurs 6 times. document.modelContext occurs 3 times. navigator.modelContext occurs 3 times. window.toolManager occurs 0 times. laso.finance is the third-party production bundle this run re-read. The conformance index webmcpDetected object does not name that host. This run did not probe a fresh commercial-page census beyond the index fields and the pages named here.

## Commercial expose remeasure

The merged commercial table dated 2026-12-03 lists Bazaar-ready HTTP 402 rows. This run re-GET every row whose Bazaar cell is yes. 60 rows were still HTTP 402 with bazaar info and bazaar schema in the PAYMENT-REQUIRED header. 0 of those 60 left that denominator. 42 of those 60 still omit payment-required from Access-Control-Expose-Headers. 42 of 60 is 70.0 percent. A wildcard star was not treated as a pass.

The eight brand rows were still silent fails: Apify https://agi.apify.com/protocols/x402/prepaid-tokens, Bitrefill https://api.bitrefill.com/x402/gift-cards/search, Bitrefill https://api.bitrefill.com/x402/invoice/pay, Brave Search https://search.agent.s.brave.app/res/v1/llm/context?q=rust, Brave Search https://search.agent.s.brave.app/res/v1/web/search?q=rust, CoinGecko https://pro-api.coingecko.com/api/v3/x402/onchain/search/pools, Massive https://agent.massive.com/v2/reference/news, and Massive https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers. That is 8 of 8.

The SameDayDesk pass URL is still a pass. GET https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com&requireBazaar=true&requiredPaths=decision%2Coffers&route=%2Fcommerce%2Fpayment-offer-preflight returned HTTP/1.1 402 Payment Required. raw_payment_required_line_bytes 4636. full_response_header_bytes 6421. Body bytes 12704. SHA-256 e38349e3ec0d9dead1bbf72f30e2ed760d39a413a16805203c86a4467d66c56d. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers names PAYMENT-REQUIRED and PAYMENT-RESPONSE. bazaar_header_ready is true. This surface is SameDayDesk.

## Marketplace, registry, and skills.sh

Four GitHub Marketplace action pages returned HTTP/1.1 200 OK. latestRelease.isPrerelease is false on each.

| page | bytes | SHA-256 | latestRelease tagName |
| --- | ---: | --- | --- |
| https://github.com/marketplace/actions/x402-cors-and-tags-check | 178972 | fe4a1547f1c6421fb439af548fe5e9f1937db230f661d3a1aa6cb3f7091dbf0e | v0.2.0 |
| https://github.com/marketplace/actions/a2a-card-lint | 165658 | f0b55a34b09375387c04602d7ea0c82f73cd51ec4d6ab14716b56a011cdc7b86 | v0.1.0 |
| https://github.com/marketplace/actions/mcp-wire-check | 169850 | 4755179faa4b994dbac662fa819bd16e0bfcf228e80de1f024f865fcdccc11d0 | v0.1.0 |
| https://github.com/marketplace/actions/webmcp-lint | 190151 | c7c2f58d3c93c308323758eb9f886def95d4b7aaa7e3808575953b29158fefc3 | v0.2.0 |

The x402-cors-and-tags-check page also lists tagName v0.1.0. The webmcp-lint page latestRelease is v0.2.0 with isPrerelease false.

Official MCP Registry searches with version=latest returned HTTP/1.1 200 OK. Each server isLatest is true and status is active.

| name | version | publishedAt | bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| io.github.epistemedeus/neomorphic-commons | 1.0.0 | 2026-12-03T10:41:42.619366Z | 766 | e1a8bef7bcf46b14855ac70fd8896e1503884bde01da07def85161e4c12f6754 |
| com.samedaydesk/task-evidence | 1.2.0 | 2026-10-10T11:03:41.415815Z | 777 | 7caa1871c805ae63a14db6116d46b3a0aae5db23ccbe7c880f8ab4274a48e284 |
| io.github.epistemedeus/ein-llc | 2026.11.24 | 2026-11-24T18:35:01.791824Z | 1567 | 1226e3ce174d80507afaf079302246efb5322364f862ccbca72b4dbbe0efec76 |

The registry title for com.samedaydesk/task-evidence is SameDayDesk agent tools. The registry title for io.github.epistemedeus/ein-llc is EIN.LLC: Form a US company. The registry title for io.github.epistemedeus/neomorphic-commons is Neomorphic Commons.

skills.sh download for the nine MIT-action skills returned HTTP/1.1 200 OK. Download HTTP 200 is not the same as a search hit.

| skill | bytes | SHA-256 |
| --- | ---: | --- |
| a2a-card-lint | 3564 | a7a7a601b6155e37840a654fca8e47ac11a9eb4bc2863f41d9c42286f5d3dc48 |
| acp-feed-lint | 3126 | 631c3ab4db94341db7508b14c4964c24142b044df42d034d7c5f0cff8dcb6109 |
| agent-storefront-lint | 3812 | b26b6c3459bc834694577d9f60e1f4185a0c1c34c0ce13a6510489acad385761 |
| mcp-registry-lint | 3383 | 22529f422d31da4e1d24da50ac34936e146922fcec97cc274120dc4d7b0df289 |
| mcp-wire-check | 3639 | 94ae19ebd19a0221a2bb0875956f8ac8e78397a79cd4eacbbfab7651970e2076 |
| webmcp-lint | 6568 | 1fcaaf424dd1f70e2c522f2f6ca3637855eb0d49ced56a3ad16a79fc79da7ffb |
| x402-bazaar-check | 3784 | ba1657c9b106ac381b02a1485b4b3bef2205f8e82bc00dccc36d6c0c2b3db9ee |
| x402-cors-and-tags-check | 3930 | 5685485b9ba1a514e1a118a6ed493e3426d46fdb8f6b975fca2c0cfdee8e2da8 |
| x402-wire-watch | 4018 | 2b51db60d04ffbd26c5b315efbd360ba1217a1ba3aa3341016d4d54dde1c506d |

Exact-name search count is 0 for a2a-card-lint, acp-feed-lint, agent-storefront-lint, mcp-registry-lint, mcp-wire-check, x402-bazaar-check, x402-cors-and-tags-check, and x402-wire-watch. https://skills.sh/api/search?q=a2a-card-lint returned HTTP/1.1 200 OK, body bytes 420, SHA-256 39bd8d55ea524916e03dfd612c0ab396c37dae6257c12be96793c29f1a28ace5, count 0.

https://skills.sh/api/search?q=webmcp-lint returned HTTP/1.1 200 OK, body bytes 751, SHA-256 7b772ae34434c6085be57fb253876d109fc024ea9b9cea736266e30174eff83d, count 2. The skill sources are arenukvern/mcp_flutter and upgrade-php/skillsdemarketing. Neither source is epistemedeus/x402-data-gateway-skills.

https://skills.sh/api/search?q=webmcp&owner=epistemedeus returned HTTP/1.1 200 OK, count 0, body bytes 414, SHA-256 a084d8447781ce35fa328eed454f597787301a90cc5f83bc6787e6806b6a2b29.

https://skills.sh/api/search?owner=epistemedeus returned HTTP/1.1 400 Bad Request, body bytes 47, SHA-256 4ab3359f9b88b244d15f713ecd380d3260d1268c45543f7fb31bf44949c8e378. The JSON error says the query must be at least 2 characters.

https://www.skills.sh/epistemedeus/x402-data-gateway-skills returned HTTP/1.1 200 OK, body bytes 69992, SHA-256 ca3d15c349e71593d1630f42f88c6f58347698269157570fc427050de7bffc33. Other skill names in the same repository returned HTTP 404 with a 21 byte body, SHA-256 d2dfdc9511fbeaa0701d1f8730f4989313b062ca1b61a2bd8bed8f4f5d654b5d. Download HTTP 200 for the nine action skills is not a claim about every skill name.

## Spec GETs used by Batch 19

https://ucp.dev/latest/specification/overview/ returned HTTP/1.1 200 OK, body bytes 568895, SHA-256 8b7633b9d427d4bf0c2a066b8c794e90740f6bdf318c793d1399e13b59df876d. The body contains the version token 2026-08-25. https://mpp.dev/protocol/challenges returned HTTP/1.1 200 OK, body bytes 163363, SHA-256 349bfe0b939ad98ed71361c290c0b1ef549b7f54e13dc2ebda0bad4a17a29aa9.

## Measurements

```json
{
  "label": "live_measurements",
  "catalog_records": 330,
  "catalog_bytes": 1198203,
  "catalog_sha256": "62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3",
  "index_artifact": "2026-12-03-v4",
  "index_bytes": 28254,
  "index_sha256": "427ba79595a98b4c1e6d778906a242cf7cb8a0293744e8b4d0a892d00375b297",
  "index_measured": 386,
  "index_pass": 117,
  "index_warn": 112,
  "index_fail": 157,
  "x402_fail": 114,
  "x402_measured": 139,
  "bazaar_http402": 133,
  "bazaar_ready": 127,
  "bazaar_percent": 95.5,
  "mcp_initialize_accepted": 38,
  "mcp_protocol_version": "2025-03-26",
  "webmcp_fetched": 100,
  "webmcp_live_http_200": 89,
  "webmcp_absent": 82,
  "commercial_ready": 60,
  "commercial_silent_fail": 42,
  "commercial_brand_ready": 8,
  "commercial_brand_silent_fail": 8,
  "action_skill_download_http_200": 9,
  "ein_script_sha256": "637bf4976230079f2f99e289477feeab9689bf060787a3d722377ab1b0602dd1",
  "sameday_mjs_sha256": "aa3ec65c9658f1fefd54a740b24c298a7983ad9b8243996313992d107f290e41",
  "laso_bundle_sha256": "45d3d6b99a30b7b05f8d5bec483706dfd3ac6d3c37dac1d75dabc6ca24d5636c"
}
```

Contact: contact@neomorphic.io
