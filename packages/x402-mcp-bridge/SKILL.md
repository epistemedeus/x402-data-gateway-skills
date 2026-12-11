---
name: x402-mcp-bridge
description: Run the local x402 and MPP bridge for Claude Desktop, Cursor, and Windsurf. Use when an agent should list live paid tools, preview an HTTP 402 quote with no spend, call an OpenAPI document through three MCP tools, or install the stdio MCP config on Windows, macOS, or Linux. Dry-run is the default. Do not put a private key on the command line.
license: MIT
compatibility: Requires Node.js 22 or newer. Uses the pinned MCP SDK, @x402/fetch, and mppx packages. Dry-run sends the unpaid request only.
metadata:
  author: neomorphic
  version: "0.2.0"
  category: integrations
---

# Bridge desktop agents to paid x402 APIs

Use `packages/x402-mcp-bridge` in `epistemedeus/x402-data-gateway-skills`. The command speaks MCP over stdio. Claude Desktop, Cursor, and Windsurf launch it from a config block. It does not take a private key as an argument.

## Preview a price

From a checkout:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --preset samedaydesk --dry-run
```

Dry-run is already the default when `X402_SIGNER_FILE` and `X402_SIGNER_CMD` are unset. A tool call returns the live asset, network, amount, USD price, and payee. It does not sign and it does not send a payment header.

Presets:

| Preset | Sources |
| --- | --- |
| `samedaydesk` | `https://agents.samedaydesk.com/.well-known/x402` and `https://agents.samedaydesk.com/openapi.json` |
| `neomorphic` | `https://api.neomorphic.io/commons/mcp` and `https://neomorphic.io/api/lab/v1/fix-bundles` |
| `custom` | `--catalog` pointing at an x402 document, an MPP OpenAPI file, or an OpenAPI 3.1 document |

## Install

Windows PowerShell:

```powershell
node packages\x402-mcp-bridge\bin\x402-mcp-bridge.mjs --print-windows-powershell
```

The script merges `%APPDATA%\Claude\claude_desktop_config.json`.

macOS writes `~/Library/Application Support/Claude/claude_desktop_config.json`:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --install-claude
```

Cursor, in the project directory, writes `.cursor/mcp.json`:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --install-cursor
```

Linux uses `~/.config/Claude/claude_desktop_config.json` for the same `--install-claude` command. Restart the desktop app after the file changes.

## Pay only with a cap

Set `X402_SIGNER_FILE` to an ES module that exports `signPayment(quote)` and returns `{ headers: { "PAYMENT-SIGNATURE": "<credential>" } }`. Keep the key inside that module. Then:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-bridge.mjs --pay --max-per-call-usd 0.05 --max-daily-usd 1 --allow-hosts agents.samedaydesk.com
```

The cap is reserved before the signer runs. A quote over the per-call cap, the session cap, or the daily cap never gets a payment header. `--allow-recipients` rejects a payee that is not on the list. Receipts land in `~/.x402-mcp-bridge/receipts.ndjson` without request arguments or response bodies.

## Three tools

For one OpenAPI document instead of a paid-tool catalog:

```bash
node packages/x402-mcp-bridge/bin/x402-mcp-3tool.mjs --openapi ./openapi.json --dry-run
```

The server name is `x402-mcp-3tool`. The tools are `search_endpoints`, `describe_endpoint`, and `call_endpoint`. `/try` routes and `X-Credits-Token` or `SAMEDAYDESK_CREDITS_TOKEN` do not use a wallet. `call_endpoint` builds the URL from the spec server only.

## Boundaries

Do not pass `--private-key`, a seed phrase, or a raw hex key. The process exits. Do not treat a dry-run quote as a receipt of settlement. A cached body is a copy of a prior paid response for the same URL and schema digest, not a new settlement.
