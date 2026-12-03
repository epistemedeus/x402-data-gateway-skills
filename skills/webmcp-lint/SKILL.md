---
name: webmcp-lint
description: Lint HTML, JavaScript, and TypeScript, or an unpaid GET of a live page, for document.modelContext.registerTool. Checks inputSchema, annotations.readOnlyHint, annotations.consequentialHint, and AbortSignal cleanup, and warns on deprecated navigator.modelContext. Use before publishing an agentic storefront or MCP site.
license: MIT
compatibility: Requires Python 3. Local files or unpaid HTTPS GET only. No wallet, payment, or telemetry.
metadata:
  author: neomorphic
  version: "0.1.0"
---

# Lint a WebMCP registration

Lint one file, directory, or origin with the zero-dependency CLI in this public repository. Do not pay, sign, attach a wallet, or send telemetry. The command exit code is the result: 0 has no error, 1 has a failed check, and 2 means the arguments are not usable.

This skill is `skills/webmcp-lint` in `epistemedeus/x402-data-gateway-skills`. `npx skills add` discovers `skills/<name>/SKILL.md`. It is not marked `metadata.internal`.

The published call shape comes from the Web Machine Learning Community Group report at https://webmachinelearning.github.io/webmcp/ :

`document.modelContext.registerTool({ name, description, inputSchema, annotations, execute }, { signal })`

`signal` is an `AbortSignal`. Aborting it unregisters the tool. `navigator.modelContext` is the deprecated surface. Chrome's note is https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools . The Community Group report is not a W3C Recommendation.

## Run the checker

From a checkout of this repository:

```bash
python3 actions/webmcp-lint/webmcp_lint.py --path page.html --json
python3 actions/webmcp-lint/webmcp_lint.py --url https://example.com --json
```

`https://example.com` is a placeholder. `--url` sends GET only, with `X-Pilot-QA: 1` and a User-Agent that cites contact@neomorphic.io. It may GET up to 6 script URLs from that page. `--path` does not fetch script tags. Pass the script files yourself, or pass a directory of `.html`, `.js`, `.jsx`, `.ts`, and `.tsx` files.

A skill-only install copies this directory and does not copy `actions/`. Clone the repository, or use a git tree that contains `actions/webmcp-lint`, before running the command.

## Rules

1. On each `document.modelContext.registerTool` call, require `inputSchema`, `annotations.readOnlyHint`, `annotations.consequentialHint`, `execute`, and a second argument object with `signal`. Boolean hints must be the literals `true` or `false`.
2. Warn on `navigator.modelContext` and print a migration that uses `document.modelContext.registerTool` and `{ signal }`.
3. On an agentic or MCP page with neither call, warn and print a 15 line starter. The finding names https://neomorphic.io/lab/conformance-index/ as optional reading. Do not fetch that index from this command unless you are already checking that URL yourself.

`--agentic` forces rule 3. `--no-agentic` skips it. `--strict` makes warnings fail the process.

## Install

Default-branch install, after this skill is on the default branch:

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill webmcp-lint --yes
```

This file can also be installed from a git tree URL for the branch that contains it. Do not claim a skills.sh directory page lists this skill until a fetch of that page shows it.

## Boundaries

Contact is contact@neomorphic.io. The optional index, which this command does not modify:

- https://neomorphic.io/lab/conformance-index/
