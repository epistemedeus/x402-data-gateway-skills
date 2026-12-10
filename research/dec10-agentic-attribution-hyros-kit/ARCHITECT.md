# Architect notes

This suite is the reference fixture set for an agentic attribution architect.
It joins five public hop shapes in one journey object. The journey id is a
local fixture key. None of the five public documents fetched for this run
define that key.

## Journey object

`schema/agentic-attribution-journey.schema.json` is JSON Schema draft 2020-12.
`bench/benchmark.py` enforces the same constants and the cross-field rules.
A valid journey has:

| Field | Required value |
| --- | --- |
| `schema_version` | 1 |
| `record_class` | `fixture` |
| `demand_units` | 0 |
| `revenue_units` | 0 |
| `settlement_event_observed` | false |
| `journey_id` | `fixture-` plus lowercase ASCII |
| `hops` | 1 to 8 hops |

`fixtures/invalid/` holds rejected shapes: a demand unit, a revenue unit,
`record_class` `demand`, a settlement flag, GSC counts, a query dimension,
a position metric, an `http` Signature-Agent URL, a modern MCP session used
as a join, and settlement values.

## Hop rules

### GSC generative AI

Public shape used here: Search Analytics `scope` `generativeAi`, `type`
`web`, `webMultimodal`, or `discover`, metrics `clicks`, `impressions`, and
`ctr`. `position_included` is false. `query_dimension_included` is false.
`counts` is null.

For `web` and `webMultimodal`, dimensions are limited to `page`, `country`,
`device`, and `date`, which are the dimensions named on the fetched Search
help page. `surfaces_named` is `AI Overviews` then `AI Mode`. The fetched
help page lists both capabilities in one report. This suite records
`split_control_found` false because that page does not name a control that
separates them.

For `discover`, the dimension list is empty and `dimension_list_source` is
`not_fetched`. The December 9, 2026 API post names generative AI features in
Discover and does not name those features. A Discover dimension list was not
fetched.

A GSC hop is aggregate context. When its `page` string equals an MCP
`landing_page`, `page_string_match` is true and `gsc_page_is_aggregate` is
true. The match is a shared URL string. It is an aggregate report row beside
one fixture landing page.

### Play Install Referrer

The library coordinate recorded from the library guide is
`com.android.installreferrer:installreferrer:2.2`. A touch exists only when
`response_name` is `OK` and `response_value` is 0. The referrer string is
`utm_source=fixture&utm_medium=fixture&fixture_click_id=fixture-click-...`.
The click id inside that string can match `click_id` on an MCP hop.

The other response values recorded from the constants page are
`SERVICE_UNAVAILABLE` 1, `FEATURE_NOT_SUPPORTED` 2, `DEVELOPER_ERROR` 3, and
`SERVICE_DISCONNECTED` -1. Those hops have null referrer fields and a touch
count of 0.

The ReferrerDetails page names four getters: `getInstallReferrer`,
`getReferrerClickTimestampSeconds`, `getInstallBeginTimestampSeconds`, and
`getGooglePlayInstantParam`. The overview page also describes server-side
timestamps and the app version at first install. Method names for those two
overview items were absent from the fetched ReferrerDetails page. The fixture
keeps `server_timestamp_method_on_referrer_details_page` and
`install_version_method_on_referrer_details_page` false. The library page
says the referrer information is available for 90 days and does not change
unless the app is reinstalled. Timestamps in the OK fixture are a fixture
clock, 100 then 200.

### Web Bot Auth Signature-Agent

The fetched draft is `draft-ietf-webbotauth-httpsig-protocol-01`. Signers
send a Dictionary Structured Header. A bare string is the earlier form. The
member value is an `https` URL. `tag` is `web-bot-auth`. The documented
well-known path is `/.well-known/http-message-signatures-directory`.

The draft text says a verifier must not attach policy to an unresolved
Signature-Agent URL. This suite sets `verification_status` to
`not_performed`, `keyid_present` to false, and `signature_bytes_included` to
false. `identity_attached` stays false. A DNS lookup of
`https://fixture.example/jwks.json` failed with `Name or service not known`.
That probe is recorded in the live-fetch receipt. It adds no identity.

### MCP correlation

Two fetched revisions use different join keys.

| Revision | Header spelling in that file | Join key in this suite |
| --- | --- | --- |
| `2025-11-25` | `MCP-Session-Id` | the session header, when present |
| `2026-07-28` | `Mcp-Session-Id` | `explicit_handle`, when present |
| `draft` on main | `Mcp-Session-Id` | `explicit_handle`, when present |

The 2026-07-28 transport and the draft transport both say a server that
speaks that revision ignores `Mcp-Session-Id` and does not mint or echo
session ids. The changelog names SEP-2567 and says cross-call state uses an
explicit server-minted handle passed as an ordinary tool argument. A modern
or draft hop with only a session header has touch count 0 and
`session_headers_ignored` 1. `session_header_used_for_join` true on those
revisions is rejected.

