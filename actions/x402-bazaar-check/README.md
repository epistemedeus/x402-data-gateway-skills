# x402 bazaar check

Zero-dependency MIT GitHub Action and Python 3 CLI. It probes an x402 resource URL and reports whether the unpaid HTTP 402 challenge can be cataloged by Coinbase x402 Bazaar.

The Python CLI checks an unpaid challenge. Use the separate catalog lookup below to see where buyers can find a listed URL.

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

### Find a GET route without a tag

Copy the public URL and `payTo` from the merchant record, preserving case. Run the buyer's search twice. The second request adds the public recipient. The URL stays local.

```bash
(
  set -eo pipefail
  url='https://seller.example/read'
  words='read'
  payTo='YOUR_PUBLIC_PAYTO'
  find_get() {
    curl -fsSG --max-time 15 'https://api.cdp.coinbase.com/platform/v2/x402/discovery/search' \
      --data-urlencode "query=$words" -d limit=20 "$@" |
    jq -e --arg url "$url" --arg p "$payTo" '
      if (.resources|type) != "array" or (.partialResults|type) != "boolean"
         or any(.resources[]; (.resource|type) != "string")
      then error("Unexpected discovery response")
      else {shown:(.resources|length), partialResults,
        found:any(.resources[]; .resource == $url
          and .extensions.bazaar.info.input.method == "GET"
          and any(.accepts[]; .payTo == $p))}
      end'
  }
  find_get
  find_get --data-urlencode "payTo=$payTo"
)
```

If only the second result says `found: true`, give the buyer the recipient filter. We saw an eight-result miss turn into one exact match with `partialResults: false` both times. If both miss, check the full inventory below.

