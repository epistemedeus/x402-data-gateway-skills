# Wave 7 result

Branch: `cursor/wave-7-public-mcp-a2a-actions-and-skills-20261202`
Base: `origin/main` at `ec78783`
Pull request: not opened
Main: not pushed

## What landed

- `actions/mcp-wire-check/`: composite action, stdlib CLI, README, MIT license
- `actions/a2a-card-lint/`: composite action, stdlib CLI, README, MIT license
- `skills/mcp-wire-check/SKILL.md`
- `skills/a2a-card-lint/SKILL.md`
- `tests/test_mcp_wire_check.py` and `tests/test_a2a_card_lint.py`
- skill inventory expectations updated from 22 to 24 in the three existing tests that hardcode the count
- `docs/wave-7-verification.md`

Root `README.md` was not edited. `actions/x402-cors-and-tags-check/` and `skills/neomorphic-lab-doctor/` were not edited.

## Tests

Python unittest on 2026-12-02:

```
python3 -m unittest tests.test_mcp_wire_check tests.test_a2a_card_lint
```

Ran 19 tests. OK. Failures 0. Errors 0. The 19 tests are 13 MCP cases and 6 A2A cases.

Node, same checkout:

```
node --test tests/*.test.mjs
```

184 tests, 176 passed, 0 failed, 8 skipped. The skips are pre-existing optional checkout and merchant tests that need local roots not present on this VM.

## Live smoke

Four unpaid read-only checks, all exit 0. No `tools/call`. `paid` is false on every report. Exact stdout is in `docs/wave-7-verification.md`.

- `https://mcp.deepwiki.com/mcp`: initialize and tools/list HTTP 200, negotiated `2025-06-18`, 3 tools, 3 boolean schema warnings
- `https://mcp.context7.com/mcp`: negotiated `2025-06-18`, 2 tools, 0 findings
- `https://gitmcp.io/docs`: negotiated `2025-03-26` from an offer of `2025-06-18`, 5 tools, 5 boolean schema warnings, session present and valid (length 64)
- `https://weverlabs.com/.well-known/agent-card.json`: GET 200, generation 0.3, header block 1073 bytes, 0 findings

A second DeepWiki run loaded `https://neomorphic.io/commons/units.json` and quoted unit `ku_66fef3232ff2023bba503699407767c4` with `catalogMatch` true. Exit 0.

## Notes

Open pull request 36 also edits root `RESULT.md`. The wave 6 text replaced by this file remains at commit `ec78783`. Open pull request 34 adds `skills/neomorphic-commons-help/`, so the skill count of 24 matches current `main` and needs a recount if that pull request merges first.

Nothing was merged, deployed, or paid. No wallet was attached. Nothing was posted on X. No usage telemetry was sent.

Contact: contact@neomorphic.io
