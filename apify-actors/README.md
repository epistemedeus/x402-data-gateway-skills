# Apify actors

Three standalone pay-per-event Actors. Publish each directory with one `apify push` from that directory.

- `ai-web-markdown-lead-extractor`: public pages to Markdown, contacts, pricing, and tech signals. $0.005 to start, $0.002 per page.
- `mcp-x402-wire-auditor`: MCP, x402, A2A, and ERC-8004 wire score with copy-paste fixes. $0.01 to start, $0.01 per endpoint.
- `github-agent-readiness-scanner`: GitHub agent-readiness score, GPT Action manifest risk, and secret-shaped text. $0.01 to start, $0.015 per repository.

Run the local smoke tests from the repository root:

```bash
node --test apify-actors/*/test/*.test.mjs
```

Each Actor also has `npm test`. The tests use local HTTP servers and do not call Apify or GitHub.
