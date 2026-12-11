# GitHub Marketplace actions

Checked: 2026-12-11. File written: 2026-12-11T15:43:05Z.
pr_submitted: false
posted: false

Publish docs returned HTTP 200:

https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace

The fetched page says an action is reviewed when:

- The action is in a public repository.
- The repository contains one action metadata file, action.yml or action.yaml, at the root. Metadata files in subfolders are not automatically listed.
- The name in that file is unique, and it does not match an existing Marketplace category or a reserved GitHub feature name.
- Publishing is done by tagging a release. Publishing requires two-factor authentication.

This pack does not publish a release.

## Already listed

These Marketplace URLs returned HTTP 200 on 2026-12-11:

- https://github.com/marketplace/actions/mcp-wire-check
- https://github.com/marketplace/actions/x402-cors-and-tags-check
- https://github.com/marketplace/actions/a2a-card-lint

## Not listed

These Marketplace URLs returned HTTP 404, body `Not Found`:

- https://github.com/marketplace/actions/gpt-action-to-mcp
- https://github.com/marketplace/actions/wire-conformance-doctor
- https://github.com/marketplace/actions/chatgpt-plugin-preflight

The files now exist on the default branch of epistemedeus/x402-data-gateway-skills at HEAD, under packages/, not at the repository root. This monorepo can list at most one root action. These three are not auto-listed until each one has its own public repository with action.yml at the root.

npm registry HTTP 404 for gpt-action-to-mcp, wire-conformance-doctor, chatgpt-plugin-preflight, and @neomorphic/chatgpt-plugin-preflight.

## Checklist

### packages/wire-conformance-doctor/action.yml

- name: Wire conformance doctor
- description: Diagnose MCP, x402, MPP, A2A, and ERC-8004 wire contracts and write SARIF 2.1.0 plus a JSON summary.
- author: Neomorphic
- branding: icon shield, color blue
- package.json: name wire-conformance-doctor, version 1.0.0, license MIT, author, repository, bin, files, and keywords are set
- Root action.yml: no
- Marketplace: 404 until this action is the root file of its own public repository
- npm: not published yet. `npm pack --dry-run` is the local gate.
- Ready to list on Marketplace: no
- Ready to `npm publish`: yes, once `NPM_TOKEN` is present

### packages/chatgpt-plugin-preflight/action.yml

- name: ChatGPT plugin preflight
- description: Check a plugin manifest and an optional remote MCP URL. Write SARIF 2.1.0 and JSON.
- author: Neomorphic
- branding: icon shield, color blue
- package.json: name @neomorphic/chatgpt-plugin-preflight, version 1.0.0, license MIT OR CC0-1.0 (MIT code and a CC0 benchmark file), author, repository, bin, files, and keywords are set
- Root action.yml: no
- Marketplace: 404 until this action is the root file of its own public repository
- npm: not published yet. `npm pack --dry-run` is the local gate. Publish the scoped name.
- Ready to list on Marketplace: no
- Ready to `npm publish`: yes, once `NPM_TOKEN` is present

### packages/gpt-action-to-mcp/action.yml

- name: Convert OpenAPI action
- description: Convert an OpenAPI action document into a Streamable HTTP MCP server.
- author: Neomorphic
- branding: icon code, color green
- package.json: name gpt-action-to-mcp, version 0.1.0, license MIT, author, repository, bin, files, and keywords are set
- The public-url input default is https://example.com/mcp. That is a placeholder in the action file, not a product URL.
- The price input says optional price in USD, from 0.01 through 349.
- Root action.yml: no
- Marketplace: 404 until this action is the root file of its own public repository
- npm: not published yet. `npm pack --dry-run` is the local gate.
- Ready to list on Marketplace: no, because GitHub lists one root action.yml per repository
- Ready to `npm publish`: yes, once `NPM_TOKEN` is present

Do not open a Marketplace listing until the action.yml for that action is the root file of a public repository. Author and branding are filled in on all three action files. npm publish still needs `NPM_TOKEN` and has not been run.
