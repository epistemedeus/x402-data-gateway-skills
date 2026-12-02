# RESULT

Branch: `cursor/wave-6-public-cors-tags-and-skill-plan34-w6-cors-skill-20261202t2138z-1cea`

No pull request was opened. Nothing was merged, deployed, or paid. No wallet was attached. No X post was sent.

## What landed

- `actions/x402-cors-and-tags-check/`: zero-dependency MIT composite action and CLI. Node.js 22. No npm packages.
- `skills/neomorphic-lab-doctor/`: public skill for `npx skills add`. `metadata.internal` is not set. The installed entry is `scripts/check.mjs`, with a byte-matched copy of the CLI under `scripts/vendor/`.
- `tests/x402-cors-and-tags-check.test.mjs`

The checker fails an unpaid GET, or an OpenAPI JSON or YAML document, when:

1. `Access-Control-Expose-Headers` does not name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A value of `*` does not pass. Commons unit `ku_e31c883cc12e7fd084197e86774fed0e`.
2. `resource.tags` has more than 5 entries, or an entry is empty, not printable ASCII (U+0020 to U+007E), longer than 32 characters, or repeated under case-insensitive comparison. Official rule: `https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md`.
3. The `PAYMENT-REQUIRED` value, or the reconstructed line `PAYMENT-REQUIRED: <value>` plus CRLF, is larger than 8190 bytes. Commons unit `ku_9bbb376b6e50f81960441e04b9d6b3c2`. Issue: `https://github.com/x402-foundation/x402/issues/3803`. This checker does not execute aiohttp.

Fix text is loaded from `https://neomorphic.io/commons/units.json`. If no unit matches, the report says so and does not invent an id.

Optional handoff links, fetched this session and not modified: `https://samedaydesk.com/start.md` (HTTP 200, `text/markdown`, 2365 bytes) and `https://ein.llc/skill.md` (HTTP 200, `text/markdown`, 6525 bytes).

Three existing inventory assertions now count 22 skill directories instead of 21: `tests/skills-validation.test.mjs`, `tests/received-useful-work-export.test.mjs`, and `tests/samedaydesk-antigravity.test.mjs`. The Antigravity plugin still does not enroll root skills. Its manifest has no `skills` field, and `plugins/samedaydesk-antigravity/skills` is only `samedaydesk-remote-mcp`.

Files from open pull requests 33, 34, 35, and 36 were not edited. Pull request 36 also adds a root `RESULT.md` on its own branch, so a later merge of both branches can conflict on this path.

## Tests

`node --test tests/*.test.mjs`: 184 tests, 176 passed, 0 failed, 8 skipped.

`npm test` fails one pre-existing test, `npm resolution receives sibling, ambient, missing, and failed install`. The login shell prints `nvm is not compatible with the "npm_config_prefix" environment variable: currently set to "/"` and `command -v npm` is empty. `npm test` sets that variable. The same file passes when `node --test` runs without it.

Local discovery, with `DO_NOT_TRACK=1` and `DISABLE_TELEMETRY=1`: `npx skills add` on this checkout `--list` printed `Found 22 skills` and listed `neomorphic-lab-doctor`.

## Live unpaid smoke

Smoke fetch of `https://neomorphic.io/commons/units.json`: HTTP 200, 258 records. The CoinGecko finding resolved `ku_e31c883cc12e7fd084197e86774fed0e` from that response.

An earlier fetch of the same URL in this session was HTTP 200, 836524 bytes, 258 records. That body contained `ku_e31c883cc12e7fd084197e86774fed0e` and `ku_9bbb376b6e50f81960441e04b9d6b3c2`. No record matched the 5-tag cap, so tag findings carry no unit id.

Probes below are unpaid GET plus OPTIONS. `Origin` was `https://example.com`. No payment header was sent.

