# SameDayDesk GPT action corpus benchmark

Role: SameDayDesk-GPT-Action-Corpus-Benchmark. Contact on every probe: `contact@neomorphic.io`. Generated at `2026-12-10T10:53:40Z` on this Cursor Cloud VM. Audiences: GPT-to-MCP Builder, and Cash & 5472 Engineer.

The machine record is `benchmark.json` in this directory. Viewport captures are in `captures/`. This run read the 100 OpenAPI documents already committed on `research/dec10-custom-gpt-openapi-corpus` at `f770d9aef8cbade3d77f77f806392801dfde84e3` (2026-12-10 10:12:16 +0000). It did not invent schemas. SHA-256 of all 100 files matches `cards.json` on that commit. `git cat-file` shows `research/dec10-custom-gpt-openapi-corpus/schemas/s001.yaml` is absent from `main`. `gh pr list` for that head, state `all`, returned an empty list, and a GitHub pull-request search returned `total_count` 0. PR-FILE does not apply.

## Evidence classes

- LIVE: this run parsed the committed bytes, or Chromium loaded the page.
- FILE_ON_MAIN: a path already on `main` at `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`.
- source_claim: a sentence in the corpus `REPORT.md` or `cards.json` that this run did not re-fetch.
- DEMAND: the instruction for this run. `X-Pilot-QA: 1` is a synthetic probe inside that demand. It is not a revenue event.
- insufficient-evidence: a behavior this corpus cannot show.

ADMIT-ONLY was not needed. This run did not rely on a maintainer comment.

## Parsers

| Piece | Version | Evidence |
| --- | --- | --- |
| PyYAML | 6.0.1 | LIVE |
| openapi-spec-validator | 0.9.0 | LIVE |
| jsonschema | 4.26.0 | LIVE |
| @apidevtools/swagger-parser | 13.1.0 | LIVE |
| js-yaml | 5.6.0 | LIVE |
| Zod | 4.6.7 | LIVE |
| Playwright | 1.65.2 | LIVE |
| Chrome | 157.0.8103.50 | LIVE |
| Node | v22.23.5 | LIVE |

Swagger Parser ran with external resolution off, file and HTTP resolvers off, and `dereference.circular` set to false. The process patched socket connect and DNS lookup. Connect attempts: 0 (LIVE). The Python validators likewise were not pointed at network handlers, and the URL classifier did not fetch server or OAuth URLs.

The installed `package.json` description says "Swagger 2.0 and OpenAPI 3.0 parser and validator for Node and browsers" (LIVE, local package metadata). The installed `lib/index.js` lists `3.0.0` through `3.0.4` and `3.1.0`, `3.1.1`, `3.1.2` (LIVE).

## Load split

Ninety-nine files loaded through the parser selected by extension: JSON for `.json`, PyYAML `safe_load` for `.yaml`. One file did not.

`s015.json` (LIVE). Python `json.loads` and Node `JSON.parse` both fail. The server field is the bare token `__ACTION_REGRESSION_SERVER_URL__`. PyYAML `safe_load` returns OpenAPI `3.1.0` and that same token as the server URL. On that YAML object, OpenAPI 2.0 validation fails (`swagger` is required), OpenAPI 3.0 validation fails the `3.1.0` version pattern, and OpenAPI 3.1 validation passes.

`s058.yaml` (LIVE). PyYAML `safe_load` accepts it. OpenAPI 3.1 validation passes. js-yaml 5.6.0 raises `YAMLException: deficient indentation` at the description near line 714, so Swagger Parser never received a document for `s058`.

Extension-parser version counts, excluding `s015`: OpenAPI `3.0.0` 11, `3.0.1` 5, `3.0.2` 3, `3.0.3` 4, `3.0.4` 2, `3.1.0` 73, `3.1.1` 1. Adding the YAML recovery of `s015` (`3.1.0`) brings the 3.1.0 count to 74 and the 3.1 total to 75, which matches the corpus card (source_claim cross-checked by this load).

Files with a top-level `swagger` key: 0 (LIVE).

## OpenAPI 3.0 and 3.1

Extension-parser path, 99 documents (LIVE):

| Validator | OAS 3.0 (25) | OAS 3.1 (74) |
| --- | --- | --- |
| OpenAPI 2.0 | 0 pass, 25 fail | 0 pass, 74 fail |
| OpenAPI 3.0 | 12 pass, 13 fail | 0 pass, 74 fail |
| OpenAPI 3.1 | 0 pass, 25 fail | 64 pass, 10 fail |

