# A2A Cards and ClawHub

Contact: contact@neomorphic.io

Status: specified and dry-run. No GitHub issue was created. No ClawHub publish ran. No POST was sent.

Directories 4 and 5 of the six-directory pack. Directories 1 to 3 are in `GLAMA-AND-AWESOME-MCP.md`. Directory 6 is `SKILLS-SH-SEED-DRYRUN.sh`.

## 4. a2acards.com form

The form fields are the machine-readable contract at `https://a2acards.com/submit/agent.json` and the GitHub issue form `submit-agent-card.yml` in `stliu/a2acards`.

Required body headings:

| Field | Heading in the issue body | Required |
| --- | --- | --- |
| `card_url` | Discovery Card URL | yes |
| `category` | Category | yes |
| `repo_url` | Repository or Documentation URL (optional) | no |
| `existing_listing_url` | Existing listing URL (for updates) | no |

`category` is one of: `Coding & Dev`, `Data & Research`, `Finance & Ops`, `Travel & Commerce`, `Enterprise`, `Creative & Media`.

Title shape: `[Card]` plus the agent `name`. The contract says to omit optional fields that have no value. The create-issue call is `POST https://api.github.com/repos/stliu/a2acards/issues`. This pack does not send it. A created issue would be pending review, not a live listing.

### Dedup reads

These are GET reads. They are not a submission.

| Read | Result |
| --- | --- |
| `GET https://a2acards.com/registry/summary.json` | HTTP 200, 267098 bytes, `generatedAt` `2026-12-02T02:41:09.457Z`, `total` 207 |
| `cardUrl` `https://ein.llc/.well-known/agent-card.json` | absent from those 207 entries |
| `cardUrl` `https://samedaydesk.com/.well-known/agent-card.json` | absent from those 207 entries |
| `GET https://api.github.com/search/issues?q=repo:stliu/a2acards+ein.llc` | `total_count` 0 |
| `GET https://api.github.com/search/issues?q=repo:stliu/a2acards+samedaydesk` | `total_count` 0 |
| `GET https://api.github.com/search/issues?q=repo:stliu/a2acards+neomorphic` | `total_count` 0 |

`existing_listing_url` is omitted on both drafts because those reads found no current listing. A later human still rechecks open issues before sending, because this search is one GET and not a substitute for the directory's own review.

### Live cards

GET in this pack matched the Cold-Agent Funnel v3 hashes (commit `52eedb8f8717c0ecf6b91557068e232990b586c2`).

| URL | Status | Bytes | SHA-256 | `name` | `version` |
| --- | ---: | ---: | --- | --- | --- |
| `https://ein.llc/.well-known/agent-card.json` | 200 | 4558 | `cfa0371cc39c7626d944008fe5b6b280c3edc1e8f7f5f3dd85224a8330fe2b81` | EIN.LLC | 2026-11-23 |
| `https://samedaydesk.com/.well-known/agent-card.json` | 200 | 5713 | `f81fa3aea27603f963f0b4321818e1aae7439cd86819b0d56d42e2b2ae19932e` | SameDayDesk | 1.2.0 |

Provider organization on the EIN.LLC card is `EIN.LLC`. Provider organization on the SameDayDesk card is `SameDayDesk`. Documentation URLs below are funnel v3 GET 200 rows: `https://ein.llc/skill.md` (6525 bytes, SHA-256 `6a615a6b4ea8cff84fea056a33361f4e557664aae958ef19321f2e5cf71a7320`) and `https://samedaydesk.com/start.md` (2900 bytes, SHA-256 `144bda5ac2f8b595adbbe1dffb85c83a6d5a1de27c0af6c2e2be17bb5d8cca6f`).

The category values are proposals for the required enum. They were not accepted by the directory.

### Draft issue: EIN.LLC

`submitted: false`

```text
title: [Card] EIN.LLC
```

```text
### Discovery Card URL

https://ein.llc/.well-known/agent-card.json

### Category

Finance & Ops

### Repository or Documentation URL (optional)

https://ein.llc/skill.md
```

### Draft issue: SameDayDesk

`submitted: false`

```text
title: [Card] SameDayDesk
```

```text
### Discovery Card URL

https://samedaydesk.com/.well-known/agent-card.json

### Category

Data & Research

### Repository or Documentation URL (optional)

https://samedaydesk.com/start.md
```

## 5. ClawHub CLI manifest

`publish: false`. Every command includes `--dry-run`. ClawHub documents `--dry-run` as resolving the publish without uploading. This pack does not run the commands, does not call `clawhub login`, and does not store a token.

ClawHub's publish notes say a published skill is released under MIT-0. The seven action skills on main declare `license: MIT` in `SKILL.md`. A dry-run does not change that license. A real publish would. This manifest stops at dry-run so the MIT-0 release does not happen from this pack.

`x402-bazaar-check` is the eighth MIT action in the 2026-12-03-v3 index. `skills/x402-bazaar-check/SKILL.md` is not on main `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e`, so it is not in the manifest.

`received-useful-work` is already a public ClawHub listing in `contracts/discovery-to-acquisition/fixtures/clawhub-listing-item.json`: owner `epistemedeus`, slug `received-useful-work`, version `0.1.1`. This manifest does not republish it.

```yaml
schema: clawhub-cli-manifest.v1
owner: epistemedeus
dry_run: true
publish: false
login: false
token_in_file: false
registry_release_license_if_published: MIT-0
local_skill_license: MIT
commands:
  - clawhub skill publish ./skills/a2a-card-lint --slug a2a-card-lint --name "A2A card lint" --dry-run
  - clawhub skill publish ./skills/acp-feed-lint --slug acp-feed-lint --name "ACP feed lint" --dry-run
  - clawhub skill publish ./skills/agent-storefront-lint --slug agent-storefront-lint --name "Agent storefront lint" --dry-run
  - clawhub skill publish ./skills/mcp-registry-lint --slug mcp-registry-lint --name "MCP registry lint" --dry-run
  - clawhub skill publish ./skills/mcp-wire-check --slug mcp-wire-check --name "MCP wire check" --dry-run
  - clawhub skill publish ./skills/x402-cors-and-tags-check --slug x402-cors-and-tags-check --name "x402 CORS and tags check" --dry-run
  - clawhub skill publish ./skills/x402-wire-watch --slug x402-wire-watch --name "x402 wire watch" --dry-run
excluded:
  - slug: x402-bazaar-check
    reason: not a skills directory on main 0c310e8d859ba4e35f5c376c1c8a602bedd95b0e
  - slug: received-useful-work
    reason: fixture already records a public listing at version 0.1.1
```

Contact: contact@neomorphic.io
