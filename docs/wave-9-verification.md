# Wave 9 verification

Date: 2026-12-03 (UTC). Branch: `cursor/wave-9-public-storefront-and-acp-lint-plan34-w9-storefront-acp-lint-20261202t2356z-167a`. Base: `origin/main` at `cb1ffc7` (merge of pull request 38; parent `9da1d31` is the merge of pull request 40). Pull request 37 is an ancestor of that base.

Nothing was paid. Every live probe was an unpaid GET. No wallet, `PAYMENT-SIGNATURE`, `X-PAYMENT`, or request body was sent. Reports set `paid` to false and `readOnly` to true. `PAYMENT-REQUIRED` values were not copied. Byte lengths were recorded.

`git merge-base --is-ancestor origin/main HEAD` is true. Main was not pushed. No pull request was opened.

## Unit tests

Public checker suite:

```
python3 -m unittest tests.test_agent_storefront_lint tests.test_acp_feed_lint tests.test_x402_wire_watch tests.test_a2a_card_lint tests.test_mcp_wire_check
```

Ran 68 tests. OK. Failures 0. Errors 0.

| Module | Tests |
| --- | --- |
| `tests.test_agent_storefront_lint` | 14 |
| `tests.test_acp_feed_lint` | 9 |
| `tests.test_x402_wire_watch` | 24 |
| `tests.test_a2a_card_lint` | 7 |
| `tests.test_mcp_wire_check` | 14 |

Repository Node suite, which is `npm test`:

```
node --test tests/*.test.mjs
```

tests 184, pass 176, fail 0, cancelled 0, skipped 8, todo 0. Duration 14441 ms.

The 8 skips are the pre-existing optional checkouts, not failures:

- pinned Hermes producer: optional pinned Hermes checkout not configured
- three ein-llc activation tests: `EIN_LEAN_ROOT` and `HERMES_BIN` not set
- optional actual merchant source replay: exact merchant checkout not supplied
- two samedaydesk task-result tests: `SAMEDAYDESK_CURRENT_MERCHANT` not set to checkout `838abb50ec9ddac9e93d39d9f8c91f1f3ca44a35`
- optional current producer replay: exact `65176654` merchant source not supplied

Skill directories with `SKILL.md`: 27. `tests/skills-validation.test.mjs` expects 27 and includes `neomorphic-lab-doctor`, `mcp-wire-check`, `a2a-card-lint`, `x402-wire-watch`, `agent-storefront-lint`, and `acp-feed-lint`. `tests/samedaydesk-antigravity.test.mjs` expects 27. `tests/received-useful-work-export.test.mjs` expects the catalog plus those names. `tests/recipes/inventory.json` lists the same 27 names. This coverage test passed:

```
node --test --test-name-pattern "recipe inventory|inventory rejects" tests/recipes/cases/00-inventory.test.mjs
```

tests 2, pass 2, fail 0.

Other suites that do not need the merchant checkout:

```
( cd consumers/open-webui-documentation && python3 -m unittest test_documentation_tool )
```

Ran 4 tests. OK.

```
node --test consumers/documentation-release-check/check.test.mjs plugins/public-careers-board/distribution.test.mjs skills/public-careers-board/recipe/boards.public.test.mjs experiments/board-notice/test/state-cleanup.test.mjs experiments/board-notice/test/journey.test.mjs
```

tests 53, pass 53, fail 0.

Not executed, because the pinned merchant tree is absent (`../x402-url-extractor` missing and `S88_MERCHANT_SOURCE_DIR` unset): `tests/recipes/cases/00-inventory.test.mjs` test "merchant pin checkout is present", and the other `tests/recipes/cases/*.test.mjs` files. `consumers/blockchainiq-vercel` has no `node_modules`, so its `npm test` was not run. Those consumers were not edited.

## Live smoke

### Catalog wire

```
python3 actions/x402-wire-watch/x402_wire_watch.py \
  --urls https://x402.klimalabs.com/api/catalog \
  --json \
  --badge /tmp/wave9/wire-watch-badge.json \
  --summary /tmp/wave9/wire-watch-summary.md \
  --timeout-seconds 40
```

Exit code: 1.

`https://x402.klimalabs.com/api/catalog` returned HTTP 402. `PAYMENT-REQUIRED` was present. The value was 11560 bytes. The field was 11578 bytes. The line including CRLF was 11580 bytes. The response header block was 11904 bytes. `resource.tags` had 3 entries. `Access-Control-Expose-Headers` was absent. The value was not stored.

`https://neomorphic.io/commons/units.json` was the catalog fetch inside the same run: HTTP 200, 836524 bytes, 258 records.

Matched catalog records, copied from that file, not invented:

