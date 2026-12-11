# Evidence

Classes used in this folder:

| Class | Meaning in this run |
| --- | --- |
| LIVE | This run fetched the URL and observed the cited bytes. |
| FILE_ON_MAIN | A file read from the default branch of a public repository. |
| PR-FILE | A file that exists on a pull request and was not on the default branch. No finding uses this class. |
| ADMIT-ONLY | A vendor sentence in a fetched page. This run did not execute the described system. |
| source_claim | A secondary writeup. No finding uses this class. |
| DEMAND | Observed paid demand or revenue. No finding uses this class. `demand_units` in the fixture receipt is 0. |
| insufficient-evidence | The fetched material does not support the missing fact. |

Synthetic journeys are fixtures. The benchmark sums `demand_units` to 0 and
`revenue_units` to 0. Google's blog sample and the external reference API text are
upstream text. They are not rows of demand.

Fetch time for the primary set is `2026-12-10T11:05:31Z`. User agent:
`agentic-attribution-research/0.1 (public read-only; contact@neomorphic.io)`.
Full status, byte count, and SHA-256 values are in
`receipts/live-fetch-receipt.json`. Bodies were not committed.

Private repositories `epistemedeus/ein-llc-app`, `epistemedeus/ein-llc-lean`,
and `epistemedeus/neomorphic-io` were not opened.

## GSC AI Mode and AI Overviews

LIVE. `GET https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms`
returned HTTP 200, 631460 bytes, SHA-256
`4787b1f78daec0a115834987b7effba0b3c7c08fd964cdf8497212ea97cb023e`.
The raw body contains `Wednesday, December 9, 2026`, `scope`, `generativeAi`,
`AI Overviews`, `AI Mode`, `May 18, 2026`, `query-level breakdowns`, and
`https://example.com/guide`.

ADMIT-ONLY. The same page says generative AI data is available with history
going back to May 18, 2026. This run did not call the Search Analytics API
and did not use a Search Console credential.

LIVE. The same page includes a sample response for `example.com` with click
counts. Those counts stay in Google's sample. Fixture `counts` is null.
The sample is not a DEMAND finding.

LIVE. `GET https://developers.google.com/webmaster-tools/v1/searchanalytics/query`
returned HTTP 200, 105232 bytes, SHA-256
`86b3eadf950d0b0735538e29427dea15c99bc0c242322dacf1beb8756a229d12`.
The raw body contains `generativeAi`, `webMultimodal`, `May 18, 2026`,
`Last updated 2026-12-09 UTC.`, and `Not returned when`. The tag-stripped
text at that last needle says average position is not returned when `scope`
is `generativeAi`. The same reference still lists `query` as a general
filter dimension for the method.

LIVE. `GET https://support.google.com/webmasters/answer/16984139?hl=en`
returned HTTP 200, 1662381 bytes, SHA-256
`de3de2fd055a9d4e6025ed5a75075472b72c4b170aa8279cd5af7e8efd8d5916`.
After script and style tags were removed, the text lists AI Overviews and
AI Mode as the Search generative AI capabilities, and it names Pages,
Countries, and Devices. That stripped text contains no `query`. The page
states a rollout to all properties worldwide as of August 31, 2026.

ADMIT-ONLY. The August 31, 2026 rollout sentence is Google's statement on
that page. This run did not count properties.

LIVE. `GET https://developers.google.com/search/blog/2026/06/gen-ai-performance-reports`
returned HTTP 200, 625424 bytes, SHA-256
`15adb9d8daa11c96770c643e919d0a772937091dba94637366cb5ad077ed35dc`.
The raw body contains `Introducing Search Generative AI performance reports`.

insufficient-evidence. The fetched Search help page does not name a control
that splits AI Mode from AI Overviews. A Discover generative-AI dimension
list was not fetched. No Search Console property was queried.

## Play Install Referrer

LIVE. `GET https://developer.android.com/google/play/installreferrer`
returned HTTP 200, 289410 bytes, SHA-256
`7003af9f4752900745754b4a419f67fc1a7255329f0cd8c28835b2c1e2ea65ab`.
The raw body contains `both client- and server-side`, `8.3.73`, and
`Last updated 2026-11-13 UTC.` The page lists the referrer URL, client-side
and server-side click and install timestamps, the app version at first
install, and the instant-experience flag. It says Play Console is required
and Play app 8.3.73 or later exposes the API.

