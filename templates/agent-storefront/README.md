# Agent storefront starter

MIT-licensed starter for an API that agents can join without a sales call. Copy this directory, replace every `{{PLACEHOLDER}}`, and publish `AUTH.md` and `BILLING.md` on the API origin.

- `AUTH.md` is the credential flow: anonymous registration, token exchange, and `Authorization: Bearer`.
- `BILLING.md` is the pay-per-call and prepaid top-up contract for x402 and MPP. Amount and recipient stay unset until you replace the placeholders with your own terms.
- `.github/workflows/x402-wire-watch.yml` is the unpaid read-only CI step. It uses `epistemedeus/x402-data-gateway-skills/actions/x402-wire-watch`.

This starter does not set a price, a payee, or a payment URL. Contact for the watch: contact@neomorphic.io.

## CI step

Before copying the workflow, replace `REPLACE_WITH_REVIEWED_COMMIT_SHA` in its `uses` line with the full SHA of a reviewed `epistemedeus/x402-data-gateway-skills` commit that contains the action. Set the repository variable `WIRE_WATCH_URL` to the HTTPS route to watch. The workflow runs on a schedule and on pull requests.

The watch fails a header line over 8,190 bytes, warns above 6,500 bytes, fails a missing CORS expose list on a challenge, and fails `resource.tags` over 5. To compare status against a checked-in baseline, add a pinned checkout step before the watch step and set its `baseline` input.

License: `LICENSE` in this directory.
