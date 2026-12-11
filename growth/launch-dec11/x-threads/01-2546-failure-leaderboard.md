# Thread 1. 2,546 endpoints, then the Dec 11 registry

posted: false

## 1

We probed 2,546 live MCP, x402, MPP, and A2A endpoints this morning. 261 passed. 10 warned. 2,214 failed. 61 never returned HTTP. That fail count is 87.0% of the sample.

## 2

The sample is 1,200 MCP, 800 x402, 141 MPP, and 405 A2A. MCP registry rows were capped per host. The 800 x402 targets are a stride across a bazaar catalog that reported 48,569 resources.

## 3

MCP: 21 of 1,200 passed. 450 accepted initialize. 1,112 had no complete canonical server card. 1,098 had no complete AI catalog. 72 had a tool with no boolean readOnlyHint.

## 4

x402: 648 of 786 HTTP responses were 402. 198 were header-ready. 395 of those 402s missed CORS for payment-required. 78 overflowed 8,192 bytes. 9 decoded challenges had no bazaar extension.

## 5

MPP: 4 of 141 passed. A2A: 38 of 405 cards had name, a URL or supportedInterfaces, and a skills array. The probe sent no payment and called no tool.

## 6

Same day, 7:04 AM Pacific, a second read: 1,812 Dec 11 MCP registry versions, 962 HTTPS hosts, 959 checked in 62.2s. 154 served an AI catalog. 140 were specVersion 1.0. 8 were 0.9. 6 were other.

## 7

Of those 959 hosts: 213 served /mcp/server-card, 594 passed initialize, 556 passed tools/list, 470 set readOnlyHint on every tool, 90 served an A2A card, 8 served an ERC-8004 registration. No server card had specVersion.

## 8

Three edits cover the leaderboard. Serve ai-catalog.json and the canonical server card. Keep PAYMENT-REQUIRED at or under 6,500 bytes and expose it. Set boolean readOnlyHint on every tool.

## 9

CC0 rows from the 4:36 AM Pacific census:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/ed336cc463409b29ddb38b0cc18bd24a1070ea78/packages/wire-conformance-census
