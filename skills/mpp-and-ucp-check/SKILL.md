---
name: mpp-and-ucp-check
description: Classify one unpaid HTTPS endpoint as x402, mpp, dual, unpayable_402, or not_402, and lint a Universal Commerce Protocol discovery profile. Use before treating an HTTP 402 or HTTP 401 as a broken x402 challenge. MPP challenges stay in the mpp class. The probe is an unpaid GET or OPTIONS with X-Pilot-QA 1. It sends no payment header, no checkout call, and no tools call.
license: MIT
compatibility: Requires Python 3. No third-party packages. Payment probes are GET and OPTIONS. UCP probes are one GET of /.well-known/ucp.
metadata:
  author: neomorphic
  version: "0.1.0"
---

# Classify MPP, x402, and UCP

Use the zero-dependency CLI at `actions/mpp-and-ucp-check/mpp_ucp_check.py` in `epistemedeus/x402-data-gateway-skills`. A skill-only install does not copy `actions/`. Clone the repository, or use a git tree that contains that directory, before running the command.

Research method: x-twitter-agentic-research v1.8.

## Run

```bash
python3 actions/mpp-and-ucp-check/mpp_ucp_check.py \
  --url https://example.com/replace-with-your-route \
  --json
```

```bash
python3 actions/mpp-and-ucp-check/mpp_ucp_check.py \
  --ucp-origin https://www.example.com \
  --json
```

`example.com` in those commands is a placeholder. Pass the real URL or origin. Repeat either flag, or separate values with commas or newlines. At most 16 URLs and 16 origins are accepted. `--timeout 20` sets the per-request timeout in seconds, from 1 to 60. `--strict` makes warnings fail the process. `--allow-loopback` permits a loopback fixture. The GitHub Action does not enable loopback.

Every request sends `X-Pilot-QA: 1` and `User-Agent: mpp-and-ucp-check/0.1.0 (contact@neomorphic.io)`. Payment probes also send `Origin: https://example.com`. OPTIONS also sends `Access-Control-Request-Method: GET`. The client speaks HTTP/1.1. Redirects are not followed.

## Exit codes

- `0`: no error findings. Warnings can still be present. With `--strict`, warnings also fail.
- `1`: one or more error findings, or a warning when `--strict` is set.
- `2`: the arguments are not usable. No request is sent.

A passing report has `nextStep` set to null. An error adds one next step with these links:

- https://neomorphic.io/lab/
- https://samedaydesk.com/start.md

## Payment classes

The class is on `targets[].protocol`.

| Class | When |
| --- | --- |
| `x402` | HTTP 402 and a `PAYMENT-REQUIRED` header, with no MPP challenge. |
| `mpp` | HTTP 402 with `WWW-Authenticate` scheme `Payment` and no `PAYMENT-REQUIRED` header, or HTTP 401 whose problem code is `receipt_required`. |
| `dual` | HTTP 402 with both `PAYMENT-REQUIRED` and an MPP `Payment` challenge. |
| `unpayable_402` | HTTP 402 with neither signal. |
| `not_402` | Any other received status that is not an MPP challenge. |

A refused or failed probe has `protocol` null and an error finding. It is not class `not_402`.

Class `mpp` is a complete classification. Keep it. Do not rewrite an MPP challenge as a missing `PAYMENT-REQUIRED` failure. The shapes covered here include `WWW-Authenticate: Payment` on HTTP 402, as on `agents.tomba.io`, and HTTP 401 `receipt_required`, as on `tako.com`.

MPP parameters are read from the `Payment` challenge: `realm`, `intent`, `method`, `amount`, and `currency`. `amount` and `currency` may be those parameters or fields inside the base64url JSON `request` object. A direct parameter wins when both are present. A `receipt_required` response can be class `mpp` with an empty challenge list.

When `PAYMENT-REQUIRED` is present, `http11Bytes` records three sizes:

- `rawLineBytes`: the on-wire header line, including CRLF.
- `valueBytes`: the header value after the colon, with surrounding whitespace removed.
- `reconstructedLineBytes`: the length of `PAYMENT-REQUIRED: ` plus the value plus CRLF.

`fullHeaderBytes` is the status line, every header line, and the blank line that ends the header. It is recorded on every response. The three payment sizes are null when the header is absent. A raw line, reconstructed line, or header block over 8,190 bytes is an error. A size above 6,500 and at or under 8,190 is a warning.

Browser exposure is read from the GET response. `Access-Control-Expose-Headers` must name `PAYMENT-REQUIRED` for class `x402`, `WWW-Authenticate` for class `mpp`, and both for class `dual`. A wildcard star does not satisfy that requirement. Header names are compared without case sensitivity.

## UCP profile

`--ucp-origin` fetches only `https://<origin>/.well-known/ucp`. The check accepts a bare host, an origin, or that exact path. Any other path is rejected and is not requested. The linter checks:

- HTTP 200 and a JSON object.
- `ucp.version` as `YYYY-MM-DD`.
- Non-empty `ucp.services` and `ucp.capabilities` objects.
- Transport bindings `rest`, `mcp`, `a2a`, and `embedded`. `rest`, `mcp`, and `a2a` require an https endpoint. `embedded` does not.
- HTTPS integrity for endpoint, spec, schema, supported version, and payment-handler URLs. `http://` and scheme-relative URLs fail.

Checkout URLs inside the profile are not called. A redirect is not followed.

The unit fixtures are unpaid captures from 2026-12-03 of `www.ikea.com`, `www.chewy.com`, `www.glossier.com`, `www.allbirds.com`, and `www.sezane.com`, plus the `www.arhaus.com` HTTP 430 result. The Arhaus body is HTML, not profile JSON, and it is not stored. A 430 response is an invalid profile.

## GitHub Action

```yaml
permissions:
  contents: read
jobs:
  mpp-ucp:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/x402-data-gateway-skills/actions/mpp-and-ucp-check@REPLACE_WITH_REVIEWED_COMMIT_SHA
        with:
          url: https://example.com/replace-with-your-route
          ucp_origin: https://www.example.com
```

Replace `REPLACE_WITH_REVIEWED_COMMIT_SHA` with the full SHA of a reviewed commit that contains the action. Pass `url`, `ucp_origin`, or both. Marketplace branding is icon `globe` and color `green`.

## Boundaries

Contact is contact@neomorphic.io. The check is free. It does not set a price, a payee, or a payment URL. `paid`, `paymentHeadersSent`, `toolsCallSent`, and `checkoutCalls` stay 0.
