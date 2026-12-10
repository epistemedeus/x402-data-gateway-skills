# Active OSS fix targets, 2026-12-10

Audience: Partner and Buyer Growth, and Graph and Hyros Engineer.

Public repositories only. No Pilot keys, no customer data, and no upstream pull requests.

## Count

8 real failing unit tests. Each one fails on current upstream code. The request asked for 8. There is no shortfall on that count.

Other scout items were checked and are not additional reproduced code defects. Those are labeled below. They are not counted in the 8.

## Window and star gate

Activity window: a commit on the default branch with committer time at or after 2026-12-03T09:54:00Z. That is 7 times 24 hours before 2026-12-10T09:54:00Z.

Star gate: GitHub API `stargazers_count` greater than 500. Star figures below were read at 2026-12-10T10:20:47Z. Source file: `evidence/repo-metadata.json`.

The scout star count of 6863 for x402-foundation/x402 is source_claim. The API read in this pass is 6864.

## How the tests were run

On this VM, from `research/dec10-active-oss-fix-targets/repros/`:

- `npx vitest run` against `@modelcontextprotocol/client@2.5.0` and against git checkouts of x402 and a2a-js.
- `python3 -m pytest` against the a2a-python checkout, with `PYTHONPATH` pointed at its `src`.

Full output: `results/observed-failures.txt`.

The tests are expected to fail. They are not wired into this repository's default test suite. `repros/run-all.sh` reruns them and rewrites the results file. Upstream trees are not committed. Default checkout paths are `/tmp/upstream/x402`, `/tmp/upstream/a2a-js`, and `/tmp/upstream/a2a-python/src`. Override with `X402_ROOT`, `A2A_JS_ROOT`, and `A2A_PYTHON_SRC`.

Python imports need the packages in `repros/python-requirements.txt`. Node deps are in `repros/package.json`.

## Reproduced failures

### 1. Ajv recompiles schemas that have no $id

- Repo: https://github.com/modelcontextprotocol/typescript-sdk
- Stars: 13896. Source: GitHub API `stargazers_count` at 2026-12-10T10:20:47Z.
- Last commit: `afbf9de8303246c7af7a60fa5baa5c85fe6e20db`, committer 2026-12-08T15:36:35Z, "Version Packages (#3106)".
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/2605
- Evidence class: FILE_ON_MAIN. The same path is in published `@modelcontextprotocol/client@2.5.0`, which is the version in that commit's client `package.json`. The test imports that package.
- Test: `repros/mcp-client.test.ts`, "compiles a schema without $id only once".
- Observed failure: `expected 2 to be 1`. Two `getValidator` calls on one schema without `$id` call `compile` twice. The same harness with an `$id` compiles once, which was checked before the test was written.
- Buyer note: a long-lived MCP client that validates tool arguments without `$id` retains a new Ajv validator on every call. That is a memory leak on the buyer side of a tool call, not a protocol retry.

### 2. Expired OAuth tokens are still sent

- Same repo, stars, and commit as item 1.
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/1954
- Evidence class: FILE_ON_MAIN.
- Test: `repros/mcp-client.test.ts`, "does not send a token whose expires_in is already 0".
- Observed failure: `expected 'Bearer expired-token' to be null`. A provider whose `tokens()` returns `expires_in: 0` still produces `Authorization: Bearer expired-token` on `resumeStream`.
- Buyer note: a session that outlives the access token keeps presenting the dead bearer. The next 401 depends on the server. The client does not treat `expires_in: 0` as missing.

### 3. Resumption token is dropped when the resumed stream ends with no event id

- Same repo, stars, and commit as item 1.
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/2499
- Evidence class: FILE_ON_MAIN.
- Test: `repros/mcp-client.test.ts`, "keeps the resumption token when a resumed stream ends before any event id".
- Observed failure: the first GET sends `last-event-id: event-1`. The reconnect GET sends `last-event-id` null. Assertion: `expected null to be 'event-1'`.
- Graph note: the resume edge loses its cursor. A later reconnect cannot ask the server for the same point.

### 4. GET 404 on the optional SSE stream is reported as a stream error

- Same repo, stars, and commit as item 1.
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/1635
- Evidence class: FILE_ON_MAIN. The issue's reports about Gemini CLI and other products are source_claim. This test does not call those products.
- Test: `repros/mcp-client.test.ts`, "treats GET 404 on the optional SSE stream like GET 405".
- Observed failure: after `notifications/initialized` returns 202, a GET 405 produces no `onerror`. A GET 404 produces `onerror` twice: `Failed to open SSE stream: Not Found`. Assertion: `expected [ "Failed to open SSE stream: Not Found", "Failed to open SSE stream: Not Found" ] to deeply equal []`.
- Spec note: the current client special-cases 405. The open issue says many servers use 404 or 406 for the same "no GET SSE" case. This test encodes that issue's expected behavior. It does not claim the specification text names 404.
- Buyer note: a POST-only MCP server still surfaces a stream error during connect, which clients often treat as a failed session.

