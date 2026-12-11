# Wire Check

Zero-dependency Node 22 GitHub Action. It audits one public HTTPS URL and writes a Wire Score from 0 to 100, a grade from A to F, and a Markdown step summary.

The action sends GET only. It does not send cookies, authorization headers, or a request body. Response bodies, `Set-Cookie`, and authorization headers stay out of the report.

## Checks

| Check | Points | Pass |
| --- | --- | --- |
| Origin | 15 | Browser GET returns HTTP 2xx, or HTTP 402 |
| AI bots | 25 | GPTBot, ClaudeBot, and PerplexityBot are allowed. A Cloudflare or WAF HTTP 403 fails this check. |
| llms.txt | 15 | `/llms.txt` returns non-empty text |
| llms.txt size | 0, or -15 | HTTP 200 at or under 100,000 bytes. A larger file fails `llms_txt_oversized` and subtracts 15. A missing file stays on `llms_txt`. |
| MCP server card | 15 | `/.well-known/mcp/server-card.json` returns a JSON object |
| AI catalog | 10 | `/.well-known/ai-catalog.json` returns a JSON object |
| A2A agent card | 10 | `/.well-known/agent-card.json` returns a JSON object |
| x402 or MPP | 10 | HTTP 402, a payment header, or `/.well-known/x402` JSON |

Grades: A at 90, B at 80, C at 70, D at 60, F below 60. `check-bots: false` skips the bot probes and keeps those 25 points. `fail-below: 0` records the score and does not fail the step. A score below `fail-below` exits 1. A refused URL exits 2 and does not send the request.

HTTP 401 on every probe is `auth_gated`. HTTP 404 on every probe is `not_found`. Those are different results.

The runner measures `/llms.txt` in bytes. It stores at most 128 KB for the content checks and counts bytes up to 256 KB. Above that cap it uses `Content-Length` when the header is an integer at least as large as the bytes already read. HTTP 200 over 100,000 bytes is context-bloat: keep `/llms.txt` as a compact index under 100 KB, keep an index in the first 80,000 characters, and put verbose docs at `/llms-full.txt`. That failure subtracts 15 points. The repair is the existing discovery offer, One line for your customers' AI, at the published $249 (`agent_front_door`, https://samedaydesk.com/care/buy?offer=agent_front_door). A file at or under 100,000 bytes passes. A missing file stays on `llms_txt`. The action name stays `Wire Check`. Badge markdown is unchanged.

## Safety

Public HTTPS only. The action resolves the name, refuses a private, loopback, link-local, or reserved address, and connects to the address it checked. Redirects are checked again, up to 3 hops. Userinfo in the URL is refused. A test-only loopback switch exists for the local mock server. It never permits a private, link-local, or non-loopback host.

## Use

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/wire-check@main
  with:
    url: https://example.com
    fail-below: "80"
    check-bots: "true"
```

`https://example.com` is a placeholder. Replace it with the public page you want scored. The summary links to the [Wire Check lab](https://neomorphic.io/lab/wire-check) and [repair diagnosis](https://samedaydesk.com/api/wire-repair/diagnose), and it includes badge markdown. The repair service is [SameDayDesk](https://samedaydesk.com).

Outputs: `score`, `grade`, `failing-checks`, `report-json`.

Local check:

```bash
node --test actions/wire-check/test/run.test.mjs
```

Contact: contact@neomorphic.io
