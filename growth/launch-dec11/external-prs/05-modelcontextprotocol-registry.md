# modelcontextprotocol/registry

posted: false

pr_submitted: false

- Target repo: https://github.com/modelcontextprotocol/registry
- Do not open a pull request against this repository to get listed.

Their README states that publishing does not happen through a pull request. Adding a `server.json`, a server directory, or a `data/seed.json` entry does not list the server, even if the PR merges. Publish with `mcp-publisher` from the server project.

## What to run

Namespace `io.github.epistemedeus` requires a GitHub login as `epistemedeus`, or a GitHub Action on that account's repositories. DNS or HTTP verification is the other path, for a domain namespace. This name is the GitHub namespace, so use the GitHub auth.

```bash
git clone https://github.com/modelcontextprotocol/registry.git
cd registry
make publisher
./bin/mcp-publisher --help
```

Authenticate as `epistemedeus`, then publish the file below. The publisher guide is `docs/modelcontextprotocol-io/quickstart.mdx` in that repo.

Head branch name if you keep the JSON in a fork while you authenticate: `publish-samedaydesk-gateway`. The branch is a workspace. It is not the submission.

## server.json

Taken from the live card at `https://agents.samedaydesk.com/.well-known/mcp/server-card.json` (HTTP 200, `application/mcp-server-card+json`). `description` is 69 characters. The registry schema caps `description` at 100. `remotes[].supportedProtocolVersions` is on the card and is not a field in the `2025-10-17` registry transport, so it is left out here. The card's supported versions are `2026-07-28`, `2025-11-25`, `2025-06-18`, `2025-03-26`, `2024-11-05`, and `2024-10-07`.

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-10-17/server.schema.json",
  "name": "io.github.epistemedeus/x402-data-gateway",
  "title": "SameDayDesk Gateway",
  "description": "Agent tools for discovery, payment safety, data extraction, and DeFi.",
  "version": "1.23.55",
  "websiteUrl": "https://agents.samedaydesk.com/",
  "remotes": [
    {
      "type": "streamable-http",
      "url": "https://agents.samedaydesk.com/mcp"
    }
  ]
}
```

## Note you would otherwise have put in a pull request

Publish `io.github.epistemedeus/x402-data-gateway` version `1.23.55` at `https://agents.samedaydesk.com/mcp`. The URL answered HTTP 200 on Dec 11, 2026. OpenAPI for the same host: `https://agents.samedaydesk.com/openapi.json` (OpenAPI 3.1.0, 46 paths, title "SameDayDesk machine commerce gateway").

Contact: contact@samedaydesk.com
