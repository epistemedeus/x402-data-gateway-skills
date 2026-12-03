# Marketplace Action #4: webmcp-lint v0.2.0

posted: false

Contact: contact@neomorphic.io

This directory is the readiness note for a fourth GitHub Actions Marketplace listing, `epistemedeus/webmcp-lint` at tag v0.2.0. It is the standalone packaging of the WebMCP lint checker. Public pull request 73 merged to main as `177dd42f084e1f2eaca273efb3ac12328796b48f`. That merge does not create the Marketplace listing.

The listing is not published here. No pull request is opened from this note. The Marketplace developer agreement is not accepted here.

Read `PACKAGING-CHECKLIST.md` for the slug checks, the three listings that already return HTTP 200, and the root layout of the future repository. `action.yml.template` is the action metadata from pull request 73 head `8f49b7fbbcaf49bdb841ab0954bf45251aa16780`. Copy the merged tree, not this template, when a human creates the repository.

The v2.0 description names three surfaces: canonical `document.modelContext.registerTool`, removed `navigator.modelContext`, and emerging `window.toolManager`. Cohort v4 measured `window.toolManager` at 0 in the WebMCP Bikeshed source and at 0 in every fetched production script in that sample. The checker still names the surface. This packet does not edit `actions/webmcp-lint/`.

The template's `url` input may GET up to 6 script URLs. Cohort v4 script discovery reads inline scripts, up to 8 same-origin scripts, and up to 6 chunks. Those caps are different. The new repository README should keep the checker's own cap.