[Coinbase search parameters](https://github.com/coinbase/cdp-sdk/blob/91e48a6f775d14d0f45292583829e39b59596c21/typescript/packages/cdp-sdk/src/openapi-client/generated/coinbaseDeveloperPlatformAPIs.schemas.ts#L17055-L17101)

## Is a paid route missing?

Use a fresh folder. In `expected.txt`, list one paid route per line, like `GET https://seller.example/read`. Keep the exact method and path. Count free pages, metadata and aliases separately. Put sample inputs from `extensions.bazaar.info.input.queryParams` aside when the catalog stores a bare URL.

Save each page from `GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/merchant` with your public `payTo`, `limit=100` and offsets 0, 100, ... up to the total. For 112 entries, save `merchant-0.json` and `merchant-100.json`. Set the same recipient below and compare locally.

```bash
(
  shopt -s failglob
  jq -es --arg owner 'YOUR_PUBLIC_PAYTO' --rawfile expected expected.txt '
    def route: test("^[A-Z]+ https://[^[:space:]?#]+$");
    ($expected | split("\n") | map(sub("\r$";"") | select(length > 0))) as $want
    | sort_by(.pagination.offset) | .[0].pagination.total as $n
    | if ($want | length) == 0 or any($want[]; route | not)
      then error("Check expected.txt") else . end
    | if ($n|type) != "number" or $n < 0 or $n != ($n|floor)
        or length != ([1,($n/100|ceil)] | max)
        or any(to_entries[]; (.key*100) as $i | .value |
          .payTo != $owner or .pagination.offset != $i or .pagination.limit != 100
          or .pagination.total != $n or (.resources|type) != "array"
          or (.resources|length) != ([100, $n-$i]|min))
      then error("Check merchant pages") else . end
    | [.[] | .resources[] | .extensions.bazaar.info.input.method as $m |
        if (.accepts|type) != "array" or (any(.accepts[]; .payTo == $owner)|not)
          or ($m|type) != "string" or (.resource|type) != "string"
        then error("Check route and payee") else $m+" "+.resource end] as $seen
    | if ($seen|unique|length) != $n or any($seen[]; route|not)
      then error("Check merchant routes") else . end
    | {indexed:$n, missing:($want - $seen)}
  ' merchant-*.json
)
```

An empty `missing` list means every expected pair was present. For an indexed route a buyer still cannot find, compare the text, tag and recipient results above.

## Does the catalog match the quote?

**Stop if the quote exceeds the buyer's original limit.** For example, a 50,000 atomic unit quote exceeds a 5,000 limit even if the listing catches up. A match never authorizes payment.

Save both files from the [pinned comparator](https://gist.github.com/epistemedeus/ae7573b6cabde6e8c4f7ef93dccca6ab/9442714cfc0c5d074a3179ed44b4cd387e47ffb8) together. Try this free offline example with Python 3.11+ in that directory. It uses synthetic data and needs no wallet or service.

```sh
python3 test_compare_bazaar.py
python3 - <<'PY'
from test_compare_bazaar import ROUTE, documents
from compare_bazaar import compare
merchant, validation = documents()
merchant["resources"][0]["accepts"][0]["amount"] = "5000"
print(compare(merchant, validation, ROUTE))
PY
```

Expect `price_difference` with `listedAtomic` 5000 and `validatedAtomic` 50000. For your own check, use two trusted captures taken close together. The Action report contains neither.

- `merchant.json` is the Bazaar merchant response with one matching GET row.
- `validation.json` is the CDP endpoint validation response for that route with the listing's `extensions.bazaar.info.input.queryParams` encoded in the URL.

Replace the URL below with the exact listed HTTPS route without its query. The CLI compares one exact Base USDC offer per side for the same recipient and example.

```sh
python3 compare_bazaar.py merchant.json validation.json https://seller.example/read
```

| Exit | Result | Decision |
| --- | --- | --- |
| 0 | `match` | Check the buyer's actual input, quote and limit separately. |
| 1 | `price_difference` | Check input pricing, route settings and docs. Compare `listedUpdated` and `indexLastCrawled` with the change time. The difference alone cannot establish why. |
| 2 | `unverified` | Draw no price conclusion. Check the example, recipient, active index and successful validation. Resolve duplicate rows, keys or offers. |

If reporting a discrepancy, share only the public route, safe example, UTC times, amounts, last crawl, buyer impact and a control route. Keep raw captures and private data out. Repeat with fresh captures for the same example.

## Check a saved 402 offline

Did the server put the Bazaar declaration in the response header? Save the base64 value of `PAYMENT-REQUIRED` as `payment-required.b64` and the JSON body from that response as `payment-required.json`.

```sh
python3 actions/x402-bazaar-check/x402_bazaar_check.py --saved-header payment-required.b64 --saved-body payment-required.json
```

- `body_only` means that header readers miss the declaration. Keep `extensions.bazaar` when building the header, then compare a fresh pair.
- `matching` means both declarations agree. `no_mirror` means the header has the declaration and there is no copy in the body. You can also omit `--saved-body` to inspect the header alone.
- Add `--json` for a machine-readable decision. Exit 0 means the comparison passed, 1 identifies a mismatch or missing wire data, and 2 means the saved inputs or options need correction.

Run the included example with `python3 actions/x402-bazaar-check/test_saved_header_body.py` to see the original failure and the correction with fictional data.

## What it sends

For each URL it sends three requests, in order: GET, HEAD, OPTIONS.

Request headers are `User-Agent`, `Accept`, a QA marker header set to 1, and `Connection: close`. The User-Agent cites contact@neomorphic.io. No other request headers are added. Public HTTP is refused. Loopback HTTP is available with `--allow-loopback` for a local fixture.

## What it checks

1. GET returns HTTP 402. A different status is an error. Spec: https://docs.cdp.coinbase.com/x402/bazaar
2. `PAYMENT-REQUIRED` is present and decodes to a JSON object. The value may be raw JSON or base64, including base64url. A 402 body is read only when the header is absent, and that absence stays an error because x402 v2 puts the challenge in the header.
3. Header byte accounting has three counts, taken from the raw response bytes:
   - raw line: the `PAYMENT-REQUIRED` header line, including the CRLF
   - value: the header value after the colon, without surrounding whitespace or the CRLF
   - header block: the status line, every header line, and the blank line that ends the header
   A canonical line is 20 bytes longer than its value (`PAYMENT-REQUIRED: ` plus CRLF). A raw line or the header block over 8,190 bytes is an error. A size above 6,500 and at or under 8,190 is a warning. Background: https://github.com/x402-foundation/x402/issues/3803
4. `extensions.bazaar.info` and `extensions.bazaar.schema`. HTTP input needs `type` and `method`. GET, HEAD, and DELETE do not carry `body` or `bodyType`. POST, PUT, and PATCH need `bodyType` and `body`. MCP input needs `toolName` and `inputSchema`. `output`, when present, needs a `type` string. The schema must require `input`. Info is checked against that schema for type, const, enum, properties, required, and additionalProperties. External `$ref` and `$id` values are errors. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md
5. `accepts` pricing fields. `network` must be CAIP-2 (`namespace:reference`). `amount` must be a decimal string of atomic token units with no leading zero, sign, or fraction. `scheme`, `asset`, `payTo`, and `maxTimeoutSeconds` must be present and well typed. Observed values are copied into the fix snippet when they already match. Invalid values become angle-bracket placeholders. This command does not convert an amount to a currency, and it does not invent a price, a payee, an asset, or a network. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/x402-specification-v2.md

`resource.serviceName`, `resource.tags`, and `resource.iconUrl` follow the facilitator soft-drop rules and are warnings. An invalid `routeTemplate` is a warning because facilitators fall back to the concrete path. A missing JSON Schema `$schema` of `https://json-schema.org/draft/2020-12/schema` is a warning.

## Failure output

An error produces two extra fields:

- `fixSnippet.paymentRequired`: a copy-paste JSON object for a v2 challenge. Angle-bracket strings are placeholders. The `placeholders` array names them. A placeholder is not a price and not a payee.
- `nextStep`: one note and these two links, once per failed run:
  - https://neomorphic.io/lab/conformance-index/
  - https://samedaydesk.com/start.md

A report with no errors omits both the snippet and the next step. Warnings alone do not add them. `--strict` makes warnings fail the process and still does not add the next step unless an error is present.

## CLI

Requires Python 3 on PATH. No install.

```bash
python3 actions/x402-bazaar-check/x402_bazaar_check.py \
  --urls https://example.com/replace-with-your-route \
  --json
```

`example.com` in that command is a placeholder. Replace it before a run. Repeat `--urls`, or separate URLs with commas or newlines. `--targets targets.json` reads a JSON list of URL strings or objects with a `url` field. At most 16 URLs are accepted.

`--timeout 20` sets the per-request timeout in seconds, from 1 to 60. `--output report.json` writes the JSON report. `--summary path.md` appends a markdown table. `--allow-loopback` permits a loopback fixture.

Exit 0 means no error. Exit 1 means a check failed. Exit 2 means the arguments are not usable.

## GitHub Action

```yaml
permissions:
  contents: read
jobs:
  bazaar:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/x402-data-gateway-skills/actions/x402-bazaar-check@REPLACE_WITH_REVIEWED_COMMIT_SHA
        with:
          urls: https://example.com/replace-with-your-route
```

Replace `REPLACE_WITH_REVIEWED_COMMIT_SHA` with the full SHA of a reviewed commit containing the action. This commit does not publish the action to GitHub Marketplace. Publish steps: https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace

The action does not call `POST /v2/x402/validate`. That CDP endpoint is a separate unpaid probe documented at https://docs.cdp.coinbase.com/x402/bazaar

Contact: contact@neomorphic.io
