# Agent storefront starter

MIT-licensed starter for an API that agents can join without a sales call. Copy this directory, replace every `{{PLACEHOLDER}}`, and publish `AUTH.md` and `BILLING.md` on the API origin.

- `AUTH.md` is the credential flow: anonymous registration, token exchange, and `Authorization: Bearer`.
- `BILLING.md` is the pay-per-call and prepaid top-up contract for x402 and MPP. Amount and recipient stay unset until you replace the placeholders with your own terms.
- `.github/workflows/x402-wire-watch.yml` is the unpaid read-only CI step. It uses `epistemedeus/x402-data-gateway-skills/actions/x402-wire-watch`.

This starter does not set a price, a payee, or a payment URL. Contact for the watch: contact@neomorphic.io.

## CI step

Set the repository variable `WIRE_WATCH_URL` to the HTTPS route you want watched. Set `WIRE_WATCH_REF` to a commit of `epistemedeus/x402-data-gateway-skills` you have reviewed. The workflow then runs on a schedule and on pull requests.

The watch fails a header line over 8,190 bytes, warns above 6,500 bytes, fails a missing CORS expose list on a challenge, fails `resource.tags` over 5, and compares status with the optional baseline file you commit beside your API.

License: `LICENSE` in this directory.
