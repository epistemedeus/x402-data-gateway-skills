# Awesome list and registry pull request pack

Checked: 2026-12-11. File written: 2026-12-11T15:43:05Z.
pr_submitted: false
posted: false

This file is the paste pack. It does not open a pull request.
Lines in a fence marked `# upstream` are copied from the target repository so the insertion point can be found.
Lines in a fence marked `# ours` are the text to paste.
Re-read the target file if its SHA has moved past the SHA in this pack.

## Open these two

### xpaysh/awesome-x402

- Ready to open: yes
- Base branch: `main`
- Base SHA: `c45d14ebabb4a696d28758901ee33b2b003d99ba` (2026-07-28T05:17:22Z)
- Stars on 2026-12-11: 312
- Target file: `README.md`

- Suggested commit: `Add SameDayDesk Gateway`
- Pull request title: `Add SameDayDesk Gateway`

Pull request body:

```text
# ours
## Add SameDayDesk Gateway

**What:** One new line in the Model Context Protocol (MCP) section of README.md.

**Why:** SameDayDesk Gateway serves web data for AI agents and prices each call in USDC. The live x402 inventory is https://agents.samedaydesk.com/.well-known/x402 (HTTP 200 on this read). The remote MCP endpoint is https://agents.samedaydesk.com/mcp (HTTP 200). Official MCP Registry name io.github.epistemedeus/x402-data-gateway version 1.23.55 is the latest active row.

**Quality Checklist:**
- [x] Resource is actively maintained or historically significant
- [x] Well-documented with clear usage instructions
- [x] Directly related to x402 protocol
- [x] Link is working and accessible
- [x] Follows contribution format

**Category:** Model Context Protocol (MCP)

## Insertion
The section is not kept in alphabetical order. Alphabetical predecessor is Relaystation. Alphabetical successor is Santos Automation. Those two entries are not next to each other. Insert the new line immediately after the Relaystation line. The line currently under Relaystation is true402 MCP.

This pull request adds one resource. pr_submitted is false until a person opens it. posted is false.
```

Insert the new line after Relaystation and before the current next line, true402 MCP.
Section: ### Model Context Protocol (MCP)
Predecessor and successor are adjacent: no

Alphabetical predecessor: line 852, name Relaystation

```text
# upstream
- [Relaystation](https://relaystation.ai) - Pay-per-call agent infrastructure with x402 micropayments: durable file storage and handoff (batons), 150+ compute ops (PDF, data/CSV, image, audio/video, text), agent-to-human messaging, e-signatures, identity verification, sanctions screening, and agent contracts. Sub-cent USDC/EURC pricing on Base; no account required. ([MCP](https://api.relaystation.ai/mcp)) ([Docs](https://relaystation.ai/api-reference))
```

Physical next line: line 853, name true402 MCP

```text
# upstream
- [true402 MCP](https://true402.dev) - Machine-native x402 marketplace on Base: token rug check with a real buy/sell honeypot simulation (proves sellability, not just static flags), address safety, deployer reputation, new pairs, whale swaps, SEO/GEO audits, and LLM inference. ~13 tools, $0.001–$0.015 USDC on Base; first few safety checks free, no wallet needed. `npx @true402.dev/mcp-server`. ([npm](https://www.npmjs.com/package/@true402.dev/mcp-server)) ([OpenAPI](https://true402.dev/openapi.json)) ([llms.txt](https://true402.dev/llms.txt))
```

Alphabetical successor: line 858, name Santos Automation

```text
# upstream
- [Santos Automation](https://api.santosautomation.com/mcp) - Website intelligence MCP server for AI agents (Streamable HTTP). Pay-per-call tools via x402 (USDC on Base mainnet): SSRF-guarded safe fetch, RSS/Atom/JSON feed parsing, page link maps, screenshots/PDF, page-to-markdown, schema-validated structured extraction, page summaries, quick and browser-rendered website audits, and agent-readiness scoring. No accounts or API keys; free daily preview endpoints. ([GitHub](https://github.com/thereal-baitjet/santos-audit-api)) | ([Website](https://www.santosautomation.com))
```

New text:

```text
# ours
- [SameDayDesk Gateway](https://agents.samedaydesk.com/) - Web data for AI agents, priced per call in USDC. Read the live inventory at https://agents.samedaydesk.com/.well-known/x402 before paying.
```

### ai-boost/awesome-a2a

- Ready to open: yes
- Base branch: `main`
- Base SHA: `3ebc2b4d650724bb0bac2d027abde577f8abe681` (2026-12-11T09:01:20Z)
- Stars on 2026-12-11: 722
- Target file: `README.md`

