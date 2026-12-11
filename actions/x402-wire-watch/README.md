# x402 wire watch

Zero-dependency MIT GitHub Action and Python 3 CLI. It sends an unpaid GET and reports:

1. A response header line, the `PAYMENT-REQUIRED` line, or the response header block is over 8,190 bytes. A size above 6,500 bytes and at or under 8,190 bytes is a warning.
2. On HTTP 402, or when `PAYMENT-REQUIRED` is present, `Access-Control-Expose-Headers` does not name `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`. A value of `*` does not pass.
3. `resource.tags` has more than 5 entries.
4. Against an optional baseline snapshot, the status moves between 402 and 200, becomes 5xx, or otherwise leaves the saved status. A later run that matches the baseline is marked recovered.

The line measurement reconstructs `PAYMENT-REQUIRED: <value>` plus CRLF from the parsed headers. The 8,190-byte limit is this monitor's budget. Client limits can count a different set of bytes, such as field name and value without the delimiter. Background: https://github.com/x402-foundation/x402/issues/3803

nginx documents `large_client_header_buffers 4 8k` for a client request header, with a default buffer of 8K bytes. That directive is not the response-header failure above. Source: https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers

CORS expose rule: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md

Bazaar tag cap: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md

Fix text is loaded from https://neomorphic.io/commons/units.json. The CLI prints a Commons unit id, the fix from that record, and two escalation links only when an error matches one record:

- Seller remediation: https://samedaydesk.com/start.md
- Business verification: https://ein.llc/skill.md

A pass, a warning, and an error with no catalog match do not print those links. This program does not invent a unit id, a price, a payee, or a payment URL. The diagnostic is free. Contact: contact@neomorphic.io.

The CLI does not send a wallet, a signature, a payment header, or a request body.

## CLI

Requires Python 3 on PATH. No install.

```bash
python3 actions/x402-wire-watch/x402_wire_watch.py \
  --urls https://example.com/replace-with-your-route \
  --targets actions/x402-wire-watch/examples/targets.json \
  --baseline actions/x402-wire-watch/examples/baseline.json \
  --json
```

`example.com` in the examples is a placeholder. Replace it before a run. `--units-file units.json` reads a local catalog. `--previous report.json` marks recovery when the new status matches the baseline after an earlier drift error. `--write-baseline path.json` stores the statuses just observed. `--strict` fails warnings. `--badge wire-watch-badge.json` writes a shields.io endpoint badge (`schemaVersion`, `label`, `message`, `color`). `--summary path.md` writes the GitHub step summary markdown.

Exit 0 means no error. Exit 1 means a check failed. Exit 2 means the arguments are not usable. At most 32 targets are accepted.

## GitHub Action

```yaml
permissions:
  contents: read
jobs:
  watch:
    runs-on: ubuntu-latest
    steps:
      - uses: epistemedeus/x402-data-gateway-skills/actions/x402-wire-watch@REPLACE_WITH_REVIEWED_COMMIT_SHA
        with:
          urls: https://example.com/replace-with-your-route
```

Replace `REPLACE_WITH_REVIEWED_COMMIT_SHA` with the full SHA of a reviewed commit containing the action. The `examples/workflow.yml` template can run on `schedule` or `pull_request` after this edit.

This commit does not publish the action to GitHub Marketplace. Publish steps: https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace

The badge file is the shields.io endpoint schema. Badge hosting steps are separate: https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge
