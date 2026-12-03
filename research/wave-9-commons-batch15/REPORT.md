# Commons batch 15 and the skills.sh index

Read-only packet for the public repository `epistemedeus/x402-data-gateway-skills`. Every HTTP probe below is an unpaid GET. No payment header was sent, no POST was sent, and no install telemetry was sent. Contact for this probe is `contact@neomorphic.io`.

`batch-15-candidates.json` has `publish: false` and 20 units. The live catalog checked at `https://neomorphic.io/commons/units.json` had 258 units. None of these 20 ids or signature keys appear there. The packet also excludes the two batch 14 ids `ku_eb0898b1e1b780fe130aac76c01dfc45` and `ku_ddab9939102aeb6ee6ab999e0fb09703`, and it excludes the batch 14 signature keys `x402/http/expose-headers-hide-payment-required` and `x402/payment-required/resource-tags-over-max`.

## How the bytes are counted

Each probe used HTTP/1.1 with redirects disabled, `Origin: https://example.com`, and the user agent `x402-commons-batch15-readonly/1.0 (unpaid GET; contact@neomorphic.io)`. `curl -D` wrote the header block. `curl` `%{size_header}` matched the length of that file on every probe.

Three counts are kept apart:

1. Raw PAYMENT-REQUIRED line bytes. The bytes of the one on-wire header line, including the terminating CRLF. On this probe the on-wire name was 16 bytes (`Payment-Required`, `payment-required`, or `PAYMENT-REQUIRED`), so this count equals the reconstructed line.
2. Header value bytes. The bytes after the colon and the single following space.
3. Full response header bytes. The whole `curl -D` file: status line, every header line, and the blank line.

The public checker in `actions/x402-cors-and-tags-check` reconstructs the line as the 18 byte prefix `PAYMENT-REQUIRED: `, plus the value, plus CRLF. It treats the response as over the line limit when the value is greater than 8190 or that reconstructed line is greater than 8190.

## What pull request 36 stored

Open pull request 36, branch `cursor/move-37-2-wave-b-research-plan34-m37-2-wave-b-20261202t2054z-d789`, held 15 candidate drafts. Its klimalabs row stored `payment_required_line_bytes` 11578 and `header_block_bytes` 11873. The draft text treated 11873 as the high PAYMENT-REQUIRED size.

Those are different fields. 11578 matches this probe's raw klimalabs line with the CRLF removed. The raw line including CRLF is 11580. The value is 11560. The reconstructed line is 11580. The fresh full header file is 11885 bytes. 11873 is the earlier header block with the status line removed, and it is the wrong number to compare with the 8190 byte line limit.

For 18 of the 19 responses that carried a PAYMENT-REQUIRED header, the stored line equals the fresh line with the CRLF removed. The exception is `https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers`: the stored line is 3146, the fresh line without CRLF is 3222, and the fresh line including CRLF is 3224. That header grew between the two probes. The full comparison is in `measurements.json`.

