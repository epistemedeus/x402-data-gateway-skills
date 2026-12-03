# Packaging checklist for epistemedeus/webmcp-lint v0.2.0

posted: false

Contact: contact@neomorphic.io

This checklist prepares a fourth GitHub Actions Marketplace listing. It does not publish the action, does not open a pull request, does not create the repository, and does not accept the Marketplace developer agreement.

## Wait for the merged checker

Public pull request 73 merged to main as `177dd42f084e1f2eaca273efb3ac12328796b48f`. Its head was `8f49b7fbbcaf49bdb841ab0954bf45251aa16780`. `action.yml.template` in this directory is that head's `actions/webmcp-lint/action.yml`, plus three comment lines. The merged `actions/webmcp-lint/action.yml` on main matches the template body.

The copy that goes into the new repository is `actions/webmcp-lint/` from that merge, re-hashed by the human who creates the repository. Do not publish from this monorepo, and do not publish from this template.

This monorepo keeps its actions under `actions/`. A release of this repository does not list them. The Marketplace listing needs a separate public repository with one `action.yml` at the repository root.

This packet does not edit `actions/`, `skills/`, `experiments/`, `docs/launch-commercial-cors/`, or `research/commons-batch-17/`.

## Slug and repository on 2026-12-03

Unpaid HTTP/1.1 GET. Header `X-Pilot-QA: 1`. User-Agent `x402-commons-batch18-readonly/1.0 (unpaid GET; contact@neomorphic.io)`. Redirects were not followed.

- `https://github.com/marketplace/actions/webmcp-lint` returned HTTP/1.1 404. Body 9 bytes. SHA-256 `0019dfc4b32d63c1392aa264aed2253c1e0c2fb09216f8e2cc269bbfb8bb49b5`. That URL is the slug. It was not a listing page.
- `https://github.com/epistemedeus/webmcp-lint` returned HTTP/1.1 404. Body 223894 bytes. SHA-256 `2fc701f9d277d878c6259414d4a444079a142efdff01f868aef688e3bc336a77`.
- `https://api.github.com/repos/epistemedeus/webmcp-lint` returned HTTP/1.1 404. Body 118 bytes. SHA-256 `4f50e254a719a6b1b06b529bdaa08980e4acf0878aad0090cba7771f6ebdf0b9`.

The slug `webmcp-lint` and the repository `epistemedeus/webmcp-lint` were both absent on that read. A human still confirms both immediately before creating the repository. A 404 on one date does not reserve the name.

## Three listings already returned HTTP 200

Same probe. `ownerLogin` is `epistemedeus`. `isVerifiedOwner` is false. The action slug is the URL path. A category string in the page is not the slug.

- `https://github.com/marketplace/actions/x402-cors-and-tags-check` id `12855404`. `externalUsesPathPrefix` is `epistemedeus/x402-cors-and-tags-check@`. Title: x402 CORS and tags check.
- `https://github.com/marketplace/actions/mcp-wire-check` id `12857888`. `externalUsesPathPrefix` is `epistemedeus/mcp-wire-check@`. Title: MCP wire check.
- `https://github.com/marketplace/actions/a2a-card-lint` id `12857885`. `externalUsesPathPrefix` is `epistemedeus/a2a-card-lint@`. Title: A2A card lint.

`webmcp-lint` would be the fourth listing under that owner. The tag on the new repository is `v0.2.0`. The three earlier standalone mirrors were planned at `v0.1.0`. Do not reuse a tag from `epistemedeus/x402-data-gateway-skills`.

## Root layout

- One `action.yml` at the repository root. Do not also add `action.yaml`.
- `webmcp_lint.py` at the repository root, so `python3 "$GITHUB_ACTION_PATH/webmcp_lint.py"` resolves.
- `README.md`, `LICENSE`, and the tests beside them.
- `LICENSE` is MIT with `Copyright (c) 2026 SameDayDesk`, the notice in this repository's `LICENSE`.
- No `actions/` subdirectory in the new repository.

The template name is `WebMCP lint`. The description names `document.modelContext.registerTool`, removed `navigator.modelContext`, and emerging `window.toolManager`. Outputs include `info_count`. Info does not fail the step, including when `strict` is true. Branding is icon `cpu` and color `green`. Author is `SameDayDesk`. The run step is composite and calls `webmcp_lint.py --from-env --json`.

Cohort v4 measured `window.toolManager` at 0 in fetched production scripts and at 0 in the WebMCP Bikeshed source. The v2.0 checker still names that surface. This packet does not change the checker.

The template `url` input may GET up to 6 script URLs. Cohort v4 research discovery reads inline scripts, up to 8 same-origin scripts, and up to 6 chunks. Say the checker's cap in the new README. Do not replace it with the research cap.

## Human publish steps

`https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace` returned HTTP/1.1 200 on 2026-12-03. Body 321948 bytes. SHA-256 `f38409ff71282629d003483a76dbdd2d41968aa1a283e868fdd0f64e46327102`.

These steps are still open:

1. Create the public repository `epistemedeus/webmcp-lint` after a fresh 404 check.
2. Put the merged checker at the root.
3. Confirm the name `WebMCP lint` is unique on the Marketplace form.
4. Choose the primary category and the second category on the form. This note does not choose them.
5. Accept the Marketplace developer agreement on the form. This note does not accept it.
6. Draft a release tagged `v0.2.0` and check Publish this Action to the GitHub Marketplace.
7. Confirm the listing URL returns HTTP 200 after GitHub finishes publishing.

## Not done here

- The repository is not created.
- Nothing is pushed to `epistemedeus/webmcp-lint`.
- No pull request is opened.
- No release is published.
- posted: false.
