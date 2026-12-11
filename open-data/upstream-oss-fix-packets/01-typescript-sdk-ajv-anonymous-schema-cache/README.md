# Cache anonymous Ajv schemas

pr_submitted: false

## Target

- Repository: `modelcontextprotocol/typescript-sdk`
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/2605 (open, updated 2026-12-11T05:36:47Z, labels bug, ready for work, P2, v1, v2)
- File: `packages/core-internal/src/validators/ajvProvider.ts`
- Pin: `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` (`main` on 2026-12-11, committer 2026-12-08T15:36:35Z, "Version Packages (#3106)")
- Stars: 13902 (GitHub API, 2026-12-11). `pushed_at` 2026-12-08T15:44:58Z.
- New dependencies: none. The diff does not touch a manifest.

## Bug still on that pin

`getValidator` compiles a schema with no `$id` on every call. Ajv retains each compilation for the life of the engine.

## Already open, do not file another

These pull requests are open and unmerged. `main` still has the leak.

- https://github.com/modelcontextprotocol/typescript-sdk/pull/3306 (updated 2026-12-11T14:35:00Z)
- https://github.com/modelcontextprotocol/typescript-sdk/pull/3260
- https://github.com/modelcontextprotocol/typescript-sdk/pull/2950
- https://github.com/modelcontextprotocol/typescript-sdk/pull/2626

## Apply

`git apply --check fix.patch` against a clean tree of `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` passed on 2026-12-11.

```
git checkout afbf9de8303246c7af7a60fa5baa5c85fe6e20db
git apply --check fix.patch && git apply fix.patch
```

## Reproduction

From `packages/core-internal`, on 2026-12-10, `pnpm exec vitest run test/validators/anonymousSchemaCache.test.ts` was part of a 3-file run (anonymous schema cache, validators, Ajv lazy init) that reported 112 passed on this same commit. That suite was not re-run on 2026-12-11. This pass re-checked only that the patch still applies and that the unpatched compile path is still present.

## PR body

```
Fixes #2605. getValidator compiles a JSON Schema with no $id on every call. Ajv keeps every compilation for the life of the engine, so a long-lived client that refreshes tools/list grows until it runs out of memory. Anonymous schemas are now cached by JSON.stringify, per engine. The compiled object is a JSON.parse copy, so an in-place mutation cannot reuse a stale validator. Schemas that already have an $id still use getSchema. If JSON.stringify throws, the caller object is compiled once, as before. No new dependencies. Reproduction: two getValidator calls on one schema without $id compile twice before this change and once after it. Two different schemas still compile twice. A schema with an $id still compiles once.
```
