# Agentic traffic measurement and Hyros-style attribution

posted: false

contact: contact@neomorphic.io

method: x-twitter-agentic-research v1.8, dual lane, three evidence tiers

probe_window: 2026-12-04

generated_at: 2026-12-04T09:39:35Z

x_posts_used_as_counts: 0

paid: false

settlement_receipts_read: 0

receipts_at_or_above_10_usd: 0

This packet is a public-source teardown. It reads unpaid GET responses. It does not call X, it does not call a payment endpoint, and it does not read a private Search Console property, a BigQuery dataset, or a private key. User-Agent on every curl was `x402-agentic-traffic-research/1.0 (unpaid GET; contact@neomorphic.io)` with header `X-Pilot-QA: 1`, HTTP/1.1, and redirects left unfollowed. A 301 or 302 is recorded as that status. Where the target was fetched as its own GET, that second status is recorded separately.

Lane A is measurement and identity: Search Console generative AI reporting, and cryptographic or IP identity of the named bots. Lane B is ecosystem reuse: maintained open-source projects and whether their schemas can be dropped into a crawl-to-settlement join. The two lanes stay separate in `cards.json`.

Evidence tiers:

- 1: a primary official page or file this run fetched, with the HTTP status recorded below.
- 2: a reputable secondary page this run fetched. This packet does not upgrade any secondary blog to tier 2, because those pages were not fetched.
- 3: inference, a limit of what was not queried, or a synthesis. The event schema at the end is tier 3. Its field sources are tier 1.

ASCII hyphens only. Source pages contain typographic dashes. Those characters are not copied into this packet.

## What a collector can actually store today

A collector can join four different objects. They are not the same event.

1. A request log. The bot token in the User-Agent, a prefix match against an operator JSON file, and, when present, an HTTP message signature whose key is fetched from `Signature-Agent`.
2. A Search Console aggregate. Clicks, impressions, and CTR for AI Overviews and AI Mode live in the Search Console UI, including chart and table export. The Search Analytics API `type` enum and the published BigQuery `search_type` list do not name those surfaces. Query groups and impression share live on the Insights card.
3. A 402 challenge. x402 v2 `PaymentRequired` and the MPP discovery schema publish a price. A price is not a receipt.
4. A settlement receipt. x402 v2 `SettleResponse` has `success`, `transaction`, `network`, and an optional `amount`. This run read zero receipts. LTV is a later join, and it needs an opaque customer id that is not an IP, an email, a wallet, or a raw query.

No fetched repository implements that chain as one schema. The reusable pieces are listed in Lane B. The proposed event is in the last section.

## Lane A: Search Console, December 2026

### Primary pages fetched

| URL | HTTP | bytes |
| --- | ---: | ---: |
| https://developers.google.com/search/blog/2026/12/search-generative-ai-insights | 200 | 632158 |
| https://blog.google/products-and-platforms/products/search/discovery-updates-insights/ | 200 | 458558 |
| https://support.google.com/webmasters/answer/16984139?hl=en | 200 | 1650870 |
| https://support.google.com/webmasters/answer/16983858?hl=en | 200 | 1648665 |
| https://support.google.com/webmasters/answer/16308503?hl=en | 200 | 1660778 |
| https://support.google.com/webmasters/answer/18965102?hl=en | 200 | 1649848 |
| https://support.google.com/webmasters/answer/17148418?hl=en | 200 | 1642549 |
| https://developers.google.com/search/docs/monitor-debug/analyze-social-video-content | 200 | 190998 |
| https://support.google.com/webmasters/answer/7042828?hl=en | 200 | 1699269 |
| https://support.google.com/webmasters/answer/16908024?hl=en | 200 | 1673825 |

The December 1, 2026 Search blog says four updates shipped that day: AI query groups and impression share; clicks and CTR for generative AI features on Search and Discover; generative AI reporting for platform properties on Instagram, TikTok, X, and YouTube; and property groups. The same day, blog.google published a product post with the same four updates. Both are tier 1 for what Google published. The census sentences on blog.google (a third of Search AI clicks landing on a site not visited from Search in the past year, billions of clicks a week, and a 50 percent CTR comparison) were not remeasured here. They stay published claims.

The Search generative AI help page (answer 16984139) describes a dedicated report for AI Overviews and AI Mode. It says the report launched in August 2026, that it was impressions-only at first, and that clicks and average CTR were added on December 1, 2026. It says the report rolled out worldwide on August 31, 2026. Read together, the worldwide date is the impressions report. Do not backdate clicks to August 31.

### Surfaces, metrics, and counting

The Search generative AI report includes AI Overviews and AI Mode. It excludes Search Labs experiments and the Gemini app. Metrics are clicks, impressions, and average CTR. Dimensions are pages, countries, dates, and devices. Dates are in the Pacific Time Zone (PT). A search-type filter splits Web text-based results from Web multimodal results (Google Lens, Circle to Search, uploaded images, and Chrome image search). That multimodal filter is image search inside this report. It does not split AI Overviews from AI Mode. The report has an export button. A tilde or a dash in the table becomes a zero in the download. The table shows 1,000 rows. The page says the report includes data from the Web search type of the Performance report. The page also says queries are not available in this report.

The Discover generative AI report (answer 16983858) covers generative AI features on Discover. Metrics are clicks, impressions, and average CTR. Dimensions in the fetched text are pages, countries, and dates. Dates are in the Pacific Time Zone (PT). A device dimension is not in that extracted help text. One impression is counted per result per session. The URL is the canonical URL. Search Labs experiments are excluded. Export works the same way, including the 1,000-row cap and the tilde-to-zero rule.

Counting rules from the impressions methodology page (answer 7042828):

- An AI Mode click is a click on an external link.
- An AI Mode impression follows the standard impression rules, and position follows standard Search position rules. A follow-up question is a new query.
- An AI Overview click is a click on an external link.
- An AI Overview impression follows the standard impression rules. Every link in one overview shares one position.
- Search Labs experiments are excluded from both.

