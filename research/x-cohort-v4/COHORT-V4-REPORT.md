# X / Ecosystem Cohort v4

posted: false

Contact: contact@neomorphic.io

## Answer

Lane A, from bytes fetched in this run:

- Third-party commercial pages with registerTool in a fetched script: 0.
- Fetched scripts with window.toolManager, including laso.finance: 0.
- laso.finance bundle registerTool count: 6. The homepage HTML count is 0. The hit is in https://laso.finance/assets/index-B2YoPWlD.js.
- Live MPP manifests at HTTP 200: 4. Unpaid MPP GETs at HTTP 402: 2.
- Live UCP profiles at HTTP 200: 5. Checkout was not called.
- Verified receipts at or above 10 USD: 0.

docs.laso.finance is the same operator as laso.finance. Its docs bundle contains registerTool. It is not counted as a third party.

## Frame

Philosophy Section 10a. Lane A, Validated Core, is what the wire and the official documents support building now. Lane B, Open Possibilities, is a lab item for the next day or two. A missing paid receipt does not drop a Lane B item. Tier 3 counts are not copied into the verifier as facts.

Research method: x-twitter-agentic-research v1.7. This run did not call X. x_posts_used_as_counts is 0. User-Agent: x402-commons-batch18-readonly/1.0 (unpaid GET; contact@neomorphic.io). Header: X-Pilot-QA: 1. HTTP/1.1. Redirects were not followed. paid is false. tools_call_sent is 0. JavaScript was not executed. No tool was registered by this client.

Script discovery reads three layers. Inline script bodies are counted apart from the page. Same-origin external scripts are fetched up to 8, preferring type=module, .mjs, and names that look like index, main, or app. Bundled chunk URLs named by those scripts are fetched up to 6. Markup counts are the page after script bodies are removed. A markup hit is prose or an HTML example. A fetched-script hit is a byte a browser would download. The raw Bikeshed file and the raw ERC markdown are spec text, not a page split into script and markup.

The three WebMCP surfaces are document.modelContext, removed navigator.modelContext, and flag-gated window.toolManager.

## Lane A

### A1. Laso is the control, and the call is in the bundle

Unpaid GET https://laso.finance/ returned HTTP 200. page registerTool is 0. Markup contains document.modelContext and navigator.modelContext once each. Fetched https://laso.finance/assets/index-B2YoPWlD.js returned HTTP 200, 1420510 bytes, with document.modelContext 3, navigator.modelContext 3, registerTool 6, and window.toolManager 0. Six same-origin chunks were fetched and each of those four strings was 0. https://laso.finance/for-llms serves the same bundle. https://docs.laso.finance/guides/webmcp returned HTTP 200. Its markup contains registerTool 2. The fetched Mintlify bundle contains document.modelContext 1 and registerTool 1, and window.toolManager 0. That host is Laso's docs.

### A2. Commercial pages in this sample

These unpaid GETs returned registerTool 0 and window.toolManager 0 in the page, in the inline scripts, in the fetched scripts, and in the fetched chunks:

- https://www.browserbase.com/ HTTP 200, 66 inline scripts, 8 external scripts, 4 chunks.
- https://www.skyvern.com/ HTTP 200, 3 inline scripts, 8 external scripts, 6 chunks.
- https://www.hyperbrowser.ai/ HTTP 200, 6 inline scripts, 8 external scripts, 3 chunks.
- https://steel.dev/ HTTP 200, 12 inline scripts, 8 external scripts, 6 chunks.
- https://www.firecrawl.dev/ HTTP 200, 5 inline scripts, 8 external scripts, 4 chunks.
- https://anchorbrowser.io/ HTTP 200, 35 inline scripts, 0 external scripts.
- https://www.yutori.com/ HTTP 308 to https://yutori.com/. The redirect was not followed. Body 15 bytes.

A zero inside an 8 script cap and a 6 chunk cap is the fetched set. It is not a claim about every file on those hosts.

### A3. Spec and Chrome docs

Unpaid GET https://raw.githubusercontent.com/webmachinelearning/webmcp/main/index.bs returned HTTP 200. document.modelContext 17. registerTool 18. navigator.modelContext 0. window.toolManager 0. toolManager 0.

