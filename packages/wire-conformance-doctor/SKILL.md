---
name: wire-conformance-doctor
description: Diagnose MCP, x402, MPP, A2A, and ERC-8004 wire contracts and print a drop-in patch. Use before a client depends on a server card, an AI catalog, an HTTP 402 challenge, an MPP offer, an agent card, or an ERC-8004 registration document.
license: MIT
compatibility: Requires Node.js 22 or newer. No runtime dependencies. Probes are read-only.
metadata:
  author: neomorphic
  version: "1.0.0"
---

# Check an agent wire

Use the zero-dependency CLI in `packages/wire-conformance-doctor`. Do not pay, sign, attach a wallet, or call a target tool. The command exit code is the result: 0 has no hard failure, 1 has a failed check or an unreachable host, and 2 means the arguments are not usable.

## Run

From a checkout of `epistemedeus/x402-data-gateway-skills`:

```bash
node packages/wire-conformance-doctor/bin/wire-conformance-doctor.mjs check https://example.invalid/mcp --protocols mcp,x402,mpp,a2a,erc8004 --format json
```

`https://example.invalid/mcp` is a placeholder. Pass the real URL. Add `--allow-loopback` only for `127.0.0.1` or `::1` on a machine you control.

Print a patch for the failure codes you want to repair:

```bash
node packages/wire-conformance-doctor/bin/wire-conformance-doctor.mjs patch --framework express --codes sep2127_missing_ai_catalog
```

Frameworks: `express`, `hono`, `fastify`, `nextjs`, `cloudflare`, `vercel`, `nginx`.

Run the same checks over MCP:

```bash
node packages/wire-conformance-doctor/bin/wire-conformance-doctor.mjs mcp --stdio
```

Tools are `check_agent_wire`, `generate_wire_patch`, and `verify_receipt_hash`. Each tool has `readOnlyHint: true` and `destructiveHint: false`.

## Rules

1. AI catalog `specVersion` is `0.9`. `host.displayName` is required. Each entry has `identifier`, `type`, and exactly one of `url` or `data`.
2. Server cards omit `specVersion`. Responses use `charset=utf-8`, a quoted SHA-256 `ETag`, `HEAD` 200, `OPTIONS` 204, and `304` for `If-None-Match`.
3. Every MCP tool sets `readOnlyHint` and `destructiveHint` to opposite booleans.
4. `PAYMENT-REQUIRED` stays at or under 6500 bytes. Above 8192 bytes, or a header block above 8192 bytes, fails. 6501 through 8192 is a warning when the rest of the check passes. Include `extensions.bazaar` and expose `payment-required`.
5. MPP challenges use `WWW-Authenticate: Payment`, expose `WWW-Authenticate` and `Payment-Receipt`, and publish OpenAPI 3.1 `x-payment-info.offers`.
6. Agent cards include `name`, `url` or `supportedInterfaces`, and `skills`.
7. ERC-8004 registration documents use `eip-8004#registration-v1` and a `registrations` array. `X-ERC8004-Response-Hash` is Keccak-256 of the raw body when the header is present. Reject an all-zero hash.

The receipt hash is Keccak-256 of the canonical receipt bytes. The hash stays outside the receipt. `sellerPull` is true. `nonzero` and `settlementBacked` are false.

## Contact

contact@neomorphic.io
