# Wave 11 verification

Recorded 2026-12-03 on the Cursor VM. Probes were unpaid HTTP GET. No install command was run. No candidate was posted. `network_write` is false on every Commons envelope below.

`origin/main` is `62d9e3f2cab4cb02ade1c216be14ccbd07c56998`. `git merge-base --is-ancestor origin/main HEAD` is true.

Pull request 46 is applied as `6582eb0` and `7e0024a`. Those commits add `actions/mcp-registry-lint/`, `skills/mcp-registry-lint/SKILL.md`, `templates/mcp-registry/`, `tests/test_mcp_registry_lint.py`, and `docs/wave-10-verification.md`. The cherry-pick of `58524bd` conflicted only in `RESULT.md`. The resolution is `7e0024a`.

## Unit tests

```
python3 -m unittest discover -s tests -p 'test_*.py'
```

```
Ran 106 tests in 39.127s
OK
```

Failures: 0. Errors: 0. The 106 methods are:

- `tests/test_commons_candidate.py`: 6
- `tests/test_external_signal_collector.py`: 4
- `tests/test_action_branding.py`: 1
- `tests/test_a2a_card_lint.py`: 8
- `tests/test_mcp_wire_check.py`: 15
- `tests/test_x402_wire_watch.py`: 28
- `tests/test_mcp_registry_lint.py`: 15
- `tests/test_acp_feed_lint.py`: 11
- `tests/test_agent_storefront_lint.py`: 16
- `tests/test_wave9_research_evidence.py`: 2

```
node --test tests/*.test.mjs
```

tests 185, pass 177, fail 0, skipped 8. The 8 skips are the existing optional checkouts (Hermes, ein-llc-lean, and the two merchant pins). They were skipped before this branch.

```
node --test --test-name-pattern "recipe inventory covers|inventory rejects|skills pin" tests/recipes/cases/00-inventory.test.mjs
```

tests 3, pass 3, fail 0. The merchant-pin test in that file was not run. `S88_MERCHANT_SOURCE_DIR` is unset and `../x402-url-extractor` is absent.

Also run on this tree, and not touched by the later assertion cleanup:

```
node --test consumers/documentation-release-check/check.test.mjs plugins/public-careers-board/distribution.test.mjs skills/public-careers-board/recipe/boards.public.test.mjs plugins/public-careers-board/skills/public-careers-board/recipe/boards.public.test.mjs experiments/board-notice/test/state-cleanup.test.mjs experiments/board-notice/test/journey.test.mjs
```

tests 61, pass 61, fail 0.

```
( cd consumers/open-webui-documentation && python3 -m unittest test_documentation_tool )
```

Ran 4 tests. OK.

`consumers/blockchainiq-vercel` has no `node_modules`, so its npm test was not run. The recipe cases that import the pinned merchant checkout were not run.

## Seven actions and seven skills

Marketplace `branding.icon` and `branding.color` are present on all 7 `action.yml` files. `tests/test_action_branding.py` locks the icon and color sets.

| Action | Icon | Color | Matching skill |
| --- | --- | --- | --- |
| `actions/a2a-card-lint/action.yml` | shield | blue | `skills/a2a-card-lint/SKILL.md` |
| `actions/acp-feed-lint/action.yml` | list | blue | `skills/acp-feed-lint/SKILL.md` |
| `actions/agent-storefront-lint/action.yml` | search | blue | `skills/agent-storefront-lint/SKILL.md` |
| `actions/mcp-registry-lint/action.yml` | search | blue | `skills/mcp-registry-lint/SKILL.md` |
| `actions/mcp-wire-check/action.yml` | activity | blue | `skills/mcp-wire-check/SKILL.md` |
| `actions/x402-cors-and-tags-check/action.yml` | shield | blue | `skills/x402-cors-and-tags-check/SKILL.md` |
| `actions/x402-wire-watch/action.yml` | watch | blue | `skills/x402-wire-watch/SKILL.md` |

`skills/x402-cors-and-tags-check/SKILL.md` is MIT, `metadata.author` is `neomorphic`, and `metadata.internal` is absent. The skill directory count is 29. `tests/skills-validation.test.mjs`, `tests/samedaydesk-antigravity.test.mjs`, `tests/received-useful-work-export.test.mjs`, and `tests/recipes/inventory.json` expect 29.

## Commons candidate

`--report-to-commons` is off unless the flag or `INPUT_REPORT_TO_COMMONS` is set. The builder does not import `urlopen`. A passing check emits `units: []`. A warning emits no unit. A finding whose loaded unit id is present is not copied into a new id. A pinned id missing from the loaded file is skipped with `known-unit-not-in-catalog`. The envelope sets `publish` to false and `network_write` to false. The unit object has no `publish` field. `neomorphic:author` is `{ "kind": "unsigned" }`.

Local unpaid CLI, no units fetch:

```
node actions/x402-cors-and-tags-check/bin/check.mjs \
  --spec actions/x402-cors-and-tags-check/examples/openapi-fail.json \
  --units-file /tmp/wave11-smoke/units.json --json
```

Exit 1. `errorCount` 3. `commonsCandidates` absent.

The same command with `--report-to-commons` exits 1. Envelope `publish` false, `network_write` false, one unit: `openapi/x402-cors-and-tags-check/openapi_tags_over_cap`, id `ku_947b2195080db941c59500218d262d31`, author unsigned. The pinned CORS id stayed on the matched finding and was not replaced.

The passing spec `examples/openapi-pass.json` with `--report-to-commons` exits 0 and the envelope `units` array is empty.

Loopback, `--no-units --json --report-to-commons`:

- A2A card missing `name`: exit 1, `errorCount` 1, `publish` false, 1 unit, `network_write` false
- MCP tool missing `inputSchema`: exit 1, `errorCount` 1, `publish` false, 1 unit, `network_write` false
- x402 wire watch, 6 `resource.tags`, flag absent: exit 1, `commonsCandidates` absent
- same wire watch with the flag: exit 1, `publish` false, 1 unit, `network_write` false
- wire watch HTTP 200 with the flag: exit 0, `units` empty

## External signal

```
python3 tools/external_signal_collector.py --json
```

Collected at `2026-12-03T01:48:03Z`. `network_write` false. `installs_performed` 0. `--with-traffic` was not passed. `traffic.requested` is false and `traffic.fetched` is false. `push_access` is false.

Separate unpaid GETs at `Thu, 03 Dec 2026 01:48:22 GMT` through `01:48:24 GMT`, user agent `external-signal-collector/0.1.0 (unpaid read-only; contact@neomorphic.io)`:

- `https://skills.sh/api/search?owner=epistemedeus`: HTTP 400, `application/json`, 47 bytes, SHA-256 `4ab3359f9b88b244d15f713ecd380d3260d1268c45543f7fb31bf44949c8e378`. Body: `{"error":"Query must be at least 2 characters"}`.
- `https://www.skills.sh/epistemedeus/x402-data-gateway-skills`: HTTP 200, `text/html; charset=utf-8`, 57822 bytes, SHA-256 `4064088d36673d34000517268e890b1e464fdf7d44e8387f1eab95b42465215f`. Response `date` was `Wed, 02 Dec 2026 22:06:51 GMT`. The page text includes `8 total installs`.
- `https://api.github.com/repos/epistemedeus/x402-data-gateway-skills`: HTTP 200, `application/json; charset=utf-8`, 6293 bytes, SHA-256 `608cd04582e0078075d185007091e21501e0b871cc9863195ae42df53bae5a95`. `last-modified` `Wed, 25 Nov 2026 03:39:35 GMT`. stars 0, forks 0, `open_issues_count` 9 (this GitHub field includes pull requests), `watchers_count` 0, `subscribers_count` 0.
- `https://neomorphic.io/commons/units.json`: HTTP 200, `application/json; charset=UTF-8`, 849489 bytes, SHA-256 `498caf5d53f8816a9cb8baa5f3058cd736c96b4c6bb08acb9309a01475aeb546`. `last-modified` `Thu, 03 Dec 2026 01:00:16 GMT`. `data` has 260 records. The file has no batch id. The newest `neomorphic:observed_at` is `2026-12-02`, and 78 records share it.
- `https://api.neomorphic.io/api/lab/v1/telemetry/summary`: HTTP 404, `application/problem+json; charset=utf-8`, 412 bytes, SHA-256 `dd6f40d2692c84704339224d710516f25cf2bc5194ee9ab7266b647a2681cad4`. `type` is `https://neomorphic.io/lab/problems/experiment_not_found`, `title` is `Experiment Not Found`, and `detail` says no experiment slug `telemetry`. The scorecard continues with `deployed` false.

Exact owner search after the directory listing. `installs` is set only when `source` is `epistemedeus/x402-data-gateway-skills` and `skillId` matches. `search_count` can be higher because the search is fuzzy. Those extra rows were not counted.

- `agent-surface-budget-audit`: installs 1, search count 1
- `company-enrich`: installs 1, search count 1
- `opengraph-image`: installs absent, search count 0
- `repo-security-scan`: installs 1, search count 3
- `schema-generate`: installs 1, search count 1
- `transaction-receipt`: installs 1, search count 1
- `wallet-enrich`: installs 1, search count 2
- `wallet-policy-safety`: installs 1, search count 1
- `web-extract`: installs 1, search count 2

The seven exact installs sum to 7. The directory text says 8 total installs. `opengraph-image` has no exact search hit, so its installs value stays absent.

Latest observed cohort, 78 ids, `neomorphic:observed_at` `2026-12-02`:

```
ku_02388e9211a4ec60ca4c14fa68fc7fa3
ku_062af69890b1c6ecff66b56c73c933e9
ku_0cbf4bdb7f2a5402568bfa0cf9ae38b2
ku_0e88c3730c5f79df1c427e187c9b7db9
ku_0f40fb6e6ecd8935d88b3d9b7f54ed2b
ku_0f9e63faab5dc4795b137c1f63ecacb0
ku_106b2f9e02ba566d3c79ee39abd5f29c
ku_133628a76f417289211ed54609df9c1b
ku_1f9b9a528c67227bf21b4ab8465ed7ca
ku_1fcd35eb64ac9e5be5168a61c9fcf597
ku_258d1c07e661a26bacf5ea2c7104d108
ku_2afb400419a2b431100a1283a4f2e9a7
ku_2d9d04322ff17a493e24bef85abac297
ku_2dac8448eaf492042bd171514af2c75a
ku_2efed216a54b54d5d4d5ca1d91a488e4
ku_2f52ee11c33b57d624a7224eb5360c01
ku_309ebdc1293777ee038d907fb5765cc1
ku_332f405f4d10e0729a2d525e2c1a8011
ku_350efd6dc4ce43679a255cd43dbb50cd
ku_36fc5ee6f046f271bd20391b61da3bca
ku_370413cf3b00c29ab5739ab01817d200
ku_3da1919927e34d647f5afe8713badcec
ku_3e6b3d2ce3a16ec8d2f05811e8197afa
ku_459f230d267d0b6968fbe926c4e58c99
ku_47b699b7efe27b37e084004bbcf61718
ku_4bd02f317b188deb5e123df2e2b63387
ku_51fd9372cd1229d7d45535f7eab5e0cc
ku_52e97d0d0704d4d578aa48ac5ae69a21
ku_57087ef10127888ef9aa5e67d654c48a
ku_57f2af974e3b9b9f5c8f6492371ae4be
ku_58042beb4ce674332f66100d83532ac8
ku_5bd7ad03010d9785e95c5fd614316e80
ku_642f35facb62e5093853c293b4f19707
ku_672e514f63fbfb110ea83d25bfb40d2b
ku_6a4bb6b4a80b2d69f860189124463ed9
ku_6bd3376a4be4c44ae8d53ae3fe40fa75
ku_6c59293ebbc07e0f0915995b26d1853f
ku_6dcf3d307fd39c1b790949064bd2dbd2
ku_75071fdc4fab64448098d6db05db23ba
ku_7a8e10ec0cfcea532d2f458db4754a04
ku_7fa1b7087eb311694969f9b3092574c9
ku_876f08e4d7da2e881577fb00be994241
ku_8c27f5409e96f3d60251d1471285b3c6
ku_8e762a21636884247a56eb3a5da5d672
ku_90b81fcac3d77176acebb601ec652a74
ku_9434f5308b8e2776a747bbf717ca8928
ku_94f5e98de68edde17111941e72721e1c
ku_96116507016d1ebf9eb562c0465d2321
ku_96cc1736849d54c13e1e02a368348217
ku_9814c650f51362f5728168fbda7c65c7
ku_9d95d7bcdc88085b1ef824091d324149
ku_9fb9a154265efd3b7ad775969cf1abbe
ku_a1c7269e83d9eb6f2926a361a6cc9590
ku_a29dde184f1beb5526f3de0fbb554fa9
ku_a76e3ef01a403483d52c996aa360745c
ku_a7909a820fc4fc7faf861b8c3187f3db
ku_a9aa9435d28a459bd37b30f84528e1f8
ku_a9cf9cd2eb8ce065ab476698a238ac9a
ku_ace5a38661ce7026b33c4665577390f4
ku_af4c8856fb98cfe1b4cced14f965fbe7
ku_b096b98b9d216c00464cd1b0a329de8e
ku_b2694dfde76e976248fdd3cbfedd24e1
ku_bb127eb7e1ad3ddb9778300fb9cfe819
ku_bbfd31cf151817deeda87bd2220a2437
ku_c1a1cebf5788ffa74c8286de4939fa30
ku_c807ac1b4fd11593e176940328461a0c
ku_c91039454e1205de39ed88ba65e250af
ku_cb768857c9c21381520e866b80f1aa60
ku_db1f945cd640b2906c441e6926835c70
ku_db29346adc68e9bdd14ed0bac9ecf745
ku_db43ddb8af3642a032366b4e9ae88648
ku_dd169795a17c8b8ef5093ed6ba9ec443
ku_ddab9939102aeb6ee6ab999e0fb09703
ku_deba25297f5842bee7192aff3838ffff
ku_eb0898b1e1b780fe130aac76c01dfc45
ku_ed021d59ebe6bc60bd8b3900c4804509
ku_ed0356e7460ddbbf570a09fb8ebe7b10
ku_f9bad4f6d73b52dd123773072aa42bdb
```

Contact: contact@neomorphic.io
