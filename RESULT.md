# Move 37.2 Wave B

Branch `cursor/move-37-2-wave-b-research-plan34-m37-2-wave-b-20261202t2054z-d789`, from main. No pull request opened.

## What landed

experiments/move-37-2-wave-b/live-endpoints.json holds 50 live public endpoints that are not in the Run 2 set of 50. Eighteen are MCP initialize responses (HTTP 200). Thirty-two are x402 responses (HTTP 402). Overlap with the Run 2 host-and-path list is 0. Shortfall is 0.

experiments/move-37-2-wave-b/broken-paid-endpoints.json ranks 22 of those 402 responses. Each rank has a two-line fix and the unpaid GET transcript from 1:22 PM Pacific on 2 December 2026.

experiments/move-37-2-wave-b/candidate-units.json holds 15 candidate Commons units. Every unit has publish set to false. None has a ku_ id. The wire on each unit is the same unpaid transcript.

experiments/move-37-2-wave-b/github-issue-sweep.json covers all 25 repos. An issue is included only when its open state was read from the GitHub API in this session. SDK issues were not re-executed unless the note says the source file was read.

experiments/move-37-2-wave-b/probe-summary.json holds the counts, the header-byte method, and the registry spot check.

## Probe

The first pass probed 300 candidates with no payment header and no redirect follow. Sources were four pages of the official MCP registry (140 candidates), the CDP discovery API (pagination total 93088, 90 candidates kept), and the PayAI discovery API (pagination total 19113, 70 candidates kept). HTTP results: 200 x44, 402 x125, 401 x53, 403 x32, 404 x16, 405 x12, 502 x11, plus the smaller codes in the summary file. Two names did not resolve: 69ai.ai and mcp.aarna.ai.

A JSON parse of the 44 saved HTTP 200 MCP bodies found protocolVersion, serverInfo, and capabilities on every one. The probe flag had counted 43 because https://env.agentlookups.ai/mcp contains the letters data: inside its JSON instructions. That server is live. It is not one of the published 18, which were checked again on their own.

The published 50 were requested again at 2026-12-02T21:22:39Z through 2026-12-02T21:22:41Z. All 18 MCP calls returned HTTP 200 with protocolVersion. All 32 x402 calls returned HTTP 402. The 22 ranked URLs had already returned 402 on an earlier GET, with the same PAYMENT-REQUIRED line length. No wallet was attached and no payment header was sent.

Eighty-five of the first-pass 402 responses had no Access-Control-Allow-Origin for Origin https://example.com. The v2 HTTP transport allows a server to refuse browser origins, so those 85 were not ranked.

## Ranked broken paid endpoints

Header field totals below use the count in probe-summary.json. The largest on these 22 responses is 11873 bytes, on the klimalabs catalog, which is under 16384. The Node header-budget failure was not shown.

1. https://ai-akari.ai/mcp
   Put a base64 PAYMENT-REQUIRED header on this 402 whose JSON has x402Version 2, resource.url equal to this URL, and one accepts entry with scheme, network, amount, asset, payTo, and maxTimeoutSeconds.
   The body is only an error object with code 402 and the message Payment required. No x402 client can build a payment from that.

2. https://ai-akari.ai/mcp-trust
   Put a base64 PAYMENT-REQUIRED header on this 402 whose JSON has x402Version 2, resource.url equal to this URL, and one accepts entry with scheme, network, amount, asset, payTo, and maxTimeoutSeconds.
   The body is only an error object with code 402 and the message Payment required. No x402 client can build a payment from that.

3. https://sigcheckbase.pythonanywhere.com/review
   Copy the response body, which is already a v2 PaymentRequired document for this same URL, into a base64 PAYMENT-REQUIRED header on the 402.
   Access-Control-Allow-Origin is already *. Add Access-Control-Expose-Headers: PAYMENT-REQUIRED so a browser can read that header. WWW-Authenticate may stay.

4. https://x402.klimalabs.com/api/catalog
   Shorten the discovery examples until the PAYMENT-REQUIRED header line is under 8190 bytes. This line is 11578 bytes. Keep the accepts entries.
   This probe's client received the header. aiohttp's default client rejects one line over 8190 bytes, the limit stated in open issue x402-foundation/x402#3803. Header fields on this response total 11873 bytes, under Node's 16384 byte header budget, so that second failure was not shown here.

