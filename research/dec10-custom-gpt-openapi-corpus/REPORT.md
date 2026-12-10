# Custom GPT OpenAPI corpus, 2026-12-10

Role: CustomGPT-Corpus-Auditor. Contact on every probe: `contact@neomorphic.io`. Base commit `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`. Branch `research/dec10-custom-gpt-openapi-corpus`. `cards.json` was generated at `2026-12-10T10:09:39Z` and the narrative cards were corrected in this same run before commit.

This packet feeds a GPT-to-MCP builder and an adversarial QA pass ahead of the Dec 11, 2026 custom GPT retirement. It stores real public OpenAPI documents. It does not store Pilot keys, customer data, or invented schemas.

## Evidence classes

- LIVE: this run fetched the bytes and recorded HTTP status and SHA-256.
- ADMIT-ONLY: a maintainer comment on a fetched GitHub issue. The 4.1 tag itself was not resolved.
- DEMAND: the instruction for this run. `X-Pilot-QA: 1` is a synthetic probe inside that demand. It is not a revenue event.
- insufficient-evidence: a count or behavior this run did not establish.

FILE_ON_MAIN and PR-FILE do not apply. These schema bytes were not already on the base commit. source_claim is unused because the sentences below were read from the fetched bodies.

## Probe

Every fetch was HTTP GET with:

- `User-Agent: Pilot-CustomGPT-Corpus/1.0 (contact@neomorphic.io)`
- `X-Pilot-QA: 1`
- `Accept-Encoding: identity`

GitHub raw responses in the schema set returned HTTP 200 with zero redirects. The committed file is that response body. SHA-256 is of those bytes.

## What was collected

GitHub code search for `x-openai-isConsequential` supplied the candidates.

| Search response | Reported total_count | Items saved |
| --- | --- | --- |
| YAML page 1 | 309 | 100 |
| YAML page 2 | 309 | 100 |
| YAML page 3 | 325 | 100 |
| YAML page 4 | 327 | 27 |
| JSON page 1 | 5424 | 100 |

The YAML total moved from 309 to 327 during this run. JSON pages after page 1 were not fetched. A census of every public action schema is insufficient-evidence.

427 unique repository paths were fetched. All 427 returned HTTP 200. 280 unique bodies parse as OpenAPI 3.0 or 3.1, contain `x-openai-isConsequential` as a key, and declare at least one HTTP operation. 35 of those bodies contain U+2014 or U+2013. Their URLs, statuses, sizes, and SHA-256 values are in `cards.json` under `excluded_typographic_dash`. Their bytes are not in `schemas/`.

245 documents remained eligible. `schemas/` holds 100 of them, 2,636,963 bytes, from 81 repositories. OpenAPI versions in the 100: 3.1.0 (74), 3.0.0 (11), 3.0.1 (5), 3.0.3 (4), 3.0.2 (3), 3.0.4 (2), 3.1.1 (1). That is 25 OpenAPI 3.0 documents and 75 OpenAPI 3.1 documents.

Selection took one eligible file for each rare migration flag, then filled to 100 with at most two further files per repository, preferring OpenAPI 3.0 until 25 files and paths whose names contain `gpt`, `action`, `openai`, or `custom`. File ids follow SHA-256 order. `Papr-ai/memory-opensource` contributed four files because separate flags selected them. The fill cap was two.

91 files from `AINativeLab/gptstore-data-backup` returned HTTP 200. Their roots are catalog JSON, not OpenAPI documents. Embedded action text in those catalogs was not split into schema files.

Two committed files are rule tests, labeled `document_kind` `rule-test`: `s073` (`amplify-security/opengrep-rules`, `yaml/openapi/security/openai-consequential-action-false.test.yaml`) and `s078` (`xen0bit/pwrgrep-rules`, `testdata/fixtures/yaml/openapi-consequential-false.yaml`). They are fetched OpenAPI documents with the action marker. This run does not claim they are installed GPTs.

## Dec 11, 2026 retirement (LIVE)