LIVE. `GET https://developer.android.com/google/play/installreferrer/library`
returned HTTP 200, 311907 bytes, SHA-256
`3e227919e2f9db3d30d38656358628a1eded8823baefc6076d6dc279e2b0cf53`.
The raw body contains `com.android.installreferrer:installreferrer:2.2`,
`90 days`, `referrerClickTimestampSeconds`, `installBeginTimestampSeconds`,
and `googlePlayInstantParam`. The connection sample on that page branches
`OK`, `FEATURE_NOT_SUPPORTED`, and `SERVICE_UNAVAILABLE`.

LIVE. `GET https://developer.android.com/reference/com/android/installreferrer/api/ReferrerDetails`
returned HTTP 200, 273259 bytes, SHA-256
`59a2eef385b6333a040f9d975da443700c4937931a1faac378004c9c4c59d95b`.
The page names `getInstallReferrer`, `getReferrerClickTimestampSeconds`,
`getInstallBeginTimestampSeconds`, and `getGooglePlayInstantParam`.
The strings `getInstallVersion` and `ServerSeconds` are absent from the
fetched bytes, including the tag-stripped text.

insufficient-evidence. The overview describes server-side timestamps and the
first-install version. The fetched ReferrerDetails page does not name
methods for those two items. This run did not query a Play device.

LIVE. `GET https://developer.android.com/reference/com/android/installreferrer/api/InstallReferrerClient.InstallReferrerResponse`
returned HTTP 200, 270337 bytes, SHA-256
`f488467c3efd3488b2900a788b88c4b4c583b494769e2dc56c5442e3b3a28ec9`.
Constant details on that page: `OK` 0, `SERVICE_UNAVAILABLE` 1,
`FEATURE_NOT_SUPPORTED` 2, `DEVELOPER_ERROR` 3, `SERVICE_DISCONNECTED` -1.

## Web Bot Auth Signature-Agent

LIVE. `GET https://datatracker.ietf.org/doc/html/draft-ietf-webbotauth-httpsig-protocol-01`
returned HTTP 200, 251042 bytes, SHA-256
`d4afca96deb6d0e9c3734d5b3ff36009064cede42c355b143172e8818f4c5849`.
Tag-stripped text contains `MUST NOT attach policy`. Raw text contains
`Signature-Agent`, `web-bot-auth`, `bare String`, and
`/.well-known/http-message-signatures-directory`.

LIVE. `GET https://datatracker.ietf.org/api/v1/doc/document/draft-ietf-webbotauth-httpsig-protocol/`
returned HTTP 200, 1290 bytes, SHA-256
`f4407f6dd15af6d6b5750f0c77c40350ac3ca285ee780f7e94109b8972a7bafa`.
The JSON has `rev` `01`, `time` `2026-10-29T10:32:27Z`, `expires`
`2027-05-02T10:32:27Z`, `title` `HTTP Message Signatures for automated
traffic`, and `rfc` null.

LIVE. `GET https://fixture.example/jwks.json` failed with `URLError` and
`Name or service not known`. `identity_attached` on that probe is false.
Elapsed time in the committed receipt is 15.526 ms.

insufficient-evidence. No agent JWKS was fetched, and no HTTP message
signature was verified.

## MCP session correlation

LIVE. The contents API for
`modelcontextprotocol/modelcontextprotocol` path `docs/specification`
returned HTTP 200, 5407 bytes, SHA-256
`3aa413b80614b763de0375976725d41d7da8c4b5bc2110ee9d0fd6f76e2fc2e9`.
Names in that listing: `2024-11-05`, `2025-03-26`, `2025-06-18`,
`2025-11-25`, `2026-07-28`, `draft`.

LIVE. Default-branch HEAD at fetch time is
`8ac6f19d8ba53dde4860021ab9e7f3e1187f120f`, committer date
`2026-12-08T12:43:07Z`, subject `docs: add seven clients to the extension
matrix (#3634)`.

FILE_ON_MAIN. Raw `docs/specification/2025-11-25/basic/transports.mdx`
returned HTTP 200, 15986 bytes, SHA-256
`a247fdbb3cc25c805ef43124db18d9b60a56669b3e65bd163dffb76f4129dfc0`.
It spells `MCP-Session-Id` and `MCP-Protocol-Version`. The latest path
commit returned for that file is `977e7481985c7e87e218ad037ea6ff5e383b8cfe`,
committer date `2026-03-11T00:09:06Z`, subject `Derive latest spec version
from Mintlify /latest/ redirect`.