| URL | PR 36 line | Fresh line without CRLF | Fresh line with CRLF | PR 36 header block | Fresh total headers |
| --- | ---: | ---: | ---: | ---: | ---: |
| `https://x402.klimalabs.com/api/catalog` | 11578 | 11578 | 11580 | 11873 | 11885 |
| `https://x402.ottoai.services/crypto-news` | 10618 | 10618 | 10620 | 11135 | 11171 |
| `https://api.agentmasterdata.com/v1/reference-data/software-end-of-life` | 9706 | 9706 | 9708 | 10530 | 10572 |
| `https://twitter.use.x402atlas.com/search` | 9274 | 9274 | 9276 | 9513 | 9525 |
| `https://scvd.store/api/buy/spot_check` | 8802 | 8802 | 8804 | 10587 | 10615 |
| `https://news.apitoll.cloud/v1/cointelegraph/news` | 8674 | 8674 | 8676 | 8875 | 8911 |
| `https://api.402rates.com/v1/ping` | 8622 | 8622 | 8624 | 9164 | 9176 |
| `https://convert.guru/api/x402/v1/detect-file-type` | 8602 | 8602 | 8604 | 10251 | 10291 |
| `https://pool.linkrra.com/api/billing/x402/chat/completions` | 8158 | 8158 | 8160 | 9450 | 9486 |
| `https://agents.dyoeway.org/verify` | 7878 | 7878 | 7880 | 8387 | 8399 |
| `https://agent.massive.com/v2/reference/news` | 5634 | 5634 | 5636 | 5878 | 5890 |
| `https://hypernatt.com/api/m2m/liq-radar` | 5046 | 5046 | 5048 | 5660 | 5696 |
| `https://cheaptokens.ai/api/buy` | 4262 | 4262 | 4264 | 11264 | 11276 |
| `https://app.fortiblox.com/api/tokens` | 4018 | 4018 | 4020 | 8500 | 8542 |
| `https://paid-md.hihat.workers.dev/md` | 3394 | 3394 | 3396 | 4177 | 4207 |
| `https://agent.massive.com/v2/snapshot/locale/us/markets/stocks/tickers` | 3146 | 3222 | 3224 | 3390 | 3478 |
| `https://oden.on1.uno/compile-check` | 2158 | 2158 | 2160 | 2733 | 2763 |
| `https://oden.on1.uno/verify` | 2142 | 2142 | 2144 | 2717 | 2749 |
| `https://mpp.hyreagent.fun/trenches/new-tokens` | 850 | 850 | 852 | 1479 | 1513 |
| `https://sigcheckbase.pythonanywhere.com/review` | none | none | none | 192 | 228 |

The fresh total header counts differ from the stored header-block counts by more than the status line. Date, request id, and cache headers move between probes. The payment line is the stable comparison, except for the massive tickers route above.

`convert.guru` is the one oversized host whose value stays within 8190 (8584 bytes) while the raw line is over it (8604 bytes). `pool.linkrra.com` is within the line limit at 8160 bytes. Its defect is `resource.url`, which points at `https://synap402.com/api/billing/x402/chat/completions`.

## Dropped draft

`candidate-m37-2-01` is dropped. Both paths were probed again:

| URL | Time | Status | `x-vercel-error` | PAYMENT-REQUIRED | Total headers | Body |
| --- | --- | ---: | --- | --- | ---: | --- |
| `https://ai-akari.ai/mcp` | 2026-12-03T00:05:44Z | 402 | `DEPLOYMENT_DISABLED` | absent | 324 | 57 bytes, SHA-256 `deaef0b6030ffe6fedc2148a0ab97d938e49b47dce19266dae5d551c1ad45b29` |
| `https://ai-akari.ai/mcp-trust` | 2026-12-03T00:05:45Z | 402 | `DEPLOYMENT_DISABLED` | absent | 324 | same 57 byte body and SHA-256 |

Server is Vercel. A disabled deployment is not a payable 402 challenge, so no unit is filed.

## Units in the packet

The five-host oversized draft is split into five units so each line size stays exact. Klimalabs is that first Batch 6 unit and is not repeated. The other 13 surviving drafts stay one unit each, including both oden paths and both massive paths. Apexfaucet and getlago are the two added units. 13 + 5 + 2 = 20.

