# Thread 4. The 8,192 byte payment header

posted: false

## 1

78 decoded x402 responses put more than 8,192 bytes in PAYMENT-REQUIRED or in the header block. Another 28 sat between 6,501 and 8,192. 10 of those 28 were warnings. The other 18 failed a second check too.

## 2

nginx returns 502 when the upstream header block does not fit proxy_buffer_size. That buffer is often 8k. The census fails the probe at 8,192 bytes so you see the budget break before the proxy hides it.

## 3

A ready 402 is one base64 JSON value at or under 6,500 bytes, with extensions.bazaar, Access-Control-Allow-Origin, and Access-Control-Expose-Headers listing payment-required. The token compare is case-insensitive.

## 4

Of 648 HTTP 402s this morning, 198 were ready (30.6%). 395 missed the CORS expose (61.0%). 647 headers decoded: 541 were at or under 6,500 bytes (83.6%).

## 5

Compact shape that stays under the line: x402Version 2, one exact accept, extensions.bazaar.discoverable true. Put your own network in. One header, one copy of the challenge.

## 6

agent-rail-kit throws RailBudgetError instead of emitting a value over 6,500 bytes or a header block of 8,192 bytes or more. The stock challenge is checked when the module loads.

## 7

Kit and the budget test (100 price and route combinations):

https://github.com/epistemedeus/x402-data-gateway-skills/tree/b2d490368bfc2eda4dbb7f785f776f20c668924f/packages/agent-rail-kit
