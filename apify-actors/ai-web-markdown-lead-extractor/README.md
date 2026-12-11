URL to Markdown & Lead Extractor MCP Server turns a public page into LLM-ready Markdown, JSON-LD, emails, pricing signals, and tech clues. 1-click connect: https://mcp.apify.com/?tools=epistemedeus/ai-web-markdown-lead-extractor. The `tools` query replaces the default MCP tool set, so this client URL loads this Actor instead of the default tools. Live Standby HTTP: https://epistemedeus--ai-web-markdown-lead-extractor.apify.actor.

Empty run, no charge. A valid saved page is $0.0015 per valid saved page on the free plan. Standby `GET /?url=https://example.com` uses that same price. A readiness probe is free, and a private or failed URL is free.

## What does URL to Markdown & Lead Extractor MCP Server do?

**URL to Markdown & Lead Extractor MCP Server** fetches public HTTPS pages and returns LLM-ready **Markdown**, the page title, meta description, canonical URL, Schema.org JSON-LD, public emails, social links, pricing signals, and a short tech-stack read. It also checks whether the same host publishes `llms.txt`, `ai-catalog.json`, and `/mcp`.

It is a plain HTTPS fetch, not a headless browser. Static and lightly rendered pages work. A page that only paints content inside a client-side app will come back thin. Empty run, no charge: if zero valid pages are saved, the run stays at $0 and does not succeed. For a done-for-you repair of an agent-facing site, see [SameDayDesk](https://samedaydesk.com). The lab notes live at [neomorphic.io](https://neomorphic.io).

## Why use URL to Markdown & Lead Extractor MCP Server?

RAG pipelines, outbound research, and agent indexes all need the same first step: a clean reading of a company URL without standing up Chrome. This Actor does that step in batch, then bills per page.

- Up to 500 URLs in one run, fetched with a small concurrency cap.
- Markdown plus structured JSON in one dataset row.
- Public contact, pricing, and tech signals you can filter in the output table.
- Agent-readiness status for `llms.txt`, `/.well-known/ai-catalog.json`, and `/mcp`.
- On Apify you also get scheduling, the dataset API, and MCP access through `https://mcp.apify.com` once the Actor is public.

## What data can URL to Markdown & Lead Extractor MCP Server extract?

| Field | Type | What it is |
| --- | --- | --- |
| `markdown` | string | Readable page text with headings and links kept. |
| `title` | string | The HTML title. |
| `metaDescription` | string | The meta description, or Open Graph description. |
| `canonicalUrl` | string | The canonical link, resolved against the final URL. |
| `jsonLd` | array | Schema.org blocks from `application/ld+json`. |
| `emails` | array | Email addresses published in the HTML. |
| `socialLinks` | array | LinkedIn, X, GitHub, Facebook, Instagram, YouTube, TikTok. |
| `pricingSignals` | object | Pricing links, currency snippets, and Offer blocks. |
| `techSignals` | object | Generator, Server, and known script hosts. |
| `agentReadiness` | object | Link flags and HTTP status for llms.txt, ai-catalog.json, and /mcp. |
| `status` | number | HTTP status of the final response. |
| `wordCount` | number | Word count of the Markdown. |

## How to turn a company website into Markdown

1. Open the Actor and paste one HTTPS URL into **URL**, or several into **HTTPS URLs**. One company homepage is the usual start. The form is prefilled with `https://example.com`, so Start works before you change it.
2. Leave the three extract switches on unless you want Markdown only.
3. Set **Max concurrency** to 5 for a polite default, or lower it for a fragile host.
4. Run the Actor. Open the output table, then download JSON, CSV, HTML, or Excel.
5. Feed `markdown` and `jsonLd` to your model, and use `emails` plus `pricingSignals` for the lead fields.

You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## How much does page extraction cost?

Pricing is one pay-per-event charge, aligned with Apify Web Fetch on the free plan.

- **Page extracted:** $0.0015 per valid saved page. A valid page is HTTP 200 through 299 with no fetch error, and it is the only billable event.
- **Not charged:** `actor-start`, `apify-actor-start`, and `apify-default-dataset-item`. Those events are omitted so a saved page is not billed twice and an empty run is not billed for starting.

1,000 valid pages cost $1.50. A 25-page list of valid pages costs $0.0375. Failed, blocked, and invalid URLs are written with `charged` set to false and are not billed. Empty run, no charge: if zero valid pages are saved, the total stays at $0 and the run does not succeed.

Set the run's maximum charge to at least $0.0015 if you want one page. Apify stops the run at your cap. This Actor checks that cap before it bills another valid page. A cap below one page saves nothing billable, charges $0, and does not succeed.

## Standby HTTP

The live Standby HTTP endpoint is https://epistemedeus--ai-web-markdown-lead-extractor.apify.actor. A normal Actor run still reads `url` or `urls` and writes the dataset. When Apify starts the run with `APIFY_META_ORIGIN` set to `STANDBY`, the same extractor also listens for HTTP on `ACTOR_WEB_SERVER_PORT` (or `APIFY_CONTAINER_PORT` when the first variable is unset).

- `GET /` with the header `x-apify-container-server-readiness-probe` returns HTTP 200 and charges $0. It does not fetch a page.
- `GET /` with no `url` returns readiness JSON and charges $0.
- `GET /?url=https://example.com` extracts that page.
- `POST /` accepts `{ "url": "https://example.com" }` or `{ "urls": ["https://example.com"] }`.
- Send `Accept: text/markdown` when you want the Markdown body instead of JSON.
- One valid page (HTTP 200 through 299, no fetch error) charges one `page-extracted` event at $0.0015.
- A private address, a loopback address, any other rejected URL, and a failed fetch return an error and charge $0. Rejected URLs return HTTP 400. A fetch that does not succeed returns HTTP 422.

## No Apify account? Call directly via x402 or $5 prepaid pack

One public page, without an Apify login:

- One public page as Markdown: https://agents.samedaydesk.com/md/
- Try a short sample: https://agents.samedaydesk.com/try/read
- Pay per page with x402: https://agents.samedaydesk.com/read
- $5 prepaid pack for 100 reads: https://agents.samedaydesk.com/credits/pack-100

## Input

See the input tab for full configuration options.

`url` is one absolute HTTPS URL. `urls` is a list of absolute HTTPS URLs, 500 maximum. Send either field. An empty Actor input uses `https://example.com`. When `url` is that default and `urls` lists other pages, the batch list is the run. Duplicate lines are fetched once. `extractContacts`, `extractPricing`, and `extractTechSignals` default to true. `maxConcurrency` is an integer from 1 to 10 and defaults to 5.

Example input:

```json
{
  "url": "https://example.com"
}
```

Batch input still works:

```json
{
  "urls": ["https://neomorphic.io", "https://samedaydesk.com"],
  "extractContacts": true,
  "extractPricing": true,
  "extractTechSignals": true,
  "maxConcurrency": 5
}
```

## Output

Each URL becomes one dataset item. Example output:

```json
{
  "url": "https://example.com",
  "finalUrl": "https://example.com/",
  "status": 200,
  "title": "Example Co",
  "metaDescription": "Example sells tools to teams.",
  "canonicalUrl": "https://example.com/",
  "markdown": "# Example Co\n\nEmail hello@example.com. Plans start at $20.",
  "wordCount": 9,
  "jsonLd": [{ "@type": "Organization", "name": "Example Co" }],
  "emails": ["hello@example.com"],
  "socialLinks": [{ "network": "x", "url": "https://x.com/example" }],
  "contactLinks": [{ "url": "https://example.com/contact", "text": "Contact" }],
  "pricingSignals": {
    "pricingLinks": [{ "url": "https://example.com/pricing", "text": "Pricing" }],
    "currencyMentions": 1,
    "currencyExamples": ["$20"],
    "schemaOffers": []
  },
  "techSignals": { "generator": null, "server": "cloudflare", "poweredBy": null, "detected": ["cloudflare"] },
  "agentReadiness": {
    "llmsTxt": { "linked": false, "status": 404 },
    "aiCatalog": { "linked": false, "status": 404 },
    "mcp": { "linked": false, "status": 404 }
  },
  "charged": true,
  "error": null
}
```

## MCP

The hosted MCP client for this Actor is https://mcp.apify.com/?tools=epistemedeus/ai-web-markdown-lead-extractor. The `tools` query replaces the default MCP tool set. A client that opens this URL loads `epistemedeus--ai-web-markdown-lead-extractor`.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=epistemedeus/ai-web-markdown-lead-extractor"
    }
  }
}
```

Call it with `{ "url": "https://example.com" }`. The client still sends your Apify token the way `mcp.apify.com` documents it. The token is not an input of this Actor.

## Tips

- Prefer canonical URLs. A redirect to a public HTTPS host is followed, up to five hops. A redirect onto a private or link-local address is stopped and reported.
- Turn `extractContacts` off when you only want Markdown for a model and do not want email addresses in the dataset.
- Large pages are capped. Markdown is stored up to 60,000 characters, and the raw download stops at 1.5 MB.
- This Actor does not execute page scripts, so a site that renders only in the browser will look empty. Use a browser Actor for those hosts.

## FAQ, disclaimers, and support

This Actor reads public pages you list. With contacts enabled, it can return email addresses and social links the page already shows. That can be personal data under the GDPR and under other laws. Scrape personal data only when you have a lawful reason. If you are unsure, ask your counsel. The Actor does not log into sites, bypass paywalls, or solve CAPTCHAs.

Common misses:

- `https_required`: the URL was not HTTPS.
- `private_host` or `loopback_blocked`: the host is not a public site.
- `timeout` or `network`: the host did not answer within 12 seconds.
- A thin `markdown` field usually means the visible text is injected by JavaScript.

Questions and bug reports belong on the Actor's Issues tab. Programmatic runs use the API tab. For a human to ship `llms.txt`, an ai-catalog, or a remote MCP server on your domain, start at [samedaydesk.com](https://samedaydesk.com). Product notes and related tools are at [neomorphic.io](https://neomorphic.io). Contact: contact@neomorphic.io.
