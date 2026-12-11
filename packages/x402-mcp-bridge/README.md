# x402 MCP bridge

```bash
npx -y mcp-remote https://agents.samedaydesk.com/mcp
npx -y @neomorphic/x402-mcp-bridge --mode 3tool
```

`npx -y mcp-remote` is the stdio shim for a client that does not speak Streamable HTTP. `npx -y @neomorphic/x402-mcp-bridge --mode 3tool` is the local Spend Guard facade: `search_endpoints`, `describe_endpoint`, and `call_endpoint`. Dry-run signs nothing until you opt in.

```json
{
  "mcpServers": {
    "samedaydesk": {
      "type": "streamable-http",
      "url": "https://agents.samedaydesk.com/mcp"
    },
    "x402-mcp-3tool": {
      "command": "npx",
      "args": ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"]
    }
  }
}
```

## 60 second quickstart

### 30 second copy-paste

Node.js 22 or newer. The local command is the Spend Guard facade. The remote URL is the live 3-tool compact facade and needs no API key.

```bash
npx -y @neomorphic/x402-mcp-bridge --mode 3tool
npx -y mcp-remote https://agents.samedaydesk.com/mcp/compact
```

Claude Desktop reads `claude_desktop_config.json`. Quit the app fully, then open it again.

```json
{
  "mcpServers": {
    "samedaydesk-compact": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://agents.samedaydesk.com/mcp/compact"]
    },
    "x402-mcp-3tool": {
      "command": "npx",
      "args": ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"]
    }
  }
}
```

Cursor reads `.cursor/mcp.json` in the project directory.

```json
{
  "mcpServers": {
    "samedaydesk-compact": {
      "url": "https://agents.samedaydesk.com/mcp/compact"
    },
    "x402-mcp-3tool": {
      "command": "npx",
      "args": ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"]
    }
  }
}
```

Claude Code reads `.mcp.json` in the project directory.

```json
{
  "mcpServers": {
    "samedaydesk-compact": {
      "type": "http",
      "url": "https://agents.samedaydesk.com/mcp/compact"
    },
    "x402-mcp-3tool": {
      "command": "npx",
      "args": ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"]
    }
  }
}
```

### Zero-key verification

These calls send no API key. `POST /mcp/compact` answers as `x402-mcp-3tool` with `search_endpoints`, `describe_endpoint`, and `call_endpoint`. `GET /try/read` returns markdown for a public page. The lab page scores any public URL.

```bash
curl -sS -X POST https://agents.samedaydesk.com/mcp/compact \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"quickstart","version":"0"}}}'

curl -sS 'https://agents.samedaydesk.com/try/read?url=https%3A%2F%2Fexample.com'
```