### 5. Concordium finalization does not retry a not-found status

- Repo: https://github.com/x402-foundation/x402
- Stars: 6864. Source: GitHub API `stargazers_count` at 2026-12-10T10:20:47Z. Scout figure 6863 is source_claim.
- Last commit: `457d732b19498359df27698298bc31f3df9d6191`, committer 2026-12-10T09:41:45Z, "Update docs/core-concepts/network-and-token-support.mdx (#4659)".
- Package on that tree: `@x402/concordium` version 2.33.0.
- Issue: https://github.com/x402-foundation/x402/issues/4492
- Evidence class: FILE_ON_MAIN. The test imports `typescript/packages/mechanisms/concordium/src/signer.ts` from that commit. The gRPC client is a stub that rejects the first `waitForTransactionFinalization` with `transaction not found.` and would succeed on a second call. No Concordium node and no payment were used.
- Test: `repros/x402-concordium-finalization.test.ts`.
- Observed failure: `promise rejected "Error: transaction not found." instead of resolving`. The stack is `signer.ts` `waitForFinalization` line 208, one `await`, then the stub error. The second successful wait is never reached.
- Buyer note: a facilitator can report finalization failure for a transaction the chain later accepts. That is a false failure on a settlement edge.

### 6. Payment recovery does not attach a shared payment identifier

- Same x402 repo, stars, and commit as item 5.
- Issue: https://github.com/x402-foundation/x402/issues/4367
- Evidence class: FILE_ON_MAIN for the client path. The issue's Base mainnet counts, including "25,011 paid x402 calls" and any duplicate settlement totals, stay source_claim. This pass did not send a payment and did not read chain data.
- Test: `repros/x402-fetch-recovery.test.ts`.
- What the code does: `wrapFetchWithPayment` calls `createPaymentPayload` again when `processPaymentResult` returns `recovered: true`. The source comment says the retry uses a fresh payload. The test allows that second call. It requires the two payloads to share a `payment-identifier` (or `payload.paymentIdentifier`).
- Observed failure: the HTTP result is 200 and `createPaymentPayload` runs twice (those assertions pass). Then `expected null to be truthy` because the first payload has no payment identifier, so the retry cannot be tied to the same intent.
- Buyer note: one user request can leave the buyer holding two unrelated payment payloads. Whether a facilitator settles both is not measured here.

### 7. Python Agent Card canonical form drops required empty fields

- Repo: https://github.com/a2aproject/a2a-python
- Stars: 2278. Source: GitHub API `stargazers_count` at 2026-12-10T10:20:47Z.
- Last commit: `30c76b0d25a1f49bdc548466ebcc42ab9f740c11`, committer 2026-12-08T11:13:07Z, "chore(main): release 1.4.1 (#1556)".
- Spec repo used for the rule text: https://github.com/a2aproject/A2A at `bf2568816656c17ae37eea51fc58699f6c02072b`, committer 2026-12-09T01:37:52Z. Stars 26909.
- Issue: https://github.com/a2aproject/A2A/issues/2122
- Evidence class: FILE_ON_MAIN.
- Spec rule used: section 8.4.1 rule 1 says REQUIRED fields MUST always be present, even if the value matches the default. The same section labels `description` and `skills` REQUIRED and says to include them. The printed non-empty example is a separate check and currently matches.
- Test: `repros/test_a2a_python_required_fields.py`, `test_required_empty_description_and_skills_stay_present`.
- Observed failure: `assert None == ''` for `description`. `skills` is also absent. The SDK logs: `AgentCard is not spec-compliant - REQUIRED fields missing or empty: description, skills. This is allowed and does not raise`.
- Two checks in the same file pass: the section 8.4.1 worked example matches byte for byte, and the three older JCS axes (literal UTF-8 for U+00E9, `0.000001`, UTF-16 key order) match RFC 8785. Those axes from issue 2122 are not current failures.
- Graph note: two cards that differ only by an explicit empty required field canonicalize to the same bytes, so a signature cannot distinguish "field set to empty" from "field omitted".

### 8. JavaScript Agent Card canonical form drops the same required empty fields

- Repo: https://github.com/a2aproject/a2a-js
- Stars: 664. Source: GitHub API `stargazers_count` at 2026-12-10T10:20:47Z.
- Last commit: `c120cae59f13f6a279490f9d8aaa6d766bbacd62`, committer 2026-12-08T13:57:20Z, "fix(server): end the turn with FAILED when execute throws synchronously (#861)". That commit is a different bug, already fixed on this HEAD. It is not one of the 8.
- Same spec commit and issue as item 7.
- Evidence class: FILE_ON_MAIN. The test imports `src/signature.ts` from that commit. `AgentCard.toJSON` omits `description` when it is `""` and omits `skills` when the array is empty, and `cleanEmpty` drops empty values again.
- Test: `repros/a2a-js-required-fields.test.ts`, "keeps REQUIRED empty description and skills".
- Observed failure: `expected undefined to be ''` for `description`.
- The non-empty worked example matches the spec string in the same file. That test passes.
- Cross-SDK note: Python and JavaScript now agree with each other, and with the printed example, on the three JCS axes from issue 2122. They also agree on dropping required empty fields. Agreement does not satisfy rule 1.

## Scout items that are not reproduced code defects

### x402 issue 4367 on-chain measurements

Evidence class: source_claim. Author counts and transaction links were not remeasured. Item 6 is only the client identifier gap.

### modelcontextprotocol issue 3394

https://github.com/modelcontextprotocol/modelcontextprotocol/issues/3394

Evidence class: source_claim, and insufficient-evidence as a code defect. The issue says a lost-response retry of a mutating `tools/call` runs the tool again, and the author says the protocol permits that, the SDK does not auto-retry, and a fresh JSON-RPC id is required. No SDK auto-retry was found to fail a unit test. `modelcontextprotocol/python-sdk` was not used: its `pushed_at` on an earlier read in this pass was 2026-12-01, outside the 7-day window.

Spec repo stars 9880, head `8ac6f19d8ba53dde4860021ab9e7f3e1187f120f`, committer 2026-12-08T12:43:07Z. That commit is docs. It does not contain a failing retry implementation.

### A2A issue 2122, the parts that are fixed or only SHOULD

The unicode, number, and key-order mismatches are not current failures. See items 7 and 8.

`typ`: section 8.4.2 says the protected header MUST include `alg`, `typ`, and `kid`, and that `typ` SHOULD be `JOSE`. The JS verifier requires `typ` to be present and does not require the value `JOSE`. That presence check matches the MUST. A local PyJWT encode without `typ` added `typ: JWT`. That value misses the SHOULD. It is not counted as one of the 8.

### A2A issue 1829

https://github.com/a2aproject/A2A/issues/1829

Evidence class: source_claim. It is a feature proposal for an Ed25519 and RFC 9421 signing extension. It is not a failing bug. insufficient-evidence as a defect.

### clawhub issues 5123 and 4544

Repo: https://github.com/openclaw/clawhub
Stars: 9584. Head `924a30ccbb7f1a0ef7ed48d91b4c6e52b053b6ab`, committer 2026-12-10T00:04:07Z.

LIVE HTTP, recorded in `evidence/clawhub-http.txt` at 2026-12-10T10:23:24Z through 10:23:27Z:

- `GET /api/v1/skills/clawseccheck` returned 200, and `tags.latest` was `4.4.3`.
- `GET /api/v1/skills/clawseccheck/versions/4.4.3` returned 200.
- Versions `4.4.4`, `4.4.5`, and `4.5.0` returned 404 with body `Version not found`.
- `GET /api/v1/skills/mongolian-ai?owner=youteacher` returned 200.
- `GET /api/v1/skills/youteacher/mongolian-ai` returned 404 `Not found`. That path does not match the owner query. It is not evidence the skill is missing.

Issue 4544's claim that later clawseccheck versions are stuck in a pending scan is source_claim. The LIVE fact is that those version URLs 404. The scan stage was not returned by these GETs. insufficient-evidence for a unit-test logic bug: the publication helper on main maps a failed clawscan without a bytecode marker to guidance `scanner_incomplete` and `retrying: false`, and the repository tests expect that. Issue 5123's pasted scan JSON is source_claim.

### tempoxyz/mpp issue 1365

https://github.com/tempoxyz/mpp
Stars: 96. Threshold miss. Do not treat mpp as a high-star target.
Head `b99c96cfea0bd945fb6b6c6765f05802df54666b`, committer 2026-12-10T00:29:24Z. The commit is a docs layout change.
Issue 1365 (HTTP 502 after a settled payment on a hosted seller) is source_claim. No payment was sent. insufficient-evidence for a unit repro in this docs repository.

## What this means for the graph

Items 5 and 6 are settlement edges: a false finalization failure, and a recovery retry with no shared payment identifier. Item 3 is a lost resume cursor. Item 4 is a connect edge that looks failed when the server has no GET SSE. Items 7 and 8 are signature bytes that collapse an explicit empty required field into an omitted field. Item 1 is retained validator state on the client. Item 2 is a dead bearer still attached to the request. None of these were measured as revenue, and synthetic probes are not part of this dossier.

## Method limits

No pull requests were opened against the upstream repositories. No mainnet payment was made. No private key was used. The only contact string sent was the User-Agent `x402-data-gateway-skills-research/1.0 (contact@neomorphic.io)` on public GETs.
