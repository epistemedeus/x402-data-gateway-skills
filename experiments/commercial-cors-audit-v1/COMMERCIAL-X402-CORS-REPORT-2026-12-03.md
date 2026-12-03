# Commercial x402 browser and WebMCP CORS readiness

posted: false
observed_on: 2026-12-03
contact: contact@neomorphic.io
research_method: x-twitter-agentic-research v1.6
paid: false
tools_call: false
external_posts: 0
verified_receipts_at_or_above_10_usd: 0

**70.0 percent of Bazaar-ready commercial x402 APIs (42 of 60) silently fail in browser and WebMCP agents because Access-Control-Expose-Headers omits PAYMENT-REQUIRED.**

Denominator: live HTTP 402 rows whose PAYMENT-REQUIRED header contains bazaar info and bazaar schema as JSON objects. Numerator: those rows whose Access-Control-Expose-Headers omits PAYMENT-REQUIRED. A wildcard star does not expose that header. Manifest scores are not in this denominator. A listed_amount is the price in the header. It is not a paid receipt. Verified receipts at or above 10 USD: 0.

The verified PASS reference is the query-complete URL published by https://agents.samedaydesk.com/.well-known/x402. This run kept the seller-integrity-audit exampleUrl only when that published URL already included a query string. Selected URL: https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com&requireBazaar=true&requiredPaths=decision%2Coffers&route=%2Fcommerce%2Fpayment-offer-preflight. Live GET status: 402. HTTP version: HTTP/1.1. Bazaar info and schema in the header: yes. Access-Control-Expose-Headers names PAYMENT-REQUIRED: yes. Browser silent expose fail: no.

The MIT Action that checks this expose list is x402 CORS and tags check: https://github.com/epistemedeus/x402-data-gateway-skills/tree/main/actions/x402-cors-and-tags-check. The start note is https://samedaydesk.com/start.md.

Required brands in this run: Massive, Apify, Bitrefill, CoinGecko, and Brave Search. 8 of 8 Bazaar-ready endpoints on those brands omit PAYMENT-REQUIRED (100.0 percent).

CoinGecko returns HTTP 402 with bazaar info and schema, and Allow-Origin covers the probe. Access-Control-Expose-Headers is "link, per-page, total". That list omits PAYMENT-REQUIRED.

Silent fails whose Allow-Origin already covers https://example.com or a wildcard star: 4. On those APIs a cross-origin script can see the HTTP 402 and still cannot read PAYMENT-REQUIRED. Expose passes that omit Allow-Origin for the probe: 2. Those rows stay expose passes in the headline percent. A browser still needs an origin allow before it can read the header.

## Probe

- Methods: GET and OPTIONS. Request version: HTTP/1.1.
- User-Agent: NeomorphicCommercialCorsAudit/1.0 (contact@neomorphic.io)
- X-Pilot-QA: 1 on every request.
- Origin: https://example.com
- Accept-Encoding: identity.
- OPTIONS preflight sends Access-Control-Request-Method: GET and Access-Control-Request-Headers: payment-signature.
- No Payment-Signature header, no payment body, and no tools/call.
- These probes are synthetic QA. Count them as agent traffic. Do not count them as customer revenue.
- Index read only: conformance-index/index-2026-12-03-v4.json. SHA-256: 8d7ce318dbc60d46132df5806f43fc21838548388afa8e2dcd865a455a5331c6.
- Requests sent: 166. Payment headers sent: 0.

## Byte counts

raw_payment_required_line_bytes is the PAYMENT-REQUIRED header line as received, including its CRLF. When several lines share that name, the longest line is measured.

payment_required_value_bytes is the byte length after the colon, with one leading space removed when it is present.

full_response_header_bytes is the status line, every header line, and the blank line that ends the header block.

The bazaar check reads the PAYMENT-REQUIRED header value. A JSON body is not an input to bazaar_header_ready.

## Endpoints

