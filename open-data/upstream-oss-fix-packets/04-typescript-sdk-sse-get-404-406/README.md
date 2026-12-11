# Treat GET SSE 404 and 406 like 405

pr_submitted: false

## Target

- Repository: `modelcontextprotocol/typescript-sdk`
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/1635 (open, updated 2026-11-29T20:29:41Z, labels bug, ready for work, P2, fix proposed)
- File: `packages/client/src/client/streamableHttp.ts`
- Pin: `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` (`main` on 2026-12-11)
- Stars: 13902 (GitHub API, 2026-12-11)
- New dependencies: none

## Bug still on that pin

Lines 664-666 special-case only `response.status === 405`. A search on 2026-12-11 for open pull requests mentioning 404, 406, and SSE returned none. The issue label says "fix proposed". Read the issue thread before opening a pull request, in case the proposal is a comment rather than a pull request.

## Apply

`git apply --check fix.patch` passed on 2026-12-11, including when combined with packet 03 in either order.

```
git checkout afbf9de8303246c7af7a60fa5baa5c85fe6e20db
git apply --check fix.patch && git apply fix.patch
```

## Reproduction

From `packages/client`:

```
pnpm exec vitest run test/client/optionalSseStatus.test.ts
```

The 2026-12-10 client suite (52 files, 1132 tests) included this file and passed on this commit. It was not re-run on 2026-12-11.

## PR body

```
Fixes #1635. The optional GET SSE path treats only HTTP 405 as "this server has no SSE stream". POST-only servers often answer that GET with 404 or 406. Those statuses currently call onerror with Failed to open SSE stream: Not Found and can fail a session even though POST works. 404 and 406 now take the same path as 405: onRequestStreamEnd, return, no onerror. No new dependencies. Reproduction: after notifications/initialized returns 202, a GET 404 and a GET 406 must produce an empty onerror list, the same as GET 405.
```
