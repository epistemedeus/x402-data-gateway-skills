# Packaging checklist for mpp-and-ucp-check

posted: false

Contact: contact@neomorphic.io

This checklist is the packaging check for GitHub Actions Marketplace Action #5, slug `mpp-and-ucp-check`. It does not publish the action, does not open a pull request, does not create the repository, and does not accept the Marketplace developer agreement.

The header `X-Pilot-QA: 1` marks a synthetic packaging probe. Count this probe as agent traffic. Do not count it as customer revenue.

## Responses on 2026-12-03

Unpaid HTTP/1.1 GET with curl. Redirects were not followed (`--max-redirs 0`). No payment credential was sent. Checkout was not called.

```
curl --http1.1 --max-redirs 0 -D - -o body.bin \
  -H "X-Pilot-QA: 1" \
  -H "Accept: */*" \
  -A "x402-marketplace-mkt5-readonly/1.0 (unpaid GET; contact@neomorphic.io)" \
  "https://github.com/marketplace/actions/mpp-and-ucp-check"
```

The same command, with the repository URL in place of the slug URL, produced the second response.

### Marketplace slug

URL: `https://github.com/marketplace/actions/mpp-and-ucp-check`

- Status line: `HTTP/1.1 404 Not Found`
- Date: `Thu, 03 Dec 2026 13:43:53 GMT`
- Content-Type: `text/plain; charset=utf-8`
- Body size: 9 bytes
- Body text: `Not Found`
- SHA-256: `0019dfc4b32d63c1392aa264aed2253c1e0c2fb09216f8e2cc269bbfb8bb49b5`

The body is the 9-byte text `Not Found`. It contains no listing title, no action id, and no owner login. This response is not a Marketplace listing page. This 404 does not reserve the slug.

### Repository

URL: `https://github.com/epistemedeus/mpp-and-ucp-check`

- Status line: `HTTP/1.1 404 Not Found`
- Date: `Thu, 03 Dec 2026 13:43:54 GMT`
- Content-Type: `text/html; charset=utf-8`
- Transfer-Encoding: `chunked`
- Body size after chunked decoding: 223968 bytes
- SHA-256 of that body: `65710a1603dd43847b1caab597b2456a71c14c140b57e2b2097a181c440936a8`

The body is GitHub's HTML not-found document. The title text contains "Page not found" and "GitHub". The body contains the path text `mpp-and-ucp-check` because that document echoes the requested URL. This response is not a repository homepage and not a Marketplace listing. A later GET can return a different HTML body. The size and SHA-256 above are this response.

Both responses were 404. This checklist does not read a 200 or a 404 as a listing claim beyond those two bodies.

## Template

`action.yml.template` names an unpaid read-only check. The check classifies an MPP `WWW-Authenticate: Payment` challenge and an HTTP 401 problem code `receipt_required` separately from an x402 `PAYMENT-REQUIRED` header. It can GET a UCP profile at `/.well-known/ucp`. It does not send a payment and it does not call checkout.

The template's run step calls `mpp_and_ucp_check.py` from `GITHUB_ACTION_PATH`. That script is not in this repository. This packet does not add `actions/mpp-and-ucp-check/` and does not edit `actions/`, `skills/`, `experiments/`, or `research/`.

## Root layout for a later repository

A Marketplace listing needs a separate public repository with one `action.yml` at the repository root. A release of this monorepo does not list the action.

- One `action.yml` at the repository root. Do not also add `action.yaml`.
- `mpp_and_ucp_check.py` at the repository root, so the template's `python3 "$GITHUB_ACTION_PATH/mpp_and_ucp_check.py"` path resolves.
- `README.md`, `LICENSE`, and the tests beside them.
- `LICENSE` is MIT with `Copyright (c) 2026 SameDayDesk`, the notice in this repository's `LICENSE`.
- No `actions/` subdirectory in the new repository.

The template name is `MPP and UCP check`. The description stays inside the Marketplace 125-character field. Author is `SameDayDesk`. Branding is icon `search` and color `blue`. Outputs include `info_count`. An informational classification, including HTTP 401 `receipt_required`, does not by itself fail the step. The human confirms the display name on the Marketplace form. This note does not claim the name is unique.

## Human publish steps

These steps are still open:

1. Create the public repository `epistemedeus/mpp-and-ucp-check` only after a fresh read of both URLs above.
2. Put the checker and a root `action.yml` copied from the template in that repository. Re-hash the copy when the checker exists. Do not publish from this template path.
3. Confirm the name `MPP and UCP check` on the Marketplace form.
4. Choose the primary category and the second category on the form. This note does not choose them.
5. Accept the Marketplace developer agreement on the form. This note does not accept it.
6. Draft a release and check Publish this Action to the GitHub Marketplace. This note does not pick the tag.
7. Read the listing URL again after GitHub finishes publishing, and record that later response on its own.

## Not done here

- The repository is not created.
- Nothing is pushed to `epistemedeus/mpp-and-ucp-check`.
- No pull request is opened.
- No release is published.
- No Marketplace listing is submitted.
- No purchase and no checkout.
- posted: false.