`GET https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq` returned HTTP 200, 91313 bytes, SHA-256 `38497abdf3b96a99792cf255ef9ae8df4d3eeacf40ea4b4aa943ba7199abd2cd`. The HTML says custom GPTs are scheduled to retire on Dec 11, 2026. It names Feb 28, 2027 for FedRAMP workspaces and workspaces with a qualifying, approved deferral. It says GPT custom actions do not transfer through the migration workflow, and that rebuilding the connection may require a custom MCP server.

`GET https://help.openai.com/en/articles/9442513-configuring-actions-in-gpts` returned HTTP 200, 69822 bytes, SHA-256 `5fc4a00ab74944b12ed5a1833d3c99c0fcbf770ea86e367d349669694f6f6ef9`. It says standard retirement is scheduled for December 11, 2026.

## $ref nesting (LIVE)

45 committed files have a component-schema `$ref` chain of length 2 or more. 12 reach length 4 or more. The longest chain is 9, on `s001` (`jllado/weight-control`, `docs/coach/coach-action.openapi.yaml`, OpenAPI 3.1.0, SHA-256 in `cards.json`). The component names on that path are `WeeklyReflectionContext`, `WeeklySummarySnapshot`, `WeeklyWorkoutTargets`, `WeeklyWorkoutTargetPeriod`, `AssessmentWeeklyPlan`, `AssessmentPlannedDay`, `AssessmentPlannedSession`, `RecordedPlanTargetSnapshot`, `RecordedPlanSegment`.

The same walk found 0 cycles in the committed set, 0 external `$ref` values, and 0 dangling `#/components/schemas` targets.

## $ref siblings (LIVE)

9 committed files place sibling keys on a `$ref` object. The keys are `description`, `default`, and `nullable`. All 9 sit under schema or combinator locations.

| Id | OpenAPI | Sibling keys | File |
| --- | --- | --- | --- |
| s023 | 3.0.3 | description, nullable | `5starsunited/neonpanel-mcp-server` `openapi.3.0.3.yaml` |
| s067 | 3.1.0 | description, nullable | `5starsunited/neonpanel-mcp-server` `openapi.3.1.0.2026-02-19.yaml` |
| s014, s053, s061, s071 | 3.1.0 | default, description | `Papr-ai/memory-opensource` |
| s001, s043, s087 | 3.1.0 | description | weight-control, Bay Delivery, fair-pay |

OAS 3.0.4 was fetched from commit `4f86429f134f7e48b6351563549b4502fc69de52` (committer date `2026-10-18T17:34:56Z`), 194950 bytes, SHA-256 `77af0760571a228e61ca2126d6f4de9efcf053d5dcfb7f0ad2f84d7ecf622ff6`. Its Reference Object section says additional properties SHALL be ignored. It says a Reference Object may be used wherever a Schema Object may be used. Its `nullable` keyword takes effect only when `type` is defined in the same Schema Object. `s023` pairs `nullable` with `$ref` and is the OAS 3.0 specimen for that condition.

OAS 3.1.0 from the same commit, 130288 bytes, SHA-256 `ee99bcc50c7610f4876ce77b2f746036d4095e0909968bb6839259f955bac022`, allows `summary` and `description` on a Reference Object, says other added properties SHALL be ignored, and says that restriction differs from Schema Objects that contain a `$ref` keyword. `s067` is the 3.1 specimen with `nullable` beside `$ref`.

## anyOf, null, and type arrays (LIVE)

12 committed files contain `anyOf`. 6 of those contain a `$ref` inside `anyOf` (`s001`, `s014`, `s043`, `s053`, `s061`, `s071`). 7 contain a null arm. 20 committed files use `type` as an array that includes `null`. 10 use `nullable: true`.

OAS 3.0.4 says `type` MUST be a string and that multiple types via an array are not supported. It also lists `anyOf` as a supported keyword whose members must themselves be Schema Objects. The eligible pool's OpenAPI 3.0 files contributed 0 type-array documents to the flag `oas30-type-array`. The type-array-null cases in the committed 100 are OpenAPI 3.1 documents.

`const` appears on 3 OpenAPI 3.0 files (`s003`, `s021`, `s027`). OAS 3.0.4 says JSON Schema keywords that the Schema Object section does not mention are strictly unsupported. `const` is not in that keyword list.

## OAuth2, Bearer, and API key (LIVE)

