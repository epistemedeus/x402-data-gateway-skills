## What does MCP, x402, and A2A Wire Auditor do?

**MCP, x402, and A2A Wire Auditor** reads public discovery files and the HTTP response for each URL you list. It scores the host from 0 to 100, assigns a letter grade, and returns the checks a buyer can act on: SEP-2127 `ai-catalog.json`, an MCP server card, the `PAYMENT-REQUIRED` header size, CORS exposure, an A2A `agent-card.json`, and an ERC-8004 `agent-registration.json`.

With the ChatGPT preflight on, it also flags hidden bidi characters, a local command MCP server, missing `readOnlyHint`, contradictory safety hints, and localhost URLs. It does not submit an app to OpenAI and it does not pretend an OpenAI scan finished.

The snippets are Express, Cloudflare Workers, and Nginx. If you want the patch applied on the host, start at [SameDayDesk](https://samedaydesk.com). Lab notes live at [neomorphic.io](https://neomorphic.io).

## Why use MCP, x402, and A2A Wire Auditor?

Teams indexing MCP servers, x402 paid APIs, and agent cards need the same batch pass: what is published, what a browser can read, and what to paste into the server. This Actor is that pass.

- One row per endpoint, with a score and a grade.
- Catalog readers accept `specVersion` `0.9` and `1.0`. An MCP server card that includes `specVersion` does not pass.
- `PAYMENT-REQUIRED` is measured as the header value and as the reconstructed line `PAYMENT-REQUIRED: <value>` plus CRLF. A line over 8,190 bytes fails that check. Over 6,500 bytes is flagged.
- CORS passes only when `Access-Control-Expose-Headers` names `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A star does not pass.
- Copy-paste fixes plus a link to a done-for-you repair.
- After publish, call it from MCP clients through `https://mcp.apify.com`.

## What data can the wire auditor return?

| Field | Type | What it is |
| --- | --- | --- |
| `score` | number | 0 to 100, normalized to the checks that apply. |
| `grade` | string | A, B, C, D, or F. |
| `checks.aiCatalog` | object | Status, specVersion, valid entry count, host.displayName. |
| `checks.mcpServerCard` | object | Status, path, name, specVersion presence, tool hint coverage. |
| `checks.a2aAgentCard` | object | Agent card status, name, and whether the legacy `agent.json` path was used. |
| `checks.erc8004Registration` | object | Registration document status and how many registrations were listed. |
| `checks.x402` | object | HTTP status, header byte sizes, JSON shape, and CORS. |
| `checks.chatGptPreflight.blockers` | array | Submission problems found in the public JSON. |
| `fixSnippets` | object | Express, Cloudflare, Nginx, catalog, and server card examples. |

The score awards 20 points for a valid catalog, 5 for host.displayName, 20 for a server card, 10 for tool hints, 15 for an A2A card, 10 for an ERC-8004 registrations array, 10 for a usable 402 challenge, 5 for CORS on that 402, and 5 when the ChatGPT preflight is clean. A check that does not apply, such as CORS on a host that is not returning 402, is left out of the denominator.

## How to audit an MCP server

1. Paste HTTPS endpoints or origins into **HTTPS endpoints**. A paid API URL and a marketing origin can share a run.
2. Leave **ChatGPT submission preflight** and **Include fix snippets** on.
3. Run the Actor. Sort the table by score.
4. Open a low row and copy the snippet named in `fixSnippets.apply`.
5. Re-run the same URL after the deploy. You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## How much does a wire audit cost?

Pricing is pay per event.

- **Actor start:** $0.01, charged once per run.
- **Endpoint audited:** $0.01 per endpoint written to the dataset.

1,000 audits cost $10.00, plus the $0.01 start. A 40-endpoint list costs $0.41. URLs that are not public HTTPS are recorded with an error and are not charged. An endpoint that answers 404 is still charged, because the probes ran.

Set the run's maximum charge to at least $0.02 so the start event and one audit both fit.

## Input

See the input tab for full configuration options.

`urls` accepts up to 200 absolute URLs. Duplicates are audited once. `checkChatGptPreflight` and `includeFixSnippets` default to true.

Example input:

```json
{
  "urls": ["https://example.com/v1/search", "https://example.com"],
  "checkChatGptPreflight": true,
  "includeFixSnippets": true
}
```

## Output

Example output, shortened:

```json
{
  "url": "https://example.com/v1/search",
  "origin": "https://example.com",
  "score": 100,
  "grade": "A",
  "catalogStatus": 200,
  "serverCardStatus": 200,
  "a2aStatus": 200,
  "registrationStatus": 200,
  "paymentRequiredLineBytes": 42,
  "blockerCount": 0,
  "checks": {
    "aiCatalog": { "status": 200, "specVersion": "0.9", "validEntries": 1, "ok": true },
    "x402": { "httpStatus": 402, "jsonObject": true, "over8190": false, "corsExposesPaymentHeaders": true, "ok": true }
  },
  "fixSnippets": {
    "repairUrl": "https://samedaydesk.com",
    "labUrl": "https://neomorphic.io"
  },
  "charged": true,
  "error": null
}
```

The raw `PAYMENT-REQUIRED` value is not copied into the dataset. You get the byte counts and whether the value parsed as a JSON object.

## MCP

After the Actor is public, point an MCP client at Apify and enable this tool. Replace the username with the account that owns the Actor.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=YOUR_USERNAME/mcp-x402-wire-auditor"
    }
  }
}
```

## Tips

- Pass the paid URL, not only the origin, when the 402 lives on a path. Discovery files are still read from the origin.
- A redirect onto a private or link-local host is stopped.
- This is an unpaid read. The Actor does not send a payment, call an MCP tool, or sign a wallet payload.
- `specVersion` `1.0` on a catalog still scores. `specVersion` on the server card does not.

## FAQ, disclaimers, and support

The Actor requests public URLs you supply. It stores status codes, scores, and short fix text. It does not store payment credentials. A 402 challenge can still be sensitive, so the header value itself stays out of the dataset.

Common misses:

- No `/.well-known/ai-catalog.json`, or a catalog entry that sets both `url` and `data`.
- Server card missing, or a card that still carries `specVersion`.
- HTTP 402 whose `PAYMENT-REQUIRED` line is over 8,190 bytes.
- `Access-Control-Expose-Headers: *` on the 402 response.
- A tool with no `readOnlyHint`, or with `readOnlyHint` and `destructiveHint` both true.

The string "The latest scan did not complete" comes from OpenAI's own review. This Actor cannot see that queue, so it will not invent a pass or a fail for it.

Questions belong on the Issues tab. API runs use the API tab. For a same-day patch on your host, use [samedaydesk.com](https://samedaydesk.com). Related notes are at [neomorphic.io](https://neomorphic.io). Contact: contact@neomorphic.io.
