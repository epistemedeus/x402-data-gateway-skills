---
name: x402-bazaar-check
description: Check why a paid x402 route is missing from Bazaar. Compare a saved PAYMENT-REQUIRED header with its JSON body offline, or check a public URL for Bazaar metadata, header size, network and amount.
license: MIT
compatibility: Python 3.12 with the standard library. Saved comparisons run offline. Live checks use HTTPS.
metadata:
  version: "0.1.2"
  author: SameDayDesk
  openclaw:
    requires:
      bins:
        - python3
---

# Can a buyer see your Bazaar declaration?

Some servers shorten the x402 header to fit a size limit. The JSON body can look complete while a client reading the header misses the route. Check the two copies before making another request.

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

[HTTP transport](https://github.com/x402-foundation/x402/blob/main/specs/transports-v2/http.md) · [Checker source and examples](https://github.com/epistemedeus/x402-data-gateway-skills/tree/1f2033f1114aa576af21c375615b67c1eb5d54c2/actions/x402-bazaar-check)
