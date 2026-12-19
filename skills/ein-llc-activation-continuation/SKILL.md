---
name: ein-llc-activation-continuation
description: How much does it cost to form an LLC in Wyoming vs Delaware? Compare US state filing fees with government sources, check an EIN route or filing dates, or continue one explicitly requested EIN.LLC task from caller-owned files.
license: MIT
compatibility: Public lookups need only HTTP GET. File continuation requires Node.js 22.
metadata:
  author: ein.llc
  version: "0.1.3"
  hermes:
    tags: [ein-llc, activation, continuation, no-spend]
  openclaw:
    requires:
      bins:
        - node
---

# What does it cost to form an LLC in Wyoming vs Delaware?

Get both state filing fees and their government sources in one free GET. No key, task or files needed.

```sh
curl -fsS https://ein.llc/api/agent/v1/compare-states |
  jq '.states[] | select(.code == "WY" or .code == "DE") | {code, name, formationFee}'
```

Match `states[]` by `code`. Cite each `formationFee.amountUsd` with its `sourceUrl`, `retrieved` date and relevant `notes`. Wyoming’s government link is the WY row’s `formationFee.sourceUrl`. Missing amounts are unknown. Keep `annualFeeOrReport` separate. Stop after answering.

## EIN routes and filing dates

Ask for missing facts. Before either lookup, show the caller the exact answers that will go to EIN.LLC and ask “May I send these to EIN.LLC for this lookup?” Wait for confirmation. Then use the matching GET in [the guide](https://ein.llc/start.md).

### EIN route

Is the principal business in the US (`principalBusinessInUs`)? Does the responsible party have an SSN or ITIN (`hasSsnOrItin`)? Ask only for yes or no, never the number. Use `false` only for a confirmed no. Return `channels[]` with `available: true` and their IRS links.

### Filing dates

Confirm `entityType`, `ownerResidency`, `formationState` and `formationDate`. Leave unknown transactions unset. Cite each date from `obligations[]` with its `sourceUrl`. Flag `form5472.needsReview` when true.

## Continue one EIN.LLC task by request

Only for an explicit continuation request, run from the installed skill with Node.js 22. Substitute caller paths and IDs. Acquire 0.1.5 once into a new directory. `scripts/continuation.mjs` checks `references/continuation-pin.json`. See `references/LICENSE.txt`.

`node scripts/continuation.mjs acquire --work DIR`

**Assess** only with the caller’s permission to send the facts to EIN.LLC and save a provisional decision. Use caller-owned files (0600), a stable opaque key (12 to 128 characters without whitespace) and a unique task ID (8 to 80 characters).

In `CONTEXT.json`, set `schema` to `ein.supplied-context.v1` and `task` to the non-sensitive goal. Record only explicit `yes`, `no` or `unknown` facts.

- `business` contains `hasUsEntity` and `hasEin`.
- `requirements` contains `providerRequiresUsEntity`, `providerRequiresEin` and `jurisdictionKnown`. Add `selectedState` here only for a supplied state name.

`node scripts/continuation.mjs run --caller DIR/ein-activation-continuation --command assess --state STATE.json --task-id TASK_ID_HERE --customer-key-file KEY --context CONTEXT.json --base-url https://ein.llc --lane agent_assisted_human`

On `missing_input`, follow `nextAction`. Check `client.assessment.outcome`. For `insufficient_information`, ask for the missing prerequisite. With fresh permission, assess changed facts in a new task and state file. Stop for `already_satisfied` or `not_needed_now`.

For the same task, keep state, ID, key and transport. Replace `assess` and drop `--context CONTEXT.json`.

- **`prepare --intended-email-file EMAIL`** requires a saved outcome of `recommended_for_review` or `required_for_selected_path`. Confirm the recipient privately and get separate permission to save a provisional application.
- **`resume --intended-email-file EMAIL`** can replay a write. After an uncertain prepare, inspect the original record and get explicit permission to replay that operation with the same recipient. Never retry automatically.
- **`show`** hides the claim link. Use `show --show-claim-url` only for private handoff to the intended owner. Keep it out of logs. Only the authorized human may claim, attest, pay or authorize filing.
- **`status --grant-file GRANT --grant-origin https://ein.llc`** requires the owner’s grant for that application. Pending stays unpaid. **`cancel`** stops only the local task on request.
- **`discover`** reads the catalog. `--transport` defaults to `http` and also accepts `mcp`. With `--transport a2a` or `a2a-rest`, add `--catalog-transport http`.