The control page (answer 16908024) says site owners can include or exclude AI Overviews, AI Mode, and Discover generative AI. The default is include. The page says the control does not change ranking and does not control training. Training opt-out is the separate Google-Extended token. Exclusion generally takes a few days. The page says content is excluded within one to two days, and that some content takes longer.

### Query groups and impression share

The December 1 blog says individual AI queries are too unique to publish under Google's privacy standard, so the product shows query groups. Impression share for a group is one of five ranges: 0-20%, 20-40%, 40-60%, 60-80%, 80-100%. The blog says the range appears for groups with more than 100 impressions. The Insights help page (answer 16308503) says the Generative AI features card shows top query groups, groups trending up, groups trending down, impression share, and impressions, and that impression share is shown for groups with at least 100 impressions. Those two thresholds are both in fetched pages. This packet does not pick one.

The same Insights page, under generative AI query groups, says the largest query in the group appears at the top, followed by a few top examples and a count of additional queries, and that a click on the group shows the full list of related queries. The December 1 blog says individual queries cannot be exposed under Google's privacy standard. Both pages are tier 1. This packet does not resolve the conflict, and it did not click a group in a browser.

The blog says the query-group card is rolling out gradually to a global subset of properties. Store impression share as the range label. Do not store it as a float.

### Platform properties and property groups

Platform properties (answer 17148418) are Instagram, TikTok, X, and YouTube. The page says they measure Google Search performance for that content. They do not measure views inside those apps. The December 1 blog and the social and video guide (`analyze-social-video-content`) say the generative AI view includes clicks, impressions, and CTR, and that query groups, impressions, and impression share apply to AI Overviews and AI Mode. The platform-properties help bullet on generative AI, fetched the same day, names impressions and does not repeat clicks or CTR. Record both. Do not invent a fifth network.

Property groups (answer 18965102) are automatic. The blog says a group needs at least two related verified properties, including at least one platform property, and that rollout is gradual. The help example in the parenthetical names YouTube, Instagram, or X. That sentence does not name TikTok. The group view includes overall clicks and impressions across Search, Discover, and News, plus a Search generative AI view with per-property clicks and impressions. Unverified properties can remain in the group and are excluded from the aggregates.

### Search Analytics API and BigQuery, versus the UI

Fetched the same day:

| URL | HTTP | bytes |
| --- | ---: | ---: |
| https://developers.google.com/webmaster-tools/v1/searchanalytics/query | 200 | 103017 |
| https://developers.google.com/search/blog/2026/11/search-analytics-api-update | 200 | 626361 |
| https://support.google.com/webmasters/answer/12917991?hl=en | 200 | 1660318 |
| https://support.google.com/webmasters/answer/12918484?hl=en | 200 | 1640218 |
| https://support.google.com/webmasters/answer/17011259?hl=en | 200 | 1672864 |

The Search Analytics `query` reference lists `type` values `discover`, `googleNews`, `news`, `image`, `video`, `web`, and `webMultimodal`. `web` is the default and is the combined All tab. It excludes Discover and Google News. The November 16, 2026 blog defines `webMultimodal` as Google Lens, Circle to Search, and image uploads. Response row fields are `keys`, `clicks`, `impressions`, `ctr` (0 to 1), and `position`. Dimensions include `searchAppearance` and `brandedClassification` (`BRANDED` or `NON_BRANDED`, data from 2026-02-21, top-level properties with enough volume, and it cannot be combined with a query filter). `filterLists` applies to country and device. The fetched query reference contains zero occurrences of `AI Overview`, `AI Mode`, and `impression share`. The character sequence `query group` occurs once, inside the sentence "run a query grouped by searchAppearance". That sentence is about the `searchAppearance` dimension. It is not an AI query-group field. `webMultimodal` occurs once, in the type list, defined there as Google Lens, Circle to Search, and image uploads.

The search appearance help page (answer 17011259) lists the API values and the matching BigQuery boolean fields, from `AMP_TOP_STORIES` / `is_amp_top_stories` through `VIDEO` / `is_video`, plus deprecated values. The fetched HTML contains zero occurrences of `AI Overview`, `AI Mode`, `AI_OVERVIEW`, and `webMultimodal`. The string `Generative AI` occurs in the help-center footer ("Generative AI Additional Terms of Service"). It is not a row in the appearance table.

The BigQuery schema page (answer 12917991) documents `searchdata_site_impression` and `searchdata_url_impression`. The `search_type` values it lists are `web`, `image`, `video`, `news`, `discover`, and `googleNews`. Boolean appearance examples on that page include `is_amp_top_stories`, `is_job_listing`, and `is_job_details`. The fetched schema page does not list `webMultimodal` among `search_type` values, and it does not name AI Overview, AI Mode, impression share, or query group as columns. The string `Generative AI` on that HTML is the same help-center footer, not a column. The bulk-export overview (answer 12918484) says the export is all performance data available to Search Console for the property, with the exception of anonymized queries. That sentence does not name the December generative AI report fields.

The November 16 blog says `webMultimodal` will also be available in BigQuery for properties with an active bulk export, along with `brandedClassification` and `filterLists`. That announcement and the schema page are both tier 1. They disagree on `webMultimodal`. This run did not query a live BigQuery table. Absence from the published schema is tier 1. A claim that no export contains an undocumented column is tier 3.

Engineering consequence, tier 1 for the documents and tier 3 for any hidden column:

- Dedicated clicks, impressions, and CTR for AI Overviews and AI Mode are UI reports, with an export button.
- Those clicks are included in the Web search type, which the API exposes as `type=web`. The documented type enum and the documented search appearance table do not split them back out.
- Discover generative AI is a separate UI report. API `type=discover` is the Discover performance type. The fetched API page does not say that `type=discover` is the generative AI subset.
- Query groups and the five-band impression share are Insights UI.
- Property groups and platform-property generative AI views are UI.
- `webMultimodal` is Lens and image search. It is not AI Mode.

## Lane A: cryptographic identity

### RFC 9421 and the Web Bot Auth draft