5. https://x402.ottoai.services/crypto-news
   Shorten the discovery examples until the PAYMENT-REQUIRED header line is under 8190 bytes. This line is 10618 bytes. Keep the accepts entries.
   This probe's client received the header. aiohttp's default client rejects one line over 8190 bytes, the limit stated in open issue x402-foundation/x402#3803. Header fields on this response total 11135 bytes, under Node's 16384 byte header budget, so that second failure was not shown here.

6. https://api.agentmasterdata.com/v1/reference-data/software-end-of-life
   Shorten the discovery examples until the PAYMENT-REQUIRED header line is under 8190 bytes. This line is 9706 bytes. Keep the accepts entries.
   This probe's client received the header. aiohttp's default client rejects one line over 8190 bytes, the limit stated in open issue x402-foundation/x402#3803. Header fields on this response total 10530 bytes, under Node's 16384 byte header budget, so that second failure was not shown here.

7. https://twitter.use.x402atlas.com/search
   Shorten the discovery examples until the PAYMENT-REQUIRED header line is under 8190 bytes. This line is 9274 bytes. Keep the accepts entries.
   This probe's client received the header. aiohttp's default client rejects one line over 8190 bytes, the limit stated in open issue x402-foundation/x402#3803. Header fields on this response total 9513 bytes, under Node's 16384 byte header budget, so that second failure was not shown here.

8. https://scvd.store/api/buy/spot_check
   Shorten the PAYMENT-REQUIRED header line to under 8190 bytes. This line is 8802 bytes, and the JSON body has no x402Version and no accepts array.
   Keep a valid accepts entry in the header. Header fields total 10587 bytes, under 16384. This probe did not treat the separate WWW-Authenticate Payment challenge as a substitute for PAYMENT-REQUIRED.

9. https://news.apitoll.cloud/v1/cointelegraph/news
   Shorten the PAYMENT-REQUIRED header line to under 8190 bytes. This line is 8674 bytes.
   The body tells the caller to see the 402 accepts list, and the body itself has no accepts array. The header is the only challenge, so it has to fit on one line. Header fields total 8875 bytes, under 16384.

10. https://api.402rates.com/v1/ping
   Shorten the PAYMENT-REQUIRED header line to under 8190 bytes. This line is 8622 bytes, and the body is an empty JSON object, so the header is the only challenge.
   Access-Control-Expose-Headers already names payment-required. The failure is the line length. Header fields total 9164 bytes, under the 16384 byte Node budget named in x402-foundation/x402#3803.

11. https://convert.guru/api/x402/v1/detect-file-type
   Shorten the discovery examples until the PAYMENT-REQUIRED header line is under 8190 bytes. This line is 8602 bytes. Keep the accepts entries.
   This probe's client received the header. aiohttp's default client rejects one line over 8190 bytes, the limit stated in open issue x402-foundation/x402#3803. Header fields on this response total 10251 bytes, under Node's 16384 byte header budget, so that second failure was not shown here.

12. https://pool.linkrra.com/api/billing/x402/chat/completions
   Set resource.url in the PAYMENT-REQUIRED header and in the body to https://pool.linkrra.com/api/billing/x402/chat/completions.
   Both copies currently name https://synap402.com/api/billing/x402/chat/completions. A payment bound to that URL does not match the route that returned this 402.

13. https://app.fortiblox.com/api/tokens
   Set the body to x402Version 2 and copy the header accepts array into it. The header has two entries, solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp and eip155:8453, each for amount 1000.
   The body is x402Version 1 with an empty accepts array. A client that reads the body sees nothing to pay, even though the body text tells it to read the v2 header.

14. https://cheaptokens.ai/api/buy
   Rewrite the body to x402Version 2, network eip155:8453, and amount 1000000 so it matches the PAYMENT-REQUIRED header.
   The body is x402Version 1, network base, and maxAmountRequired 1000000, with no amount field. Header clients and body clients do not see the same document.

15. https://agents.dyoeway.org/verify
   Rewrite the body to x402Version 2 and network eip155:8453 so it matches the PAYMENT-REQUIRED header. The amount string 10000 already matches.
   The body is x402Version 1, network base, and its error says an X-PAYMENT header is required. This response sends PAYMENT-REQUIRED.