15 committed files declare `oauth2`, and all 15 use the `authorizationCode` flow. Eligible-pool counts for `clientCredentials`, `implicit`, and `password` are 0. Support for those three flows is insufficient-evidence in this fetch.

36 committed files declare HTTP bearer. 23 declare `apiKey`: 22 in header, 1 in query, 2 in cookie. The query scheme is `function_key` on `s084` (`microsoftgraph/github-issue-manager`), whose server URL is `${{DEVTUNNEL_URL}}/api`. The cookie scheme name `dtz-cookie` is on `s013` and `s093`.

`GET https://developers.openai.com/api/docs/actions/authentication.md` returned HTTP 200, 4345 bytes, SHA-256 `074f74f31fedb66f7c54452aeee76d59c713743d2c6afa445bd89e9ba646f20a`. The editor authentication choices are None, API Key, and OAuth. The OAuth form takes client id, client secret, authorization URL, token URL, and scope. The page says the user token is sent on `Authorization` as Bearer or Basic. It says the `authorization_url` response contains `access_token`, `token_type` bearer, `refresh_token`, and `expires_in`. It does not name the header or query parameter used for editor API key auth. That wire detail is insufficient-evidence.

`GET https://developers.openai.com/api/docs/actions/production.md` returned HTTP 200, 4755 bytes, SHA-256 `a165ffe2f29f9571b48661ec6ffdfcbab16990ee6406217e6a1a5530d5433f23`. It says an action can mix one authentication type, OAuth or API key, with endpoints that do not require authentication. It says custom headers are not supported. It says that, except for Google, Microsoft, and Adobe OAuth domains, every domain in an OAuth flow must be the same domain as the primary endpoints.

## Zod v4 incompatibilities (LIVE, plus one ADMIT-ONLY sentence)

Zod commit `9758cb66f47e82328f80ca59974dad0707f9ed48` has committer date `2026-12-02T17:10:10Z` on the commits API (HTTP 200, 5521 bytes, SHA-256 `ba53f4edd3fe17aa88361031d2df4375725def552b65e9b2f770c6bd5fe2ff57`). The processor file at that commit returned HTTP 200, 39407 bytes, SHA-256 `7d3789686049b03bad5dffb18c14e63bf4a1e8ce19edd8092d67fdb19d4bc99c`.

From that file:

- Target `openapi-3.0` or `draft-04` writes `exclusiveMinimum` as boolean `true` and copies the number into `minimum`. Other targets write the number on `exclusiveMinimum`.
- Target `openapi-3.0` writes `nullable: true` for a nullable schema. Other targets write `anyOf` with the inner schema and `{type: "null"}`.
- Target `openapi-3.0` encodes `z.null()` as `type: string`, `nullable: true`, and `enum: [null]`. Other targets use `type: null`.
- `propertyNames` is assigned for targets `draft-07` and `draft-2020-12`. The `openapi-3.0` branch does not enter that assignment. `additionalProperties` is still set.
- Undefined, BigInt, and Symbol call `handleUnrepresentable` with a message that they cannot be represented in JSON Schema. This run did not fetch the callee, so the throw-or-flag behavior of that helper is insufficient-evidence.

`GET https://zod.dev/json-schema` returned HTTP 200, 536938 bytes, SHA-256 `838ed7a116a07188f2494c909586efefa5ac29a1e28b75a3744945d0a4cbe575`. The page says a nullable string that cannot be written as a bare type falls back to `anyOf` with a `type: null` arm, and it lists target `openapi-3.0`.

The committed corpus lines up with those branches:

- Numeric `exclusiveMinimum` or `exclusiveMaximum`: `s001`, `s057`, and `s064`, all OpenAPI 3.1.0. Boolean `exclusiveMinimum` count in the eligible pool is 0.
- `propertyNames`: `s005` only (`CyanAutomation/budokon`, `openapi/v1.yaml`, OpenAPI 3.1.0).
- `anyOf` null arms and `type` arrays are present, as counted above.
- OpenAPI 3.0 `const`: `s003`, `s021`, `s027`.

