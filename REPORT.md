# Public epistemedeus agent repo audit

Audit date: 2026-12-10. Role: VM 24. Contact policy checked here: contact@neomorphic.io.

Scope is the five public agent repositories named for this run:

- https://github.com/epistemedeus/x402-data-gateway-skills at `main`
- https://github.com/epistemedeus/webmcp-lint at `main`
- https://github.com/epistemedeus/a2a-card-lint at `main`
- https://github.com/epistemedeus/mcp-wire-check at `main`
- https://github.com/epistemedeus/x402-url-extractor at `master` (the default branch; this repository has no `main` ref in the ls-remote listing taken for this audit)

No pull request was opened. This file and `findings.json` are the only files added on `research/dec10-w5-public-repo-security`.

## Evidence

Every finding in `findings.json` uses one class: LIVE, FILE_ON_MAIN, PR-FILE, ADMIT-ONLY, source_claim, or DEMAND. Counts below are from commands run on this VM against the commits in the table. FILE_ON_MAIN means a file on that default-branch commit, including `x402-url-extractor` `master`.

| Repository | Default branch | Audited commit | Commit time | Subject |
| --- | --- | --- | --- | --- |
| x402-data-gateway-skills | main | 1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a | 2026-12-03 21:29:08 -0800 | Merge pull request #83 from epistemedeus/codex/connector-install-parity-20261204 |
| webmcp-lint | main | c5e64f78dbd953331989a32c42911c08232a7345 | 2026-12-03 03:59:34 -0800 | Record the exact upstream action provenance |
| a2a-card-lint | main | f7ccf4e466a06a15eb5298fecfa23bbe1c8ccc37 | 2026-12-03 02:19:03 -0800 | Merge pull request #1 from epistemedeus/codex/marketplace-root-v0.1.0 |
| mcp-wire-check | main | ac2c364ae73ea11c22b371f73ec5e2985eebc464 | 2026-12-03 02:19:07 -0800 | Merge pull request #1 from epistemedeus/codex/marketplace-root-v0.1.0 |
| x402-url-extractor | master | 0217bd22e9283b14722594faae102c44cd754aee | 2026-12-04 06:19:25 -0800 | Merge pull request #320 from epistemedeus/codex/wave17-cards-20261204t1340 |

GitHub API `visibility` is `public` for webmcp-lint, a2a-card-lint, mcp-wire-check, and x402-url-extractor. The skills repository default branch was read from `git fetch origin main` and from `git ls-remote` of `https://github.com/epistemedeus/x402-data-gateway-skills.git`, which returned `refs/heads/main` at the SHA above.

Method:

- Text search of each default-branch tree, skipping `.git` and files with a NUL byte in the first 2 KiB, for the ASCII substring `$49` and for email addresses.
- README command paths checked by file existence and, where noted, by running `--help` or the documented unittest module.
- Unpaid MCP `initialize` plus `tools/list` only. No `tools/call`, no payment header, no credential. User-Agent `public-repo-security-audit/2026-12-10 (contact@neomorphic.io)` and header `X-Pilot-QA: 1`. Protocol offered: `2025-06-18`.
- Hint rule used for conformance: `annotations.readOnlyHint` and `annotations.destructiveHint` are both booleans, and they are not both true. The MCP schema fetched for this audit (2025-06-18 ToolAnnotations) says `readOnlyHint` defaults to false and `destructiveHint` defaults to true, and that `destructiveHint` is meaningful when `readOnlyHint` is false. The merchant server additionally comments that a paid tool is `readOnlyHint` false and `destructiveHint` true because settlement can change balances.

`npx skills add`, `claude plugin install`, `npm install`, and `npm start` were not executed.

## $49 strings

ASCII `$49` line counts:

| Repository | Lines containing `$49` | Occurrences |
| --- | --- | --- |
| x402-data-gateway-skills | 1 | 1 |
| webmcp-lint | 0 | 0 |
| a2a-card-lint | 0 | 0 |
| mcp-wire-check | 0 | 0 |
| x402-url-extractor | 0 | 0 |

The one skills hit is a fixture body in `experiments/cold-agent-funnel-v4/test_run_funnel_v4.py` line 223, returned for fixture host `ein.llc` paths `/skill.md`, `/start.md`, and `/llms.txt`:

`Formation is $49.00. Next: https://ein.llc/start.md`

That line is test data. It is still one `$49` string on `main`, so the zero-string check fails for x402-data-gateway-skills and passes for the other four repositories.

## contact@neomorphic.io

User-Agent and `CONTACT` constants in webmcp-lint, a2a-card-lint, and mcp-wire-check are `contact@neomorphic.io`. Those three trees have no other first-party address. webmcp-lint has one fixture address (`pass@example.com`). The skills tree has 358 hits of `contact@neomorphic.io` and zero User-Agent lines that cite a different address. Other `@` hits in the skills tree are test URL userinfo or fixture mailboxes (`example`, `invalid`, `test`), not published contact fields.

