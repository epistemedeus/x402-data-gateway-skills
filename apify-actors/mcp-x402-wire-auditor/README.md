## What does MCP, x402, and A2A Wire Auditor do?

**MCP, x402, and A2A Wire Auditor** reads public discovery files and the HTTP response for each URL you list. It scores the host from 0 to 100, assigns a letter grade, and returns the checks a buyer can act on: SEP-2127 `ai-catalog.json`, an MCP server card, the `PAYMENT-REQUIRED` header size, CORS exposure, an A2A `agent-card.json`, and an ERC-8004 `agent-registration.json`.

Open it from an MCP client at https://mcp.apify.com/?tools=epistemedeus/mcp-x402-wire-auditor. The `tools` query replaces the default tool set. The tool name is `epistemedeus--mcp-x402-wire-auditor`. Send `url` as one string, or `urls` as a list. With neither set, the run audits https://agents.samedaydesk.com.

With the ChatGPT preflight on, it also flags hidden bidi characters, a local command MCP server, missing `readOnlyHint`, contradictory safety hints, and localhost URLs. It does not submit an app to OpenAI and it does not pretend an OpenAI scan finished.

Each saved row maps a failing wire check to one published SameDayDesk repair: $149, $249, $349, $499, or $999. The row also includes a shareable badge at `https://samedaydesk.com/api/wire-repair/badge.svg` and the lab at [Wire Check](https://neomorphic.io/lab/wire-check). The snippets are Express, Cloudflare Workers, and Nginx. If you want the patch applied on the host, start at [SameDayDesk](https://samedaydesk.com).

## Why use MCP, x402, and A2A Wire Auditor?

Teams indexing MCP servers, x402 paid APIs, and agent cards need the same batch pass: what is published, what a browser can read, and which repair to buy. This Actor is that pass.

- One row per host, with a score, a grade, and one repair tier.
- Catalog readers accept `specVersion` `0.9` and `1.0`. An MCP server card that includes `specVersion` does not pass.
- `PAYMENT-REQUIRED` is measured as the header value and as the reconstructed line `PAYMENT-REQUIRED: <value>` plus CRLF. A line over 8,190 bytes fails that check. Over 6,500 bytes is flagged.
- CORS passes only when `Access-Control-Expose-Headers` names `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A star does not pass.
- Copy-paste fixes, the live badge, and a checkout link for the highest matching repair.
- MCP clients call it at `https://mcp.apify.com/?tools=epistemedeus/mcp-x402-wire-auditor`. That `tools` query replaces the default tool set.

## What data can the wire auditor return?

| Field | Type | What it is |
| --- | --- | --- |
| `score` | number | 0 to 100, normalized to the checks that apply. |
| `grade` | string | A, B, C, D, or F. |
| `checks.aiCatalog` | object | Status, specVersion, valid entry count, host.displayName. |
| `checks.mcpServerCard` | object | Status, path, name, specVersion presence, tool hint coverage. |
| `checks.a2aAgentCard` | object | Agent card status, name, and whether the legacy `agent.json` path was used. |
| `checks.erc8004Registration` | object | Registration document status and how many registrations were listed. |
| `checks.llmsTxt` | object | Whether `/llms.txt` returned non-empty text. |
| `checks.llmsTxtOversized` | object | `llms_txt_oversized`: HTTP 200 byte size against the 100,000 byte budget. |
| `checks.x402` | object | HTTP status, header byte sizes, JSON shape, bazaar presence, and CORS. |
| `checks.chatGptPreflight.blockers` | array | Submission problems found in the public JSON. |
| `repair` | object | Each failing check, its price, and the highest published repair. |
| `repairUsd` | number | The failing repair price: 149, 249, 349, 499, or 999. Empty when nothing failed. |
| `badgeUrl` | string | Shareable SVG badge for this host. |
| `wireCheckUrl` | string | `https://neomorphic.io/lab/wire-check`. |
| `fixSnippets` | object | Express, Cloudflare, Nginx, catalog, and server card examples. |

The score awards 20 points for a valid catalog, 5 for host.displayName, 20 for a server card, 10 for tool hints, 15 for an A2A card, 10 for an ERC-8004 registrations array, 10 for a usable 402 challenge, 5 for CORS on that 402, and 5 when the ChatGPT preflight is clean. A check that does not apply, such as CORS on a host that is not returning 402, is left out of the denominator. An HTTP 200 `/llms.txt` over 100,000 bytes then subtracts 15. The reader stores at most 128 KB and counts bytes up to 256 KB. Above that cap it uses `Content-Length` when that header is an integer at least as large as the bytes already read.

Repair prices follow the published SameDayDesk catalog:

| Failing check | Repair | Price |
| --- | --- | --- |
| Missing or invalid A2A agent card | Hand one job to AI | $149 |
| Missing ai-catalog, missing MCP server card, or HTTP 200 `/llms.txt` over 100,000 bytes | One line for your customers' AI | $249 |
| Missing `readOnlyHint`, contradictory tool hints, or a ChatGPT submission blocker | Put your app inside ChatGPT and Claude | $349 |
| `PAYMENT-REQUIRED` over 6,500 or 8,190 bytes, or CORS that hides the payment headers | Get paid by AI agents | $499 |
| HTTP 402 JSON with no `extensions.bazaar` | A shop AI agents can buy from | $999 |

When several checks fail, the row's `repairUsd` is the highest of those prices. A host with no failing repair check names Keep it working at $100 a month. An ERC-8004 miss still lowers the score. It does not invent a seventh price.

## How to audit an MCP server

1. Paste one endpoint into **HTTPS endpoint**, or several into **HTTPS endpoints**. Press Start with no edits to audit https://agents.samedaydesk.com. A paid API URL and a marketing origin can share a run.
2. Leave **ChatGPT submission preflight** and **Include fix snippets** on.
3. Run the Actor. Sort the table by score or by repair price.
4. Open a low row, copy the snippet named in `fixSnippets.apply`, or open the checkout on that row.
5. Re-run the same URL after the deploy. You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## How much does a wire audit cost?

Pricing is one pay-per-event charge.

- **Host audited:** $0.005 per host written as a completed audit. That is the only billable event.
- **Not charged:** `actor-start`, `apify-actor-start`, and `apify-default-dataset-item`. Those events are omitted so a saved host is not billed twice and an empty run is not billed for starting.

1,000 audited hosts cost $5.00. A 40-host list costs $0.20. URLs that are not public HTTPS are recorded with `charged` set to false and are not billed. An endpoint that answers 404 is still charged, because the probes ran. Empty run, no charge: if zero hosts are audited, the total stays at $0 and the run does not succeed.

Set the run's maximum charge to at least $0.005 if you want one host. Apify stops the run at your cap. This Actor checks that cap before it bills another host. A cap below one host saves nothing billable, charges $0, and does not succeed.

## No Apify account? Call directly via x402 or $5 prepaid pack

One public page, without an Apify login, or a done-for-you repair:

- Try a short sample: https://agents.samedaydesk.com/try/read
- $5 prepaid pack for 100 reads: https://agents.samedaydesk.com/credits/pack-100
- SameDayDesk repair: https://samedaydesk.com
- Wire Check lab: https://neomorphic.io/lab/wire-check

## Input

See the input tab for full configuration options.

`url` is one absolute URL. `urls` accepts up to 200 absolute URLs. Duplicates are audited once. If you leave both empty, the run audits https://agents.samedaydesk.com. `checkChatGptPreflight` and `includeFixSnippets` default to true.

Example input:

```json
{
  "url": "https://agents.samedaydesk.com",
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
  "score": 64,
  "grade": "C",
  "badgeUrl": "https://samedaydesk.com/api/wire-repair/badge.svg?url=https%3A%2F%2Fexample.com%2Fv1%2Fsearch",
  "wireCheckUrl": "https://neomorphic.io/lab/wire-check",
  "repairUsd": 499,
  "repairName": "Get paid by AI agents",
  "repairOffer": "machine_payment_route",
  "repairCheckoutUrl": "https://samedaydesk.com/care/buy?offer=machine_payment_route",
  "repair": {
    "failures": [
      {
        "code": "cors_missing_payment_required",
        "usd": 499,
        "offerId": "machine_payment_route",
        "name": "Get paid by AI agents",
        "checkoutUrl": "https://samedaydesk.com/care/buy?offer=machine_payment_route"
      }
    ]
  },
  "charged": true,
  "error": null
}
```

The raw `PAYMENT-REQUIRED` value is not copied into the dataset. You get the byte counts, whether the value parsed as a JSON object, and whether that object contains `extensions.bazaar`.

## MCP

Point an MCP client at this Actor. The `tools` query replaces the default tool set.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=epistemedeus/mcp-x402-wire-auditor"
    }
  }
}
```

## Tips

- Pass the paid URL, not only the origin, when the 402 lives on a path. Discovery files are still read from the origin. The badge URL encodes that same URL.
- A redirect onto a private or link-local host is stopped.
- This is an unpaid read. The Actor does not send a payment, call an MCP tool, or sign a wallet payload.
- `specVersion` `1.0` on a catalog still scores. `specVersion` on the server card does not.

## FAQ, disclaimers, and support

The Actor requests public URLs you supply. It stores status codes, scores, repair tiers, and short fix text. It does not store payment credentials. A 402 challenge can still be sensitive, so the header value itself stays out of the dataset.

Common misses:

- HTTP 200 `/llms.txt` over 100,000 bytes. Keep it as a compact index under 100 KB, with an index in the first 80,000 characters, and put the long form at `/llms-full.txt`. That is the $249 discovery repair (`agent_front_door`). A file of 100,000 bytes passes. A missing file stays on the presence check and does not add this price.
- No `/.well-known/ai-catalog.json`, or a catalog entry that sets both `url` and `data`. That is the $249 repair.
- Server card missing, or a card that still carries `specVersion`. That is the $249 repair.
- A tool with no `readOnlyHint`, or with `readOnlyHint` and `destructiveHint` both true. That is the $349 repair.
- HTTP 402 whose `PAYMENT-REQUIRED` line is over 8,190 bytes, or whose CORS hides the payment headers. That is the $499 repair.
- HTTP 402 JSON with no `extensions.bazaar`. That is the $999 repair.
- `Access-Control-Expose-Headers: *` on the 402 response.

The string "The latest scan did not complete" comes from OpenAI's own review. This Actor cannot see that queue, so it will not invent a pass or a fail for it.

Questions belong on the Issues tab. API runs use the API tab. For a same-day patch on your host, use [samedaydesk.com](https://samedaydesk.com). Re-check the public grade at [neomorphic.io/lab/wire-check](https://neomorphic.io/lab/wire-check). Contact: contact@neomorphic.io.
