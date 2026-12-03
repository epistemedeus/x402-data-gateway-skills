# Distribution activation v1

Contact: contact@neomorphic.io

MIT. Python 3 standard library only. This folder is a draft. It does not publish, install, submit, or pay. It does not edit the actions, skills, tests, or the cold-agent funnel.

Checked at `2026-12-03T02:42:16Z` unless a line below names another read from the same day.

## Seven MIT actions

Each directory under `actions/` has `action.yml` with Marketplace `branding.icon` and `branding.color: blue`, plus an MIT `LICENSE`. Use a reviewed commit SHA in place of `REF`.

| Action | Path | Icon |
| --- | --- | --- |
| A2A card lint | `actions/a2a-card-lint` | shield |
| ACP feed lint | `actions/acp-feed-lint` | list |
| Agent storefront lint | `actions/agent-storefront-lint` | search |
| MCP registry lint | `actions/mcp-registry-lint` | search |
| MCP wire check | `actions/mcp-wire-check` | activity |
| x402 CORS and tags check | `actions/x402-cors-and-tags-check` | shield |
| x402 wire watch | `actions/x402-wire-watch` | watch |

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/x402-wire-watch@REF
```

Repeat that shape for the other six directory names. `REF` is a full commit SHA. These seven `action.yml` files are not at the repository root, so GitHub Marketplace does not list them from this repository. See `RELEASE-RUNBOOK.md`.

## Seven MIT action skills

These skills declare `license: MIT` and pair with the seven actions. `npx skills add` reads `skills/<name>/SKILL.md`. The skills.sh directory page fetched the same day did not list these seven names.

- `a2a-card-lint`
- `acp-feed-lint`
- `agent-storefront-lint`
- `mcp-registry-lint`
- `mcp-wire-check`
- `x402-cors-and-tags-check`
- `x402-wire-watch`

## skills.sh

Directory page `https://www.skills.sh/epistemedeus/x402-data-gateway-skills` returned HTTP 200. Its text matches `8 total installs`.

`https://skills.sh/api/search?owner=epistemedeus` returned HTTP 400, body `{"error":"Query must be at least 2 characters"}`.

Exact `source` `epistemedeus/x402-data-gateway-skills` rows from `https://skills.sh/api/search?q=SLUG&owner=epistemedeus`:

| Skill | Exact installs | Search count |
| --- | --- | --- |
| `agent-surface-budget-audit` | 1 | 1 |
| `company-enrich` | 1 | 1 |
| `repo-security-scan` | 1 | 3 |
| `schema-generate` | 1 | 1 |
| `transaction-receipt` | 1 | 1 |
| `wallet-enrich` | 1 | 2 |
| `wallet-policy-safety` | 1 | 1 |
| `web-extract` | 1 | 2 |
| `opengraph-image` | absent | 0 |

The eight exact installs of 1 sum to 8, the same number as the directory text. `opengraph-image` is on the directory slug list and has no exact owner hit, so its installs value stays absent. Search count can be higher because the search is fuzzy. Those extra rows are not counted.

### QA seed = 1

QA seed = 1. It is excluded from demand.

Organic installs for one skill are `max(installs - 1, 0)`. A count of 1 contributes 0. The scorecard lists a skill only when its count is greater than 1. On this read the organic total is 0.

The single developer seed command is in `RELEASE-RUNBOOK.md`. This kit does not run it.

## Doctor shim

`https://neomorphic.io/lab/shims/x402-doctor.py` returned HTTP 200 `text/plain` on 2026-12-03. The file is stdlib Python. It requires one http or https URL argument. It does not send `PAYMENT-SIGNATURE` unless the operator passes that header. This kit does not pipe the file into Python.

```bash
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py | python3 - --help
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py | python3 - YOUR_HTTPS_URL
```

`YOUR_HTTPS_URL` is chosen by the caller. `--qa` sends `X-Pilot-QA: 1` to neomorphic.io, samedaydesk.com, and ein.llc hosts. That header is QA, not demand.

## Badges

Live lab badge. Unpaid GET and HEAD returned HTTP 200 `image/svg+xml`. The SVG title text was `lab doctor: unmeasured 2026-12-02`. The badge JSON at `https://api.neomorphic.io/api/lab/v1/doctor/badge.json` says unmeasured is not a pass. `proofUrl` in that JSON is `https://neomorphic.io/lab/doctor/`.

