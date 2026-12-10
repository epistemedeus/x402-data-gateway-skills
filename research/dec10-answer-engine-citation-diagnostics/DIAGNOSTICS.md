# Answer-engine citation diagnostics

Role: Answer-Engine-Citation-Diagnostics. Audiences for the patch list: GEO & Open-Data Author, and Graph & Hyros Engineer.

Probe window: the 64-request batch ran 2026-12-10T10:55:17Z through 2026-12-10T10:55:37Z. Follow-up GETs were later the same UTC day. The lab paint samples were taken at 2026-12-10T11:00:42Z.

Base tree: `origin/main` at `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`, committer date `2026-12-03T21:29:08-08:00`, subject `Merge pull request #83 from epistemedeus/codex/connector-install-parity-20261204`.

User-Agent on every GET from this run: `AnswerEngineCitationDiagnostics/1.0 (unpaid read-only; contact@neomorphic.io)`.

No `X-Pilot-QA` header was sent. These requests are not demand and not revenue. No POST was sent. No payment header value, cookie, or secret was stored. No human-facing site UI or copy was edited.

Evidence classes used below: `LIVE`, `FILE_ON_MAIN`, `source_claim`, `ADMIT-ONLY`, `DEMAND`, and `insufficient-evidence`. `PR-FILE` was not available: this pass did not use a pull request diff as a source for the URL list.

## The seven zero-CTR URLs

Evidence: `insufficient-evidence`. Also `DEMAND` for the count and the host, because the task names seven ein.llc Google Search Console AI Overview URLs and does not list their paths.

What was checked:

- `FILE_ON_MAIN`. `git grep` of `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a` for `zero-CTR`, `AI Overview`, `Search Console`, `ai-catalog`, and `SEP-2127` returned no matches.
- A public GitHub code search of `repo:epistemedeus/x402-data-gateway-skills` for those terms returned `total_count` 0 with `incomplete_results` true. That call is not proof of absence.
- `source_claim`. `origin/research/dec10-ein-5472-geo-competitor-audit` at `52222b6575086477c2a78aaaaa48b5fa5c32996b`, committer date `2026-12-10T10:32:40+00:00`, file `research/dec10-ein-5472-geo-competitor-audit/CITATION-GAP.md`, says the seven URLs were not in that audit's sources and that no list was invented. That commit is not on `main`. This pass repeated the `main` grep and the live fetches rather than treating that note as the measurement.
- `LIVE`. `https://ein.llc/sitemap.xml` HTTP 200, decoded 807792 bytes, SHA-256 `255bd7d1d47a9debf51f83c23433dc90a7a4ee8cab4a41d51f968e2f388e85ee`, 322 `loc` values. Counts of `gsc`, `search console`, `zero-ctr`, `zero ctr`, and `ai overview` in that body: 0.
- `LIVE`. `https://ein.llc/llms.txt` HTTP 200, decoded 20590 bytes, SHA-256 `4ec3975359147e5fa5302e1f90e83659a396d0ae2f4fe037ba3b5184a2d89fbd`. The same five needles: 0.
- A public web search did not return a page that listed seven ein.llc Search Console URLs. That search is not a saved primary document.

No URL list is invented here. Page-level CTR, impressions, and AI Overview query strings for those seven paths are `insufficient-evidence`. Host-level files still apply to every path on `https://ein.llc` if the demanded host is right. Path-level `noindex` for the unknown seven cannot be checked.

The homepage JSON-LD contains 7 `Question` nodes. That count is the schema graph on one page. It is not the Search Console list.

## Method

`LIVE` unless noted. GET only, HTTPS, `Accept-Encoding: gzip`, timeout 20 seconds, at most 5 redirects, wire cap 2500000 bytes. `www` hosts were requested once and followed.

HTML sample rule, applied after the discovery files: same-host `llms.txt` links in file order whose path does not end in a skipped asset extension, capped at 5, plus the origin `/`. This sample is not the seven Search Console URLs. `https://ein.llc/mcp` was inside that cap and is documented with the MCP row, not as an HTML article.

A second pass fetched three `llms.txt` guide URLs, the sitemap-first SameDayDesk guide, and `https://ein.llc/blocked/`.

Answer-first rule used here: the first `<p>` outside `nav`, `header`, `footer`, and `aside`, with at least 25 words and sentence punctuation inside 400 characters. A separate column is the first such `<p>` that is also inside `main` or `article`. This is a parser rule, not a citation.

Lab paint: Chrome/157.0.8103.50, headless, viewport 390x844, `deviceScaleFactor` 1, cache disabled, no CPU throttle and no network throttle. One `PerformanceObserver` sample of `largest-contentful-paint` installed before navigation. `performance.getEntriesByType('largest-contentful-paint')` stayed empty in this browser even when the observer fired, so the empty buffer is not a finding of no paint. These times are one unthrottled lab sample. Field CrUX LCP was not requested. Field LCP is `insufficient-evidence`.

## Robots and the AI Overview control

Evidence for the three files: `LIVE`. Evidence for the comment's intent: `ADMIT-ONLY`. Evidence for what Google says the token does: `source_claim` from pages fetched `LIVE`.

| Host | Status | Decoded bytes | SHA-256 | AI tokens |
| --- | ---: | ---: | --- | --- |
| `https://ein.llc/robots.txt` | 200 | 934 | `9194161c62f3d7fdcf19a99bf0a4f6f20b9ad9c540b7335af929c2a27d030fb2` | `User-agent: *` and named AI tokens, `Allow: /` |
| `https://samedaydesk.com/robots.txt` | 200 | 628 | `c2899caf2965c185708d5335ecfcac3d7f97cb72c499896529acf416b8002229` | `User-agent: *` and named AI tokens, `Allow: /` |
| `https://neomorphic.io/robots.txt` | 200 | 227 | `ddeba0b3c686fdb67fed32de531776b8e6c1b28d435b5ea8617cb07a37ae5cc3` | `User-agent: *` and named AI tokens, `Allow: /` |

Each file names `Google-Extended` and sets `Allow: /`. None of the three disallows `Googlebot`. Each names its own `Sitemap`.

The ein.llc comment says AI search, live retrieval, and training crawlers are intentionally welcome and that nothing is disallowed. That sentence is the file's own statement (`ADMIT-ONLY`). The `Allow: /` rules are the bytes (`LIVE`).

`https://developers.google.com/crawling/docs/google-extended` was fetched twice. First decoded SHA-256 `17ff560886b928b24bc14c488350b22e23250eadd16a125d3b10bb9a97314628` (66810 bytes). Later the same day, SHA-256 `38d2bc726676e82f318e414af0358fce73533f9cc5052cd6f2602c46993c8361` (66810 bytes). The document is not byte-stable. Both copies contain the token name and the AI Overviews sentence. The first copy's visible text says Google-Extended does not impact inclusion in Google Search and is not a Search ranking signal, and it points the Search grounding control (AI Overviews and AI Mode) at the Search generative AI control in Google Search Console.

`https://developers.google.com/search/docs/fundamentals/gen-ai-controls` first SHA-256 `77d4ee9ccf44b8503fb2d6b1dee5160b2c2bb53985063f37a4221dced386be22` (186896 bytes), later SHA-256 `3e1dce6f6ed930f8be6fbdf9f55f313b0312873ed5af198476381af31d67708f` (186896 bytes). The later plain text says `nosnippet` and `max-snippet` can prevent content being used as a direct input for AI Overviews and AI Mode, and that the Search generative AI control is set in Search Console settings.

Search Console was not opened. Whether any of the three properties has excluded itself in that setting is `insufficient-evidence`. On the HTML sampled below, the string `nosnippet` occurred 0 times, except where a different robots directive is named.

Robots allow-lists are not why these pages would miss an AI Overview, and they are not evidence that a page is cited.

## llms.txt

Evidence: `LIVE`.

| URL | Status | Type | Decoded bytes | SHA-256 | H1 | HTML body | Links | GSC needles |
| --- | ---: | --- | ---: | --- | --- | --- | ---: | ---: |
| `https://ein.llc/llms.txt` | 200 | `text/plain; charset=utf-8` | 20590 | `4ec3975359147e5fa5302e1f90e83659a396d0ae2f4fe037ba3b5184a2d89fbd` | yes | no | 67 | 0 |
| `https://samedaydesk.com/llms.txt` | 200 | `text/plain; charset=utf-8` | 4380 | `01b8676d503d636d37b39ed52f87f0c52e570b6157de74372449ad2808edab90` | yes | no | 38 | 0 |
| `https://neomorphic.io/llms.txt` | 200 | `text/plain; charset=UTF-8` | 11062 | `73c01d13443d99841003b8ee5137df6a73ba1a8b2fe215f6b47953a401c0356c` | yes | no | 57 | 0 |

The ein.llc H1 blockquote states the formation offer, including 299 USD plus the state fee through 2026-12-31 and a Wyoming total of 399 USD, and it points at `https://ein.llc/mcp`. Guide items in that file lead with a direct answer. Those lines are a machine-readable win even when the HTML's first `<p>` is a banner.

SameDayDesk's file links `https://samedaydesk.com/api/tools/ai-readiness?url=https://example.com` and `https://samedaydesk.com/agent-readiness?host=example.com&format=documentation`. Those GETs returned HTTP 200, `application/json`, decoded 22665 bytes (SHA-256 `c2858b7bb04e757824da44893a5632c88dcaf97ff4865e9cad56e75a4cdd79a5`) and 1249 bytes (SHA-256 `51864472e68944440e3eaf726d35db4157ae46cfca09dd8ca826d6467184f0ce`). `example.com` is the host written in the public `llms.txt`. It is not a customer, and the responses are not demand or revenue. Response scores were not copied.

`FILE_ON_MAIN` `conformance-index/run_index.py` treats an HTML body or a missing H1 on `/llms.txt` as a finding. None of these three responses hit that failure.

## ai-catalog.json and SEP-2127

Evidence: `LIVE` for the responses. `source_claim` for the discovery procedure, from `https://raw.githubusercontent.com/modelcontextprotocol/ext-server-card/main/docs/discovery.md` HTTP 200, 13590 bytes, SHA-256 `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18`. That file says clients should fetch `/.well-known/ai-catalog.json` and then a server card, and that a card may live at the streamable HTTP URL plus `/server-card`, requested with `Accept: application/mcp-server-card+json`. The SEP HTML page `https://modelcontextprotocol.io/seps/2127-mcp-server-cards` was HTTP 200, 236254 bytes, SHA-256 `f2683d48d6a47430f6356fb715b0ddd48c9c97d30e5cb8066e96c71cd322ab3f`. Its `Link` header does not point at these three sites.

`rel="ai-catalog"` occurred in 0 `Link` headers across the 64 responses. Homepage `Link` headers point at `start.md` as `rel="alternate"`, not at a catalog.

| URL | Status | What came back |
| --- | ---: | --- |
| `https://ein.llc/.well-known/ai-catalog.json` | 404 | `text/html`, 70720 bytes, SHA-256 `b6366081c821dce0a148847090e10819d2c21c909b9be6935478a4291bb199ae`, title `Page not found : EIN.LLC`, meta robots `noindex`. Same body for `/ai-catalog.json`, `/server-card`, and `/mcp/server-card`. |
| `https://samedaydesk.com/.well-known/ai-catalog.json` | 404 | `text/plain`, 10 bytes, SHA-256 `493fda53120050f85836032324409be6c6484f90a0755ae0c6a673ba7626818b`, body `Not found`. Same body for `/ai-catalog.json`. `/server-card` and `/mcp/server-card` are HTML 404, 5096 bytes, SHA-256 `d9514f1ad2adb26a31404e5de68b7b016adba65d4dfb4e0d4dd9779a390fcc1b`, meta robots `noindex,follow`. |
| `https://neomorphic.io/.well-known/ai-catalog.json` | 404 | `text/html`, 12698 bytes, SHA-256 `468df42dfee4e4d3ceace0731c675f08553da3427f41c2e53fddface963d1d14`, title `No Record Found`, meta robots `noindex,nofollow`. Same body for `/ai-catalog.json`, `/server-card`, and `/mcp/server-card`. |
| `https://api.neomorphic.io/commons/mcp/server-card` | 404 | `application/json`, 89 bytes, SHA-256 `3dada5b345e4bf848d80fd97aadab6cb79d4975fd8d451c6206f9b3309e5d14d`. Not a server card. |

Cards are absent. Older discovery files are present:

| URL | Status | Decoded bytes | SHA-256 | Observed identity |
| --- | ---: | ---: | --- | --- |
| `https://ein.llc/.well-known/mcp.json` | 200 | 1021 | `dd82f36e13d76ccfc29fb9f1eef3632f008513fdc03cacd285816cf46679d425` | name `EIN.LLC`, `protocolVersion` `2025-11-25`, url `https://ein.llc/mcp` |
| `https://ein.llc/.well-known/agent-card.json` | 200 | 4974 | `43b5c585240d22406e1c3e8433a618c6283bda345aba31402744917536cec593` | name `EIN.LLC`, version `2026.12.3` |
| `https://ein.llc/mcp` | 405 | 735 | `07a71882751a5c8d9d29b6c77a0fc16675296aa63eb87e31682b45df2c1add13` | `application/problem+json`. `Link: <https://ein.llc/skill.md>; rel="help"` |
| `https://samedaydesk.com/.well-known/mcp.json` | 200 | 588 | `003dd67df459d7a681fc8dd8735c6034e63e0620261ea273235bde96c8d59f90` | name `com.samedaydesk/task-evidence`, version `1.2.0`. `Link` includes `rel="api-catalog"` |
| `https://samedaydesk.com/.well-known/agent-card.json` | 200 | 5713 | `f81fa3aea27603f963f0b4321818e1aae7439cd86819b0d56d42e2b2ae19932e` | name `SameDayDesk`, version `1.2.0` |
| `https://samedaydesk.com/mcp` | 200 | 646 | `9ad990305b08245ec824b52800b5cda7f2194661465e3f0fea00080b42b716d2` | `text/plain`, not a server card |
| `https://neomorphic.io/.well-known/mcp.json` | 200 | 372 | `05f8b2cd7c93198fd5030dc0140a720d5315972d53b74aedd00b5ea11eeb701c` | name `io.github.epistemedeus/neomorphic-commons`, url `https://api.neomorphic.io/commons/mcp` |
| `https://neomorphic.io/.well-known/agent-card.json` | 200 | 1026 | `00a0d16b04aa68f17b634186253f76f827c2c3be25d9446d1132fed079fb9be9` | name `Neomorphic House`, version `1.0.0` |
| `https://api.neomorphic.io/commons/mcp` | 406 | 116 | `bc84bb4f21ce44f5b18e9dc7ac4f55ab6fcfb70418fe0d74ea902a3c768d3ff7` | JSON-RPC error object, not a card |

`FILE_ON_MAIN` `README.md` already names `https://samedaydesk.com/mcp`, `https://api.neomorphic.io/commons/mcp`, and `https://ein.llc/mcp`. Those URLs are real. They are not server cards and not an AI Catalog.

A client that only fetches `/.well-known/ai-catalog.json` gets a 404 on all three origins. On ein.llc and neomorphic.io that 404 is an HTML document, so a client that does not check the status can parse the wrong media type.

## Sitemaps

Evidence: `LIVE`.

| URL | Status | Decoded bytes | SHA-256 | `loc` count |
| --- | ---: | ---: | --- | ---: |
| `https://ein.llc/sitemap.xml` | 200 | 807792 | `255bd7d1d47a9debf51f83c23433dc90a7a4ee8cab4a41d51f968e2f388e85ee` | 322 |
| `https://samedaydesk.com/sitemap.xml` | 200 | 9886 | `b2620dfff3a5b70d72265e479213ff99d34fd47f68cfd08469272f06fe8bb6a1` | 52 |
| `https://neomorphic.io/sitemap.xml` | 200 | 7070 | `3d0b761058a9beda31af53695dd181c232734a239f581401cb6f17b63ddb36f4` | 80 |

ein.llc first path segment, largest groups: `/blocked` 58, `/guides` 30. A raw substring `/blocked` matched 92 locs because 34 more sit under a language prefix, for example `https://ein.llc/fr/blocked/google-play-merchant-morocco`. `/guides` as a path prefix matched 30. SameDayDesk first segments include `/guides` 15. The first three guide locs are `https://samedaydesk.com/guides/get-cited-by-ai-search.html`, `https://samedaydesk.com/guides/how-to-hire-ai-agents-2026.html`, and `https://samedaydesk.com/guides/instagram-whatsapp-dm-automation-manychat-2026.html`. Only the first was fetched. Neomorphic's largest groups are `/lab` 21 and `/labs` 18.

`https://ein.llc/blocked/` returned HTTP 200, `text/html`, 61427 bytes, SHA-256 prefix `64ca349e7109151c` (first 16 hex digits of that response). No `X-Robots-Tag`. No meta robots. Title `Get paid with your US company : EIN.LLC`. H1 `Your US company. A way to get paid.` JSON-LD `@type` values seen: `Article`, `CollectionPage`, `ContactPoint`, `ImageObject`, `Organization`, `WebPage`, `WebSite`. `FAQPage`, `Service`, and `Offer` were absent. The first `<p>` was `Your company. Your customers.` (4 words). The path name is a content section, not a robots disallow.

## JSON-LD, answer-first lead, and lab paint

`www` to apex: `https://www.ein.llc/`, `https://www.samedaydesk.com/`, and `https://www.neomorphic.io/` each returned 301 to the apex `/` and then the same body SHA-256 as the apex homepage.

Wire bytes are gzip on the wire. Decoded bytes are the uncompressed body. Lab transfer size is the navigation entry from the paint sample and matched the decoded HTML size of the GET.

### ein.llc

Homepage `https://ein.llc/` HTTP 200, wire 35892, decoded 131567, SHA-256 `5d33eab7f0eff155cc88da7c6a6998791ddb256c2aaf807b79b50ef496190898`. Title `EIN.LLC : US company and EIN in days, no SSN needed`. Meta description begins `We form your LLC, get your EIN, and introduce you to a US business bank.` Canonical `https://ein.llc/`. No meta robots. JSON-LD parsed: 2 blocks, 0 errors. Counts: `FAQPage` 1, `Question` 7, `Answer` 7, `Service` 1, `Offer` 1, `Organization` 1, `WebPage` 1. Service name observed: `US LLC formation and EIN for non-US founders`. Offer price observed: `299` `USD`. This extraction does not prove the Offer is nested inside that Service. Question names observed:

- How fast is the EIN, really?
- No SSN. Does it actually work?
- What do I need to start?
- My address is hard to verify. Problem?
- Do I have to visit the US?
- What's the price? Any add-ons?
- This sounds faster than everyone else. Is it real?

First `<p>`: `Founder pricing` banner, 12 words, answer-first rule false. First `<p>` inside `main` or `article`: `EL-01` revision label, 5 words, false. Lab LCP: 188 ms, element `P`, text `We form your LLC, get your EIN, and introduce you to a US business bank. Built for founders abroad.` Transfer 33666, decoded body 131567. A rendering paint selects the service sentence. A first-paragraph scrape selects the pricing banner.

`https://ein.llc/pricing` HTTP 200, decoded 95193, SHA-256 `2bf6104496ee7f09eda2eceb5fe30114698bcb0c5dc2d0690fc31cd0608c9ab9`. Title `Pricing : 299 USD + state fee : EIN.LLC`. Offer price `299` `USD`. `FAQPage` 0. First `<p>` is the same 12-word pricing banner.

Three guide URLs from `llms.txt`, not from Search Console:

| URL | Decoded bytes | SHA-256 | First `<p>` | First `<p>` in main | FAQ / Service / Offer |
| --- | ---: | --- | --- | --- | --- |
| `https://ein.llc/guides/form-us-llc-non-resident` | 88954 | `fe428d5f967117a1da460b83c818d397cd30a8a58ade31783997e087d10cd057` | banner, 12 words, false | `Yes. You can form a US LLC...`, 47 words, true | absent. Types include `Article` |
| `https://ein.llc/guides/ein-without-ssn` | 92600 | `9140079b4a83d6341b815ad384ac73028efdb344889e1b5462d57d25ffdd07dd` | banner, 12 words, false | `Yes. A US company owned from abroad...`, 48 words, true | absent |
| `https://ein.llc/guides/itin-vs-ein` | 86477 | `073002f220a485d6eb94ab084053a3b4471154ebc1887afe5317cfd649ae109a` | banner, 12 words, false | `You need only the EIN...`, 60 words, true | absent. Types include `Article`, `BreadcrumbList` |

Lab LCP on the ITIN guide: 100 ms, `P`, text starts `You need only the EIN.` Decoded body 86477, transfer 22213. Lab LCP on the non-resident guide: 104 ms, `P`, text starts `Yes. You can form a US LLC from any country`. The article answer is what paints. The banner is what a first-`<p>` reader hits. `llms.txt` already quotes those same opening answers.

Visible `h2` text on those guides includes real questions (`Do I need an ITIN for my LLC?`, `How long does it take?`, `How long does it take to get an EIN?`) and a heading `Questions`. Those headings are not `FAQPage` / `Question` nodes in the fetched JSON-LD. The words under each heading were not copied into this packet.

`gtag(` occurred 4 times on each ein.llc HTML body in the 64-request set, including the 70720-byte 404 template. `hyros` occurred 0 times on every HTML body in that set.

### samedaydesk.com

Homepage HTTP 200, wire 18339, decoded 123958, SHA-256 `8d9cd68bd333ffa0b6208a758c5f2008a6d543d0357aeebe281b037601a1160e`. Title `SameDayDesk: make your business usable by AI`. Meta description: `When people ask ChatGPT or Claude to book, buy or look something up, your service answers and gets paid. Fixed prices from 149 USD, working the same day.` No meta robots. Canonical `https://samedaydesk.com/`. JSON-LD: `Service` 6, `Offer` 6, `Organization` 1, `FAQPage` 0. Service names observed: `Hand one job to AI`, `Put your app inside ChatGPT and Claude`, `Get paid by AI agents`, `A shop AI agents can buy from`, `One line for your customers' AI`, `Keep it working, monthly`. Offer prices observed: `149`, `349`, `499`, `999`, `249`, and `100`, all `USD`. This walk did not prove which price sits on which service. First `<p>`, including inside main: `Agent commerce` kicker, 5 words, answer-first false. Lab LCP: 420 ms, `P`, text `When people ask ChatGPT or Claude to book, buy or look something up, your service answers and gets paid. Fixed prices. Ready for your customers.` Transfer 15178, decoded 123958. The painted sentence does not repeat `from 149 USD`. The meta description does. A 100 USD offer is also in the JSON-LD. Those three statements are all on the page. This packet does not pick a winner.

`https://samedaydesk.com/tools/ai-readiness` HTTP 200, decoded 19091, SHA-256 `9979caa5d13ee229c725fd4a0082e91cfb68516c7f01cf7e5946336016f526df`. First `<p>` is 34 words and passes the answer-first rule. `FAQPage` 0, `Service` 0, `Offer` 0, `WebPage` 1, `Organization` 1. Lab LCP 296 ms, `P`, a different sentence that starts `Enter your website URL`. Transfer 5155, decoded 19091.

`https://samedaydesk.com/for-agents/useful-jobs` HTTP 200, decoded 34485, SHA-256 `a2ea5ba1b7f7de4ccd98a3c30a66cd73c04ec37c074458e397a4cd97cc0a5520`. First `<p>` text `Acquire`, 1 word. `FAQPage` 0.

