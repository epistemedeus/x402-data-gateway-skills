# ein-llc-app CI diagnosis, 2026-12-10

Role: CI-ein-llc-app-Checks. Source repo `epistemedeus/ein-llc-app` was read-only. Nothing was committed or pushed there. No Android AAB or APK was built or stored.

Receipts live in this directory:

- `ci-receipts.json` is the local command matrix.
- `github-ci-runs.json` is the GitHub Actions read.
- `sdk58-patch-drift.json` is the SDK 58 version table.

`pr_submitted=false`. This branch is research only.

Host: this Cursor Cloud VM, Node v22.23.5, npm 10.9.9, expo-doctor 1.21.9. Commands used `CI=1`, `EXPO_NO_TELEMETRY=1`, and `EXPO_NO_DOTENV=1`. They were not run on the self-hosted runner `pilot-ein-llc-app-grok-20261203`.

The requested install command was `npm ci`. This VM ran `npm ci --no-audit --no-fund`. Those flags skip the audit and fund steps. Every install printed `added 958 packages` and exited 0.

Synthetic QA probes in this receipt are not outside demand and are not revenue.

Branch tips were read with `git ls-remote` at 2026-12-10T11:20:53Z and had not moved:

| Branch | SHA | Commit date | Subject |
| --- | --- | --- | --- |
| `v2` | `f637cca71096ee70404d305ba9efd31b99d21396` | 2026-12-10 03:11:07 -0800 | Merge pull request #38 from epistemedeus/opus/play-c-20261210 |
| `opus/play-a-20261210` | `9e92bc4ff3d7716c079c806b974152fb8ed08e2b` | 2026-12-10 10:45:12 +0000 | Web contract: with a pinned header, check it starts at the safe-area edge and the scroll starts under it |
| `opus/play-b-20261210` | `ac3e580ae8a8ebca797484edbd9fdf031e6119bb` | 2026-12-10 11:07:29 +0000 | Paywall cut 4: a decline or a closed sheet is never a dead end |
| `opus/play-c-20261210` | `e175db650f636b0040e7099992347e02c2e5382a` | 2026-12-10 11:02:38 +0000 | Play round C fixes: one-country card with its unlocks above the fold, reminder ask last, welcome body above the footer |

The three play tips are ancestors of `v2` `f637cca`. The `v2` tree is `90e4aad26540db5f689747bb5c3bc3d8243d93d3`, which is not equal to the play-c tree, because the merge also contains play-a and play-b.

Evidence classes used below: LIVE for this VM and for GitHub job objects and logs; PR-FILE for files on `v2` and the play branches; FILE_ON_MAIN for `main`; source_claim for the patch commit message. Incomplete items are marked insufficient-evidence.

## What is red right now

GitHub reads below are from after 2026-12-10T11:20:53Z. LIVE.

