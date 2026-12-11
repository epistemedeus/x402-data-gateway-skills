# xpaysh/awesome-x402

posted: false

pr_submitted: false

- Target repo: https://github.com/xpaysh/awesome-x402
- Base branch: `main`
- Head branch: `add-agent-rail-kit`
- File: `README.md`
- Section: `Server Frameworks & Middleware` / `Node.js/TypeScript`
- This is the awesome-x402 list with that middleware section. The snippet matches its `- [Name](url) - description` bullets.

## Markdown snippet

```markdown
- [Agent Rail Kit](https://github.com/epistemedeus/x402-data-gateway-skills/tree/b2d490368bfc2eda4dbb7f785f776f20c668924f/packages/agent-rail-kit) - Zero-dependency Node 22 middleware. Emits a SEP-2127 catalog at specVersion 0.9, an MCP server card with no specVersion, and an x402 PAYMENT-REQUIRED value held at or under 6,500 bytes. Throws RailBudgetError past that budget. Live gateway: https://agents.samedaydesk.com/mcp
```

## Pull request title

Add Agent Rail Kit under Node.js middleware

## Pull request description

Adds Agent Rail Kit to Server Frameworks & Middleware / Node.js/TypeScript.

The package has no runtime dependencies. `buildX402Challenge` refuses a `PAYMENT-REQUIRED` value over 6,500 bytes or an HTTP/1 header block of 8,192 bytes or more. A test walks 100 price and route combinations and checks both limits. Discovery paths (`/.well-known/ai-catalog.json`, `/mcp/server-card`, `/.well-known/agent-card.json`, `/.well-known/agent-registration.json`, `/openapi.json`) are unpaid.

On Dec 11, 2026, 78 of 647 decoded live `PAYMENT-REQUIRED` headers overflowed 8,192 bytes, and 198 of 648 HTTP 402 responses were header-ready.

Source: https://github.com/epistemedeus/x402-data-gateway-skills/tree/b2d490368bfc2eda4dbb7f785f776f20c668924f/packages/agent-rail-kit

Live Streamable HTTP gateway: https://agents.samedaydesk.com/mcp

Contact: contact@neomorphic.io
