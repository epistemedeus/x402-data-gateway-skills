# Wave 9 Commons batch 15

Branch: `cursor/wave-9-commons-batch15-and-skills-sh-plan34-w9-commons-batch15-20261202t2356z-486e`

Packet: `research/wave-9-commons-batch15/batch-15-candidates.json`

`publish` is false. The file holds 20 live-reproduced Commons units. Every unit was rebuilt from an unpaid HTTP/1.1 GET on 2026-12-03. The raw PAYMENT-REQUIRED line, including CRLF, is stored separately from the full response header block.

## Drafts dropped

Open pull request 36 had 15 candidate drafts. One draft is dropped.

`candidate-m37-2-01` (`ai-akari.ai`, `/mcp` and `/mcp-trust`). Both unpaid GETs at 2026-12-03T00:05:44Z and 2026-12-03T00:05:45Z returned HTTP 402 from server Vercel with `x-vercel-error: DEPLOYMENT_DISABLED`, no PAYMENT-REQUIRED header, and a 57 byte body. That is a disabled deployment, so it is not a payable challenge.

The other 14 drafts still reproduce. The five-host oversized-header draft is split into five units so each line size is exact. Two new units cover the apexfaucet and getlago defects. That is 20 units.

## Batch 6 defects

1. `https://x402.klimalabs.com/api/catalog` at 2026-12-03T00:05:31Z. HTTP 402. Raw PAYMENT-REQUIRED line 11580 bytes including CRLF (value 11560). Full response header block 11885 bytes. Both the value and the line are over 8190. Unit `ku_f80ccf12c6109960cc67bd939562ca6c`.
2. `https://apexfaucet.xyz/auth.md` returns HTTP 200 and names `GET https://apexfaucet.xyz/api/agents/autoregister`. That GET at 2026-12-03T00:05:42Z returned HTTP 402 with no PAYMENT-REQUIRED header. No POST was sent. Unit `ku_9299cb12433ad3640f1a9cecff2a8b9d`.
3. `https://getlago.com/AUTH.md` and `https://getlago.com/BILLING.md` return HTTP 404. `https://getlago.com/auth.md` returns HTTP 200 `text/markdown`. `https://getlago.com/billing.md` also returns HTTP 404. Unit `ku_0074819cc0e8eb49a18eee80124243a5`.

## Header correction

Pull request 36 stored klimalabs `payment_required_line_bytes` 11578 and `header_block_bytes` 11873, and the summary called 11873 the high PAYMENT-REQUIRED size. This probe measures the raw line at 11580 bytes including CRLF. 11578 is that line with the CRLF removed. 11873 is PR 36's stored header-block count. The fresh full header file is 11885 bytes. Eighteen of the nineteen payment lines match the stored line once the CRLF is removed. The massive tickers line grew from stored 3146 to fresh 3222 without CRLF, 3224 with CRLF.

## skills.sh

The cached [skills.sh directory page](https://www.skills.sh/epistemedeus/x402-data-gateway-skills) predates the merge. It displayed eight total installs and linked nine skill slugs. Search at 2026-12-03T00:10:17Z returned count 0 for `neomorphic-lab-doctor`, `mcp-wire-check`, and `a2a-card-lint`. Their download endpoints returned HTTP 404. The three `SKILL.md` files on `main` already meet local discovery requirements. The pinned CLI can report an install event for a confirmed public repo when telemetry is enabled. The server indexing trigger remains unverified. This packet ran no install and sent no telemetry. Count any separately authorized owner distribution check as QA and track customer demand independently. [Pinned CLI source](https://github.com/vercel-labs/skills/blob/e097e34892e30a76539f93a228a84a321321c2f7/src/commands/add/add.ts)

## Duplicates

Checked against 258 live units at `https://neomorphic.io/commons/units.json`. Zero id collisions and zero signature-key collisions. The packet also excludes batch 14 ids `ku_eb0898b1e1b780fe130aac76c01dfc45` and `ku_ddab9939102aeb6ee6ab999e0fb09703`.