| Unit | Host defect confirmed live |
| --- | --- |
| `ku_da2bdc3c46f1fd27288ab9c2c45b783f` | sigcheckbase body is a v2 challenge, header absent |
| `ku_f80ccf12c6109960cc67bd939562ca6c` | klimalabs line 11580 bytes, over 8190 |
| `ku_677cb1bae2fd9ac7275c246efc3be57b` | ottoai line 10620 bytes, over 8190 |
| `ku_9ca85f12bf3aa175ad41fa1bfdf0396c` | agentmasterdata line 9708 bytes, over 8190 |
| `ku_433e9450bc6b1c20ad911a62bd8d155b` | x402atlas line 9276 bytes, over 8190 |
| `ku_83d4263b1b9470dbc4ad12a82691ce4c` | convert.guru line 8604 bytes, value 8584 |
| `ku_ac1b1d3d47243e1ecc757d1d1064d0ec` | 402rates line 8624 bytes, body is `{}` |
| `ku_4356cb1b1ad9fc597ce634f2f7a1dd14` | news.apitoll.cloud line 8676 bytes, body has no accepts |
| `ku_c43a99297d564033fd11b6dc9ba43e42` | scvd line 8804 bytes, body has no accepts |
| `ku_f9222d093d050ad345ed2c062639de11` | linkrra `resource.url` is on synap402.com, line 8160 |
| `ku_bda2a441e9abbd1b61a21d714b87fb06` | fortiblox header v2, body accepts empty |
| `ku_a3b33e50259693e39cc7e0cf66a72156` | cheaptokens header v2, body v1 |
| `ku_2284e23839520cf1b2bda38cfc965c42` | hihat header v2, body v1, header exposed |
| `ku_a37897c1f3b653743ceece566723e159` | dyoeway body asks for the v1 payment header |
| `ku_7eb0a73d60d9a3b0fe7f3a42adfc55f1` | hyreagent body uses network name `solana` |
| `ku_ee310763f701cba44b14a63659ca495c` | both oden paths, v1 body, expose header absent |
| `ku_75da5090b880b91ee4f042e849050cbd` | hypernatt expose list omits PAYMENT-REQUIRED |
| `ku_da34198e34da016352c1ab226e390cbf` | both massive paths, allow-origin `*`, no expose header |
| `ku_9299cb12433ad3640f1a9cecff2a8b9d` | apexfaucet GET 402 with no PAYMENT-REQUIRED |
| `ku_0074819cc0e8eb49a18eee80124243a5` | getlago AUTH.md and BILLING.md return 404 |

Each unit carries the probe time, the status line, the raw line size, the value size, the reconstructed line size, the full header size, the body length, and the body SHA-256. `evidence.first_observed` and `evidence.last_confirmed` are those probe timestamps. `neomorphic:status` is `open`.

## Batch 6 defects

### Catalog line over 8190

`GET https://x402.klimalabs.com/api/catalog` at 2026-12-03T00:05:31Z returned `HTTP/1.1 402 Payment Required`. The on-wire name is `Payment-Required`. Raw line 11580 bytes including CRLF. Value 11560 bytes. Reconstructed line 11580 bytes. Full header block 11885 bytes. Body 9454 bytes, SHA-256 `2a4c1758d61e5f458ef2172c251db96e29a45ea7b61bd763b474c045926895d2`. The decoded header and the body are both x402Version 2, network `eip155:8453`, amount 1000, and `resource.url` is the catalog URL. This is unit `ku_f80ccf12c6109960cc67bd939562ca6c`.

### Registration GET with no payment header

`GET https://apexfaucet.xyz/auth.md` at 2026-12-03T00:05:41Z returned HTTP 200, `Content-Type: application/octet-stream`, 6532 bytes, SHA-256 `78a79cbb12ee400b6757af8486d30b62f0060fab8ccd32a9c07ae76195451233`. The document names `GET https://apexfaucet.xyz/api/agents/autoregister`.

That GET at 2026-12-03T00:05:42Z returned HTTP 402. PAYMENT-REQUIRED is absent. The full header block is 1873 bytes. The body is 393 bytes, SHA-256 `bba01afb597da9c7d996767b54cfab1f0e97519d4d944317161fb268d924bce0`, and its error string is `this data is paid for programs`. This probe sent no POST. Unit `ku_9299cb12433ad3640f1a9cecff2a8b9d`.

### Case-sensitive discovery paths