| URL | HTTP | bytes | sha256 prefix |
| --- | ---: | ---: | --- |
| https://www.rfc-editor.org/rfc/rfc9421.txt | 200 | 241160 | 612655786bf4293b |
| https://www.rfc-editor.org/rfc/rfc9421 | 301 | 0 | e3b0c44298fc1c14 |
| https://datatracker.ietf.org/doc/html/draft-ietf-webbotauth-httpsig-protocol-01 | 200 | 251042 | f474e37b25ea5443 |
| https://www.rfc-editor.org/rfc/rfc7517.txt | 200 | 93906 | 681c19b92a850687 |
| https://www.rfc-editor.org/rfc/rfc8941.txt | 200 | 60854 | 92e07becbe279743 |

The HTML URL for RFC 9421 returned 301 to `https://www.rfc-editor.org/info/rfc9421/` with an empty body. Redirects were not followed. The text URL returned 200. RFC 9421 is Standards Track, February 2024, authors Backman, Richer, and Sporny. It defines HTTP message signatures: `Signature`, `Signature-Input`, covered components, and the signature base. The fetched text contains zero occurrences of `Signature-Agent` and zero occurrences of `web-bot-auth`.

Web Bot Auth is not that RFC. It is `draft-ietf-webbotauth-httpsig-protocol-01`, an Active Internet-Draft of the Web Bot Auth working group, authors Meunier (Cloudflare) and Major (Google), published 29 October 2026, intended status Standards Track, expires 2 May 2027. It replaces `draft-meunier-webbotauth-httpsig-protocol`.

From the fetched draft:

- `Signature-Agent` is a Dictionary structured field (RFC 8941). Member values are absolute `https` URIs. No parameters. Signers MUST send the dictionary form. Verifiers MAY accept a legacy bare quoted string.
- The signature `tag` MUST be `web-bot-auth`.
- `keyid` MUST be the base64url JWK SHA-256 thumbprint. The draft cites RFC 7638 for RSA and EC, and an appendix for OKP Ed25519. This run did not fetch RFC 7638.
- `created` and `expires` are required. `expires` SHOULD be no more than 24 hours after `created`.
- The signature MUST cover at least `@authority` or `@target-uri`. `@authority` alone is replayable until `expires`. The body is not covered unless `Content-Digest` is sent and covered.
- The directory is a JWKS fetched directly from the `Signature-Agent` URL. A non-200 is a discovery failure. Verifiers MUST NOT automatically follow redirects.
- The well-known URI `/.well-known/http-message-signatures-directory` MUST use media type `application/http-message-signatures-directory+json`. At that URI, `kid` MAY be present and MUST equal the thumbprint.
- A valid signature proves that a key published at that URL signed the covered components. It does not prove the operator is honest, and it does not prove the request is authorized.
- An unresolved `Signature-Agent` is a claim. Verifiers MUST NOT attach policy until the URL is resolved and the key verifies. Key lookup is keyed on the pair (URL, key), not on `keyid` alone.

### Header-form split across three official pages

Cloudflare's bot verification page was fetched at HTTP 200, 157001 bytes: `https://developers.cloudflare.com/bots/reference/bot-verification/web-bot-auth/`. It still cites `draft-meunier-http-message-signatures-directory-03` and `draft-meunier-web-bot-auth-architecture-02`. It says a directory lives at the well-known path, that signatures use Ed25519, that requests use tag `web-bot-auth`, and that the directory response uses tag `http-message-signatures-directory`. It describes `Signature-Agent` as a quoted string, for example `"https://signature-agent.test"`, and it says the header is not a dictionary.

Google's Web Bot Auth page was fetched at HTTP 200, 72114 bytes, last updated 2026-10-13 UTC: `https://developers.google.com/crawling/docs/crawlers-fetchers/web-bot-auth`. It says Google tests the IETF draft with some AI agents, that Google does not sign every request, and that not every Google user agent uses it. The documented fallback is IP, reverse DNS, and the User-Agent. The directory URL is `https://agent.bot.goog/.well-known/http-message-signatures-directory`. Participating requests set `Signature-Agent` to the dictionary member `g="https://agent.bot.goog"`. The page says to verify the `Signature` and `Signature-Input` label `g` under RFC 9421.

OpenAI's agent-access page was fetched at HTTP 200, 383550 bytes: `https://developers.openai.com/commerce/agent-access`. The help article `https://help.openai.com/en/articles/11845367-chatgpt-works-cloud-browser-allowlisting` returned HTTP 302 with a 0-byte body to that agent-access URL. The agent-access page says the cloud browser, which it distinguishes from web crawlers, uses Web Bot Auth and RFC 9421. It says `Signature-Agent` is set to `"https://chatgpt.com"` including the quotation marks, and that keys are at `https://chatgpt.com/.well-known/http-message-signatures-directory`. That is the legacy bare string. Draft -01 says signers MUST send a dictionary and verifiers MAY accept the string. A verifier that accepts only the dictionary form will reject the header OpenAI documents, unless it implements the MAY. This is documentation. This run did not capture a live crawler request, so it does not claim that OpenAI crawlers send that header.

### Live directories

Fetched 2026-12-04 with redirects unfollowed. Signature bytes were observed and were not cryptographically verified. `x` values are public JWKs. They are not copied here. Each key is summarized as `kty`, `crv`, `use`, `alg`, and `kid`.

`https://agent.bot.goog/.well-known/http-message-signatures-directory` returned HTTP 200, 754 bytes, sha256 `08095f31e98408ac3aa7135f9550cd8be6959b2e85b13bc072bef2ad921c1752`. Content-Type was `application/http-message-signatures-directory+json`. Cache-Control was `public, max-age=3600`. The only top-level member is `keys`. There are 5 keys. Each is `kty=OKP`, `crv=Ed25519`, `use=sig`, `alg=EdDSA`. The `kid` values are short: `mhxuPw`, `cYSMkA`, `bUCe2A`, `DYiMjA`, `Ggh50g`. The response carried `Signature` and `Signature-Input`, label `g`, `alg=ed25519`, tag `http-message-signatures-directory`, `keyid=DYiMjA`. `created=1796376874` is 2026-12-04T09:34:34Z. `expires=1796377174` is 2026-12-04T09:39:34Z. The parse clock was inside that 300 second window.

