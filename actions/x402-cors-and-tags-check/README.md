# x402 CORS and tags check

Version 0.2.0. Zero-dependency MIT GitHub Action and CLI. Research method for the browser check: x-twitter-agentic-research v1.7. It sends an unpaid GET (and, by default, OPTIONS) and reads an OpenAPI document. Every probe sends a QA marker header set to 1. Count those probes as agent traffic. Do not count them as customer revenue. The CLI does not send a wallet, a signature, a payment header, or telemetry.

It fails when any of these is true:

1. `Access-Control-Expose-Headers` does not name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. Commons unit `ku_e31c883cc12e7fd084197e86774fed0e`.
2. `resource.tags` on the decoded `PAYMENT-REQUIRED` object has more than 5 entries, or a tag is empty, not printable ASCII (U+0020 to U+007E), longer than 32 characters, or repeated under case-insensitive comparison.
3. The `PAYMENT-REQUIRED` header value is larger than 8,190 bytes, or the reconstructed line `PAYMENT-REQUIRED: <value>\r\n` is larger than 8,190 bytes.
4. `browser_readable_402` is false on an HTTP 402. The safe budget adds a warning, not an error, when the value or the reconstructed line is above 6,500 bytes and at or under 8,190 bytes.

`browser_readable_402` is the conjunction of these predicates:

- `curl_visible_bazaar_header`: HTTP 402 and the `PAYMENT-REQUIRED` header decodes to an object whose `extensions.bazaar.info` and `extensions.bazaar.schema` are both objects. A JSON body is not an input.
- `browser_exposable_bazaar_header`: `Access-Control-Expose-Headers` explicitly names `PAYMENT-REQUIRED`. A value of `*` fails. Fetch exposes every response header when that list contains `*` and credentials mode is not `include`. When credentials mode is `include`, `*` is a literal header name and does not expose `PAYMENT-REQUIRED`. https://fetch.spec.whatwg.org/#cors-protocol
- `Access-Control-Allow-Origin` is `*` or the probe origin, on the 402 and on a 2xx OPTIONS response.
- OPTIONS `Access-Control-Allow-Headers` includes `payment-signature`, and `Access-Control-Allow-Methods` includes `GET`. A methods value of `*` does not count as `GET`.

A wildcard `*` does not pass check 1. The HTTP transport says `*` does not cover those headers on a credentialed request. Naming `PAYMENT-REQUIRED` explicitly still passes `browser_exposable_bazaar_header` when `*` is also present.

Official sources:

- HTTP transport: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md
- Bazaar tags: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md
- Header size: https://github.com/x402-foundation/x402/issues/3803
- CORS spec issue and pull request: https://github.com/x402-foundation/x402/issues/3808 and https://github.com/x402-foundation/x402/pull/3809

Check 3 measures bytes in this process. It does not execute aiohttp. Issue 3803 documents that aiohttp fails a header line over 8,190 bytes. The reconstructed line adds the 18-byte prefix `PAYMENT-REQUIRED: ` and a CRLF. A value of 8,170 bytes is an 8,190 byte line. It passes the hard limit and warns because it is above the 6,500 byte safe budget. A value of 8,171 bytes fails the line check. The same lengths use this budget: 6,500 or fewer passes, 6,501 through 8,190 warns, and above 8,190 fails. `--strict` turns that warning into a failed process.

Fix text is loaded from https://neomorphic.io/commons/units.json. The CORS finding cites `ku_e31c883cc12e7fd084197e86774fed0e`. The header-size finding cites `ku_9bbb376b6e50f81960441e04b9d6b3c2`. If the loaded file has no unit whose text states the 5-tag cap, the tag finding says so and still cites the bazaar extension. This tool does not invent a unit id.

Contact: contact@neomorphic.io. The published Marketplace listing observed on 2026-12-03 uses tag v0.1.0. This tree is 0.2.0 and is not that published tag.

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