FILE_ON_MAIN. Raw
`docs/specification/2026-07-28/basic/transports/streamable-http.mdx`
returned HTTP 200, 31341 bytes, SHA-256
`7e3219370e5921c0ad4e4ccc4c1d2f3648ad6820516491a5bd4f0471940824c9`.
It spells `Mcp-Session-Id` and says a server ignores that header and does
not mint or echo session ids. The latest path commit returned is
`51735935c3b64787340bfbd23ec3e7292711f7fc`, committer date
`2026-11-18T18:56:30Z`, subject `docs: fix links, examples, and typos in the
2026-07-28 and draft docs (#3556)`.

FILE_ON_MAIN. Raw `docs/specification/2026-07-28/changelog.mdx` returned
HTTP 200, 11923 bytes, SHA-256
`ffa5c93d58138bc9d3981e8c05693332a07a3771001c98bd2f87400a4380654a`.
The first major change removes protocol-level sessions and `Mcp-Session-Id`,
and it points at SEP-2567 for explicit handles passed as ordinary tool
arguments. The latest path commit returned is
`2bbace557bbf2cb5d03d6f9b48905415cd7607b0`, committer date
`2026-11-24T21:51:25Z`, subject `docs: fix small errors in the 2026-07-28 and
draft specification (#3586)`.

FILE_ON_MAIN. Raw `docs/specification/draft/basic/transports/streamable-http.mdx`
returned HTTP 200, 31317 bytes, SHA-256
`17eda653fadea68bf79c5f87211c013973a7e9ff4abae8dd14a7ef67bc188d6c`.
The body contains `Mcp-Session-Id` and `ignore it, and do not mint or echo`.
Git blob sha from the draft directory listing is
`ecf30938880d13b5197583ef04020821b48f7289`.

insufficient-evidence. The transport files for `2025-03-26` and
`2025-06-18` were not fetched. The 2026-07-28 file says those revisions
through `2025-11-25` used the session header. That sentence was read in the
2026-07-28 file.

## x402 and Stripe settlement fields

FILE_ON_MAIN. Raw `x402-foundation/x402` `specs/x402-specification-v2.md`
returned HTTP 200, 39012 bytes, SHA-256
`c0c94b8cc8ed6b95ebc85c893277b6259a8ff92c0545d746c9574a1682ccb1a5`.
Git blob sha from the contents API is
`7f324a6d9af1a2403387dc64e65ad9555d2dd1fc`, size 39012. The body contains
`SettlementResponse`, `Session handling mechanisms`, and
`Correlation tracking`. Section 5.3 lists `success`, `errorReason`,
`errorMessage`, `payer`, `transaction`, `network`, `amount`, and
`extensions`. The latest path commit returned is
`51a0664c2b7826e3cb02595481eb6848a1b11815`, committer date
`2026-10-26T12:11:08Z`, subject `docs(specs): document facilitator error
messages (#3947)`.

LIVE. Default-branch HEAD of `x402-foundation/x402` at fetch time is
`457d732b19498359df27698298bc31f3df9d6191`, committer date
`2026-12-10T09:41:45Z`, subject `Update docs/core-concepts/network-and-token-support.mdx (#4659)`.

FILE_ON_MAIN. Raw `specs/transports-v2/http.md` returned HTTP 200, 10919
bytes, SHA-256 `7f8b046916e78ba02b986a6738c63d757613fa45e2746c8382c5b51e3aad506c`.
Git blob sha `fc720582dc2e7697997e8129680260081ba494fe`, size 10919. The body
contains `PAYMENT-RESPONSE`, `PAYMENT-REQUIRED`, and `PAYMENT-SIGNATURE`.
The latest path commit returned is
`58a5d7d32158ba7c982d2f62d6fcb845d33c1abe`, committer date
`2026-10-22T14:57:57Z`, subject `docs(specs): say what a browser needs to
read the price and send the payment (#3809)`.

