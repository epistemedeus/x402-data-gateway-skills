# Wave 8 verification

Date: 2026-12-02. Branch: `cursor/wave-8-public-wire-watch-and-storefront-plan34-w8-wire-watch-storefront-20261202t2311z-4eda`. Base: `origin/main` at `ec78783`.

Nothing was paid. Every probe was an unpaid GET. No wallet, payment header, or request body was sent. `paid` is false and `readOnly` is true. The report does not contain the `PAYMENT-REQUIRED` value.

## Unit tests

```
python3 -m unittest tests.test_x402_wire_watch
```

Ran 24 tests in 4.046s. OK. Failures 0. Errors 0.

The 24 tests cover a clean pass, a line at 6500 bytes, a line at 8190 bytes, a line above 6500 bytes, a line above 8190 bytes, header-block warn and fail, CORS miss and wildcard, tags at 5 and tags above 5, baseline drift between 402 and 200, recovery back to the baseline, 5xx drift, badge JSON, and escalation gating. Escalation links are present only on an error whose loaded catalog record matched. A pass, a warning, and an unmatched error do not print them.

## Live smoke

Command:

```
python3 actions/x402-wire-watch/x402_wire_watch.py \
  --urls https://x402.klimalabs.com/api/catalog,https://neomorphic.io/commons/units.json \
  --json \
  --badge /tmp/wire-watch-badge.json \
  --summary /tmp/wire-watch-summary.md \
  --timeout-seconds 40
```

Exit code: 1.

`https://x402.klimalabs.com/api/catalog` returned HTTP 402. `PAYMENT-REQUIRED` value was 11560 bytes. The field `PAYMENT-REQUIRED: <value>` was 11578 bytes. The reconstructed line including CRLF was 11580 bytes. The response header block was 11904 bytes. `resource.tags` had 3 entries. `Access-Control-Expose-Headers` was absent.

`https://neomorphic.io/commons/units.json` returned HTTP 200. The same response was the catalog: 258 records. Its header block was 1295 bytes. It had no `PAYMENT-REQUIRED` header and no finding.

Matched catalog records, copied from that file, not invented:

- `ku_9bbb376b6e50f81960441e04b9d6b3c2` (`payment-required-header-too-large`)
- `ku_e31c883cc12e7fd084197e86774fed0e` (`cors-payment-headers-not-exposed`)

The 11904 byte header block did not get a second unit id, because the `PAYMENT-REQUIRED` line already matched. No loaded record matched a `resource.tags` cap of 5, and this response had 3 tags, so that check did not fail.

Locked handoff documents, unpaid GET, same session:

- `https://samedaydesk.com/start.md`: HTTP 200, `text/markdown; charset=utf-8`, 2365 bytes
- `https://ein.llc/skill.md`: HTTP 200, `text/markdown; charset=utf-8`, 6525 bytes

## Exact stdout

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
    },
    {
      "error": null,
      "exposeHeaders": null,
      "finalUrl": "https://neomorphic.io/commons/units.json",
      "headerBlockBytes": 1295,
      "kind": "auto",
      "paymentRequired": {
        "fieldBytes": 0,
        "lineBytes": 0,
        "present": false,
        "valueBytes": 0
      },
      "status": 200,
      "tagCount": null,
      "tagsChecked": false,
      "url": "https://neomorphic.io/commons/units.json"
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

## Badge

```json
{
  "color": "red",
  "label": "x402 wire watch",
  "message": "3 failing",
  "schemaVersion": 1
}
```

## Step summary

## x402 wire watch

Paid: false. Read-only GET. Errors: 3. Warnings: 0.

| Target | Status | Header block | PAYMENT-REQUIRED field | PAYMENT-REQUIRED line |
| --- | --- | --- | --- | --- |
| https://x402.klimalabs.com/api/catalog | 402 | 11904 | 11578 | 11580 |
| https://neomorphic.io/commons/units.json | 200 | 1295 | 0 | 0 |

### Findings

- error `payment_required_line_over_limit` PAYMENT-REQUIRED line is 11580 bytes (field 11578 bytes, value 11560 bytes). The line is over 8190 bytes. aiohttp fails a response header line over 8190 bytes (https://github.com/x402-foundation/x402/issues/3803). This monitor did not run aiohttp.
  Commons unit `ku_9bbb376b6e50f81960441e04b9d6b3c2`.
  Fix: Keep the encoded PAYMENT-REQUIRED header under 8 KB. Trim Bazaar input and output examples to one representative item and keep the schema; move long examples to your OpenAPI.
  seller_remediation: https://samedaydesk.com/start.md
  business_verification: https://ein.llc/skill.md
- error `response_header_block_over_limit` Response header block is 11904 bytes, over 8190.
  A single header line in this response already matched a catalog record. No second unit id was attached to the header block.
- error `cors_expose_headers_missing` Access-Control-Expose-Headers is (absent) and does not name PAYMENT-REQUIRED and PAYMENT-RESPONSE. Spec: https://raw.githubusercontent.com/x402-foundation/x402/main/specs/transports-v2/http.md.
  Commons unit `ku_e31c883cc12e7fd084197e86774fed0e`.
  Fix: Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE, allow PAYMENT-SIGNATURE in preflight, and answer OPTIONS with 2xx.
  seller_remediation: https://samedaydesk.com/start.md
  business_verification: https://ein.llc/skill.md
