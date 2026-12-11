# Apify actors

Three standalone pay-per-event Actors. The Store launch is `ai-web-markdown-lead-extractor` only. Publish it with one `apify push` from that directory. Hold the wire auditor and the GitHub scanner from the initial Store listing.

- `ai-web-markdown-lead-extractor`: public pages to Markdown, contacts, pricing, and tech signals. $0.0015 per valid saved page on the free plan. No start fee and no dataset-item fee. An empty run charges $0 and does not succeed. This is the Store launch actor.
- `mcp-x402-wire-auditor`: MCP, x402, A2A, and ERC-8004 wire score with copy-paste fixes. $0.01 to start, $0.01 per endpoint. Held from the initial Store listing.
- `github-agent-readiness-scanner`: GitHub agent-readiness score, GPT Action manifest risk, and secret-shaped text. $0.01 to start, $0.015 per repository. Held from the initial Store listing.

Run the local smoke tests from the repository root:

```bash
node --test apify-actors/*/test/*.test.mjs
```

Each Actor also has `npm test`. The tests use local HTTP servers and do not call Apify or GitHub.
