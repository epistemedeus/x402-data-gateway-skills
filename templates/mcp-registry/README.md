# MCP registry starter

MIT placeholders for an Official MCP Registry publish. Replace every `YOUR-` token before use. Nothing in this directory was registered, and no remote MCP URL is included.

## Files

- `server.json` matches the fields `mcp-publisher` posts. `transport.type` is `stdio`, so this file has no transport URL. `registryBaseUrl` is the documented npm registry `https://registry.npmjs.org`. Schema: https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json
- `glama.json` is the repository ownership file: `$schema` `https://glama.ai/mcp/schemas/server.json` and `maintainers`. It is not a `/.well-known/glama.json` claim token. The well-known document uses `https://glama.ai/mcp/schemas/connector.json`. This starter does not invent a claim token. Guide: https://glama.ai/mcp/faq
- `.github/workflows/publish-mcp-registry.yml` runs `mcp-publisher login github-oidc` and `mcp-publisher publish` on a version tag. `actions/checkout` checks out the git tree. It is not a payment step. The workflow does not set a package token.

Copy these files to the root of the server repository so `./server.json` is where `mcp-publisher publish` reads it. Publishing is an HTTP POST performed by `mcp-publisher`. Do not PUT a server document in its place.

## Lint before the tag

From a checkout of `epistemedeus/x402-data-gateway-skills`:

```bash
python3 actions/mcp-registry-lint/mcp_registry_lint.py \
  --server-json path/to/server.json \
  --glama path/to/glama.json \
  --no-registry \
  --json
```

Add `--name` when the server is already listed. The default catalog URL is `https://neomorphic.io/commons/units.json`.

Contact: contact@neomorphic.io
