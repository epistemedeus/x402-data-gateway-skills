# r/OpenAI

posted: false

Context string, forum topic 1429594, created 2026-12-11T14:19:02.756Z: `Command MCP Server detected`

## Reply

That string means the submission is a local command server (stdio, a binary, `npx something`). The hosted connector wants a public Streamable HTTP URL.

What has to be true on that URL:

- HTTPS, public DNS, a certificate the portal can validate.
- `POST` with `Content-Type: application/json` and `Accept: application/json, text/event-stream` answers MCP `initialize`.
- Protocol version `2025-11-25` is a version we saw accepted on live servers today.
- `tools/list` returns tools whose `annotations.readOnlyHint` is a boolean. A missing hint is treated as a write under the December 2026 custom MCP rule.
- `GET <mcp-url>/server-card` returns `application/mcp-server-card+json` with `name`, `remotes`, and no `specVersion` field.
- `GET /.well-known/ai-catalog.json` returns `application/ai-catalog+json`. `specVersion` `0.9` and `1.0` are both on the wire today (140 catalogs at `1.0`, 8 at `0.9`, in a 959-host read of Dec 11 registry versions).

A command in the MCP client config will keep producing `Command MCP Server detected`. Replace it with the HTTPS URL.

If you already have an OpenAPI action document, this writes the Node server, the Cloudflare Worker, and the Vercel function, with owner secrets left in environment variables:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/16c45b3ab986f2b4ae51e8b7058888b358a1e021/packages/gpt-action-to-mcp
