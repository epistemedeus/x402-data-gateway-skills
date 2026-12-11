# appcypher/awesome-mcp-servers

posted: false

pr_submitted: false

- Target repo: https://github.com/appcypher/awesome-mcp-servers
- Base branch: `main`
- Head branch: `add-wire-conformance-doctor`
- File: `README.md`
- Section: `Development Tools` (`#development-tools`)
- Order: alphabetical. Existing bullets look like `- [name](url) - description.`

## Markdown snippet

```markdown
- [Wire Conformance Doctor](https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor) - Read-only CLI and MCP server that checks MCP, x402, MPP, A2A, and ERC-8004 wire contracts and prints an Express, Cloudflare, Vercel, or nginx patch.
```

## Pull request title

Add Wire Conformance Doctor under Development Tools

## Pull request description

One new row under Development Tools.

The doctor runs on Node.js 22 with no runtime dependencies. Checks are GET, HEAD, OPTIONS, and MCP `initialize` plus `tools/list`. It does not call target tools and does not send a payment. Exit 0 on pass, exit 1 on fail or unreachable.

Source: https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor

Contact: contact@neomorphic.io
