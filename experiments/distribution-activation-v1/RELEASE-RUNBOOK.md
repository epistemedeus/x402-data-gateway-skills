# Release runbook

Contact: contact@neomorphic.io

MIT. This runbook is the procedure. Running it is a separate human step. This kit does not tag, publish, install, submit, or pay.

## Marketplace v0.1.0

GitHub documents Marketplace publishing at `https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace`. That page returned HTTP 200 on 2026-12-03. The page text says:

- The action must be in a public repository.
- The repository must contain a single action metadata file, `action.yml` or `action.yaml`, at the root.
- Repositories may include other action metadata files in sub-folders, but they will not be automatically listed in the marketplace.
- The `name` must be unique. It cannot match an existing Marketplace action name, a Marketplace category, a reserved GitHub feature name, or a user or organization name unless that owner is publishing the action.
- The publish checkbox stays disabled until the repository owner accepts the GitHub Marketplace Developer Agreement.
- Publishing is done by drafting a release, selecting `Publish this Action to the GitHub Marketplace`, choosing Primary Category and Another Category, setting the tag and title, then publishing the release.

This repository's seven actions live at `actions/<name>/action.yml`. They are not the root metadata file. A release of this repository does not list those seven actions on GitHub Marketplace.

Tags present on `epistemedeus/x402-data-gateway-skills` at the 2026-12-03 read: `v0.2.0`, `v0.3.0`, `v0.4.0`, `v0.5.0`, `v0.6.0`, `v0.7.0`, `v0.8.0`. `v0.1.0` is not a tag. Do not create it from this kit.

The seven `action.yml` files already set `name`, `description`, `branding.icon`, and `branding.color: blue`.

Deterministic steps for one public repository whose only action metadata file is `action.yml` at the root. Do not run them here.

1. Confirm the repository is public and the root file is the only `action.yml` or `action.yaml`.
2. Confirm `name`, `description`, `branding.icon`, and `branding.color` are set.
3. On GitHub, open that root `action.yml` and click `Draft a release`.
4. Select `Publish this Action to the GitHub Marketplace`. If the checkbox is disabled, stop. The owner accepts the GitHub Marketplace Developer Agreement in that form. This runbook does not accept it.
5. Choose Primary Category and Another Category from the dropdowns on that page. This file does not name a category.
6. Tag: `v0.1.0`. Title: the action `name`, a space, then `v0.1.0`.
7. Click `Publish release`. This runbook does not click it.

Repeat from a separate public repository for each of the seven actions. Subdirectory metadata in this repository stays unlistable until that root-file layout exists. This kit does not create those repositories and does not move `action.yml`.

## QA seed = 1

QA seed = 1. It is excluded from demand.

At `2026-12-03T02:42:16Z`, eight skills.sh skills with exact source `epistemedeus/x402-data-gateway-skills` had installs `1`: `agent-surface-budget-audit`, `company-enrich`, `repo-security-scan`, `schema-generate`, `transaction-receipt`, `wallet-enrich`, `wallet-policy-safety`, and `web-extract`. That sum is 8. The directory text is `8 total installs`. Organic demand from those rows is 0, because each count minus the seed of 1 is 0.

`opengraph-image` had no exact row. Its installs value is absent, not 1.

The single developer seed command, already documented by this repository:

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill SKILL_ID --yes
```

`SKILL_ID` is one skill directory name. One developer runs that command once, and only when that skill's exact installs value is absent. Do not run it when the value is already 1. The completed run is the QA seed of 1 and is excluded from demand. A later installs count greater than 1 is the organic figure, measured as `max(installs - 1, 0)`.

This kit does not run `npx`.

## Manifest dry run

```bash
python3 experiments/distribution-activation-v1/pilot-manifests/validate_manifests.py
```

Expect `result: pass`. The command sends GET and HEAD only, does not follow redirects, and does not POST. `ein.llc/mcp` stays recorded as 405 with `Allow: POST` until a new unpaid read says otherwise. Do not replace that URL.

Glama files stay templates. Do not invent a `glama_claim_` token.

## Signal diff

```bash
python3 -m unittest discover -s experiments/distribution-activation-v1 -p 'test_*.py'
python3 experiments/distribution-activation-v1/diff_signals.py \
  --signal-before BEFORE-EXTERNAL-SIGNAL-SNAPSHOT.json \
  --signal-after AFTER-EXTERNAL-SIGNAL-SNAPSHOT.json \
  --funnel-before experiments/cold-agent-funnel-v1/baseline-BEFORE.json \
  --funnel-after experiments/cold-agent-funnel-v1/baseline-AFTER.json
```

The scorecard is 10 lines: views, clones, referrers, skills.sh organic installs, Commons live units, and the six persona Friction Scores. QA seed = 1. It is excluded from demand.

Contact: contact@neomorphic.io
