# Commercial CORS launch kit

posted: false

Contact: contact@neomorphic.io

This kit is not posted. It does not change ein.llc or samedaydesk.com checkout or prices. Count unpaid probes as agent traffic. Do not count them as customer revenue. Every probe in this run sent `X-Pilot-QA: 1`.

`live_production` is an unpaid read of a public URL on 2026-12-03. `file_on_main` is a file in this repository. A pending pull request is not live. A figure keeps the lane of the place it was read.

The browser check in this tree is x402-cors-and-tags-check 0.2.0, research method x-twitter-agentic-research v1.7. The live Marketplace tag is v0.1.0. This tree is not the published Marketplace tag. Copy-paste workflows are in [the Marketplace guide](MARKETPLACE-ACTIONS-V010-GUIDE.md). The start note is https://samedaydesk.com/start.md.

## live_production

User-Agent on these reads: `x402-cors-and-tags-check/0.2.0 (unpaid lint; contact@neomorphic.io)`.

### Pilot WebMCP, 3/3

This run confirmed three live Pilot WebMCP surfaces. Each returned HTTP 200.

| Surface | What this run read |
| --- | --- |
| https://neomorphic.io/lab/ | HTML contains an inline script that returns unless `modelContext` is present and `registerTool` is a function. |
| https://ein.llc/agents/capabilities | HTML loads `/_astro/capabilities.astro_astro_type_script_index_0_lang.4yJkA6m3.js`. That script returned HTTP 200 and registers tools on `document.modelContext`. |
| https://samedaydesk.com/webmcp/samedaydesk.mjs | `text/javascript` exports `registerSameDayDeskWebMcp`, which returns unless `modelContext` is present. |

Coordinator claim in this lane: 1/89 = 1.1% real third-party. This run did not re-fetch a set of 89 third-party pages, so that ratio stays a labeled claim.

### Marketplace listings, 3/3

Each listing returned HTTP 200. `latestRelease.tagName` was `v0.1.0` on each page.

- https://github.com/marketplace/actions/x402-cors-and-tags-check
- https://github.com/marketplace/actions/a2a-card-lint
- https://github.com/marketplace/actions/mcp-wire-check

Published repositories: `epistemedeus/x402-cors-and-tags-check`, `epistemedeus/a2a-card-lint`, and `epistemedeus/mcp-wire-check`. Checker version in this tree: 0.2.0. This tree is not the published Marketplace tag.

```yaml
name: CORS check
on: [pull_request]
permissions:
  contents: read
jobs:
  cors:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/x402-cors-and-tags-check@v0.1.0
        with: { urls: https://example.com/your-402 }
```

```yaml
name: A2A card lint
on: [pull_request]
permissions:
  contents: read
jobs:
  a2a:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/a2a-card-lint@v0.1.0
        with: { url: https://example.com }
```

```yaml
name: MCP wire check
on: [pull_request]
permissions:
  contents: read
jobs:
  mcp:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/mcp-wire-check@v0.1.0
        with: { url: https://example.com/mcp }
```

Replace `https://example.com` with a route you own. The start note is https://samedaydesk.com/start.md.

### Official MCP Registry

Search reads returned HTTP 200. Each named server had official status `active`.

| Name | Version this run treated as latest | isLatest |
| --- | --- | --- |
| io.github.epistemedeus/neomorphic-commons | 1.0.0, publishedAt 2026-12-03T10:41:42.619366Z | true |
| com.samedaydesk/task-evidence | 1.2.0 | true |
| io.github.epistemedeus/ein-llc | 2026.11.24 | true |

Search URLs:

- https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.epistemedeus/neomorphic-commons
- https://registry.modelcontextprotocol.io/v0.1/servers?search=com.samedaydesk/task-evidence
- https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.epistemedeus/ein-llc

### EXP-013, 254 targets on the web and the API

This run did not find the string EXP-013 in the page or the API body. The coordinator label for this live 254-target read is EXP-013.

https://neomorphic.io/lab/conformance-index/ returned HTTP 200. The visible text says 254 targets dated 2026-12-03: 50 PASS, 95 WARN, 109 FAIL. Artifact 2026-12-03-v3.

https://api.neomorphic.io/api/lab/v1/conformance-index returned HTTP 200. `totals.measured` is 254. `generatedAt` is 2026-12-03T06:15:59Z. `artifact` is 2026-12-03-v3.

### Commons, 305 records

https://neomorphic.io/commons/units.json returned HTTP 200. Body 1096777 bytes. `data` length 305. SHA-256 `5ae8cbe7b0a2e7bdcf73304e0b9fd652a39eed52ec6d37dc4c4e1eeecb93a098`.

### Gateway #306

Unpaid GET of the query-complete seller URL returned HTTP 402. OPTIONS returned HTTP 204. `Access-Control-Allow-Origin` is `*`. `Access-Control-Expose-Headers` names `PAYMENT-REQUIRED`. `extensions.bazaar.info` and `extensions.bazaar.schema` are objects. `resource.tags` count is 5. The `PAYMENT-REQUIRED` value is 4616 bytes. The reconstructed line is 4636 bytes, which is at or under the 6500 byte safe budget. OPTIONS `Access-Control-Allow-Headers` includes `payment-signature`. OPTIONS `Access-Control-Allow-Methods` includes `GET`. Amounts and payee values are omitted.

https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com&requireBazaar=true&requiredPaths=decision%2Coffers&route=%2Fcommerce%2Fpayment-offer-preflight

### Telemetry

https://api.neomorphic.io/api/lab/v1/telemetry/summary returned HTTP 200. `generatedAt` is 2026-12-03T11:24:29.484Z. `coverage.storage` is `disk-daily-rollup`. `coverage.continuousHistory` is true.

## file_on_main and pending PR

These items are not `live_production`.

Open pull request 73 is webmcp-lint v2.0. It is not merged. https://github.com/epistemedeus/x402-data-gateway-skills/pull/73

Open pull request 74 is the 60-endpoint commercial CORS benchmark. This run read the pull request text and did not re-probe the 60 endpoints. The pull request reports, dated 2026-12-03: 42/60 = 70.0% silent expose fail, 16/60 = 26.7% cross-origin browser readable, and 8/8 = 100% across Massive, Apify, Bitrefill, CoinGecko, and Brave Search. https://github.com/epistemedeus/x402-data-gateway-skills/pull/74

Coordinator claim: neomorphic-io#577 holds a 386-target index and 330 Commons. This run requested the GitHub API for epistemedeus/neomorphic-io pull 577 and received Not Found. Those two figures stay in this lane. They are not the live Commons count of 305 and not the live API count of 254.

`file_on_main` at `80eeacea3d2f06d1c99a570f80052bc2c97f4700`: [conformance-index/index-2026-12-03-v4.json](../../conformance-index/index-2026-12-03-v4.json) has 386 results. Its `units_catalog.records` is 305. That file is not a live response.

posted: false

Contact: contact@neomorphic.io
