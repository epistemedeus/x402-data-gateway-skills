# ACP feed lint

Zero-dependency MIT GitHub Action and Python 3 CLI. It checks an OpenAI product feed from a local JSON, JSONL, TSV, or CSV file, or from one unpaid GET of an HTTPS URL.

It does not pay, does not fetch product pages, and does not invent a price, a checkout, or a payee. Amounts in a feed are checked as text. They are not treated as an offer from this repository.

Shopify documents that agentic checkout in ChatGPT is active by default when a store is eligible: https://help.shopify.com/en/manual/online-sales-channels/agentic-storefronts/chatgpt

The field rules are the product feed schema: https://developers.openai.com/commerce/specs/file-upload/products

## What it checks

1. The nine required basic fields: `item_id`, `title`, `description`, `url`, `brand`, `seller_name`, `image_url`, `availability`, and `price`.
2. Required `target_countries` and `store_country`. An empty value does not mean worldwide. Codes are uppercase ISO 3166-1 alpha-2.
3. `enable_search` and `enable_checkout`. The spec also accepts `is_eligible_search` and `is_eligible_checkout`. Send one name. Values are JSON `true` or `false`, or the lowercase strings `true` and `false` in a delimited file. `enable_search` false overrides checkout. Omitted search means enabled. Omitted checkout means not enabled.
4. `url` and `image_url` are absolute HTTPS URLs. Optional URL fields are checked only when present.
5. `price` is a positive decimal, a space, and an active ISO 4217 alphabetic code. USD uses two decimal places. A currency with minor unit 0, such as JPY, has no decimal point. No thousands separators.

`id` and `sku` are accepted aliases for `item_id` and produce a warning. Availability is `in_stock`, `out_of_stock`, `pre_order`, `backorder`, or `unknown`.

## Failures

An error names these documents. A passing report does not.

- https://developers.openai.com/commerce/specs/file-upload/products
- https://neomorphic.io/lab/
- https://samedaydesk.com/start.md

This checker does not fetch https://neomorphic.io/commons/units.json and does not attach a unit id.

## Run

```bash
python3 actions/acp-feed-lint/acp_feed_lint.py --file feed.jsonl --json
```

`--json` prints the report. `--annotations` prints GitHub `::error::` and `::warning::` lines. `--strict` makes warnings fail. `--url` performs one GET. Exit 0 means no errors, exit 1 means a failed check, and exit 2 means the arguments were not usable.

`https://example.com` in a fixture is a placeholder, not a store.

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/acp-feed-lint@MAIN_OR_TAG
  with:
    file: feed.jsonl
```

Replace `MAIN_OR_TAG` with the ref that contains this action. This file does not publish a Marketplace listing.

Contact: contact@neomorphic.io
