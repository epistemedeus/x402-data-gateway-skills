# OSS repro patch candidates, 2026-12-10

Audience: Partner and Buyer Growth, and the Adversarial QA Auditor.

pr_submitted=false. No pull request was opened or merged, on this repository or on any upstream repository.

The eight failures reproduced in commit `31e63ee569481abc17897c1be0d16d3051e35f4a` on `research/dec10-active-oss-fix-targets` ("Record eight reproduced active OSS failures for 2026-12-10.", committer date 2026-12-10 10:25:06 +0000) each have a minimal patch and a regression test. Every regression below was run on this Cursor Cloud VM against the patched source. A patch is marked passing only where that run exited 0.

Synthetic probes are not outside demand and are not revenue. No payment was sent. No Concordium node was used. No private key, credential, or customer record was read.

## Base commits

LIVE, 2026-12-10T11:02:54Z, `git ls-remote` of each repository `HEAD` returned the same SHA the dossier pinned. The files the patches edit are the files on that default-branch commit. Evidence class for those source files: FILE_ON_MAIN, as of that ls-remote.

| Repository | HEAD SHA |
| --- | --- |
| https://github.com/modelcontextprotocol/typescript-sdk | `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` |
| https://github.com/x402-foundation/x402 | `457d732b19498359df27698298bc31f3df9d6191` |
| https://github.com/a2aproject/a2a-js | `c120cae59f13f6a279490f9d8aaa6d766bbacd62` |
| https://github.com/a2aproject/a2a-python | `30c76b0d25a1f49bdc548466ebcc42ab9f740c11` |

Star counts in the dossier (GitHub API `stargazers_count` at 2026-12-10T10:20:47Z) were not remeasured in this pass. They stay the dossier's recorded API read, not a new LIVE count.

`git apply --check` of every patch below succeeded on a clean checkout of that SHA. A full apply was then diffed against the worktree the tests ran on. The patched files matched. LIVE, this VM.

## Patches

### 1. Ajv anonymous schema cache

- Patch: `patches/01-typescript-sdk-ajv-anonymous-schema-cache.patch`
- Dossier item 1. Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/2605
- Change: `getValidator` compiles a schema with no `$id` once per JSON content, per Ajv engine. The compiled copy is `JSON.parse` of that key, so Ajv's own object-identity cache is not reused across caller objects. A schema with `$id` still uses `getSchema` or `compile`. If `JSON.stringify` throws, the code compiles the caller object as before.
- Regression: `packages/core-internal/test/validators/anonymousSchemaCache.test.ts` (3 tests).
- LIVE, 2026-12-10T10:57:40Z to 2026-12-10T10:57:41Z, Node v22.23.5, vitest 4.1.2. Command: `pnpm exec vitest run test/validators/anonymousSchemaCache.test.ts test/validators/validators.test.ts test/validators/ajvLazyInit.test.ts` in `packages/core-internal`. Result: 3 files, 112 tests passed, exit 0. The other two files are the package's existing validator tests.
- Evidence class: FILE_ON_MAIN for the unpatched compiler path on the pinned SHA. LIVE for this run.

### 2. Expired OAuth access token

- Patch: `patches/02-typescript-sdk-oauth-expired-token.patch`
- Dossier item 2. Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/1954
- Change: `adaptOAuthProvider` `token()` returns undefined when `access_token` is missing, and when `expires_in` is a number at or below 60. `expires_in` absent still returns the access token. The constant is `TOKEN_EXPIRY_SKEW_SECONDS = 60`.
- Regression: `packages/client/test/client/expiredToken.test.ts` (4 tests: `expires_in` 0, 60, 61, and absent).
- Evidence class: FILE_ON_MAIN for the unpatched `return tokens?.access_token` path. LIVE for the runs below.

### 3. SSE resumption token

- Patch: `patches/03-typescript-sdk-sse-resumption-token.patch`
- Dossier item 3. Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/2499
- Change: `lastEventId` starts as `options.resumptionToken`. A reconnect that sees no new event id resends that token.
- Regression: `packages/client/test/client/resumptionToken.test.ts` (1 test). The second GET `last-event-id` must be `event-1`.
- Evidence class: FILE_ON_MAIN for the unpatched `let lastEventId: string | undefined`. LIVE for the runs below.

### 4. Optional GET SSE 404 and 406

