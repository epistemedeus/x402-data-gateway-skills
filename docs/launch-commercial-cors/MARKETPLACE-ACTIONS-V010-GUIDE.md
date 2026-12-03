# Marketplace actions v0.1.0 guide

posted: false

Contact: contact@neomorphic.io

`live_production` below is the Marketplace tag this run read on 2026-12-03. `file_on_main` and pending pull request figures stay in [the launch kit](COMMERCIAL-CORS-LAUNCH-KIT.md). They are not these listings. The checker in this tree is 0.2.0. This tree is not the published Marketplace tag.

Count unpaid probes as agent traffic. Do not count them as customer revenue. Probes for this note sent `X-Pilot-QA: 1`.

## live_production

Each listing returned HTTP 200. `latestRelease.tagName` was `v0.1.0`.

- https://github.com/marketplace/actions/x402-cors-and-tags-check
- https://github.com/marketplace/actions/a2a-card-lint
- https://github.com/marketplace/actions/mcp-wire-check

Paste one workflow per check. Each fence is 10 lines. Point the `uses` line at the published tag, not at this tree.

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

Replace `https://example.com` with a route you own. Then read https://samedaydesk.com/start.md.

## file_on_main and pending PR

Pending pull request numbers, the 60-endpoint benchmark, and neomorphic-io#577 are recorded in [the launch kit](COMMERCIAL-CORS-LAUNCH-KIT.md). Do not paste those figures into a Marketplace listing. The v0.1.0 tags above are the live actions.

posted: false

Contact: contact@neomorphic.io
