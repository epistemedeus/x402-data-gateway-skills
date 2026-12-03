# WebMCP adoption survey, 2026-12-03

Contact: contact@neomorphic.io. Base commit: `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e`. Survey script completed at 2026-12-03T07:12:49Z.

This is a count of contiguous `document.modelContext` and `navigator.modelContext` strings in bytes this run fetched. It is the first late-2026 baseline for one catalog slice: the first 30 unique `websiteUrl` values on the official MCP registry page below. It is not a census of the agentic web.

## Method

The candidate list came from one GET, before any page was classified:

`https://registry.modelcontextprotocol.io/v0.1/servers?version=latest&limit=100`

HTTP 200, 74872 bytes, SHA-256 `f1aad41d913fd1393c135e6fbd01d33754503c0d30aa0698b054ba98cab37f0b`. The `servers` array held 87 unique https `websiteUrl` values. This survey walked that list in response order. A page was accepted when the checker final response was HTTP 200 HTML of at least 200 bytes, and a second GET of the final URL did not show a challenge title or a for-sale title in the first 8000 bytes. The first 30 candidates were accepted. Zero candidates were rejected. The declared fallback list was not used. The other 57 website URLs were not fetched.

The checker was `webmcp-lint` 0.1.0. Each accepted page was GET with `X-Pilot-QA: 1` and `User-Agent: webmcp-lint/0.1.0 (unpaid read-only; contact@neomorphic.io)`. The checker follows up to 5 HTTPS or loopback redirects. It then GETs up to 6 script URLs from the page, same origin first, and skips common analytics hosts. It does not execute JavaScript. A hit counts only when the contiguous string is in an executable script body. The same string inside markup, including a sample inside `pre`, is recorded as a markup mention and does not change the three buckets: `document.modelContext`, `navigator.modelContext`, or absent.

Script requests recorded: 90. Script responses at HTTP 200: 90. Pages that reached the 6 script cap: 11. Pages whose final URL differed from the requested URL: 3.

No payment, no POST, and no form submission was sent.

## What the scanner does when the string is present

These pages are not part of the 30.

Saved GET of the Chrome guide `https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools`: HTTP 200, 294275 bytes, SHA-256 `f4290bc6e9c766d23e80eb9033e794e7d3ec0de495783b18783e06f8dafcade2`. That body contains 13 contiguous `document.modelContext` strings and 1 contiguous `navigator.modelContext` string. The sentence says `navigator.modelContext` is deprecated in Chromium 150, and that `unregisterTool()`, `provideContext()`, and `clearContext()` are no longer supported.

A later run of the same checker on that URL, used only to confirm the scanner, returned HTTP 200, 294279 bytes, SHA-256 `1ebde8ad2ff1abf78babc4d47cd0cec3905ec00458893f809ef70a0f9c7d8bdf`. Executable hits were 0. Markup mentions were 13 for `document.modelContext` and 1 for `navigator.modelContext`. Classification: absent, because the strings are in the document markup, not in an executable script. The digest differs from the saved GET, so the page is not byte-stable. The mention counts matched.

Saved GET of `https://developer.chrome.com/docs/ai/webmcp/imperative-api`: HTTP 200, 202938 bytes, SHA-256 `0661e1c72e39d56ffa9d4a3e061d37cffef2e41bae17d2ad2c00fa797222dad3`. Contiguous counts in that body: `document.modelContext` 4, `navigator.modelContext` 0.

Saved GET of `https://webmachinelearning.github.io/webmcp/`: HTTP 200, 600190 bytes, SHA-256 `5552b0f40c4ea4e353639eda71516510661858a3bfc09429f39278f7d54b77c9`. The page contains Draft Community Group Report, 2 December 2026, and the sentence It is not a W3C Standard. Contiguous `document.modelContext`: 0. Contiguous `navigator.modelContext`: 0. The string `registerTool` occurs 31 times. The rendered HTML splits the interface name across tags, so a contiguous-string scan of the HTML is not a reading of the specification.

Saved GET of `https://raw.githubusercontent.com/webmachinelearning/webmcp/main/index.bs`: HTTP 200, 110959 bytes, SHA-256 `08d7a09ce2e4b04a9cb8243fdcaf21bcd50c7d8da0575e7394642de67661a1e3`. The metadata line is `Status: CG-DRAFT`. Exact `document.modelContext`: 17. Exact `navigator.modelContext`: 0. One additional source token is `contentDocument.modelContext`, which contains the letters of `document.modelContext` only when the case is folded. The call shape the checker uses is the one in this source file: `document.modelContext.registerTool` with the tool object and an options object that carries `signal`.

The Community Group report is not a W3C Recommendation. This survey does not call it one.

## Result

| Bucket | Pages |
| --- | ---: |
| document.modelContext | 0 |
| navigator.modelContext | 0 |
| absent | 30 |

Pages with both an executable `document.modelContext` call and a legacy `navigator.modelContext` call: 0.

Markup mentions on the 30, document and legacy: 0 and 0. Executable `registerTool` calls: 0.

The checker agentic marker matched 17 of the 30 fetched pages. Those 17 pages produced the warning `webmcp.missing_declaration`, which is the checker saying the declaration is missing. The other 13 pages did not contain the marker strings in the fetched bytes. They stay in the 30 because the selection rule was the registry `websiteUrl`, not the marker.

## The 30 pages

Full SHA-256 values, hop lists, and per-script digests are in `webmcp-survey.json` next to this file. The prefix below is the first 16 hex characters of that digest.