16. https://paid-md.hihat.workers.dev/md
   Rewrite the body to x402Version 2, network eip155:8453, and amount 2000 so it matches the PAYMENT-REQUIRED header.
   The body is x402Version 1, network base, and maxAmountRequired 2000. Access-Control-Expose-Headers already names PAYMENT-REQUIRED. This probe did not call the URL with the free query flag named in the body error.

17. https://oden.on1.uno/compile-check
   Rewrite the body to x402Version 2, network eip155:8453, and amount 10000, and add PAYMENT-REQUIRED to Access-Control-Expose-Headers.
   The body is x402Version 1, network base, and maxAmountRequired 10000. Access-Control-Allow-Origin is * and the expose list is empty, so a browser cannot read the header.

18. https://oden.on1.uno/verify
   Rewrite the body to x402Version 2, network eip155:8453, and amount 50000, and add PAYMENT-REQUIRED to Access-Control-Expose-Headers.
   The body is x402Version 1, network base, and maxAmountRequired 50000. Access-Control-Allow-Origin is * and the expose list is empty, so a browser cannot read the header.

19. https://mpp.hyreagent.fun/trenches/new-tokens
   Rewrite the body to x402Version 2, network solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp, and amount 80000 so it matches the header.
   The body is x402Version 1, network solana, and maxAmountRequired 80000, with no amount field. The header line is 850 bytes, so size is not the failure, and Access-Control-Expose-Headers already names PAYMENT-REQUIRED.

20. https://hypernatt.com/api/m2m/liq-radar
   Add PAYMENT-REQUIRED to Access-Control-Expose-Headers on this 402, beside the PAYMENT-RESPONSE name already there.
   Access-Control-Allow-Origin is *. The expose list is X-Payment-Response and PAYMENT-RESPONSE, so a browser can see the 402 and still cannot read the price. Server-side clients that read the header directly are unaffected.

21. https://agent.massive.com/v2/reference/news
   Send Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE on this 402.
   Access-Control-Allow-Origin is already * and the expose list is empty, so a browser cannot read the payment terms that are only in the header. Server-side clients can.

22. https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers
   Send Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE on this 402.
   Access-Control-Allow-Origin is already * and the expose list is empty, so a browser cannot read the payment terms that are only in the header. Server-side clients can.

## Issue sweep

x402-foundation/x402#3803 is open (136 comments, updated 2026-12-02T20:35:00Z). Its 8190 byte line limit matches the eight oversized headers above. Its 16384 byte Node budget was not hit on those responses.

stripe/mpp-rb#39 is present on main: for_chain_id maps chain id 4217 and chain id 42431 to the TESTNET fee policy. stripe/mpp-rb#34 is still open, and the receipt-on-failure claim is not the current middleware. Payment-Receipt is attached only when the status is an integer from 200 through 299. The replay-store half of #34 was not re-checked.

The A2A issues whose bodies were read and not re-executed are a2a-python#1507, a2a-python#1545, a2a-js#809, a2a-js#856, a2a-go#643, and a2a-go#564. The MCP SDK rows in the JSON are open titles, not runs. modelcontextprotocol/registry#783 stays open. A two-item registry page at 2026-12-02T21:17:23Z used the 2025-12-11 schema, which does not clear an issue whose example used the 2025-09-16 schema.

solana-foundation/pay#541 describes resource.url set to a paywall name on a gateway this probe did not call. The live mismatch here is pool.linkrra.com pointing at synap402.com.

Repos with no bug-labeled wire issue in the searches: a2aproject/a2a-samples (0), a2aproject/A2A (only #1357, a release-process issue), and modelcontextprotocol/ext-skills (13 open issues, 0 with the bug label: SDK follow-ups, documentation tasks, and design questions).

## Verification limits

No payment was sent, so x402#3866, x402#4253, x402#3924, and x402#4554 were not reproduced. pay#542 was not tested with Accept text/html. pay#455 was not tested with a replayed voucher. The paid-md body names a free query flag that was not requested. mpp-java#25 was not re-read in source. a2a-go#643's cited files were not re-read. python-sdk#3055, named by servers#5176, was not fetched.

Nothing in the approved outcome was blocked. Production checkouts were not edited. No merge, deploy, wallet, or X post was made.

contact@neomorphic.io
