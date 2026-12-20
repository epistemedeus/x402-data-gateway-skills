---
name: x402-bazaar-check
description: Check an unpaid x402 402 for extensions.bazaar discoverability, three header byte counts, and CAIP-2 payment terms. Use before expecting Coinbase Bazaar to index a route.
license: MIT
compatibility: Requires Python 3. Probes are unpaid GET, HEAD, and OPTIONS. No wallet, signature, payment, or telemetry.
metadata:
  author: neomorphic
  version: "0.1.0"
---

# Check x402 Bazaar discoverability

Check one or more resource URLs with the zero-dependency CLI in this public repository. Do not pay, sign, attach a wallet, or send a request body. The command exit code is the result: 0 has no error, 1 has a failed check, and 2 means the arguments are not usable.

This skill is `skills/x402-bazaar-check` in `epistemedeus/x402-data-gateway-skills`. The skills CLI reads `skills/<name>/SKILL.md`. It is not marked `metadata.internal`.

Coinbase x402 Bazaar has no submit form. Indexing happens only when the unpaid 402 exposes valid `extensions.bazaar` metadata and one payment has settled through the CDP facilitator with `paymentPayload.resource`. This command checks the unpaid challenge. It does not settle a payment. `challengeReady` is not a catalog listing.

## Run the check

From a checkout of this repository:

```bash
python3 actions/x402-bazaar-check/x402_bazaar_check.py --urls https://example.com/replace-with-your-route --json
```

`https://example.com/replace-with-your-route` is a placeholder. Pass the real resource URL. The command sends GET, HEAD, and OPTIONS. Each request includes a QA marker header set to 1 and a User-Agent that names contact@neomorphic.io.

A skill-only install copies this directory and does not copy `actions/`. Clone `https://github.com/epistemedeus/x402-data-gateway-skills` to obtain `actions/x402-bazaar-check/x402_bazaar_check.py`.

## Check a saved 402 offline

Did the server put the Bazaar declaration in the response header? Save the base64 value of `PAYMENT-REQUIRED` as `payment-required.b64` and the JSON body from that response as `payment-required.json`.

Download the [single Python file](https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/98ca9830965560d216a92010ba8488a9e80705c9/actions/x402-bazaar-check/x402_bazaar_check.py) beside the two captures. Its SHA-256 is `15b0154df12bc8609ab8509444150a497ac86c024c21a55fb04701cc51a0e881`.

```bash
python3 x402_bazaar_check.py --saved-header payment-required.b64 --saved-body payment-required.json
```

If the result is `body_only`, keep `extensions.bazaar` when the server serializes the header. Save a fresh response and check for `matching`. The captures stay on your machine.

For one exact Base USDC GET offer, [compare saved Bazaar and CDP prices offline](https://gist.github.com/epistemedeus/ae7573b6cabde6e8c4f7ef93dccca6ab/9442714cfc0c5d074a3179ed44b4cd387e47ffb8) using the listing's own example. A match cannot authorize payment. Stop if the quote exceeds the buyer's original limit, even after a refresh.

## Rules

1. HTTP 402 on GET. Any other status fails. CDP description: https://docs.cdp.coinbase.com/x402/bazaar
2. Decode `PAYMENT-REQUIRED` and report three byte counts: raw header line, header value, and full header block. A raw line or header block over 8,190 bytes fails. Above 6,500 bytes warns. Background: https://github.com/x402-foundation/x402/issues/3803
3. `extensions.bazaar` needs `info` and `schema`. Validate HTTP or MCP input, output when present, and the info object against the schema. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md
4. `accepts[].network` must be CAIP-2. `accepts[].amount` must be a decimal string of atomic units. Do not convert the amount and do not invent a price, a payee, an asset, or a network. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/x402-specification-v2.md

When an error is present, copy the `fixSnippet.paymentRequired` JSON and replace every angle-bracket placeholder with the server's own terms. The same failure adds one next step with these links:

- https://neomorphic.io/lab/conformance-index/
- https://samedaydesk.com/start.md

A passing report does not include the snippet or those links.

## Install

Pinned CLI install. The package pin is `skills@1.10.1`. Pass a full 40-character git commit when you need a frozen tree.

```bash
npx --yes skills@1.10.1 add epistemedeus/x402-data-gateway-skills --skill x402-bazaar-check --yes
```

Confirm `verification-card.json` in this directory before you run the checker. Each `files[].sha256` is the SHA-256 of that file's bytes. `fingerprint` is the SHA-256 of the sorted `path:sha256` lines joined by a newline.

This file can also be installed from a git tree URL that includes a full 40-character commit SHA: `https://github.com/<owner>/<repo>/tree/<commit>/skills/<name>`. Do not claim a skills.sh directory page lists this skill until a fetch of that page shows it.

## Boundaries

Contact is contact@neomorphic.io. The check is free. It does not set a price, a payee, or a payment URL.