`https://samedaydesk.com/guides/get-cited-by-ai-search.html` HTTP 200, decoded 8349, SHA-256 prefix `546674f92fc2f507`. Title `How to get cited by AI search (ChatGPT, Perplexity, Google AI): the 2026 checklist`. No meta robots and no `X-Robots-Tag`. `@type` values: `Article`, `Organization`. No `FAQPage`, `Service`, or `Offer`. First `<p>`: `SameDayDesk` guide kicker, 3 words. No `<p>` was found inside `main` or `article`. Lab LCP 288 ms, `P`, text `Give search services a reachable page, a clear answer and sources readers can check. Use this checklist to inspect the pages you want buyers to find.` Transfer 3411, decoded 8349. H2 text is eight checklist steps, including `2. Describe the page with accurate structured data` and `7. Write content engines can actually quote`. The section bodies were not copied. The page that tells a reader to add structured data does not ship `FAQPage`, `Service`, or `Offer` itself.

`hyros` was 0 on the SameDayDesk HTML in this set. `gtag(` was 0 on those HTML bodies.

### neomorphic.io

Homepage HTTP 200, wire 5837, decoded 24945, SHA-256 `7707721ec7017394fd8fac24202f087de5d3b989ea4f8195774bb7e809d86bc0`. `Cache-Control: private, no-store`. Title `Neomorphic: agent commerce laboratory`. Meta description: `Neomorphic keeps the accounts and the trade for agent commerce: the Merchant Desk, Sell Anywhere, and Seller Conformance reports.` H1 text nodes join as `Neomorphic`. JSON-LD: `Organization` 1, `WebPage` 1, `FAQPage` 0, `Service` 0, `Offer` 0. First `<p>` is a section label (`01On Custody`), 2 words. Lab LCP 168 ms, `P`, text `A custodial institution of good standing. We keep the corpus; what is built upon it endures.` Transfer 5727, decoded 24945. The painted sentence is not the service sentence. The service sentence is in the meta description. H2 text on the homepage is a set of short lines (`A thing held well is seldom seen.` and four more), not questions.

Pages whose first `<p>` passes the 25-word rule:

| URL | Decoded bytes | SHA-256 | Lead | JSON-LD focus | Lab LCP |
| --- | ---: | --- | --- | --- | --- |
| `https://neomorphic.io/desk/` | 18506 | `d4b7c892fe500768c812167b636b42017510f70e2b64e2318d0610fbbe635037` | 34 words, the workflow quote sentence | `Offer` 0, `Service` 0, `FAQPage` 0 | 92 ms, `H1`, `Hand us a workflow and we keep it working.` |
| `https://neomorphic.io/sell/` | 18032 | `7e1b225fb781217c91decb98877e804f030a3bd38816cd0080453ce4b605e812` | 25 words, includes `8% of sales and no monthly fee` | `Offer` 0, `Service` 0 | not sampled |
| `https://neomorphic.io/services/seller-conformance/` | 15848 | `d688b86a9f667530b988ce5a9894deb4434056b627c515d9caa08d2b861065f2` | 38 words, the buying-agent test sentence | `Service` 1, `Offer` 0 | not sampled |
| `https://neomorphic.io/services/seller-conformance/fixed-scope/` | 22829 | `b44c64220d26c160583b295926e74b5d05b82db8c87c086d1a4ef2a7b9a929eb` | 29 words | `Service` 1, `Offer` 1, price `490.00` `USD`, availability `https://schema.org/InStock` | 88 ms, `H1`, `One public route, examined the way a buying agent meets it.` |

The fixed-scope meta description says the exact 490 USD scope. The Offer price matches that visible number. Desk meta says `From 100 USD a month` and the desk JSON-LD in this fetch has no Offer. Sell states `8% of sales and no monthly fee` in the lead and has no Offer. An H2 on `/desk/` is `Answered in a line.` `FAQPage` on that page is 0. The lines under that heading were not copied.

`https://neomorphic.io/desk/subscribe/` HTTP 200, decoded 14023, SHA-256 `99f728391fe939e2c1af6b4e4396a6b18dc897247464f43396e562b1c1803b18`. Meta robots `noindex,nofollow`. `X-Robots-Tag: noindex, nofollow`. Lead: `100 USD a month for one workflow in one environment. Cancel future renewals through your receipt.` 16 words, so the answer-first rule is false, and the robots directives tell Google not to snippet it. Evidence `LIVE` plus `source_claim` from the fetched Google controls page: `nosnippet` and noindex-style preview controls are the page-level way to stay out of AI Overview input. This URL should not be expected to win an AI Overview citation while those directives stay.

