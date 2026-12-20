# Wire Check

Zero-dependency Node 22 GitHub Action. It audits one public HTTPS URL and writes a Wire Score from 0 to 100, a grade from A to F, and a Markdown step summary.

The action sends GET only. It does not send cookies, authorization headers, or a request body. Response bodies, `Set-Cookie`, and authorization headers stay out of the report.

## Checks

| Check | Points | Pass |
| --- | --- | --- |
| Origin | 15 | Browser GET returns HTTP 2xx, or HTTP 402 |
| AI bots | 25 | The GPTBot, ClaudeBot and PerplexityBot probes each return HTTP 2xx or 402. |
| llms.txt | 15 | `/llms.txt` returns non-empty text |
| llms.txt size | 0, or -15 | HTTP 200 at or under 100,000 bytes. A larger file fails `llms_txt_oversized` and subtracts 15. A missing file stays on `llms_txt`. |
| MCP server card | 15 | `/.well-known/mcp/server-card.json` returns a JSON object |
| AI catalog | 10 | `/.well-known/ai-catalog.json` returns a JSON object |
| A2A agent card | 10 | `/.well-known/agent-card.json` returns a JSON object |
| x402 or MPP | 10 | HTTP 402, a payment header, or `/.well-known/x402` JSON |

Grades: A at 90, B at 80, C at 70, D at 60, F below 60. `check-bots: false` skips the bot probes and keeps those 25 points. `fail-below: 0` records the score and does not fail the step. A score below `fail-below` exits 1. A refused URL exits 2 and does not send the request.

HTTP 401 on every probe is `auth_gated`. HTTP 404 on every probe is `not_found`. Those are different results.

The runner sends each crawler name in the User-Agent header. HTTP 429 means the probe hit a rate limit. Wait for the limit to reset and rerun the check. Only HTTP 403 with a Cloudflare signal triggers `ai_bot_blocked`.

To check actual crawler access, use verified requests in your provider logs. For ChatGPT search, look for OAI-SearchBot. [OpenAI uses GPTBot for training](https://developers.openai.com/api/docs/bots/).

For `llms_txt_oversized`, keep a compact index at `/llms.txt` and link to longer docs at `/llms-full.txt`. Check bytes with `wc -c < llms.txt`. At 135,734 bytes, remove at least 35,734. Rerun for free on the same URL. Confirm HTTP 200 text and both checks passing at 100,000 bytes or less. Review other failures separately.

The runner retains 131,072 bytes and counts through the chunk reaching 262,144. A capped read reports a valid declared length or a lower bound. An incomplete read at or below the limit leaves size unchecked.

A timeout earns no file presence points. After HTTP 200, only bytes received count toward the size check. More than 100,000 already proves excess and costs 15 points, even if the read stalls. A timeout before any status cannot establish size or absence. Restore a complete response and rerun for free. Require both file checks to pass without skips.

For oversized or incomplete HTTP 200 responses, opening the free diagnosis shares the public HTTPS site root with SameDayDesk. The lab link also uses the root. Neither opens automatically. The report and badge retain the input URL, so keep sensitive output private. A score cannot verify a repair or authorize spending. Confirm scope and price before choosing paid help.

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

`https://example.com` is a placeholder. Replace it with the public page you want scored. The summary includes badge markdown and optional links to the Wire Check lab and free repair diagnosis.

Outputs: `score`, `grade`, `failing-checks`, `report-json`.

Local check:

```bash
node --test actions/wire-check/test/run.test.mjs
```

Contact: contact@neomorphic.io