A local SHA-256 over the lexicographic JSON `{"crv","kty","x"}` with no whitespace, then base64url without padding, produced 43-character digests. Those digests differ from all five short `kid` values. The draft says a well-known `kid` MUST be the thumbprint. RFC 7638 was not fetched, so this comparison is a local computation against the draft's stated procedure, not a citation of the thumbprint RFC. The inequality is an observation. It is not a completed signature failure, because the signature itself was not verified.

`https://chatgpt.com/.well-known/http-message-signatures-directory` returned HTTP 200, 599 bytes, sha256 `60197bf77d6e94aaddb621232135ef8924e6619c7fa29e2c4c407a70cb466297`. Content-Type was `application/http-message-signatures-directory+json`. Cache-Control was `no-store, no-transform`. Top-level members are `keys`, `signature_agent` (`https://chatgpt.com`), and `purpose` (`ai`). There are 3 keys, each `kty=OKP`, `crv=Ed25519`, `use=sig`. Each `kid` is 43 characters and matches the same local thumbprint computation. The response was signed. Tag `http-message-signatures-directory` was present. `created=1796376723` is 2026-12-04T09:32:03Z. `expires=1796463123` is 86400 seconds later.

These exact URLs returned HTTP 404:

| URL | HTTP | bytes |
| --- | ---: | ---: |
| https://openai.com/.well-known/http-message-signatures-directory | 404 | 166523 |
| https://claude.ai/.well-known/http-message-signatures-directory | 404 | 9 |
| https://www.anthropic.com/.well-known/http-message-signatures-directory | 404 | 83609 |
| https://www.perplexity.ai/.well-known/http-message-signatures-directory | 404 | 17865 |

Absence is only for these URLs on this date. A directory at another host is not ruled out.

## Lane A: published IP ranges

Operator JSON files use `creationTime` and `prefixes`. Each prefix object uses `ipv4Prefix` or `ipv6Prefix`. Counts below are from the files fetched on 2026-12-04. They will change. One sample prefix is included so the field name is checkable. Do not treat the sample as the allowlist.

| File | HTTP | bytes | sha256 | creationTime | prefixes |
| --- | ---: | ---: | --- | --- | --- |
| https://openai.com/gptbot.json | 200 | 977 | a24d1fa34f094d303400bdf13c45c5e9726e0b553780d16a52f9ba1b790acc72 | 2026-09-22T02:00:07.000000 | 18 ipv4 |
| https://openai.com/searchbot.json | 200 | 2080 | 81806b1665e9bbbc5e0f307b847ad34f7027abc19e0d2d5d3eca1864bf361be6 | 2026-01-02T11:00:00.000000 | 39 ipv4 |
| https://openai.com/chatgpt-user.json | 200 | 13191 | e16a9362cdb1ef78fee7cff7a84374fab885481ad31df6a5a967ebaa4e0faf50 | 2026-12-04T02:04:53.736286 | 366 ipv4 |
| https://claude.com/crawling/bots.json | 200 | 653 | c960bb55504c3c478d0335bc7153e9ca871c26388a69e403cbad121a5bb5c5dd | 2026-10-20T00:00:00Z | 14 ipv4 |
| https://www.perplexity.ai/perplexitybot.json | 200 | 741 | 1836aa33ff932634ba0f7e4617c81b9fb298d248e903e60eaa92988843211a63 | 2026-11-18T16:30:18.000000 | 21 ipv4 |
| https://www.perplexity.ai/perplexity-user.json | 200 | 383 | cd0c4e9393b392e06a5f7d8c87c26099552fb646f51bfacdc6175e861ebefb33 | 2026-10-28T16:48:51.000000 | 10 ipv4 |
| https://developers.google.com/static/crawling/ipranges/common-crawlers.json | 200 | 21768 | a5d01ca120c39e7f5e006c9ba73fa4f9d89d4487e646fd8a0ea15e1e3776e46f | 2026-12-03T15:56:01.000000 | 170 ipv4, 147 ipv6 |
| https://developers.google.com/static/crawling/ipranges/user-triggered-agents.json | 200 | 1413 | 716354e6d568e2e504385720dff63791abd4a95f0324abf2f5f4d5d3b77843e4 | 2026-12-03T15:56:01.000000 | 12 ipv4, 8 ipv6 |

`chatgpt-user.json` was served as `Content-Type: application/octet-stream` and parsed as JSON. Its `creationTime` has no `Z` suffix. The other OpenAI files use `creationTime` without `Z` as well. Anthropic's file uses `Z`.

Sample prefixes from those files: GPTBot `132.196.86.0/24`; OAI-SearchBot `104.210.140.128/28`; ChatGPT-User `104.208.184.192/28`; Anthropic `216.73.216.0/22`; PerplexityBot `107.20.236.150/32`; Perplexity-User `18.97.43.80/32`; common crawlers `2001:4860:4801:10::/64`; user-triggered agents `2001:4860:c::/124`.

OpenAI's crawler doc, HTTP 200, 383195 bytes, `https://developers.openai.com/api/docs/bots`, says the robots.txt tokens are independent. Example User-Agent strings, with a version that the page says may change:

- OAI-SearchBot: `Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36; compatible; OAI-SearchBot/1.4; +https://openai.com/searchbot`
- GPTBot: `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.4; +https://openai.com/gptbot`
- ChatGPT-User: `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot`

ChatGPT-User is user-triggered. The page says robots.txt may not apply, and that ChatGPT-User is not the token that decides Search inclusion. Search inclusion uses OAI-SearchBot. The page links `searchbot.json`, `gptbot.json`, and `chatgpt-user.json`. It also links `https://openai.com/adsbot.json` for OAI-AdsBot. That ads file was not fetched. Its prefixes are not counted here.

