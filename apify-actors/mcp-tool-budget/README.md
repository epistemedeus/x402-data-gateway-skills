## What does MCP Tool Budget do?

Count the tools an MCP server loads before the first message. **MCP Tool Budget** sends Streamable HTTP `initialize` and `tools/list` to each public MCP URL you list. It saves the tool count, the UTF-8 byte size of the `tools` arrays, and an estimated token count (`Math.ceil(bytes / 4)`).

Open it from an MCP client at https://mcp.apify.com/?tools=epistemedeus/mcp-tool-budget. The `tools` query replaces the default tool set. The tool name is `epistemedeus--mcp-tool-budget`. Send `url` as one string, or `urls` as a list. With neither set, the run measures https://agents.samedaydesk.com/mcp/compact.

The bloat grade is the weight of that list. It is not a host wire grade. A list at or under 4,000 estimated tokens is `compact`. A list over 4,000 and at or under 12,000 is `moderate`. A list over 12,000 is `bloated`. Each row points at the 3-tool reference `https://agents.samedaydesk.com/mcp/compact` and at [Wire Check](https://neomorphic.io/lab/wire-check).

The Actor does not call `tools/call`, does not sign a payment, and does not follow a redirect onto a private or link-local address.

## Why use MCP Tool Budget?

A client that sends every tool schema spends the window before the first user message. GitHub's official server and REA's default catalog are public examples of that bill. This Actor is the measurement: one URL in, one row out, no upstream API key.

- One row per MCP server, with `tool_count`, `tools_list_bytes`, `estimated_tokens`, and `bloat_grade`.
- The five largest tool objects, measured as they appeared in the JSON, not re-serialized.
- Page cursors are followed so a split catalog is one total.
- SSE framing is not counted. The bytes are the `tools` arrays inside the JSON-RPC results.
- A private, loopback, or metadata address is refused before the socket opens. A public name that resolves to one of those addresses is refused too.
- MCP clients call it at `https://mcp.apify.com/?tools=epistemedeus/mcp-tool-budget`. That `tools` query replaces the default tool set.

## What data can MCP Tool Budget return?

| Field | Type | What it is |
| --- | --- | --- |
| `tool_count` | number | Tools returned by `tools/list`, summed across pages. |
| `tools_list_bytes` | number | UTF-8 bytes of each `tools` array, summed across pages. |
| `estimated_tokens` | number | `Math.ceil(tools_list_bytes / 4)`. |
| `bloat_grade` | string | `compact`, `moderate`, or `bloated`. |
| `largest_tools` | array | Up to five tool objects, largest byte size first. Each item has `name`, `bytes`, and `estimated_tokens`. |
| `compact_reference` | string | `https://agents.samedaydesk.com/mcp/compact`, the 3-tool list. |
| `wire_check` | string | `https://neomorphic.io/lab/wire-check`. |
| `action` | string | What to do with this grade, including both URLs. |
| `charged` | boolean | True only when `server-measured` was billed for this row. |

Grade cuts are on estimated tokens:

| Estimated tokens | Grade |
| --- | --- |
| 0 to 4,000 | `compact` |
| 4,001 to 12,000 | `moderate` |
| 12,001 and above | `bloated` |

A 16,000 byte array is 4,000 tokens and is `compact`. A 16,001 byte array is 4,001 tokens and is `moderate`. A 48,000 byte array is 12,000 tokens and is `moderate`. A 48,001 byte array is 12,001 tokens and is `bloated`.

## How to measure an MCP server

1. Paste one URL into **MCP server URL**, or several into **MCP server URLs**. Press Start with no edits to measure https://agents.samedaydesk.com/mcp/compact, the 3-tool list.
2. Leave the request timeout at 12 seconds unless a host is slow. The maximum is 30 seconds per call.
3. Run the Actor. Sort the table by estimated tokens or by bloat grade.
4. Open a `bloated` row and compare it with `https://agents.samedaydesk.com/mcp/compact`. Re-check the host at `https://neomorphic.io/lab/wire-check`.
5. You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## How much does a tool-list measurement cost?

Pricing is one pay-per-event charge. There is no start fee.

| Event | Price | When it is charged |
| --- | --- | --- |
| `server-measured` | $0.005 | `tools/list` returns a `tools` array, including a zero-length array. |
| `actor-start` | $0 | Omitted. This Actor does not charge it. |
| `apify-actor-start` | $0 | Omitted. This Actor does not charge it. |
| `apify-default-dataset-item` | $0 | Omitted. A saved row is not billed a second time. |

| Servers measured | Price |
| --- | --- |
| 1 | $0.005 |
| 40 | $0.20 |
| 1,000 | $5.00 |
| 0 | $0, and the run does not succeed |

A refusal, a timeout, a private URL, and any call that does not return a `tools` array are saved with `charged` set to false and cost $0. Empty run, no charge: if zero servers are measured, the total stays at $0 and the run does not succeed.

Set the run's maximum charge to at least $0.005 if you want one server. This Actor checks that cap before it bills another server. A cap below one server saves nothing billable, charges $0, and does not succeed.

## No Apify account? Call directly via x402 or $5 prepaid pack

One public page, or the 3-tool list, without this Actor:

- 3-tool MCP reference: https://agents.samedaydesk.com/mcp/compact
- Try a short sample: https://agents.samedaydesk.com/try/read
- $5 prepaid pack for 100 reads: https://agents.samedaydesk.com/credits/pack-100
- SameDayDesk: https://samedaydesk.com
- Wire Check lab: https://neomorphic.io/lab/wire-check

## Input

See the input tab for full configuration options.

`url` is one absolute URL. `urls` accepts up to 50 absolute URLs. Duplicates are measured once. If you leave both empty, the run measures https://agents.samedaydesk.com/mcp/compact. `timeoutSecs` defaults to 12.

Example input:

```json
{
  "url": "https://agents.samedaydesk.com/mcp/compact",
  "urls": ["https://agents.samedaydesk.com/mcp"],
  "timeoutSecs": 12
}
```

## Output

Example output for `https://agents.samedaydesk.com/mcp`, a list over 15,000 estimated tokens. Snapshot measured at 11:42 AM Pacific on Dec 11, 2026 with this Actor's byte counter. The byte count is the `tools` array inside `tools/list`, with SSE framing left out. The same run measured `https://agents.samedaydesk.com/mcp/compact` at 3 tools, 3,355 bytes, 839 estimated tokens, grade `compact`, server `x402-mcp-3tool`. That 3-tool URL is the small list.

```json
{
  "url": "https://agents.samedaydesk.com/mcp",
  "tool_count": 33,
  "tools_list_bytes": 126228,
  "estimated_tokens": 31557,
  "bloat_grade": "bloated",
  "largest_tools": [
    { "name": "page_change", "bytes": 11551, "estimated_tokens": 2888 },
    { "name": "payment_offer_preflight", "bytes": 8368, "estimated_tokens": 2092 },
    { "name": "agent_surface_budget_audit", "bytes": 8181, "estimated_tokens": 2046 },
    { "name": "morpho_protection", "bytes": 7862, "estimated_tokens": 1966 },
    { "name": "opportunity_preflight", "bytes": 7379, "estimated_tokens": 1845 }
  ],
  "compact_reference": "https://agents.samedaydesk.com/mcp/compact",
  "wire_check": "https://neomorphic.io/lab/wire-check",
  "action": "This list is bloated (over 12,000 estimated tokens). Keep a short hot list and put the rest behind search. The 3-tool reference is https://agents.samedaydesk.com/mcp/compact. Host wire checks are at https://neomorphic.io/lab/wire-check.",
  "server_name": "x402-data-gateway",
  "server_version": "1.23.55",
  "protocol_version": "2025-11-25",
  "charged": true,
  "error": null
}
```

The published REA 7.0.0 default catalog is larger still: 281 tools, 455 KB, about 114,000 tokens on this same bytes-divided-by-4 estimate (`morluto/rea` #17342). Quote the 3-tool URL next to that kind of table.

A zero-length `tools` array is a completed list: `tool_count` is 0, the grade is `compact`, and the row is billed. A timeout or a JSON-RPC error is not billed.

## MCP

Point an MCP client at this Actor. The `tools` query replaces the default tool set.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=epistemedeus/mcp-tool-budget"
    }
  }
}
```

## Tips

- Pass the Streamable HTTP URL, not the website origin. `https://agents.samedaydesk.com/mcp` and `https://agents.samedaydesk.com/mcp/compact` are different lists.
- A redirect onto a private, loopback, or link-local host is stopped and is not billed.
- Query strings are kept, because some servers use them. Do not put a secret in the URL. The dataset stores the URL.
- `estimated_tokens` is bytes divided by 4, rounded up. It is not a tokenizer count.
- This is an unpaid read of the tool catalog. The Actor does not send a payment and does not call a tool.

## FAQ, disclaimers, and support

The Actor requests MCP URLs you supply. It stores counts, byte sizes, tool names, grades, and short error codes. It does not store the tool schemas, payment headers, or credentials. A URL with a username or password is rejected and the secret is not written to the dataset.

Common misses:

- The URL is HTTP, or it points at a private, loopback, or `.internal` host. Those rows are free.
- The server speaks stdio or SSE-only GET, not Streamable HTTP POST. `initialize` fails and the row is free.
- `tools/list` returns HTTP 401 or 402. The Actor does not log in and does not pay. The row is free.
- The catalog is split with `nextCursor`. The Actor follows up to 20 pages. A repeated cursor is `incomplete_list` and is free.
- The list is over 2,000,000 bytes. The row is `response_too_large` and is free, because the count would not be exact.

Questions belong on the Issues tab. API runs use the API tab. For a same-day patch on your host, use [samedaydesk.com](https://samedaydesk.com). Re-check the public host grade at [neomorphic.io/lab/wire-check](https://neomorphic.io/lab/wire-check). Contact: contact@neomorphic.io.