https://webmachinelearning.github.io/webmcp/ returned HTTP 200. registerTool appears 3 times in inline script and 28 times in markup. window.toolManager is 0.

https://developer.chrome.com/docs/ai/webmcp/updates returned HTTP 200. The strings are in markup: document.modelContext 13, navigator.modelContext 6, registerTool 24, window.toolManager 0. They are not in a fetched script.

https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools returned HTTP 200. Markup holds document.modelContext 13, navigator.modelContext 1, and registerTool 17. window.toolManager is 0.

### A4. MPP

Unpaid GET https://mpp.dev/api/services returned HTTP 200. The JSON has keys services and version. The services array in that response has length 143. That length is the fetched array. It is not a pagination.total.

Unpaid GET https://mpp.dev/.well-known/mpp.json returned HTTP 404.

Unpaid GET https://agents.tomba.io/.well-known/mpp.json returned HTTP 200, 2994 bytes, SHA-256 dd47eab00622c1785187f145d52a0a009186f6414c3c308d59c38f73f401cb30, full_response_header_bytes 813. The endpoints object has 19 keys. The keys name GET paths.

A separate unpaid GET of https://agents.tomba.io/email-count returned HTTP 402. Body 2790 bytes, SHA-256 4bd0488a12bad9cea45e3b2c391ef2a1454100327bdacadd9421d61ba9d35a78, full_response_header_bytes 1636. raw_payment_required_line_bytes is absent. The WWW-Authenticate scheme is Payment. The header value was not copied. The body payment.amount is 0.00312 and payment.currency is USDC. That is a challenge price. It is not a receipt. It is not a verified payment at or above 10 USD.

A separate unpaid GET of https://agents.tomba.io/domain-search returned HTTP 402. Body 2798 bytes, SHA-256 de01eebd70e1862fc5224a1bdaf05c7596048bba9bccbc60c0ee74e4f098bc2f, full_response_header_bytes 1646. payment.amount is 0.00312 USDC. The header value was not copied.

Unpaid GET https://tako.com/.well-known/mpp.json returned HTTP 200, 4894 bytes, SHA-256 718f6af87f6562d3cbf3fb63ba515a151f4daaa6de8bd4de23ecab19e7cec9ca. version 1.0. 10 endpoints: 7 POST and 3 GET. payment_methods are tempo, stripe, and tempo-session.

Unpaid GET https://tako.com/api/mpp/v1/reports/status returned HTTP 401. Body 232 bytes, SHA-256 ce4398a2c5b6593a9bb463199d86b0666b5b702f52db4fc9fc062560fd337df4, full_response_header_bytes 1105. No PAYMENT-REQUIRED line. No Authorization header was sent. The problem code is receipt_required. The problem detail was not copied. No receipt was presented.

Unpaid GET https://app.findable.sh/.well-known/mpp.json returned HTTP 308 with Location https://findable.sh/.well-known/mpp.json. The redirect was not followed. A separate GET of that Location URL returned HTTP 200, 680 bytes, SHA-256 c838be9c30c296f3bbde39857362a0d051d365e996b9a7e3a8180c42416883fd, full_response_header_bytes 573. protocol mpp. version 1. The challenge object declares http_status 402, header WWW-Authenticate, and scheme Payment. payment_methods are stripe-acp, tempo, razorpay. listing_providers are demo. The demo echo URL was not called.

These well-known MPP URLs returned HTTP 404: serper.mpp.tempo.xyz, firecrawl.mpp.tempo.xyz, goflightlabs.mpp.tempo.xyz, kicksdb.mpp.tempo.xyz, api.aisa.one, livecheck.fly.dev, laso.finance, and api.apex-db.org.

The services catalog's first service URL, https://aisa.one, was fetched once. It returned HTTP 200 HTML. payment_required is false. That homepage is not an MPP challenge.

### A5. UCP

Unpaid GET of /.well-known/ucp:

- https://www.ikea.com/.well-known/ucp HTTP 200, version 2026-04-08, 2719 bytes. The profile text names checkout. Checkout was not called.
- https://www.chewy.com/.well-known/ucp HTTP 200, version 2026-01-23, 3290 bytes. Checkout was not called.
- https://www.glossier.com/.well-known/ucp HTTP 200, version 2026-08-25, 6494 bytes. Checkout was not called.
- https://www.allbirds.com/.well-known/ucp HTTP 200, version 2026-08-25, 6485 bytes. Checkout was not called.
- https://www.sezane.com/.well-known/ucp HTTP 200, version 2026-01-23, 691 bytes. Checkout was not called.
- https://www.target.com/.well-known/ucp HTTP 404.
- https://www.walmart.com/.well-known/ucp HTTP 404.
- https://www.arhaus.com/.well-known/ucp HTTP 430, 5250 bytes. No profile JSON.

services on the HTTP 200 profiles is a JSON object. This run did not walk it into a checkout.

### A6. Receipts and the bazaar page

Unpaid GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=5&offset=3000 returned HTTP 200. Body 146517 bytes. SHA-256 9053ba2dc70ebbf9ed5bcbedf3ec041166239077340822cefb57fba32fb1c76f. The request asked for limit 5. pagination.limit, pagination.offset, and pagination.total in the JSON are source_claim. pagination.total is 93007. quality is source_claim. Keys observed: l30DaysTotalCalls, l30DaysUniquePayers, lastCalledAt. quality values were not copied. values_copied is false. Payer and call fields were not treated as receipts and were not multiplied by a price.

Verified receipts at or above 10 USD: 0.

## Lane B

### B1. window.toolManager

The Bikeshed source count is 0. The Laso bundle count is 0. The Chrome pages in this sample have 0. https://webmcp.salnikov.no/appendix-f-possible-upcoming-changes.html returned HTTP 200 with window.toolManager 2 in markup and registerTool 1 in markup. No fetched script on that page contains either string. That page is a book appendix about a possible change. It is not a production registration. Lane B keeps the flag-gated surface open. Lane A does not count it as shipped.

### B2. ERC-8004

Unpaid GET https://eips.ethereum.org/EIPS/eip-8004 returned HTTP 200, 74013 bytes. The HTML contains registration-v1 and proofOfPayment. toolManager is 0.

Unpaid GET https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md returned HTTP 200, 24470 bytes. The same two strings are present. toolManager is 0.

Unpaid GET https://www.8004.org/ returned HTTP 200, 1885 bytes, SHA-256 d4abecbe1f8fa546cdd78bc7b1133d6ceef3e5a1b2957d9291b0e9dc92e1f836. The title is 8004 - Trustless Autonomous Agents on Open Protocols. The HTML does not contain registration-v1.

Unpaid GET https://8004scan.io/ returned HTTP 200, 284073 bytes. The HTML contains registration-v1. proofOfPayment was not found in that body. toolManager is 0.

Unpaid GET https://scan.8004.org/ failed with curl exit 6, Could not resolve host. No status code is claimed.

No transaction was sent. No registry call was made. These reads do not add a receipt.

### B3. The fourth Marketplace slug

Unpaid GET https://github.com/marketplace/actions/webmcp-lint returned HTTP 404. The packaging checklist is docs/marketplace-webmcp-lint-v2/PACKAGING-CHECKLIST.md. This cohort does not publish it.

## Probes

Full rows, including body SHA-256, are in cohort-v4-cards.json. The table is the index.

