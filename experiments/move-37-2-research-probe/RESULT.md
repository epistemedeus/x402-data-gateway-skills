# Move 37 #2 result

Unpaid probes of Scout's 50 live endpoints and a read of the two repos that define the failures. No payment was sent. No request carried `X-Pilot-QA`. User-Agent was `Move37-2-Research-Probe/1.0 (mailto:contact@neomorphic.io)`. Draft units stay in this repo. Nothing was written to neomorphic.io/commons, ein.llc, or samedaydesk.com.

## Counts

- Cohort: 50 live endpoints (shortfall 0) and 25 repos, from `corpus/live-endpoints.json` and `corpus/github-repos.json`. This run added no URLs.
- Probe pass 1 finished `2026-12-02T20:24:03Z`. 50 of 50 completed. Curl exit 0 on every request. No transport errors.
- MCP: 28 of 28 `initialize` HTTP 200 and 28 of 28 `tools/list` HTTP 200. Probe findings empty. No `Mcp-Session-Id`. Tool counts are in `probe-report.json`.
- x402: 22 of 22 GET HTTP 402 with a base64 `PAYMENT-REQUIRED` header that decoded to JSON.
- Schema replay: zod 4.6.6, local copy of `PaymentRequiredV2Schema` from x402 commit `c0b465d57feaa53422ab92b835f8e50b32be836d`. 18 endpoints passed. 4 failed, on pass 1 and on pass 2, only at `resource.tags` (`Too big: expected array to have <=5 items`).
- Refetched defects: 5 endpoints. Draft units: 2. Both have `publish: false` and `status: open`.
- Payments: 0.

`decodePaymentRequiredHeader` in that commit base64-decodes and casts. A code search found `parsePaymentRequired`, `validatePaymentRequired`, and `isPaymentRequired` only in `typescript/packages/core/src/schemas/index.ts` and `typescript/packages/core/test/unit/schemas/schemas.test.ts`. The ranked rows are strict-schema failures and one browser expose failure. They are not a claim that the HTTP decoder refused to pay.

## Artifacts

- `experiments/move-37-2-research-probe/corpus/live-endpoints.json`
- `experiments/move-37-2-research-probe/corpus/github-repos.json`
- `experiments/move-37-2-research-probe/probe.py`
- `experiments/move-37-2-research-probe/probe-report.json`
- `experiments/move-37-2-research-probe/transcripts/` (exact request and response transcripts, headers, bodies, and curl traces)
- `experiments/move-37-2-research-probe/schema_check.mjs`
- `experiments/move-37-2-research-probe/schema-check.json`
- `experiments/move-37-2-research-probe/ranked-fixes.json`
- `experiments/move-37-2-research-probe/drafts/commons/draft_m37_resource_tags_over_max.json`
- `experiments/move-37-2-research-probe/drafts/commons/draft_m37_coingecko_expose_hides_payment_required.json`

## Ranked fixes

1. `https://pro-api.coingecko.com/api/v3/x402/onchain/search/pools` (n40). Both GETs (`2026-12-02T20:24:01Z`, `2026-12-02T20:29:11Z`) were HTTP 402 with `Access-Control-Allow-Origin: *` and `Access-Control-Expose-Headers: link, per-page, total`. `PAYMENT-REQUIRED` was not in that list. Body sha256 `476a9bd899c78bc2cdf54e5bdf126ebc728df2f93b368798382be09590a2f08c` both times. Schema parse succeeded. Three accepts, amount `5000`. This was the only paid endpoint in the cohort that set an allow-origin and left `PAYMENT-REQUIRED` out of the expose list. Curl measured the headers. No browser was opened. The v2 HTTP transport spec says a cross-origin fetch cannot read `PAYMENT-REQUIRED` unless the expose list names it.
   On the 402, set Access-Control-Expose-Headers to link, per-page, total, PAYMENT-REQUIRED, PAYMENT-RESPONSE.
   Keep Access-Control-Allow-Origin: *. A browser fetch cannot read the price while the expose list names only link, per-page, and total.

2. `https://websearch.use.x402atlas.com/search` (n49). 15 `resource.tags`, same array on both GETs. Amount `10000` on all 4 accepts. Body text says `$0.01 per call`. Body sha256 matched across passes.
   Cut resource.tags from 15 entries to at most 5. Each kept tag must be printable ASCII and at most 32 characters.
   Leave scheme, network, amount, asset, payTo, and maxTimeoutSeconds as they are. PaymentRequiredV2Schema rejects the whole 402 when the array is longer.