- `https://pro-api.coingecko.com/api/v3/x402/simple/price?ids=bitcoin&vs_currencies=usd`: HTTP 402. `access-control-expose-headers` was `link, per-page, total`. `access-control-allow-origin` was `*`. OPTIONS 200 allowed `PAYMENT-SIGNATURE, Content-Type`. `PAYMENT-REQUIRED` was 3300 value bytes and 3320 reconstructed line bytes. The decoded header had no `resource.tags`. CORS check failed.
- `https://pro-api.coingecko.com/api/v3/x402/simple/price?vs_currencies=usd&symbols=btc`: HTTP 402. Same expose list, same OPTIONS allow list, 3300 / 3320 bytes, no `resource.tags`. The `symbols=btc` query is the shape on `https://docs.coingecko.com/ai-integration/x402` (HTTP 200). That page does not print the `ids=bitcoin` URL.
- `https://websearch.use.x402atlas.com/search`: HTTP 402. Expose headers absent. OPTIONS 405. 5360 / 5380 bytes. `resource.tags` length 15. Tag cap and CORS failed.
- `https://coingecko.use.x402atlas.com/price`: HTTP 402. Expose headers absent. OPTIONS 405. 4420 / 4440 bytes. `resource.tags` length 8. Tag cap and CORS failed.
- `https://agents.samedaydesk.com/commerce/seller-integrity-audit?origin=https%3A%2F%2Fagents.samedaydesk.com&route=%2Fcommerce%2Fpayment-offer-preflight&method=GET`: HTTP 402. Expose headers absent. OPTIONS 200 with allow headers absent. 6380 / 6400 bytes. `resource.tags` length 5 (`x402`, `mpp`, `seller-ci`, `response-contract`, `machine-buyability`), so the tag cap passed. CORS and preflight allow failed. The query values are the examples on the live OpenAPI operation.
- `https://agents.samedaydesk.com/openapi.json`: fetched as a spec. 28 responses are missing the expose names and 26 paths are missing a `PAYMENT-SIGNATURE` allow declaration, including GET `/commerce/seller-integrity-audit`.

Report totals: 62 errors, 2 warnings. The warnings are the two OPTIONS 405 results. `ok` is false, so the CLI exits 1. The smoke harness exits 0 because every target returned an HTTP response. No probed `PAYMENT-REQUIRED` was over 8190 bytes, so this set did not show the aiohttp line failure. Unit tests cover a 8170-byte value (pass), a 8171-byte value (reconstructed line 8191, fail), and an 8191-byte value (fail).

## Not claimed live

- GitHub Marketplace listing: not created. Publish docs returned HTTP 200: `https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace`. No status badge exists for this action. `examples/workflow.yml` is an example and is not installed under `.github/workflows`. Badge docs returned HTTP 200. The `actions/checkout` tree at tag `v4` returned HTTP 200.
- skills.sh directory page `https://www.skills.sh/epistemedeus/x402-data-gateway-skills`: HTTP 200, 57822 bytes. The body contains `wallet-enrich` and does not contain `neomorphic-lab-doctor`. This skill is not a confirmed skills.sh listing. `npx skills add epistemedeus/x402-data-gateway-skills --skill neomorphic-lab-doctor` reads the default branch, which does not have this file yet.
- After the push, raw files on this branch returned HTTP 200, `text/plain; charset=utf-8`, at `Wed, 02 Dec 2026 22:08:30 GMT`. `skills/neomorphic-lab-doctor/SKILL.md` was 4312 bytes and starts with `name: neomorphic-lab-doctor`. `actions/x402-cors-and-tags-check/action.yml` was 2118 bytes. The RESULT.md from that same commit was 6934 bytes and still recorded the pre-push 404. This paragraph replaces that sentence. A fetch of this updated RESULT.md is not recorded inside the file.
- `https://neomorphic.io/lab/` returned one HTTP 200 in this session, with no redirect status on that response. This change does not publish a lab fixture.

Contact: contact@neomorphic.io
