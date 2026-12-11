# Agentic attribution fixture suite

Reference fixtures and a JSON Schema for a multi-hop agentic attribution
journey. The hops are Google Search Console generative AI data, the Play
Install Referrer, Web Bot Auth `Signature-Agent`, MCP correlation, and the
public field names of an x402 or Stripe settlement receipt.

Every journey in `fixtures/valid/` has `record_class` `fixture`,
`demand_units` 0, and `revenue_units` 0. Settlement hops carry field names
and no values. `receipts/ci-receipt.json` records the measured run:
`demand_units` 0, `revenue_units` 0, and `settlement_events` 0.

Read `ARCHITECT.md` for the join rules and `EVIDENCE.md` for the labeled
sources. Hashes and HTTP statuses are in `receipts/live-fetch-receipt.json`.

## Run

From this directory, on the research machine:

```sh
python3 -m pip install --user 'jsonschema==4.23.0'
python3 bench/test_benchmark.py
```

Regenerate the JSON Schema and fixture files from `bench/benchmark.py`:

```sh
python3 bench/benchmark.py --write-fixtures
python3 bench/benchmark.py --write-receipt --iterations 1000
```

The live-fetch receipt was built from bodies saved for the fetch at
`2026-12-10T11:05:31Z`. Rebuilding it needs those bodies under `/tmp/aah-fetch`.
The committed receipt is the record of that fetch. The fetch user agent is
`agentic-attribution-research/0.1 (public read-only; contact@neomorphic.io)`.

## Package

`agentic-attribution.mjs` is the production middleware for this directory.
It is an MIT, zero-dependency module. Wave 2 hosts import it directly:

```js
import {
  createAttributionMiddleware,
  acceptStripeSettlement,
  stripeDualMetadata,
  applyStripeCheckoutAttribution,
  verifyWebBotAuth,
  loadVendorFeeds,
  matchVendorCidr,
  propagateMcpBaggage,
  classifyQuote,
  classifyX402Settlement,
} from "agentic-attribution-kit";
```

Before this directory is split into its own repository, the same module
loads by file path: `packages/agentic-attribution-kit/agentic-attribution.mjs`.

`stripeDualMetadata` writes the same attribution map onto top-level
`metadata`, `payment_intent_data.metadata`, and `subscription_data.metadata`.
`applyStripeCheckoutAttribution` keeps that pair and, when Checkout `mode`
is set, copies only the child object that mode allows.

Web Bot Auth verification accepts an RFC 8941 dictionary `Signature-Agent`
and a legacy structured-field string. Directory fetches use `redirect: "error"`.
A directory JWK that contains `d` is rejected. `settlement_id` and `tx_hash`
share one NFKC, trim, and invisible-character canonicalizer.

Run the middleware tests with `node --test test/` from this directory.
Contact: contact@neomorphic.io.

## Layout

| Path | Role |
| --- | --- |
| `schema/agentic-attribution-journey.schema.json` | Draft 2020-12 schema |
| `fixtures/valid/` | Synthetic journeys the benchmark accepts |
| `fixtures/invalid/` | Shapes the benchmark rejects |
| `bench/benchmark.py` | Validator, joiner, and receipt writer |
| `bench/test_benchmark.py` | Checks |
| `receipts/ci-receipt.json` | Measured run |
| `receipts/live-fetch-receipt.json` | Fetched public pages |