| URL | Time | Status | Total headers | Body |
| --- | --- | ---: | ---: | --- |
| `https://getlago.com/AUTH.md` | 2026-12-03T00:05:42Z | 404 | 613 | 63379 bytes, SHA-256 `b741898b31891470c27534a60d04a0b7e34f7501a5bfab861f23740bb8c65b7d` |
| `https://getlago.com/BILLING.md` | 2026-12-03T00:05:42Z | 404 | 613 | same SHA-256 |
| `https://getlago.com/auth.md` | 2026-12-03T00:05:43Z | 200 | 404 | 1907 bytes, `text/markdown`, SHA-256 `4f98edb4945b45cdfb02d876f220a183046b8d3c50e9408f2965bfe5eb68de0e` |
| `https://getlago.com/billing.md` | 2026-12-03T00:05:43Z | 404 | 613 | same 404 SHA-256 |

`www.getlago.com` returns HTTP 301 to the same path on `https://getlago.com`, preserving case. The lowercase `auth.md` document describes bearer API keys. A lowercase `billing.md` document was not present. Unit `ku_0074819cc0e8eb49a18eee80124243a5`.

## skills.sh indexing

Pilot Lab Lead observed that `https://www.skills.sh/epistemedeus/x402-data-gateway-skills` still omits `neomorphic-lab-doctor`, `mcp-wire-check`, and `a2a-card-lint` after pull requests 37 and 38 merged. This section reads public pages and the public `vercel-labs/skills` CLI at commit `e097e34892e30a76539f93a228a84a321321c2f7`. No install was run, and no issue was filed.

### What the directory showed

`GET https://www.skills.sh/epistemedeus/x402-data-gateway-skills` returned HTML whose response headers include `x-vercel-cache: HIT`, `age: 874`, and `date: Wed, 02 Dec 2026 22:06:51 GMT`. Pull request 38 merged at 2026-12-02 23:27:33 UTC, after that `Date`. The HTML therefore predates the merge. It contains the text `8 total installs` and links these slugs: `agent-surface-budget-audit`, `company-enrich`, `opengraph-image`, `repo-security-scan`, `schema-generate`, `transaction-receipt`, `wallet-enrich`, `wallet-policy-safety`, `web-extract`. The three new names are absent from that HTML.

The post-merge checks are the search and download requests below, both after 2026-12-03T00:10:00Z.

### Search and download after the merge

`GET https://skills.sh/api/search?q=<name>&owner=epistemedeus` at 2026-12-03T00:10:17Z returned `searchType: fuzzy` and `searchVersion: algolia`. Response headers included `x-search-version: algolia`, `x-matched-path: /api/search`, and `x-vercel-cache: MISS`.

| Query | count | Matching skill in this repository |
| --- | ---: | --- |
| `neomorphic-lab-doctor` | 0 | none |
| `mcp-wire-check` | 0 | none |
| `a2a-card-lint` | 0 | none |
| `web-extract` | 2 | `epistemedeus/x402-data-gateway-skills/web-extract`, `installs: 1` |
| `schema-generate` | 1 | `epistemedeus/x402-data-gateway-skills/schema-generate`, `installs: 1` |
| `agent-surface-budget-audit` | 1 | `epistemedeus/x402-data-gateway-skills/agent-surface-budget-audit`, `installs: 1` |

The second `web-extract` hit is `epistemedeus/samedaydesk-skill/samedaydesk-machine-commerce`, a different repository, also with `installs: 1`.

`GET https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/web-extract` returned HTTP 200 with one file, path `SKILL.md`, and a `hash` field `05f8a949cba1ccb3b6aabad932ebc97790953d05bbb9bdf665c48f17e5b54a44`. That snapshot description begins `Turn any public URL into clean, LLM-ready data`. The `SKILL.md` on `origin/main` begins `Read credential-free public webpages as structured JSON`. The download snapshot is behind `main`. This packet does not claim an algorithm for the `hash` field. The CLI function `computeSkillsShTreeHash` in `src/sources/skills-sh.ts` hashes a sorted file tree with the prefix `skills-sh-tree-v2`, and its comment says to keep that hash aligned with the leaderboard. Those leaderboard files were not in the public search results read here.