x402-url-extractor `master` is mixed:

- `contact@neomorphic.io` occurs 4 times. Shipping uses are `server.js` line 1940 (OpenAPI `info.contact.email`) and `order-payments/wallet.js` line 20 (Neomorphic brand entry). The other two hits are tests.
- `contact@samedaydesk.com` occurs 25 times. Eleven of those lines are shipping source: four User-Agent strings (`morpho-position.mjs:145`, `morpho-market-underwrite.mjs:164`, `morpho-preliquidation-census.mjs:104`, `morpho-preliquidation-shadow.mjs:121`), `platform-health.mjs:46` `correctionEmail`, `directory-verification.mjs:6` default Glama maintainer email, `scripts/page-change-xagent-package.mjs:258`, `order-payments/wallet.js:19`, `.claude-plugin/marketplace.json` lines 8 and 19, and `plugins/samedaydesk-extract/.claude-plugin/plugin.json` line 9. `claude-code-marketplace.test.mjs` line 155 asserts the marketplace owner email is `contact@samedaydesk.com`. The other 14 hits are tests, a fixture, a review log, and a patch.
- `support@ein.llc` occurs on `order-payments/wallet.js` line 19 and on the matching preview test.

Third-party license and upstream notice addresses were counted and left out of this report. They are not Neomorphic contact fields.

## README quickstart

Checked commands and results:

- x402-data-gateway-skills root README table names 20 skills. Each has `skills/<name>/SKILL.md` on `main`. The `skills/` directory also contains 12 other directories that each have a `SKILL.md` and are absent from that table: `a2a-card-lint`, `acp-feed-lint`, `agent-storefront-lint`, `mcp-registry-lint`, `mcp-wire-check`, `mpp-and-ucp-check`, `neomorphic-lab-doctor`, `received-useful-work`, `webmcp-lint`, `x402-bazaar-check`, `x402-cors-and-tags-check`, `x402-wire-watch`. `npx skills add --all` was not run, so whether that CLI installs the extra 12 is insufficient-evidence.
- The two Cursor install-link configs in the skills README decode to `https://samedaydesk.com/mcp` and `https://api.neomorphic.io/commons/mcp`, the same URLs as `.mcp.json` and the README JSON block.
- From the skills repository root, `python3 actions/a2a-card-lint/a2a_card_lint.py --help`, `python3 actions/mcp-wire-check/mcp_wire_check.py --help`, and `python3 actions/webmcp-lint/webmcp_lint.py --help` each exited 0.
- a2a-card-lint `README.md` on its `main` is byte-identical to `actions/a2a-card-lint/README.md` in the skills repository. `SOURCE.json` says `mirror_layout` is `upstream directory copied to repository root`. The README run line is `python3 actions/a2a-card-lint/a2a_card_lint.py --url https://example.com --json`. That path is absent in the standalone tree. Running it exited 2: `No such file or directory`. `python3 a2a_card_lint.py --help` at the standalone root exited 0. The workflow example still points at `epistemedeus/x402-data-gateway-skills/actions/a2a-card-lint@MAIN_OR_TAG`.
- mcp-wire-check has the same copy-through failure. Documented `python3 actions/mcp-wire-check/mcp_wire_check.py` exited 2. `python3 mcp_wire_check.py --help` at the root exited 0. `SOURCE.json` uses the same `mirror_layout` sentence.
- `git ls-remote` tags: a2a-card-lint `v0.1.0` peels to `12c73521b883a58915cf331beac8f5c2778d919c`, which is `refs/heads/codex/marketplace-root-v0.1.0`, and `main` is `f7ccf4e466a06a15eb5298fecfa23bbe1c8ccc37`. mcp-wire-check `v0.1.0` peels to `b1bd52d7d8a2f41f021d7a789ea0168e3035f364` (`refs/heads/codex/marketplace-root-v0.1.0`), and `main` is `ac2c364ae73ea11c22b371f73ec5e2985eebc464`. Tag file contents were not read.
- webmcp-lint README run line `python3 webmcp_lint.py --path page.html --json` matches the root file. `--help` exited 0. `python3 -m unittest test_webmcp_lint.py` ran 51 tests and was OK. `VERSION` in `webmcp_lint.py` is `2.0.0`. Tag `v0.2.0` peels to `main` `c5e64f78dbd953331989a32c42911c08232a7345`. The annotated tag object is `3efd1533b8e44b71ca93e84d64da438ddd15ecbd`.
- x402-url-extractor README local paths for the Claude Code marketplace, Goose, Hermes, and `examples/customer-x402` exist on `master`. The seven `npm run` script names cited in that README exist in `package.json`. Those scripts were not executed.
- The same README states "Twenty pay-per-call tools" (line 82), "25 paid HTTP operations and 22 MCP tools" (line 39), production batch-on "26 paid HTTP / 23 MCP tools" and lockfile-on "27 / 24" (lines 46-47), and "twenty-three exact HTTP method and path pairs" (line 463). Unpaid `tools/list` on `https://agents.samedaydesk.com/mcp` during this audit returned 30 tools, including `extract_batch` and `lockfile_pin_delta`. None of 22, 23, or 24 is 30. HTTP route counts were not re-counted.
- `https://smithery.ai/servers/epistemedeus/x402-data-gateway` and `https://smithery.ai/badge/epistemedeus/x402-data-gateway`, both linked from the extractor README lines 80 and 90, returned HTTP 404. The HTML title was the words Not found and Smithery.
- GitHub Marketplace action URLs for webmcp-lint, a2a-card-lint, and mcp-wire-check returned HTTP 200, and the first 8000 bytes contained no `<title>`. Listing publication is insufficient-evidence.

