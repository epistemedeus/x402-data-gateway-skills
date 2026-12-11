# Seed the SSE resumption token

pr_submitted: false

## Target

- Repository: `modelcontextprotocol/typescript-sdk`
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/2499 (open, updated 2026-11-27T08:58:04Z, labels bug, ready for work, P2, v1, v2)
- File: `packages/client/src/client/streamableHttp.ts`
- Pin: `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` (`main` on 2026-12-11)
- Stars: 13902 (GitHub API, 2026-12-11)
- New dependencies: none

## Bug still on that pin

Line 780 is `let lastEventId: string | undefined;`. It is not seeded from `options.resumptionToken`.

## Already open, do not file another

- https://github.com/modelcontextprotocol/typescript-sdk/pull/3245 (open, updated 2026-12-08T18:46:04Z; the same one-line seed)
- https://github.com/modelcontextprotocol/typescript-sdk/pull/2509 (open, updated 2026-08-18)

## Apply

`git apply --check fix.patch` passed on 2026-12-11. It also applies after packet 04, and packet 04 applies after this one.

```
git checkout afbf9de8303246c7af7a60fa5baa5c85fe6e20db
git apply --check fix.patch && git apply fix.patch
```

## Reproduction

From `packages/client`:

```
pnpm exec vitest run test/client/resumptionToken.test.ts
```

The 2026-12-10 client suite (52 files, 1132 tests) included this file and passed on this commit. It was not re-run on 2026-12-11.

## PR body

```
Fixes #2499. _handleSseStream initializes lastEventId to undefined and never seeds it from options.resumptionToken. If a resumed stream closes before any event id, the reconnect GET omits Last-Event-ID and the server treats it as a new stream. lastEventId now starts as options.resumptionToken, so a reconnect that saw no new id resends the same token. No new dependencies. Reproduction: resume with resumptionToken event-1, close the event stream before any id, and the second GET must still send last-event-id event-1.
```