- Patch: `patches/04-typescript-sdk-sse-get-404-406.patch`
- Dossier item 4. Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/1635
- Change: the standalone GET path already treated 405 as benign. It now treats 404 and 406 the same way: `onRequestStreamEnd`, return, no `onerror`.
- The dossier's reproduced failure is GET 404 (`onerror` twice, `Failed to open SSE stream: Not Found`). The dossier says the open issue also names 406, and that product reports in the issue are source_claim. This patch's regression asserts 404, 405, and 406 each produce no `onerror`. The 406 assertion is part of the passing regression. It is not a second failure line in the dossier.
- Regression: `packages/client/test/client/optionalSseStatus.test.ts` (1 test).
- Evidence class: FILE_ON_MAIN for the unpatched `response.status === 405` check. LIVE for the runs below. Issue text about other products: source_claim, as the dossier already labeled it.

Patches 03 and 04 both edit `packages/client/src/client/streamableHttp.ts`. `git apply --check` succeeded for 03 then 04, and for 04 then 03, on the clean pinned tree. LIVE.

Client runs that cover patches 2, 3, and 4, same worktree, vitest 4.1.2, exit 0:

- 2026-12-10T11:02:28Z to 2026-12-10T11:02:30Z. `pnpm exec vitest run test/client/expiredToken.test.ts test/client/resumptionToken.test.ts test/client/optionalSseStatus.test.ts test/client/streamableHttp.test.ts`. 4 files, 81 tests passed. The three new files are 6 tests. The rest are the existing `streamableHttp.test.ts` file in that command.
- 2026-12-10T11:04:58Z to 2026-12-10T11:05:10Z. `pnpm exec vitest run` in `packages/client`. 52 files, 1132 tests passed. This includes the three new files and the existing client suite in that package. It does not include other typescript-sdk packages.

### 5. Concordium finalization retry and shared payment identifier

- Patch: `patches/05-x402-concordium-and-payment-identifier.patch`
- One patch, two dossier items, because the regression harness is shared. Apply this file once.
- Dossier item 5. Issue: https://github.com/x402-foundation/x402/issues/4492
- Change: `waitForFinalization` retries while the error is "transaction not found" (message match, or gRPC code 5 or `NOT_FOUND`) and the deadline has not passed. The pause is `min(100ms, time left)`. Any other error is thrown on the first attempt. The package on the pinned tree is `@x402/concordium` 2.33.0, as the dossier recorded. This pass did not re-read the package version from a registry.
- Regression: `oss-repro-regression/concordium-finalization.test.ts`. A stub rejects the first wait and succeeds on the second (`waitCalls >= 2`). A different error (`deadline exceeded`) is not retried (`waitCalls === 1`).
- Dossier item 6. Issue: https://github.com/x402-foundation/x402/issues/4367
- Change: after each `createPaymentPayload`, `bindPaymentIdentifier` stamps `extensions["payment-identifier"]` when the payload has none. The recovery retry passes the first payload's identifier into the second call. `createPaymentPayload` is still called twice. The server in this test does not declare the extension. The stamp is in `wrapFetchWithPayment`, not only in the extension helper that appends when the server declared it.
- Regression: `oss-repro-regression/fetch-recovery.test.ts`. HTTP 200, two payloads, and the same identifier on both (`toBe`, so `Object.is`). A second test reuses an identifier the first payload already carries (`pay_existing_identifier_1`).
- The harness stubs Concordium gRPC and `@x402/core`. No Concordium node. No payment. The issue's Base mainnet counts, including the dossier's quoted "25,011 paid x402 calls", stay source_claim. This pass did not remeasure them.
- LIVE, 2026-12-10T11:02:54Z to 2026-12-10T11:02:55Z, vitest 3.2.4 (the version in the harness `package.json`). Command: `npx vitest run` in `oss-repro-regression`, after `npm install` of that package on this VM. Result: 2 files, 4 tests passed, exit 0.
- The package's own `typescript/packages/mechanisms/concordium/test/unit/signer.test.ts` was not run. The x402 monorepo was not installed. insufficient-evidence for that existing unit file.
- Evidence class: FILE_ON_MAIN for the single `await grpcClient.waitForTransactionFinalization` and for the recovery path that built a fresh payload with no shared identifier. LIVE for the stub harness. source_claim for the issue's chain totals.

### 6. a2a-js required empty Agent Card fields

- Patch: `patches/06-a2a-js-required-empty-fields.patch`
- Dossier item 8. Issue: https://github.com/a2aproject/A2A/issues/2122
- Change: `canonicalizeAgentCard` still runs `AgentCard.toJSON` and `cleanEmpty`. After that, if `description` or `skills` is missing, it sets `description` to `""` and `skills` to `[]`. Optional empty fields stay omitted. Global proto `toJSON` was not changed.
- The existing "should remove empty values" case in `test/signature.spec.ts` now expects `description` `""` and `skills` `[]`, and still expects `defaultInputModes` to be absent. That case had locked in the drop. The file also checks the non-empty section 8.4.1 worked example.
- LIVE, 2026-12-10T11:02:52Z to 2026-12-10T11:02:53Z, vitest 4.1.11. `npx vitest run test/signature.spec.ts`. 1 file, 23 tests passed, exit 0.
- LIVE, 2026-12-10T11:05:17Z to 2026-12-10T11:05:24Z. `npx vitest run` at the a2a-js repo root. 85 files passed. 2044 tests passed, 5 expected fail, 8 skipped, 5 todo. Process exit 0. The 5 expected fails are the `it.fails` cases in `test/proto_json_conformance.spec.ts`. This patch does not edit that file. Skip and todo reasons were not re-read one by one. The vitest summary counts are LIVE.
- Evidence class: FILE_ON_MAIN for `toJSON` plus `cleanEmpty` dropping the required empties on the pinned SHA. LIVE for these runs.

### 7. a2a-python required empty Agent Card fields

- Patch: `patches/07-a2a-python-required-empty-fields.patch`
- Dossier item 7. Same issue as item 6.
- Change: `_canonicalize_agent_card` still calls `MessageToDict` and `_clean_empty`. `_clean_empty` itself is unchanged. After cleaning, a non-dict becomes `{}`, then missing `description` is set to `""` and missing `skills` is set to `[]`. Optional empty fields stay omitted.
- Regression: `tests/utils/test_required_empty_canonical.py`. `test_worked_example_matches_spec_section_8_4_1` and `test_required_empty_description_and_skills_stay_present`.
- LIVE, 2026-12-10T11:02:53Z to 2026-12-10T11:02:54Z, Python 3.12.3. Command, from the a2a-python tree:

```
PYTHONPATH="/tmp/pydeps:/tmp/worktrees/a2a-python/src" python3 -m pytest -o addopts= -q tests/utils/test_required_empty_canonical.py
```

Result: 2 passed, exit 0. Pytest printed `PytestConfigWarning` because the project's filter module `sqlalchemy` is not installed. Those warnings are not failures.

The same command on `tests/utils/test_signing.py -k "canonicalize or clean_empty"` : 20 passed, 7 deselected, exit 0. The project's `addopts` is `-ra --strict-markers --dist loadgroup` (`pyproject.toml`). `-o addopts=` is required here because pytest-xdist is not installed, so `--dist` is an unrecognized argument. The full a2a-python suite was not run. insufficient-evidence for tests outside that selection.

- Evidence class: FILE_ON_MAIN for the unpatched canonicalizer on the pinned SHA. LIVE for these two pytest commands. Spec rule text used by the dossier is from https://github.com/a2aproject/A2A at `bf2568816656c17ae37eea51fc58699f6c02072b`, as that dossier recorded. This pass did not re-clone the spec repo.

## Not patched

These are the dossier's "not reproduced code defects" section. This pass did not re-test them and did not patch them.

- x402 issue 4367 chain measurements. source_claim in the dossier. Item 6 above is only the client identifier gap.
- https://github.com/modelcontextprotocol/modelcontextprotocol/issues/3394 . Dossier class: source_claim, and insufficient-evidence as a code defect.
- A2A issue 2122, the JCS axes and the `typ` SHOULD `JOSE` note. The dossier says the unicode, number, and key-order mismatches are not current failures, and that `typ` value `JOSE` is a SHOULD. Not patched.
- https://github.com/a2aproject/A2A/issues/1829 . Dossier class: source_claim, a feature proposal, insufficient-evidence as a defect.
- clawhub issues 5123 and 4544. The dossier records LIVE HTTP notes in its own evidence file. This pass did not repeat those requests. insufficient-evidence here for a new unit-test defect.
- https://github.com/tempoxyz/mpp issue 1365. The dossier records a star-gate miss and insufficient-evidence for a unit repro. Stars were not remeasured. Not patched.

## Apply notes

Each patch applies with `git apply` on a clean checkout of the SHA in the table. typescript-sdk patches 01 through 04 can be applied together. x402 is one patch. a2a-js and a2a-python are one patch each.

The typescript-sdk and a2a-js tests import TypeScript source through vitest. They need that repo's installed dependencies. This VM used the installs already present in the worktrees. A fresh checkout needs the repo's own install before those commands.

The x402 regression does not install the monorepo. It installs vitest 3.2.4 from `oss-repro-regression/package.json` and aliases Concordium and `@x402/core` to the stubs in that directory.

Upstream pull requests: none. pr_submitted=false.
