# Pilot Agent Commerce Skill Pack

posted: false

Contact: contact@neomorphic.io

This pack lists the MIT GitHub Actions for agent commerce checks, the `npx skills add` commands for the paired skills, and the Official MCP Registry servers those skills sit next to. It posts nothing. It does not publish a Marketplace listing, merge a pull request, or change a production price.

`X-Pilot-QA: 1` marks a synthetic read-only probe. Count it as agent traffic. Do not count it as customer revenue.

Row hashes, fetch times, and registry bodies are in [skills-pack-manifest.json](skills-pack-manifest.json). The figures below are the GETs from that file. This pack does not invent a download count or a search count.

## Install

`npx skills add` reads the default branch. It does not read this feature branch.

```bash
npx skills add epistemedeus/x402-data-gateway-skills --all --yes
```

One skill:

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill webmcp-lint --yes
```

The same shape works for every slug below. Replace the skill name. On this branch, `skills/webmcp-lint` is version 2.1.0. The skills.sh download at 2026-12-03T13:29:08Z still returned the default-branch skill text that says v2.0. Do not treat today's `npx skills add` as an install of this branch's 2.1.0 text.

## Ten MIT actions

This checkout contains nine MIT actions under `actions/`. Each has `LICENSE` starting with `MIT License` and a public skill under `skills/<slug>/SKILL.md`. MIT Action #10, `mpp-and-ucp-check`, is open pull request 78. It is not in this checkout, and this pack does not copy its files.

https://github.com/epistemedeus/x402-data-gateway-skills/pull/78

| # | Action | Skill version in this checkout | Install |
| --- | --- | --- | --- |
| 1 | `actions/a2a-card-lint` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill a2a-card-lint --yes` |
| 2 | `actions/acp-feed-lint` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill acp-feed-lint --yes` |
| 3 | `actions/agent-storefront-lint` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill agent-storefront-lint --yes` |
| 4 | `actions/mcp-registry-lint` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill mcp-registry-lint --yes` |
| 5 | `actions/mcp-wire-check` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill mcp-wire-check --yes` |
| 6 | `actions/webmcp-lint` | 2.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill webmcp-lint --yes` |
| 7 | `actions/x402-bazaar-check` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill x402-bazaar-check --yes` |
| 8 | `actions/x402-cors-and-tags-check` | 0.2.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill x402-cors-and-tags-check --yes` |
| 9 | `actions/x402-wire-watch` | 0.1.0 | `npx skills add epistemedeus/x402-data-gateway-skills --skill x402-wire-watch --yes` |
| 10 | `actions/mpp-and-ucp-check` | not in this checkout | `npx skills add epistemedeus/x402-data-gateway-skills --skill mpp-and-ucp-check --yes` |

The install line for #10 is the repository command shape. The pull request skill file does not contain that line. The download URL returned HTTP 404 at 2026-12-03T13:29:09Z, so that command does not install from skills.sh yet.

Point a workflow at a reviewed ref. `MAIN_OR_TAG` is a placeholder, not a published tag.

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/a2a-card-lint@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/acp-feed-lint@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/agent-storefront-lint@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/mcp-registry-lint@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/mcp-wire-check@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/webmcp-lint@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/x402-bazaar-check@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/x402-cors-and-tags-check@MAIN_OR_TAG
- uses: epistemedeus/x402-data-gateway-skills/actions/x402-wire-watch@MAIN_OR_TAG
```

Action #10, from the pull request skill, still says to replace the placeholder with a reviewed commit:

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/mpp-and-ucp-check@REPLACE_WITH_REVIEWED_COMMIT_SHA
```

## skills.sh

Cohort: the nine action skills in this checkout. GETs ran from 2026-12-03T13:29:06Z through 2026-12-03T13:29:11Z with `X-Pilot-QA: 1`. Method: GET. User-Agent: `skills-pack-pilot/0.1 (unpaid read-only; contact@neomorphic.io)`.

download_200: 9/9

search_indexed: 0/9

`download_200` counts HTTP 200 from `https://skills.sh/api/download/epistemedeus/x402-data-gateway-skills/<slug>`. All nine returned 200, JSON, a `SKILL.md` whose `name` matched the slug, and `license: MIT`. That status is not an install total and not customer revenue.