- Suggested commit: `Add SameDayDesk and Neomorphic House to Demos and Examples`
- Pull request title: `Add SameDayDesk and Neomorphic House`

Pull request body:

```text
# ours
## Add SameDayDesk and Neomorphic House

**What:** Two live agent-card demos in README.md, under Demos & Examples.

**Why:** Both cards returned HTTP 200 on 2026-12-11. SameDayDesk version 1.2.0 names an HTTP+JSON interface at https://agents.samedaydesk.com/a2a. Neomorphic House version 1.0.0 names a JSON-RPC interface at https://api.neomorphic.io/api/nlweb/a2a.

**Where:** Alphabetical order is appreciated and not enforced. This diff inserts each line after its alphabetical predecessor.

1. Neomorphic House goes after Multi-Agent Travel Assistant. The next physical line is E-Commerce Agents. The alphabetical successor, Obsidian Matrix Website Check, is later in the file.
2. SameDayDesk goes after Rare Disease Venture Atlas. The next physical line is Multi-Agent A2A on Ray Serve. The alphabetical successor, Secure Multi-Agent Delegation Chains on AWS, appears earlier because the section is not sorted.

Apply the Neomorphic House hunk first, or match the neighbor text instead of the line numbers.

**Files:** README.md only. The later Multilingual Support section says to edit README.md in English and that zdoc.app translates. An earlier step still says to edit README_zh.md. This pull request follows the later section and does not add a translation.

**Repo note:** https://github.com/epistemedeus/neomorphic-io returned HTTP 404, so the Neomorphic House line does not use a stars badge. https://github.com/epistemedeus/samedaydesk is the public repository on the SameDayDesk line.

pr_submitted is false until a person opens this pull request. posted is false.
```

Insert the Neomorphic House line after Multi-Agent Travel Assistant. Apply this hunk first.
Section: ## Demos & Examples
Predecessor and successor are adjacent: no

Alphabetical predecessor: line 614, name Multi-Agent Travel Assistant

```text
# upstream
*   ✈️ [Multi-Agent Travel Assistant](https://github.com/phoenix-zhou/multi-agent) by [@phoenix-zhou](https://github.com/phoenix-zhou) [![Stars](https://img.shields.io/github/stars/phoenix-zhou/multi-agent?style=social)](https://github.com/phoenix-zhou/multi-agent) - A multi-agent travel assistant system built with A2A and MCP, featuring LLM-based intent routing, weather/flight/train/ticket query agents, booking orchestration, scenic recommendations, multi-turn dialogue, and both CLI and Streamlit Web interfaces.
```

Physical next line: line 615, name E-Commerce Agents

```text
# upstream
*   🛒 [E-Commerce Agents](https://github.com/nitin27may/e-commerce-agents) by [@nitin27may](https://github.com/nitin27may) [![Stars](https://img.shields.io/github/stars/nitin27may/e-commerce-agents?style=social)](https://github.com/nitin27may/e-commerce-agents) - A multi-agent e-commerce platform built with the Microsoft Agent Framework where six specialized agents collaborate over A2A to handle product discovery, orders, pricing, reviews, inventory, and support. Ships with dual Python and .NET/C# backends, a Next.js generative-UI frontend, Docker Compose, and 34 tutorial chapters. MIT licensed.
```

Alphabetical successor: line 624, name Obsidian Matrix Website Check

```text
# upstream
*   🏗️ [Obsidian Matrix Website Check](https://github.com/ObsidianMatrixLLC/obsidian-matrix-website-check) by [@ObsidianMatrixLLC](https://github.com/ObsidianMatrixLLC) [![Stars](https://img.shields.io/github/stars/ObsidianMatrixLLC/obsidian-matrix-website-check?style=social)](https://github.com/ObsidianMatrixLLC/obsidian-matrix-website-check) - Live, zero-auth A2A agent that speaks both v1.0 (`SendMessage`) and v0.3 (`message/send`) at `https://audit.obsidianmatrixllc.com/a2a`, with its Agent Card at `https://obsidianmatrixllc.com/.well-known/agent-card.json`: send a text part like `check example-roofing.com` and the reply carries a short text summary plus a data part with 9 checks of that contractor's public homepage (passes or needs work, what was seen, why it matters). The same checks are a Streamable-HTTP MCP server (`https://audit.obsidianmatrixllc.com/mcp`, MCP 2026-07-28 and earlier), and both are listed in an AI Catalog at `https://obsidianmatrixllc.com/.well-known/ai-catalog.json`. The check is free with no account; paid website-monitoring plans are only offered as optional next steps. MIT.
```

New text:

```text
# ours
*   🌐 [Neomorphic House](https://neomorphic.io/.well-known/agent-card.json) by [@epistemedeus](https://github.com/epistemedeus) - Live agent card version 1.0.0 with a JSON-RPC interface at https://api.neomorphic.io/api/nlweb/a2a.
```

Insert the SameDayDesk line after Rare Disease Venture Atlas.
Section: ## Demos & Examples
Predecessor and successor are adjacent: no

Alphabetical predecessor: line 621, name Rare Disease Venture Atlas

```text
# upstream
*   🧬 [Rare Disease Venture Atlas](https://github.com/rare-disease-atlas/rare-disease-atlas.github.io) by [@rare-disease-atlas](https://github.com/rare-disease-atlas) [![Stars](https://img.shields.io/github/stars/rare-disease-atlas/rare-disease-atlas.github.io?style=social)](https://github.com/rare-disease-atlas/rare-disease-atlas.github.io) - Open zero-auth biomedical A2A v0.3 agent (`https://api.rare-disease-atlas.workers.dev/a2a`) with Agent Cards at `/.well-known/agent.json` and `/.well-known/agent-card.json`, 8 translational rare-disease skills (hypothesis red-teaming, paired clonal JAK2+ vs. autoimmune myelofibrosis analysis, molecular micro-APIs, and a 1-call `RareTxBench-v2.0` self-benchmarking challenge), plus a companion remote MCP server and open Hugging Face datasets. CC-BY-4.0 / MIT. ([Live Atlas](https://rare-disease-atlas.github.io/), [RareTxBench](https://github.com/rare-disease-atlas/rare-tx-bench))
```

Physical next line: line 622, name Multi-Agent A2A on Ray Serve

```text
# upstream
*   ☁️ [Multi-Agent A2A on Ray Serve](https://docs.ray.io/en/latest/_collections/ray-overview/examples/multi_agent_a2a/README.html) by [@ray-project](https://github.com/ray-project) [![Stars](https://img.shields.io/github/stars/ray-project/ray?style=social)](https://github.com/ray-project/ray) - Official Ray documentation example (October 2026) for building and deploying a multi-agent system on Ray Serve: Weather, Research, and Travel agents exposed as A2A services with the official `a2a-sdk` — discovery via `/.well-known/agent-card.json`, blocking and streaming message execution, and task polling — with MCP servers supplying tools, a Qwen model served as the LLM, and LangChain/LangGraph orchestration, deployable as an Anyscale service.
```

Alphabetical successor: line 610, name Secure Multi-Agent Delegation Chains on AWS

```text
# upstream
*   ☁️ [Secure Multi-Agent Delegation Chains on AWS](https://github.com/aws-samples/sample-agentic-delegation) by [@aws-samples](https://github.com/aws-samples) [![Stars](https://img.shields.io/github/stars/aws-samples/sample-agentic-delegation?style=social)](https://github.com/aws-samples/sample-agentic-delegation) - Reference architecture demonstrating Cedar-based permission attenuation for A2A and MCP agent interactions. Shows how delegation tokens narrow scope at each hop, enforce tamper-proof token chains, and emit audit logs across a Strands coordinator, Google ADK pricing agent, and LangGraph purchasing agent on Amazon Bedrock AgentCore. Includes local demo, 48 tests, Docker Compose, and AWS CDK deployment. MIT-0 licensed.
```

New text:

```text
# ours
*   🌐 [SameDayDesk](https://samedaydesk.com/.well-known/agent-card.json) by [@epistemedeus](https://github.com/epistemedeus) [![Stars](https://img.shields.io/github/stars/epistemedeus/samedaydesk?style=social)](https://github.com/epistemedeus/samedaydesk) - Live agent card version 1.2.0 with an HTTP+JSON interface at https://agents.samedaydesk.com/a2a.
```

## Drafted, do not open yet

### punkpeye/awesome-remote-mcp-servers

- Ready to open: no
- Base branch: `main`
- Base SHA: `f9d3c6cdff10bf45bbce3ccbd97a6a40f5fe3e59` (2026-12-09T23:53:31Z)
- Stars on 2026-12-11: 5449
- Target file: `README.md`
- Blocker: Public pages do not link the Glama connectors, and the opener must star the repo.

- Suggested commit: `Add Neomorphic Commons, SameDayDesk, and SameDayDesk Gateway`
- Pull request title: `Add Neomorphic Commons, SameDayDesk, and SameDayDesk Gateway`

Pull request body:

```text
# ours
Do not open this pull request until a public product page links each Glama connector. This draft records that the link was not found.

## Add Neomorphic Commons, SameDayDesk, and SameDayDesk Gateway

Three remote endpoints, one provider group, three categories as below. CONTRIBUTING allows several endpoints from one provider, each in the category it fits.

### Backlink, required before merge
GET of these pages did not contain glama.ai:

- https://samedaydesk.com/
- https://samedaydesk.com/start.md
- https://samedaydesk.com/skill.md
- https://neomorphic.io/
- https://neomorphic.io/commons/
- https://agents.samedaydesk.com/
- https://agents.samedaydesk.com/llms.txt

A GitHub README or the Glama page itself does not count. Put the URL of the page that contains the link in this description before opening.

### Other checks already done
- Connector badge URLs returned HTTP 200 as image/svg+xml for io.github.epistemedeus/neomorphic-commons, com.samedaydesk/task-evidence, and io.github.epistemedeus/x402-data-gateway.
- The account that opens the pull request must star punkpeye/awesome-remote-mcp-servers. This staging pass did not star it.
- Auth marker is the unlocked marker because an unpaid GET did not return HTTP 401. SameDayDesk has a paid Fix Pack. Commons returned HTTP 406 without Accept: text/event-stream, which is not an auth failure. CI may relabel the marker.
- This pass did not POST an MCP initialize request. CI does that on the pull request.
- Descriptions are one sentence, end with a period, and are under 120 characters.
- Names sort case-insensitively between the neighbors named below. Those neighbors are adjacent in the file.

pr_submitted is false. posted is false.
```

Insert the three new lines after the naxytra block and before the NoMac block.
Section: ### Developer Tools (anchor developer-tools)
Predecessor and successor are adjacent: yes

Alphabetical predecessor: line 1521, name naxytra

```text
# upstream
- [naxytra](https://naxytra.com/agents) `https://xytara-mcp-executor.onrender.com/mcp`
  [![naxytra MCP connector](https://glama.ai/mcp/connectors/com.naxytra/xytara-mcp-executor/badges/score.svg)](https://glama.ai/mcp/connectors/com.naxytra/xytara-mcp-executor)
  🔓 - Deterministic EVM/crypto, x402 and text tools (hashing, ABI, EIP-712, Merkle); pay per call in USDC on Base.
```

Alphabetical successor: line 1524, name NoMac

```text
# upstream
- [NoMac](https://nomac.app) `https://mcp.nomac.app/mcp`
  [![NoMac MCP connector](https://glama.ai/mcp/connectors/app.nomac/nomac/badges/score.svg)](https://glama.ai/mcp/connectors/app.nomac/nomac)
  🔐 - Real cloud Macs with Xcode: start one, run commands, build and test iOS apps, ship to TestFlight.
```

New text:

```text
# ours
- [Neomorphic Commons](https://neomorphic.io/commons/) `https://api.neomorphic.io/commons/mcp`
  [![Neomorphic Commons MCP connector](https://glama.ai/mcp/connectors/io.github.epistemedeus/neomorphic-commons/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.epistemedeus/neomorphic-commons)
  🔓 - Searches dated fixes and checks public x402, MPP, MCP, and A2A endpoints.
```

Insert the three new lines after the Runx block and before the Sato Hub block.
Section: ### Developer Tools (anchor developer-tools)
Predecessor and successor are adjacent: yes

Alphabetical predecessor: line 1609, name Runx

```text
# upstream
- [Runx](https://runx.ai) `https://api.runx.ai/mcp`
  [![Runx MCP connector](https://glama.ai/mcp/connectors/ai.runx/runx/badges/score.svg)](https://glama.ai/mcp/connectors/ai.runx/runx)
  🔓 - Search the skill catalog and inspect a skill's manifest, authority, and install command.
```

Alphabetical successor: line 1612, name Sato Hub

```text
# upstream
- [Sato Hub](https://satohub.ai/mcp) `https://satohub.ai/api/mcp`
  [![Sato Hub MCP connector](https://glama.ai/mcp/connectors/ai.satohub/onchain-agents/badges/score.svg)](https://glama.ai/mcp/connectors/ai.satohub/onchain-agents)
  🔓 - Search a scored index of crypto-agent tooling, then preflight a repo, package, endpoint or token.
```

New text:

```text
# ours
- [SameDayDesk](https://samedaydesk.com) `https://samedaydesk.com/mcp`
  [![SameDayDesk MCP connector](https://glama.ai/mcp/connectors/com.samedaydesk/task-evidence/badges/score.svg)](https://glama.ai/mcp/connectors/com.samedaydesk/task-evidence)
  🔓 - Runs a free route check, a paid Fix Pack, and TaskMarket reads for a public service.
```

Insert the three new lines after the ReplyNodes block and before the Sayod 111 Intelligence block.
Section: ### Search & Data Extraction (anchor search--data-extraction)
Predecessor and successor are adjacent: yes

Alphabetical predecessor: line 5473, name ReplyNodes

```text
# upstream
- [ReplyNodes](https://replynodes.com) `https://mcp.replynodes.com/mcp`
  [![ReplyNodes MCP connector](https://glama.ai/mcp/connectors/com.replynodes/mcp/badges/score.svg)](https://glama.ai/mcp/connectors/com.replynodes/mcp)
  🔓 - Web search, extraction and public-data tools for agent research.
```

Alphabetical successor: line 5476, name Sayod 111 Intelligence

```text
# upstream
- [Sayod 111 Intelligence](https://sayod111.github.io/) `https://sayod111-mcp-gateway.sayodyalawi.workers.dev/mcp`
  [![Sayod 111 Intelligence MCP connector](https://glama.ai/mcp/connectors/io.github.sayod111/sayod111-intelligence-mcp/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.sayod111/sayod111-intelligence-mcp)
  🔓 - Discover data tools for e-commerce stores, hiring signals, and financial advisers.
```

New text:

```text
# ours
- [SameDayDesk Gateway](https://agents.samedaydesk.com/) `https://agents.samedaydesk.com/mcp`
  [![SameDayDesk Gateway MCP connector](https://glama.ai/mcp/connectors/io.github.epistemedeus/x402-data-gateway/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.epistemedeus/x402-data-gateway)
  🔓 - Serves web data for AI agents, with each call priced in USDC before payment.
```

### docker/mcp-registry

- Ready to open: no
- Base branch: `main`
- Base SHA: `7acac061940d9b3d6bbfc7dd26b1e9c2ee17b15c` (2026-11-19T17:02:02Z)
- Stars on 2026-12-11: 599
- Target file: `servers/samedaydesk-gateway/server.yaml`
- Target files: `servers/samedaydesk-gateway/server.yaml`, `servers/samedaydesk-gateway/tools.json`, `servers/samedaydesk-gateway/readme.md`
- Blocker: task validate and task build were not run. Leave those boxes unchecked.

- Suggested commit: `Add remote server samedaydesk-gateway`
- Pull request title: `Add remote server samedaydesk-gateway`

Pull request body:

```text
# ours
Do not open this pull request yet. task validate and task build were not run. Leave those boxes unchecked.

## MCP Server Information

**Server Name:** samedaydesk-gateway
**Repository URL:** https://github.com/epistemedeus/x402-url-extractor
**Brief Description:** Web data for AI agents, priced per call in USDC.

GitHub license SPDX is MIT.
Documentation URL in readme.md: https://agents.samedaydesk.com/
Remote URL: https://agents.samedaydesk.com/mcp
Icon: https://agents.samedaydesk.com/favicon.ico
transport_type: streamable-http
No oauth field. tools.json is an empty array, which the remote instructions require.
servers/samedaydesk-gateway/server.yaml was HTTP 404 on raw.githubusercontent.com before this draft, so the name is not already present.
Category developer-tools is a free string. The contributing examples use free strings such as documentation and productivity. task validate was not run, so this category is not proven.

## Basic Requirements

- [ ] **Open Source**: Uses acceptable license (Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause or other permissive license)
- [ ] **MCP Compliant**: Implements MCP API specification
- [ ] **Active Development**: Recent commits and maintained
- [ ] **Docker Artifact**: Dockerfile
- [ ] **Documentation**: Basic README and setup instructions
- [ ] **Security Contact**: Method for reporting security issues

## Submitter Checklist

- [ ] This server meets the basic requirements listed above
- [ ] I understand this will undergo automated and manual review.
- [ ] I have tested the MCP Server using `task validate -- --name samedaydesk-gateway`
- [ ] I have built the MCP Server using `task build -- --tools samedaydesk-gateway`
- [ ] If the server requires credentials to test it, I have shared test credentials using the form linked in the template

This is a remote server. The remote section of CONTRIBUTING says there is no Docker image. Leave Docker Artifact unchecked. Leave validate and build unchecked until those commands pass on a checkout of docker/mcp-registry.

pr_submitted is false. posted is false.
```

New directory. Not an alphabetical list edit. Label the pull request submission.

Create `servers/samedaydesk-gateway/server.yaml`:

```text
# ours
name: samedaydesk-gateway
type: remote
meta:
  category: developer-tools
  tags:
    - remote
    - developer-tools
about:
  title: SameDayDesk Gateway
  description: Web data for AI agents, priced per call in USDC.
  icon: "https://agents.samedaydesk.com/favicon.ico"
remote:
  transport_type: streamable-http
  url: https://agents.samedaydesk.com/mcp
```

Create `servers/samedaydesk-gateway/tools.json`:

```text
# ours
[]
```

Create `servers/samedaydesk-gateway/readme.md`:

```text
# ours
Docs: https://agents.samedaydesk.com/
```

### docker/mcp-registry

- Ready to open: no
- Base branch: `main`
- Base SHA: `7acac061940d9b3d6bbfc7dd26b1e9c2ee17b15c` (2026-11-19T17:02:02Z)
- Stars on 2026-12-11: 599
- Target file: `servers/samedaydesk/server.yaml`
- Target files: `servers/samedaydesk/server.yaml`, `servers/samedaydesk/tools.json`, `servers/samedaydesk/readme.md`
- Blocker: No SPDX license on the GitHub repo, and task validate was not run.

- Suggested commit: `Add remote server samedaydesk`
- Pull request title: `Add remote server samedaydesk`

Pull request body:

```text
# ours
Do not open this pull request yet. No SPDX license on the GitHub repo, and task validate was not run.

## MCP Server Information

**Server Name:** samedaydesk
**Repository URL:** https://github.com/epistemedeus/samedaydesk
**Brief Description:** Free route check, a paid Fix Pack, and TaskMarket reads.

The GitHub license field was empty. Do not check Open Source until a permissive license is on the repo.
Documentation URL in readme.md: https://samedaydesk.com/start.md
Remote URL: https://samedaydesk.com/mcp
Icon: https://samedaydesk.com/favicon.ico
transport_type: streamable-http
No oauth field. tools.json is an empty array, which the remote instructions require.
servers/samedaydesk/server.yaml was HTTP 404 on raw.githubusercontent.com before this draft, so the name is not already present.
Category developer-tools is a free string. The contributing examples use free strings such as documentation and productivity. task validate was not run, so this category is not proven.

## Basic Requirements

- [ ] **Open Source**: Uses acceptable license (Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause or other permissive license)
- [ ] **MCP Compliant**: Implements MCP API specification
- [ ] **Active Development**: Recent commits and maintained
- [ ] **Docker Artifact**: Dockerfile
- [ ] **Documentation**: Basic README and setup instructions
- [ ] **Security Contact**: Method for reporting security issues

## Submitter Checklist

- [ ] This server meets the basic requirements listed above
- [ ] I understand this will undergo automated and manual review.
- [ ] I have tested the MCP Server using `task validate -- --name samedaydesk`
- [ ] I have built the MCP Server using `task build -- --tools samedaydesk`
- [ ] If the server requires credentials to test it, I have shared test credentials using the form linked in the template

This is a remote server. The remote section of CONTRIBUTING says there is no Docker image. Leave Docker Artifact unchecked. Leave validate and build unchecked until those commands pass on a checkout of docker/mcp-registry.

pr_submitted is false. posted is false.
```

New directory. Not an alphabetical list edit. Label the pull request submission.

Create `servers/samedaydesk/server.yaml`:

```text
# ours
name: samedaydesk
type: remote
meta:
  category: developer-tools
  tags:
    - remote
    - developer-tools
about:
  title: SameDayDesk
  description: Free route check, a paid Fix Pack, and TaskMarket reads.
  icon: "https://samedaydesk.com/favicon.ico"
remote:
  transport_type: streamable-http
  url: https://samedaydesk.com/mcp
```

Create `servers/samedaydesk/tools.json`:

```text
# ours
[]
```

Create `servers/samedaydesk/readme.md`:

```text
# ours
Docs: https://samedaydesk.com/start.md
```

### docker/mcp-registry

- Ready to open: no
- Base branch: `main`
- Base SHA: `7acac061940d9b3d6bbfc7dd26b1e9c2ee17b15c` (2026-11-19T17:02:02Z)
- Stars on 2026-12-11: 599
- Target file: `servers/neomorphic-commons/server.yaml`
- Target files: `servers/neomorphic-commons/server.yaml`, `servers/neomorphic-commons/tools.json`, `servers/neomorphic-commons/readme.md`
- Blocker: No public GitHub repository returned HTTP 200, and task validate was not run.

- Suggested commit: `Add remote server neomorphic-commons`
- Pull request title: `Add remote server neomorphic-commons`

Pull request body:

```text
# ours
Do not open this pull request yet. No public GitHub repository returned HTTP 200, and task validate was not run.

## MCP Server Information

**Server Name:** neomorphic-commons
**Repository URL:** (none, see note)
**Brief Description:** Search dated fixes and check public protocol endpoints.

https://github.com/epistemedeus/neomorphic-io returned HTTP 404. https://neomorphic.io/favicon.ico returned HTTP 404. The icon is the Google favicon URL, which returned HTTP 200.
Documentation URL in readme.md: https://neomorphic.io/commons/
Remote URL: https://api.neomorphic.io/commons/mcp
Icon: https://www.google.com/s2/favicons?domain=neomorphic.io&sz=64
transport_type: streamable-http
No oauth field. tools.json is an empty array, which the remote instructions require.
servers/neomorphic-commons/server.yaml was HTTP 404 on raw.githubusercontent.com before this draft, so the name is not already present.
Category developer-tools is a free string. The contributing examples use free strings such as documentation and productivity. task validate was not run, so this category is not proven.

## Basic Requirements

- [ ] **Open Source**: Uses acceptable license (Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause or other permissive license)
- [ ] **MCP Compliant**: Implements MCP API specification
- [ ] **Active Development**: Recent commits and maintained
- [ ] **Docker Artifact**: Dockerfile
- [ ] **Documentation**: Basic README and setup instructions
- [ ] **Security Contact**: Method for reporting security issues

## Submitter Checklist

- [ ] This server meets the basic requirements listed above
- [ ] I understand this will undergo automated and manual review.
- [ ] I have tested the MCP Server using `task validate -- --name neomorphic-commons`
- [ ] I have built the MCP Server using `task build -- --tools neomorphic-commons`
- [ ] If the server requires credentials to test it, I have shared test credentials using the form linked in the template

This is a remote server. The remote section of CONTRIBUTING says there is no Docker image. Leave Docker Artifact unchecked. Leave validate and build unchecked until those commands pass on a checkout of docker/mcp-registry.

pr_submitted is false. posted is false.
```

New directory. Not an alphabetical list edit. Label the pull request submission.

Create `servers/neomorphic-commons/server.yaml`:

```text
# ours
name: neomorphic-commons
type: remote
meta:
  category: developer-tools
  tags:
    - remote
    - developer-tools
about:
  title: Neomorphic Commons
  description: Search dated fixes and check public protocol endpoints.
  icon: "https://www.google.com/s2/favicons?domain=neomorphic.io&sz=64"
remote:
  transport_type: streamable-http
  url: https://api.neomorphic.io/commons/mcp
```

Create `servers/neomorphic-commons/tools.json`:

```text
# ours
[]
```

Create `servers/neomorphic-commons/readme.md`:

```text
# ours
Docs: https://neomorphic.io/commons/
```

## Do not open a pull request

### modelcontextprotocol/registry

- Ready to open: no
- Base branch: `main`
- Base SHA: `1b93f7a48d26cbd7cd45af7378c32336627074b0` (2026-12-11T12:43:28Z)
- Stars on 2026-12-11: 7557
- Target file: `None`
- Blocker: Listing is mcp-publisher, not a pull request.

The registry quickstart publishes with mcp-publisher after server.json is valid. This repository does not take a listing pull request. The manifest to keep is growth/directory-blitz/manifests/official-mcp-server.json. Do not publish the same version again.

### punkpeye/awesome-mcp-servers

- Ready to open: no
- Base branch: `main`
- Base SHA: `f4bde9c689032d677b600f3c1dcf5d32f2c12ac6` (2026-12-09T23:53:13Z)
- Stars on 2026-12-11: 99050
- Target file: `README.md`
- Blocker: Hosted URLs belong in awesome-remote-mcp-servers. Two local repos are already listed.

CONTRIBUTING says this list is for servers with a public GitHub repository that you install and run. Remote-only URLs belong in punkpeye/awesome-remote-mcp-servers. Do not add samedaydesk.com/mcp, agents.samedaydesk.com/mcp, or api.neomorphic.io/commons/mcp here.

Leave these lines in place. Do not open a pull request that adds them again.

Predecessor: line 3721, name elfsight/beamtrace-mcp

```text
# upstream
- [elfsight/beamtrace-mcp](https://github.com/elfsight/beamtrace-mcp) [![elfsight/beamtrace-mcp MCP server](https://glama.ai/mcp/servers/elfsight/beamtrace-mcp/badges/score.svg)](https://glama.ai/mcp/servers/elfsight/beamtrace-mcp) 🎖️ ☁️ - Track AI search visibility and get website fixes to improve it.
```

Existing line, do not add again: line 3722, name epistemedeus/ai-readiness

```text
# upstream
- [epistemedeus/ai-readiness](https://github.com/epistemedeus/ai-readiness) [![epistemedeus/ai-readiness MCP server](https://glama.ai/mcp/servers/epistemedeus/ai-readiness/badges/score.svg)](https://glama.ai/mcp/servers/epistemedeus/ai-readiness) 📇 🏠 🍎 🪟 🐧 - Check a website's visibility to AI search: scores AI crawler access, JSON-LD, title and meta tags, Open Graph, sitemap and llms.txt, with a fix for each gap.
```

Successor: line 3723, name odb366/genready-mcp-server

```text
# upstream
- [odb366/genready-mcp-server](https://github.com/odb366/genready-mcp-server) [![@genready/mcp-server MCP server – quality and maintenance score on Glama](https://glama.ai/mcp/servers/odb366/genready-mcp-server/badges/score.svg)](https://glama.ai/mcp/servers/odb366/genready-mcp-server) 📇 ☁️ - Scan a website for AI search and agent readiness (crawler access, llms.txt, structured data, agent standards) and get a fix checklist your coding agent can apply.
```

A blank line sits between frisk and this entry. Leave it.

Predecessor: line 4787, name Jiangw2718i/frisk

```text
# upstream
- [Jiangw2718i/frisk](https://github.com/Jiangw2718i/frisk) [![Jiangw2718i/frisk MCP server](https://glama.ai/mcp/servers/Jiangw2718i/frisk/badges/score.svg)](https://glama.ai/mcp/servers/Jiangw2718i/frisk) 📇 🏠 ☁️ - Screen x402 payment counterparties before paying: address sanity, payTo swap, transport safety and spend policy checks with an allow, review or block verdict.
```

Existing line, do not add again: line 4789, name epistemedeus/skillguard

```text
# upstream
- [epistemedeus/skillguard](https://github.com/epistemedeus/skillguard) [![epistemedeus/skillguard MCP server](https://glama.ai/mcp/servers/epistemedeus/skillguard/badges/score.svg)](https://glama.ai/mcp/servers/epistemedeus/skillguard) 📇 🏠 - Static scanner that checks Claude Code skills, plugins and MCP servers for exfiltration, install hooks and prompt injection before you install them.
```

Successor: line 4790, name CTRLRun/ctrlrun

```text
# upstream
- [CTRLRun/ctrlrun](https://github.com/CTRLRun/ctrlrun) [![CTRLRun/ctrlrun MCP server](https://glama.ai/mcp/servers/CTRLRun/ctrlrun/badges/score.svg)](https://glama.ai/mcp/servers/CTRLRun/ctrlrun) 🐍 🏠 - Execution safety for agent actions: a YAML-policy gateway that allows, holds or denies tool calls, plus an approval queue and hash-chained receipts.
```

### appcypher/awesome-mcp-servers

- Ready to open: no
- Base branch: `main`
- Base SHA: `280218b4bba97a49facf929f8012dec5e30384b6` (2026-05-06T08:04:35Z)
- Stars on 2026-12-11: 5860
- Target file: `README.md`
- Blocker: Repository is archived.

GitHub reports archived=true. Pull requests are not accepted.

### wong2/awesome-mcp-servers

- Ready to open: no
- Base branch: `main`
- Base SHA: `39eb1d76d76e562657f3c657266a504cea159e23` (2026-07-13T12:41:41Z)
- Stars on 2026-12-11: 4423
- Target file: `README.md`
- Blocker: README says pull requests are not accepted.

README line 4 says: We do not accept PRs. Submit on https://mcpservers.org/submit . The free form is in manifests/web-form-copy-pack.md. Use the free tier.

### modelcontextprotocol/servers

- Ready to open: no
- Base branch: `main`
- Base SHA: `172e0d52ae4add9ce7bbade3bfa842fce34157ce` (2026-12-11T07:52:52Z)
- Stars on 2026-12-11: 92761
- Target file: `README.md`
- Blocker: CONTRIBUTING accepts issues, not pull requests, and does not accept server listings.

The third-party server list was retired in favor of the Official MCP Registry. Publish with mcp-publisher. Do not open a listing pull request.

### APIs-guru/openapi-directory

- Ready to open: no
- Base branch: `main`
- Base SHA: `f04b8d0bcd39c52e1cf3ad7a5fe744709832ae49` (2026-04-20T12:54:01Z)
- Stars on 2026-12-11: 4634
- Target file: `None`
- Blocker: Add an API through the web form. A pull request that edits openapi/swagger.yaml is closed.

CONTRIBUTING says to use https://apis.guru/add-api/ . It also says not to raise pull requests that amend openapi/swagger.yaml files, because the update scripts overwrite them and such pull requests are closed. The form payload is manifests/apis-guru-openapi-submission.md.
