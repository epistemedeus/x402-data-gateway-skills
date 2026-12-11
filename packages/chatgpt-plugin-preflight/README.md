# ChatGPT plugin preflight

Check a plugin manifest and a remote MCP server before you submit it.

You get a cleaned manifest, a remote HTTPS scaffold when a local command is still configured, a reachability and OAuth discovery check, tool safety annotations, and a SARIF 2.1.0 report.

Free. MIT OR CC0-1.0.

Contact: contact@neomorphic.io

## Requirements

Node.js 22 or newer. The package has no runtime dependencies.

## Commands

```
node bin/chatgpt-plugin-preflight.mjs check <manifest-or-url> [--remote <url>] [--json out.json] [--sarif out.sarif.json]
node bin/chatgpt-plugin-preflight.mjs fix <manifest> [--write]
node bin/chatgpt-plugin-preflight.mjs scan-remote <url> [--json out.json] [--sarif out.sarif.json]
node bin/chatgpt-plugin-preflight.mjs benchmark
node bin/chatgpt-plugin-preflight.mjs sarif <report.json> [--out out.sarif.json]
```

`check` reads a local JSON manifest, or an https URL whose path ends in `.json` or contains `manifest`. Other https URLs are probed as remote MCP endpoints. `fix --write` replaces the file with the cleaned manifest and prints every removed code point.

## What the check covers

- Invisible bidi, zero-width, and control characters in names, descriptions, and other manifest strings
- Local command and stdio MCP configs, with Node.js 22, Cloudflare Worker, and Vercel scaffolds
- TLS, redirect rejection, GET, HEAD, OPTIONS, and MCP `initialize` plus `tools/list`
- OAuth protected-resource discovery when the server returns 401
- `readOnlyHint`, `destructiveHint`, `idempotentHint`, and `openWorldHint`
- AI catalog `specVersion` `0.9` and `1.0` on read, and `0.9` on generated scaffolds
- MCP server cards omit `specVersion`

Probes are read-only. POST is used only for MCP `initialize` and `tools/list`. Redirects are not followed. One host is probed once.

## GitHub Action

`action.yml` is a composite action. It checks the manifest input and, when `remote_url` is set, probes that MCP URL. It writes SARIF 2.1.0 and JSON. The runner needs Node.js 22 or newer.

## Benchmark

`node scripts/run-benchmark.mjs` harvests Dec 11 MCP registry hosts and writes an anonymized scorecard to `data/dec11-chatgpt-preflight-benchmark.json`. `node scripts/verify.mjs` checks the file seals, the report schemas, and the funnel totals.
