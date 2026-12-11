# OpenAPI action to MCP

Convert an OpenAPI action document into a Streamable HTTP MCP server for AI agents. The converter is free. Optional x402 micropayment challenges stay off until you pass `--price`.

Contact: contact@neomorphic.io

[![mcp-wire-check CI](https://github.com/epistemedeus/mcp-wire-check/actions/workflows/test.yml/badge.svg)](https://github.com/epistemedeus/mcp-wire-check/actions/workflows/test.yml)

## 30 second copy-paste

Node.js 22 or newer. This converts the live keyless read route into a local MCP server and serves it on `127.0.0.1:8787`.

```bash
mkdir -p /tmp/action-mcp && cat > /tmp/action-mcp/action.yaml <<'EOF'
openapi: 3.0.3
info:
  title: Keyless read
  version: "1.0.0"
servers:
  - url: https://agents.samedaydesk.com
paths:
  /try/read:
    get:
      operationId: tryRead
      parameters:
        - name: url
          in: query
          required: true
          schema:
            type: string
      responses:
        "200":
          description: Page markdown
EOF
npx -y gpt-action-to-mcp convert \
  --schema /tmp/action-mcp/action.yaml \
  --out /tmp/action-mcp/out \
  --public-url https://example.com/mcp \
  --target node
npx -y gpt-action-to-mcp serve --manifest /tmp/action-mcp/out/manifest.json
```

`serve` stays in the foreground and prints `listening http://127.0.0.1:8787/mcp`. Paste one block into the Desktop app file `claude_desktop_config.json`, Cursor's `.cursor/mcp.json`, or the Code CLI project file `.mcp.json`.

Desktop app:

```json
{
  "mcpServers": {
    "samedaydesk-compact": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://agents.samedaydesk.com/mcp/compact"]
    },
    "action-mcp": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://127.0.0.1:8787/mcp"]
    }
  }
}
```

Cursor:

```json
{
  "mcpServers": {
    "samedaydesk-compact": {
      "url": "https://agents.samedaydesk.com/mcp/compact"
    },
    "action-mcp": {
      "url": "http://127.0.0.1:8787/mcp"
    }
  }
}
```

Code CLI:

```json
{
  "mcpServers": {
    "samedaydesk-compact": {
      "type": "http",
      "url": "https://agents.samedaydesk.com/mcp/compact"
    },
    "action-mcp": {
      "type": "http",
      "url": "http://127.0.0.1:8787/mcp"
    }
  }
}
```

## Zero-key verification

No API key. `POST /mcp/compact` is the hosted 3-tool facade (`search_endpoints`, `describe_endpoint`, `call_endpoint`). `GET /try/read` returns markdown for a public page. The lab page is the wire score form.

```bash
curl -sS -X POST https://agents.samedaydesk.com/mcp/compact \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"quickstart","version":"0"}}}'

curl -sS 'https://agents.samedaydesk.com/try/read?url=https%3A%2F%2Fexample.com'
```

Open [https://neomorphic.io/lab/wire-check](https://neomorphic.io/lab/wire-check).

SameDayDesk MCP and x402 wire repair is the [diagnose API](https://samedaydesk.com/api/wire-repair/diagnose?url=https%3A%2F%2Fagents.samedaydesk.com%2Fmcp). The badge above is the [epistemedeus/mcp-wire-check](https://github.com/epistemedeus/mcp-wire-check) CI workflow. Replace the `url` query to score another public host.

## Use it

From this directory:

    node bin/gpt-action-to-mcp.mjs convert --schema action.yaml --out out --public-url https://example.com/mcp --target all
    node bin/gpt-action-to-mcp.mjs serve --manifest out/manifest.json
    node bin/gpt-action-to-mcp.mjs verify-live out

The convert command writes `manifest.json`, `server-card.json`, `ai-catalog.json`, and `SKILL.md`. `--target node` also writes `node/server.mjs`. `--target cloudflare-worker` writes `cloudflare/worker.mjs`, `wrangler.toml`, and `DEPLOY.md`. `--target vercel` writes `vercel/api/mcp.mjs` and `vercel.json`. `--target all` writes every target.

Owner API keys stay in runtime environment variables such as `UPSTREAM_HEADER_NAME`, `UPSTREAM_QUERY_NAME`, `UPSTREAM_BEARER_TOKEN`, `UPSTREAM_BASIC_USER`, and `UPSTREAM_BASIC_PASS`. The manifest records only the variable names. Set them with `wrangler secret put` or the host environment. They are not written into the MCP URL.

`--fallback-tool` adds a read-only `describe_service` tool when the document has no operations. Without that flag, an empty tool list keeps the skills-only warning.

`verify-live` boots the emitted server on `127.0.0.1` and checks discovery, the tool list, and a payment challenge when the manifest has a price. Pass `GPT_ACTION_PAY_TO` when the challenge should be built.

## What you get

- A Streamable HTTP MCP endpoint at the path of the public URL.
- `GET` or `HEAD <mcp-url>/server-card` with `Content-Type: application/mcp-server-card+json; charset=utf-8`.
- `GET /.well-known/ai-catalog.json`.
- `GET /.well-known/mcp/server-card.json` on the emitted server, with the same body as the canonical card.
- A tool for each HTTP operation, with a title and either `readOnlyHint` or `destructiveHint`.
- A `SKILL.md` file pinned by SHA-256.

Set `--price` from 0.01 USD through 349 USD when a call should return HTTP 402 until a payment is verified. The `PAYMENT-REQUIRED` header stays within 6500 bytes. Clients that speak x402 v2, including a pinned `@x402/fetch`, can read that header. Add `--mpp` with `--mpp-network` to include a Tempo MPP offer.

Pass `--conformance-receipt` with a public HTTPS URL to embed a seller-pull receipt link in the server card.

The server calls public HTTPS origins. It refuses loopback, link-local, private, documentation, benchmark `198.18.0.0/15`, and special IPv6 forms, including mapped, compatible, translated, Teredo, 6to4, and other NAT64 prefixes. Well-known NAT64 is called only when the embedded IPv4 address is public. Tunnel hostnames are refused. Redirects are refused.

Baggage on a tool call keeps only `hop` (0, 1, or 2) and `ref`.

The payment destination is read from `GPT_ACTION_PAY_TO` when the server starts. It is not written into the manifest, the skill, or the server card.

## GitHub Action

The composite action `action.yml` runs the converter in the caller workspace.

## Package

MIT license. Requires Node.js 22. The dependency pin is `yaml@2.8.3`.
