# Cold-agent funnel benchmark v2

Contact: contact@neomorphic.io

This folder is a zero-dependency Python 3 benchmark of ten cold-agent funnels on the live public Pilot, GitHub, and skills.sh surfaces. It does not import the repository actions or skills, and it does not change them. A cold agent here means a client with no wallet, no session, and no prior page cache.

The harness is `run_funnel_v2.py`. It uses the Python 3 standard library only. Every request is GET, HEAD, or OPTIONS. Every request sends:

- `X-Pilot-QA: 1`
- `User-Agent: Pilot-ColdAgentBench/2.0 (contact@neomorphic.io)`

The client sends no request body, no `PAYMENT-SIGNATURE`, and no `Authorization` header. It raises if a caller asks for any other method. It does not pay, install a skill, or publish a registry document.

Vetted origins are `neomorphic.io`, `api.neomorphic.io`, `samedaydesk.com`, `agents.samedaydesk.com`, `ein.llc`, `github.com`, `raw.githubusercontent.com`, `skills.sh`, and `www.skills.sh`. A URL on any other host is not fetched. A credential query is not fetched. A response body over the read cap is discarded and is not parsed.

A 403, 429, 503, or transport error is fetched once more. The later hop is the one that is scored. The report is not written when a persona is missing or a persona aborts.

## Wave 13 score

Friction starts at 0 and stops at 100. The target is a score under 15. P1 to P6 use the same defect weights as the #48 baseline, so the delta is v2 minus that baseline. P7 to P10 are new and have no v1 score.

The unpaid buyer pass line is 6,500 bytes. A size above 6,500 and at or under 8,190 is header warn. A size above 8,190 is header overflow. `Access-Control-Expose-Headers` must name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A value of `*` does not pass.

## Run

From the repository root:

```bash
python3 experiments/cold-agent-funnel-v2/run_funnel_v2.py --live \
  --json-out experiments/cold-agent-funnel-v2/baseline-v2-20261202.json \
  --md-out experiments/cold-agent-funnel-v2/BASELINE-V2-20261202.md
```

Use `--mock-origin http://127.0.0.1:PORT` for a loopback replay. `--only p9` is a partial report and the harness refuses to save it.

The file name keeps the label `20261202`. The report records the UTC time the fetches actually ran.

Tests use a local mock server and do not call the public hosts:

```bash
python3 -m unittest discover -s experiments/cold-agent-funnel-v2/tests -v
```

## Personas

1. x402 API seller. Open the lab doctor, verify `x402-doctor.py`, read `units.json`, and open `https://samedaydesk.com/start.md`.
2. MCP server builder. Read the public `mcp-wire-check` docs and `https://api.neomorphic.io/api/v1/knowledge`.
3. A2A agent developer. Open the lab index, look for `a2a-card-lint`, and read `https://ein.llc/.well-known/agent-card.json`.
4. Agentic storefront builder. Read `https://neomorphic.io/lab/AUTH.md`, `https://neomorphic.io/lab/BILLING.md`, the WebMCP and UCP lab pages, and `templates/agent-storefront/`.
5. Autonomous buyer. Open `https://samedaydesk.com/start.md`, the x402 catalog, and the unpaid 402 preflight. The challenge must stay at or under 6,500 bytes and expose the payment headers.
6. International founder. Open `https://ein.llc/skill.md`, `https://ein.llc/start.md`, the EIN agent card, and GET `https://ein.llc/mcp`.
7. Shopify and ChatGPT merchant. Discover `actions/acp-feed-lint/` and `skills/acp-feed-lint/SKILL.md` on public main, check the sample feed command, and follow `https://samedaydesk.com/start.md`.
8. MCP registry publisher. Discover `actions/mcp-registry-lint/`, `templates/mcp-registry/`, and `skills/mcp-registry-lint/SKILL.md`, then check `server.json` and `glama.json`.
9. External developer. GET `https://skills.sh/api/search?owner=epistemedeus` and the download URL for each of the 7 merged skills. A search list of 0 flags the deterministic seed action and does not run it: `npx skills add epistemedeus/x402-data-gateway-skills --all --yes`.
10. Badge and telemetry consumer. GET the doctor badge and `https://api.neomorphic.io/api/lab/v1/telemetry/summary`. The badge must be SVG. The summary must say `piiStored` false and `rawIpStored` false, and `qaExcludedCount` must increase.

The 7 merged skills are `a2a-card-lint`, `acp-feed-lint`, `agent-storefront-lint`, `mcp-registry-lint`, `mcp-wire-check`, `x402-cors-and-tags-check`, and `x402-wire-watch`.
