# Cold-agent funnel benchmark v4

Contact: contact@neomorphic.io

This folder is a zero-dependency Python 3 benchmark of ten cold-agent funnels. It does not import the repository actions or skills, and it does not change them. A cold agent here means a client with no wallet, no session, and no prior page cache.

The harness is `run_funnel_v4.py`. Every request sends `X-Pilot-QA: 1` and `User-Agent: Pilot-ColdAgentBench/4.0 (contact@neomorphic.io)`. GET, HEAD, and OPTIONS are unpaid and read-only. The only POST is one JSON-RPC initialize to `https://ein.llc/mcp`. That body does not carry a payment signature and it does not call a tool.

Requests that send `X-Pilot-QA: 1` are synthetic QA. They are excluded from demand and from revenue.

v1, v2, and v3 scores and hop rows are copied from the committed baseline files. A missing baseline stays missing. A null SHA-256 in a prior file is copied as none and is not recomputed.

## Run

From the repository root:

```bash
python3 experiments/cold-agent-funnel-v4/test_run_funnel_v4.py
python3 experiments/cold-agent-funnel-v4/run_funnel_v4.py --live \
  --json-out experiments/cold-agent-funnel-v4/results-2026-12-03-v4.json \
  --md-out experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md
```

Tests use a local mock server and do not call the public hosts. `--only` prints a partial report and does not save it.
