# ERC-8004 Validation Registry Kit

Pure Node.js 22 tools for the six calls on `ValidationRegistryUpgradeable`. The package has no runtime dependencies. License: MIT OR CC0-1.0.

Contact: contact@neomorphic.io

Hashes use Ethereum Keccak-256. The padding byte is `0x01`. NIST SHA3-256 uses padding byte `0x06` and is a different function.

Every encoded call sets `broadcast` to false and `unsigned` to true. `to` stays null unless you pass a registry address with `--registry` or a `registry` field.

## Calls

1. `validationRequest(address,uint256,string,bytes32)`
2. `validationResponse(bytes32,uint8,string,bytes32,string)`
3. `getValidationStatus(bytes32)` returns validator address, agent id, response, response hash, tag, and last update.
4. `getSummary(uint256,address[],string)` returns count (`uint64`) and avgResponse (`uint8`).
5. `getAgentValidations(uint256)` returns `bytes32[]`.
6. `getValidatorRequests(address)` returns `bytes32[]`.

`response` and `avgResponse` are integers from 0 through 100. Integer words wider than `uint8` are decimal strings so values above `2^53-1` stay exact.

## Commands

```bash
node bin/erc8004-validation-registry-kit.mjs selectors
node bin/erc8004-validation-registry-kit.mjs encode validationResponse input.json
node bin/erc8004-validation-registry-kit.mjs decode getSummary HEX
node bin/erc8004-validation-registry-kit.mjs normalize-registration registration.json
node bin/erc8004-validation-registry-kit.mjs prepare-ceremony ceremony.json
node bin/erc8004-validation-registry-kit.mjs verify
```

`decode` treats a payload that starts with the function selector as calldata. Any other payload for a read function is decoded as return data.

## Validation tags

Validation tags are `wire-conformance-v1`, `sep2127-v1`, `x402-budget-v1`, `mpp-challenge-v1`, `a2a-card-v1`, and `mcp-safety-v1`.

Reputation feedback uses `tag1` and `tag2`. Values such as `starred`, `theft`, `tmp.task.requester`, `credit.statement`, and a 32-byte hex string stay on the reputation side. A validation tag is rejected in `tag1` or `tag2`, and a reputation tag is rejected as a validation `tag`. Non-ASCII characters and bidi controls are rejected in tags.

The raw ABI encoder still accepts any UTF-8 string, including an empty `getSummary` tag filter. `prepare-ceremony` requires one of the six validation tags.

## Registration normalizer

`Web` and `web` become `web`. `MCP` and `mcp` become `MCP`. `A2A` and `a2a` become `A2A`. `OASF` and `oasf` become `OASF`. An OASF version `v0.8.0` becomes `0.8.0`. Other service names, endpoints, and non-OASF versions stay as they were.

Existing `registrations` entries are copied verbatim. The normalizer does not add a registration and does not drop a valid one. A document with an invalid `registrations` entry is rejected.

The `anonymized` object replaces a raw `agentWallet` address with `redacted:` plus a sha256 token. Entries inside `registrations` stay verbatim, including an identity registry address.

These keys are rejected, including case and `_` or `-` variants: `ip`, `email`, `phone`, `wallet`, `payer`, `payTo`, `fromAddress`, `toAddress`, `source_ips`, `creation_ip`, `user_agent`, `raw_query`, `kya_sub`, `kya_hid`, `traceparent`, `nonce`, `userId`.

## Ceremony input

`prepare-ceremony` reads a JSON object:

- `registration`: an ERC-8004 registration-v1 document
- `receipt`: a JSON object whose bytes will be hashed. Do not put `requestHash` or `responseHash` inside it.
- `requestURI` and `responseURI`: `https` or `ipfs` URIs
- `validatorAddress`: the validator address you supply
- `agentId`: required when `registrations` is missing or contains more than one entry. When it is present it must match an existing entry. The builder does not create a registration.
- `tag`: one of the six validation tags
- `response`: an integer from 0 through 100
- `registry`: optional. Omit it to leave `to` null.

`requestHash` is Ethereum Keccak-256 of the canonical registration JSON. `responseHash` is Ethereum Keccak-256 of the canonical receipt JSON. Both hashes are stored outside those bodies. The bundle includes unsigned `validationRequest` and `validationResponse` calldata and the checklist in `templates/first-validator-ceremony-checklist.json`.

Sign on local hardware or a wallet you control. This pack does not contain a seed phrase or a private key, and it does not submit a transaction.

## Checks

```bash
node scripts/verify.mjs
node --test test/*.test.mjs
```
