# MCP quickstarts

Two servers, both keyless until you opt in:

1. Remote MCP: `https://agents.samedaydesk.com/mcp`
2. Local 3-tool OpenAPI facade: `npx -y @neomorphic/x402-mcp-bridge --mode 3tool`

The facade bin is `x402-mcp-3tool`. It exposes `search_endpoints`, `describe_endpoint`, and `call_endpoint`. Dry-run is the default, so a tool call does not add a payment header. Node.js 22 or newer.

| Client | File |
| --- | --- |
| Cursor | [cursor.mcp.json](cursor.mcp.json) |
| Claude Desktop | [claude-desktop.json](claude-desktop.json) |
| Windsurf | [windsurf.mcp.json](windsurf.mcp.json) |
| Claude Code | [claude-code.mcp.json](claude-code.mcp.json) |
| OpenAI Agents SDK (TypeScript) | [openai-agents.ts](openai-agents.ts) |
| OpenAI Agents SDK (Python) | [openai-agents.py](openai-agents.py) |
| LangChain | [langchain.py](langchain.py) |

Cursor reads `.cursor/mcp.json` or `~/.cursor/mcp.json`. Claude Desktop reads `claude_desktop_config.json` in its application support directory. Windsurf reads its MCP config and uses `serverUrl` for the remote server. Restart the app after saving.

Claude Code, from the project that should see the servers:

```sh
claude mcp add --transport http --scope user samedaydesk https://agents.samedaydesk.com/mcp
claude mcp add --scope user x402-mcp-3tool -- npx -y @neomorphic/x402-mcp-bridge --mode 3tool
```

The same remote URL and facade command are in `claude-code.mcp.json` for a project `.mcp.json`.

Score the public site those clients will call:

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/wire-check@main
  with:
    url: https://example.com
    fail-below: "80"
    check-bots: "true"
```

`https://example.com` is a placeholder. The action README is [actions/wire-check](../../actions/wire-check/README.md).
