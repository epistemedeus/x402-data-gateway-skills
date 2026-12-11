---
title: Convert a ChatGPT Custom GPT action into a remote MCP server
published: false
tags: mcp, openai, openapi, cloudflare
canonical_url: https://github.com/epistemedeus/x402-data-gateway-skills/tree/16c45b3ab986f2b4ae51e8b7058888b358a1e021/packages/gpt-action-to-mcp
---

# Convert a ChatGPT Custom GPT action into a remote MCP server

OpenAI's help article, fetched Friday, Dec 11, 2026 at 14:17:36 GMT (HTTP 200, 92,624 bytes, SHA-256 `dbef61376d962ba310eab696f71769e11fc2c4741411eb34f255eb7e2b798d24`), still shows this line:

```text
Custom GPTs are scheduled to retire on Dec 11, 2026.
```

Searches for new "custom actions" topics after Dec 10 returned nothing. The migration traffic is showing up as MCP submission errors instead. Four of them were live when we read the forum:

| Topic | String |
| --- | --- |
| 1428978 | `author.display_name contains a control or unsupported formatting character (U+202A).` |
| 1429594 | `Command MCP Server detected` (created 2026-12-11T14:19:02.756Z) |
| 1429415 | `The latest scan did not complete` |
| 1429487 | `ChatGPT blocked this call before it reached your computer, so nothing has run.` |

U+202A is LEFT-TO-RIGHT EMBEDDING. Strip it, and the other bidi controls, from `author.display_name` before you submit:

```js
const cleaned = displayName.replace(
  /[\u202A-\u202E\u2066-\u2069\u200B-\u200F\uFEFF]/g,
  "",
).trim();
```

The other three strings are reachability. A hosted connector runs a public Streamable HTTP server. A command binary on a laptop never starts, and a portal rescan can return HTTP 200 without a single request at your ingress. Topic 1429415 is that case: the rescan was HTTP 200, and the origin saw no scan request.

## What the converter writes

`gpt-action-to-mcp` takes the OpenAPI action document and writes a Streamable HTTP MCP server. Commit `16c45b3ab986f2b4ae51e8b7058888b358a1e021`. Node 22. The emitted Node, Cloudflare Worker, and Vercel servers have no runtime dependencies. The converter itself pins `yaml@2.8.3`.

```bash
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills
git checkout 16c45b3ab986f2b4ae51e8b7058888b358a1e021
cd packages/gpt-action-to-mcp
node bin/gpt-action-to-mcp.mjs convert \
  --schema action.yaml \
  --out out \
  --public-url https://example.com/mcp \
  --target all
node bin/gpt-action-to-mcp.mjs verify-live out
```

`--target all` writes:

- `manifest.json`, `server-card.json`, `ai-catalog.json`, `SKILL.md`
- `node/server.mjs`
- `cloudflare/worker.mjs`, `wrangler.toml`, `DEPLOY.md`
- `vercel/api/mcp.mjs`, `vercel.json`

The worker is `export default { fetch(request, env) }`. `wrangler.toml` sets `compatibility_date = "2026-12-01"`. Vercel rewrites come from the manifest public URL and the server-card URL, and include `/.well-known/ai-catalog.json` and `/.well-known/mcp/server-card.json`.

## Hints, secrets, catalog

`GET` and `HEAD` set `readOnlyHint: true` unless `x-openai-isConsequential` is true. `POST`, `PUT`, `PATCH`, and `DELETE` stay `readOnlyHint: false` and `destructiveHint: true` when that flag is absent, even if the summary says "list". The two hints stay mutually exclusive. `x-openai-isConsequential: true` forces `destructiveHint` on `GET`.

Owner secrets are runtime environment names only:

```text
UPSTREAM_HEADER_<NAME>
UPSTREAM_QUERY_<NAME>
UPSTREAM_BEARER_TOKEN
UPSTREAM_BASIC_USER
UPSTREAM_BASIC_PASS
UPSTREAM_OAUTH_TOKEN
```

A missing secret returns HTTP 503 with `isError: true` and does not call upstream. Injected values are redacted from tool text, including the base64 form of basic auth and `encodeURIComponent` of a query secret when that differs from the raw value. An owner header replaces any caller header with the same name, compared case-insensitively. Query secrets are appended after the public-URL check, so they are not treated as caller credentials and are not written into the MCP URL.

`X-Forwarded-Uri` and `X-Original-Url` are read only when the request path is `/api/mcp`. A direct worker request cannot spoof the route. `https://example.com/v2/mcp` was live-checked on Node, Cloudflare, and Vercel.

The catalog document:

```json
{
  "specVersion": "0.9",
  "host": { "displayName": "Replace Me" },
  "entries": [{
    "identifier": "urn:air:example.invalid:mcp:replace-me",
    "type": "application/mcp-server-card+json",
    "url": "https://example.invalid/mcp/server-card"
  }]
}
```

The server card has `version`, `description`, `name`, and `remotes`. It has no `specVersion`. Card and catalog responses use `charset=utf-8`, a quoted ETag, `304` on `If-None-Match`, and `Access-Control-Allow-Origin: *`. `HEAD` returns 200 with an empty body and the GET headers. `Access-Control-Allow-Methods` is `GET, HEAD, OPTIONS`.

We emit `0.9` on purpose. A same-day walk of 1,812 Dec 11 MCP registry versions, 959 hosts checked, found 154 AI catalogs: 140 at `1.0`, 8 at `0.9`, 6 other. Readers should accept both. `verify-live` on this converter requires `"0.9"`.

Internal `$ref` pointers resolve with a depth cap. External `http`, `https`, and `file` refs are refused and are not fetched. `allOf` merges object properties. `oneOf` and `anyOf` become one object or a primitive enum.

Upstream calls are DNS-pinned. Loopback, link-local, private, documentation, and benchmark `198.18.0.0/15` are refused, along with mapped, compatible, translated, Teredo, and 6to4 addresses. Well-known NAT64 `64:ff9b::/96` is called only when the embedded IPv4 is public. Redirects are refused. Baggage on a tool call keeps `hop` (0, 1, or 2) and `ref`.

## What the corpus run measured

100 OpenAPI action documents converted. 939 of 939 tools hinted. The emitted Node server, Cloudflare Worker, and Vercel function each booted 100 of 100. Live failures: 0. Package tests: 39 passed. `npm audit --omit=dev`: 0 vulnerabilities.

`verify-live` boots the emitted server on `127.0.0.1:0` and checks initialize, tools/list, the canonical card, the catalog, and legacy card body parity. Paid manifests also check HTTP 402, `PAYMENT-REQUIRED` at or under 6,500 value bytes, header block at or under 8,192, `extensions.bazaar`, and `Access-Control-Expose-Headers`.

`--fallback-tool` emits a read-only `describe_service` when the document has zero operations. The payee comes from `GPT_ACTION_PAY_TO` at process start and is not written into the manifest, the skill, or the card.

## If you want it stood up

SameDayDesk's public offer "One line for your customers' AI" is $249:

https://buy.stripe.com/9B6bJ2gwyaHJ899h2WeZ20I

contact@samedaydesk.com

The live gateway that already speaks Streamable HTTP is https://agents.samedaydesk.com/mcp. Its server card is HTTP 200 `application/mcp-server-card+json` at https://agents.samedaydesk.com/.well-known/mcp/server-card.json (`name` `io.github.epistemedeus/x402-data-gateway`, remote type `streamable-http`, protocol `2025-11-25` in the supported list).