3. `https://edgar.apitoll.cloud/v1/edgar/filings` (n44). 9 `resource.tags`, same array on both GETs. Amount `3000` on both accepts. Body text says `$0.003 per call`. Body sha256 matched across passes.
   Cut resource.tags from 9 entries to at most 5. Each kept tag must be printable ASCII and at most 32 characters.
   Leave scheme, network, amount, asset, payTo, and maxTimeoutSeconds as they are. PaymentRequiredV2Schema rejects the whole 402 when the array is longer.

4. `https://crypto.apitoll.cloud/v1/crypto/price` (n39). 8 `resource.tags`, same array on both GETs. Amount `1000` on both accepts. Body text says `$0.001 per call`. Body sha256 matched across passes.
   Cut resource.tags from 8 entries to at most 5. Each kept tag must be printable ASCII and at most 32 characters.
   Leave scheme, network, amount, asset, payTo, and maxTimeoutSeconds as they are. PaymentRequiredV2Schema rejects the whole 402 when the array is longer.

5. `https://api.bitrefill.com/x402/gift-cards/search` (n41). 6 `resource.tags`, same array on both GETs. Six accepts use amount `2000` and the lnbtc accept uses amount `4000`. Those payment fields matched. The lnbtc `extra.invoice` changed between the GETs, and the body sha256 changed. The invoice is not the defect.
   Cut resource.tags from 6 entries to at most 5. Each kept tag must be printable ASCII and at most 32 characters.
   Leave scheme, network, amount, asset, payTo, and maxTimeoutSeconds as they are. PaymentRequiredV2Schema rejects the whole 402 when the array is longer.

Tag lists, hashes, and transcript paths are in the draft unit. The spec cap is in `specs/x402-specification-v2.md` at the same commit: max 5 entries, each printable ASCII, max 32 characters. `sanitizeTags` in the bazaar facilitator keeps the first 5 valid tags for cataloging. That path does not reject the 402.

## Not drafted

- n35 `https://blockrun.ai/api/v1/chat/completions`. The probe flagged `header-body-conflict` because the JSON body has no `resource` object. The header `resource.url` is that same URL. Header and body accepts matched on scheme, network, amount `2000`, asset, payTo, maxTimeoutSeconds, and extra name `USD Coin` version `2`, on pass 1 (`2026-12-02T20:24:01Z`) and pass 2 (`2026-12-02T20:24:03Z`). Body sha256 `37aec726f94bf0e2054a3a2c67ede532ffe9b47b25ceb8a75f473615921f6819` matched across passes. The HTTP spec says response bodies are a server implementation concern and the protocol object is in the headers. Schema parse succeeded. No unit.
- n29 `https://keyring-agent.blockchhub.link/api/send-native` and n30 `https://keyring-agent.blockchhub.link/api/send-token`. Pass 1 headers include empty objects for `eip2612GasSponsoring` and `erc20ApprovalGasSponsoring`. The spec table says each extension value has required `info` and `schema`. `PaymentRequiredV2Schema` types `extensions` as an open record, and safeParse succeeded. No client refusal was measured. Not refetched as a unit.
- n42 `https://laso.finance/auth`. `Access-Control-Expose-Headers` lists docs and rate-limit names and does not list `PAYMENT-REQUIRED`. `Access-Control-Allow-Origin` is absent. The transport spec says that without an allow-origin the browser hides the whole response, and a server may refuse browser origins. Not ranked.
- MCP cohort. `declaredDialect` in `modelcontextprotocol/typescript-sdk` commit `5ee54ee30ddc00a914a3d981880f87fdce0e6246`, file `packages/core-internal/src/validators/dialects.ts`, accepts draft-07, draft-06, 2019-09, and 2020-12. This probe found no tools/list failure to hang a unit on.
- The other paid endpoints that omit `Access-Control-Allow-Origin` were not ranked. The spec treats that as a choice to refuse browser origins. Only n40 opted in and then hid the payment header.

## Limits

- Star counts and open-issue counts in `corpus/github-repos.json` are Scout's, fetched 11:03 AM Pacific, 2 December 2026. This run did not re-count them.
- Repo files actually read: `x402-foundation/x402` at `c0b465d57feaa53422ab92b835f8e50b32be836d` (schema, HTTP decoder, HTTP client, bazaar `sanitizeTags`, v2 spec, HTTP transport spec) and `modelcontextprotocol/typescript-sdk` dialects file at `5ee54ee30ddc00a914a3d981880f87fdce0e6246`. The other 23 repos in the cohort were not opened.
- n40's browser consequence is the transport spec applied to the measured headers. This run did not open a browser.
- Schema check is a local zod replay of the published rules, not an import of `@x402/core`.
