# punkpeye/awesome-mcp-servers

posted: false

pr_submitted: false

- Target repo: https://github.com/punkpeye/awesome-mcp-servers
- Base branch: `main`
- Head branch: `add-wire-conformance-doctor`
- File: `README.md`
- Section: `Server Implementations` / `Developer Tools` (`#developer-tools`)
- Order: alphabetical by server name, under W

## Open this only after the backlink exists

That repo's `CONTRIBUTING.md` refuses a merge until the PR description notes a backlink to a listing on https://glama.ai/mcp/servers. The backlink has to live on the project site or in the package `README.md`.

`https://agents.samedaydesk.com/.well-known/glama.json` is HTTP 200 and names `contact@samedaydesk.com`. It does not contain a listing URL. This packet does not invent one. Add the real listing URL to `packages/wire-conformance-doctor/README.md`, then open the PR and paste that URL in the description below.

The server in this snippet is the installable doctor (CLI plus a local MCP server). A remote-only URL belongs in `punkpeye/awesome-remote-mcp-servers`, which is the split their contributing guide describes.

## Markdown snippet

```markdown
- [Wire Conformance Doctor](https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor) - Read-only MCP server and CLI that checks MCP, x402, MPP, A2A, and ERC-8004 wires, then prints a drop-in patch. It does not send a payment or call a target tool.
```

## Pull request title

Add Wire Conformance Doctor

## Pull request description

Adds Wire Conformance Doctor under Developer Tools.

The server is a local CLI and stdio/HTTP MCP server. Node.js 22, no runtime dependencies. `check` probes a URL with GET, HEAD, OPTIONS, MCP `initialize`, and `tools/list`. `patch` prints Express, Hono, Fastify, Next, Cloudflare, Vercel, or nginx for the failure codes it reports.

Source: https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor

Glama listing backlink: PASTE THE LISTING URL HERE