FILE_ON_MAIN. `epistemedeus/x402-data-gateway-skills` commit
`1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`, subject `Merge pull request #83
from epistemedeus/codex/connector-install-parity-20261204`.
`conformance-index/run_index.py` treats `PAYMENT-REQUIRED` and
`PAYMENT-RESPONSE` as expose-header names.
`consumers/blockchainiq-vercel/payment-contract.mjs` parses
`PAYMENT-RESPONSE` with `success` true and a `0x` plus 64 hex transaction,
and optional `payer`, `amount`, `asset`, `recipient`, and `payTo`.
`consumers/blockchainiq-vercel/README.md` says `settlement_reported`
includes the server `PAYMENT-RESPONSE`. No settlement payload from that
consumer was copied into this folder.

LIVE. `GET https://docs.stripe.com/api/charges/object.md` returned HTTP 200,
11778 bytes, SHA-256
`6196b4668c3b3b1ffe2eff880145c503f189d88e1a77e26035cec5c3958b76dd`.
The body contains `` `receipt_url` ``, `` `payment_intent` ``, and
`` `status` (enum) ``. The status values on that page are `succeeded`,
`pending`, and `failed`.

LIVE. `GET https://docs.stripe.com/api/payment_intents/object.md` returned
HTTP 200, 35716 bytes, SHA-256
`392c5d46d82608394d34490104d7ed5bac89a67e931d185b969ccfe1b1cba76b`.
The body contains `` `latest_charge` ``, `requires_payment_method`, and
`succeeded`.

insufficient-evidence. This run observed no settlement event. Fixture
settlement hops set `event_observed` false and `values_included` false.
The upstream spec's sample transaction and the Stripe page's sample receipt
URL were not copied.

## External reference API text

LIVE. `GET` of the external reference API index returned HTTP 200, 3025 bytes,
SHA-256 `d1d3761fa35709fe6e535088bf4b2cd716d1dffe967209ec8459bf1bc70e0bc6`.

LIVE. `GET` of the external reference API REST text returned
HTTP 200, 364482 bytes, SHA-256
`c434d7ece1616f2c8015d8a61043439424b7b08315a817d5d57caab0f9a5462f`.
The raw body contains `/api/v1.0/attribution`,
`last_click, scientific, first_click`, `scientificDaysRange`, and
`U_SHAPED`. The strings `Signature-Agent`, `PAYMENT-RESPONSE`,
`generativeAi`, and `x402` are absent from those bytes.

LIVE. `GET` of the external reference API MCP text returned HTTP 200,
73476 bytes, SHA-256
`c44008070dd2b6d5b46217fd45939ea60bc4aa126ab529b400ac1859a3e2f76b`.
The raw body contains the lead-journey tool name,
the conversion-paths tool name, `LAST_CLICK`, `FIRST_CLICK`, and
`SCIENTIFIC`. The same four protocol strings are absent from those bytes.

ADMIT-ONLY. The REST text describes `U_SHAPED` as 40 percent, 40 percent,
and 20 percent, and it groups `SCIENTIFIC` with single-touch models.
`scientificDaysRange` is described as a day range from 1 to 30. This run
did not call the external reference API.

insufficient-evidence. `GET` of the external reference changelog
returned HTTP 503, 162 bytes, SHA-256
`258c66556e2e065b0d04f6ae39a98fcf182e3e584cd0b7bdb20d0a395796347b`.
The scoring formula for `scientific` beyond the day-range sentence and the
single-touch sentence is absent from the fetched text.

## Public code search

insufficient-evidence. GitHub code search for `repo:epistemedeus/samedaydesk`
query `x402` returned `total_count` 0 and `incomplete_results` true on
attempt 2. The query `PAYMENT-RESPONSE` returned HTTP 429 on attempt 2,
message `try again in 2.943177706s`. Those responses do not establish that
the strings are absent from the default branch.

## Benchmark receipt

LIVE. `receipts/ci-receipt.json` was produced on this machine by
`python3 bench/benchmark.py --write-receipt --iterations 1000`.
Python 3.12.3. jsonschema 4.23.0 reported 0 schema errors in 8.228 ms.
The join loop took `elapsed_ms` 73.198, `per_iteration_ms` 0.073198,
`started_at` `2026-12-10T11:19:48Z`, `finished_at` `2026-12-10T11:19:48Z`.
`base_commit` is `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`.
12 fixtures, 20 hops, `validation_errors` 0, `demand_units` 0,
`revenue_units` 0, `settlement_events` 0, `identity_attached` 0,
`closed_attribution_journeys` 0.

`fixture-five-hop-open` has touch_count 2, page_string_match true,
click_id_string_match true, session_headers_ignored 1, and
signature_agent_claims 1. `gsc_page_is_aggregate` is true.