## Claude connector hints

Live unpaid `tools/list` on 2026-12-10. Every returned tool had boolean `readOnlyHint` and boolean `destructiveHint`. None had both true. `nonconforming` count is 0 on each endpoint.

| Endpoint | serverInfo.name | Tools | readOnly false, destructive true | readOnly false, destructive false | readOnly true, destructive false |
| --- | --- | --- | --- | --- | --- |
| https://agents.samedaydesk.com/mcp | x402-data-gateway | 30 | 25 | 3 | 2 |
| https://samedaydesk.com/mcp | samedaydesk-agent-tools | 7 | 0 | 0 | 7 |
| https://api.neomorphic.io/commons/mcp | io.github.epistemedeus/neomorphic-commons | 5 | 0 | 1 | 4 |
| https://ein.llc/mcp | io.github.epistemedeus/ein-llc | 11 | 0 | 3 | 8 |
| https://agents.samedaydesk.com/mcp/page-change | samedaydesk-page-compare | 1 | 0 | 0 | 1 |

Gateway names with readOnly true and destructive false: `page_change`, `careers_board_cold`. Names with both false: `report_caller_result`, `trial_read`, `recover_paid_result`. The other 25 gateway tools, including `extract_batch` and `lockfile_pin_delta`, are readOnly false and destructive true.

That live gateway split matches `mcp-server.mjs` on extractor `master`: paid tools are forced to `readOnlyHint: false` and `destructiveHint: true` (comment at the assignment: settlement can irreversibly change balances). Free-tool annotations come from `decorateMcpTool` / `mcp-tool-metadata.mjs` and `trialReadMcpAnnotations`. `page-change-mcp.mjs` sets `compare_page_observations` to readOnly true and destructive false, matching the live page-change endpoint.

`https://samedaydesk.com/mcp` is the URL in the skills README and `.mcp.json`. Its seven tools are all readOnly true and destructive false: `check_ai_readiness`, `check_agent_readiness`, `generate_complete_fix_pack`, `plan_taskmarket_delegation`, `browse_taskmarket_tasks`, `track_taskmarket_task`, `project_funnel_evidence`. The server implementation is not in these five repositories, so behavior beyond the names and hints is insufficient-evidence.

Commons tools: `commons.search`, `commons.diagnose`, `commons.ask`, and `commons.answer` are readOnly true and destructive false. `commons.handoff` is readOnly false and destructive false. EIN tools with both false: `assess_formation`, `prepare_application`, `open_paid_intake`. The other eight EIN tools are readOnly true and destructive false, including `draft_authority_letter`. Those two servers' implementations are not in these five repositories. `open_paid_intake` is the paid-named tool whose `destructiveHint` is false. Whether that call settles funds is insufficient-evidence from these repositories. The gateway's own paid tools are the ones marked destructive true.

`docs/commons-diagnose.md` in the extractor repository shows a sample tool `commons.diagnose` with `annotations: { readOnlyHint: true, openWorldHint: true }` and no `destructiveHint`. The live `commons.diagnose` tool does set `destructiveHint` false.

`mcp_wire_check.py` has no `readOnlyHint` or `destructiveHint` checks. Its README check list is initialize, content type, session header, cursor loop, and input schema. A server can pass that checker while omitting both hints. webmcp-lint checks WebMCP `readOnlyHint` and `consequentialHint`. A search of that repository found no `destructiveHint` string. It is a page linter, not an MCP connector server. a2a-card-lint has no tool-hint fields.

## Result

The zero-`$49` check fails only in x402-data-gateway-skills, on one fixture line. Contact strings are consistent with contact@neomorphic.io in the skills repository and the three lint repositories. x402-url-extractor publishes `contact@samedaydesk.com` on User-Agent strings and Claude marketplace manifests, and `support@ein.llc` on the EIN wallet brand. Standalone a2a-card-lint and mcp-wire-check README run paths do not exist in those repositories. The extractor README Smithery URLs returned 404, and its MCP tool counts do not equal the live `tools/list` length of 30. The five advertised MCP endpoints returned explicit, non-contradictory `readOnlyHint` and `destructiveHint` values on all 54 tools observed. The wire checker does not test those fields, and the commons diagnose sample omits `destructiveHint`.