- `ku_9bbb376b6e50f81960441e04b9d6b3c2` (`payment-required-header-too-large`)
- `ku_e31c883cc12e7fd084197e86774fed0e` (`cors-payment-headers-not-exposed`)

The header-block finding did not receive a second unit id.
The snapshot below predates the finding wording update. The 8,190-byte reconstructed line limit is this watch's budget. aiohttp 3.14.5's compiled parser counts the field name and value bytes.

Exact stdout:

```json
{
  "contact": "contact@neomorphic.io",
  "errorCount": 3,
  "findings": [
    {
      "code": "payment_required_line_over_limit",
      "escalation": [
        {
          "role": "seller_remediation",
          "url": "https://samedaydesk.com/start.md"
        },
        {
          "role": "business_verification",
          "url": "https://ein.llc/skill.md"
        }
      ],
      "fieldBytes": 11578,
      "limit": 8190,
      "lineBytes": 11580,
      "message": "PAYMENT-REQUIRED line is 11580 bytes (field 11578 bytes, value 11560 bytes). The line is over 8190 bytes. aiohttp fails a response header line over 8190 bytes (https://github.com/x402-foundation/x402/issues/3803). This monitor did not run aiohttp.",
      "severity": "error",
      "unit": {
        "code": "payment-required-header-too-large",
        "fix": "Keep the encoded PAYMENT-REQUIRED header under 8 KB. Trim Bazaar input and output examples to one representative item and keep the schema; move long examples to your OpenAPI.",
        "id": "ku_9bbb376b6e50f81960441e04b9d6b3c2",
        "steps": [
          "Measure the header on every paid route (snippet).",
          "Shorten extensions.bazaar examples until each route is under 8,190 bytes; under 6 KB leaves room for more accepts entries.",
          "Add the check to CI so a new example cannot push a route back over."
        ],
        "title": "PAYMENT-REQUIRED header too large: buyers fail before they see your price"
      },
      "url": "https://x402.klimalabs.com/api/catalog",
      "valueBytes": 11560
    },
    {
      "code": "response_header_block_over_limit",
      "escalation": [],
      "headerBlockBytes": 11904,
      "limit": 8190,
      "message": "Response header block is 11904 bytes, over 8190.",
      "severity": "error",
      "unit": null,
      "unitNote": "A single header line in this response already matched a catalog record. No second unit id was attached to the header block.",
      "url": "https://x402.klimalabs.com/api/catalog"
    },
    {
      "code": "cors_expose_headers_missing",
      "escalation": [
        {
          "role": "seller_remediation",
          "url": "https://samedaydesk.com/start.md"
        },
        {
          "role": "business_verification",
          "url": "https://ein.llc/skill.md"
        }
      ],
      "message": "Access-Control-Expose-Headers is (absent) and does not name PAYMENT-REQUIRED and PAYMENT-RESPONSE. Spec: https://raw.githubusercontent.com/x402-foundation/x402/main/specs/transports-v2/http.md.",
      "missing": [
        "PAYMENT-REQUIRED",
        "PAYMENT-RESPONSE"
      ],
      "severity": "error",
      "unit": {
        "code": "cors-payment-headers-not-exposed",
        "fix": "Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE, allow PAYMENT-SIGNATURE in preflight, and answer OPTIONS with 2xx.",
        "id": "ku_e31c883cc12e7fd084197e86774fed0e",
        "steps": [],
        "title": "Browser buyers cannot see your x402 price: PAYMENT-REQUIRED is not exposed by CORS"
      },
      "url": "https://x402.klimalabs.com/api/catalog"
    }
  ],
  "infoCount": 0,
  "matchedUnitIds": [
    "ku_9bbb376b6e50f81960441e04b9d6b3c2",
    "ku_e31c883cc12e7fd084197e86774fed0e"
  ],
  "name": "x402-wire-watch",
  "ok": false,
  "paid": false,
  "readOnly": true,
  "strict": false,
  "targets": [
    {
      "error": null,
      "exposeHeaders": null,
      "finalUrl": "https://x402.klimalabs.com/api/catalog",
      "headerBlockBytes": 11904,
      "kind": "auto",
      "paymentRequired": {
        "fieldBytes": 11578,
        "lineBytes": 11580,
        "observedName": "Payment-Required",
        "present": true,
        "valueBytes": 11560
      },
      "status": 402,
      "tagCount": 3,
      "tagsChecked": true,
      "url": "https://x402.klimalabs.com/api/catalog"
    }
  ],
  "units": {
    "error": null,
    "records": 258,
    "source": "https://neomorphic.io/commons/units.json"
  },
  "version": "0.1.0",
  "warningCount": 0
}
```

### Apex storefront

```
python3 actions/agent-storefront-lint/agent_storefront_lint.py \
  --url https://apexfaucet.xyz/auth.md \
  --timeout 25 \
  --max-probes 40 \
  --json
```