Anthropic's privacy article, HTTP 200, 112576 bytes, `https://privacy.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler`, links `https://claude.com/crawling/bots.json` and says a source IP on that list indicates the crawler is coming from Anthropic. robots.txt is the opt-out. The article says IP blocking may not persistently guarantee opt-out because it also blocks robots.txt reads. It names ClaudeBot for training, Claude-User for user-triggered fetch, and Claude-SearchBot for the search index. It does not publish full User-Agent strings, and the JSON is one shared prefix list. A prefix match does not tell those three tokens apart.

Perplexity's crawler doc, HTTP 200, 211797 bytes, `https://docs.perplexity.ai/docs/resources/perplexity-crawlers`, gives:

- PerplexityBot: `Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)`
- Perplexity-User: `Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)`

The page says Perplexity-User generally ignores robots.txt because a user requested the fetch, and that each token should be matched against its own IP list, refreshed from the JSON.

Google's verify page, HTTP 200, 71227 bytes, last updated 2026-11-23 UTC, `https://developers.google.com/crawling/docs/crawlers-fetchers/verify-google-requests`, says to reverse-resolve to `crawl-*.googlebot.com` or `geo-crawl-*.geo.googlebot.com` and then forward-confirm. Other classes use `rate-limited-proxy-*.google.com`, `gae.googleusercontent.com`, or `google-proxy-*.google.com`. The common-crawlers page, HTTP 200, says `common-crawlers.json` lists common crawlers such as Googlebot. It is not a Googlebot-only file. The legacy URL `https://developers.google.com/static/search/apis/ipranges/googlebot.json` returned HTTP 301, 279 bytes, to `common-crawlers.json`. Redirects were not followed. The target was fetched on its own and returned 200.

`user-triggered-agents.json` is the Google-Agent list. The allow-Google-Agent page, HTTP 200, says the User-Agent contains `Google-Agent`, the IP comes from that file, and a signed request uses `Signature-Agent: g="https://agent.bot.goog"`. The user-triggered fetchers page, HTTP 200, gives example User-Agent strings that contain `Google-Agent` and `+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent`. It says user-triggered fetchers generally ignore robots.txt.

`special-crawlers.json` returned HTTP 200, 19109 bytes, 272 prefixes (136 ipv4 and 136 ipv6), `creationTime` `2026-12-03T15:56:01.000000`. `user-triggered-fetchers-google.json` returned HTTP 200, 35317 bytes, 504 prefixes (252 ipv4 and 252 ipv6), the same `creationTime`. Both are outside the Googlebot question. They are not the Googlebot allowlist.

Identity order for a log line, from the pages above:

1. If `Signature-Agent` is present, fetch that URL with redirects off. Verify the signature. Accept a dictionary (Google's documented form) and, if you need the OpenAI and Cloudflare documented form, also accept a bare quoted string.
2. Else match the token to its own IP file. Anthropic is the exception: one file covers three tokens.
3. A User-Agent token with no prefix match and no valid signature is `ua_only`. It is spoofable.
4. Googlebot additionally has reverse DNS. Google-Agent additionally has the experimental directory, and Google says the signature is not on every request.

## Lane B: ecosystem reuse

GitHub REST `GET /repos/{owner}/{repo}` returned HTTP 200 for every repository in the table. "Last commit" is `GET /repos/{owner}/{repo}/commits?per_page=1` on the default branch. `pushed_at` can move because of a non-default ref, so both are recorded when they differ. License SPDX from the license API is recorded, and where that API returned `NOASSERTION` the raw `LICENSE` file was fetched at HTTP 200.

Active means a default-branch commit in 2026. The table has 22 repositories, all with a 2026 default-branch commit. Ten is the minimum the brief asked for. Commit identifiers below are the first 12 hex characters of the default-branch SHA. `ua-parser/uap-core` is the oldest of the set (default-branch commit 2026-08-24, push 2026-10-05).

| Repository | Stars | License as fetched | Commit (12 hex) | Commit time | pushed_at |
| --- | ---: | --- | --- | --- | --- |
| cloudflare/web-bot-auth | 194 | Apache-2.0 | 6762be269d52 | 2026-12-02T15:41:27Z | 2026-12-02T15:41:33Z |
| TecharoHQ/samesame | 12 | AGPL-3.0 | aeaca0892867 | 2026-09-28T18:39:40Z | 2026-09-28T20:31:47Z |
| traceloop/openllmetry | 7565 | Apache-2.0 | b870d8afabc4 | 2026-12-01T14:58:19Z | 2026-12-02T13:16:25Z |
| traceloop/opentelemetry-mcp-server | 207 | Apache-2.0 | d03e08a2b263 | 2026-11-05T12:32:23Z | 2026-11-05T12:32:27Z |
| open-telemetry/semantic-conventions | 702 | Apache-2.0 | c5d086c70a51 | 2026-12-04T05:27:47Z | 2026-12-04T05:28:43Z |
| open-telemetry/semantic-conventions-genai | 584 | Apache-2.0 | 8fbc6e78211c | 2026-12-04T04:40:52Z | 2026-12-04T04:42:16Z |
| open-telemetry/opentelemetry-collector | 7828 | Apache-2.0 | 13f9bda90eeb | 2026-12-03T22:01:40Z | 2026-12-03T23:00:43Z |
| langfuse/langfuse | 38204 | MIT Expat outside the ee paths in LICENSE | 19bfd9040774 | 2026-12-04T09:14:40Z | 2026-12-04T09:30:35Z |
| Arize-ai/phoenix | 12537 | Elastic License 2.0 | 68a6c6bc249b | 2026-12-03T23:59:35Z | 2026-12-04T09:16:25Z |
| Arize-ai/openinference | 1352 | Apache-2.0 | 52f2e2d4564c | 2026-12-03T22:44:59Z | 2026-12-04T06:37:33Z |
| modelcontextprotocol/python-sdk | 25054 | MIT | 77001c96f950 | 2026-11-05T10:45:39Z | 2026-12-01T16:52:41Z |
| monperrus/crawler-user-agents | 1417 | MIT, branch `master` | 34c219c0709b | 2026-12-03T05:02:09Z | 2026-12-03T05:03:18Z |
| x402-foundation/x402 | 6848 | Apache-2.0 | a7aee5c8a514 | 2026-12-04T08:35:07Z | 2026-12-04T08:35:19Z |
| coinbase/x402 | 188 | Apache-2.0, fork | 0e6e8c55d86b | 2026-10-15T17:26:05Z | 2026-12-03T19:37:16Z |
| tempoxyz/mpp | 95 | Apache-2.0 (API); tree also has `LICENSE-MIT` and `LICENSE-APACHE` | 6ceb65c74a1e | 2026-12-04T01:28:13Z | 2026-12-04T01:28:14Z |
| PostHog/posthog | 41359 | MIT Expat outside `ee/`, branch `master` | ca5b7864456c | 2026-12-04T09:24:39Z | 2026-12-04T09:32:41Z |
| matomo-org/matomo | 22090 | GPL-3.0, branch `6.x-dev` | 78d4fbcf2873 | 2026-12-03T21:46:07Z | 2026-12-04T09:19:19Z |
| snowplow/snowplow | 7053 | Apache-2.0, branch `master` | 7c0261f13c08 | 2026-12-01T09:09:08Z | 2026-12-01T09:09:16Z |
| tracking202/prosper202 | 28 | BUSL-1.1, branch `master` | d4d1a39607e7 | 2026-12-02T04:35:01Z | 2026-12-04T08:10:12Z |
| plausible/analytics | 30002 | AGPL-3.0 | 53c6ce3c476a | 2026-12-03T23:07:27Z | 2026-12-04T04:52:42Z |
| SigNoz/signoz | 32788 | MIT Expat outside `ee/` and `cmd/enterprise/` | b098f8d4e90a | 2026-12-04T09:03:48Z | 2026-12-04T09:21:07Z |
| ua-parser/uap-core | 829 | Apache-2.0 (raw LICENSE; API said NOASSERTION) | 73e7340c3ed8 | 2026-08-24T12:09:38Z | 2026-10-05T05:43:37Z |

The GitHub contents API returned 404 for `LICENSE` on langfuse, phoenix, posthog, prosper202, signoz, and uap-core. `raw.githubusercontent.com` returned HTTP 200 for each of those files. The license sentences below come from those raw files, not from the SPDX guess.

- langfuse: the LICENSE file says content under `ee/`, `web/src/ee/`, `worker/src/ee/`, and `packages/shared/src/server/ee/` is under `ee/LICENSE`, and content outside those directories is MIT Expat. The copyright line reads ClickHouse, Inc. 2023-2026. It is quoted as fetched.
- posthog: content under `ee/` is under `ee/LICENSE`, and content outside that directory is MIT Expat.
- signoz: content under `ee/` and `cmd/enterprise/` is under `ee/LICENSE`, and content outside those directories is MIT Expat.
- phoenix: the LICENSE file is Elastic License 2.0. That is not an OSI drop-in.
- prosper202: Business Source License 1.1, licensor Blue Terra LLC, copyright 2024-2026. The additional use grant allows any purpose, including production, except offering the Licensed Work as a hosted or managed service to third parties. Change Date 2031-02-22. Change License GPL-2.0-or-later.
- uap-core: the LICENSE file is Apache-2.0, copyright 2009 Google Inc.
- tempoxyz/mpp: the license API reports Apache-2.0. The tree also contains `LICENSE-MIT` and `LICENSE-APACHE`. The MIT file was not fully read, so this packet does not claim a dual-license grant beyond the two filenames and the API SPDX.

`coinbase/x402` is a fork. Parent and source are `x402-foundation/x402`. Its default-branch commit is 2026-10-15 even though `pushed_at` is 2026-12-03. The canonical spec is the foundation repository. `modelcontextprotocol/python-sdk` shows the same pattern: default-branch commit 2026-11-05, `pushed_at` 2026-12-01.

### What is reusable

`cloudflare/web-bot-auth` is a maintained signer and verifier library (Apache-2.0, commit message on 2026-12-02: fix http-message-sig decimal timestamp scanning). It is not an attribution schema. `TecharoHQ/samesame` is Web Bot Auth for Anubis, AGPL-3.0, 12 stars, last release commit 2026-09-28. Small, and the license is AGPL.

`monperrus/crawler-user-agents` at commit `34c219c0709b` was fetched from raw GitHub, HTTP 200, 555486 bytes, sha256 `b992eb84d1227c37e0b19164d2770381a7ccd6b1fed82d64220588d612e4842c`. The file is a JSON array of 1520 objects. The field union is `instances`, `depends_on`, `verification`, `url`, `tags`, `addition_date`, `pattern`, `description`. Zero objects contain an `ipv4` or `prefix` string. 15 of 1520 have a `verification` member. The first of those is Yeti, type `web-bot-auth`, directory `https://bot.naver.com/.well-known/http-message-signatures-directory`. That Naver directory was not fetched. Tag counts in the file include `ai-crawler` 79, `ai-user-fetch` 5, and `seo` 550. The GPTBot entry has pattern `GPTBot`, `addition_date` `2023/08/09`, an instance that still says `GPTBot/1.0`, url `https://platform.openai.com/docs/gptbot`, tag `ai-crawler`, and no `verification`. The OAI-SearchBot entry has `addition_date` `2024/09/24`, instance `OAI-SearchBot/1.0`, url `https://platform.openai.com/docs/bots`, tags `ai-crawler` and `search-engine`. The Google-Agent entry has `addition_date` `2026/04/26`, tag `browser-automation`, and `verification` `[{type: web-bot-auth, directory: https://agent.bot.goog/.well-known/http-message-signatures-directory}]`. That directory URL is the one this run fetched at HTTP 200. A pattern match is spoofable. The file is not an IP allowlist.

`open-telemetry/semantic-conventions` `docs/gen-ai/gen-ai-spans.md` at commit `c5d086c70a51` is a 396-byte move notice. The conventions moved to `open-telemetry/semantic-conventions-genai` and are no longer maintained in the old repository. The new repository's `docs/gen-ai/gen-ai-spans.md` at commit `8fbc6e78211c` was fetched, HTTP 200, 49792 bytes, sha256 `340c1441a6e5abf83e816059f98133ba96728152ff4265d6063141112b0c4e28`. The page status is Development. Attribute names present in that file include `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.response.model`, `gen_ai.response.id`, `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.tool.call.arguments`, and `gen_ai.tool.call.result`. Those attributes describe model calls. They do not describe a Search Console surface, a bot prefix, or a payment receipt. `gen_ai.input.messages` can carry prompt text, so the zero-PII profile below leaves it unset.

`traceloop/openllmetry` instruments GenAI calls into OpenTelemetry. `traceloop/opentelemetry-mcp-server` exposes MCP tools that query traces. `modelcontextprotocol/python-sdk` is the MCP SDK. `openinference` is Apache-2.0 instrumentation. None of those fetched descriptions is a crawl-to-LTV schema.

`x402-foundation/x402` `specs/x402-specification-v2.md` at commit `a7aee5c8a514` was fetched, HTTP 200, 39012 bytes, sha256 `c0c94b8cc8ed6b95ebc85c893277b6259a8ff92c0545d746c9574a1682ccb1a5`. The GitHub contents API reports the same byte size. Reusable types:

- `PaymentRequired`: `x402Version` 2, optional `error`, `resource` (`url` required; `description`, `mimeType`, `serviceName`, `tags`, `iconUrl` optional), `accepts[]` (`scheme`, `network` as CAIP-2, `amount` as an atomic string, `asset`, `payTo`, `maxTimeoutSeconds`, optional `extra`), optional `extensions`. On the wire the challenge is a base64 `PAYMENT-REQUIRED` header.
- `SettleResponse`: `success`, optional `errorReason`, optional `errorMessage`, optional `payer`, `transaction` (required, empty string if nothing was broadcast), `network`, optional `amount`, optional `extensions`.

The spec also names schemes `exact`, `upto`, `batch-settlement`, and `auth-capture`, and flows `authorization` (verify, then resource, then settle), `upfront`, and `escrow`. A challenge `amount` is not a receipt. This run paid nothing and read zero settlement bodies. `payTo` and `payer` are omitted from the default event.

`tempoxyz/mpp` `schemas/discovery.schema.json` at commit `6ceb65c74a1e` was fetched, HTTP 200, 9975 bytes, sha256 `6b48767357de93e93c0f0c48eb7f23deb1e8f4329dacfeae5a26276db854760c`. `$id` is `https://mpp.tempo.xyz/schemas/discovery.schema.json`. Title is MPP Service Discovery. Required members are `version` (const 1) and `services`. A service requires `id`, `name`, `serviceUrl`, `endpoints`, and `methods`. `EndpointPayment` requires `intent` (`charge` or `session`) and `method`. Optional properties include `amount`, `currency`, `decimals`, `unitType`, `dynamic`, `amountHint`, and `description`. The schema text says human price is `amount` divided by 10 to the power of `decimals`. This is a price catalog. It is not a paid receipt, and it is not a traffic-attribution event.

`tracking202/prosper202` README at commit `d4d1a39607e7` was fetched, HTTP 200, 35214 bytes, sha256 `fbb01cc927254970f43f84489f3f8ae94831af351414f6f2cc34b5229c498601`. The README says conversion value is spread over the visitor's clicks under last-touch, first-touch, linear, time-decay, and position-based models, joined by first-party identity signals and never by IP, with reports by campaign, source, keyword, landing page, country, device, or day. It says REST `/api/v3/` with bearer auth includes multi-touch attribution and customer LTV, and it names SKAdNetwork, AdAttributionKit, and the Android Play referrer. This run did not fetch an OpenAPI document, so a machine-readable event schema was not confirmed. The latest default-branch commit message is a GitHub Actions bump. 28 stars. BUSL-1.1 means it is not an OSI drop-in, and the hosted-service exclusion is in the license grant. The model names are the reusable part. The license and the missing OpenAPI bound that reuse.

`https://hyros.com/` returned HTTP 200, 794309 bytes. The fetched homepage markets AI Swarm Tracking and a prompt-built feature. It contains a testimonial sentence about scaling ad spend by 43 percent. That sentence is marketing. It is not a measurement this run repeated. The fetched homepage does not contain a JSON event schema, an OpenAPI document, or a field list. Tier 1: this URL does not publish a schema. Tier 3: another URL could. No second Hyros URL was fetched.

langfuse, SigNoz, PostHog, Matomo, Snowplow, and Plausible are maintained analytics products. Their fetched descriptions are traces, product analytics, or web analytics. PostHog and SigNoz mention MCP in the repository description. This run fetched their licenses and repository metadata. It did not read an event schema out of those monorepos. Tier 1 stops at the description and the license. A claim that no file inside them mentions multi-touch is tier 3 and is not made.

`ua-parser/uap-core` is a browser User-Agent regex corpus under Apache-2.0. It is a negative example for this brief: it does not publish AI-bot IP ranges or HTTP message signatures.

`https://www.x402.org/` returned HTTP 301 to `https://x402.org/` and was not followed. `https://docs.cdp.coinbase.com/x402/core-concepts/how-x402-works` returned HTTP 404. The spec text above is from the foundation repository, not from those two URLs.

## Proposed event schema

evidence_tier: 3 for the schema as a whole. Each field names the tier 1 source it copies. This is a proposal. It is not an IETF draft, a Google schema, a Hyros export, or a claim that any repository already emits it.

Zero-PII defaults:

- Do not store the raw IP. Store `prefix_match` as true, false, or unknown, plus `source_list_url` and the file's `creationTime`.
- Do not store the full User-Agent. Store the bot token. A sha256 of the User-Agent is optional and off.
- Do not store a searcher id, an email, a wallet, `payer`, or `payTo`.
- Do not store a raw Search Console query. Query groups are aggregates. Leave the group label null unless the operator turns it on.
- Do not store prompt text from `gen_ai.input.messages`.
- The journey id is a random UUID generated by the collector. It is not a hash of an IP, an email, or a wallet.
- `paid` on this research packet is false. A 402 challenge does not set `is_receipt`.

```json
{
  "schema": "agentic-traffic-attribution/1",
  "pii_profile": "none",
  "journey_id": "00000000-0000-4000-8000-000000000000",
  "stage": "crawl",
  "occurred_at": "2026-12-04T00:00:00Z",
  "paid": false,
  "subject": {
    "resource_url": "https://example.com/page"
  },
  "crawl": {
    "bot_token": "OAI-SearchBot",
    "operator": "openai",
    "robots_role": "search",
    "identity_method": "ip_prefix",
    "source_list_url": "https://openai.com/searchbot.json",
    "source_list_creation_time": "2026-01-02T11:00:00.000000",
    "prefix_match": true,
    "signature_agent_url": null,
    "header_form": "absent",
    "signature_tag": null,
    "signature_keyid": null,
    "signature_verified": "not_checked"
  },
  "citation_gsc": null,
  "discovery": null,
  "quote_402": null,
  "settlement": null,
  "ltv": null
}
```

Stage values: `crawl`, `citation_gsc`, `discovery`, `quote_402`, `settlement`, `ltv`. One journey is several events that share `journey_id`. Settlement and LTV are separate stages so a receipt does not invent revenue and a revenue row does not invent a receipt.

`crawl.identity_method`: `ip_prefix`, `reverse_dns`, `http_message_signature`, `ua_only`. `crawl.header_form`: `dictionary`, `sf_string`, `absent`. `crawl.signature_verified`: `true`, `false`, `not_checked`. `crawl.robots_role`: `training`, `search`, `user_fetch`, `unknown`. Anthropic prefix matches stay `unknown` for the token split unless the User-Agent token is also present, and even then the identity method stays `ip_prefix` plus `ua_only` for the token, because the IP file is shared.

`citation_gsc`, when the stage is the GSC export:

```json
{
  "surface": "ai_overviews_and_ai_mode",
  "source": "ui_export",
  "api_split": false,
  "metrics": {"clicks": 0, "impressions": 0, "ctr": 0.0},
  "dimension": "page",
  "query_group_label": null,
  "impression_share_range": null,
  "timezone": "PT"
}
```

`surface`: `ai_overviews_and_ai_mode`, `discover_generative_ai`, `platform_property`, `property_group`, `insights_query_group`, `blended_web`. `source`: `ui_export`, `search_analytics_api`, `bigquery_bulk`, `unspecified`. `api_split` stays false while the documented Search Analytics type enum and the documented search appearance table have no AI Overview or AI Mode value. `impression_share_range`: `0-20`, `20-40`, `40-60`, `60-80`, `80-100`, or null. There is no exact-share field.

`discovery`:

```json
{
  "channel": "search_citation",
  "platform": null
}
```

`channel`: `crawl`, `search_citation`, `user_fetch`, `platform_property`, `direct`. `platform`: `web`, `instagram`, `tiktok`, `x`, `youtube`, or null. In-app views are not a field. Search Console's platform-property page says it does not measure them.

`quote_402` copies x402 v2 `PaymentRequired` or an MPP `EndpointPayment`. `is_receipt` is false.

```json
{
  "protocol": "x402",
  "http_status": 402,
  "x402_version": 2,
  "scheme": "exact",
  "network": "eip155:84532",
  "amount_atomic": "1000",
  "asset": "0x0000000000000000000000000000000000000000",
  "max_timeout_seconds": 60,
  "resource_url": "https://example.com/page",
  "pay_to_stored": false,
  "is_receipt": false
}
```

`settlement` copies x402 v2 `SettleResponse` with `payer` omitted. `is_receipt` is true only when `success` is true and `transaction` is a non-empty string.

```json
{
  "protocol": "x402",
  "success": true,
  "network": "eip155:84532",
  "amount_atomic": "1000",
  "transaction": "0x0000000000000000000000000000000000000000000000000000000000000000",
  "payer_stored": false,
  "is_receipt": true
}
```

`ltv` stays null unless the operator supplies an opaque id. The join key must not be an IP, an email, a wallet, a full User-Agent, or a raw query. Model names match the Prosper202 README and are optional.

```json
{
  "opaque_customer_ref": null,
  "model": null,
  "revenue_atomic": null,
  "currency": null,
  "join_forbidden": ["ip", "email", "wallet", "full_user_agent", "raw_query"]
}
```

`model`, when set: `last_touch`, `first_touch`, `linear`, `time_decay`, `position`. An MPP catalog row uses the same `quote_402` object with `protocol` `mpp`, `scheme` set from `method`, and `is_receipt` false.

Integration order:

1. Parse the log token. Match the operator JSON for that token. Record `prefix_match` and the file `creationTime`. Drop the IP.
2. If `Signature-Agent` is present, resolve it with redirects off. Record `header_form`, `keyid`, and `signature_verified`. Do not attach an allow decision while verification is `not_checked`.
3. Ingest the Search Console UI export for the generative AI reports. Keep `api_split` false. Store impression share as a range.
4. On HTTP 402, store the challenge with `is_receipt` false.
5. On a settle response, store `success`, `network`, `amount_atomic`, and `transaction`. Set `is_receipt` from those two fields. Leave `payer` out.
6. Attach LTV only through `opaque_customer_ref`.

## Limits

- No BigQuery table was queried. The published schema page is the tier 1 source.
- HTTP message signatures were not cryptographically verified. RFC 7638 was not fetched. The thumbprint comparison is a local hash.
- No browser session clicked an Insights query group, so the conflict between "individual queries stay private" and "click a group for the full list" is unresolved.
- `adsbot.json` was not fetched. The Naver well-known directory was not fetched. `https://x402.org/` was not fetched after the 301.
- Hyros was fetched at the homepage only.
- Analytics monorepos were not file-searched for a hidden multi-touch schema.
- This run read zero payment receipts and paid nothing.
