# Agent storefront lint

Zero-dependency MIT GitHub Action and Python 3 CLI. It reads a machine-readable agent storefront with unpaid GET requests.

It does not pay, does not send a payment header, and does not copy a `PAYMENT-REQUIRED` value, a price, or a payee into the report.

## What it checks

1. Case. It GETs `/auth.md` and `/AUTH.md`, and `/billing.md` and `/BILLING.md`, without following redirects. HTTP paths are case-sensitive: https://www.rfc-editor.org/rfc/rfc9110 . One spelling at HTTP 200 and the other at HTTP 404 is an error. Both at HTTP 404 is a warning.
2. Free GET claims in `auth.md`. A heading that says the routes are free, unpaid, or no-auth is scanned for same-host GET URLs. `POST` only lines are not requested. A URL with `{...}` or `<...>` is not expanded. If that document links an index whose JSON has a `routes` array, or `free` / `url` fields, those same-host routes are GETs too, up to 40 probes. A `paid` field is not requested. HTTP 402 with no `PAYMENT-REQUIRED` header is `free_get_402_missing_payment_required`. HTTP 402 that does include the header is a separate error, and the header value is not copied. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md
3. `/llms.txt`. A status other than HTTP 200, an empty body, an HTML body, or a redirect loop is an error. The format requires an H1: https://llmstxt.org/
4. `/.well-known/agent-card.json`. HTTP 200 must be a JSON object. HTTP 404 is a warning. Spec: https://a2a-protocol.org/latest/specification/
5. `/.well-known/x402`. HTTP 200 must be JSON. Resource URLs inside that document are not fetched. Draft, work in progress: https://datatracker.ietf.org/doc/html/draft-hawkins-x402-dns-discovery-03

## Commons catalog

Error findings name these documents. Warnings and a passing report do not.

- https://neomorphic.io/commons/units.json
- https://neomorphic.io/lab/
- https://samedaydesk.com/start.md
- https://ein.llc/skill.md

A unit id is copied only when the loaded catalog has exactly one record whose `extensions["neomorphic:code"]` equals the finding code. If none matches, the report says so and does not invent an id.

## Run

```bash
python3 actions/agent-storefront-lint/agent_storefront_lint.py --url https://example.com --json
```

`https://example.com` is a placeholder. Pass the storefront origin. Any URL on that origin is accepted, and the checks use the origin root.

`--json` prints the report. `--annotations` prints GitHub `::error::` and `::warning::` lines. `--strict` makes warnings fail. `--no-units` skips the catalog fetch. `--max-probes` is 0 to 40. Exit 0 means no errors, exit 1 means a failed check, and exit 2 means the arguments were not usable.

Public HTTP is refused. Loopback HTTP is allowed so a local fixture can run.

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/agent-storefront-lint@MAIN_OR_TAG
  with:
    url: https://example.com
```

Replace `MAIN_OR_TAG` with the ref that contains this action. This file does not publish a Marketplace listing.

Contact: contact@neomorphic.io