Exit code: 1. `ok` false. Errors 3. Warnings 25. Report 21196 bytes. `unitsLoaded` true. `unitsRecords` 258. `method` GET. `strict` false.

`/auth.md` and `/AUTH.md` both returned HTTP 200 and 6532 bytes, so the uppercase/lowercase 404 mismatch did not fire. `/billing.md` and `/BILLING.md` both returned HTTP 404, which is `billing_absent` (warning), not a 200-versus-404 mismatch. `/llms.txt` returned HTTP 200 and 282972 bytes with no `llms.txt` finding, so it was not empty, HTML, or a redirect loop, and it had an H1. `/.well-known/agent-card.json` returned HTTP 200 JSON.

`/.well-known/x402` returned HTTP 200, 479992 bytes, `application/json`. The top-level `version` value was a string and `resources` was a list of 392 strings, so it matched neither the draft shape (`x402Version` integer plus `kind`) nor the legacy shape (`version` integer plus `resources` list). That is warning `x402_well_known_shape`. Resource URLs in that document were not fetched.

The advertised free GET `https://apexfaucet.xyz/api/free/web-read` returned HTTP 402 with `PAYMENT-REQUIRED` present (6808 bytes). The code is `free_get_returns_402`, not `free_get_402_missing_payment_required`. The header value was not copied. The missing-header case is covered by `tests/test_agent_storefront_lint.py` and did not occur on this live URL. `https://apexfaucet.xyz/.well-known/search?q={query}` was skipped as a template and was not requested. One probe, `https://apexfaucet.xyz/market-pulse`, hit the 25 second read timeout.

Error findings cited `https://neomorphic.io/commons/units.json` (258 records, no unit id matched, no id invented), `https://neomorphic.io/lab/`, `https://samedaydesk.com/start.md`, and `https://ein.llc/skill.md`. Warning findings have no remediation URL.

Documents:

| Path | Status | Bytes | Content type | Truncated | Error |
| --- | --- | --- | --- | --- | --- |
| `/auth.md` | 200 | 6532 | `application/octet-stream` | False |  |
| `/AUTH.md` | 200 | 6532 | `text/markdown; charset=utf-8` | False |  |
| `/billing.md` | 404 | 149 | `text/html; charset=utf-8` | False |  |
| `/BILLING.md` | 404 | 149 | `text/html; charset=utf-8` | False |  |
| `/llms.txt` | 200 | 282972 | `text/plain; charset=utf-8` | False |  |
| `/.well-known/agent-card.json` | 200 | 53744 | `application/json` | False |  |
| `/.well-known/x402` | 200 | 479992 | `application/json; charset=utf-8` | False |  |

Probes (37):

| URL | Status | PAYMENT-REQUIRED | Value bytes | Loop | Error |
| --- | --- | --- | --- | --- | --- |
| `https://apexfaucet.xyz/llms.txt` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/pricing.json` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/.well-known/x402` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/x` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/` | 404 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/x402/rehearse` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/chat-completions` | 405 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/evm-token-info` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/nft-info` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/exit-check` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/base-exit-check` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/arc-bundle` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/flight-deals` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/x1-payment` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/tx-explain` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/contract-flags` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/x1-agents` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/arc-immune` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/arc-impact` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/arc-verdict` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/arc-holders` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/spend-authority` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/wrong-pay` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/delivery-receipt` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/page-markdown` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/web-read` | 402 | True | 6808 | False |  |
| `https://apexfaucet.xyz/api/free/page-extract` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/page-snap` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/agent-site-search` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/peaq-machine-job-match` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/peaq-machine-hire-escrow` | 429 | False | 0 | False |  |
| `https://apexfaucet.xyz/api/free/peaq-machine-job-status` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/tx-check` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/delivery-score?url=https://apexfaucet.xyz/api/x402/page-markdown` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/domain-check?domain=example.com` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/pay-safe?payee=0x3600000000000000000000000000000000000000&chain=arc` | 200 | False | 0 | False |  |
| `https://apexfaucet.xyz/market-pulse` | transport | False | 0 | False | The read operation timed out |

Skipped:

| Reason | URL |
| --- | --- |
| template | `https://apexfaucet.xyz/.well-known/search?q={query}` |

Findings:

| Severity | Code | Unit | Message |
| --- | --- | --- | --- |
| warning | `billing_absent` |  | Both /billing.md and /BILLING.md returned HTTP 404. |
| warning | `x402_well_known_shape` |  | GET /.well-known/x402 returned a JSON object without the draft fields or the version and resources fields. Resource URLs in the document were not fetched. |
| error | `free_get_not_found` |  | GET https://apexfaucet.xyz/api/free/ was advertised as free and returned HTTP 404. |
| warning | `free_get_method_not_allowed` |  | GET https://apexfaucet.xyz/api/free/chat-completions returned HTTP 405. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/evm-token-info returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/nft-info returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/exit-check returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/base-exit-check returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/arc-bundle returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/flight-deals returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/x1-payment returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/tx-explain returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/contract-flags returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/arc-immune returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/arc-impact returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/arc-verdict returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/arc-holders returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/spend-authority returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/wrong-pay returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/delivery-receipt returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/page-markdown returned HTTP 429. The free claim was not confirmed. |
| error | `free_get_returns_402` |  | GET https://apexfaucet.xyz/api/free/web-read was advertised as free and returned HTTP 402. PAYMENT-REQUIRED is present (6808 bytes). The header value was not copied. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/page-extract returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/page-snap returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/agent-site-search returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/peaq-machine-job-match returned HTTP 429. The free claim was not confirmed. |
| warning | `free_get_rate_limited` |  | GET https://apexfaucet.xyz/api/free/peaq-machine-hire-escrow returned HTTP 429. The free claim was not confirmed. |
| error | `free_get_transport` |  | GET https://apexfaucet.xyz/market-pulse failed: The read operation timed out |

### Neomorphic storefront

```
python3 actions/agent-storefront-lint/agent_storefront_lint.py \
  --url https://neomorphic.io/llms.txt \
  --timeout 25 \
  --max-probes 40 \
  --json
```

Exit code: 0. `ok` true. Errors 0. Warnings 2. Report 2678 bytes. `unitsLoaded` true. `unitsRecords` 258. `method` GET. No probes. The report does not contain `https://neomorphic.io/lab/`, `https://samedaydesk.com/start.md`, `https://ein.llc/skill.md`, or `units.json`.

`/llms.txt` returned HTTP 200, 11062 bytes, `text/plain`, with no `llms.txt` finding. `/auth.md`, `/AUTH.md`, `/billing.md`, and `/BILLING.md` each returned HTTP 404 (warnings `auth_absent` and `billing_absent`). `/.well-known/agent-card.json` returned HTTP 200, 670 bytes. `/.well-known/x402` returned HTTP 200, 217 bytes, and matched the legacy shape, so it produced no finding. A separate unpaid GET of that document returned:

```json
{
  "version": 1,
  "resources": [],
  "instructions": "No x402 payable resources are currently published at this origin. Runtime HTTP 402 challenges remain authoritative if payable resources are introduced later."
}
```

Documents:

| Path | Status | Bytes | Content type | Truncated | Error |
| --- | --- | --- | --- | --- | --- |
| `/auth.md` | 404 | 12640 | `text/html; charset=UTF-8` | False |  |
| `/AUTH.md` | 404 | 12640 | `text/html; charset=UTF-8` | False |  |
| `/billing.md` | 404 | 12640 | `text/html; charset=UTF-8` | False |  |
| `/BILLING.md` | 404 | 12640 | `text/html; charset=UTF-8` | False |  |
| `/llms.txt` | 200 | 11062 | `text/plain; charset=UTF-8` | False |  |
| `/.well-known/agent-card.json` | 200 | 670 | `application/json; charset=UTF-8` | False |  |
| `/.well-known/x402` | 200 | 217 | `application/json; charset=utf-8` | False |  |

Findings:

| Severity | Code | Unit | Message |
| --- | --- | --- | --- |
| warning | `auth_absent` |  | Both /auth.md and /AUTH.md returned HTTP 404. |
| warning | `billing_absent` |  | Both /billing.md and /BILLING.md returned HTTP 404. |

## Locked documents

Unpaid GET in this same session. A direct GET of the Shopify help URL from this VM returned HTTP 403 from Cloudflare. The public help text still says: "When your store is eligible, agentic checkout in ChatGPT is active by default in your Shopify admin." Source: https://help.shopify.com/en/manual/online-sales-channels/agentic-storefronts/chatgpt

| URL | Status | Type | Bytes |
| --- | --- | --- | --- |
| `https://samedaydesk.com/start.md` | HTTP 200 | `text/markdown; charset=utf-8` | 2365 |
| `https://ein.llc/skill.md` | HTTP 200 | `text/markdown; charset=utf-8` | 6525 |
| `https://neomorphic.io/lab/` | HTTP 200 | `text/html; charset=UTF-8` | 16701 |
| `https://neomorphic.io/commons/units.json` | HTTP 200 | `application/json; charset=UTF-8` | 836524 |
| `https://developers.openai.com/commerce/specs/file-upload/products` | HTTP 200 | `text/html; charset=utf-8` | 449092 |

Contact: contact@neomorphic.io