| Vendor | GET | HTTP | Bazaar | Allow-Origin | Exposes PAYMENT-REQUIRED | Silent fail | Line | Value | Full header | OPTIONS | URL |
| --- | ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| SameDayDesk | 402 | HTTP/1.1 | yes | star | yes | no | 4636 | 4616 | 6416 | 204 | https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com&requireBazaar=true&requiredPaths=decision%2Coffers&route=%2Fcommerce%2Fpayment-offer-preflight |
| Agentalog | 402 | HTTP/1.1 | yes | star | yes | no | 5844 | 5824 | 7564 | 204 | https://agentalog.com/api/x402/check |
| API XPay | 402 | HTTP/1.1 | yes | example.com | yes | no | 2036 | 2016 | 3192 | 204 | https://www.api-xpay.com/x402/quote |
| Apify | 402 | HTTP/1.1 | yes | none | no | yes | 4452 | 4432 | 4701 | 200 | https://agi.apify.com/protocols/x402/prepaid-tokens |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 4188 | 4168 | 4418 | 200 | https://crypto.apitoll.cloud/v1/crypto/perps |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 3804 | 3784 | 4034 | 200 | https://crypto.apitoll.cloud/v1/crypto/price |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 3804 | 3784 | 4034 | 200 | https://crypto.apitoll.cloud/v1/crypto/price?coins=BTC%2CETH%2CSOL |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 5164 | 5144 | 5394 | 200 | https://crypto.apitoll.cloud/v1/crypto/yields?chain=Base&symbol=USDC&sort=apy&sustainable=true |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 4948 | 4928 | 5178 | 200 | https://edgar.apitoll.cloud/v1/edgar/filings |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 4948 | 4928 | 5178 | 200 | https://edgar.apitoll.cloud/v1/edgar/filings?ticker=AAPL&form=10-K&limit=1 |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 7012 | 6992 | 7242 | 200 | https://gas.apitoll.cloud/v1/base/gas |
| Apitoll | 402 | HTTP/1.1 | yes | none | no | yes | 8676 | 8656 | 8906 | 200 | https://news.apitoll.cloud/v1/cointelegraph/news |
| Asterpay | 402 | HTTP/1.1 | yes | star | yes | no | 8212 | 8192 | 10191 | 204 | https://x402.asterpay.io/v1/agent/deep-analysis/:address |
| Bitrefill | 402 | HTTP/1.1 | yes | none | no | yes | 5952 | 5932 | 6443 | 200 | https://api.bitrefill.com/x402/gift-cards/search |
| Bitrefill | 402 | HTTP/1.1 | yes | none | no | yes | 4640 | 4620 | 5105 | 402 | https://api.bitrefill.com/x402/invoice/pay |
| BlockchainIQ | 402 | HTTP/1.1 | yes | star | yes | no | 3440 | 3420 | 4283 | 204 | https://www.blockchainiq.co/api/x402/v1/brief |
| Blockrun | 402 | HTTP/1.1 | yes | none | no | yes | 2412 | 2392 | 7731 | 204 | https://blockrun.ai/api/v1/chat/completions |
| Brave Search | 402 | HTTP/1.1 | yes | none | no | yes | 3772 | 3752 | 3880 | 405 | https://search.agent.s.brave.app/res/v1/llm/context?q=rust |
| Brave Search | 402 | HTTP/1.1 | yes | none | no | yes | 3688 | 3668 | 3796 | 405 | https://search.agent.s.brave.app/res/v1/web/search?q=rust |
| CheapTokens | 402 | HTTP/1.1 | yes | none | no | yes | 4264 | 4244 | 11295 | 204 | https://cheaptokens.ai/api/buy |
| Clash of Coins | 402 | HTTP/1.1 | yes | none | yes | no | 2252 | 2232 | 4016 | 204 | https://x402.clashofcoins.com/shop/x402/buy |
| CoinGecko | 402 | HTTP/1.1 | yes | star | no | yes | 6664 | 6644 | 7797 | 200 | https://pro-api.coingecko.com/api/v3/x402/onchain/search/pools |
| Connskill | 402 | HTTP/1.1 | yes | star | yes | no | 4752 | 4732 | 5272 | 204 | https://agent.connskill.com/v1/ai-search-volume |
| Convert Guru | 402 | HTTP/1.1 | yes | star | yes | no | 8604 | 8584 | 10288 | 204 | https://convert.guru/api/x402/v1/detect-file-type |
| CrawlWitness | 402 | HTTP/1.1 | yes | none | no | yes | 7376 | 7356 | 7792 | 405 | https://api.crawlwitness.com/v1/can-use |
| Financial Datasets | 402 | HTTP/1.1 | yes | none | no | yes | 4032 | 4012 | 4894 | 200 | https://api.financialdatasets.ai/prices |
| Flashpoint | 402 | HTTP/1.1 | yes | none | no | yes | 5204 | 5184 | 5364 | 402 | https://api.flashpoint.ai/mcp |
| Geoprimitives | 402 | HTTP/1.1 | yes | none | no | yes | 12656 | 12636 | 13238 | 404 | https://api.geoprimitives.dev/v1/marine/depth |
| Glassnode | 402 | HTTP/1.1 | yes | none | no | yes | 2732 | 2712 | 3012 | 404 | https://x402.glassnode.com/v1/metrics/market/mvrv |
| Glassnode | 402 | HTTP/1.1 | yes | none | no | yes | 2656 | 2636 | 2936 | 404 | https://x402.glassnode.com/v1/metrics/market/mvrv_less_155 |
| Kadec0 | 402 | HTTP/1.1 | yes | none | no | yes | 2884 | 2864 | 3239 | 405 | https://api.kadec0.xyz/v1/startup-domain-check |
| Kadec0 | 402 | HTTP/1.1 | yes | none | no | yes | 2604 | 2584 | 2959 | 405 | https://api.kadec0.xyz/v1/token-price |
| Klima Labs | 402 | HTTP/1.1 | yes | none | no | yes | 11580 | 11560 | 11904 | 404 | https://x402.klimalabs.com/api/catalog |
| Laso Finance | 402 | HTTP/1.1 | yes | example.com | no | yes | 4036 | 4016 | 6905 | 204 | https://laso.finance/auth |
| Liquid Vision | 402 | HTTP/1.1 | yes | star | yes | no | 3600 | 3580 | 5812 | 200 | https://liquidvision.app/api/v1/hl/whales |
| Liquid Vision | 402 | HTTP/1.1 | yes | star | yes | no | 6148 | 6128 | 8416 | 200 | https://liquidvision.app/api/v1/pretrade?symbol=BTC&side=long&leverage=20 |
| Liquid Vision | 402 | HTTP/1.1 | yes | star | yes | no | 3548 | 3528 | 5795 | 200 | https://liquidvision.app/api/v1/social/x/search?q=%24BTC |
| LoyalSpark | 402 | HTTP/1.1 | yes | star | yes | no | 6316 | 6296 | 8047 | 200 | https://api.loyalspark.online/x402-gateway/recipient-mcp-tools/list_my_gift_certificates |
| LoyalSpark | 402 | HTTP/1.1 | yes | star | yes | no | 6208 | 6188 | 7923 | 200 | https://api.loyalspark.online/x402-gateway/recipient-mcp-tools/list_p2p_offers |
| Massive | 402 | HTTP/1.1 | yes | star | no | yes | 5636 | 5616 | 5909 | 204 | https://agent.massive.com/v2/reference/news |
| Massive | 402 | HTTP/1.1 | yes | star | no | yes | 3224 | 3204 | 3497 | 204 | https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers |
| Nansen | 402 | HTTP/1.1 | yes | none | yes | no | 6172 | 6152 | 8022 | 200 | https://api.nansen.ai/api/v1/smart-money/netflow |
| NetIntel | 402 | HTTP/1.1 | yes | star | yes | no | 4000 | 3980 | 4505 | 204 | https://netintel.dev/tech-fingerprint/analyze |
| OmniTerminal | 402 | HTTP/1.1 | yes | star | yes | no | 6496 | 6476 | 7515 | 204 | https://omniterminal.app/api/x402/v1/news |
| OneSource | 402 | HTTP/1.1 | yes | none | no | yes | 6836 | 6816 | 10868 | 402 | https://api.onesource.io/standard/v1/auctions/current |
| OneSource | 402 | HTTP/1.1 | yes | none | no | yes | 7312 | 7292 | 11064 | 402 | https://api.onesource.io/standard/v1/backing/current |
| OneSource | 402 | HTTP/1.1 | yes | none | no | yes | 5200 | 5180 | 8805 | 402 | https://api.onesource.io/standard/v1/vaults/current |
| OpenVerbs | 402 | HTTP/1.1 | yes | none | no | yes | 4168 | 4148 | 6334 | 404 | https://seo.openverbs.com/v1/ranked-keywords |
| Otto AI | 402 | HTTP/1.1 | yes | star | yes | no | 10620 | 10600 | 11166 | 204 | https://x402.ottoai.services/crypto-news |
| Prereason | 402 | HTTP/1.1 | yes | star | yes | no | 4424 | 4404 | 6695 | 204 | https://api.prereason.com/api/btc/factors |
| RDX Data | 402 | HTTP/1.1 | yes | none | no | yes | 6132 | 6112 | 6475 | 405 | https://dex.rdxdata.xyz/v1/dex/arbitrage |
| Readfetch | 402 | HTTP/1.1 | yes | none | no | yes | 8692 | 8672 | 9825 | 402 | https://readfetch.com/v1/fetch |
| Suverse | 402 | HTTP/1.1 | yes | none | no | yes | 2816 | 2796 | 3105 | 404 | https://proxy.suverse.io/v1/data/fiat-exchange-rates |
| Telemost | 402 | HTTP/1.1 | yes | none | no | yes | 2644 | 2624 | 3310 | 204 | https://api.telemost.io/v1/data/entities |
| x402 Atlas | 402 | HTTP/1.1 | yes | none | no | yes | 11416 | 11396 | 11684 | 405 | https://hotels.use.x402atlas.com/search |
| x402 Atlas | 402 | HTTP/1.1 | yes | none | no | yes | 9276 | 9256 | 9544 | 405 | https://twitter.use.x402atlas.com/search |
| x402 Atlas | 402 | HTTP/1.1 | yes | none | no | yes | 5380 | 5360 | 5648 | 405 | https://websearch.use.x402atlas.com/search |
| x402 Atlas | 402 | HTTP/1.1 | yes | none | no | yes | 6576 | 6556 | 6844 | 405 | https://wiki.use.x402atlas.com/summary |
| x402 Atlas | 402 | HTTP/1.1 | yes | none | no | yes | 6068 | 6048 | 6336 | 405 | https://wiki.use.x402atlas.com/top-pages/en?date=2026-11-17&limit=5 |
| x402 Atlas | 402 | HTTP/1.1 | yes | none | no | yes | 7144 | 7124 | 7412 | 405 | https://youtube.use.x402atlas.com/transcript |

