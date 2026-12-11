# Thread 5. What broke on the wire, and the tools that check it

posted: false

## 1

Four Dec 11 reads, then the tools that encode the pass rules. Census at 4:36 AM Pacific. ERC-8004 index at 6:28 AM. Registry pulse at 7:04 AM. Help-article fetch at 6:17 AM.

## 2

Discovery: canonical server card incomplete on 1,112 of 1,200 MCP census targets. AI catalog incomplete on 1,098. On the registry pulse, 154 of 959 hosts served a catalog, and 140 of those were specVersion 1.0.

## 3

Payments: 198 of 648 HTTP 402s were header-ready. 4 of 141 MPP targets passed. 78 header values or blocks crossed 8,192 bytes. A pass keeps the value at or under 6,500.

## 4

Identity: the ERC-8004 index reported 2,590,732 agents and 0 validators. Mean wire score of the 104 we checked was 25/100. Max 64. SEP-2127 full pass: 1 of 104. MCP full pass: 2. x402 full pass: 8.

## 5

Custom GPT actions hit four live forum strings today: a U+202A display name, Command MCP Server detected, The latest scan did not complete, and a client-side block before the call left the machine.

## 6

gpt-action-to-mcp writes the remote server. wire-conformance-doctor prints the failure code and a patch. agent-rail-kit refuses an over-budget challenge. The census rows are CC0.

## 7

SameDayDesk, "One line for your customers' AI", is $249. The doctor source:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor
