# Retry Concordium finalization on NOT_FOUND

pr_submitted: false

## Target

- Repository: `x402-foundation/x402`
- Issue: https://github.com/x402-foundation/x402/issues/4492 (open, updated 2026-12-07T13:34:57Z, label bug)
- File: `typescript/packages/mechanisms/concordium/src/signer.ts`
- Pin: `6db240ae6b70fd8b5bc9eb02b9224c53a9d664da` (`main` on 2026-12-11, committer 2026-12-10T20:47:33Z, "chore: version python package (#4675)")
- Stars: 6869 (GitHub API, 2026-12-11). `pushed_at` 2026-12-10T21:05:07Z.
- New dependencies: none

## Bug still on that pin

`waitForFinalization` still has one call: `await grpcClient.waitForTransactionFinalization(hash, timeoutMs);` at line 208. The diff was regenerated for this pin. The helper is appended after the last function so it does not sit between the doc comment and `createFacilitatorSigner`.

## Already open, do not file another

https://github.com/x402-foundation/x402/pull/4496 (open, updated 2026-12-01T23:43:49Z, assignee CarsonRoscoe) polls `getBlockItemStatus` instead of retrying `waitForTransactionFinalization`. Same bug, different patch. Leave that review alone.

## Apply

`git apply --check fix.patch` against a clean tree of `6db240ae6b70fd8b5bc9eb02b9224c53a9d664da` passed on 2026-12-11.

```
git checkout 6db240ae6b70fd8b5bc9eb02b9224c53a9d664da
git apply --check fix.patch && git apply fix.patch
```

## Reproduction

A stub that rejects the first `waitForTransactionFinalization` with `transaction not found.` and resolves the second. Unpatched code rejects. Patched code resolves. An error whose message is `deadline exceeded` is not retried.

On 2026-12-10 a stub suite of that shape passed under vitest 3.2.4 (2 files, 4 tests) on commit `457d732b19498359df27698298bc31f3df9d6191`. It was not re-run on `6db240ae6b70fd8b5bc9eb02b9224c53a9d664da`. This pass checked the single await, then `git apply --check`.

## PR body

```
Fixes #4492. waitForFinalization calls grpcClient.waitForTransactionFinalization once. The Concordium node SDK rejects immediately with "transaction not found." (gRPC NOT_FOUND, code 5) when the node has not seen the transaction yet, and callers are expected to retry. A facilitator then reports finalization failure for a transaction that finalizes a moment later. The wait now retries only that not-found error until timeoutMs elapses, pausing the minimum of 100ms and the time left. Any other error is thrown on the first attempt. No new dependencies. Reproduction: a stub that rejects the first wait with "transaction not found." and resolves the second. Unpatched code rejects. Patched code resolves. A different error, such as "deadline exceeded", is not retried.
```