`search_indexed` counts an Algolia hit whose `source` is `epistemedeus/x402-data-gateway-skills`. Each cohort search was `https://skills.sh/api/search?q=<slug>&owner=epistemedeus`. All nine returned HTTP 200, `searchVersion` `algolia`, `count` 0, and `skills` length 0. An empty array is not a hit.

The same run used two controls that are not in the nine. `wallet-enrich` search count was 2 and included an exact source hit. `company-enrich` search count was 1 and included an exact source hit. Those controls show Algolia returned rows for other skills in this repository. This pack does not copy their `installs` integers. The cohort zero is not an empty API.

`https://skills.sh/epistemedeus/x402-data-gateway-skills` and `https://www.skills.sh/epistemedeus/x402-data-gateway-skills` both returned HTTP 200 at 2026-12-03T13:29:11Z, 69992 bytes, sha256 `ca3d15c349e71593d1630f42f88c6f58347698269157570fc427050de7bffc33`. The visible text says 17 total installs. This run did not recompute 17 from per-skill rows. The nine download bodies have no install counter. 17 is not customer revenue. That HTML body contains the nine cohort slugs as text and does not contain `mpp-and-ucp-check`. HTML text is not search_indexed.

Action #10 is outside the 9/9. Its download was HTTP 404. Its Algolia search count was 0.

## Official MCP Registry pairing

A skill file is not the MCP server. Install the skill for the local unpaid check. Call the registry remote only when the task needs that server's live tools. These GETs used `https://registry.modelcontextprotocol.io/v0.1/servers?search=<name>` at 2026-12-03T13:29:11Z. Each returned HTTP 200. `officialStatus` on every row below is `active`.

| Server | Version | isLatest | Remote |
| --- | --- | --- | --- |
| `io.github.epistemedeus/neomorphic-commons` | 1.0.0 | true | `https://api.neomorphic.io/commons/mcp` |
| `com.samedaydesk/task-evidence` | 1.2.0 | true | `https://samedaydesk.com/mcp` |
| `io.github.epistemedeus/ein-llc` | 2026.11.24 | true | `https://ein.llc/mcp` |
| `io.github.epistemedeus/ein-llc` | 2026.11.23 | false | `https://ein.llc/mcp` |
| `io.github.epistemedeus/ein-llc` | 2026.09.24 | false | `https://ein.llc/mcp` |

Pair `io.github.epistemedeus/neomorphic-commons` with the nine checkout lint skills and with `neomorphic-lab-doctor`. The server description returned by the registry is in the manifest. It searches dated fixes and checks public x402, MPP, MCP, and A2A endpoints. The skill install does not open `https://api.neomorphic.io/commons/mcp`.

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill neomorphic-lab-doctor --yes
```

That line is in `skills/neomorphic-lab-doctor/SKILL.md`. The download URL for this repository returned HTTP 404 at 2026-12-03T13:35:24Z. The Algolia search count was 0. The command does not install from skills.sh until that download returns 200.

Pair `com.samedaydesk/task-evidence` with `samedaydesk-task-result`. The skill retains a caller-supplied result. It does not pay, sign, or settle. The registry description mentions a paid Fix Pack. This pack does not start that purchase and does not change that price. The skill file in this repository does not contain an `npx` line. The command shape is:

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill samedaydesk-task-result --yes
```

The download URL returned HTTP 404 at 2026-12-03T13:35:24Z. Algolia `count` was 1. The follow-up GET of the same search URL showed `samedaydesk-machine-commerce` from source `epistemedeus/samedaydesk-skill`, not this repository. That hit is not search_indexed for this pack. Its `installs` field was 1. This pack does not treat that 1 as customer revenue.

Pair `io.github.epistemedeus/ein-llc` with `ein-llc-activation-continuation`, and only with registry version 2026.11.24, the row whose `isLatest` is true. Versions 2026.11.23 and 2026.09.24 are `isLatest` false. The skill does not claim, pay, or file. The registry description on the latest row names a price. That text is in the manifest. This pack does not collect that price and does not change it. The skill file in this repository does not contain an `npx` line. The command shape is:

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill ein-llc-activation-continuation --yes
```

The download URL for this repository returned HTTP 404 at 2026-12-03T13:35:24Z. Algolia `count` was 1. The follow-up GET showed the name `ein-llc-activation-continuation` from source `epistemedeus/ein-llc-skill`, not from `epistemedeus/x402-data-gateway-skills`. This run did not download that other source. Its `installs` field was 1. This pack does not treat that 1 as customer revenue.

posted: false

Contact: contact@neomorphic.io