Every OpenAPI 2.0 failure on this path is `'swagger' is a required property`. Every OpenAPI 3.0 failure on a 3.1 document is the version pattern `'3.1.0' does not match '^3\\.0\\.\\d(-.+)?$'`, and the 3.1.1 file fails the same way. Every OpenAPI 3.1 failure on a 3.0 document is the version pattern for `^3\\.1\\.\\d+(-.+)?$`.

Swagger Parser, by the version PyYAML or JSON recorded (LIVE):

| Result | OAS 3.0 | OAS 3.1 |
| --- | --- | --- |
| pass | 12 | 70 |
| schema fail | 13 | 3 (`s005`, `s051`, `s096`) |
| load fail before validate | 0 | 1 (`s058`) |

`s015` is the remaining 3.1 document. It failed JSON parse, so Swagger Parser did not validate it in the batch. That cell is insufficient-evidence for Swagger Parser.

The 13 OpenAPI 3.0 documents that fail both the 3.0 validator and Swagger Parser:

| Id | Version | First 3.0 validator message |
| --- | --- | --- |
| s003 | 3.0.0 | `responses` is a required property |
| s004 | 3.0.4 | OAuth2 scheme object rejected |
| s021 | 3.0.0 | request body content schema rejected |
| s027 | 3.0.0 | same request body shape as s021 |
| s035 | 3.0.0 | parameter `in: body` rejected |
| s050 | 3.0.0 | parameter `in: body` and `type: json` rejected |
| s054 | 3.0.1 | response schema with `anyOf` string and null rejected |
| s056 | 3.0.2 | `servers` does not match `'^x-'` |
| s062 | 3.0.3 | `summary` does not match `'^x-'` |
| s069 | 3.0.0 | `post` does not match `'^x-'` |
| s076 | 3.0.0 | `None is not valid under any of the given schemas` |
| s078 | 3.0.0 | operation key `post2` rejected |
| s089 | 3.0.4 | OAuth2 scheme object rejected |

OpenAPI 3.1 documents that fail the 3.1 validator for a reason other than the version string (LIVE):

| Id | Message |
| --- | --- |
| s005 | Unevaluated properties are not allowed (`or a named cursor page when limit is supplied`) |
| s010 | Path parameter `chainId` on `GET /transactions/{chainId}/{txHash}` was not resolved |
| s014, s053, s061, s071 | `[[]]` is not valid under any of the given schemas |
| s016 | type `int` rejected |
| s067 | type `bool` rejected |
| s073 | Path parameter `emailId` on `GET /emails/{emailId}` was not resolved |
| s096 | Unevaluated properties on `GET /social/uploads/imports/{batchId}` response 200 |

`s073` is a rule-test document in the corpus (source_claim from the corpus report). This run still validated the bytes.

## $ref cycles

Corpus cycle count from a pointer walk that tracks the `$ref` stack and the in-progress object: 0 files, 0 external `$ref` values, 0 dangling `#/` targets (LIVE). Swagger Parser's circular flag was false on all 98 documents it dereferenced. It did not throw `The API contains circular references`.

A harness fixture, not a corpus file, with component schemas A and B referencing each other, produced cycle pointer `#/components/schemas/A`. An acyclic fixture produced 0 cycles. An external `https://example.com/schema.json` ref was counted and not fetched (LIVE). Parser behavior on a cyclic corpus document is insufficient-evidence, because the committed set contains none.

## anyOf

Twelve committed files contain `anyOf` (LIVE). A tree walk that does not re-enter a schema through `$ref` matches `cards.json` on every file: counts, `$ref` arms, and null arms. The null arm here is `type: null`, a type array containing `null`, or `const: null`.

A second walk that also follows `$ref` counts the same `anyOf` again when a path points at a component that was already walked in place (LIVE):

| Id | Tree count | Count after `$ref` re-entry |
| --- | --- | --- |
| s001 | 12 | 20 |
| s014 | 249 | 489 |
| s022 | 1 | 2 |
| s026 | 2 | 4 |
| s035 | 1 | 2 |
| s043 | 1 | 2 |
| s053 | 293 | 584 |
| s056 | 1 | 2 |
| s061 | 249 | 489 |
| s071 | 235 | 451 |
| s087 | 3 | 6 |

`s054` stays at 4 in both walks. Its OpenAPI 3.0.1 validator failure is the `anyOf` of string and null shown in the message above.

Nine files place sibling keys on a `$ref` object. The keys observed are `description` (70), `default` (28), and `nullable` (8). Those are occurrence counts from the re-entering walk, so they are higher than a one-pass tree count. The file count, 9, matches the corpus card (LIVE, cross-checked against source_claim).

