# MCP and x402 migration cookbook

Five engineering guides for the searches developers and coding agents run in late 2026. License: [CC0 1.0](LICENSE-CC0) or [MIT](LICENSE-MIT).

`context7.json` indexes this directory for Context7 `/api/v2/add`.

| Guide | Question it answers |
| --- | --- |
| [01. Custom GPT Actions to remote MCP](01-chatgpt-custom-gpt-actions-to-remote-mcp.md) | `U+202A`, `Command MCP Server detected`, `The latest scan did not complete`, `ChatGPT blocked this call before it reached your computer`, `readOnlyHint` |
| [02. x402 8192-byte header and CORS](02-x402-8192b-header-overflow-and-cors-fix.md) | nginx and Cloudflare 502, `PAYMENT-REQUIRED` at most 6,500 bytes, `Access-Control-Expose-Headers` |
| [03. SEP-2127 server card and ai-catalog](03-sep-2127-server-card-and-ai-catalog-migration.md) | `/server-card`, `/.well-known/ai-catalog.json` at specVersion `0.9` and `1.0`, quoted SHA-256 `ETag` and HTTP 304 |
| [04. Stripe metadata and agent attribution](04-stripe-checkout-metadata-non-cascade-and-agent-attribution.md) | `payment_intent_data` and `subscription_data` metadata, both RFC 9421 `Signature-Agent` forms, nine bot CIDR and SAIL feeds |
| [05. ERC-8004 Keccak-256 response hash](05-erc8004-agent-registration-and-keccak256-response-hash.md) | Keccak-256 `0x01` versus SHA3-256 `0x06`, `X-ERC8004-Response-Hash`, six `ValidationRegistryUpgradeable` selectors |

Counts cited in the guides are the 11 December 2026 measurements in [../agent-protocol-wire-benchmarks-2026/](../agent-protocol-wire-benchmarks-2026/).

Lab: <https://neomorphic.io/lab/>. Companion notes: <https://samedaydesk.com/>.

```bash
node open-data/agent-protocol-wire-benchmarks-2026/scripts/validate-dataset.mjs
```