The 2025-11-25 transport says the server may assign the session id on the
initialize response and the client then sends it on later requests. The
session id in that text is visible ASCII. Fixture session values use the
prefix `fixture-session-`.

Directory listing of `docs/specification` on main also contains
`2024-11-05`, `2025-03-26`, and `2025-06-18`. Those three transport files
were not fetched. The 2026-07-28 file says revisions `2025-03-26` through
`2025-11-25` used the session header. That sentence is in the 2026-07-28
file. This run fetched the 2025-11-25 file and did not fetch the 2025-03-26
file.

### Settlement shape

`event_observed` is false and `values_included` is false on every settlement
hop. `public_fields` is a name list.

x402 `settle_response`, from the v2 spec section 5.3, in order: `success`,
`errorReason`, `errorMessage`, `payer`, `transaction`, `network`, `amount`,
`extensions`. The HTTP transport carries that object as base64 JSON in
`PAYMENT-RESPONSE`. The spec examples on that page were left in the upstream
document. They are not copied into these fixtures.

The same spec lists session handling as out of scope and calls correlation
tracking implementation-specific. An MCP session id is therefore a local
join in this suite, and the x402 field list has no session field.

Stripe `charge` names recorded from the Charge attribute list: `id`,
`object`, `amount`, `amount_captured`, `amount_refunded`, `currency`,
`captured`, `paid`, `status`, `payment_intent`, `receipt_email`,
`receipt_number`, `receipt_url`, `balance_transaction`, `created`. The
Charge `status` enum on that page is `succeeded`, `pending`, `failed`.

Stripe `payment_intent` names recorded from that attribute list: `id`,
`object`, `amount`, `currency`, `status`, `latest_charge`. The status enum
on that page is `requires_payment_method`, `requires_confirmation`,
`requires_action`, `processing`, `requires_capture`, `canceled`,
`succeeded`.

No Charge id, PaymentIntent id, receipt URL, amount, or transaction hash is
stored. `rail` `none` has an empty field list.

On `main` of this repository, `consumers/blockchainiq-vercel/payment-contract.mjs`
parses `PAYMENT-RESPONSE` and requires `success` true plus a transaction
matching `0x` and 64 hex digits. It also accepts optional `payer`, `amount`,
`asset`, `recipient`, and `payTo`. The v2 SettleResponse list above does not
include `asset`, `recipient`, or `payTo`, and it allows an empty
`transaction` string except for `settlement_pending`. The fixture field list
follows the spec. The consumer's extra keys stay in that file.

## Local weights

A touch is a Play `OK` referrer or an MCP hop with the join key for its
revision. GSC stays aggregate context. An unverified Signature-Agent stays a
claim. A settlement shape adds no touch.

Weights use hop `sequence`:

| Algorithm | Rule |
| --- | --- |
| `earliest_touch` | lowest sequence among touches |
| `latest_touch` | highest sequence among touches |
| `equal_weight` | numerator 1 and denominator N for each touch |

`fixture-five-hop-open` has N of 2: `hop-play-ok` then `hop-mcp-handle`.
The page strings match. The click id strings match. One session header is
ignored. One Signature-Agent claim is present. `identity_attached` is 0.
`settlement_events` is 0. `closed_attribution` is false.

`closed_attribution` is true only when identity_attached is above 0,
settlement_events is above 0, touch_count is above 0, and revenue_units is
above 0. The measured receipt has `closed_attribution_journeys` 0.

## Hyros model names

The fetched Hyros REST text names `last_click`, `scientific`, and
`first_click` on `GET /api/v1.0/attribution`. In the same fetched text,
`U_SHAPED` is described as 40 percent of a sale to the first click, 40
percent to the last click, and the remaining 20 percent split across the
clicks between them. `SCIENTIFIC` is grouped there with the single-touch
models. `scientificDaysRange` is described as a day range from 1 to 30 for
first ad attribution. This run did not call the Hyros API. `equal_weight`
is the local 1/N rule above. It is a separate algorithm from `U_SHAPED`.

The fetched Hyros REST text and MCP text contain none of these strings:
`Signature-Agent`, `PAYMENT-RESPONSE`, `generativeAi`, `x402`. The Hyros
changelog URL returned HTTP 503.

## Measured run

`receipts/ci-receipt.json` on Python 3.12.3, 1000 iterations, 12 fixtures,
20 hops:

| Field | Value |
| --- | --- |
| `elapsed_ms` | 73.198 |
| `per_iteration_ms` | 0.073198 |
| schema pass `elapsed_ms` | 8.228 |
| jsonschema | 4.23.0, 0 errors |
| `validation_errors` | 0 |
| `demand_units` | 0 |
| `revenue_units` | 0 |
| `settlement_events` | 0 |
| `identity_attached` | 0 |
| `closed_attribution_journeys` | 0 |
| `started_at` | 2026-12-10T11:19:48Z |
| `base_commit` | `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a` |

Re-running `--write-receipt` replaces `elapsed_ms`. The checks compare case
results with a fresh pass and keep the committed elapsed time in
`EVIDENCE.md` aligned with the committed receipt.
