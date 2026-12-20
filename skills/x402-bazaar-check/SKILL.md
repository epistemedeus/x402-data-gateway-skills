---
name: x402-bazaar-check
description: Find a listed x402 route by its exact Bazaar tag, compare a saved PAYMENT-REQUIRED header and JSON body offline, or check a public challenge.
license: MIT
compatibility: Bash, curl and jq for catalog search. Python 3 with the standard library for offline comparisons and live URL checks.
metadata:
  author: neomorphic
  version: "0.1.3"
---

# Check x402 Bazaar discoverability

Choose a catalog lookup for a listed URL, an offline comparison for a saved response, or a live check for a public endpoint. Keep wallet and payment details out of the check.

## Listed but missing from search?

A buyer can look up an exact tag even when a search for the same words misses your URL.

Set `url` to your listed resource and `words` to one public tag, preserving case. This Bash example uses curl and jq. It sends the words to Coinbase twice and compares the URL locally.

```bash
(
  set -eo pipefail
  url='https://seller.example/read'
  words='url to markdown'
  for key in query tags; do
    curl -fsSG --max-time 15 'https://api.cdp.coinbase.com/platform/v2/x402/discovery/search' \
      --data-urlencode "$key=$words" -d limit=20 |
    jq -e --arg key "$key" --arg url "$url" '
      if (.resources|type) != "array" or (.partialResults|type) != "boolean"
         or any(.resources[]; (.resource|type) != "string")
      then error("Unexpected discovery response")
      else [.resources[].resource] as $urls |
        {filter:$key, rank:($urls|index($url)|if . == null then null else .+1 end),
         shown:($urls|length), partialResults}
      end'
  done
)
```

If only `tags` returns a rank, share the exact tag with the buyer. A rank of 1 means the first result. A `null` rank means the URL was absent from this page. When `partialResults` is true, more results exist.

[Coinbase search parameters](https://github.com/coinbase/cdp-sdk/blob/91e48a6f775d14d0f45292583829e39b59596c21/typescript/packages/cdp-sdk/src/openapi-client/generated/coinbaseDeveloperPlatformAPIs.schemas.ts#L17055-L17101)

## Run the check

Use a public example that accepts unpaid requests. Exit 0 means the checks passed, 1 indicates a failed check and 2 indicates invalid input. `challengeReady` describes the unpaid challenge. Use the catalog lookup above to check visibility.

From a checkout of this repository:

```bash
python3 actions/x402-bazaar-check/x402_bazaar_check.py --urls https://example.com/replace-with-your-route --json
```

`https://example.com/replace-with-your-route` is a placeholder. Pass the real resource URL. The command sends GET, HEAD, and OPTIONS. Each request includes a QA marker header set to 1 and a User-Agent that names contact@neomorphic.io.

For a skill-only install, use the single file below. Run it from its folder and replace `actions/x402-bazaar-check/x402_bazaar_check.py` with `x402_bazaar_check.py`.

## Check a saved 402 offline

Did the server put the Bazaar declaration in the response header? Save the base64 value of `PAYMENT-REQUIRED` as `payment-required.b64` and the JSON body from that response as `payment-required.json`.

Download the [single Python file](https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/ee028b47c0aa56539d60e0c0f1c4bdfdccb551c5/actions/x402-bazaar-check/x402_bazaar_check.py) beside the two captures. Its SHA-256 is `3fe6aaf3a0ee548a75609c224c2e31e6d1c5b29285755c27cbc52a49d4397700`.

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