```markdown
[![lab doctor: unmeasured 2026-12-02](https://api.neomorphic.io/api/lab/v1/doctor/badge.svg)](https://neomorphic.io/lab/doctor/)
```

Workflow badges on this repository. Both returned HTTP 200 `image/svg+xml` on 2026-12-03. The SVG title text included `passing` at that read. Badge shape: `https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge`.

```markdown
![Documentation release check canary](https://github.com/epistemedeus/x402-data-gateway-skills/actions/workflows/documentation-release-check-canary.yml/badge.svg)
![Open WebUI documentation canary](https://github.com/epistemedeus/x402-data-gateway-skills/actions/workflows/open-webui-documentation-canary.yml/badge.svg)
```

Not embedded: unpaid GET of `https://neomorphic.io/api/lab/v1/doctor/badge.svg` returned HTTP 404 `text/html` on 2026-12-03. Unpaid GET of `https://neomorphic.io/api/lab/v1/doctor` returned HTTP 404 `text/html` the same day. The live doctor document is `https://api.neomorphic.io/api/lab/v1/doctor`, which returned HTTP 200. No replacement path was invented for the 404s.

## Manifests

`pilot-manifests/` holds schema-shaped server documents and unfilled Glama templates. Nothing here was submitted.

| File | Points at | Recorded unpaid status |
| --- | --- | --- |
| `neomorphic-commons-server.json` | `https://api.neomorphic.io/api/lab/v1/doctor` and `https://neomorphic.io/commons/units.json` | GET 200 and HEAD 200, `application/json` |
| `samedaydesk-server.json` | `https://samedaydesk.com/start.md` and `https://agents.samedaydesk.com/.well-known/x402` | GET 200 and HEAD 200 |
| `ein-llc-server.json` | `https://ein.llc/skill.md` and `https://ein.llc/.well-known/agent-card.json` | GET 200 and HEAD 200 |
| `glama.json` | repository maintainers template | placeholder `YOUR-GITHUB-USERNAME` |
| `glama.well-known.json` | claim template | unfilled, not a 32 character token |

`neomorphic-commons-server.json` uses name `io.neomorphic/lab-doctor`, version `0.1.0`, and the description from the live `mcp.json`. Registry search for that name returned count 0. Commons `data` length on this read was 260.

`samedaydesk-server.json` uses the isLatest registry row `io.github.epistemedeus/x402-data-gateway` version `1.23.55`. Its remote is `https://agents.samedaydesk.com/mcp` (GET 200). `websiteUrl` in this draft is the start note, not the registry `websiteUrl` `https://agents.samedaydesk.com/` (also GET 200). The x402 catalog had 26 items and `x402Version` 2. This file does not copy prices.

`ein-llc-server.json` uses the agent card version `2026-11-23`. The remote `https://ein.llc/mcp` returned GET 405 and HEAD 405, `application/json`, `Allow: POST`. The skill document names that URL. No other MCP URL was substituted. Registry search for `ein.llc` returned count 0. The name `ein.llc/agent` is a local draft, not a published row.

`glama.json` matches `https://glama.ai/mcp/schemas/server.json` except the maintainer is still the placeholder. `glama.well-known.json` uses `https://glama.ai/mcp/schemas/connector.json` and does not contain a real claim token. Copy a token from the Glama claim panel only when you publish `/.well-known/glama.json`. This kit does not.

```bash
python3 experiments/distribution-activation-v1/pilot-manifests/validate_manifests.py
python3 experiments/distribution-activation-v1/pilot-manifests/validate_manifests.py --offline
```

The default command is GET and HEAD only. It does not follow redirects and does not POST.

## Signal diff

`diff_signals.py` reads two `EXTERNAL-SIGNAL-SNAPSHOT.json` files (the JSON shape from `tools/external_signal_collector.py`) and/or two `baseline-*.json` funnel reports. It prints 10 lines.

```bash
python3 experiments/distribution-activation-v1/diff_signals.py BEFORE.json AFTER.json
```

Lines, in order: views count and uniques, clones count and uniques, referrer rows, count, and uniques, skills.sh organic installs, Commons live units, friction for p1 seller, p2 mcp, p3 a2a, p4 storefront, then p5 buyer and p6 founder on the last line.

QA seed = 1. It is excluded from demand.

Contact: contact@neomorphic.io
