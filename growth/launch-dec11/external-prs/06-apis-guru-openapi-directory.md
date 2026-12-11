# APIs-guru/openapi-directory

posted: false

pr_submitted: false

- Target repo: https://github.com/APIs-guru/openapi-directory
- Their `CONTRIBUTING.md` says to add an API through the web form, not a pull request: https://apis.guru/add-api/
- Check the open issues first: https://github.com/APIs-guru/openapi-directory/issues
- Check the tree: https://github.com/APIs-guru/openapi-directory/tree/main/APIs

Head branch if you mirror the form answers in a fork: `add-samedaydesk-openapi`. Submit the form. Leave the pull request unopened.

## Form answers

| Field | Value |
| --- | --- |
| API name | SameDayDesk machine commerce gateway |
| Spec URL | https://agents.samedaydesk.com/openapi.json |
| OpenAPI version | 3.1.0 |
| API version | 1.23.55 |
| Server URL | https://agents.samedaydesk.com |
| Path count on Dec 11, 2026 | 46 |
| Contact | contact@samedaydesk.com |
| Docs / site | https://samedaydesk.com |
| MCP remote on the same host | https://agents.samedaydesk.com/mcp |

The spec URL returned HTTP 200 `application/json` on Dec 11, 2026. The API is public. Calls follow the payment challenge on the paid routes (`PAYMENT-REQUIRED`, x402). That matches their "public, including paid" rule.

## Text to paste in the form

```text
Please add SameDayDesk machine commerce gateway.

OpenAPI 3.1.0 document:
https://agents.samedaydesk.com/openapi.json

info.title: SameDayDesk machine commerce gateway
info.version: 1.23.55
servers[0].url: https://agents.samedaydesk.com
paths: 46
contact: contact@samedaydesk.com
website: https://samedaydesk.com

The document is public. Paid routes use HTTP 402 and a PAYMENT-REQUIRED header. The same host serves a Streamable HTTP MCP endpoint at https://agents.samedaydesk.com/mcp and a server card at https://agents.samedaydesk.com/.well-known/mcp/server-card.json.
```

## Pull request description, if a maintainer asks for a PR instead of the form

Title: Add samedaydesk.com OpenAPI 3.1.0

Body: Adds the public OpenAPI document served at https://agents.samedaydesk.com/openapi.json (OpenAPI 3.1.0, version 1.23.55, 46 paths). Preferred submission channel in CONTRIBUTING.md is https://apis.guru/add-api/. This PR exists only if a maintainer asked for the file in-tree.

Suggested path, matching `APIs/<provider host>/`: `APIs/samedaydesk.com/agents.samedaydesk.com/openapi.json`, with the bytes fetched from the live URL at submit time so the directory copy matches production.
