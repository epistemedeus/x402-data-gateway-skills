# x402 CORS and tags check

Zero-dependency MIT GitHub Action and CLI. It sends an unpaid GET (and, by default, OPTIONS) and reads an OpenAPI document. It fails when any of these is true:

1. `Access-Control-Expose-Headers` does not name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. Commons unit `ku_e31c883cc12e7fd084197e86774fed0e`.
2. `resource.tags` on the decoded `PAYMENT-REQUIRED` object has more than 5 entries, or a tag is empty, not printable ASCII (U+0020 to U+007E), longer than 32 characters, or repeated under case-insensitive comparison.
3. The `PAYMENT-REQUIRED` header value is larger than 8,190 bytes, or the reconstructed line `PAYMENT-REQUIRED: <value>\r\n` is larger than 8,190 bytes.

A wildcard `*` does not pass check 1. The HTTP transport says `*` does not cover those headers on a credentialed request.

Official sources:

- HTTP transport: https://raw.githubusercontent.com/x402-foundation/x402/main/specs/transports-v2/http.md
- Bazaar tags: https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md
- Header size: https://github.com/x402-foundation/x402/issues/3803
- CORS spec issue and pull request: https://github.com/x402-foundation/x402/issues/3808 and https://github.com/x402-foundation/x402/pull/3809

Check 3 measures bytes in this process. It does not execute aiohttp. Issue 3803 documents that aiohttp fails a header line over 8,190 bytes. The reconstructed line adds the 18-byte prefix `PAYMENT-REQUIRED: ` and a CRLF. A value of 8,170 bytes is a 8,190 byte line and passes. A value of 8,171 bytes fails the line check.

Fix text is loaded from https://neomorphic.io/commons/units.json. The CORS finding cites `ku_e31c883cc12e7fd084197e86774fed0e`. The header-size finding cites `ku_9bbb376b6e50f81960441e04b9d6b3c2`. If the loaded file has no unit whose text states the 5-tag cap, the tag finding says so and still cites the bazaar extension. This tool does not invent a unit id.

The CLI does not send a wallet, a signature, a payment header, or telemetry. Contact: contact@neomorphic.io.

Optional handoff links. This repository does not change those sites:

- https://samedaydesk.com/start.md
- https://ein.llc/skill.md

## CLI

Requires Node.js 22 or newer, the version this repository tests. No npm install. The GitHub-hosted runner must provide `node` on PATH.

```bash
node actions/x402-cors-and-tags-check/bin/check.mjs \
  --url https://example.com/your-402 \
  --spec openapi.json \
  --json
```

`--units-file units.json` reads a local copy. `--catalog catalog.json` compares live `resource.tags` with a discovery document that has `items[].resource` and `items[].tags`. `--no-preflight` skips OPTIONS. `--strict` fails warnings too. Exit 0 means no error. Exit 1 means a check failed. Exit 2 means the arguments are not usable.

Passing examples and failing examples live in `examples/openapi-pass.json` and `examples/openapi-fail.json`.

## GitHub Action

```yaml
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/x402-data-gateway-skills/actions/x402-cors-and-tags-check@<ref>
        with:
          urls: https://example.com/your-402
          specs: openapi.json
```

Replace `<ref>` with a commit or tag you have reviewed. A full example is `examples/workflow.yml`. The job log prints the Commons unit id and the fix loaded from units.json.

This commit does not publish the action to GitHub Marketplace. The publish steps are at https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace. A status badge exists only after a workflow file is on the default branch of the repository that runs it. Badge steps: https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge.

Placeholder badge, not a live image. `OWNER` and `REPO` are not a real repository:

```markdown
[![x402 CORS and tags check, Commons unit ku_e31c883cc12e7fd084197e86774fed0e](https://github.com/OWNER/REPO/actions/workflows/x402-cors-and-tags.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/x402-cors-and-tags.yml)
```

## OpenAPI

JSON is parsed with `JSON.parse`. YAML supports common OpenAPI block style, quoted scalars, and one-line flow collections. Anchors, aliases, and tags are refused so a document is not silently misread. A 402 response must declare `Access-Control-Expose-Headers` naming both payment headers, and the path must declare `Access-Control-Allow-Headers` naming `PAYMENT-SIGNATURE`. Header examples are checked for the tag cap and the 8,190 byte limit.
