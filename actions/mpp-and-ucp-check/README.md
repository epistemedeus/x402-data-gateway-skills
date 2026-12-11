# MPP and UCP check

Zero-dependency MIT GitHub Action and Python 3 CLI. It classifies an unpaid HTTP response as `x402`, `mpp`, `dual`, `unpayable_402`, or `not_402`, and it lints a Universal Commerce Protocol discovery profile.

Research method: x-twitter-agentic-research v1.8.

Marketplace branding for this action is icon `globe` and color `green`.

An MPP challenge is class `mpp`. Keep that class. The HTTP 402 shape is `WWW-Authenticate: Payment` with no `PAYMENT-REQUIRED` header, as observed on `agents.tomba.io`. The HTTP 401 shape is problem code `receipt_required`, as observed on `tako.com`.

## What it sends

Payment mode sends GET, then OPTIONS. UCP mode sends one GET to `https://<origin>/.well-known/ucp`.

Request headers are `User-Agent`, `Accept`, a QA marker header set to 1, and `Connection: close`. Payment requests also send `Origin: https://example.com`. OPTIONS also sends `Access-Control-Request-Method: GET`. The User-Agent is `mpp-and-ucp-check/0.1.0 (contact@neomorphic.io)`.

The client speaks HTTP/1.1. It does not follow redirects. It does not send a payment header, a request body, a checkout call, or a JSON-RPC tools call. Public HTTP is refused. Loopback HTTP is available with `--allow-loopback` for a local fixture. The GitHub Action does not enable loopback.

`paid`, `paymentHeadersSent`, `toolsCallSent`, and `checkoutCalls` in the report stay 0.

## Payment classes

| Class | Rule |
| --- | --- |
| `x402` | HTTP 402 with a `PAYMENT-REQUIRED` header and no MPP challenge. |
| `mpp` | HTTP 402 with `WWW-Authenticate` scheme `Payment` and no `PAYMENT-REQUIRED` header, or HTTP 401 with problem code `receipt_required`. |
| `dual` | HTTP 402 with both `PAYMENT-REQUIRED` and an MPP `Payment` challenge. |
| `unpayable_402` | HTTP 402 with neither signal. This is an error. |
| `not_402` | Any other received status that is not an MPP challenge. |

A refused or failed probe has `protocol` null and an error finding. It is not class `not_402`.

The `Payment` challenge records `realm`, `intent`, `method`, `amount`, and `currency`. Amount and currency are read from those parameters or from the base64url JSON `request` object. A direct parameter wins when both are present. A `receipt_required` response can be class `mpp` with zero challenges. A body field such as `error.code = payment_required` does not move an MPP challenge into class `x402`.

When `PAYMENT-REQUIRED` is present, `http11Bytes` stores three sizes:

- `rawLineBytes`: the on-wire header line, including CRLF.
- `valueBytes`: the value after the colon, with surrounding whitespace removed.
- `reconstructedLineBytes`: the length of the canonical line `PAYMENT-REQUIRED: ` plus the value plus CRLF.

`fullHeaderBytes` is the whole header block, including the status line and the blank line. The three payment sizes are null when `PAYMENT-REQUIRED` is absent. A raw line, reconstructed line, or header block over 8,190 bytes is an error. A size above 6,500 and at or under 8,190 is a warning.

Browser exposure uses the GET response. `Access-Control-Expose-Headers` must list `PAYMENT-REQUIRED` for `x402`, `WWW-Authenticate` for `mpp`, and both for `dual`. Matching ignores case. A wildcard star does not count as naming either header. Spec: https://fetch.spec.whatwg.org/#http-access-control-expose-headers

MPP challenge shape: https://mpp.dev/protocol/challenges and https://datatracker.ietf.org/doc/draft-httpauth-payment/

x402 header shape: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/x402-specification-v2.md

## UCP discovery profile

The origin may be `www.example.com`, `https://www.example.com`, or `https://www.example.com/.well-known/ucp`. Any other path is rejected and is not requested.

The linter requires:

1. HTTP 200 and a JSON object with a `ucp` object.
2. `ucp.version` as `YYYY-MM-DD`.
3. Non-empty `ucp.services` and `ucp.capabilities` objects.
4. Each service binding has `version`, `spec`, `transport`, and `schema`. Transport is `rest`, `mcp`, `a2a`, or `embedded`. `rest`, `mcp`, and `a2a` require an https endpoint. `embedded` does not.
5. HTTPS integrity. Endpoint, spec, schema, supported-version, and payment-handler URLs use `https`. `http://` and scheme-relative URLs fail.

A redirect is an error. The Location is not requested. Checkout URLs named by the profile are not called.

Spec: https://ucp.dev/2026-08-25/specification/overview/

The tests load unpaid captures from 2026-12-03:

| Origin | Live result |
| --- | --- |
| `https://www.ikea.com/.well-known/ucp` | HTTP 200 JSON, version `2026-04-08` |
| `https://www.chewy.com/.well-known/ucp` | HTTP 200 JSON, version `2026-01-23` |
| `https://www.glossier.com/.well-known/ucp` | HTTP 200 JSON, version `2026-08-25` |
| `https://www.allbirds.com/.well-known/ucp` | HTTP 200 JSON, version `2026-08-25` |
| `https://www.sezane.com/.well-known/ucp` | HTTP 200 JSON, version `2026-01-23` |
| `https://www.arhaus.com/.well-known/ucp` | HTTP 430 HTML, no profile JSON |

The five JSON bodies are in `fixtures/ucp/`. The Arhaus HTML body is not stored. `fixtures/ucp/manifest.json` records its status, size, and SHA-256. An HTTP 430 body is an invalid profile.

## Failure output

An error sets `nextStep` to one note and these links:

- https://neomorphic.io/lab/
- https://samedaydesk.com/start.md

A report with no errors omits the next step. Warnings alone do not add it. `--strict` makes warnings fail the process and still does not add the next step unless an error is present.

## CLI

Requires Python 3 on PATH. No install.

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

`example.com` in those commands is a placeholder. Replace it before a run. Repeat the flags, or separate values with commas or newlines.

`--timeout 20` sets the per-request timeout in seconds, from 1 to 60. `--output report.json` writes the JSON report. `--summary path.md` appends a markdown table. `--allow-loopback` permits a loopback fixture. `--strict` fails the process on warnings.

Displayed URLs omit query strings and fragments. Requests retain the selected URL query.

Exit 0 means no error. Exit 1 means a check failed. Exit 2 means the arguments are not usable.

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

Replace `REPLACE_WITH_REVIEWED_COMMIT_SHA` with the full SHA of a reviewed commit containing the action. Pass `url`, `ucp_origin`, or both. This commit does not publish the action to GitHub Marketplace.

Outputs are `ok`, `protocol`, `error_count`, `warning_count`, and `json`.

## Tests

```bash
python3 actions/mpp-and-ucp-check/test_mpp_ucp_check.py
```

The tests are local. They do not call the network. They cover x402, MPP HTTP 402, MPP HTTP 401 `receipt_required`, dual protocol, unpayable 402, a wildcard CORS failure, and valid and invalid UCP profiles, including the six commercial captures.

Contact: contact@neomorphic.io
