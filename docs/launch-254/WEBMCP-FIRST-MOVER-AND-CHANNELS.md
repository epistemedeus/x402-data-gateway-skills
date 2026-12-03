# WebMCP channel drafts

Contact: contact@neomorphic.io

posted=false

These drafts are data-led notes for one Show HN submission, one X thread, one Dev.to article, and one note each in the MCP, x402, and WebMCP spec communities. This file posts nothing. Each channel stays a draft until the live count gate at the bottom prints 254.

`file_on_main` is `main` at `eede53366aaac74778debcd6916e22c6db1dab08`. `live_production` is an unpaid public read on 2026-12-03. The long form of both classes is [the state note](STATE-OF-AGENT-PROTOCOLS-2026-12.md). The checklist people can paste is [the AGENTS.md snippet](AGENTS-MD-SNIPPET.md).

Probes that send `X-Pilot-QA: 1` stay in the record. These drafts state no revenue figure. They do not move those probes outside agent traffic, and they do not move them outside customer revenue.

## Lead findings

Use these three `file_on_main` findings as the opening, with the denominators attached.

1. In [the v3 index](../../conformance-index/INDEX-2026-12-03-V3.md), 77 of 88 x402 targets FAIL (87.5%) on an unpaid GET, HEAD, and OPTIONS wire check. 76 of 82 HTTP 402 x402 endpoints (92.7%) are `bazaar_header_ready`: `extensions.bazaar` has both an info object and a schema object inside the `PAYMENT-REQUIRED` header. A 402 body does not count. A ready bazaar header does not change PASS, WARN, or FAIL.
2. [The WebMCP survey](../../research/erc8004-webmcp-v1/WEBMCP-SURVEY-2026-12-03.md), merged in pull request 65, read the first 30 MCP Registry `websiteUrl` values. Executable `document.modelContext`: 0. Executable `navigator.modelContext`: 0. That is 0/30. The survey file says this slice is not a census.
3. Main has nine MIT GitHub Actions, including [webmcp-lint](../../actions/webmcp-lint/README.md). The 15-line paste block is the AGENTS.md snippet. [Funnel v4](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md), merged in pull request 66, scores 10 of 10 personas under 15 friction and 5 of 10 at 0 friction (p3, p5, p6, p7, p10).

`live_production` on this writing, kept separate from the 254 file:

