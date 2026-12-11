# Apify actors

Three standalone pay-per-event Actors. `ai-web-markdown-lead-extractor` is the public Store actor. `mcp-x402-wire-auditor` uses the same zero-start pricing and is ready for one `apify push` from that directory. Hold the GitHub scanner until that push is requested.

- `ai-web-markdown-lead-extractor`: public pages to Markdown, contacts, pricing, and tech signals. $0.0015 per valid saved page on the free plan. No start fee and no dataset-item fee. An empty run charges $0 and does not succeed. This is the Store launch actor.
- `mcp-x402-wire-auditor`: MCP, x402, A2A, and ERC-8004 wire score, a SameDayDesk repair tier, and a shareable badge. $0.005 per audited host. No start fee and no dataset-item fee. An empty run charges $0 and does not succeed.
- `github-agent-readiness-scanner`: GitHub agent-readiness score, GPT Action manifest risk, and secret-shaped text. $0.01 to start, $0.015 per repository. Held from the initial Store listing.

Run the local smoke tests from the repository root:

```bash
node --test apify-actors/*/test/*.test.mjs
```

Each Actor also has `npm test`. The tests use local HTTP servers and do not call Apify or GitHub.
