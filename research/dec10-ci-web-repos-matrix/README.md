# CI web repos matrix, 2026-12-10

Role: CI-Web-Repos-Matrix.

Read-only install, build, typecheck, and unit-test receipts for epistemedeus/ein-llc-lean on main, pull request 378, and pull request 384, plus epistemedeus/samedaydesk and epistemedeus/neomorphic-io on main. Source repositories were not committed to. No pull request was opened from this research branch.

## Evidence

Every finding uses one of these classes: LIVE, FILE_ON_MAIN, PR-FILE, ADMIT-ONLY, source_claim, or DEMAND. Command results in the JSON files are LIVE. Workflow and package.json facts are marked FILE_ON_MAIN or PR-FILE. Pull request body test counts that this run did not isolate are ADMIT-ONLY. Items without enough captured detail are labeled insufficient-evidence.

Synthetic QA probes, including activation-revenue decision tests, are not outside demand or revenue.

Source strings were ASCII-normalized where a typographic dash appeared. This directory uses ASCII hyphens.

## Runner

Node v22.23.5 and npm 10.9.9 on this Cursor Cloud VM. ein-llc-lean workflows request Node 22.23.4. samedaydesk and neomorphic-io staging workflows request Node 22. Python on the VM is 3.12.3.

## How to read a failure

`failures/*.json` splits current results into `preexisting_assertion_failures` and `environment_blocked`. The ein-llc package test that ran before `npm run build` is recorded on the receipt and is not in the failure list: after the build and a full git history fetch, that package test passed. The neomorphic-io root test that ran on a shallow clone is superseded by the full-history rerun.

## Files

- `matrix.json` is the one-page status table.
- `receipts/ein-llc-lean-main.json`
- `receipts/ein-llc-lean-pr-378.json`
- `receipts/ein-llc-lean-pr-384.json`
- `receipts/samedaydesk-main.json`
- `receipts/neomorphic-io-main.json`
- `failures/` holds the same refs, including samedaydesk with an empty assertion list.
