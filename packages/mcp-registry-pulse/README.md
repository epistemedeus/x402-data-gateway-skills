# MCP Registry Pulse

Read-only adoption pulse for the public MCP registry and the public A2A registry.

The package walks the Dec 11 registry cursor, keeps one probe per origin, and reads catalog documents at spec versions 0.9 and 1.0. Entry display names are optional. MCP server cards are read without a spec version field.

Node.js 22 or newer. No runtime dependencies.

Contact: contact@neomorphic.io

## Commands

```
node bin/mcp-registry-pulse.mjs walk-mcp
node bin/mcp-registry-pulse.mjs walk-a2a
node bin/mcp-registry-pulse.mjs probe-host <url>
node bin/mcp-registry-pulse.mjs pulse
node bin/mcp-registry-pulse.mjs verify
```

`pulse` writes `data/dec11-mcp-registry-pulse.json` and refreshes `SHA256SUMS.json`.

## License

MIT OR CC0-1.0. See LICENSE-MIT and LICENSE-CC0.
