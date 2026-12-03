# Wave 9 result

Branch: `cursor/wave-9-public-storefront-and-acp-lint-plan34-w9-storefront-acp-lint-20261202t2356z-167a`.

`git merge-base --is-ancestor origin/main HEAD` is true. Main was not pushed. No pull request was opened. Nothing was paid.

Pull request 41 is applied on top of `origin/main` (`cb1ffc7`, which already contains pull requests 37, 38, and 40). The skill-count conflict is resolved at 27 directories: the 24 from pull requests 38 and 40, plus `x402-wire-watch`, `agent-storefront-lint`, and `acp-feed-lint`. Wave 8 evidence stays in `docs/wave-8-verification.md`.

## Tests

```
python3 -m unittest tests.test_agent_storefront_lint tests.test_acp_feed_lint tests.test_x402_wire_watch tests.test_a2a_card_lint tests.test_mcp_wire_check
```

Ran 68 tests. OK. Failures 0. Errors 0. Counts: storefront 14, ACP feed 9, wire watch 24, A2A card 7, MCP wire 14.

```
node --test tests/*.test.mjs
```

tests 184, pass 176, fail 0, skipped 8. The 8 skips are pre-existing optional checkouts. Exact names are in `docs/wave-9-verification.md`.

Also OK: open-webui documentation tool, 4 tests; documentation release check, careers board, and board-notice Node tests, 53 tests, fail 0; recipe inventory coverage, 2 tests, fail 0. The merchant pin checkout is not on this machine, so the merchant recipe cases were not run.

## Live smoke

Unpaid GET only. Header values were not copied.

- `https://x402.klimalabs.com/api/catalog` through `x402_wire_watch.py --timeout-seconds 40`: exit 1. HTTP 402. `PAYMENT-REQUIRED` value 11560 bytes, field 11578 bytes, line 11580 bytes, header block 11904 bytes, tags 3, `Access-Control-Expose-Headers` absent. Units catalog 258 records. Matched `ku_9bbb376b6e50f81960441e04b9d6b3c2` and `ku_e31c883cc12e7fd084197e86774fed0e`.
- `https://apexfaucet.xyz/auth.md` through `agent_storefront_lint.py --timeout 25 --max-probes 40`: exit 1. Errors 3, warnings 25. `/auth.md` and `/AUTH.md` were both HTTP 200 (6532 bytes). Both billing spellings were HTTP 404. `/api/free/web-read` was HTTP 402 with `PAYMENT-REQUIRED` present (6808 bytes), code `free_get_returns_402`. No unit id was invented. Escalation URLs were cited on those errors only.
- `https://neomorphic.io/llms.txt` through the same storefront lint: exit 0. Errors 0, warnings 2 (`auth_absent`, `billing_absent`). `/llms.txt` HTTP 200, 11062 bytes, no loop finding. `/.well-known/x402` HTTP 200, 217 bytes, legacy `version` 1 and empty `resources`. The passing report did not cite the lab, handoff, or units URLs.

Locked unpaid GET: `https://samedaydesk.com/start.md` HTTP 200, 2365 bytes; `https://ein.llc/skill.md` HTTP 200, 6525 bytes; `https://neomorphic.io/lab/` HTTP 200, 16701 bytes; `https://neomorphic.io/commons/units.json` HTTP 200, 836524 bytes.

Exact commands, probe tables, and wire-watch stdout are in `docs/wave-9-verification.md`.

Contact: contact@neomorphic.io
