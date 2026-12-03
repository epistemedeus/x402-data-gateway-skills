# Marketplace split plan

Contact: `contact@neomorphic.io`.

This document is the reproducible plan for three public mirror repositories. It is a specification plus a local dry run. The dry run archives bytes from this repository, checks them, and deletes the temp directory. It creates no GitHub repository, pushes no mirror, drafts no release, and accepts no Marketplace developer agreement.

Single source stays `actions/<name>/` in `epistemedeus/x402-data-gateway-skills`. A mirror is a byte copy of that directory, placed at the mirror repository root, plus one generated `SOURCE.json`.

Pinned upstream commit: `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e`.

## Why this monorepo does not list the actions

`experiments/distribution-activation-v1/RELEASE-RUNBOOK.md` records the GitHub Marketplace rule: the repository contains one action metadata file, `action.yml` or `action.yaml`, at the repository root. This repository keeps its actions at `actions/<name>/action.yml`. A release of this repository does not list them.

The three flagship metadata files already use `$GITHUB_ACTION_PATH`, which is the directory that contains `action.yml`. Copying that directory to a repository root needs no path rewrite.

| Action directory | `name` | Author field | Branding | Run line |
| --- | --- | --- | --- | --- |
| `actions/x402-cors-and-tags-check` | x402 CORS and tags check | neomorphic | shield, blue | `node "$GITHUB_ACTION_PATH/bin/check.mjs"` |
| `actions/mcp-wire-check` | MCP wire check | SameDayDesk | activity, blue | `python3 "$GITHUB_ACTION_PATH/mcp_wire_check.py" --from-env` |
| `actions/a2a-card-lint` | A2A card lint | SameDayDesk | shield, blue | `python3 "$GITHUB_ACTION_PATH/a2a_card_lint.py" --from-env` |

The CORS checker imports `node:` built-ins and relative files inside its own directory. It has no `package.json`. The two Python checkers import the standard library only.

The three `LICENSE` files are the same bytes, SHA-256 `c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c`. The copyright line in that file is SameDayDesk. The mirror copies those bytes. It does not rewrite the copyright to match the `author` field.

## Name collision

On 2026-12-03 this run sent unpaid GET requests with `User-Agent: Pilot-XResearch-v2/1.0 (contact@neomorphic.io)` and `X-Pilot-QA: 1`.

| URL | Status |
| --- | --- |
| `https://github.com/marketplace/actions/x402-cors-and-tags-check` | 404 |
| `https://github.com/marketplace/actions/mcp-wire-check` | 404 |
| `https://github.com/marketplace/actions/a2a-card-lint` | 404 |
| `https://github.com/marketplace/actions/mcp-registry-lint` | 200 |

The 200 page title is the slug `mcp-registry-lint` on GitHub Marketplace. Its `og:description` is `Validate MCP server manifests against the official MCP Registry schema. Dependency-free; requires only Python 3`. The HTML contains the account name `baobabcat`. This plan does not treat that listing as ours, and it does not rename `actions/mcp-registry-lint`.

`GET https://api.github.com/repos/epistemedeus/x402-cors-and-tags-check`, and the same path for `mcp-wire-check`, `a2a-card-lint`, and `mcp-registry-lint`, each returned HTTP 404 and `{"message":"Not Found",...}`.

`mcp-registry-lint` is excluded from the three mirrors because the Marketplace slug is already taken. The three flagship slugs returned 404.

## Proposed mirrors

| Proposed repository | Root `name` | Upstream path |
| --- | --- | --- |
| `epistemedeus/x402-cors-and-tags-check` | x402 CORS and tags check | `actions/x402-cors-and-tags-check/` |
| `epistemedeus/mcp-wire-check` | MCP wire check | `actions/mcp-wire-check/` |
| `epistemedeus/a2a-card-lint` | A2A card lint | `actions/a2a-card-lint/` |

Each mirror repository, when a human creates it later, holds:

- the upstream files, same bytes, at the repository root
- exactly one `action.yml`
- zero `action.yaml`
- `SOURCE.json`, the only file that is not a byte copy

`SOURCE.json` shape:

```json
{
  "contact": "contact@neomorphic.io",
  "upstream_repo": "epistemedeus/x402-data-gateway-skills",
  "upstream_path": "actions/<name>",
  "upstream_sha": "0c310e8d859ba4e35f5c376c1c8a602bedd95b0e",
  "mirror_layout": "upstream directory copied to repository root",
  "publish": false
}
```

`publish` stays false in this plan. A later human publish follows `experiments/distribution-activation-v1/RELEASE-RUNBOOK.md` inside the mirror repository, after the owner accepts the Marketplace developer agreement in the GitHub form. This plan does not accept that agreement.

Maintenance order when a later main commit changes an action:

1. Edit only `actions/<name>/` in this repository.
2. Merge that change to `main`.
3. Recompute the SHA-256 manifest for that directory at the new `main` SHA.
4. Run the dry run below against the new SHA.
5. A human, in a separate step that this plan does not run, replaces the mirror tree with the staged root and commits `SOURCE.json` with the new `upstream_sha`.

Mirror-side edits are not merged back. The next sync replaces the mirror tree from this repository.

## SHA-256 manifest at `0c310e8`

Recompute these if `main` moves. The dry run fails when a staged file hash differs.

### `a2a-card-lint` (4 files)

| Path under `actions/a2a-card-lint/` | SHA-256 |
| --- | --- |
| `a2a_card_lint.py` | `975809a33a5f077a94c23341d0e3c01a849a63a2d4b87b6a8da8cb792dceffc1` |
| `action.yml` | `8ead46d42f592044514b3882ad02a74787c2cd415d26b7958b0505e61cb7d826` |
| `LICENSE` | `c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c` |
| `README.md` | `ce52f8a7bc7e637ff201f0e61e4c595f9f0ba4def8e667bb108278a4aa4ab24f` |

### `mcp-wire-check` (4 files)

| Path under `actions/mcp-wire-check/` | SHA-256 |
| --- | --- |
| `action.yml` | `9e6729cc8aaab591df5e4e16ceecb3f567278c99f729f8eee07ea3fbfc171518` |
| `LICENSE` | `c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c` |
| `mcp_wire_check.py` | `2a56f6a24993718ab9d512b87c340ddce83f716e7d2eb20ffaba74beb76cba6f` |
| `README.md` | `d5dc62cd5fe829340172799b675a892eda90e39d7e4b20936a321af16639cf59` |

### `x402-cors-and-tags-check` (17 files)

| Path under `actions/x402-cors-and-tags-check/` | SHA-256 |
| --- | --- |
| `action.yml` | `77173b5665daa2a7cc6f0a58d7459b9878897f5d39be9946090e7ff26b1f5105` |
| `bin/check.mjs` | `c73852386583bdd373be8361fe2c326a0b624f36b9bc52fd7e9bd9de60f86d53` |
| `examples/openapi-fail.json` | `f812e6fb08ebb9736dc9a43ceb9758b3a912cc583ed58d3b0caf9b0cc525c57d` |
| `examples/openapi-pass.json` | `d50086133bf642898bd868f16c4fe0e471817a43b73f70a35a2daaa2f5021db0` |
| `examples/workflow.yml` | `2f5df758ea74ebc6f39e176e16eaad471e6f1a67733fbd0c896f9517cedcb5e6` |
| `lib/catalog.mjs` | `6558138ea378352b24f061164c2ede5ee70ecf4c589b987eed033e6e162e9f86` |
| `lib/cli.mjs` | `db4c0762777ed1a93235817ae28cfd80c0d74be3af2577fbff8b2c006fde1afd` |
| `lib/commons-candidate.mjs` | `1cf20d9b42f6d94d0069adace85728bcb768b230c5ae60e7b127fc8c8b03948c` |
| `lib/constants.mjs` | `c258d7474ea6228d612dc99b8aa0ac889ca3bc09a1eafafcd161c1eaae11fb24` |
| `lib/openapi.mjs` | `d2627a778e35d13415476e1b1d2de537fa8af2813bba1229c12369b885b6754d` |
| `lib/probe.mjs` | `b7fb8aedc93adfdd0c719ab45118dd7faaa0eeebe33419018fc26f9776fd0ea7` |
| `lib/rules.mjs` | `20ac35a339787eb6c90d00e34981846502b4e36e75abe14c8a99c2c0ce1e4e4e` |
| `lib/units.mjs` | `608f938b2ebfe4c580f5cb082d31098fb0c48430087342eee370c20fcb8572e9` |
| `lib/yaml.mjs` | `7304e5ae547807dd200772356a35488f0334a5831876089fc2026331c7852edf` |
| `LICENSE` | `c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c` |
| `README.md` | `893b877c81df5e4e44ad78cd1eb67483a5b7ab7b063773fbc7d08807fcd5ad54` |
| `test/smoke.mjs` | `bd357e88d77ecef09ac3ced64b1b0ebda5a96bc0af44eaa601912fa15a9a7deb` |

## Dry run

Run from a checkout of this repository. The script reads `git archive` at the pinned SHA. It does not call `gh repo create`, `git push`, or the GitHub contents API.