Issue 5100 is closed. The fetched comment list (HTTP 200, 13420 bytes, SHA-256 `1a168f93c17c7ae5bcd8d7d778e2c90b3ebaf2de77a9eb5b1c06c4c7cff77ed6`) includes the 2025-09-20 comment from `colinhacks`: unions are non-exclusive, so `anyOf` is the intended encoding. That comment is ADMIT-ONLY relative to the processor, which this run also fetched and which does emit `anyOf`.

Issue 4841 is closed. The comment list (HTTP 200, 44198 bytes, SHA-256 `e910e2c3ca55fe787b683eecd7a18e9ac708512a6f3ced374b5623a60acb5f91`) includes the 2025-08-27 comment from `colinhacks` that the `openapi-3.0` target landed in Zod 4.1. This run did not resolve the 4.1 tag. The 4.1 sentence is ADMIT-ONLY. The processor behavior above is LIVE at commit `9758cb66f47e82328f80ca59974dad0707f9ed48`.

`GET https://ts.sdk.modelcontextprotocol.io/v2/servers/tools` returned HTTP 200, 186915 bytes, SHA-256 `ab439193ac56416104a291e902251a2721a1dec39deab27ca51d7022f1dfe245`. The page imports `zod/v4` and passes a Zod object as `inputSchema`. A builder that turns these OpenAPI documents into MCP tools is on that Zod v4 JSON Schema path unless it selects `target: "openapi-3.0"`.

## Consequential flag and MCP annotations (LIVE)

The production page says `x-openai-isConsequential: true` always prompts and hides the always-allow button, `false` shows always allow, and a missing flag defaults GET to false and other methods to true.

Committed booleans: both values on 32 files, true only on 18, false only on 49. `s035` (`Reborn14/Intelligent-Accounting-Assistant`, `openapi.json`) stores the string `false` on 3 operations. That string is a third case.

The MCP tools page shows `readOnlyHint`, `destructiveHint`, and `idempotentHint`, and says annotations never change how the SDK runs the tool. Neither fetched page defines a mapping from `x-openai-isConsequential` to those hints. A direct equivalence is insufficient-evidence.

## Servers, operationId, and length limits (LIVE)

The production page also sets these limits: 300 characters for each endpoint summary or description, 700 characters for each parameter description, TLS 1.2 or later on port 443 with a valid public certificate, payloads under 100,000 characters, and a 45 second round trip.

Measured with Python `len` on the parsed strings:

- Summary or description fields over 300 characters: 11 committed files.
- Parameter descriptions over 700 characters: 0 committed files and 0 eligible files.
- Duplicate `operationId` values: 0.
- Missing `operationId`: `s078`, 3 operations, all missing.
- Empty `security` arrays: 8 committed files. The production page allows unauthenticated endpoints beside one auth type, so an empty array is the pattern that page shows, not by itself a defect.

Server classes, counted per file:

| Class | Files |
| --- | --- |
| https | 79 |
| tunnel | 6 |
| absent | 4 |
| localhost | 4 |
| other | 4 |
| placeholder | 2 |
| template | 1 |

Absent servers include the two rule tests plus `s010` and `s056`. The template is `s084`. Placeholder servers include `https://example.com` (`s049`) and `https://api.your-crm.example.com` (`s044`). The other class includes a relative `/` (`s007`), the token `__ACTION_REGRESSION_SERVER_URL__` (`s015`), and two placeholder strings that tell the reader to fill in a URL (`s035`, `s050`). The production TLS sentence requires a public HTTPS endpoint on port 443. Those server values are the QA fixtures for that sentence.

## Cards

`cards.json` holds one record per committed schema (`source_url`, `http_status`, `sha256`, `bytes`, OpenAPI version, security schemes, and the counters above) plus narrative cards C01 through C13. Evidence-document hashes for the pages and specs cited here are on `evidence_documents`.

## Gap

The committed count is 100 real fetched schemas. The eligible pool was 245. The JSON search reported 5424 matches and this run saved 100 of them. Embedded schemas inside the GPT-store catalog dumps were not extracted. Boolean `exclusiveMinimum`, OAuth flows other than `authorizationCode`, and the editor API-key wire header were not established from the fetched material. Those gaps are insufficient-evidence.
