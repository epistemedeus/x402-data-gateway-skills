# Why an x402 PAYMENT-REQUIRED header breaks the 8,192 byte default

An HTTP 402 challenge can be a valid x402 document and still never reach the client. The usual break is the header block, not the JSON. Node, nginx, and aiohttp each stop reading headers at a different byte count, and the `PAYMENT-REQUIRED` field is large enough to hit those counts once `extensions.bazaar` carries a route schema.

This note is the measurement and the budget. It is a procedure you can run on a header file you already saved.

## Three lengths, not one

Save the response headers, including the status line and the blank line that ends the block. Then count three numbers.

| Name | What you count |
| --- | --- |
| Value | Bytes of the `PAYMENT-REQUIRED` field after the colon. Remove one leading space when the header has one. |
| Line | `PAYMENT-REQUIRED: ` plus the value plus CRLF. That is the value plus 20 bytes. |
| Block | Status line, every header field, and the terminating blank line. Every line ends in CRLF. |

The wire value on a v2 challenge is base64 JSON. The budget is on those base64 bytes. When the length divides by 4, four wire bytes are three decoded bytes. A 6,480 byte value holds 4,860 decoded bytes.

```js
import { readFileSync } from 'node:fs';

const text = readFileSync(process.argv[2]).toString('latin1');
const match = text.match(/^PAYMENT-REQUIRED: ?(.*)\r?$/m);
if (!match) throw new Error('PAYMENT-REQUIRED is absent');
const value = Buffer.byteLength(match[1], 'latin1');
const line = Buffer.byteLength(`PAYMENT-REQUIRED: ${match[1]}\r\n`, 'latin1');
const block = Buffer.byteLength(text.endsWith('\n') ? text : text + '\n', 'latin1');
console.log(JSON.stringify({ value, line, block }));
```

The match assumes one unfolded line, which is the shape measured on 11 Dec 2026. A folded header needs to be unfolded before the count.

## Which limit actually fires

| Limit | Bytes | What it applies to |
| --- | --- | --- |
| Safe budget | 6,500 | The value and the line. Either one over 6,500 is a warning. |
| Value that stays inside the budget | 6,480 | A 6,500 byte value is a 6,520 byte line, which is already a warning. |
| aiohttp documented field and line size | 8,190 | One header field. aiohttp was not executed for this note. The figure is the documented `max_field_size` and `max_line_size`. |
| Header block | 8,192 | The whole block. 8,191 can pass this rule. 8,192 fails it. |
| Node 22.24.0 `http.maxHeaderSize` | 16,384 | The whole header block on this Node build. An 8,192 byte cap is an operator `--max-http-header-size=8192`, not the current Node default. |
| nginx `large_client_header_buffers` | `4 8k` | A request header field, including the later `PAYMENT-SIGNATURE` retry. One field must fit in one buffer, or nginx returns 400. |
| nginx `proxy_buffer_size` | one memory page, 4k or 8k | The first part of an upstream response: status line plus response headers. `PAYMENT-REQUIRED` is a response header, so this is the buffer that has to hold it. |

A block between 8,192 and 16,384 can pass current Node and still fail nginx or aiohttp. Size the header for the smaller buffer.

A line of 8,190 bytes is the last line that is not a hard fail against the 8,190 field limit. The matching value is 8,170. A value of 8,171 is a line of 8,191 and fails. A value of 8,192 is a line of 8,212.

## What the cohorts measured

Three cohorts use the same class names. Counts inside a cohort sum to the number of responses that had a `PAYMENT-REQUIRED` value.

| Class | Meaning |
| --- | --- |
| `value_and_line_within_budget_block_under_8192` | Value and line at or under 6,500, and the block under 8,192. |
| `value_within_budget_block_at_or_over_8192` | Value and line at or under 6,500, and the block at or over 8,192. |
| `value_over_budget_line_at_or_under_8190_block_under_8192` | Value or line over 6,500, line at or under 8,190, block under 8,192. |
| `value_over_budget_line_at_or_under_8190_block_at_or_over_8192` | Value or line over 6,500, line at or under 8,190, block at or over 8,192. |
| `line_over_8190` | The field line is over 8,190. |

Index artifact `2026-12-03-v4`, the x402 rows that had a value: 131 of 139 responses. Nearest-rank percentiles of the value, in bytes: 832, 2,476, 3,364, 4,620, 6,952, 8,672, 12,972. Classes: 88, 4, 9, 10, 20. Four responses were inside the value budget and still had a block at or over 8,192. Twenty had a line over 8,190.

The same artifact's finding codes: header block over 8,190 on 34 responses, line over the limit on 20, value over the limit on 20, line near the limit on 19, and the header absent on 2.

Bazaar-ready HTTP 402 responses on 3 Dec 2026: 60 of 60 had a value. Classes: 41, 3, 5, 2, 9. Nine of those sixty had a line over 8,190.

HTTP 402 responses with a value on 10 Dec 2026, window 2026-12-10T10:11:19Z to 2026-12-10T10:11:45Z: 29 of 33. Classes: 15, 1, 1, 2, 10. The one response in `value_within_budget_block_at_or_over_8192` is the shape to remember: value 4,000, line 4,020, block 8,555. The value is inside the 6,500 budget and the block is already over 8,192. The other headers, not the challenge value, were the overflow. Across the full live set that day, the 8,192 byte block rule passed 523 responses and failed 13. Every failure was HTTP 402.

## A gateway that fits

On `agents.samedaydesk.com`, 11 Dec 2026, every HTTP 402 route below was x402 version 2 with `extensions.bazaar` present. Lengths were stable between 2026-12-11T10:46:39Z and 2026-12-11T10:55:52Z.

| Route | Value | Line | Block |
| --- | --- | --- | --- |
| `/commerce/payment-offer-preflight` | 4,720 | 4,740 | 6,270 |
| `/commerce/seller-integrity-audit` | 4,924 | 4,944 | 6,437 |
| `/commerce/contract-qualified-search` | 4,912 | 4,932 | 6,433 |
| `/chain/transaction-receipt` | 4,880 | 4,900 | 6,388 |
| `/distribution/agent-surface-budget-audit` | 4,608 | 4,628 | 6,142 |

The largest block in that table is 6,437. That is under 8,192 and under the 16,384 Node default. The largest value is 4,924, which is under 6,480.

## Keep `extensions.bazaar` and still fit

Keep the extension. Drop the bytes that the facilitator will not use.

1. `extensions.bazaar` stays an object with `info` and `schema` as objects. A discovery client that looks for the extension needs both.
2. Tags: at most 5, each at most 32 characters, printable ASCII from U+0020 through U+007E, compared case-insensitively so `Route` and `route` are one tag. The facilitator keeps the first 5 valid tags. The header is counted before that truncation, so a sixth tag still costs bytes on the wire.
3. Extra keys a gateway header accepts on the accept object are `name` and `version`. Other keys in that object are bytes you pay for and the acceptor ignores.
4. Put the route schema in the extension, then measure the encoded header. If the value is over 6,480 or the block is at or over 8,192, shorten examples and unused schema keys and measure again.
5. Repeat the count on the retry request. `PAYMENT-SIGNATURE` is a request header, so it is the field that has to fit in one nginx `large_client_header_buffers` slot.

The bazaar extension document fetched on 11 Dec 2026 is 25,617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`.