```bash
set -euo pipefail
SOURCE_SHA=0c310e8d859ba4e35f5c376c1c8a602bedd95b0e
test "$(git rev-parse "$SOURCE_SHA")" = "$SOURCE_SHA"
python3 - << 'PY'
import hashlib, os, subprocess, tempfile, pathlib, shutil, sys
source = "0c310e8d859ba4e35f5c376c1c8a602bedd95b0e"
names = ("x402-cors-and-tags-check", "mcp-wire-check", "a2a-card-lint")
expect = {
    "a2a-card-lint": {
        "a2a_card_lint.py": "975809a33a5f077a94c23341d0e3c01a849a63a2d4b87b6a8da8cb792dceffc1",
        "action.yml": "8ead46d42f592044514b3882ad02a74787c2cd415d26b7958b0505e61cb7d826",
        "LICENSE": "c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c",
        "README.md": "ce52f8a7bc7e637ff201f0e61e4c595f9f0ba4def8e667bb108278a4aa4ab24f",
    },
    "mcp-wire-check": {
        "action.yml": "9e6729cc8aaab591df5e4e16ceecb3f567278c99f729f8eee07ea3fbfc171518",
        "LICENSE": "c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c",
        "mcp_wire_check.py": "2a56f6a24993718ab9d512b87c340ddce83f716e7d2eb20ffaba74beb76cba6f",
        "README.md": "d5dc62cd5fe829340172799b675a892eda90e39d7e4b20936a321af16639cf59",
    },
    "x402-cors-and-tags-check": {
        "action.yml": "77173b5665daa2a7cc6f0a58d7459b9878897f5d39be9946090e7ff26b1f5105",
        "bin/check.mjs": "c73852386583bdd373be8361fe2c326a0b624f36b9bc52fd7e9bd9de60f86d53",
        "examples/openapi-fail.json": "f812e6fb08ebb9736dc9a43ceb9758b3a912cc583ed58d3b0caf9b0cc525c57d",
        "examples/openapi-pass.json": "d50086133bf642898bd868f16c4fe0e471817a43b73f70a35a2daaa2f5021db0",
        "examples/workflow.yml": "2f5df758ea74ebc6f39e176e16eaad471e6f1a67733fbd0c896f9517cedcb5e6",
        "lib/catalog.mjs": "6558138ea378352b24f061164c2ede5ee70ecf4c589b987eed033e6e162e9f86",
        "lib/cli.mjs": "db4c0762777ed1a93235817ae28cfd80c0d74be3af2577fbff8b2c006fde1afd",
        "lib/commons-candidate.mjs": "1cf20d9b42f6d94d0069adace85728bcb768b230c5ae60e7b127fc8c8b03948c",
        "lib/constants.mjs": "c258d7474ea6228d612dc99b8aa0ac889ca3bc09a1eafafcd161c1eaae11fb24",
        "lib/openapi.mjs": "d2627a778e35d13415476e1b1d2de537fa8af2813bba1229c12369b885b6754d",
        "lib/probe.mjs": "b7fb8aedc93adfdd0c719ab45118dd7faaa0eeebe33419018fc26f9776fd0ea7",
        "lib/rules.mjs": "20ac35a339787eb6c90d00e34981846502b4e36e75abe14c8a99c2c0ce1e4e4e",
        "lib/units.mjs": "608f938b2ebfe4c580f5cb082d31098fb0c48430087342eee370c20fcb8572e9",
        "lib/yaml.mjs": "7304e5ae547807dd200772356a35488f0334a5831876089fc2026331c7852edf",
        "LICENSE": "c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c",
        "README.md": "893b877c81df5e4e44ad78cd1eb67483a5b7ab7b063773fbc7d08807fcd5ad54",
        "test/smoke.mjs": "bd357e88d77ecef09ac3ced64b1b0ebda5a96bc0af44eaa601912fa15a9a7deb",
    },
}
for name in names:
    stage = pathlib.Path(tempfile.mkdtemp(prefix=f"mirror-{name}-"))
    try:
        archive = subprocess.check_output(["git", "archive", source, f"actions/{name}"])
        subprocess.run(["tar", "-x", "-C", str(stage)], input=archive, check=True)
        src = stage / "actions" / name
        root = stage / "root"
        root.mkdir()
        for path in src.rglob("*"):
            if path.is_file():
                dest = root / path.relative_to(src)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, dest)
        yml = list(root.rglob("action.yml")) + list(root.rglob("action.yaml"))
        if yml != [root / "action.yml"]:
            raise SystemExit(f"{name}: expected one root action.yml, found {yml}")
        got = {}
        for path in root.rglob("*"):
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                got[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != expect[name]:
            raise SystemExit(f"{name}: hash mismatch {sorted(got) != sorted(expect[name])}")
        for path in root.rglob("*.mjs"):
            subprocess.check_call(["node", "--check", str(path)])
        for path in root.rglob("*.py"):
            subprocess.check_call([sys.executable, "-m", "py_compile", str(path)])
        print(f"{name}: hashes match, root action.yml present, remote absent, not created")
    finally:
        shutil.rmtree(stage)
PY
```

Local result on 2026-12-03, against `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e`:

```
x402-cors-and-tags-check: hashes match, root action.yml present, remote absent, not created
mcp-wire-check: hashes match, root action.yml present, remote absent, not created
a2a-card-lint: hashes match, root action.yml present, remote absent, not created
```

The temp directories were removed. No mirror repository was created.