## Manifests

Each cohort host also received GET /.well-known/x402. manifest_score is PASS when that response is HTTP 200 JSON and declares at least one concrete https URL, WARN when the JSON declares none, and FAIL otherwise. A query-complete URL is a declared https URL that already includes a query string. This run does not invent query parameters. Manifest scores do not change the silent-fail percent.

Manifests checked: 45. PASS: 22. WARN: 8. FAIL: 15.

| Host | GET | HTTP | Declared URLs | Query-complete | Manifest score | Exposes PAYMENT-REQUIRED | URL |
| --- | ---: | --- | ---: | ---: | --- | --- | --- |
| agent.connskill.com | 200 | HTTP/1.1 | 47 | 0 | PASS | no | https://agent.connskill.com/.well-known/x402 |
| agent.massive.com | 404 | HTTP/1.1 | none | none | FAIL | no | https://agent.massive.com/.well-known/x402 |
| agentalog.com | 200 | HTTP/1.1 | 22 | 0 | PASS | no | https://agentalog.com/.well-known/x402 |
| agents.samedaydesk.com | 200 | HTTP/1.1 | 26 | 22 | PASS | yes | https://agents.samedaydesk.com/.well-known/x402 |
| agi.apify.com | 404 | HTTP/1.1 | none | none | FAIL | no | https://agi.apify.com/.well-known/x402 |
| api.bitrefill.com | 404 | HTTP/1.1 | none | none | FAIL | no | https://api.bitrefill.com/.well-known/x402 |
| api.crawlwitness.com | 200 | HTTP/1.1 | 7 | 0 | PASS | no | https://api.crawlwitness.com/.well-known/x402 |
| api.financialdatasets.ai | 404 | HTTP/1.1 | none | none | FAIL | no | https://api.financialdatasets.ai/.well-known/x402 |
| api.flashpoint.ai | 404 | HTTP/1.1 | none | none | FAIL | no | https://api.flashpoint.ai/.well-known/x402 |
| api.geoprimitives.dev | 404 | HTTP/1.1 | none | none | FAIL | no | https://api.geoprimitives.dev/.well-known/x402 |
| api.kadec0.xyz | 200 | HTTP/1.1 | 55 | 0 | PASS | no | https://api.kadec0.xyz/.well-known/x402 |
| api.loyalspark.online | 200 | HTTP/1.1 | 89 | 11 | PASS | no | https://api.loyalspark.online/.well-known/x402 |
| api.nansen.ai | 200 | HTTP/1.1 | 0 | 0 | WARN | yes | https://api.nansen.ai/.well-known/x402 |
| api.onesource.io | 200 | HTTP/1.1 | 0 | 0 | WARN | no | https://api.onesource.io/.well-known/x402 |
| api.prereason.com | 200 | HTTP/1.1 | 0 | 0 | WARN | no | https://api.prereason.com/.well-known/x402 |
| api.telemost.io | 200 | HTTP/1.1 | 19 | 0 | PASS | no | https://api.telemost.io/.well-known/x402 |
| blockrun.ai | 200 | HTTP/1.1 | 81 | 0 | PASS | no | https://blockrun.ai/.well-known/x402 |
| cheaptokens.ai | 404 | HTTP/1.1 | none | none | FAIL | no | https://cheaptokens.ai/.well-known/x402 |
| convert.guru | 200 | HTTP/1.1 | 0 | 0 | WARN | no | https://convert.guru/.well-known/x402 |
| crypto.apitoll.cloud | 200 | HTTP/1.1 | 22 | 10 | PASS | no | https://crypto.apitoll.cloud/.well-known/x402 |
| dex.rdxdata.xyz | 404 | HTTP/1.1 | none | none | FAIL | no | https://dex.rdxdata.xyz/.well-known/x402 |
| edgar.apitoll.cloud | 200 | HTTP/1.1 | 12 | 5 | PASS | no | https://edgar.apitoll.cloud/.well-known/x402 |
| gas.apitoll.cloud | 200 | HTTP/1.1 | 1 | 0 | PASS | no | https://gas.apitoll.cloud/.well-known/x402 |
| hotels.use.x402atlas.com | 200 | HTTP/1.1 | 4 | 0 | PASS | no | https://hotels.use.x402atlas.com/.well-known/x402 |
| laso.finance | 200 | HTTP/1.1 | 0 | 0 | WARN | no | https://laso.finance/.well-known/x402 |
| liquidvision.app | 200 | HTTP/1.1 | 41 | 8 | PASS | no | https://liquidvision.app/.well-known/x402 |
| netintel.dev | 200 | HTTP/1.1 | none | none | FAIL | yes | https://netintel.dev/.well-known/x402 |
| news.apitoll.cloud | 200 | HTTP/1.1 | 1 | 0 | PASS | no | https://news.apitoll.cloud/.well-known/x402 |
| omniterminal.app | 404 | HTTP/1.1 | none | none | FAIL | no | https://omniterminal.app/.well-known/x402 |
| pro-api.coingecko.com | 404 | HTTP/1.1 | none | none | FAIL | no | https://pro-api.coingecko.com/.well-known/x402 |
| proxy.suverse.io | 404 | HTTP/1.1 | none | none | FAIL | no | https://proxy.suverse.io/.well-known/x402 |
| readfetch.com | 200 | HTTP/1.1 | 12 | 0 | PASS | no | https://readfetch.com/.well-known/x402 |
| search.agent.s.brave.app | 404 | HTTP/1.1 | none | none | FAIL | no | https://search.agent.s.brave.app/.well-known/x402 |
| seo.openverbs.com | 200 | HTTP/1.1 | 29 | 0 | PASS | no | https://seo.openverbs.com/.well-known/x402 |
| twitter.use.x402atlas.com | 200 | HTTP/1.1 | 21 | 0 | PASS | no | https://twitter.use.x402atlas.com/.well-known/x402 |
| websearch.use.x402atlas.com | 200 | HTTP/1.1 | 5 | 0 | PASS | no | https://websearch.use.x402atlas.com/.well-known/x402 |
| wiki.use.x402atlas.com | 200 | HTTP/1.1 | 3 | 1 | PASS | no | https://wiki.use.x402atlas.com/.well-known/x402 |
| www.api-xpay.com | 404 | HTTP/1.1 | none | none | FAIL | no | https://www.api-xpay.com/.well-known/x402 |
| www.blockchainiq.co | 200 | HTTP/1.1 | 0 | 0 | WARN | no | https://www.blockchainiq.co/.well-known/x402 |
| x402.asterpay.io | 200 | HTTP/1.1 | 67 | 0 | PASS | yes | https://x402.asterpay.io/.well-known/x402 |
| x402.clashofcoins.com | 200 | HTTP/1.1 | 0 | 0 | WARN | yes | https://x402.clashofcoins.com/.well-known/x402 |
| x402.glassnode.com | 404 | HTTP/1.1 | none | none | FAIL | no | https://x402.glassnode.com/.well-known/x402 |
| x402.klimalabs.com | 200 | HTTP/1.1 | 3 | 0 | PASS | no | https://x402.klimalabs.com/.well-known/x402 |
| x402.ottoai.services | 200 | HTTP/1.1 | 0 | 0 | WARN | yes | https://x402.ottoai.services/.well-known/x402 |
| youtube.use.x402atlas.com | 200 | HTTP/1.1 | 1 | 0 | PASS | no | https://youtube.use.x402atlas.com/.well-known/x402 |

## Counts

- Endpoints probed: 60.
- Live HTTP 402: 60.
- Bazaar-ready: 60.
- Silent expose fail: 42.
- Expose pass: 18.
- Bazaar not ready: 0.
- Not HTTP 402: 0.
- Transport or dead host: 0.
- Browser can read PAYMENT-REQUIRED: 16.
