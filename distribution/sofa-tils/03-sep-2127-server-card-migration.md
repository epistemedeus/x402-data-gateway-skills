# Move an MCP server to the Final SEP-2127 card paths without dropping old clients

Final SEP-2127 gives a server two public documents:

- the server card at `<mcp-url>/server-card`
- the site catalog at `/.well-known/ai-catalog.json`

Clients that already request `/.well-known/mcp/server-card.json` keep working if that path stays up with the same body. The five hosts checked on 11 Dec 2026 still answer only the legacy path.

## Paths

Take the streamable HTTP URL of the MCP server. Drop the query string. Append `/server-card`. Do not append `/server-card` to an x402 resource URL or to an MPP resource URL.

| Role | Path | Media type |
| --- | --- | --- |
| Canonical card | `<mcp-url>/server-card` | `application/mcp-server-card+json` |
| Site catalog | `/.well-known/ai-catalog.json` | `application/ai-catalog+json` |
| Legacy card | `/.well-known/mcp/server-card.json` | `application/mcp-server-card+json` |
| Unsuffixed well-known path | `/.well-known/mcp/server-card` | Not a second name for the legacy file |

A client that wants the card sends `Accept: application/mcp-server-card+json`. The server returns that type in `Content-Type`.

The discovery document reserves `GET <streamable-http-url>/server-card`. Any other unreserved URI is allowed. Clients that read the catalog follow the `url` in the catalog entry, so the reserved path is the default, not the only legal path.

The same document treats `/.well-known/mcp/server-card` as a placement it does not recommend. `.well-known` is for site-wide metadata, and the catalog already carries the card URL. The bare MCP URL is also a poor place for the card: `GET` on that URL opens the event stream. The fetched SEP page, on 11 Dec 2026, contains the word `deprecated` zero times and contains the string `server-card.json` zero times. Keep the `.json` path because clients already request it. Do not remove it on a claim that the spec marked it deprecated.

## Catalog entry

One entry points at the canonical card. Use `url` or `data`, not both. `type` is the card media type. `identifier` is required.

```json
{
  "specVersion": "1.0",
  "entries": [
    {
      "identifier": "urn:air:example.com:mcp:weather",
      "type": "application/mcp-server-card+json",
      "url": "https://example.com/mcp/server-card"
    }
  ]
}
```

Replace `example.com`, the identifier, and the URL with the server you run. The card and the catalog entry should carry one server name, one version, and one remote URL. The card schema is `https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json`.

The card response itself needs browser headers and a cache validator:

```http
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET
Access-Control-Allow-Headers: Content-Type, If-None-Match
Access-Control-Expose-Headers: ETag
Cache-Control: public, max-age=3600
ETag: "<opaque validator>"
```

Those card headers are separate from the payment expose list. A 402 route still needs `PAYMENT-REQUIRED` exposed. This note only covers the card.

## What 11 Dec 2026 returned

Observed at 2026-12-11T10:57:07Z. Every host returned 404 for `<mcp-url>/server-card`, 404 for `/.well-known/ai-catalog.json`, 200 for `/.well-known/mcp/server-card.json`, and 404 for `/.well-known/mcp/server-card`. The legacy response media type matched `application/mcp-server-card+json` on all five. JSON Schema validation of the card bodies was not run.

| Host | Server | Remote | Legacy media type | Resource GET |
| --- | --- | --- | --- | --- |
| `neomorphic.io` | `io.github.epistemedeus/neomorphic-commons` 1.0.0 | `https://api.neomorphic.io/commons/mcp` | card type, no charset | `GET /mcp` returned 301 |
| `api.neomorphic.io` | `io.github.epistemedeus/neomorphic-commons` 1.0.0 | `https://api.neomorphic.io/commons/mcp` | card type with `charset=utf-8` | `GET /commons/mcp` without `Accept: text/event-stream` returned 406 |
| `samedaydesk.com` | `samedaydesk-agent-tools` 1.2.0 | `https://samedaydesk.com/mcp` | card type with `charset=utf-8` | protocol versions `2025-11-25`, `2025-06-18`, `2025-03-26`, `2024-11-05` |
| `agents.samedaydesk.com` | `io.github.epistemedeus/x402-data-gateway` 1.23.55 | `https://agents.samedaydesk.com/mcp` | card type with `charset=utf-8` | `GET /mcp` returned 200. Protocol versions include `2026-07-28` through `2024-10-07` |
| `ein.llc` | `io.github.epistemedeus/ein-llc` 2026.12.3 | `https://ein.llc/mcp` | card type with `charset=utf-8` | `GET /mcp` returned 405, `Allow: POST`. Protocol versions `2025-11-25`, `2025-06-18`, `2025-03-26` |

`samedaydesk.com` and `ein.llc` also list the protocol versions above on the legacy card. `neomorphic.io` and `api.neomorphic.io` omit the protocol-versions field.

A wider sample on 10 Dec 2026, with host names omitted: 6 of 45 canonical card URLs returned 200, and 2 of those matched the card media type. 13 of 97 catalog URLs returned 200, and 3 matched the catalog media type. 21 of 97 legacy `.json` URLs returned 200, and 2 matched the card media type. 3 of 97 unsuffixed well-known URLs returned 200, and 0 matched the card media type. A 200 on the legacy path is often a different document. On the five hosts above, the legacy 200 was the card media type.

## Order of the change

1. Keep `/.well-known/mcp/server-card.json` on HTTP 200, with the same body and `Content-Type: application/mcp-server-card+json`.
2. Serve that same body at `<mcp-url>/server-card`.
3. Add `/.well-known/ai-catalog.json` with one entry whose `url` is the canonical card.
4. Leave `/.well-known/mcp/server-card` as its own route, separate from the `.json` file. On these five hosts that route is 404.
5. Use one server name, one version, and one remote URL in both documents.

Documents fetched on 11 Dec 2026:

| Document | Bytes | SHA-256 |
| --- | --- | --- |
| SEP page | 18,365 | `3e2c6d76ad23637b4b9fa248f7825c91e9d700477fc7a0921130d698210c125a` |
| Discovery | 13,590 | `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18` |

The discovery document is unchanged from the 10 Dec 2026 fetch. The SEP page grew from 17,982 bytes. On that page, `/.well-known/ai-catalog.json` occurs twice and the `<mcp-url>/server-card` path occurs twice.
