# Apify actors

Three standalone pay-per-event Actors. Each one charges a single event, with no start fee and no dataset-item fee. An empty run charges $0 and does not succeed. Publish an actor with one `apify push` from its directory. This tree does not run that push.

- `ai-web-markdown-lead-extractor`: public pages to Markdown, contacts, pricing, and tech signals. $0.0015 per valid saved page on the free plan. No start fee and no dataset-item fee. An empty run charges $0 and does not succeed. This is the Store launch actor.
- `mcp-x402-wire-auditor`: MCP, x402, A2A, and ERC-8004 wire score, a SameDayDesk repair tier, and a shareable badge. $0.005 per audited host. No start fee and no dataset-item fee. An empty run charges $0 and does not succeed.
- `github-agent-readiness-scanner`: GitHub agent-readiness score for AGENTS.md, CLAUDE.md, MCP manifests, llms.txt size, and .well-known discovery files. $0.005 per scanned repository. No start fee and no dataset-item fee. An empty run charges $0 and does not succeed.

Run the local smoke tests from the repository root:

```bash
node --test apify-actors/*/test/*.test.mjs
```

Each Actor also has `npm test`. The tests use local HTTP servers and do not call Apify or GitHub.