## OAuth2

Fifteen security schemes have `type: oauth2`. Every flow name is `authorizationCode`. Counts for `clientCredentials`, `implicit`, and `password` in this committed set: 0 (LIVE). Support for those three flows on some larger public population is insufficient-evidence. The corpus report says the same about the eligible pool (source_claim).

`s004` and `s089` put a `name` key inside the scheme object, beside `type` and `flows`. OpenAPI 3.0 validation fails on the original bytes. A local copy of `s004` with that `name` key removed passes OpenAPI 3.0 validation. The same edit on `s089` still fails, first message `None for not nullable`, with an empty path (LIVE, harness copies, not corpus files).

OAuth URL classes that a converter must not fetch (LIVE, classified, not requested):

| Id | URLs |
| --- | --- |
| s014, s061, s071 | `http://localhost:8000/login`, `/token`, and server `http://localhost:8000` |
| s053 | `https://4e4fc3b78291.ngrok.app/login`, `/token`, and the same host as the server |

No classified OAuth or server URL had userinfo, a query string, or a fragment. No `169.254.169.254`, loopback IP, private IP, `file:`, or `gopher:` URL appeared.

## Zod 4.6.7

`fromJSONSchema` ran on component schemas after a successful Node load (LIVE). `s015` and `s058` are outside this total.

- Object schemas attempted: 1131
- Accepted: 626
- Rejected with `Reference not found`: 504
- Rejected with `Unsupported type: int`: 1
- Non-object component schema: 1

Accepted schemas, re-emitted with `toJSONSchema` and the default target, lost keywords on the way back out: `anyOf` on 59 schemas, `nullable` on 10. `const`, `$ref`, `propertyNames`, and `exclusiveMinimum` were not lost on those accepted schemas. The 504 reference failures are the `$ref` result. Zod's probe on `{"$ref":"#/$defs/A"}` throws `Reference not found: #/$defs/A` (LIVE, harness fragment, not a corpus file).

Harness encodings from this installed Zod, again not corpus files (LIVE):

| Input | Default target | `target: "openapi-3.0"` |
| --- | --- | --- |
| `z.string().nullable()` | `type: ["string","null"]` | `type: string`, `nullable: true` |
| `z.number().gt(0)` | `exclusiveMinimum: 0` (number) | `minimum: 0`, `exclusiveMinimum: true` |
| `z.union([z.string(), z.null()])` | `type: ["string","null"]` | `anyOf` of `{type: string}` and `{type: string, nullable: true, enum: [null]}` |
| `z.null()` | `type: null` | `type: string`, `nullable: true`, `enum: [null]` |
| `z.record(z.string(), z.string())` | `propertyNames` plus `additionalProperties` | `additionalProperties` only |

`fromJSONSchema` on `{type: string, nullable: true}` returns a `ZodString` whose default `toJSONSchema` output is `{type: string}` with `nullable` gone. `{anyOf: [string, null]}` comes back as a type array. Boolean `exclusiveMinimum: true` with `minimum: 0` comes back as numeric `exclusiveMinimum: 0`.

## Swagger 2.0

The committed set contains 0 documents whose root has `swagger`. OpenAPI 2.0 validation fails the extension-parsed 99, and it fails the YAML object for `s015`, all with `swagger` required (LIVE). A pass or fail on a real Swagger 2.0 document is insufficient-evidence.

What the corpus does contain is OpenAPI 3.0.0 documents that still use Swagger 2 parameter shapes. `s035` has `in: body`. `s050` has `in: body` and `type: json`. `s078` has an operation key `post2`. Those three fail OpenAPI 3.0 validation (LIVE).

## SSRF URL patterns

Class counts from structural `url`, `authorizationUrl`, `tokenUrl`, `refreshUrl`, and non-fragment `$ref` fields (LIVE):

| Class | Count |
| --- | --- |
| https | 127 |
| http-cleartext | 13 |
| loopback-name | 13 |
| tunnel-host | 8 |
| template-or-placeholder-token | 2 |
| non-url-token | 3 |
| placeholder-host | 2 |
| relative | 1 |

Risk rows are in `benchmark.json` under `risk_hits` (27). They include `http://localhost:8000`, `http://localhost:8080`, `trycloudflare.com`, `ngrok-free.app`, `ngrok.app`, `https://example.com`, `https://api.your-crm.example.com`, relative `/` (`s007`), `${{DEVTUNNEL_URL}}/api` (`s084`), and the two non-URL placeholder strings on `s035` and `s050`.

