# Win-only comparisons

A row is a win only when both prices are on fetched pages, the scopes can be lined up from those pages, and the EIN.LLC cash amount is lower. Auditor arithmetic is labeled. A price that appears only on an ein.llc guide is not the competitor's price.

Fetched 2026-12-10. Hashes are SHA-256 of the response bodies.

## EIN.LLC price used for the comparison

These three public documents agree on 299 USD plus the state fee, one time, through 2026-12-31.

| Page | HTTP | Bytes | SHA-256 | What it says |
| --- | --- | --- | --- | --- |
| https://ein.llc/pricing | 200 | 95193 | `2bf6104496ee7f09eda2eceb5fe30114698bcb0c5dc2d0690fc31cd0608c9ab9` | Full service was 479 USD, now 299 USD, founder pricing until December 31. The worked example is 299 USD plus a 100 USD state filing fee, total 399 USD. The included list names registered agent for the first year and EIN acquisition. |
| https://ein.llc/llms.txt | 200 | 20590 | `4ec3975359147e5fa5302e1f90e83659a396d0ae2f4fe037ba3b5184a2d89fbd` | `299 USD plus the state fee, one time through 2026-12-31; Wyoming total 399 USD.` |
| https://ein.llc/api/v1/service-catalog | 200 | 53523 | `4c4be638a67bcdd875954beb830f1ddcdc7383fae668f9c34d10b22b3f5f0049` | `paidIntake.products.formation.baseCents` is 29900. `serviceId` is `llc-ein-399`. That id is not the price. EIN-only `baseCents` is 14900. |

https://ein.llc/guides/compare-llc-formation-services returned HTTP 200 and final URL https://ein.llc/pricing, with the same SHA-256 as the pricing page. The separate comparison article was not the body received. Prices known only from a search snippet of that URL are insufficient-evidence for the current page.

The Wyoming 100 USD example matches the Wyoming articles form. That PDF is HTTP 200, 520002 bytes, SHA-256 `e9472093308057fdff97b6b560c1b740e8db898cbb2e137cb19087203a63be40`, and the extracted text includes `Filing fee of $100.00`. This comparison uses 299 USD plus the Delaware figure below, not the Wyoming example, because the competitor sentence is a Delaware price.

## Verified win

### Stripe Atlas, Delaware formation, versus EIN.LLC 299 USD plus the Delaware filing figure

Stripe page https://stripe.com/atlas

- HTTP 200, final URL https://stripe.com/atlas
- 788701 bytes
- SHA-256 `14d08b8f07a099c883e5484ed1241572625640b6a2767bd2b9bf9cece5b8b5a5`
- Quote: `Pay $500 to incorporate your company, including state fees and your first year of registered agent service.`
- Quote: `Atlas costs $500, including Delaware filing fees and your first year of registered agent service.`
- The same page lists `Company tax ID filing with the IRS` and `First year of registered agent service ($100 after the first year)`.
- It also says Delaware LLCs pay an annual tax, separate from the 500 USD.

EIN.LLC, from the pricing page above: 299 USD plus the state fee, with first-year registered agent and EIN acquisition included.

Delaware filing figures, both LIVE, and they disagree. See `STATE-FEES.md`.

- Formation PDF and August 2026 fee schedule: 110 USD.
- Fetched code text for the certificate of formation: 70 USD.

Auditor arithmetic, not a total printed by either company:

- 299 + 110 = 409 USD, which is 91 USD below 500.
- 299 + 70 = 369 USD, which is 131 USD below 500.

Both fetched Delaware figures produce a lower formation outlay than Atlas's stated 500 USD, because that 500 USD already includes Delaware state fees and the first year of registered agent service, while EIN.LLC states 299 USD plus the state fee with the first-year registered agent included. The annual Delaware tax is outside both formation prices. Evidence class LIVE for each input page. The gap is auditor arithmetic.

## Fetched pages that are not wins

| Page | HTTP | Bytes | SHA-256 | Why it is not a win |
| --- | --- | --- | --- | --- |
| https://www.firstbase.io/pricing | 200 | 96088 | `34b4d4beaedba47c5b19c823b5c1d29d631ea110a7704b3bb9470994cf85708b` | Visible text includes `Formation is on us. Pay only your state fee.` and `$99 $399 USD`. A line reads `Registered Agent` and then `$299`. A separate line reads `$299 Annually`. A U.S. address line reads `$35 monthly or $315 annually`. The page does not print one bundle total above 299 USD. The free-formation offer is lower, not higher. |
| https://www.doola.com/pricing/ | 200 | 450426 | `4790fe8f2ee90257fff5037ab497fca742a760f4cd184bc88146aaf382a50e6d` | Starter is `$297 /yr + State Fees`. That year-1 service sticker is not higher than 299 USD. |
| https://www.northwestregisteredagent.com/llc | 200 | 208430 | `2c2c7cd483a629529a4717ec696da3f4e6bed14b0913524f424c053daec57690` | Visible text includes `The Northwest LLC $39 + State Fees`. That sticker is lower. |
| https://bizee.com/pricing | 200 | 283253 | `2c3132e8b4cab6b649b181462e6cbafca61eef6a0747562658aed34f45780c37` | Basic is `$0 + state fees and charges`, Standard is `$199 + state fees and charges`, Premium is `$299 + state fees and charges`. None of those stickers is higher than 299 USD. |

## Guide claims that were not confirmed on the competitor page

https://ein.llc/guides/us-llc-ein-cost is HTTP 200, 91534 bytes, SHA-256 `108ba419445fbd59b4f6f87e49390e4b645db0fda06e176ddc73833fbfd8a73e`. It links the four competitor URLs above and https://stripe.com/atlas. Evidence class LIVE for what that guide itself says.

The guide's competitor figures are source_claim when used as the other company's price. In particular, the guide's doola figure of 238 USD a year does not appear as the Starter price on the hashed doola page, which says 297 USD a year. The guide's Firstbase total of 714 USD is not a total printed on the hashed Firstbase page. Those guide sentences are not wins.

The same guide prints `409 USD: our service and the Delaware filing` next to Stripe Atlas at 500 USD. That 409 USD is the guide's own arithmetic. It matches 299 plus the 110 USD Delaware SOS figure. It does not use the 70 USD statute figure. The win above does not depend on the guide's 409 USD.