- Commons [units.json](https://neomorphic.io/commons/units.json) at 2026-12-03T08:41:36Z: HTTP 200, 305 records, four shards each under 100000 body bytes.
- [The API twin](https://api.neomorphic.io/api/lab/v1/conformance-index): HTTP 200, `totals.measured` 186, 186 entries. [The lab page](https://neomorphic.io/lab/conformance-index/) shows that same 186-target copy.
- Telemetry [summary](https://api.neomorphic.io/api/lab/v1/telemetry/summary): `coverage.storage` is `disk-daily-rollup`.
- Gateway #306 on `agents.samedaydesk.com`: unpaid HTTP 402, `extensions.bazaar` info and schema present, raw `PAYMENT-REQUIRED` line 4636 bytes. 4636 <= 6500.
- [ein.llc/mcp](https://ein.llc/mcp): manifest transport `streamable-http`. Unpaid `initialize` returned `protocolVersion` `2025-03-26`.

## Show HN

show_hn_posted=false

One submission. No comment on other people's posts. No second submission if the first is waiting in the queue.

Title:

```text
Show HN: 87.5% of 88 probed x402 APIs fail unpaid wire checks
```

Body, after the gate prints 254:

```text
The committed index records 254 agent endpoints, probed with unpaid GET, HEAD, and OPTIONS, finished 2026-12-03T06:16:23Z. Of 88 x402 targets, 77 FAIL (87.5%). Of 82 HTTP 402 x402 endpoints, 76 (92.7%) put extensions.bazaar info and schema in the PAYMENT-REQUIRED header. A 402 body does not count, and a ready bazaar header does not flip a FAIL to a PASS.

A survey of the first 30 MCP Registry website URLs found 0 executable document.modelContext calls and 0 executable navigator.modelContext calls (0/30). That slice is not a census. The same repository has nine MIT GitHub Actions, including webmcp-lint, and a 15-line AGENTS.md checklist for the unpaid checks.

Cold-agent funnel v4 on our own pages: 10 of 10 personas under 15 friction, 5 of 10 at 0.

Contact: contact@neomorphic.io
```

## X thread

x_thread_posted=false

One thread, three posts, no follow-up replies fishing for quote-posts. Post it from the account that can answer replies. Skip the thread while the live lab count is 186.

### Post 1

```text
254 endpoints in the committed unpaid index, finished 2026-12-03T06:16:23Z. x402 FAIL 77 of 88 (87.5%). bazaar header ready 76 of 82 HTTP 402 (92.7%). A ready bazaar header is a separate column from PASS.
```

### Post 2

```text
WebMCP on the first 30 MCP Registry sites: 0 executable document.modelContext calls (0/30). Nine MIT actions on main, including webmcp-lint. The checklist is the AGENTS.md snippet in the repo.
```

### Post 3

```text
Live Commons catalog: 305 units and 4 shards under 100000 bytes. Seller header on agents.samedaydesk.com: extensions.bazaar, 4636 bytes, 4636 <= 6500. ein.llc/mcp initialize returned 2025-03-26 on Streamable HTTP. Contact: contact@neomorphic.io
```

## Dev.to

devto_posted=false

One article, saved as a Dev.to draft, published only after the gate prints 254. Suggested title: `Unpaid checks on 254 agent endpoints, December 2026`. Suggested tags: `webdev`, `mcp`, `showdev`. Do not cross-post this article into the communities below on the same day.

Opening paragraph:

```text
An unpaid GET, HEAD, and OPTIONS index of 254 agent endpoints recorded 77 FAIL results out of 88 x402 targets (87.5%). On 82 of those x402 endpoints that returned HTTP 402, 76 (92.7%) already carry extensions.bazaar info and schema inside the PAYMENT-REQUIRED header. The ready flag does not change the verdict. A separate pass over the first 30 MCP Registry homepages found 0 executable WebMCP registrations. The checks are nine MIT GitHub Actions plus a 15-line AGENTS.md snippet. Contact: contact@neomorphic.io
```

Body order after that paragraph: the method (no payment, header bands at 6500 and 8190 bytes, tags cap at 5), the 0/30 table pointer, the five commands from the snippet, then the live-versus-file section so a reader can see that 87.5% belongs to the 254-target file. Link [the index](../../conformance-index/INDEX-2026-12-03-V3.md), [the survey](../../research/erc8004-webmcp-v1/WEBMCP-SURVEY-2026-12-03.md), and [funnel v4](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md).

## MCP, x402, and WebMCP communities

communities_posted=false

One note per community. Do not paste the Show HN body. Do not DM maintainers. Do not open a second thread if a matching thread already exists. Reply in the existing thread instead.

### MCP Registry

Community: [modelcontextprotocol/registry](https://github.com/modelcontextprotocol/registry).

```text
We counted executable WebMCP calls on the first 30 websiteUrl values from the public registry page, using unpaid GETs and webmcp-lint 0.1.0. document.modelContext in an executable script: 0. navigator.modelContext in an executable script: 0. Markup mentions on those 30 pages: 0. The slice is the first 30 accepted homepages, not a census. The checker and the write-up are in epistemedeus/x402-data-gateway-skills, research/erc8004-webmcp-v1. Contact: contact@neomorphic.io
```

### x402

Community: [coinbase/x402](https://github.com/coinbase/x402).

```text
On the committed 254-endpoint unpaid index, 77 of 88 x402 targets FAIL (87.5%). 76 of 82 HTTP 402 responses (92.7%) already include extensions.bazaar info and schema in the PAYMENT-REQUIRED header. A 402 body does not count as that flag, and the flag does not change PASS, WARN, or FAIL. Header line band used in the file: 6500 bytes or fewer passes, above 8190 fails. x402-bazaar-check reads the unpaid header and does not settle a payment. Contact: contact@neomorphic.io
```

### WebMCP specification

Community: [webmachinelearning/webmcp](https://github.com/webmachinelearning/webmcp).

```text
The call shape we checked is document.modelContext.registerTool from the Community Group draft, which is not a W3C Recommendation. On the first 30 MCP Registry homepages, executable hits of that call and of navigator.modelContext were 0 of 30. The checker treats a string inside markup, including a sample in pre, as a mention rather than a registration. Contact: contact@neomorphic.io
```

## Pre-post live verification gate

Run this from a shell before any channel above is posted. `HOST` is the allowlisted host you are about to mention. The host badge is `conformance-index/badge.svg?host=<host>`. The label badge is `badge.svg?target=<host>&status=pass`. The lab count gate is live `/lab/conformance-index/` count == 254, checked on the HTML page, the markdown twin, and the API `totals.measured` value together with `entries`.

On 2026-12-03T08:36:10Z this gate did not pass. The API `totals.measured` value was 186, the lab markdown said `Measured 186`, and the host badge aria-label for `agents.samedaydesk.com` was `agents.samedaydesk.com (storefront): WARN 2026-12-03`. The `status=pass` badge aria-label was `agents.samedaydesk.com: pass 2026-12-03`, which follows the query and is not the index verdict. Leave every `posted=false` marker in place while the count check fails.

```bash
set -euo pipefail
HOST="${HOST:-agents.samedaydesk.com}"
UA="Pilot-LaunchDocs/1.0 (contact@neomorphic.io)"

curl -fsS -A "$UA" -H "X-Pilot-QA: 1" -D /tmp/ci-host.hdr -o /tmp/ci-host.svg \
  "https://api.neomorphic.io/api/lab/v1/conformance-index/badge.svg?host=${HOST}"
curl -fsS -A "$UA" -H "X-Pilot-QA: 1" -D /tmp/badge-pass.hdr -o /tmp/badge-pass.svg \
  "https://api.neomorphic.io/api/lab/v1/badge.svg?target=${HOST}&status=pass"

python3 - << 'PY'
from pathlib import Path
for name in ("/tmp/ci-host.hdr", "/tmp/badge-pass.hdr"):
    text = Path(name).read_text(encoding="utf-8", errors="replace").lower()
    assert text.startswith("http/")
    assert " 200" in text.splitlines()[0]
    assert "content-type: image/svg+xml" in text
print("badges are svg")
PY

curl -fsS -A "$UA" -H "X-Pilot-QA: 1" \
  "https://api.neomorphic.io/api/lab/v1/conformance-index" \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); n=d["totals"]["measured"]; e=len(d["entries"]); assert n==254 and e==254, (n, e); print("api count", n)'

curl -fsS -A "$UA" -H "X-Pilot-QA: 1" \
  "https://neomorphic.io/lab/conformance-index/" \
  | python3 -c 'import sys; t=sys.stdin.read(); assert "254" in t, "live /lab/conformance-index/ count is not 254"; print("lab html mentions 254")'

curl -fsS -A "$UA" -H "X-Pilot-QA: 1" \
  "https://neomorphic.io/lab/conformance-index/index.md" \
  | python3 -c 'import sys; t=sys.stdin.read(); assert "254" in t, "live lab markdown count is not 254"; print("lab markdown mentions 254")'
```

The host badge is the index verdict for that host. The `status=pass` badge paints the status query. Read both aria-labels and keep them in the posting notes. A pass label on the generic badge does not replace a WARN on the host badge, and neither badge replaces the 254 count.

Contact: contact@neomorphic.io
