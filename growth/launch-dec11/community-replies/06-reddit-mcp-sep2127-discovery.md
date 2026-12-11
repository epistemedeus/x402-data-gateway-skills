# r/mcp

posted: false

Topic: SEP-2127 discovery, `ai-catalog.json` and the canonical server card, after the Dec 11 registry read.

## Reply

Two measurements from this morning, kept separate.

Mixed sample, 1,200 remote MCP endpoints: 21 passed a full check. Canonical server card fully ok on 57. AI catalog fully ok on 71. initialize accepted on 450. Failure codes: canonical card missing or incomplete on 1,112, AI catalog missing or incomplete on 1,098.

Dec 11 registry versions only, 1,812 versions, 959 hosts checked in 62.2 seconds: 154 served `ai-catalog.json` (140 at `specVersion` `1.0`, 8 at `0.9`, 6 other). 213 served canonical `/mcp/server-card`. 186 served the legacy `/.well-known/mcp/server-card.json`. 594 passed `initialize`. 556 passed `tools/list`. 470 had `readOnlyHint` on every tool. Zero of those server cards included `specVersion`.

So initialize works on a lot of hosts that never published the discovery documents. Clients that start at the well-known URLs miss them.

Writer shape that satisfies the strict check:

```json
{
  "specVersion": "0.9",
  "host": { "displayName": "Replace Me" },
  "entries": [{
    "identifier": "urn:air:example.invalid:mcp:replace-me",
    "type": "application/mcp-server-card+json",
    "url": "https://example.invalid/mcp/server-card"
  }]
}
```

Serve that at `/.well-known/ai-catalog.json` with `Content-Type: application/ai-catalog+json`, a quoted ETag, and `Access-Control-Allow-Origin: *`.

The server card at `<mcp-url>/server-card` and at `/.well-known/mcp/server-card.json` uses `application/mcp-server-card+json`, includes `$schema`, `name`, `version`, `description`, and `remotes`, and omits `specVersion`. Live catalogs are mostly `1.0` today. Accept both on read. The card still has no `specVersion`: we found zero cards that carried one.

`tools/list` in the 1,200-endpoint sample returned 4,548 tools. 721 had no boolean `readOnlyHint`. Set the hint. A missing hint is a write under the December 2026 custom MCP rule.

```bash
curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 \
  -H "Accept: application/mcp-server-card+json, application/json" \
  "$MCP_URL/server-card"
```

Read-only checker and the CC0 census rows:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/ed336cc463409b29ddb38b0cc18bd24a1070ea78/packages/wire-conformance-census
