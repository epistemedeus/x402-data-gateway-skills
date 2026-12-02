# A2A card lint

Zero-dependency MIT GitHub Action and Python 3 CLI. It performs an unpaid, read-only GET of an A2A agent card.

The checker requests `/.well-known/agent-card.json`. When that URL does not return a JSON card, it GETs the legacy `/.well-known/agent.json` path and emits a deprecation warning. v0.3.0 moved the well-known URI: https://github.com/a2aproject/A2A/releases/tag/v0.3.0

It never POSTs a task, never pays, and never sends usage telemetry.

## What it checks

1. Required fields. `name`, `version`, `capabilities`, and `skills` are required on both shapes. A v0.3 card also needs top-level `url`. A v1.0 card needs `description`, `supportedInterfaces` (each with `url`, `protocolBinding`, and `protocolVersion`), `defaultInputModes`, `defaultOutputModes`, and a usable https URL on an interface. Spec: https://a2a-protocol.org/latest/specification/
2. HTTPS URL hygiene. HTTP URLs and userinfo fail. A `GRPC` interface may use `hostname:port`. Optional `documentationUrl`, `iconUrl`, and `provider.url` values are checked when present.
3. Detached JWS structure, only when `signatures` is present. Each item needs base64url `protected` and `signature`. `protected` must decode to a JSON object with an `alg` other than `none`. A non-empty `payload` fails because the signature is not detached. `header`, when present, must be an object. The signature bytes are not verified. Spec: https://www.rfc-editor.org/rfc/rfc7515
4. Response header budget. The status line plus header lines must be at most 8,190 bytes, and so must each header line. nginx documents `large_client_header_buffers` as `4 8k` for a client request header field: https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers . 8k is 8,192 bytes. This checker uses 8,190 bytes on the card response and does not run nginx.

## Commons catalog

Every failure includes fix guidance and these URLs:

- https://neomorphic.io/commons/units.json
- https://neomorphic.io/lab/
- https://ein.llc/skill.md

The legacy-path finding uses commons unit `ku_db1f945cd640b2906c441e6926835c70` when that record is in the loaded catalog. Signature-structure findings use `ku_ade51bbd28ac888620cb80f7526d746c`. The 8,190 byte PAYMENT-REQUIRED unit is a different check and is not attached. If an expected id is missing from the loaded catalog, the report says so and does not invent one.

## Run

```bash
python3 actions/a2a-card-lint/a2a_card_lint.py --url https://example.com --json
```

`https://example.com` is a placeholder, not a claim that this host publishes an agent card. A full card URL ending in `agent-card.json` or `agent.json` is also accepted. Any other path is ignored and the well-known URIs are requested on that origin.

`--json` prints the report. `--annotations` prints GitHub `::error::` and `::warning::` lines. `--strict` makes warnings fail, including the legacy-path warning. `--no-units` skips the catalog fetch. Exit 0 means no errors, exit 1 means a failed check, and exit 2 means the arguments were not usable.

Public HTTP is refused. Loopback HTTP is allowed so a local fixture can run.

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/a2a-card-lint@MAIN_OR_TAG
  with:
    url: https://example.com
```

Replace `MAIN_OR_TAG` with the ref that contains this action. This file does not publish a Marketplace listing.

Contact: contact@neomorphic.io