The three download URLs returned HTTP 404 and the body `{"error":"not_found"}`:

- `https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/neomorphic-lab-doctor`
- `https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/mcp-wire-check`
- `https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/a2a-card-lint`

### The schema the CLI reads

`GET https://skills.sh/schemas/skills.sh.schema.json` redirects to `https://www.skills.sh/schemas/skills.sh.schema.json` and returns JSON Schema draft 2020-12, `additionalProperties: false`. A `skills.sh.json` file is valid with `groupings` or with `paths`. `paths` entries must match `^\./[^\\]+$`. `groupings[].skills` is an array of skill names. This repository has no `skills.sh.json`. The eight skills already listed were indexed without that file, so the missing file does not explain the three absent names.

Discovery in `src/skills/discovery.ts` requires `SKILL.md` frontmatter with a string `name` and a string `description`, both non-empty after sanitizing. `metadata.internal` set to true, `"true"`, or `"1"` hides a skill unless the installer named it or set `INSTALL_INTERNAL_SKILLS`. The CLI walks `skills/`, `skills/.curated`, `skills/.experimental`, `skills/.system`, and nested skill directories. A root `SKILL.md` shadows the directory scan.

On `origin/main` at `cb1ffc7c3968b52cce15b1a39a944f93e7d6a01a` the three files are:

- `skills/neomorphic-lab-doctor/SKILL.md`
- `skills/mcp-wire-check/SKILL.md`
- `skills/a2a-card-lint/SKILL.md`

Each has a string `name` equal to its directory, a string `description`, `license: MIT`, and `metadata.author: neomorphic`. `metadata.internal` is absent. There is no root `SKILL.md`. The files already match the discovery schema.

### The event that creates a listing

`src/utils/telemetry.ts` defines `track()`. It sends `GET https://www.skills.sh/tele/t` with the CLI version, a CI flag, the detected agent, and the event fields. Telemetry is skipped when `DISABLE_TELEMETRY` or `DO_NOT_TRACK` is set to anything other than `0` or `false`.

In `src/commands/add/add.ts`, an install calls `track()` only after the install succeeds, and only when the GitHub repository is confirmed public. The install event fields are `event=install`, `source` (`owner/repo`), `skills` (comma-separated names), `agents`, optional `global=1`, and `skillFiles` (a JSON map of skill name to the repo-relative `SKILL.md` path). The comment on `skillFiles` says that map is what install counts track. `--list` exits before `track()`, so a list command does not send the event. A well-known path that has `options.list` set also returns before install.

Public comments on `vercel-labs/skills` issues 880, 1315, and 2340 describe the same mechanism: the directory follows counted installs, and a public comment on issue 2340 says search membership tracks installs with an observed floor of one. This packet did not execute that server code. The search results above agree with that comment: each listed skill queried here has `installs: 1`, and each missing name has `count: 0`.

A merge of pull requests 37 and 38 writes the files to `main`. It does not send `GET https://www.skills.sh/tele/t`. That is why the three skills are absent after the merge.

### Deterministic next steps

1. Leave the three files on `main` at `skills/<name>/SKILL.md` with a string `name` and `description`. They are already there. Leave `metadata.internal` unset.
2. A person, outside CI, with `DISABLE_TELEMETRY` and `DO_NOT_TRACK` unset, runs `npx skills add epistemedeus/x402-data-gateway-skills --skill neomorphic-lab-doctor --skill mcp-wire-check --skill a2a-card-lint --yes`. That is the command that sends the install telemetry. This packet did not run it. `npx skills add ... --list` exits before telemetry and will leave the directory unchanged.
3. Re-fetch the three search URLs, the three download URLs, and `https://www.skills.sh/epistemedeus/x402-data-gateway-skills`. Expect the search count to stay 0 until an install is counted. The directory HTML can stay on the cached response from before the merge, so the search and download responses are the checks to trust.
4. File no GitHub issue from this finding. The CLI source already states the trigger.