`s022` is a separate case. Its server parsed as `https` with host `"ngrok실행을_통해_포워딩된_주소"`, quotes included (LIVE). The suffix rules did not mark it as a tunnel host. It is still not a public hostname a builder should resolve.

`s015`, recovered only through YAML, has server token `__ACTION_REGRESSION_SERVER_URL__` (LIVE).

No parser in this run connected to any of those hosts.

## For the GPT-to-MCP Builder

`GET https://samedaydesk.com/mcp` (LIVE), both 375x812 and 1440x900, Chrome through Playwright, user agent `Pilot-SameDayDesk-GPT-Benchmark/1.0 (contact@neomorphic.io)`, header `X-Pilot-QA: 1` (DEMAND). Status 200. `Content-Type: text/plain; charset=utf-8`. Final URL equals the requested URL. Redirects: 0. Body 646 bytes, SHA-256 `9ad990305b08245ec824b52800b5cda7f2194661465e3f0fea00080b42b716d2`, identical at both viewports. Title empty. Forms: 0. Links: 0. Console messages: 0. Page errors: 0. Horizontal overflow: false (`scrollWidth` equals `clientWidth`).

The body text is:

> samedaydesk agent tools MCP server (Streamable HTTP). Add to a remote-MCP-capable client: { "mcpServers": { "samedaydesk": { "url": "https://samedaydesk.com/mcp" } } } Tools (7): check_ai_readiness, check_agent_readiness, generate_complete_fix_pack, plan_taskmarket_delegation, browse_taskmarket_tasks, track_taskmarket_task, project_funnel_evidence. Next: POST JSON-RPC initialize, then tools/list, then one tools/call. tools/list is the inventory. Do not send a payment header. generate_complete_fix_pack needs a license bought separately. TaskMarket integration: https://github.com/epistemedeus/samedaydesk/blob/main/TASKMARKET-INTEGRATION.md

FILE_ON_MAIN, same URL: `README.md` lines 41, 53, 74, 76, and 87, and `.mcp.json` lines 4 through 6. A different host is also on main: `plugins/samedaydesk-antigravity/mcp_config.json` uses `https://agents.samedaydesk.com/mcp`. This run fetched `https://samedaydesk.com/mcp` only.

The corpus report says custom GPT actions do not transfer through the Dec 11, 2026 migration and that a custom MCP server may be required (source_claim, help page not re-fetched here).

Builder consequences from the parser matrix (LIVE):

1. Split the converter by `openapi` major. Feeding a 3.1 document to the 3.0 validator fails on the version string before schema keywords are the story, and the reverse is true.
2. Name tools from `operationId`. `s078` shows an operation key, `post2`, that is not an HTTP method. `s073` and `s010` have path templates whose parameters the 3.1 validator did not resolve.
3. Preserve `anyOf` null arms when the MCP schema target is JSON Schema. Zod 4.6.7 default output turns nullable strings and string-or-null unions into `type` arrays. The `openapi-3.0` target writes `nullable: true` and boolean `exclusiveMinimum`, and its string-or-null union is an `anyOf` whose null arm is still `type: string`.
4. Resolve `#/components/schemas` before `fromJSONSchema`. 504 component schemas failed with `Reference not found`.
5. Keep OAuth on `authorizationCode` for this set. Leave `clientCredentials`, `implicit`, and `password` unclaimed.
6. Drop or quarantine the SSRF-shaped servers and OAuth URLs above. This run fetched none of them. A dereference step with external resolution left on would be a different program.
7. Treat `s015` as YAML-tolerant JSON, not as JSON. The server token has to be supplied by the operator. It is not a host to look up.

## For the Cash & 5472 Engineer

Both pages were read-only. No form was submitted. No card number was entered. No `GET STARTED` control was clicked.

### Pricing

`GET https://ein.llc/pricing` (LIVE). Status 200. `Content-Type: text/html; charset=utf-8`. Final URL equals the requested URL. Redirects: 0. Body 95193 bytes, SHA-256 `2bf6104496ee7f09eda2eceb5fe30114698bcb0c5dc2d0690fc31cd0608c9ab9`, identical at 375x812 and 1440x900. Title: `Pricing : 299 USD + state fee : EIN.LLC`. Console messages: 0. Page errors: 0. Horizontal overflow: false at both viewports. Inner text length differs by viewport (3820 and 4177) because the desktop nav exposes more labels. The word `cash` occurs 0 times. `5472` occurs 0 times on this URL.

