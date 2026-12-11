# Wire conformance doctor

Diagnose MCP, x402, MPP, A2A, and ERC-8004 wire contracts from a local CLI, a read-only MCP server, or a GitHub Action. The doctor prints failure codes, a seller-pull receipt, an out-of-body Keccak-256 hash, and a drop-in patch.

Node.js 22 or newer. No runtime dependencies.

## Check

From this directory:

```bash
node bin/wire-conformance-doctor.mjs check https://example.invalid/mcp --protocols mcp,x402,mpp,a2a,erc8004 --format json
```

`--format` is `json`, `sarif`, or `text`. `--allow-loopback` permits `http://127.0.0.1` and `http://[::1]` for a local server. Private, link-local, CGNAT, 6to4, and Teredo addresses stay blocked.

Exit 0 when the verdict is pass. Exit 0 for warn unless `--fail-on warn`. Exit 1 for fail or unreachable. Exit 2 when the arguments are not usable.

## What a pass requires

- `/.well-known/ai-catalog.json` uses `specVersion` `0.9`, `host.displayName`, and entries with `identifier`, `type`, and exactly one of `url` or `data`.
- `/mcp/server-card` and `/.well-known/mcp/server-card.json` omit `specVersion`, use `application/mcp-server-card+json; charset=utf-8`, and send a quoted SHA-256 `ETag`. `HEAD` is 200, `OPTIONS` is 204, and `If-None-Match` returns 304.
- MCP `initialize` and `tools/list` succeed. Every tool sets boolean `readOnlyHint` and `destructiveHint` to opposite values.
- HTTP 402 `PAYMENT-REQUIRED` is valid base64 JSON or raw JSON, includes `extensions.bazaar`, stays at or under 6500 bytes, and the header block stays at or under 8192 bytes. `Access-Control-Expose-Headers` lists `payment-required`.
- MPP responses send `WWW-Authenticate: Payment`, expose `WWW-Authenticate` and `Payment-Receipt`, and publish OpenAPI 3.1 `x-payment-info.offers`.
- `/.well-known/agent-card.json` has `name`, `url` or `supportedInterfaces`, and `skills`.
- `/.well-known/agent-registration.json` uses `eip-8004#registration-v1` and a `registrations` array. An `X-ERC8004-Response-Hash` header, when present, is Keccak-256 of the raw body. All-zero hashes are rejected.

A `PAYMENT-REQUIRED` value from 6501 through 8192 bytes is a warning when the rest of the x402 check passes.

## Patch

```bash
node bin/wire-conformance-doctor.mjs patch --framework express --codes sep2127_missing_ai_catalog,cors_missing_payment_required
```

Frameworks: `express`, `hono`, `fastify`, `nextjs`, `cloudflare`, `vercel`, `nginx`.

Replace example hosts, payee, amount, and network with the server's own terms. The samples keep `PAYMENT-REQUIRED` at or under 6500 bytes.

## MCP server

```bash
node bin/wire-conformance-doctor.mjs mcp --stdio
node bin/wire-conformance-doctor.mjs mcp --http --port 8080
```

Tools: `check_agent_wire`, `generate_wire_patch`, `verify_receipt_hash`. Each tool sets `readOnlyHint` to true and `destructiveHint` to false. The HTTP server also serves `/mcp/server-card`, `/.well-known/mcp/server-card.json`, and `/.well-known/ai-catalog.json`.

Checks sent to a target are `GET`, `HEAD`, `OPTIONS`, and MCP `initialize` plus `tools/list`. The doctor does not call target tools and does not send a payment.

## Receipt

`responseHash` is Keccak-256 (domain byte `0x01`, not NIST SHA3-256) of the canonical UTF-8 JSON bytes. The hash is returned beside the receipt. The receipt body does not include `responseHash`. `sellerPull` is true. `nonzero` and `settlementBacked` are false.

## GitHub Action

```yaml
permissions:
  contents: read
  security-events: write
jobs:
  wire:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./packages/wire-conformance-doctor
        with:
          url: https://example.invalid/mcp
          protocols: mcp,x402
          fail-on: fail
          sarif-out: wire-conformance.sarif
      - uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: wire-conformance.sarif
```

The action runs the Node.js 22 CLI and writes SARIF 2.1.0 plus a summary JSON file.

## Contact

contact@neomorphic.io
