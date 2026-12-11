# Drop expired OAuth access tokens

pr_submitted: false

## Target

- Repository: `modelcontextprotocol/typescript-sdk`
- Issue: https://github.com/modelcontextprotocol/typescript-sdk/issues/1954 (open, updated 2026-11-21T18:13:33Z, labels bug, ready for work, P2, auth)
- File: `packages/client/src/client/auth.ts`
- Pin: `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` (`main` on 2026-12-11)
- Stars: 13902 (GitHub API, 2026-12-11)
- New dependencies: none

## Bug still on that pin

`adaptOAuthProvider().token()` still ends in `return tokens?.access_token;` (line 234 on this pin). `expires_in: 0` is returned as a bearer.

## Already open, do not file another

- https://github.com/modelcontextprotocol/typescript-sdk/pull/1955 (open, updated 2026-04-24)
- https://github.com/modelcontextprotocol/typescript-sdk/pull/1981 (open, updated 2026-04-30; also uses a 60 second skew)

## Apply

`git apply --check fix.patch` passed on 2026-12-11 against a clean tree of the pin. Use `git apply`. GNU `patch` reported hunk 1 failed at line 202 on this same diff even though the context bytes match.

```
git checkout afbf9de8303246c7af7a60fa5baa5c85fe6e20db
git apply --check fix.patch && git apply fix.patch
```

Apply this packet and packets 03 and 04 in either order. A combined `git apply --check` of 03 then 04, and of 04 then 03, passed on 2026-12-11. This packet touches a different file.

## Reproduction

From `packages/client`:

```
pnpm exec vitest run test/client/expiredToken.test.ts
```

On 2026-12-10 the client suite that included this test, the resumption test, and the optional SSE status test reported 52 files and 1132 tests passed on this same commit. That suite was not re-run on 2026-12-11.

## PR body

```
Fixes #1954. adaptOAuthProvider().token() returns access_token even when expires_in is 0. OAuthClientProvider reports an expired token as expires_in 0, and many MCP servers wrap the upstream rejection in HTTP 200, so the 401 refresh path never runs. token() now returns undefined when access_token is missing, and when expires_in is a number at or below 60. A missing expires_in still returns the token. The 60 second skew matches hasValidTokens(). No new dependencies. Reproduction: a provider whose tokens() returns expires_in 0 must not send Authorization on resumeStream. expires_in 61, and a token with no expires_in, still send the bearer.
```