Visible prices, same in both extracts:

- Banner: `Founder pricing · you save 180 USD · until December 31, 2026` and `22 days left`.
- Full service block: `was`, `479`, `USD`, `299`, `USD`. Caption: `Founder pricing · until December 31`.
- EIN only block: `was`, `199`, `USD`, `149`, `USD`.
- Total block text nodes, outside the state `<select>`: `Full service` `299 USD`, `State filing fee` `100 USD`, `Total` `399 USD`. The digits `160` do not occur in the captured body text.

A second read-only DOM read, still with no selection change and no submit, saw `select[name=state]` value `WY`, selected text `Wyoming`, 51 options, and `select[name=formationState]` selected text `Wyoming`. The compliance form is `method=get`, `action=/api/agent/v1/compliance.ics`, fields `entityType` (selected `single-member-llc`, text `Single-member LLC`), `ownerResidency` (selected `foreign`, text `Outside the US`), `formationState`, `formationDate`, and a submit button. That form was not submitted.

Payment sentence on the page: `Check your order and the total, then pay by card or with USDC.` The specimen authority letter on the same page says `USD, 0 per transaction. This letter grants no access to money or accounts.` It is labeled specimen, company `Example Fixture Company`, letter `FAXTUREA`, dates `26 November 2026 to 26 December 2026`, check link `https://ein.llc/letter?n=FAXTUREA`. This run did not open that letter URL. Public page contact `support@ein.llc` is separate from the probe contact.

`git grep` for `ein.llc/pricing` on `main` returned no paths (LIVE). `README.md` line 89 records a different URL, `https://ein.llc/mcp` (FILE_ON_MAIN). This run did not fetch `/mcp` on ein.llc.

### Guides

`GET https://ein.llc/guides` (LIVE). Status 200. Final URL `https://ein.llc/guides/`. Redirect chain: `https://ein.llc/guides`. Body 101832 bytes, SHA-256 `b3f133c6be96825ac1a77660f1cf62c6e2383de4e3944f62a11ac623258ce691`, identical at both viewports. Title: `US company formation and agent business guides : EIN.LLC`. Forms: 0. Console messages: 0. Page errors: 0. Horizontal overflow: false. `375x812` scroll height 12951 and client height 812. `1440x900` scroll height 9745 and client height 900. The first screen shows the guides introduction. Form 5472 is further down the text extract. `cash` occurs 0 times. `5472` occurs 8 times in the full inner text.

Introduction: `Straight, primary-sourced answers for founders abroad and accountable agent businesses. Form a US LLC, get an EIN, define agent identity and authority, and choose controlled payment and merchant paths. General information only, not legal, tax, or financial advice.`

Card text captured on the index:

- `Form 5472 and Pro Forma 1120 for a Foreign-Owned LLC (2026): Fax, Due Date, $25,000 Penalty`
- `A foreign-owned single-member LLC files Form 5472 with a pro forma Form 1120 for any year with a reportable transaction, such as money the owner puts in or takes out. It goes to the IRS by fax or mail, due April 15. EIN.LLC forms the LLC, gets the EIN both forms need and puts the due date in your account.`
- Link href: `/guides/form-5472-foreign-owned-llc`
- `Form 5472 for a foreign-owned US LLC, tax year 2026` and `For a calendar year ending 31 December 2026, the due date is April 15, 2027.`
- `How Non-Resident LLC Owners File Form 5472` and `A foreign-owned US disregarded entity files a pro-forma Form 1120 with Form 5472 attached by the Form 1120 due date.`

Other index figures, kept separate from the pricing-page total: `Delaware LLCs and LLCs registered to do business in Delaware owe 400 USD for the 2026 tax year. The regular deadline is June 1, 2027.` And: `New Mexico costs least: $50 to form, no annual report fee. Wyoming is $100, then $60 or more a year.`

`git grep` for `ein.llc/guides` on `main` returned no paths (LIVE). This run did not open the individual guide articles. Article body text beyond the index cards is insufficient-evidence.

## Gaps

- Swagger Parser on the YAML recovery of `s015`: insufficient-evidence.
- A real Swagger 2.0 root document: insufficient-evidence. The `in: body` cases are OpenAPI 3.0 files.
- Parser behavior when a corpus `$ref` cycle exists: insufficient-evidence. The harness only shows that the detector fires.
- OAuth flows other than `authorizationCode` in this committed set: count 0. Behavior of a converter on the other flows is insufficient-evidence.
- Individual Form 5472 guide HTML: insufficient-evidence. The index cards above are the LIVE text.