| status | family | role | layer | registerTool script | window.toolManager script | url |
| --- | --- | --- | --- | --- | --- | --- |
| 200 | webmcp | spec_or_docs | fetched_script | 3 | 0 | https://webmachinelearning.github.io/webmcp/ |
| 200 | webmcp | spec_or_docs | markup | 0 | 0 | https://developer.chrome.com/docs/ai/webmcp/updates |
| 200 | webmcp | spec_or_docs | markup | 0 | 0 | https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools |
| 200 | webmcp | spec_or_docs | markup | 0 | 0 | https://webmcp.salnikov.no/appendix-f-possible-upcoming-changes.html |
| 200 | webmcp | commercial | none | 0 | 0 | https://www.browserbase.com/ |
| 200 | webmcp | commercial | none | 0 | 0 | https://www.skyvern.com/ |
| 200 | webmcp | commercial | none | 0 | 0 | https://www.hyperbrowser.ai/ |
| 200 | webmcp | known_control | fetched_script | 6 | 0 | https://laso.finance/ |
| 200 | webmcp | known_control | fetched_script | 6 | 0 | https://laso.finance/for-llms |
| 308 | webmcp | commercial | none | 0 | 0 | https://www.yutori.com/ |
| 200 | spec | spec_or_docs | spec_text | 0 | 0 | https://raw.githubusercontent.com/webmachinelearning/webmcp/main/index.bs |
| 200 | mpp | mpp | json | 0 | 0 | https://mpp.dev/api/services |
| 200 | webmcp | commercial | none | 0 | 0 | https://steel.dev/ |
| 200 | mpp | mpp | json | 0 | 0 | https://agents.tomba.io/.well-known/mpp.json |
| 200 | mpp | mpp | json | 0 | 0 | https://tako.com/.well-known/mpp.json |
| 200 | webmcp | commercial | none | 0 | 0 | https://anchorbrowser.io/ |
| 308 | mpp | mpp | none | 0 | 0 | https://app.findable.sh/.well-known/mpp.json |
| 200 | webmcp | commercial | none | 0 | 0 | https://www.firecrawl.dev/ |
| 404 | mpp | mpp | none | 0 | 0 | https://serper.mpp.tempo.xyz/.well-known/mpp.json |
| 404 | mpp | mpp | none | 0 | 0 | https://firecrawl.mpp.tempo.xyz/.well-known/mpp.json |
| 200 | webmcp | known_control | fetched_script | 1 | 0 | https://docs.laso.finance/guides/webmcp |
| 200 | ucp | ucp | json | 0 | 0 | https://www.ikea.com/.well-known/ucp |
| 404 | mpp | mpp | none | 0 | 0 | https://goflightlabs.mpp.tempo.xyz/.well-known/mpp.json |
| 404 | mpp | mpp | none | 0 | 0 | https://kicksdb.mpp.tempo.xyz/.well-known/mpp.json |
| 200 | ucp | ucp | json | 0 | 0 | https://www.chewy.com/.well-known/ucp |
| 404 | mpp | mpp | none | 0 | 0 | https://api.aisa.one/.well-known/mpp.json |
| 200 | ucp | ucp | json | 0 | 0 | https://www.glossier.com/.well-known/ucp |
| 200 | ucp | ucp | json | 0 | 0 | https://www.allbirds.com/.well-known/ucp |
| 430 | ucp | ucp | none | 0 | 0 | https://www.arhaus.com/.well-known/ucp |
| 404 | ucp | ucp | none | 0 | 0 | https://www.target.com/.well-known/ucp |
| 200 | erc8004 | spec_or_docs | none | 0 | 0 | https://eips.ethereum.org/EIPS/eip-8004 |
| 200 | erc8004 | spec_or_docs | spec_text | 0 | 0 | https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md |
| None | erc8004 | erc8004 | transport_error | 0 | 0 | https://scan.8004.org/ |
| 200 | erc8004 | erc8004 | none | 0 | 0 | https://www.8004.org/ |
| 200 | ucp | ucp | json | 0 | 0 | https://www.sezane.com/.well-known/ucp |
| 404 | ucp | ucp | json | 0 | 0 | https://www.walmart.com/.well-known/ucp |
| 404 | mpp | mpp | none | 0 | 0 | https://mpp.dev/.well-known/mpp.json |
| 200 | bazaar | bazaar | json | 0 | 0 | https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=5&offset=3000 |
| 200 | erc8004 | erc8004 | none | 0 | 0 | https://8004scan.io/ |
| 200 | mpp-follow | mpp-follow | none | 0 | 0 | https://aisa.one |
| 404 | mpp | mpp | none | 0 | 0 | https://livecheck.fly.dev/.well-known/mpp.json |
| 404 | mpp | known_control | json | 0 | 0 | https://laso.finance/.well-known/mpp.json |
| 404 | mpp | mpp | none | 0 | 0 | https://api.apex-db.org/.well-known/mpp.json |
| 402 | mpp | mpp | json | 0 | 0 | https://agents.tomba.io/email-count |
| 402 | mpp | mpp | json | 0 | 0 | https://agents.tomba.io/domain-search |
| 401 | mpp | mpp | json | 0 | 0 | https://tako.com/api/mpp/v1/reports/status |
| 200 | mpp | mpp | json | 0 | 0 | https://findable.sh/.well-known/mpp.json |

Verified receipts at or above 10 USD: 0. paid is false. tools_call_sent is 0. posted is false.
