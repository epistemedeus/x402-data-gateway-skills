# Marketplace Action #5: mpp-and-ucp-check

posted: false

Contact: contact@neomorphic.io

This directory is the packaging check for a fifth GitHub Actions Marketplace listing, slug `mpp-and-ucp-check`. It records two unpaid HTTP/1.1 GETs. It does not publish the action, does not open a pull request, does not create `epistemedeus/mpp-and-ucp-check`, and does not accept the Marketplace developer agreement.

The header `X-Pilot-QA: 1` marks a synthetic packaging probe. Count this probe as agent traffic. Do not count it as customer revenue.

`PACKAGING-CHECKLIST.md` has the status line, body size, and SHA-256 for each GET on 2026-12-03. `action.yml.template` is metadata for a future standalone repository. It is not an `action.yml` at the root of this repository. This packet does not add `actions/mpp-and-ucp-check/`.

Both GETs returned HTTP/1.1 404. The marketplace slug body is the 9-byte text `Not Found`, SHA-256 `0019dfc4b32d63c1392aa264aed2253c1e0c2fb09216f8e2cc269bbfb8bb49b5`. The repository body, after chunked decoding, is 223968 bytes, SHA-256 `65710a1603dd43847b1caab597b2456a71c14c140b57e2b2097a181c440936a8`. Those figures are the two responses. A 404 body is not a live listing, and this note does not turn either response into one.
