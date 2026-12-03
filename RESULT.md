# Wave 10 result

Branch `cursor/wave-10-public-mcp-registry-lint-plan34-w10-mcp-registry-lint-20261203t0040z-6cf7` is applied on top of current `origin/main` (`62d9e3f`, which already contains pull requests 42, 43, 44, and 45).

`git merge-base --is-ancestor origin/main HEAD` is true. Main was not pushed. No pull request was opened. Nothing was paid.

## What landed

- `actions/mcp-registry-lint/`: composite action, stdlib CLI, README, MIT license
- `skills/mcp-registry-lint/SKILL.md`
- `templates/mcp-registry/`: `server.json`, `glama.json`, OIDC `mcp-publisher` workflow, README
- `tests/test_mcp_registry_lint.py`
- `docs/wave-10-verification.md`

Wave 9 evidence stays in `docs/wave-9-verification.md`. Wave 10 measurements below are the ones recorded on that branch. They are copied here unchanged.

## Tests

```
python3 -m unittest tests.test_mcp_registry_lint
```

Ran 15 tests in 1.616s. OK. Failures 0. Errors 0.

## Live smoke

Unpaid GET only. Exact bodies and CLI stdout are in `docs/wave-10-verification.md`.

- `https://registry.modelcontextprotocol.io/v0/servers?limit=10`: HTTP 200, 6536 bytes, 10 servers, `isLatest` false on 6 and true on 4
- `https://registry.modelcontextprotocol.io/v0/servers?limit=30`: HTTP 200, 21802 bytes, 30 servers, `isLatest` false on 12 and true on 18
- `https://neomorphic.io/commons/units.json`: HTTP 200, 849489 bytes, 260 records
- CLI `--name ac.compare/air-conditioners --no-units --json`: exit 0, one GET 200, 1 of 2 rows `isLatest` false, `paid` false
- CLI on `templates/mcp-registry/server.json` and `glama.json` with `--no-registry --no-units`: exit 0, 0 findings

Nothing was merged, published, or paid. No wallet was attached.

Contact: contact@neomorphic.io