`hyros` was 0 on the neomorphic HTML in this set. `gtag(` was 0 on those HTML bodies.

## Why a machine reader fails or wins

This is not a CTR cause. The seven paths are unknown. Nothing here measures a citation in Google, ChatGPT, Claude, or Perplexity.

Wins that were actually fetched:

- Robots on all three hosts allow `*` and `Google-Extended`. Crawler blocks in `robots.txt` are not the failure.
- All three `llms.txt` files are HTTP 200, `text/plain`, with an H1, and they are not HTML. ein.llc's guide lines already state the answer before the link.
- ein.llc homepage already has `FAQPage`, `Service`, and `Offer`, and the painted paragraph is the service sentence.
- The three fetched ein.llc guides paint and, inside `main`, write a direct answer. `llms.txt` repeats that answer.
- SameDayDesk homepage paints a direct service sentence and already has six `Service` and six `Offer` nodes.
- `https://samedaydesk.com/tools/ai-readiness` passes the first-paragraph rule.
- Neomorphic desk, sell, seller-conformance, and fixed-scope pages put a direct sentence in the first paragraph or in the H1 that paints. Fixed-scope Offer `490.00` matches the visible 490 USD scope.
- Unthrottled lab LCP on the nine sampled URLs was 88 ms to 420 ms. Decoded HTML in the sample stayed under 132000 bytes, and gzip wire size for the homepages was 35892, 18339, and 5837. Page weight is not the failure in this lab. Field LCP remains `insufficient-evidence`.

Failures and gaps that were actually fetched:

- The seven Search Console URLs cannot be scored. `insufficient-evidence`.
- A first-`<p>` reader on ein.llc, including the guides and the 404 template, gets the founder-pricing banner before the answer. The answer is later, inside `main`, and it is the lab LCP on the guides.
- SameDayDesk homepage and the get-cited guide put a short kicker in the first `<p>`. The quotable sentence is a later `P` that wins LCP.
- Neomorphic homepage paints a manifesto sentence. The Merchant Desk / Sell Anywhere / Seller Conformance sentence is in the meta description, not in that first paint.
- `/.well-known/ai-catalog.json` and the server-card URLs 404. ein.llc and neomorphic.io return HTML for those 404s. No `rel="ai-catalog"` header was observed. SEP-2127 domain discovery fails closed on these origins even though `llms.txt`, `mcp.json`, and agent cards succeed.
- Guide JSON-LD on the three ein.llc guides and on the SameDayDesk citation guide has no `FAQPage`, `Service`, or `Offer`, while the visible `h2` text already asks questions or gives a checklist.
- SameDayDesk meta says prices from 149 USD, the painted sentence says `Fixed prices.` without a number, and the JSON-LD includes a 100 USD offer. That is an on-page mismatch, not a new price.
- ein.llc Offer `299` does not carry the `plus the state fee` condition that the pricing title, the `llms.txt` blockquote, and the agent-card description already state. Wyoming total 399 USD is in those text sources. It was not seen as a second Offer.
- Neomorphic desk and sell state 100 USD a month and 8% of sales in visible copy and do not mark an Offer. Fixed-scope does.
- `https://neomorphic.io/desk/subscribe/` is `noindex, nofollow` on both the meta tag and `X-Robots-Tag`.
- Search Console generative-AI exclusion was not read. `insufficient-evidence`.
- No `hyros` string was present. There is no public Hyros id to copy. Adding one would be an invented tracker.

`FILE_ON_MAIN` `skills/schema-generate/SKILL.md` says the generator must never fabricate ratings, reviews, hours, addresses, or other business facts. `AggregateRating` count on every parsed page in this set was 0. No rating was invented here, and none should be added.

## What this does not claim

No click, impression, CTR, rank, or revenue number is in this packet. A fast lab LCP is not a field Core Web Vitals result. An `Allow` rule is not a citation. A `FAQPage` is not a click. The sample is not the seven zero-CTR URLs.
