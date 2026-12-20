---
name: x402-bazaar-check
description: Compare exact tag and text search results for a listed Bazaar URL, compare saved x402 headers and bodies offline, or check a public challenge.
license: MIT
compatibility: Python 3.12 with the standard library. Saved comparisons run offline. Live checks use HTTPS. Optional catalog comparison uses Bash, curl and jq.
metadata:
  version: "0.1.3"
  author: SameDayDesk
  openclaw:
    requires:
      bins:
        - python3
---

# Can a buyer see your Bazaar declaration?

Some servers shorten the x402 header to fit a size limit. The JSON body can look complete while a client reading the header misses the route. Check the two copies before making another request.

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

## Try the saved example

Run from this skill's directory.

```sh
python3 -B scripts/test_saved_header_body.py
```

The example uses temporary fictional files. It prints `body_only` for the shortened header and `matching` for the corrected one, then checks both results.

## Check a saved response

Use the base64 value of `PAYMENT-REQUIRED` and the JSON body from the same HTTP 402. Replace the paths with the caller's saved files.

```sh
python3 -B scripts/x402_bazaar_check.py --saved-header payment-required.b64 --saved-body payment-required.json --json
```

The files stay local. Read `decision` and use `nextStep` when present.

- `body_only` means the seller should preserve `extensions.bazaar` when building the header. Compare a fresh pair after the change.
- `differing` means the copies disagree. Generate both from the same declaration.
- `matching` means the declarations agree. `no_mirror` means the header carries the declaration without a body copy. To inspect just the header, omit `--saved-body`.

Exit 0 means this comparison passed. Exit 1 gives the finding. Exit 2 asks you to fix the inputs. Catalog presence is a separate check.

## Check a public route

Use this mode when the caller asks for a live check of a public HTTPS URL they are authorized to test. Substitute the complete resource URL, including any required public example parameters.

```sh
python3 -B scripts/x402_bazaar_check.py --urls 'https://seller.example/weather?city=Paris' --json
```

The checker sends unpaid GET, HEAD and OPTIONS requests to that URL and follows up to three redirects per method. It sends a QA marker and a tool identifier. Use public examples without credentials. Keep the caller's payment limit unchanged.

Report the first failed check and a concrete fix. For size problems, include the header value, header line and full header block byte counts. For payment terms, preserve the exact network string and atomic amount. Check whether the seller requires the fields the buyer needs.

[HTTP transport](https://github.com/x402-foundation/x402/blob/main/specs/transports-v2/http.md) · [Checker source and examples](https://github.com/epistemedeus/x402-data-gateway-skills/tree/df8b0ff5dcd1914d132a512668b967186cd16db8/actions/x402-bazaar-check)
