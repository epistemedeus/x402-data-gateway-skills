# r/ClaudeAI

posted: false

Context string, forum topic 1429487: `ChatGPT blocked this call before it reached your computer, so nothing has run.`

## Reply

The call died in the client. Nothing on your machine ran, which is why the process list, the local log, and the stdio server are all quiet.

Hosted ChatGPT and a hosted Claude connector both need a URL they can open from their network. A command server on the laptop is invisible to them. The ChatGPT portal says that with this exact string. The fix is the same shape on both hosts: a public Streamable HTTP MCP endpoint.

Minimum that endpoint has to answer:

1. `POST /mcp` initialize, HTTP 200, JSON-RPC result, protocol `2025-11-25` if you want the version our Dec 11 probe treated as current.
2. `tools/list` with boolean `readOnlyHint` on every tool. Missing hint is treated as a write.
3. `GET /mcp/server-card` as `application/mcp-server-card+json; charset=utf-8`, with `name` and `remotes`, and no `specVersion` field. Quoted ETag. `Access-Control-Allow-Origin: *`.
4. `GET /.well-known/ai-catalog.json` as `application/ai-catalog+json`.

Owner API keys stay in the server environment (`UPSTREAM_BEARER_TOKEN` and the header or query names). They do not go in the MCP URL. A missing secret should return an error tool result and skip the upstream call. Ours returns HTTP 503 with `isError: true`.

If the action you are moving is an OpenAPI document, the converter writes the Node, Cloudflare, and Vercel servers:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/16c45b3ab986f2b4ae51e8b7058888b358a1e021/packages/gpt-action-to-mcp
