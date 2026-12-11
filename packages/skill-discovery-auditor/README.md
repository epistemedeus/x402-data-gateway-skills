# Skill discovery auditor

Read-only checks for a skill directory before you publish it.

The checker confirms ClawHub category slugs, `SKILL.md` frontmatter, Context7 `context7.json` files, and snippet density. It can also record a read-only catalog snapshot from public GET endpoints.

Package: `@neomorphic/skill-discovery-auditor`.

## Requirements

Node.js 22 or newer. The package has no runtime dependencies.

## Commands

From this package directory:

```bash
node bin/skill-discovery-auditor.mjs audit-skill path/to/SKILL.md
node bin/skill-discovery-auditor.mjs audit-context7 path/to/context7.json
node bin/skill-discovery-auditor.mjs audit-repo path/to/repo
node bin/skill-discovery-auditor.mjs snapshot
node bin/skill-discovery-auditor.mjs verify
```

`audit-repo` reads every `SKILL.md` under the directory and `context7.json` at the directory root. `snapshot` repeats the catalog reads and writes `data/dec11-skill-discovery-snapshot.json`, then refreshes `SHA256SUMS.json`.

Catalog reads are HTTP GET only. Each request carries a QA marker header set to 1. No API key is required or read.

`SHA256SUMS.json` seals `bin/`, `data/`, `schema/`, `src/`, `LICENSE-MIT`, `LICENSE-CC0`, and `README.md`. It excludes itself, `package.json`, `scripts/`, and `test/`.

## Category slugs

A skill category must be one of these 14 slugs:

`integrations`, `automation`, `research`, `development`, `productivity`, `communication`, `creative`, `knowledge`, `agents`, `operations`, `security`, `finance`, `lifestyle`, `other`.

The 24-hour ClawHub feed is `skills-trending-v6`. Lifetime download order is a separate ranking. The snapshot records the Jaccard overlap of those two slug sets.

Context7 `/api/v2/libs/search` and `/api/v3/search` are read without a bearer token. The skills.sh leaderboard returns HTTP 401 `authentication_required` when no OIDC token is sent. This package does not send one.

## License

MIT OR CC0-1.0. See `LICENSE-MIT` and `LICENSE-CC0`.

Contact: contact@neomorphic.io
