# Upstream fix packets

Five minimal diffs. Each one applies with `git apply --check` on the pin named in its README. None adds a dependency. `pr_submitted: false` on every packet. Nothing here has been opened upstream.

GitHub API read on 2026-12-11:

| Packet | Repo | Stars | Pin | Issue | Open pull request already |
| --- | --- | ---: | --- | --- | --- |
| [01 Ajv anonymous schema cache](01-typescript-sdk-ajv-anonymous-schema-cache/README.md) | modelcontextprotocol/typescript-sdk | 13902 | `afbf9de8303246c7af7a60fa5baa5c85fe6e20db` | 2605 | 3306, 3260, 2950, 2626 |
| [02 Expired OAuth token](02-typescript-sdk-oauth-expired-token/README.md) | modelcontextprotocol/typescript-sdk | 13902 | same | 1954 | 1955, 1981 |
| [03 SSE resumption token](03-typescript-sdk-sse-resumption-token/README.md) | modelcontextprotocol/typescript-sdk | 13902 | same | 2499 | 3245, 2509 |
| [04 GET SSE 404 and 406](04-typescript-sdk-sse-get-404-406/README.md) | modelcontextprotocol/typescript-sdk | 13902 | same | 1635 | none found for "404 406 SSE" |
| [05 Concordium NOT_FOUND retry](05-x402-concordium-finalization-retry/README.md) | x402-foundation/x402 | 6869 | `6db240ae6b70fd8b5bc9eb02b9224c53a9d664da` | 4492 | 4496 |

Packets 03 and 04 both edit `streamableHttp.ts` and apply in either order.

## Held

These stayed off the list after the same 2026-12-11 read.

- `a2aproject/a2a-python` (2280 stars, `main` `30c76b0d25a1f49bdc548466ebcc42ab9f740c11`, 2026-12-08) and `a2aproject/a2a-js` (664 stars, `main` `c120cae59f13f6a279490f9d8aaa6d766bbacd62`, 2026-12-08) still drop empty required fields while canonicalizing an agent card. https://github.com/a2aproject/A2A/issues/2122 is open (updated 2026-12-10) and asks for a spec decision on section 8.4.1 rule 1 before signed bytes change. https://github.com/a2aproject/A2A/issues/2602 (opened 2026-12-11) tracks that decision. Changing the signed bytes before that decision is not a minimal agreed fix.
- `x402-foundation/x402` issue 4367 (open, updated 2026-12-11T04:09:27Z) is a measurement note about duplicate settlement. The fetch client on `6db240ae6b70fd8b5bc9eb02b9224c53a9d664da` does not set `payment-identifier`. Stamping an extension the server did not declare would be a protocol change, so it is not in packet 05.