Open [https://neomorphic.io/lab/wire-check](https://neomorphic.io/lab/wire-check).

[![mcp-wire-check CI](https://github.com/epistemedeus/mcp-wire-check/actions/workflows/test.yml/badge.svg)](https://github.com/epistemedeus/mcp-wire-check/actions/workflows/test.yml)

That badge is the [epistemedeus/mcp-wire-check](https://github.com/epistemedeus/mcp-wire-check) test workflow. SameDayDesk MCP and x402 wire repair is the [diagnose API](https://samedaydesk.com/api/wire-repair/diagnose?url=https%3A%2F%2Fagents.samedaydesk.com%2Fmcp). Replace the `url` query to score another public host.

You need Node.js 22 or newer. From a checkout of this repository:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --help
```

### Windows

In PowerShell, print a script that merges the Claude Desktop config and run it:

```powershell
node packages\x402-mcp-bridge\bin\x402-mcp-bridge.mjs --print-windows-powershell | powershell -NoProfile -
```

That writes `%APPDATA%\Claude\claude_desktop_config.json`. Quit Claude Desktop fully, then open it again.

### macOS

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --install-claude
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --install-cursor
```

Claude Desktop reads `~/Library/Application Support/Claude/claude_desktop_config.json`. Cursor reads `.cursor/mcp.json` in the project directory. Restart the app after the file changes.

### Linux

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --install-claude
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --install-cursor
```

Claude Desktop reads `~/.config/Claude/claude_desktop_config.json`. Cursor reads `.cursor/mcp.json`. Restart the app after the file changes.

Windsurf accepts the same `mcpServers` entry in its MCP config. Copy the `x402-mcp-bridge` block from `.cursor/mcp.json`.

## Dry-run

Dry-run is the default when `X402_SIGNER_FILE` and `X402_SIGNER_CMD` are unset. A tool call performs the unpaid request, parses the HTTP 402 challenge, and returns the asset, network, amount, USD price, and payee. Nothing is signed and nothing is spent.

Force dry-run even when a signer is configured:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --preset samedaydesk --dry-run
```

## Budget caps

Caps are USD. A USDC amount with 6 decimals converts to USD before the check. If the quote has no USD price, the bridge refuses to sign.

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --pay \
  --max-per-call-usd 0.05 \
  --max-daily-usd 1 \
  --max-session-usd 0.25 \
  --allow-hosts agents.samedaydesk.com \
  --allow-recipients 0x1111111111111111111111111111111111111111
```

`--allow-hosts` replaces the default host list. Without it, payment is limited to hosts named by the loaded catalog, or by the OpenAPI `servers` entry in 3-tool mode. A host outside that list never receives a payment header. `--allow-recipients` limits the payee. Omit it to allow any payee the quote names. `--max-session-usd` is the in-memory total for this process. The daily total survives restarts. A session total does not.

The daily total is stored in `~/.x402-mcp-bridge/budget.json`. Set `X402_BRIDGE_HOME` to move that directory. Quotes and settlements are appended to `~/.x402-mcp-bridge/receipts.ndjson`. Receipts keep the tool, host, path, asset, network, amount, USD price, and payee. They omit request arguments, response bodies, and signer output.

## Signer

Do not pass a private key on the command line. The process exits if it sees one.

`X402_SIGNER_FILE` is an ES module that exports `signPayment(quote)`. Return `{ headers: { "PAYMENT-SIGNATURE": "<credential>" } }` for x402, or `{ headers: { "Payment-Authorization": "<credential>" } }` for MPP. A signer may instead return `{ x402Version, payload }` and the bridge encodes that payload with `@x402/fetch`. The quote includes `offer` (asset, network, amount, payTo, priceUsd), `challenge` (the raw header), and the decoded challenge. Read any key inside that module from the environment. The bridge does not accept the key itself. The official decoder runs inside Spend Guard, and the signer runs only after the host, payee, and USD caps pass.

`X402_SIGNER_CMD` is an executable path, not a shell line. It reads the quote JSON on stdin and writes the same headers JSON on stdout.

Pass `--pay` when you want settlement. With a signer set and without `--dry-run`, settlement is on.

Optional local HTTP, bound to the loopback interface:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --http 8787
```

Clients POST JSON-RPC to `/mcp` on the loopback interface at that port. The HTTP server uses the SDK streamable HTTP transport and accepts an `Accept` header of `application/json`, `text/event-stream`, or both.

## Three tools

`x402-mcp-3tool` loads one OpenAPI 3.x document and exposes exactly three tools:

1. `search_endpoints` finds operations by query, method, and tag.
2. `describe_endpoint` returns the parameter schema, JSON body, payment headers, and an example call.
3. `call_endpoint` calls that operation. The URL is built only from the spec server and the declared path. Path parameters cannot leave that host. Redirects are not followed.

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-3tool.mjs --openapi ./openapi.json --dry-run
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --mode 3tool --openapi https://agents.samedaydesk.com/openapi.json
```

With no `--openapi`, the command fetches `https://agents.samedaydesk.com/openapi.json`. If that fetch fails, it uses the bundled snapshot and prints a warning. An explicit file or URL that fails does not fall back.

`/try` routes are keyless and are never signed. `X-Credits-Token`, or the `SAMEDAYDESK_CREDITS_TOKEN` environment variable, is sent as a credit header and also skips the wallet. Any other HTTP 402 is quoted in dry-run. `--pay` settles it only after Spend Guard reserves the cap.

## Preset catalogs

| Preset | What it loads | Sources |
| --- | --- | --- |
| `samedaydesk` | Live paid SameDayDesk tools. This is the default. | `https://agents.samedaydesk.com/.well-known/x402` and `https://agents.samedaydesk.com/openapi.json` |
| `neomorphic` | Free protocol and wire tools from the commons MCP server, plus fix bundles when that URL returns JSON. | `https://api.neomorphic.io/commons/mcp` and `https://neomorphic.io/api/lab/v1/fix-bundles` |
| `custom` | Any x402 well-known document, Tempo MPP OpenAPI file, or OpenAPI 3.1 document. | One or more `--catalog <url>` values |

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --preset custom --catalog https://example.com/.well-known/x402
```

Cached paid responses are keyed by URL, schema digest, media type, and `--byte-ceiling` (default 1048576). A different schema digest is a cache miss. Each read returns a new byte copy.

## Tests

```bash
node --test packages/x402-mcp-bridge/test/*.test.mjs
```