| # | Server | Final URL | Bytes | SHA-256 prefix | Scripts | Agentic marker | Class |
| ---: | --- | --- | ---: | --- | ---: | --- | --- |
| 1 | `ac.compare/air-conditioners` | https://compare.ac/ai-assistants | 85564 | `3b88cbd391d730bb` | 6 | no | absent |
| 2 | `ac.mizan/registry` | https://mizan.ac/capabilities | 59338 | `c33f1585fea3db31` | 0 | yes | absent |
| 3 | `ac.tandem/docs-mcp` | https://tandem.ac/docs-mcp | 81111 | `f8ba861356d96b4b` | 6 | yes | absent |
| 4 | `academy.apexai/apex-ai-academy` | https://apexai.academy/developers/ | 49071 | `64a51c77d7723691` | 5 | yes | absent |
| 5 | `academy.ase/periodic-system` | https://ase.academy/agentic-engineering/periodic-system/ | 156547 | `bd6a4060c1f2ea4e` | 1 | no | absent |
| 6 | `academy.jasonlau/classes` | https://jasonlau.academy/ai-assistants/ | 11582 | `9225b74192c32fe7` | 3 | yes | absent |
| 7 | `academy.mycontent/google-ads` | https://googleads-mcp.mycontent.academy/review | 12030 | `b65d2685296cc716` | 1 | no | absent |
| 8 | `academy.serviceengineer/se-ai` | https://serviceengineer.academy/ai/connect/ | 212317 | `b3586124dbe6b398` | 0 | no | absent |
| 9 | `ad.apogee/apogee` | https://www.apogee.ad/developers/mcp/ | 336429 | `bd65d9d697f06163` | 0 | no | absent |
| 10 | `ad.getle/leads` | https://getle.ad/mcp | 484256 | `a6f17afe4befe61a` | 6 | yes | absent |
| 11 | `ad.inside/inside-ads` | https://inside.ad/en | 330525 | `927b54bf318c7568` | 6 | yes | absent |
| 12 | `ad.pantheon/mcp` | https://pantheon.ad/en | 121497 | `054b496f10e7faa2` | 2 | yes | absent |
| 13 | `ad.tide/mcp` | https://tide.ad/docs/mcp | 251943 | `62cae63faf9736eb` | 6 | yes | absent |
| 14 | `ad.tributs/mcp` | https://tributs.ad/en/ai | 39718 | `2f8e0c6c28922fc8` | 0 | no | absent |
| 15 | `ae.alexeysound/alexey-sound` | https://alexeysound.ae | 170349 | `f5cf36371c7b1c03` | 1 | no | absent |
| 16 | `ae.beachclubs/mcp` | https://www.beachclubs.ae/mcp-server | 39188 | `8525bb533e7be97e` | 3 | yes | absent |
| 17 | `ae.begad/account` | https://begad.ae/agents/authentication | 11167 | `c00312a22d3eccbb` | 0 | yes | absent |
| 18 | `ae.begad/shop` | https://begad.ae/agents | 11538 | `5c1f1dfccbb6fafc` | 0 | yes | absent |
| 19 | `ae.brainy.tax/uae-tax-rules` | https://tax.brainy.ae | 38821 | `b4ce2bd61f25b6b4` | 2 | no | absent |
| 20 | `ae.brainy.tipline/gta6` | https://tipline.brainy.ae/developers/ | 44452 | `b6739fd48397d1d0` | 0 | yes | absent |
| 21 | `ae.brainy/grocery-prices` | https://prices.brainy.ae/developers.html | 58803 | `232638a54f36de80` | 2 | yes | absent |
| 22 | `ae.datadubai/dubai-real-estate` | https://datadubai.ae/mcp/ | 15644 | `a560ba7dd2f2642a` | 2 | yes | absent |
| 23 | `ae.discond/discond` | https://www.discond.ae/en-us/developers | 106349 | `4f0427327d3a0efd` | 6 | no | absent |
| 24 | `ae.easyvoice/tts` | https://easyvoice.ae/tts-mcp-server | 159423 | `6c7ba4bc9ef65cda` | 6 | yes | absent |
| 25 | `ae.framerfy/store-builder` | https://docs.framerfy.ae/ai-builder/overview | 111247 | `4fb7dbe44cc4a6c1` | 0 | yes | absent |
| 26 | `ae.genosys/genosys` | https://genosys.ae/ai | 279942 | `f22ad10fb00e3d7b` | 6 | no | absent |
| 27 | `ae.grovisor/grotax` | https://grovisor.ae/tools | 34754 | `ca2f180975d5b885` | 6 | no | absent |
| 28 | `ae.mrk/dubai-property` | https://mrk.ae | 135759 | `3cd97eb0930ec029` | 6 | no | absent |
| 29 | `ae.plantguide/dubai-gardening` | https://plantguide.ae/agents | 292556 | `c701068444347a17` | 6 | yes | absent |
| 30 | `ae.projectory/mcp` | https://projectory.ae/mcp/ | 84173 | `543a611129f2b1b8` | 2 | no | absent |

Redirects, requested URL then final URL:

- https://inside.ad then https://inside.ad/en
- https://pantheon.ad then https://pantheon.ad/en
- https://docs.framerfy.ae/ai-builder then https://docs.framerfy.ae/ai-builder/overview

## What this count does not say

It does not say that a site never calls the API after the browser runs a bundle this fetch did not download. Eleven pages stopped at the 6 script cap. It does not say the other 57 registry websites on that page are the same. It does not say a documentation page that shows the call inside markup has adopted it. The Chrome guide check above is that case: the strings are present, and the adoption class is still absent.

A separate registry search, `search=webmcp&version=latest&limit=20`, returned HTTP 200, 9595 bytes, SHA-256 `d081cf01968bb52e1810aed19024c18d763daf336049226ac9b662ee83ac4ce3`, and 11 servers. Those servers were not substituted into the 30. The selection rule was fixed before the classifications were known.

