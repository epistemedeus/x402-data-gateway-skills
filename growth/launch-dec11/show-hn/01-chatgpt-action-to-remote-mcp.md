# Show HN 1

posted: false

## Title

Show HN: Convert a ChatGPT Custom GPT Action into a remote MCP server

## Target URL

https://github.com/epistemedeus/x402-data-gateway-skills/tree/16c45b3ab986f2b4ae51e8b7058888b358a1e021/packages/gpt-action-to-mcp

## Post

Custom GPT actions are on the retirement date printed in OpenAI's help article. We fetched that article at Fri, 11 Dec 2026 14:17:36 GMT (HTTP 200, 92,624 bytes). The visible line is: `Custom GPTs are scheduled to retire on Dec 11, 2026.`

The developer forum already has four submission failures from people moving an action onto an MCP server:

- `author.display_name contains a control or unsupported formatting character (U+202A).` Topic 1428978.
- `Command MCP Server detected`. Topic 1429594, opened 2026-12-11T14:19:02.756Z.
- `The latest scan did not complete`. Topic 1429415. The portal rescan was HTTP 200, and no scan request arrived at ingress.
- `ChatGPT blocked this call before it reached your computer, so nothing has run.` Topic 1429487.

U+202A is LEFT-TO-RIGHT EMBEDDING. It rides in on a pasted display name. Strip it. The other three strings are the hosted connector telling you it will only talk to a public Streamable HTTP server.

`gpt-action-to-mcp` reads an OpenAPI action document and writes that server for Node, Cloudflare Workers, and Vercel. The emitted servers have no runtime dependencies. The converter pins one dependency, `yaml@2.8.3`.

Owner API keys stay in environment variables: `UPSTREAM_BEARER_TOKEN`, `UPSTREAM_HEADER_<NAME>`, `UPSTREAM_QUERY_<NAME>`, `UPSTREAM_BASIC_USER`, `UPSTREAM_BASIC_PASS`, `UPSTREAM_OAUTH_TOKEN`. The manifest stores the names. A missing secret returns HTTP 503 with `isError: true` and does not call upstream. Values are redacted from tool text. A caller header with the same name is replaced.

We converted 100 of 100 OpenAPI action documents. 939 of 939 tools received a boolean hint. The emitted Node server, Cloudflare Worker, and Vercel function each booted 100 of 100. Live failures: 0.

SameDayDesk will put up "One line for your customers' AI" for $249: https://buy.stripe.com/9B6bJ2gwyaHJ899h2WeZ20I

## First comment

Architecture, in the order the converter runs.

1. Parse the OpenAPI document (`yaml@2.8.3`). Internal `$ref` pointers resolve with a depth cap. `http`, `https`, and `file` refs are refused and are not fetched. `allOf` merges object properties and required names. `oneOf` and `anyOf` collapse to one object or a primitive enum.
2. One MCP tool per HTTP operation. `GET` and `HEAD` get `readOnlyHint: true` unless `x-openai-isConsequential` is true. `POST`, `PUT`, `PATCH`, and `DELETE` stay `readOnlyHint: false` and `destructiveHint: true` when that flag is absent, including when the summary says "list". The two hints are mutually exclusive. `x-openai-isConsequential: true` forces `destructiveHint` on `GET`.
3. `--target all` writes `manifest.json`, `server-card.json`, `ai-catalog.json`, `SKILL.md`, `node/server.mjs`, `cloudflare/worker.mjs` plus `wrangler.toml`, and `vercel/api/mcp.mjs` plus `vercel.json`. The catalog is `specVersion` `0.9` with `identifier`, `type`, and `url` only. The server card has no `specVersion`. Content type is `application/mcp-server-card+json; charset=utf-8`. `HEAD` on the card and the catalog returns 200 with an empty body and the GET headers.
4. Upstream calls are DNS-pinned. Loopback, link-local, private, documentation, and benchmark ranges are refused, as are tunnel hostnames and redirects. Well-known NAT64 is called only when the embedded IPv4 address is public.

Trade-off we accepted: the catalog writer emits `0.9`. A same-day read of 1,812 Dec 11 MCP registry versions found 154 AI catalogs among 959 checked hosts: 140 at `1.0`, 8 at `0.9`, 6 other. Readers should accept both. This converter writes `0.9` because that is the release-candidate value the spec site still tells producers to emit. `verify-live` requires `specVersion === "0.9"`.

Corpus method: 100 action documents, converted, then each emitted server booted on `127.0.0.1` and checked for initialize, tools/list (title, inputSchema, mutually exclusive hints), the canonical card (media type, ETag, 304, CORS `*`), the catalog, and legacy card parity. Paid manifests also check HTTP 402, `PAYMENT-REQUIRED` value bytes at or under 6,500, header block at or under 8,192, `extensions.bazaar`, and `Access-Control-Expose-Headers`.

Repro, Node 22:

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

`--fallback-tool` adds a read-only `describe_service` tool when the document has zero operations. Without the flag, an empty tool list keeps the skills-only warning.

Set secrets with `wrangler secret put` or the host environment. They are not written into the MCP URL. The payee is read from `GPT_ACTION_PAY_TO` at process start and is not written into the manifest, the skill, or the server card.
