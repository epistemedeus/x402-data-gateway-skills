# OpenAPI action to MCP

Convert an OpenAPI action document into a Streamable HTTP MCP server. The converter is free.

Contact: contact@neomorphic.io

## Use it

From this directory:

    node bin/gpt-action-to-mcp.mjs convert --schema action.yaml --out out --public-url https://example.com/mcp
    node bin/gpt-action-to-mcp.mjs serve --manifest out/manifest.json

The convert command writes `manifest.json`, `server-card.json`, `ai-catalog.json`, and `SKILL.md`.

## What you get

- A Streamable HTTP MCP endpoint at the path of the public URL.
- `GET <mcp-url>/server-card` with `Content-Type: application/mcp-server-card+json`.
- `GET /.well-known/ai-catalog.json`.
- A tool for each HTTP operation, with a title and either `readOnlyHint` or `destructiveHint`.
- A `SKILL.md` file pinned by SHA-256.

Set `--price` from 0.01 USD through 349 USD when a call should return HTTP 402 until a payment is verified. The `PAYMENT-REQUIRED` header stays within 6500 bytes. Clients that speak x402 v2, including a pinned `@x402/fetch`, can read that header. Add `--mpp` with `--mpp-network` to include a Tempo MPP offer.

Pass `--conformance-receipt` with a public HTTPS URL to embed a seller-pull receipt link in the server card.

The server calls public HTTPS origins. It refuses loopback, link-local, private, documentation, benchmark `198.18.0.0/15`, and special IPv6 forms, including mapped, compatible, translated, Teredo, and other NAT64 prefixes. Well-known NAT64 and 6to4 are called only when the embedded IPv4 address is public. Tunnel hostnames are refused. Redirects are refused.

Baggage on a tool call keeps only `hop` (0, 1, or 2) and `ref`.

The payment destination is read from `GPT_ACTION_PAY_TO` when the server starts. It is not written into the manifest, the skill, or the server card.

## GitHub Action

The composite action `action.yml` runs the converter in the caller workspace.

## Package

MIT license. Requires Node.js 22. The dependency pin is `yaml@2.8.3`.
