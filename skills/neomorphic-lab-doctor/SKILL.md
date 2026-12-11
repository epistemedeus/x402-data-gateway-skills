---
name: neomorphic-lab-doctor
description: Run an unpaid local check of an x402 URL or OpenAPI spec for missing PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers, resource.tags over the 5-tag cap, and a PAYMENT-REQUIRED header over 8190 bytes. Use before browser clients, aiohttp clients, or CI call a 402, and when a public skill install must not depend on a private repository.
license: MIT
compatibility: Requires Node.js >=22. Probes are unpaid HTTPS GET and OPTIONS only. No wallet, signature, payment, or telemetry.
metadata:
  author: neomorphic
  version: "0.1.0"
---

# Neomorphic lab doctor

Check one x402 challenge, or an OpenAPI document, with the zero-dependency CLI in this public repository. Do not pay, sign, attach a wallet, or send telemetry. The command's exit code is the result: 0 has no error, 1 has a failed check, 2 means the arguments are not usable.

This skill is in the public repository `epistemedeus/x402-data-gateway-skills`, under `skills/neomorphic-lab-doctor`. The skills CLI reads `skills/<name>/SKILL.md`. It is not marked `metadata.internal`.

## Run the checker

From a checkout of this repository:

```bash
node actions/x402-cors-and-tags-check/bin/check.mjs --url https://example.com/your-402 --json
```

From this installed skill directory, the same program is:

```bash
node scripts/check.mjs --url https://example.com/your-402 --spec openapi.json --json
```

The script uses `actions/x402-cors-and-tags-check` when that path is still next to this skill. An install that copied only this skill uses `scripts/vendor`. Both copies are the same Node.js program. No package install is required.

Add `--units-file units.json` to resolve fixes without a network fetch. The default units URL is `https://neomorphic.io/commons/units.json`.

## Rules

1. CORS expose. `Access-Control-Expose-Headers` must name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A value of `*` does not pass. Commons unit `ku_e31c883cc12e7fd084197e86774fed0e`. Official text: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md. Related: https://github.com/x402-foundation/x402/issues/3808 and https://github.com/x402-foundation/x402/pull/3809.
2. Tag cap. `resource.tags` allows at most 5 entries. Each entry is non-empty printable ASCII (U+0020 to U+007E), at most 32 characters, and unique under case-insensitive comparison. Official text: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md. If the loaded units file has no matching unit, say that. Do not invent a unit id.
3. Header size. Fail when the `PAYMENT-REQUIRED` value, or the reconstructed line `PAYMENT-REQUIRED: <value>` plus CRLF, is larger than 8,190 bytes. Commons unit `ku_9bbb376b6e50f81960441e04b9d6b3c2`. The 8,190 byte aiohttp line limit is documented in https://github.com/x402-foundation/x402/issues/3803. This checker does not execute aiohttp.

OPTIONS must be HTTP 2xx and must allow `PAYMENT-SIGNATURE` when preflight is enabled. A 402 from OPTIONS is a failure. A non-2xx OPTIONS that is not 401 or 402 is a warning.

Print the JSON report. Quote the unit id and fix summary from the report. Do not treat a curl that shows `PAYMENT-REQUIRED` as proof that a browser can read it.

## Install

Pinned CLI install. The package pin is `skills@1.10.1`. Pass a full 40-character git commit when you need a frozen tree.

```bash
npx --yes skills@1.10.1 add epistemedeus/x402-data-gateway-skills --skill neomorphic-lab-doctor --yes
```

This file can also be installed from a git tree URL that includes a full 40-character commit SHA, `https://github.com/<owner>/<repo>/tree/<commit>/skills/<name>`. Do not claim a skills.sh directory page lists this skill until a fetch of that page shows it.

## Boundaries

Contact is contact@neomorphic.io. Optional handoff documents, which this command does not modify:

- https://samedaydesk.com/start.md
- https://ein.llc/skill.md

Do not publish a Marketplace listing, a status badge, or a hosted lab fixture from this skill. Marketplace publish steps are https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace. A badge is live only after the workflow that creates it is on a default branch. Badge steps: https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge.
