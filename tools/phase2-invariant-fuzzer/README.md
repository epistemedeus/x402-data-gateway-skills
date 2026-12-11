# Phase 2 invariant fuzzer

Seeded property checks for the phase 2 machine contracts. The default seed is `20261211`. The same seed repeats the same cases. Node 22, ESM, no runtime dependencies.

```bash
node src/run-all.mjs --copy-check /path/to/public-copy-check.mjs
node --test test/harness-self.test.mjs
```

`FUZZ_TARGET_ROOT` overrides the read-only checkout directory. The default is `/tmp/fuzz-targets`. Target repositories are cloned there and are not part of this package.

## Suites

- Suite A checks attribution, ledger partition, canonical refs, signature directories, restricted keys, and Stripe metadata on each loaded kit.
- Suite B checks URL classification and the OpenAPI consequential truth table.
- Suite C checks added-line copy hygiene, the frontend boundary, publish flags, 402 header budgets, and cross-host SEP-2127 parity.

## Catalog contract

The canonical `/.well-known/ai-catalog.json` `specVersion` is `0.9`. A catalog that says `1.0` is a failure. `1.0` is not an alias. When `host` is present it must include `displayName`. Each entry needs `identifier`, `type`, and exactly one of `url` or `data`. A server card must not carry `specVersion`.

The release score covers the current phase 2 branches. `feat/phase2-w1-gpt-action-to-mcp` is recorded as superseded and is not executed. Public docs, markdown, JSON, HTML, and response bodies are scanned for codenames and competitor names. Internal modules and tests may keep the QA partition helper and negative-assertion denylists. A tier amount is only a leak when the next character is not another digit.

## Proof file

`reports/fuzz-proof-summary.json` records the seed, the branch SHAs, the case totals, and grouped findings. `posted` and `pr_submitted` stay false. This package does not open a pull request.
