# SEP-2127 server card and ai-catalog

Queries this page answers: MCP `/server-card`, `/.well-known/ai-catalog.json`, specVersion `0.9` and `1.0`, quoted SHA-256 `ETag`, HTTP 304.

Discovery moved to two documents. Clients that only fetch the legacy well-known card miss the canonical URL. Clients that only understand one catalog version miss the other.

## What 11 December 2026 measured

Two samples, reported separately.

Wire census, 1,200 MCP targets:

| Check | Count |
| --- | ---: |
| Canonical server card HTTP 200 | 172 |
| Canonical card fully ok | 57 |
| `/.well-known/ai-catalog.json` HTTP 200 | 155 |
| Catalog fully ok | 71 |
| Legacy `/.well-known/mcp/server-card.json` HTTP 200 | 263 |
| Failure `sep2127_missing_canonical_server_card` | 1112 |
| Failure `sep2127_missing_ai_catalog` | 1098 |

Fully ok on the canonical card means media type `application/mcp-server-card+json`, a JSON object with `$schema`, `name`, and `remotes`, an ETag, and `Access-Control-Allow-Origin: *`. A legacy card HTTP 200 is recorded and does not by itself fail a target. The canonical miss was still the dominant MCP failure.

Registry pulse, 962 distinct HTTPS hosts from versions updated that day:

| Check | Hosts |
| --- | ---: |
| Canonical server card HTTP 200 | 213 |
| Legacy server card HTTP 200 | 186 |
| Server card carried `specVersion` | 0 |
| `ai-catalog.json` found | 154 |
| specVersion `0.9` | 8 |
| specVersion `1.0` | 140 |
| specVersion other | 6 |

154 = 8 + 140 + 6. No probed server card in that pull carried `specVersion`. Put `specVersion` on the catalog. Leave it off the card.

A smaller ChatGPT preflight the same afternoon read specVersion `0.9` on 1 host, `1.0` on 12, and another value on 2.

## Canonical server card

`GET <mcp-url>/server-card`

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
  "name": "Example",
  "version": "1.0.0",
  "description": "Streamable HTTP MCP server.",
  "remotes": [{ "type": "streamable-http", "url": "https://example.com/mcp" }]
}
```

Response headers:

- `Content-Type: application/mcp-server-card+json`
- `Access-Control-Allow-Origin: *`
- a strong quoted ETag, defined below

Keep serving `GET /.well-known/mcp/server-card.json` with the same JSON and a different ETag, so older clients still resolve. New clients use `<mcp-url>/server-card`.

## Catalog, both versions

`GET /.well-known/ai-catalog.json`

Media type: `application/ai-catalog+json`.

The shape checked on 11 December is `specVersion` plus an `entries` array. The tested 0.9 document also carries `host.displayName` and one entry with `identifier`, `type`, and `url`:

```json
{
  "specVersion": "0.9",
  "host": { "displayName": "Example" },
  "entries": [{
    "identifier": "urn:air:example.com:mcp:example",
    "type": "application/mcp-server-card+json",
    "url": "https://example.com/mcp/server-card"
  }]
}
```

Serve `specVersion` `"0.9"` or `"1.0"`. Readers must accept both. 140 of 154 catalogs found in the registry pulse were already `"1.0"`, and 8 were still `"0.9"`. A reader that accepts only one of those strings drops the other group. Six hosts used some other value. Treat any other string as unknown and keep parsing `entries` if the array is present.

The entry `url` points at the canonical server card, not at the legacy well-known path.

## Quoted SHA-256 ETag and 304

Hash the exact bytes you are about to write. Put the hex digest in a strong quoted ETag. A match, including `If-None-Match: *`, returns 304 and an empty body.

```js
import { createHash } from "node:crypto";

export function quotedSha256(body) {
  const digest = createHash("sha256").update(body).digest("hex");
  return `"${digest}"`;
}

export function sendDocument(req, res, body, mediaType) {
  const etag = quotedSha256(body);
  const inm = req.headers["if-none-match"] || "";
  const tags = inm.split(",").map((part) => part.trim());
  const headers = {
    ETag: etag,
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Expose-Headers": "ETag",
  };
  if (inm === "*" || tags.includes(etag)) {
    res.writeHead(304, headers);
    res.end();
    return;
  }
  res.writeHead(200, { ...headers, "Content-Type": mediaType });
  res.end(body);
}
```

The quotes are part of the header value. A weak tag (`W/"..."`) is a different tag. Compute the hash from the buffer you pass to `res.end`, not from a second `JSON.stringify` of the same object. Key order would change the digest.

Expose `ETag` so a browser page can cache the card. The card and the catalog get different hashes because their bytes differ.

## Check

```bash
MCP_URL="https://example.com/mcp"
curl -sS -D - -o /tmp/card.json --http1.1 \
  -H "Accept: application/mcp-server-card+json, application/json" \
  "$MCP_URL/server-card"
curl -sS -D - -o /tmp/catalog.json --http1.1 \
  -H "Accept: application/ai-catalog+json, application/json" \
  "https://example.com/.well-known/ai-catalog.json"
```

Expect HTTP 200, the media types above, `Access-Control-Allow-Origin: *`, and an `ETag` that starts and ends with `"`. Repeat each request with `If-None-Match` set to that exact tag and expect HTTP 304.

Counts: `../agent-protocol-wire-benchmarks-2026/data/dec11-unified-summary.json`.

Further reading: <https://neomorphic.io/lab/> and <https://samedaydesk.com/>.
