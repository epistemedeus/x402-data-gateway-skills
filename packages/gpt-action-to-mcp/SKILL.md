---
name: openapi-action-mcp
description: Convert an OpenAPI action document and serve it as a Streamable HTTP MCP server.
license: MIT
compatibility: Requires Node.js 22. No remote installer.
metadata:
  author: neomorphic
  version: "0.1.0"
---

# OpenAPI action MCP server

Contact: contact@neomorphic.io

Run the converter from a checkout of this package:

    node bin/gpt-action-to-mcp.mjs convert --schema action.yaml --out out --public-url https://example.com/mcp

Pinned dependency: yaml@2.8.3

Lockfile SHA-256: 665b580e5fd6e5cb3225a8c1d2a518b8e1797a04361c7707db85f37eb751d97c

This package does not download a remote installer.
