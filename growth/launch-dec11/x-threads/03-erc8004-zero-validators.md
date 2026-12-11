# Thread 3. 2,590,732 agents, 0 validators, mean wire score 25

posted: false

## 1

ERC-8004 stats at 6:28 AM Pacific today: 2,590,732 agents, 5,593,165 feedbacks, 0 validators, 0 validations, 60 chains. Protocol labels on that body: mcp 56,600, a2a 1,708,141, unknown 825,990.

## 2

We wire-tested 104 of them. Score sum 2,634. Rounded mean 25/100. Minimum 0. Maximum 64. Harvested 246, attempted 110, 6 timeouts, 136 skipped by a per-host cap. Wall clock 180.6 seconds.

## 3

Full section passes out of 104: registration file 64, A2A card 43, x402 8, MCP 2, SEP-2127 catalog 1, MPP 0. Partial credit is why the mean is 25 while MPP full-pass is 0.

## 4

99 of 104 had no AI catalog. 93 had no canonical server card. 88 had no payment-required header. 104 of 104 had no MPP Payment challenge. The index can be huge and the wire can still be empty.

## 5

Separate read, 7:04 AM Pacific: of 959 Dec 11 MCP hosts, 8 served an ERC-8004 agent-registration.json. On-chain agent count and live registration files are different measurements.

## 6

The checker is read-only. validationResponse calldata is unsigned, broadcast is false, and it holds no key. Keccak-256 uses domain byte 0x01, so it does not match NIST SHA3-256.

## 7

Sealed benchmark:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/84fd91862013c3256a35fd652b9fb271f4831b08/packages/erc8004-wire-validator