1. play-a tip `9e92bc4` run [48531337521](https://github.com/epistemedeus/ein-llc-app/actions/runs/48531337521), job `149099237378`, conclusion failure. The failing step is `Set up runner`, 2026-12-10T11:03:00Z to 2026-12-10T11:09:58Z. The log line is `Process completed with exit code 137`. Checkout, install, typecheck, lint, unit tests, Expo Doctor, export, Playwright, and screenshots were skipped. The upload step succeeded and reported that `artifacts/screenshots` had no files. The Android AAB job `149103566641` was skipped. This is a runner-hook kill, not an app failure. On this VM the same SHA passed the requested commands and `npm run test:screenshots` (exit 0).

2. `v2` tip `f637cca` run [48532797769](https://github.com/epistemedeus/ein-llc-app/actions/runs/48532797769) number 133 was still `queued`. Job `149104270862` had no steps and no runner. Do not treat the missing GitHub conclusion as a pass or a fail. On this VM the same SHA passed the requested commands and screenshots (exit 0, last line `All 5 web routes verified cleanly`).

3. play-b tip `ac3e580` run [48532590033](https://github.com/epistemedeus/ein-llc-app/actions/runs/48532590033) number 130 was still `pending`. Job `149103562857` was `queued` with no steps. Local requested commands passed (187 tests, 0 fail). Screenshots were not run on this SHA. The merged `v2` tree, which contains this commit, passed screenshots.

4. play-c tip `e175db65` checks job `149099284083` on run [48531350829](https://github.com/epistemedeus/ein-llc-app/actions/runs/48531350829) concluded success, including `Capture Playwright web screenshots` from 2026-12-10T11:14:21Z to 2026-12-10T11:16:04Z. The Android AAB job `149107252967` was still `queued`. Queued AAB is not a checks failure. This VM did not build it.

Earlier `v2` push runs were already `cancelled` when listed: number 132 `a0240d8978e1d3302153de359f2d7445e904f641` (merge of PR #36) and number 131 `a9f18ed293201f92058f56d0708d722772aa7cfd` (merge of PR #35). The workflow file sets `cancel-in-progress: true` on group `ci-${{ github.ref }}` (PR-FILE, blob `1063deeff0feb622051a8dc8f882dfdfccd94e7e` on both `ce45a3e` and `f637cca`). Job steps for those cancelled runs were not read.

## play-a exact failure

There are two different failures. The current red X is not the screenshot assertion.

### Screenshot assertion on `37d55ac`

SHA `37d55ac1d1cabd9431e026ffe73a6fbc4cd6b657`, 2026-12-10 10:20:43 +0000. It is not an ancestor of the current play-a tip. Their merge-base is patch commit `11a44d8`. The diff from this SHA to the current tip is only `scripts/app-web-contracts.mjs` and `src/ui/Screen.tsx` (11 insertions, 2 deletions). PR-FILE.

GitHub run [48524147751](https://github.com/epistemedeus/ein-llc-app/actions/runs/48524147751), job `149074324089`, failed at `Capture Playwright web screenshots` after typecheck, lint, unit tests, Expo Doctor, export, and Playwright install had succeeded. LIVE.

On this VM the seven requested commands passed (186 tests, 0 fail, doctor `20/20`, `Exported: dist`). `npm run test:screenshots` exited 1. LIVE. The assertion was:

```
AssertionError [ERR_ASSERTION]: en/568/1 initial viewport starts at the safe-area edge: {"top":48,"bottom":16,"viewportTop":90,"viewportBottom":453,"statusAreaHitsContent":false,"fontSize":27,"scrollTop":0,"footerTop":482,"footerBottom":536,"screenBottom":568}
```

`statusAreaHitsContent` was already false. The assert stopped on the viewport top, before the footer check. Safe-area top was 48 and the scroll viewport top was 90, a 42px gap. On the fixed SHA the same viewport reports `headerTop` 48 and `headerBottom` 90, so that gap is the pinned header.

### Current tip `9e92bc4` already changes that contract

PR-FILE. `src/ui/Screen.tsx` sets `testID="screen-header"` on the header view, with `marginTop: insets.top`. `scripts/app-web-contracts.mjs` measures that header. If no header is present, the old check remains: viewport top within 1px of the safe-area top. If a header is present, the header top must be within 1px of the safe-area top and the viewport top must be within 1px of the header bottom.

Local screenshots on `9e92bc4` exited 0. The en/568/1 first measurement included `headerTop` 48, `headerBottom` 90, `viewportTop` 90, `statusAreaHitsContent` false. The same contract is on play-c `e175db65` and on `v2` `f637cca`. Local screenshots passed on both of those SHAs. GitHub checks on play-c `e175db65` passed screenshots. GitHub on play-a `9e92bc4` never reached screenshots because the runner hook exited 137.

Action for Cursor CI Engineer: rerun the checks job on `9e92bc4`. Do not revert the header contract and do not treat exit 137 as a product regression.

## play-c exact failure

### Screenshot assertion on `0207bbb`

SHA `0207bbb83f303086935702850ab81f8afc4230d3`, 2026-12-10 10:40:19 +0000. It is not an ancestor of the current play-c tip. Their merge-base is the same patch commit. The diff to the current tip is 70 files: 14 code and script files (114 insertions, 37 deletions) plus 56 files under `src/i18n/locales`. PR-FILE. The code files are `.maestro/02-onboarding-to-paywall.yaml`, `.maestro/OWNER-HANDOFF.md`, `.maestro/subflows/start-company.yaml`, `scripts/app-web-contracts.mjs`, `scripts/genz-qa/browser-functional.mjs`, `src/app/blueprint.tsx`, `src/app/funnel/[step].tsx`, `src/app/index.tsx`, `src/components/funnel/CountrySelect.tsx`, `src/components/funnel/StepShell.tsx`, `src/components/funnel/UnlockCard.tsx`, `src/components/seal/CompanySeal.tsx`, `src/components/seal/ReminderAsk.tsx`, and `src/ui/Screen.tsx`.

The contract diff adds the pinned-header checks above, and this click when the control is visible:

```
const change = id(page, 'country-change');
if (await change.isVisible().catch(() => false)) await change.click();
```

`scripts/genz-qa/browser-functional.mjs` adds the same `country-change` click through `byId`.

GitHub run [48527802611](https://github.com/epistemedeus/ein-llc-app/actions/runs/48527802611), job `149087029282`, failed at `Capture Playwright web screenshots`. Earlier steps succeeded. The log recorded unit tests `190` pass, doctor `20/20 checks passed. No issues detected!`, `Exported: dist`, then this assertion, the same string and the same JSON as the local play-a failure:

```
AssertionError [ERR_ASSERTION]: en/568/1 initial viewport starts at the safe-area edge: {"top":48,"bottom":16,"viewportTop":90,"viewportBottom":453,"statusAreaHitsContent":false,"fontSize":27,"scrollTop":0,"footerTop":482,"footerBottom":536,"screenBottom":568}
```

LIVE. Screenshots were not re-run locally on `0207bbb`. The requested commands on that SHA passed locally (190 pass, 0 fail).

### Current tip `e175db65`

Local requested commands: the first `npm test`, overlapping the play-a tip suite from 2026-12-10T11:09:12Z to 2026-12-10T11:09:17Z, exited 1 with 190 tests, 189 pass, 1 fail. Doctor, export, and listings on that same run still exited 0. LIVE.

The failure was `__tests__/install-referrer.test.ts:286`, suite `native system path handling`, subtest `lets a warm checkout return take priority over an in-flight deferred route`. `deepStrictEqual` expected `{ utm_source: 'web' }` and got `{}`. Duration 33.695062 ms. The test file blob is `aadf98a2119bf54639bfd01f0343ba6cb6c5b587` on both `0207bbb` and `e175db65`, so the play-c layout commit did not change this test.

Re-runs of that file alone: five times on `e175db65`, each 16 pass and 0 fail; three times on `0207bbb`, each 16 pass and 0 fail. A later full `npm test` on `e175db65`, run by itself, exited 0 with 190 pass and 0 fail (stdout mtime 2026-12-10 11:10:44 +0000). Local screenshots on `e175db65` exited 0 (stdout mtime 2026-12-10 11:13:40 +0000). GitHub checks on this SHA succeeded, including screenshots.

Action: do not block Play Launch on the one overlapping unit-test failure. If the queued `v2` job fails this same assertion, the expected value is `{ utm_source: 'web' }` and the actual value was `{}` at line 286. The file content is unchanged from the SHA whose full local suite passed 190/190.

## SDK 58 patch drift

`main` `7016b25c33a9e5eced09a7b813b83db5a5e80f3b` is still Expo SDK 56: `expo` `~56.0.12`, `react-native` `0.85.3`. FILE_ON_MAIN. The suite was not run on `main`. The active line in this receipt is `v2`.

Patch commit `11a44d8ca9667768883e7a0922f00aeccf9a8ee0`, 2026-12-10 09:56:35 +0000, subject `Deps: Expo SDK 58 patch releases (expo install --fix)`. It changes only `package.json` and `package-lock.json`. It is an ancestor of current `v2`. Its tree `a9d04b4df44552ccd92f71eaab9aa2d6c39dee90` is the same tree as the earlier `v2` merge `ce45a3e`. PR-FILE.

The commit updates `@expo/metro-runtime` to `~58.0.19`, `expo` to `~58.1.2`, `expo-router` to `~58.0.35`, `expo-secure-store` to `~58.0.4`, `expo-status-bar` to `~58.0.6`, `react-native` to `0.88.2`, and `react-native-screens` to `~4.31.0`. The direct `expo-file-system` range stays `~58.0.16`.

The commit message claims doctor passed on CI run 48517645585, and claims a VM gate of doctor 20/20, tsc clean, lint 0 errors, npm test 183/183, a web export, and a 72/72 design-stills walk. source_claim.

That CI claim is false. Run [48517645585](https://github.com/epistemedeus/ein-llc-app/actions/runs/48517645585), job `149051793888`, head `18251988e975c294beb5fdcdece840e7687747e1`, failed Expo Doctor from 2026-12-10T09:45:15Z to 2026-12-10T09:45:17Z. Unit tests were 186 pass. Export and screenshots were skipped. The patch commit is timestamped after this failure. `18251988` is in the clone and is not an ancestor of current play-a or current `v2`.

The doctor log said `19/20 checks passed. 1 checks failed` and `8 packages out of date` on check `packages match versions required by installed Expo SDK`:

| Package | Expected | Found |
| --- | --- | --- |
| react-native-screens | ~4.31.0 | 4.30.1 |
| @expo/metro-runtime | ~58.0.19 | 58.0.18 |
| expo | ~58.1.2 | 58.1.1 |
| expo-file-system | ~58.0.17 | 58.0.16 |
| expo-router | ~58.0.35 | 58.0.34 |
| expo-secure-store | ~58.0.4 | 58.0.3 |
| expo-status-bar | ~58.0.6 | 58.0.5 |
| react-native | 0.88.2 | 0.88.1 |

Run [48523161898](https://github.com/epistemedeus/ein-llc-app/actions/runs/48523161898), job `149070892170`, head `0284a5620b32a780a8ea9f1ce8c8f8f47b6be15f`, failed the same step from 2026-12-10T10:17:24Z to 2026-12-10T10:17:26Z with the same eight rows and 186 passing tests. That commit object was not in the clone, so ancestry is insufficient-evidence.

On the current lockfile, `package.json` blob `057c00dddd5751ff69560a938aded7a49da5abc3` and `package-lock.json` blob `352bd2a3cec47d69eb298d34254d75fe31a51c06` are identical on the patch commit and on all four current tips. Installed `expo` is 58.1.2. `expo@58.1.2` depends on `expo-file-system` `~58.0.17`. The lock resolves `expo-file-system` 58.0.17 from `expo-file-system-58.0.17.tgz`. `58.0.17` satisfies both `~58.0.16` and `~58.0.17`. PR-FILE plus LIVE semver checks.

`npx expo install --check --json` on the `v2` tip worktree exited 0 and printed `{"dependencies":[],"upToDate":true}`. LIVE. Every current-tip suite printed `20/20 checks passed. No issues detected!`

Public catalog GET `https://api.expo.dev/v2/sdks/58.0.0/native-modules` returned HTTP 200 at Thu, 10 Dec 2026 11:09:29 GMT, `application/json`, 25376 bytes, 124 data rows. Contact on the User-Agent was `contact@neomorphic.io`. LIVE. Three range strings differ from `package.json`, and doctor does not fail them:

- `expo-file-system`: declared `~58.0.16`, locked `58.0.17`, catalog `~58.0.17`. The locked version satisfies both ranges.
- `react-native-web`: declared `^0.21.4`, locked `0.21.4`, catalog `~0.21.4`. The locked version satisfies both ranges.
- `@stripe/stripe-react-native`: declared `^0.85.1`, locked `0.85.1`, catalog `0.81.0`. `0.85.1` does not satisfy `0.81.0`. Do not downgrade Stripe to the catalog string. `expo install --check` already reported up to date.

The 72-scene design-stills sentence in the patch message was not run here. insufficient-evidence. The local suite on the patch tree (`ce45a3e`) did pass `npm test` 183/183, doctor 20/20, and `Exported: dist`. GitHub run 48527670015 number 125 for that SHA concluded `cancelled`. Its job steps were not read, so the cancelling event is insufficient-evidence.

Action: do not reopen the eight-package doctor failure against the current tips. Optional only, and not required for a green doctor: `npx expo install expo-file-system` rewrites the direct range from `~58.0.16` to `~58.0.17`.

## 56-locale QA and Play listings

`git ls-tree -r` of `v2` `f637cca` counts 56 files under `src/i18n/locales`. PR-FILE.

`node scripts/play-compliance/validate-listings.mjs` printed the same stdout on all eight suites (sha256 `d032339cd2799540b7ae7c8cb626c55bacceb4af56b4d4fa588c27a6bf56d4b6`). LIVE:

```
{
  "schema": "play-store-listings/v1",
  "status": "pass",
  "mainListings": 12,
  "customListings": 25,
  "customTranslations": 50,
  "issues": []
}
```

That validator checks Play listing files. It does not render the 56 app dictionaries.

Inside the green `v2` tip `npm test` (190 pass), these subtests passed: `all 56 app dictionaries load through i18next` and `ja.json is phrased by the current BudouX model`. LIVE. A passing dictionary load is not a visual pass.

`npm run test:screenshots` checks home tabs and the state safe-area contract for `en`, `ar`, and `ja` only, at heights 568 and 800 and font scales 1 and 2, then five routes: `01-welcome`, `02-funnel-step-0`, `03-blueprint`, `04-paywall`, `05-status`. It does not walk the other 53 locales. A green screenshot run is not 56-locale visual QA. insufficient-evidence for visual coverage of those 53 locales.

Lint is exit 0 with 6 warnings on every suite, so it is not the CI failure: unused `eslint-disable` for `no-console` in `src/analytics/analytics.ts:33` and `src/analytics/analytics.web.ts:14` and `:23`, plus `import/no-named-as-default-member` in `src/i18n/index.ts:53`, `:76`, and `:84`.

## Actions

### Cursor CI Engineer

- Rerun checks job `149099237378` (play-a `9e92bc4`). Exit 137 happened before checkout. The app suite for that SHA is already green on this VM, including screenshots.
- Leave the queued `v2` run 48532797769 and the queued play-b run 48532590033 to the runner. Do not cancel them to chase `37d55ac` or `0207bbb`. Those older SHAs are not ancestors of the current tips.
- When `v2` starts, expect doctor 20/20 and the pinned-header screenshot contract. The old failure string is `viewport starts at the safe-area edge` with `viewportTop` 90 and `top` 48. The fixed contract looks for `headerTop` at the safe-area edge and `viewportTop` at `headerBottom`.
- Do not reopen the eight-package Expo Doctor miss against the current lockfile. The commit message citation of run 48517645585 as a pass is wrong; that run is the failure the patch was written after.
- Optional range alignment: `npx expo install expo-file-system`. Do not downgrade `@stripe/stripe-react-native` from 0.85.1 to 0.81.0.
- If unit tests fail once at `install-referrer.test.ts:286` with actual `{}`, rerun `npm test` once before changing product code. The file blob did not change between the passing `0207bbb` suite and the one overlapping failure.

### Play Launch

- play-c checks, including web screenshots, are green on `e175db65`. The open GitHub item on that run is the Android AAB job, still queued at the read. This receipt does not cover the AAB.
- play-a product checks for the header contract are green locally. The GitHub red X on `9e92bc4` is the runner setup kill. Wait for the rerun before calling play-a CI red for a product reason.
- `v2` `f637cca` is the merge of PRs #35, #36, and #38. Local typecheck, lint, 190 tests, doctor, web export, listings, and the five-route screenshot walk passed. GitHub had not started the job yet.
- Listing validation passed on every SHA tested: 12 main listings, 25 custom listings, 50 custom translations, no issues.

### 56-Locale QA

- Dictionary load of all 56 locales passed inside `npm test` on current `v2`.
- Play listing validation passed. That is a text-file check, not a locale render.
- Visual web contract coverage in the screenshot script is `en`, `ar`, and `ja` only. Do not mark the other 53 locales visually signed off from this run.
- play-c `e175db65` changes all 56 locale JSON files relative to `0207bbb`, and the full test suite passed serially after that change. That still is not a visual pass of each locale.
