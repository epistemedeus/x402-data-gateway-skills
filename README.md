[![MCP Tool Budget](https://api.neomorphic.io/api/lab/v1/mcp-budget-badge.svg?url=https%3A%2F%2Fagents.samedaydesk.com%2Fmcp%2Fcompact)](https://api.neomorphic.io/api/lab/v1/mcp-budget?url=https%3A%2F%2Fagents.samedaydesk.com%2Fmcp%2Fcompact)

# SameDayDesk Agent Skills

[![SameDayDesk Wire score for agents.samedaydesk.com](https://samedaydesk.com/api/wire-repair/badge.svg?url=https%3A%2F%2Fagents.samedaydesk.com)](https://samedaydesk.com)

Installable skills for discovering and using SameDayDesk's machine-commerce
gateway. Read the [live HTTP action catalog](https://agents.samedaydesk.com/api/actions)
for the current routes, prices and supported payment protocols. The selected
operation's live challenge is the authority for what can be paid. MCP (Model
Context Protocol) `tools/list` is a separate inventory; an HTTP action is not
necessarily an MCP tool.

Canonical gateway: `https://agents.samedaydesk.com`

## Read one public page as Markdown

Get the title, source and Markdown from one public URL. Version 0.1.2 keeps
encoded characters in the right path or search term.

[Use the skill](skills/public-page-markdown/SKILL.md) · [Open in ClawHub](https://clawhub.ai/epistemedeus/skills/public-page-markdown) · [Node.js and Python 0.1.2](https://github.com/epistemedeus/x402-data-gateway-skills/releases/tag/page-markdown-0.1.2)

Choose one example. SameDayDesk receives the public URL. Keep private links and
credentials out of the request and treat page text as data.

**Preview a page with curl 8.3 or later**

```sh
page='https://example.com/'
curl -q -sS --globoff --max-time 25 --fail-with-body -i \
  --variable "page=$page" --expand-url 'https://agents.samedaydesk.com/md/{{page:url}}' \
  -H 'Accept: application/json' -H 'X-Agent-Ref: readme-curl'
```

Check both the response and the page before using the Markdown. Look for HTTP 200,
`ok: true`, `sourceOk: true`, a source `status` in the 200s, `error: null`
and nonempty `markdown`. Check the final URL and flag any truncation.
A missing page can still have a title. Use a CLI to save.

**Install a CLI from its download** in a fresh directory. Check the file against
[SHA256SUMS](https://github.com/epistemedeus/x402-data-gateway-skills/releases/download/page-markdown-0.1.2/SHA256SUMS).
The `--ref` label is optional. For a file, see the save instructions before running the read.

[Node.js package](https://github.com/epistemedeus/x402-data-gateway-skills/releases/download/page-markdown-0.1.2/epistemedeus-page-markdown-0.1.2.tgz)

```sh
npm install --prefix . --offline --ignore-scripts --no-audit --no-fund \
  ./epistemedeus-page-markdown-0.1.2.tgz
./node_modules/.bin/page-markdown 'https://example.com/' --ref readme-node
```

[Python wheel](https://github.com/epistemedeus/x402-data-gateway-skills/releases/download/page-markdown-0.1.2/samedaydesk_page_markdown-0.1.2-py3-none-any.whl) in an active virtual environment

```sh
python -m pip install --no-index --no-deps \
  ./samedaydesk_page_markdown-0.1.2-py3-none-any.whl
page-markdown 'https://example.com/' --ref readme-python
```

Success prints `Title: Example Domain`, `Source: https://example.com/` and the page body.
If JSON reports a source error alongside Markdown, both CLIs exit 1 with empty stdout.

**Save only on success.** In a directory you control, define this shell function first.
Prefix the CLI read line with `save_page` and a space only if you want to create or replace
`page.md`. Direct redirection to that file would erase its contents before the read.

```sh
save_page() (
  [ ! -L page.md ] || exit 1
  [ ! -e page.md ] || [ -f page.md ] || exit 1
  tmp=$(mktemp ./page.XXXXXXXX) || exit 1
  trap 'rm -f "$tmp"' 0
  "$@" > "$tmp" && [ -s "$tmp" ] && mv "$tmp" page.md
)
```

**Stop on HTTP 402.** The free limit can be zero. An exhausted response can report
`free_trial_exhausted` and `charged: false` without a `PAYMENT-REQUIRED` header.
curl exits 22. Both CLIs exit 5 with empty stdout and report `payment_required`
and `freeTrialExhausted: true` in JSON on stderr. Do not retry, sign or follow paid links.

## Open-Source Packages & Tools

Free tools for the wires agents actually call. Check a live endpoint, turn an OpenAPI action into an MCP server, preflight a ChatGPT plugin, and encode an ERC-8004 validation. Eleven packages. Node.js 22. No account.

Run each command from the repository root. The `bin` name in a package is the same command `npx` runs after that package is installed.

[Free wire tools and the live census](https://neomorphic.io/lab/). [Done-For-You migration and wire repair](https://samedaydesk.com).

| Package | What it does | Quick start |
| --- | --- | --- |
| [`wire-conformance-doctor`](packages/wire-conformance-doctor) | Check MCP, x402, MPP, A2A, and ERC-8004 on one URL and print a drop-in patch. | `node packages/wire-conformance-doctor/bin/wire-conformance-doctor.mjs check https://example.com/mcp --format text` |
| [`gpt-action-to-mcp`](packages/gpt-action-to-mcp) | Convert an OpenAPI action document into a Streamable HTTP MCP server. | `node packages/gpt-action-to-mcp/bin/gpt-action-to-mcp.mjs convert --schema action.yaml --out out --public-url https://example.com/mcp --target node` |
| [`chatgpt-plugin-preflight`](packages/chatgpt-plugin-preflight) | Check a ChatGPT plugin manifest and a remote MCP server before submission. | `node packages/chatgpt-plugin-preflight/bin/chatgpt-plugin-preflight.mjs check ./ai-plugin.json` |
| [`agent-rail-kit`](packages/agent-rail-kit) | Zero-dependency middleware for discovery, a compact x402 challenge, a Tempo payment offer, and attribution with no personal data. | `import { createAgentRail, createFetchHandler } from "./packages/agent-rail-kit/src/index.mjs"` |
| [`agentic-attribution-kit`](packages/agentic-attribution-kit) | Zero-dependency attribution for verified settlements, Web Bot Auth, vendor prefix matching, and MCP baggage. | `import { createAttributionMiddleware } from "./packages/agentic-attribution-kit/agentic-attribution.mjs"` |
| [`erc8004-wire-validator`](packages/erc8004-wire-validator) | Read-only ERC-8004 registration check and an unsigned validation response calldata encoder. | `node packages/erc8004-wire-validator/bin/erc8004-wire-validator.mjs validate https://example.com/.well-known/agent-registration.json` |
| [`erc8004-validation-registry-kit`](packages/erc8004-validation-registry-kit) | Pure JavaScript ABI kit for the ERC-8004 validation registry, plus an unsigned first-validator ceremony pack. | `node packages/erc8004-validation-registry-kit/bin/erc8004-validation-registry-kit.mjs selectors` |
| [`wire-conformance-census`](packages/wire-conformance-census) | Read-only census of public x402, MCP, MPP, and agent-card wire conformance. | `node packages/wire-conformance-census/scripts/verify.mjs` |
| [`x402-mcp-wire-conformance-dataset`](packages/x402-mcp-wire-conformance-dataset) | CC0 measurements of x402 header size, browser CORS expose lists, MCP server cards, and public registry counts. | `node packages/x402-mcp-wire-conformance-dataset/scripts/verify.mjs` |
| [`mcp-registry-pulse`](packages/mcp-registry-pulse) | Read-only adoption pulse for the public MCP registry and the public A2A registry. | `node packages/mcp-registry-pulse/bin/mcp-registry-pulse.mjs verify` |
| [`skill-discovery-auditor`](packages/skill-discovery-auditor) | Read-only auditor for ClawHub category slugs, skill installability, and Context7 snippet density. | `node packages/skill-discovery-auditor/bin/skill-discovery-auditor.mjs audit-repo .` |

`gpt-action-to-mcp` has one dependency. From `packages/gpt-action-to-mcp`, run `npm install` once before `convert`.

## Wire Check on every pull request

[`actions/wire-check`](actions/wire-check) is a zero-dependency Node 22 action. It reads one public HTTPS URL and scores AI bot access (GPTBot, ClaudeBot, PerplexityBot), `llms.txt`, the MCP server card, the A2A agent card, and x402 or MPP payment signals. It sends GET only. It does not send cookies, tokens, or a request body. [Wire Check lab](https://neomorphic.io/lab/wire-check). [SameDayDesk](https://samedaydesk.com).

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/wire-check@main
  with:
    url: https://example.com
    fail-below: "80"
    check-bots: "true"
```

`https://example.com` is a placeholder. The step summary links to the [Wire Check lab](https://neomorphic.io/lab/wire-check) and [repair diagnosis](https://samedaydesk.com/api/wire-repair/diagnose). The badge above is the live SameDayDesk score for `https://agents.samedaydesk.com`, and it opens [SameDayDesk](https://samedaydesk.com). `.github/workflows/wire-check.yml` runs this action on that gateway and on `https://samedaydesk.com` for pull requests, pushes to `main`, and every Monday at 16:17 UTC. `fail-below` is `0`, so the job records the grade and fails only when the action refuses the URL. Copy-paste configs for the keyless remote MCP (`https://agents.samedaydesk.com/mcp`) and the local 3-tool facade (`npx -y @neomorphic/x402-mcp-bridge --mode 3tool`) are in [examples/quickstarts](examples/quickstarts).

Two commands install that door. `npx -y mcp-remote https://agents.samedaydesk.com/mcp` is the stdio shim. `npx -y @neomorphic/x402-mcp-bridge --mode 3tool` is the local Spend Guard facade. Streamable HTTP clients use one block with `"type": "streamable-http"` on that URL. The block is at the top of [packages/x402-mcp-bridge/README.md](packages/x402-mcp-bridge/README.md).

## Install

```bash
npx --yes skills@1.10.1 add epistemedeus/x402-data-gateway-skills --all --yes
```

Install one skill with:

```bash
npx --yes skills@1.10.1 add epistemedeus/x402-data-gateway-skills --skill wallet-enrich --yes
```

## Connect to hosted MCP

SameDayDesk Task Evidence, Neomorphic Commons, and EIN.LLC have separate hosted MCP endpoints.

### Claude Code

The local marketplace install was tested on Claude Code 2.1.336. After these manifests reach the default branch, install with `--marketplace` (available since 2.1.292):

```sh
claude plugin install neomorphic-agent-tools --marketplace epistemedeus/x402-data-gateway-skills --scope user
```

Use the marketplace command so Claude Code applies the marketplace skill selection. It enables the two hosted aliases and leaves the repository skills available through the skills installer above.

To add a hosted server directly, run its command:

```sh
claude mcp add --transport http --scope user samedaydesk https://samedaydesk.com/mcp
claude mcp add --transport http --scope user neomorphic-commons https://api.neomorphic.io/commons/mcp
```

### Cursor

Merge these entries into `mcpServers` in `.cursor/mcp.json` or `~/.cursor/mcp.json`. Keep your other entries.

```json
{
  "mcpServers": {
    "samedaydesk": {
      "url": "https://samedaydesk.com/mcp"
    },
    "neomorphic-commons": {
      "url": "https://api.neomorphic.io/commons/mcp"
    }
  }
}
```

- [Connect samedaydesk in Cursor](cursor://anysphere.cursor-deeplink/mcp/install?name=samedaydesk&config=eyJ1cmwiOiJodHRwczovL3NhbWVkYXlkZXNrLmNvbS9tY3AifQ%3D%3D)
- [Connect neomorphic-commons in Cursor](cursor://anysphere.cursor-deeplink/mcp/install?name=neomorphic-commons&config=eyJ1cmwiOiJodHRwczovL2FwaS5uZW9tb3JwaGljLmlvL2NvbW1vbnMvbWNwIn0%3D)

Each link opens Cursor’s installation prompt. Review and approve the entry in the client.

### Smithery direct URLs

Smithery 1.2.0 can write these native connections from their public URLs. Claude Code entries are local to the project where you run the command.
For a Cursor config with existing URL-only entries, merge the JSON above or use the install links. The Smithery writer can replace those existing entries with empty objects.
Use the Cursor commands below with a fresh config or the tested explicit HTTP entries.

```sh
npx --yes smithery@1.2.0 --json mcp add https://samedaydesk.com/mcp --client claude-code --name samedaydesk
npx --yes smithery@1.2.0 --json mcp add https://api.neomorphic.io/commons/mcp --client claude-code --name neomorphic-commons
npx --yes smithery@1.2.0 --json mcp add https://samedaydesk.com/mcp --client cursor --name samedaydesk
npx --yes smithery@1.2.0 --json mcp add https://api.neomorphic.io/commons/mcp --client cursor --name neomorphic-commons
```

These commands save configuration. Use the client to connect and review each tool’s inputs and approval requirements. Smithery Registry publication is a separate service and was unverified.

### Codex and ChatGPT

Add one or more hosted servers to Codex CLI and review the exposed tools before calling them.

```sh
codex mcp add samedaydesk --url https://samedaydesk.com/mcp
codex mcp add neomorphic-commons --url https://api.neomorphic.io/commons/mcp
codex mcp add ein-llc --url https://ein.llc/mcp
codex mcp list
```

[Codex MCP configuration](https://developers.openai.com/codex/mcp)

In an eligible ChatGPT web workspace with permission to create MCP plugins, open **Plugins**, select **+**, and choose **Add custom MCP server**. Enter one URL from the commands above. Tool discovery on these URLs uses a public connection. Review the server and its tool permissions, acknowledge the warning, then select **Create as a plugin** and inspect the discovered tools. [ChatGPT custom MCP setup](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)

Public directory review is separate from a workspace connection. Start a **With MCP** submission in the OpenAI Plugins portal using the verified publisher identity and the public HTTPS MCP URL. The portal supplies the domain verification challenge and scans the selected server before submission. [OpenAI plugin submission](https://developers.openai.com/plugins/deploy/submission)

For an AgentCore client using the negotiated MCP `2025-11-25` revision, send Streamable HTTP POST requests with `Content-Type: application/json` and `Accept: application/json, text/event-stream`. After initialization, send the negotiated `MCP-Protocol-Version` and echo `Mcp-Session-Id` only if the server issued it. [MCP transport specification](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) and [AgentCore MCP protocol contract](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-mcp-protocol-contract.html).

## Antigravity

`plugins/samedaydesk-antigravity` is the Antigravity CLI plugin. The skills CLI does not install it. It is not a listing in `antigravity-plugins-official`. The pinned checkout and the no-listing boundary are in that plugin's README.

## Open WebUI

The [documentation import check](consumers/open-webui-documentation/) is a
separate Workspace Tool for deciding whether to use a public site's advertised
sitemap before syncing it to a Knowledge Base. It uses the free documentation
report and does not import pages. Review the source before installing it; this
repository is the source route, not an Open WebUI Community listing.

## Skills

| Skill | Capability family | Paid routes |
| --- | --- | --- |
| `samedaydesk-machine-commerce` | Current walletless public-page discovery, catalog selection and nonspending purchase-intent preflight | Live paid HTTP routes from `/api/actions` |
| `company-enrich` | Company, contact, infrastructure, and AI-readiness evidence | `/enrich` |
| `wallet-enrich` | Base wallet and contract profiling | `/wallet-enrich` |
| `web-extract` | Live walletless first use for structured extraction or bounded Markdown with supported tables; separate paid routes | `/extract`, `/extract/batch`, `/read` |
| `public-page-markdown` | Get a page as Markdown with one free `GET /md/<url>`. Check the source status and text. | For a paid read, check the exact URL, amount, network, asset and recipient against a separate authorization. Never sign a free-limit 402. |
| `repo-security-scan` | Static pre-install repository risk evidence | `/scan` |
| `schema-generate` | JSON-LD generation and structured-data gap analysis | `/schemaforge` |
| `deep-audit` | Combined company and AI-search-readiness audit | `/deep-audit` |
| `morpho-risk` | Morpho position, protection, market, and historical replay evidence | Four `/defi/morpho-*` routes |
| `opportunity-preflight` | Funded agent-work economics and hard gates | `/work/opportunity-preflight` |
| `agent-discoverability-audit` | Brand-blind rank, coverage, and stale exact-route pricing across machine-service catalogs | `/distribution/agent-discoverability-audit` |
| `payment-offer-preflight` | Credential-free x402 and MPP challenge comparison before buyer authorization | `/commerce/payment-offer-preflight` |
| `contract-qualified-search` | Search Agent402 and MPP by capability plus guaranteed output paths, or audit one known seller route | `/commerce/contract-qualified-search`, `/commerce/seller-integrity-audit` |
| `agent-surface-budget-audit` | Measure MCP and OpenAPI agent-context burden and get progressive-discovery fixes | `/distribution/agent-surface-budget-audit` |
| `settlement-proof` | Exact canonical Base USDC post-settlement verification | `/commerce/settlement-proof` |
| `transaction-receipt` | Normalized Base or Ethereum receipt, fee, and decoded transfer evidence | `/chain/transaction-receipt` |
| `wallet-policy-safety` | Exact-action and stateful delegated-wallet policy evidence | Two `/security/*wallet-policy-conformance` routes |
| `public-careers-board` | One caller-supplied public careers board, with source and coverage, from the free recipe | None. The command does not call the paid route. |
| `samedaydesk-task-result` | Acquire the published caller-result 0.1.1 archive and retain a caller-supplied result, recovery, or optional feedback statement | None. The command does not pay, sign, or settle. |
| `ein-llc-activation-continuation` | Acquire the public EIN.LLC continuation 0.1.5 archive and continue one supplied business context | None. The command does not claim, pay, or file. |
| `lockfile-defect-report` | Execute a caller-owned npm lockfile pair and compare a plain-language expectation; structured capture is optional | None. The command does not submit, award, or pay. |

## Task result

`samedaydesk-task-result` acquires the published caller and runs it on caller-owned files. From the installed skill, run `node scripts/task-result.mjs acquire --work DIR`. A missing result file returns the next action. Payment stays with a separate executor.

## EIN activation continuation

`ein-llc-activation-continuation` acquires the public EIN.LLC continuation 0.1.5 archive and runs it on caller-owned files. From the installed skill, run `node scripts/continuation.mjs acquire --work DIR`, then `assess`, `prepare`, `resume`, `status`, `show`, or `cancel` against `https://ein.llc` with `agent_assisted_human`. A missing context file returns the next action. Claim, payment, and filing stay with the human. `disposable_owner_qa` is only for an owned loopback.

## Lockfile defect report

`lockfile-defect-report` reads the current lockfile defect offer and prepares a report for a caller-owned npm lockfile v2 or v3 pair. From the installed skill, run `node scripts/report.mjs acquire --work DIR`, then run the maintained engine on the caller's `before.json` and `after.json`. Compare the caller's expected behavior with the actual delta. The structured `report --expected` mode is optional. A missing file stays missing. The kit owner fixture is not a substitute. Submission and the original one-award payment stay outside the command.

## Live contract first

For one caller-owned public HTTPS page, the two existing skills first follow
OpenAPI `x-service-info.docs.extractionTrial` on the same origin and GET the
fresh `no-store` contract before constructing any trial request. Its current
`request` describes structured extraction; `reader.request` describes bounded
Markdown with supported native HTML tables. Discovery is not authorization for
an unsolicited fetch. Both operations share the original finite hop allowance,
one concurrent lease and current expiry; a hop is not a call. Refusal or an
unknown outcome never becomes an automatic retry or payment. Direct/native
alternatives and the separate nonspending paid-intent path remain available.
The live challenge determines which payment protocols are actually offered;
historical MPP examples do not establish current availability.

Do not trust a cached price or payment example. Before any separate executor pays:

1. Read `https://agents.samedaydesk.com/api/actions` or the relevant operation
   in `https://agents.samedaydesk.com/openapi.json`.
2. Use the selected operation’s exact method, URL, query and JSON body, including
   POST for `/extract/batch`. Send only the initial unpaid request with
   `X-SameDayDesk-Agent-Source: agent-skills-v1`.
3. Validate the live HTTP 402 resource, amount, `eip155:8453` network,
   canonical Base USDC asset, and recipient.
4. Keep the public catalog skill credential-free and stop at a verified
   purchase intent.

The public `samedaydesk-machine-commerce` skill does not access wallets, sign,
create payment credentials, broadcast transactions, or replay paid requests.
Payment execution belongs to a separate capability with its own explicit
authority and receipt reconciliation.

A separately authorized executor can consume the purchase intent, select one
protocol, and reconcile `PAYMENT-RESPONSE` for x402 or `Payment-Receipt` for
MPP before using the paid output downstream.

The optional source header is declared attribution only. It is not
authentication, it contains no secret, and it cannot change price, payment, or
access. SameDayDesk reduces the exact allowlisted value to an aggregate
`agent-skills` source label so skill-driven discovery, challenges, and paid
successes can be measured separately from generic crawlers.

Discovery surfaces:

- x402 manifest: `https://agents.samedaydesk.com/.well-known/x402`
- OpenAPI: `https://agents.samedaydesk.com/openapi.json`
- MPP compatibility document: `https://agents.samedaydesk.com/mpp-openapi.json` (not proof of a paid MPP offer)
- Compact skill contract: `https://agents.samedaydesk.com/skill.md`
- Action catalog: `https://agents.samedaydesk.com/api/actions`
- MCP transport: `POST https://agents.samedaydesk.com/mcp`

## Deterministic consumer validation

The historical filename `consumers/heavy-extract-preflight.mjs` names a Node
script, not a native Grok/Heavy model. It reads local skill guidance and sends
one credential-free request for the fixed example.com target. HTTP 402 proves
only that a challenge was observed, not verified payment terms or source execution.
No model was invoked, no skill installation was tested here, and no paid replay
is available. Environment credentials, custom origins and custom targets are ignored.

```bash
node --test tests/*.test.mjs
node consumers/heavy-extract-preflight.mjs --help
```

Optional public network probe (one unpaid request, no automatic retry):

```bash
node consumers/heavy-extract-preflight.mjs
```

`--direct-preview` adds one fixed example.com read, with no redirects and a bounded
UTF-8-only preview. It is not a complete page or an equivalent extraction service.
`--out NEW_FILE` writes a new local report and refuses overwrite.

The pure consumers in `consumers/extract-record.mjs` interpret delivered records;
they neither fetch nor pay. Their `usableCandidate` is not buyer acceptance,
complete coverage, a payment receipt, or execution authority. `chargedClaim`
retains the batch field as a claim, never as payment verification.

The committed fixtures were generated offline by the exact merchant source;
see `fixtures/extract-contract/README.md`. Optional source replay requires an
existing exact merchant checkout with its own dependencies, no installation:

```bash
EXTRACT_MERCHANT_SOURCE_DIR=/path/to/exact-merchant-checkout node --test tests/*.test.mjs
```

Without that path, only the optional source-replay test is explicitly skipped.
Native model selection, installation and execution remain a separate gate.

Current walletless guidance also has offline producer fixtures at
`fixtures/walletless-first-use/`. Their separate optional replay uses the merchant
at `6517665410c4e1267d7c2a7ef8860abdeec8086c` with its locked dependencies:

```bash
FIRST_USE_MERCHANT_SOURCE_DIR=/path/to/exact-current-merchant \
  node --test --test-concurrency=1 tests/walletless-first-use.test.mjs
```

Without that input the current producer replay is explicitly skipped. These
tests compare guidance decisions and delivered records, not model execution or
live trial availability. They make no trial request over the network.

## Offline buyer recipes

With Node 22, install each checkout's locked dependencies using
`npm ci --ignore-scripts`, set `S88_MERCHANT_SOURCE_DIR` to the merchant checkout
at `4910f83bd2be1e38667f1a3cfa23c70fcff6b0c1`, then run
`npm run test:recipes`. See `tests/recipes/README.md` for exact scope.
These are direct merchant-function fixture tests, not installed model-consumer,
paid delivery, or live financial evidence. The runner blocks network fallthrough
and verifies the imported merchant source bytes.
