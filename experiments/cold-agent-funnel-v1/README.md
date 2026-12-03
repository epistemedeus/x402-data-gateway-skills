# Cold-agent funnel benchmark

Contact: contact@neomorphic.io

This folder is a zero-dependency Python 3 benchmark of six cold-agent funnels on the live public Pilot surfaces. It does not import the repository actions or skills, and it does not change them. A cold agent here means a client with no wallet, no session, and no prior page cache.

The harness is `run_funnel_bench.py`. It uses the Python 3 standard library only. Every request is GET, HEAD, or OPTIONS. Every request sends:

- `X-Pilot-QA: 1`
- `User-Agent: Pilot-ColdAgentBench/1.0 (contact@neomorphic.io)`

The client sends no request body, no `PAYMENT-SIGNATURE`, and no `Authorization` header. It raises if a caller asks for any other method. It does not pay.

## Run

From the repository root:

```bash
python3 experiments/cold-agent-funnel-v1/run_funnel_bench.py --live \
  --json-out experiments/cold-agent-funnel-v1/baseline-20261202.json \
  --md-out experiments/cold-agent-funnel-v1/BASELINE-20261202.md
```

Use `--mock-origin http://127.0.0.1:PORT` for a loopback replay. The public run is synthetic QA and does not measure customer demand.

The file name keeps the label `20261202`. The report records the UTC time the fetches actually ran.

Tests use a local mock server and do not call the public hosts:

```bash
python3 -m unittest discover -s experiments/cold-agent-funnel-v1/tests -v
```

## Personas

1. x402 API seller. Open `https://neomorphic.io/lab/doctor/`, download the shim linked there, compare its SHA-256 with the published hash, query `https://neomorphic.io/commons/units.json` for insight text that names 8190 or `Access-Control-Expose-Headers`, GET any knowledge URL assigned in the shim, GET advertised lab endpoints named by the doctor markdown, and open `https://samedaydesk.com/start.md`.
2. MCP server builder. GET the public GitHub raw URLs for the repository README, `actions/mcp-wire-check/README.md`, and `skills/mcp-wire-check/SKILL.md`. GET `https://api.neomorphic.io/api/v1/knowledge` and follow `Link: rel="next"` or `next_cursor`. If that URL returns 404, record the status and continue with `https://neomorphic.io/commons/units.json`. Also follow the Commons remediation URLs that those documents contain.
3. A2A agent developer. Open `https://neomorphic.io/lab/` and its markdown alternate when the page links one. Search for `a2a-card-lint`. GET `https://ein.llc/.well-known/agent-card.json` and `https://samedaydesk.com/.well-known/agent-card.json`. A card is live only when the body is JSON with `name` and `skills`. A non-card also checks the legacy `agent.json` path. The report uses the status the fetch returned.
4. Agentic storefront builder. GET the lab pages for UCP discovery, WebMCP tools, agent hook packs, and the 402 spend signal. Follow same-host markdown, advertised API or badge URLs, and same-host lab `.json` or `.py` artifacts. GET the public GitHub copies of `templates/agent-storefront/AUTH.md` and `BILLING.md`.
5. Autonomous buyer. Open `https://samedaydesk.com/start.md`, then `https://agents.samedaydesk.com/.well-known/x402`. If that catalog publishes a `seller-integrity-audit` `exampleUrl`, send an unpaid GET, then OPTIONS and HEAD, to that exact URL. The harness does not invent an audit URL when the catalog has none.
6. Founder. Open `https://ein.llc/skill.md`, `https://ein.llc/start.md`, the EIN agent card, and `https://ein.llc/llms.txt`. When those documents link the service catalog, an OpenAPI file, a POST URL, or the MCP URL, the harness GETs that URL and records the status. It does not POST.

GitHub file reads start at `https://github.com/epistemedeus/x402-data-gateway-skills/raw/main/...` and record the redirect.

## Scores

Friction starts at 0 and stops at 100. Each defect code adds its weight until that code's cap inside the persona. A 402 from the unpaid seller example is the challenge under test, not a generic client error.

Header warn means a PAYMENT-REQUIRED value, the reconstructed `PAYMENT-REQUIRED` line, any header line, or the header block is above 6,500 bytes and at or under 8,190 bytes. Overflow means one of those sizes is above 8,190 bytes. `Access-Control-Expose-Headers` must name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE` on a 402. A value of `*` does not pass.

Time to first value is the elapsed time from the start of that persona until the first hop that satisfies its rule: a matching shim hash, a knowledge or units page, a live card, a lab page with a next URL, a decodable 402, or an EIN document that states a USD literal and a URL. The token column is `ceil(body bytes / 4)`. It is a size signal, not a model tokenizer count.

Prices, payees, and amounts in the report are copied from the fetched body or the decoded challenge. The harness does not calculate a new price.

## Outputs

`baseline-20261202.json` is the machine-readable report. `BASELINE-20261202.md` repeats each persona as a table of hops, statuses, byte counts, failures, and the fixes that those hops support. The top 10 fixes are ranked from the measured defects.
