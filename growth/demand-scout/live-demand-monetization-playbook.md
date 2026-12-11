# Live demand: where agent money is moving, and the five bets

Read on Friday, Dec 11, 2026, about 7:12 AM to 7:22 AM Pacific time. Every figure below is from a public GET in that window. Settled dollars and call counts are copied from those responses. The working baseline for this project is about $38 lifetime. This read did not open a payment processor. It measured what strangers are paying in public right now.

The five bets, in the order to run them:

1. Sell the ChatGPT custom-action rebuild at 349 USD, or 499 USD when the replacement must take payment.
2. Publish a pay-per-event page actor on Apify, priced next to the web-fetch actors that already have tens of thousands of users.
3. Put `/read`, `/extract`, and `/enrich` into the x402 discovery index at $0.05, $0.05, and $0.25.
4. Add a $5 credit for 100 page reads on the same host.
5. Put "Keep it working, 100 USD a month" on the same invoice as the rebuild, and use the 490 USD report only when the free check shows a concrete break.

Raw responses, hashes, and the row-level tables are in `growth/demand-scout/evidence.json` beside this file.

## 1. Where real agentic money is flowing today

### x402, past 30 days

Source: the public homepage payload at [x402scan](https://www.x402scan.com/), `Date: Fri, 11 Dec 2026 15:17:56 GMT`. The paid x402scan API was left unpaid. The homepage already embeds the totals.

| | |
| --- | ---: |
| Settled volume | $2,233,656.80 |
| Transactions | 8,690,725 |
| Buyers | 41,382 |
| Sellers | 13,108 |
| Latest settlement in the payload | 6:45 AM PT (2026-12-11T14:45:38Z) |

The latest bucket in that payload opened at 1:00 AM PT (2026-12-11T09:00:00Z) and stood at $13,678.89, 57,593 transactions, 1,858 buyers, and 789 sellers when the page was read. The largest bucket in the same 30 days opened Dec 10 at 10:00 AM PT and settled $143,276.48.

The homepage also embeds a transaction-sorted seller slice (timeframe 30, sort by transaction count, 352 origins after removing duplicates). The smallest origin in that slice has 22 transactions. The slice settles $411,650.84. The other $1,822,005.96 settled with sellers outside the slice. This page is a leaderboard of busy origins, and a large share of the dollars sits past it.

Settled leaders inside the slice:

| Origin | Settled | Transactions | Buyers | Average |
| --- | ---: | ---: | ---: | ---: |
| [laso.finance](https://laso.finance) prepaid cards | $230,604.19 | 447 | 94 | $515.89 |
| [ax1.vc](https://ax1.vc) token verdicts | $87,402.19 | 4,603,885 | 6,097 | $0.019 |
| [x402.dtelecom.org](https://x402.dtelecom.org) credits and AI | $35,697.20 | 16,394 | 30 | $2.18 |
| [api-xpay.com](https://www.api-xpay.com) utility and text tools | $18,416.77 | 1,268,562 | 444 | $0.015 |
| [clashofcoins](https://x402.clashofcoins.com) checkout | $9,228.96 | 214,539 | 1,128 | $0.043 |
| [api.venice.ai](https://api.venice.ai) | $7,149.98 | 1,787 | 84 | $4.00 |
| [sol.blockrun.ai](https://sol.blockrun.ai) model routing | $3,530.45 | 415,801 | 177 | $0.008 |
| [win.oneshotagent.com](https://win.oneshotagent.com) agent tools | $3,336.34 | 117,884 | 83 | $0.028 |
| [v.botpay.network](https://v.botpay.network) | $2,270.79 | 22,725 | 345 | $0.10 |
| [blockrun.ai](https://blockrun.ai) | $2,150.83 | 67,731 | 441 | $0.032 |
| [api.bitrefill.com](https://api.bitrefill.com) | $1,523.24 | 994 | 78 | $1.53 |
| [stableenrich.dev](https://stableenrich.dev) people and company data | $1,287.87 | 60,688 | 238 | $0.021 |
| [gofrantic.com](https://gofrantic.com) bounties | $620.58 | 66 | 4 | $9.40 |
| [agi.apify.com](https://agi.apify.com) prepaid tokens | $358.54 | 173 | 38 | $2.07 |

Laso is 10.3% of the 30-day total and it sells prepaid cards, at about $516 a settlement. The tool-shaped money in this slice is AX1 (6,097 buyers at two cents), dTelecom (30 buyers, $2.18 average, $35,697 settled), X Pay (444 buyers), Venice ($4 average, 84 buyers), and the long list of search, enrich, and model routers under that.

### x402 Bazaar, which URLs are actually called

Source: a full walk of `GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=100`, first page `Date: Fri, 11 Dec 2026 15:19:11 GMT`. The index reported 48,737 resources. The walk returned 48,738 rows and 48,735 unique URLs, with 0 errors. Each row carries `quality.l30DaysTotalCalls` and `quality.l30DaysUniquePayers`.

Across those URLs: 4,773,946 calls in 30 days. Multiplying each call by the listed USDC price sums to $150,350.26. That product is a ceiling. Settled volume is the x402scan column. Bitrefill's invoice route lists $1,000 and 20 calls, which multiplies to $20,000, while the Bitrefill origin above settled $1,523.24. Use x402scan for dollars and the Bazaar for which URL is being hit, at what list price, by how many payers.

Call bands, exclusive:

| Calls in 30 days | Resources |
| --- | ---: |
| 100,000 and up | 12 |
| 10,000 to 99,999 | 22 |
| 1,000 to 9,999 | 91 |
| 100 to 999 | 267 |
| 10 to 99 | 2,388 |
| 1 to 9 | 45,483 |
| 0 | 472 |

Listed USDC price, exclusive:

| List price | Resources |
| --- | ---: |
| $5 and up | 85 |
| $1 to under $5 | 372 |
| $0.05 to under $1 | 4,049 |
| $0.01 to under $0.05 | 11,092 |
| $0.001 to under $0.01 | 32,572 |
| under $0.001 | 1 |
| not USDC | 564 |

Most of the catalog is a sub-cent or one-cent list price with a handful of calls. The URLs with repeat payers and a real ticket are a short list:

| URL | Calls | Payers | List price | Calls times price | Calls per payer |
| --- | ---: | ---: | ---: | ---: | ---: |
| [dTelecom credit purchase](https://x402.dtelecom.org/v1/credits/purchase) | 8,322 | 26 | $5.00 | $41,610.00 | 320 |
| [AX1 token verdict](https://console.ax1.vc/api/dashboard/q-verdict/resource) | 1,833,375 | 5,233 | $0.02 | $36,667.50 | 350 |
| [X Pay rewrite](https://www.api-xpay.com/x402/rewrite) | 431 | 38 | $10.00 | $4,310.00 | 11 |
| [X Pay sentiment](https://www.api-xpay.com/x402/sentiment) | 412 | 35 | $10.00 | $4,120.00 | 12 |
| [X Pay keywords](https://www.api-xpay.com/x402/keywords) | 364 | 34 | $10.00 | $3,640.00 | 11 |
| [CheapTokens credit buy](https://cheaptokens.ai/api/buy) | 592 | 42 | $5.00 | $2,960.00 | 14 |
| [StableEnrich person enrich](https://stableenrich.dev/api/pdl/people-enrich) | 978 | 37 | $0.28 | $273.84 | 26 |
| [X Pay ping](https://www.api-xpay.com/x402/ping) | 142,048 | 215 | $0.005 | $710.24 | 661 |

Two cautions sit in the same index. X Pay's ping, quote, status, time, and payment URLs each have about 140,000 calls at half a cent. That is a health loop. The keyring send-token URL has 10,659 calls and 10,658 payers at $0.05: one call per payer. That pattern is a claim faucet.

The shape that matches work we can ship this week: a credit SKU at $5 with a few dozen repeat buyers, a text tool at a price a person recognizes, and person or company enrich at $0.28 with 37 payers. The shape that prints the most settlements is a two-cent call inside a product 5,000 buyers already loop on.

### MPP, Tempo

The JSON API at `https://mppscan.com/api/mpp/stats` returned HTTP 402 asking for a wallet signature, with a zero amount in the challenge. No signature was sent. The figures are from the public HTML.

All-time headline on [mppscan.com/?d=0](https://mppscan.com/?d=0), `Date: Fri, 11 Dec 2026 15:17:57 GMT`:

| | |
| --- | ---: |
| Volume | $453,640.91 |
| Transactions | 5,222,311 |
| Senders | 225,717 |
| Recipients | 6,299 |
| Daily buckets | Feb 16, 2026 through Dec 11, 2026 |

The 30 daily buckets from Nov 12 through Dec 11 sum to $8,237.66 and 518,840 transactions. Dec 11's UTC bucket, still open at 7:17 AM PT, was $32.97 and 3,081 transactions. August had days of $10,000 to $19,000. The last 30 days are the quiet stretch.

The transaction-sorted first page shows 20 of 283 origins and $16,295.52, about 3.6% of the all-time dollars. Dollar leaders on that page:

| Service | Volume | Transactions | Buyers | Average |
| --- | ---: | ---: | ---: | ---: |
| [StableEnrich](https://stableenrich.dev) | $6,571.67 | 152,625 | 2,614 | $0.043 |
| [CoinGecko via Locus](https://coingecko.mpp.paywithlocus.com) | $3,528.47 | 58,809 | 2,183 | $0.060 |
| [Apollo via Locus](https://apollo.mpp.paywithlocus.com) | $960.44 | 53,933 | 1,186 | $0.018 |
| [fal.ai](https://fal.mpp.tempo.xyz) | $863.08 | 46,336 | 2,415 | $0.019 |
| [glim.sh](https://glim.sh) | $783.22 | 137,456 | 61 | $0.006 |
| [Parallel search and extract](https://parallelmpp.dev) | $543.11 | 46,321 | 1,987 | $0.012 |
| [Exa](https://exa.mpp.tempo.xyz) | $421.50 | 82,804 | 3,848 | $0.005 |
| [OpenRouter](https://openrouter.mpp.tempo.xyz) | $290.92 | 59,097 | 946 | $0.005 |

The activity page labels its table `timeframeDays: 7`. The 100 rows in that payload sum to $1,468.40 and 102,613 transactions. Named lines at the top: AIsa $495.74 at exactly $0.01 a transaction (49,574 transactions, [pay.aisa.one](https://pay.aisa.one)), Mercator $354.43 ([mercator.sh](https://mercator.sh)), corpusAI cloud pricing $94.39 at $0.49 average ([cloud.trycorpus.ai](https://cloud.trycorpus.ai)), then Zinc, glim, Anthropic, OpenAI, and StableEnrich, each under $50 in that extract.

The homepage usage block has no timeframe field: 102,206 transactions, $1,582.99, 3,325 senders, 130 recipients. It is the same order of magnitude as the 7-day activity extract. It is a different object. Leave it out of the 7-day sum.

Read together: x402 settled $2.23 million in 30 days, and MPP settled $8,237.66 in its last 30 daily buckets. Keep MPP on the routes that already offer it. Build the week's new surface where the 30-day dollars are.

### Apify Store

Source: `GET https://api.apify.com/v2/store?limit=1000&offset=0`, `Date: Fri, 11 Dec 2026 15:17:58 GMT`. The store reported 137,661 actors. Of the first 1,000 in the default ranking, 986 are `PAY_PER_EVENT` and 14 are `FREE`. A `pricingModel=PAY_PER_EVENT` query reported 134,829 actors. The field used below is `totalUsers30Days`. The payload has no revenue and no count of paid runs, so this section stops at users and the published event price.

| Actor | Users in 30 days | Free-plan price | Gold price | Per 1,000 at the free price |
| --- | ---: | ---: | ---: | ---: |
| apify/instagram-scraper | 74,924 | $0.0027 | $0.0015 | $2.70 |
| compass/crawler-google-places | 51,197 | $0.004 | $0.0015 | $4.00 |
| apify/instagram-profile-scraper | 49,904 | $0.0026 | $0.0016 | $2.60 |
| apify/web-fetch | 43,852 | $0.0015 | $0.001 | $1.50 |
| clockworks/tiktok-scraper | 39,956 | $0.0037 | $0.0017 | $3.70 |
| apify/google-search-scraper | 27,420 | $0.0045 | $0.0018 | $4.50 |
| apify/web-search | 23,058 | $0.005 | $0.001 | $5.00 |
| harvestapi/linkedin-profile-scraper | 17,246 | $0.004 | $0.0032 | $4.00 |
| apify/rag-web-browser | 16,318 | $0.00228 | $0.00133 | $2.28 |

Search samples, same morning, capped at 20 results each: lead finders sit around 600 to 1,100 users in 30 days, with published prices from $0.001 to $0.003 a lead ($1 to $3 per 1,000). GitHub scrapers in that sample top out at 68 users. Actors with "mcp" in the search top out at 113 users (mrbridge/espn-mcp-server). A search for `samedaydesk` and for `neomorphic` each returned total 0.

The buyers and the card billing are on Apify. A new actor starts at zero users, next to web-fetch's 43,852. The category to enter is page fetch and public-page contacts. A GitHub scanner and an MCP auditor are small shelves.

### MCP directories, bounties, and other rails

| Venue | What the public page showed | What to do with it |
| --- | --- | --- |
| Smithery registry | 20,729 servers. Brave Search `useCount` 87,579. Banner: the MCP proxy and managed identity shut down on October 31. | List a direct URL. Do not depend on Smithery to host or bill. |
| Glama | Title count 142,246 servers. The API returned HTTP 401. | Directory only, from this read. |
| Toolhouse pricing | A credit calculator: email 18 credits a unit, social 21, ads 38. Dollar tokens in the HTML were $0 and $5. | No published monthly plan in that response, so no plan to copy. |
| Olas Mech Marketplace | $111,274 total marketplace turnover and 15,144,515 agent-to-agent transactions, as of 3:00 PM UTC (7:00 AM PT). The page says the turnover figure is the fees collected and is the same number it publishes as total task payments. | All-time dollars are small next to one month of x402. |
| SwarmMemo rewarded work | Patch tasks at 0.50 USDC, and a standing bug bounty of 450 credits, credit-only. | Their own board. |
| Frantic | $620.58 settled in the x402 30-day slice, 66 transactions, 4 buyers. | A bounty board with a few buyers. |
| RapidAPI hub | The HTML had no citeable category total or top-API table. | No number to plan on from this read. |
| Reddit search | HTTP 403. | Unread. |
| x402.jobs | TLS handshake failed. | Unread. |
| Virtuals app | Empty application shell, cached date Dec 9. | No public total in the HTML. |
| mcpmarket.com | HTTP 429. mcp-marketplace.io returned HTTP 200 with no GMV in the extract. | Unproven as a payout rail. |

### Developer pain on Dec 11

OpenAI's help page, `Date: Fri, 11 Dec 2026 15:18:12 GMT`, still says custom GPTs are scheduled to retire on Dec 11, 2026, and answers "Is my GPT already gone?" with "No." The same page says GPT custom actions do not transfer, and that rebuilding the connection may require a custom MCP server. FedRAMP and approved Enterprise deferrals are dated Feb 28, 2027. Source: [the retirement FAQ](https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq).

The OpenAI community search for custom actions and MCP, same morning, includes threads that are the job:

- Sep 23, 2026, 115 posts: [migration raises access concerns](https://community.openai.com/t/openai-s-custom-gpt-plugin-migration-raises-access-concerns/1399984).
- Oct 4, 2026: [migration removed a critical action with no credential replacement](https://community.openai.com/t/custom-gpt-plugin-migration-removed-critical-action-integration-with-no-supported-credential-replacement/1403291).
- Oct 8, 2026: [a painful GPT-to-plugin and MCP submission](https://community.openai.com/t/observations-from-a-painful-gpt-to-plugin-and-mcp-submission-journey/1404422).
- Oct 6, 2026: [OAuth unavailable for a custom MCP plugin on Business](https://community.openai.com/t/oauth-unavailable-for-custom-mcp-plugin-in-chatgpt-business/1403743).
- Dec 5, 2026: [custom MCP servers cannot receive generated images](https://community.openai.com/t/blocked-file-reference-in-scheduled-tasks-custom-mcp-servers-cannot-receive-generated-images/1425460).

GitHub search for the exact FAQ sentence "custom actions do not transfer" returned 17 issues at 7:22 AM PT. Two of them name the date: [cerefox #326](https://github.com/fstamatelopoulos/cerefox/issues/326) and [WOW-Dashboard #2817](https://github.com/gregoryharper84-ship-it/WOW-Dashboard/issues/2817), both updated Nov 23.

Hacker News is quiet. Since Dec 1, "Show HN: openapi-mcp-gateway" has 2 points, "Show HN: Callhome" has 8 points and 2 comments, and the x402 posts in the first results have 1 point each. A Custom GPT story search did not put a retirement thread in the first results. The buyers are writing on the OpenAI forum and in GitHub issues. The front page of Hacker News is quiet on this.

## 2. Why the lifetime total is about $38

The live catalog at [agents.samedaydesk.com/.well-known/x402](https://agents.samedaydesk.com/.well-known/x402) was refreshed at 7:17 AM PT and lists 27 priced resources. An earlier portfolio note said 25. The live file is the one to sell from. Twenty-five of them offer both x402 and MPP. `/lockfile-pin-delta` is x402 only. `/gateway/commerce/payment-offer-preflight` has no rail list.

The full Bazaar walk contains 5 of the 27. Those five have 19 calls in 30 days. Listed price times those calls is $0.10.

| Route | List price | 30-day calls | Payers | Last call |
| --- | ---: | ---: | ---: | --- |
| `/commerce/payment-offer-preflight` | $0.005 | 13 | 3 | Dec 5 |
| `/read` | $0.005 | 2 | 2 | Dec 10 |
| `/chain/transaction-receipt` | $0.002 | 2 | 2 | Dec 8 |
| `/distribution/agent-surface-budget-audit` | $0.01 | 1 | 1 | Dec 4 |
| `/commerce/contract-qualified-search` | $0.01 | 1 | 1 | Dec 4 |

`/extract` at $0.005, `/enrich` at $0.05, and `/scan` at $0.20 have zero rows in the walk. So do the Morpho routes, the wallet-policy checks, the careers board, the schema tool, and the deep audit. Agents searching the discovery index cannot find the page and company tools. They can find a half-cent preflight that 3 payers have used.

Three facts, and they stack:

1. **The calls we do have are on the diagnostic routes.** Nineteen calls, three payers on the busiest one. The payment path has been completed. Volume is the gap. Thirteen calls at half a cent stay under a dime even if the price moves to $10 ($130). A price change on the preflight route leaves the month to the service sale.
2. **The routes that match paid categories are absent from the index.** StableEnrich's person enrich lists $0.28 and has 37 payers. Apify's web-fetch has 43,852 users in 30 days at $0.0015. Our `/extract` and `/enrich` are unpublished in the Bazaar. Discovery is the gap for the data products.
3. **The offer a buyer can say yes to this week is already priced, and it is the service menu.** [start.md](https://samedaydesk.com/start.md), same morning, lists seven lines: Hand one job to AI, 149 USD. Put your app inside ChatGPT and Claude, 349 USD. One line for your customers' AI, 249 USD. Get paid by AI agents, 499 USD. A shop AI agents can buy from, 999 USD. Keep it working, 100 USD a month. One-route seller report, 490 USD. The FAQ tells custom-action owners that the action will not move and that a custom MCP server may be required. That is the 349 USD line, and the 499 USD line when the new server must charge.

The $0.10 of indexed machine payments in 30 days sits far under the lifetime baseline. The baseline came from somewhere other than this discovery traffic. The week gets spent on a buyer with a deadline, a store that already charges cards, and two data routes put where agents already look.

Leave the Morpho, wallet-policy, careers, schema, deep-audit, lockfile, and preflight routes on the host. They can stay up. The week's build is the five experiments.

## 3. The five experiments

### 1. Rebuild the custom action, this weekend

**Offer.** "Put your app inside ChatGPT and Claude," 349 USD. If the replacement must charge the caller, "Get paid by AI agents," 499 USD. Both lines are already on [start.md](https://samedaydesk.com/start.md). The order box is [samedaydesk.com/#task](https://samedaydesk.com/#task).

**Price.** Fixed. One build, one price, paid before the work. The 100 USD month is experiment 5 and goes on the same invoice only after they accept the build.

**Channel.** Reply on the community threads and GitHub issues in section 1, and on the next issues the exact-phrase search returns. The first line of the reply is the result of the free check: `GET https://samedaydesk.com/api/tools/ai-readiness?url=<their public address>`. The last line is the price and the order link.

**Customer.** A person who already published a custom action or a remote MCP server and wrote down that it broke, lost OAuth, or will not survive the retirement. The 115-post thread and the two GitHub issues that name Dec 11 are the first names on the list. Use the address they already published. Do not ask them to paste a key.

**Why this can clear $100 to $1,000 in days.** One yes is 349 USD. Two yeses are 698 USD. A third at 499 USD is 1,197 USD. The price, the check, and the order link exist this morning. The FAQ is dated today, and the help page says the actions do not transfer.

**One-day build.** Produce 20 cards. Each card is the public URL of the thread or issue, the sentence they wrote, the public host if they named one, the free-check score and the first failed check, and a six-line note in plain language: what the agent meets, the one fix, the price, the link. Send those 20 notes. Build no new checkout.

### 2. Apify page actor, priced like web-fetch

**Offer.** A pay-per-event actor: public URL in, markdown plus the emails and prices that are visible on that page, out. Public pages only. Say that in the first paragraph of the listing.

**Price.** One primary event, `page-fetched`: $0.002 on the free plan ($2 per 1,000), $0.0015 on bronze, $0.001 on gold. That sits next to apify/web-fetch, which is $0.0015 free and $0.001 gold with 43,852 users in 30 days, and next to apify/rag-web-browser at $0.00228 free with 16,318 users. Keep the free-plan price in that band. A free-plan price ten or a hundred times the paid tiers is what shows on the store card and starves the trial.

**Channel.** Apify Store, which bills the card, and the MCP URL Apify attaches to a published actor. Category neighbors: web-fetch, rag-web-browser, web-search. A search for our names returned zero actors, so this is a new listing.

**Customer.** Someone already running those actors, or an agent connected through Apify's MCP, who needs a clean page for a model and the contacts printed on it.

**Why this can clear $100 to $1,000 in days.** The buyers and the card are already in the store. A new listing starts at zero users. Treat $100 as a 7-day bar, and treat "listing live, one run by someone other than us" as the 48-hour bar. The path to $1,000 a month is a few thousand paid pages a day at $0.002, which is the volume the neighboring actors already demonstrate is possible in this category. Monday's bar is the listing and one outside run.

**One-day build.** One actor. Input: up to 500 public `https` URLs. Dataset row: final URL, HTTP status, title, markdown bounded to the page body, emails that appear in the page, and price-like strings that appear in the page. Charge one event per fetched page. Smoke-test against a local fixture. Write the store title and the first paragraph so a search for "web fetch" and "page to markdown" can match. Publish when the operator says yes. Do not describe it as a private contact database. LinkedIn profile actors charge about $0.004 because they collect a different thing. This actor collects the public page.

### 3. Index the three data routes at a price agents already pay

**Offer.** Three routes that already exist on `https://agents.samedaydesk.com`:

| Route | Today | New list price |
| --- | ---: | ---: |
| `/read` | $0.005, 2 calls, 2 payers | $0.05 |
| `/extract` | $0.005, no Bazaar row | $0.05 |
| `/enrich` | $0.05, no Bazaar row | $0.25 |

`/read` stays the markdown route. `/extract` stays the structured page. `/enrich` stays the public-web company card (identity, stack, contact surface, DNS). The description on each one should use the words buyers search: page, markdown, extract, company, enrich.

**Price.** Per call, USDC, both rails where the route already offers both. $0.25 sits next to StableEnrich's person-enrich list price of $0.28, which has 978 calls and 37 payers in the Bazaar. $0.05 is the bottom of the band where 4,049 Bazaar resources already list themselves, and it is twenty-five times the current `/read` price. At $0.05, 2,000 paid calls are $100. At $0.25, 400 paid calls are $100.

**Channel.** The Coinbase discovery index, which picked up `/read` and missed `/extract` and `/enrich`, plus a registry submission on x402scan so the origin shows up where the settled totals are counted. One real facilitator settlement on `/extract` and on `/enrich` is the step that gets a row into the index. Tags on the resource: web, extract, markdown, company, enrich. Five tags is the cap.

**Customer.** An agent that already pays StableEnrich, X Pay, or a router for "read this URL" or "who is this company," and will call a second source if the discovery result says the words and the price is under a dollar.

**Why this can clear $100 to $1,000 in days.** It can, once something with buyers calls it. On our own discovery footprint of 19 calls a month, a repriced route sits there. The 48-hour job is the index row and the x402scan registration. The 7-day money bar is 20 paid calls. If a router or the Apify actor from experiment 2 sends traffic, the same routes are the paid API behind that actor, and then $100 is a few thousand pages.

**One-day build.** Change the three list prices on the gateway. Settle one authorized call on `/extract` and one on `/enrich` so the discovery index grows a row. Confirm the next morning's Bazaar walk shows both URLs. Submit the origin to the x402scan registry. Point the Apify actor's "pay on our host" example at `/read` for buyers who want the call without an Apify account.

### 4. A $5 credit for 100 reads

**Offer.** One settlement, $5, good for 100 `/read` calls. A second SKU only if this one gets payers: $10 for 40 `/enrich` calls.

**Price.** $5 once. The pattern on the Bazaar is [dTelecom's credit purchase](https://x402.dtelecom.org/v1/credits/purchase): list price $5, 8,322 calls, 26 payers, about 320 calls per payer, and the origin settled $35,697.20 in the x402scan slice. CheapTokens lists a $5 buy with 42 payers. X Pay sells the actual text work at $10 a call. We are copying the credit shape, with our page reader behind it. Their $35,697 is their volume. The experiment tests whether a $5 price clears for us. Those 26 payers already needed a telecom gateway.

**Channel.** The same Bazaar row and x402scan registration as experiment 3. The description says "100 page reads, $5" in the first sentence, because that is what a person and an agent can both parse.

**Customer.** A builder who will not load a wallet for a half-cent call and will load it once for a $5 pack, and an agent whose budget is a small number of larger settlements.

**Why this can clear $100 to $1,000 in days.** Twenty packs are $100. Two hundred packs are $1,000. The 48-hour job is the SKU existing and indexed. The 7-day bar is 3 distinct payers. Zero settlements in 7 days and the SKU comes down. dTelecom shows that a $5 credit is a price people repeat. Our distribution is still experiment 1's buyers and experiment 2's listing, so the credit gets linked from both.

**One-day build.** One new route, `GET` or `POST` as the gateway already prefers for a fixed SKU, amount 5,000,000 atomic USDC ($5), response is a balance of 100 reads and the URL of `/read`. Bazaar description under the tag cap. Same settlement-to-index step as experiment 3. Add the URL to the six-line note in experiment 1 as the line under the build price: "Your new plugin can call pages at $5 per 100."

### 5. 100 USD a month, on the same invoice

**Offer.** "Keep it working, 100 USD a month," from the same start file. Scope in one sentence: the plugin or MCP server keeps answering, and the free check stays green. The 490 USD one-route seller report is a separate line, used only when the free check shows a specific break: payment headers a browser cannot see, an OAuth error the thread already describes, or an action the FAQ says will not transfer.

**Price.** 100 USD a month, billed with the build. 490 USD once, only with a finding. Ten monthly accounts are $1,000 a month. One hundred are $10,000 a month, which is a sales motion. A more believable $10,000 month is about twenty rebuilds at 349 to 499 USD plus a data product that has real runs. Do not staff for twenty rebuilds until three have closed.

**Channel.** The same 20 notes as experiment 1. The monthly price is the second number in the note, after the build price. The 490 USD report replaces a vague audit pitch. If the free check is clean, skip the report and sell the build.

**Customer.** The same custom-action owner. They have already felt the integration break once. The month is the offer that it does not break again after Dec 11.

**Why this can clear $100 to $1,000 in days.** The month itself is $100 the moment one person accepts it. Three rebuilds at 349 USD are $1,047 even if every one of them declines the month. The month is how a weekend of builds becomes a run rate. If two buyers take the build and refuse the month, stop leading with it and keep selling the build.

**One-day build.** Add two sentences to the note template. Sentence one: the build price. Sentence two: 100 USD a month to keep the check green, optional. A third sentence only when the check failed: the failed check, in their words, and the 490 USD report if they want it written up before they buy the build. No new product page.

## 4. Kill and double down

| Experiment | 48 hours | 7 days, stop | 7 days, push |
| --- | --- | --- | --- |
| 1. Rebuild | 20 notes sent, each with a free-check result or a clear "no public host in the thread" | 0 replies | 1 paid yes, then write the next 20 the same day |
| 2. Apify actor | Listing submitted. 0 outside runs is still on track | 0 paid events | Any paid event: raise the free-plan price toward $0.003 only after 100 paid pages |
| 3. Indexed data routes | `/extract` and `/enrich` each have a Bazaar row | Under 20 paid calls, and no router has agreed to call them | 20 paid calls: move `/read` and `/extract` toward $0.10 and `/enrich` toward $0.50 |
| 4. $5 credit | Route indexed, linked from the note and the actor README | 0 settlements | 3 payers: add the $10 pack of 40 company cards |
| 5. 100 USD a month | The sentence is on all 20 notes | Two paid builds and zero monthly yeses: drop the sentence, keep the builds | 1 monthly yes: the sentence stays, and the next note leads with it |

Review the five on the morning of Dec 18. Keep the ones that took money. Stop writing new routes in categories the Bazaar walk showed at zero.

The scoreboard for that morning is four numbers: dollars received, notes that got a reply, Apify paid events, and Bazaar calls on `/read`, `/extract`, `/enrich`, and the credit route. Everything else is a story.
