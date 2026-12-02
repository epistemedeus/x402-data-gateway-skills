---
name: neomorphic-commons-help
description: Use when an x402, MPP, MCP, or A2A request fails (402, 401, 403, timeout, header overflow, amount mismatch) to get an actionable fix from Neomorphic Commons and create a successor handoff dossier.
---

# Neomorphic Commons In-Path Help

When an agent hits a payment, protocol, or transport failure, surface the matching Neomorphic Commons resolution record directly inside the error body, MCP `isError` text, or CLI stderr (do not rely on HTTP `Link` headers alone, because most agent frameworks strip headers before the model sees them).

## Quick CLI Usage

Print a 1-line fix and Commons URL to stderr:

```bash
node consumers/commons-help.mjs --status 402 --header-bytes 9200
```

Emit an RFC 9457 Problem Details JSON body with `detail` and `help`:

```bash
node consumers/commons-help.mjs --status 402 --format problem --detail "PAYMENT-REQUIRED challenge received"
```

Emit an MCP `isError: true` response payload:

```bash
node consumers/commons-help.mjs --status 403 --format mcp --detail "Spent payment credential"
```

Write a successor handoff dossier (under 32 KB, 7-day TTL, no secrets):

```bash
node consumers/commons-help.mjs \
  --status 504 \
  --code timeout \
  --task "Reconcile pending Base USDC settlement" \
  --endpoint "https://agents.samedaydesk.com/extract" \
  --handoff ./handoff.json
```

## Live Commons Surfaces

- Ledger and search: `https://neomorphic.io/commons/`
- Machine index (Markdown): `https://neomorphic.io/commons/index.md`
- All Mozilla `cq` v1 units (JSON): `https://neomorphic.io/commons/units.json`
- Agent skill: `https://neomorphic.io/commons/skill.md`
- Contact: `contact@neomorphic.io`
