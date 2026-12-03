# MCP registry lint

Zero-dependency MIT GitHub Action and Python 3 CLI. It checks whether a server is ready for `mcp-publisher` publish, whether Official MCP Registry search still returns stale `isLatest: false` rows, whether a Glama ownership file matches the published schema, and whether an optional x402 URL returns unpaid `402` discovery metadata.

The checker sends HTTP GET only. It does not call the registry publish endpoint, does not post a payment, and does not send usage telemetry.

## What it checks

1. `server.json`, from a local file or a remote URL. Required publish fields follow https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json : `name`, `description` (1 to 100 characters), and `version`. This checker also requires a package `transport` or a remote transport URL. `streamable-http` and `sse` URLs must match `^https?://\S+$`. Package `registryType`, `identifier`, and `transport` are required. Version ranges and the package version `latest` fail. The official registry base URL allowlist is applied when `registryBaseUrl` is set: https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/server-json/official-registry-requirements.md
2. Official MCP Registry search. The documented list operation is `GET /v0/servers`, including `search`. Without `version=latest`, results include superseded versions. Rows for the exact server name with `isLatest: false` are flagged as stale duplicates. `isLatest` is read from `_meta["io.modelcontextprotocol.registry/official"]`. API shape: https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/api/openapi.yaml
3. Glama ownership. A repository `glama.json` must use `$schema` `https://glama.ai/mcp/schemas/server.json` and a non-empty `maintainers` array of GitHub usernames. A `/.well-known/glama.json` URL must use `$schema` `https://glama.ai/mcp/schemas/connector.json` and a `claim` token, or the legacy `maintainers` email list. The claim token is not copied into the report. Guide: https://glama.ai/mcp/faq
4. Optional `--x402-url`. An unpaid GET must return HTTP 402 whose JSON body contains `extensions.bazaar` (`info.input` and `schema`). That is the discovery block Coinbase Bazaar indexing reads. Spec: https://github.com/x402-foundation/x402/blob/main/specs/extensions/bazaar.md and https://docs.cdp.coinbase.com/x402/buyer/discover-services . The report does not copy payment amounts or payees.

`mcp-publisher publish` submits the server document with HTTP POST. The OpenAPI publish path is `POST /v0.1/publish`. This command never sends that request. A read-only GET of `https://registry.modelcontextprotocol.io/v0.1/publish` returned HTTP 404 on 2026-12-03, so this README does not treat GET as a publish method.

## Failure text

A finding includes these URLs, which returned HTTP 200 on 2026-12-03:

- https://neomorphic.io/commons/units.json
- https://neomorphic.io/lab/
- https://samedaydesk.com/start.md
- https://ein.llc/skill.md

A report with no findings does not include them. Commons unit ids are attached only when the loaded catalog contains that id. This tool does not invent a unit id, a price, a payee, or a payment amount.

## Run

```bash
python3 actions/mcp-registry-lint/mcp_registry_lint.py \
  --server-json server.json \
  --glama glama.json \
  --no-registry \
  --no-units \
  --json
```

Add `--name io.github.YOUR-GITHUB-USERNAME/YOUR-SERVER-NAME` to GET `https://registry.modelcontextprotocol.io/v0/servers?search=<name>`. `--x402-url` is optional. `--annotations` prints GitHub `::error::` and `::warning::` lines. `--strict` makes warnings fail. `--no-units` skips the catalog fetch. `--units-file units.json` reads a local catalog.

Exit 0 means no errors. Exit 1 means a failed check, or a warning when `--strict` is set. Exit 2 means the arguments were not usable.

Public HTTP is refused. Loopback HTTP is allowed so a local fixture can run.

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/mcp-registry-lint@MAIN_OR_TAG
  with:
    server_json: server.json
    glama: glama.json
```

Replace `MAIN_OR_TAG` with the ref that contains this action. Pass at least one of `server_json`, `glama`, `x402_url`, or `name`.

Contact: contact@neomorphic.io
