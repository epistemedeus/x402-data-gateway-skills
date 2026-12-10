# IRS Form 5472

Evidence class LIVE unless a row says otherwise. Hashes are SHA-256 of the fetched body.

## Current form and instructions

| Item | URL | HTTP | Bytes | SHA-256 |
| --- | --- | --- | --- | --- |
| About Form 5472 | https://www.irs.gov/forms-pubs/about-form-5472 | 200 | 102034 | `fbb5713b35effc1b6ede23a5c9f6ec959e2c081f131f7ea7170a91477189f20d` |
| Instructions HTML | https://www.irs.gov/instructions/i5472 | 200 | 172680 | `83b327b9a27787d02a48b0bf1ca6a000179e4cd6c8aa9a5dfe9eead3df80eb62` |
| Form PDF | https://www.irs.gov/pub/irs-pdf/f5472.pdf | 200 | 150777 | `7ac5b2c3ea1c1184cde04f52b6f2faa88d30124d8617beda350da1be5e0c2c1d` |
| Instructions PDF | https://www.irs.gov/pub/irs-pdf/i5472.pdf | 200 | 191268 | `a2493d8dd967b9ec085984d1e6123dc408522d1f03fe19c9acfe546e755b7ac3` |
| Draft instructions PDF | https://www.irs.gov/pub/irs-dft/i5472--dft.pdf | 200 | 297662 | `04e329528f1b20876c2f961c6532b8727b2b7279ac02c946b30593087e77571f` |

`pdfinfo` on the form PDF reports Title `Form 5472 (Rev. December 2023)`, 3 pages, CreationDate `Wed Jan  3 12:43:39 2024 UTC`, ModDate `Wed Jan  3 12:46:50 2024 UTC`. The printed page says `(Rev. December 2023)` and `OMB No. 1545-0123`. The footer says `Form 5472 (Rev. 12-2023)`. Line 3 is the checkbox for a foreign-owned domestic disregarded entity treated as a corporation for purposes of section 6038A.

The instructions PDF opens with `Instructions for Form 5472` and `(Rev. December 2024)`, then `(Use with December 2023 revision of Form 5472)`.

The draft PDF cover says `Caution: DRAFT` and `NOT FOR FILING`, then `This is an early release draft`. It is not the filing instructions. No draft rule is used below as a current requirement.

## Who files, and the pro forma return

From the December 2024 instructions PDF, the foreign-owned disregarded-entity passage says a foreign-owned U.S. DE has no income tax return filing requirement and, under section 6038A, is required to file a pro forma Form 1120 with Form 5472 attached by the due date, including extensions, of that Form 1120. The same passage says the Form 5472 of a DE must be attached to a pro forma Form 1120, and that Form 7004 is the extension request. The exception from filing Form 5472 for a reporting corporation that is a foreign-owned U.S. DE still requires that it had no reportable transactions of the type listed in Part V.

## Penalty amount on the instructions

The instructions PDF says: `A penalty of $25,000 will be assessed on any reporting corporation that fails to file Form 5472 when due and in the manner prescribed.` It also says the penalty applies for failure to maintain records required by Regulations section 1.6038A-3, and that filing a substantially incomplete Form 5472 constitutes a failure to file Form 5472. A later sentence says that if the failure continues for more than 90 days after notification by the IRS, an additional penalty of $25,000 will apply. The PDF text is set in two columns, so the continuing-penalty sentence should be read beside the regulation quote below rather than as a reconstructed paragraph.

## 26 CFR 1.6038A-4

The long eCFR reader URL redirected to `https://unblock.federalregister.gov/` (HTTP 200, 10596 bytes, SHA-256 `b0b08bb496da73d4af433a313f5626b1fea639b39df8882b45188adf62710204`). That body is an access page, not the regulation. Evidence for the regulation text from that URL: insufficient-evidence.

Two later fetches did return the section:

| Item | URL | HTTP | Bytes | SHA-256 |
| --- | --- | --- | --- | --- |
| GovInfo, 2025 CFR edition | https://www.govinfo.gov/content/pkg/CFR-2025-title26-vol15/xhtml/CFR-2025-title26-vol15-sec1-6038A-4.html | 200 | 47017 | `43b042b74684c9fae4c88bc669e46b6c7dacab1824da1124d7465576d5c68108` |
| eCFR current section, browser User-Agent that also names contact@neomorphic.io | https://www.ecfr.gov/current/title-26/section-1.6038A-4 | 200 | 532037 | `f8f12b86234ef722907422763a875709739a3bd4a5c11f68c7ee0484ef7da2ca` |

GovInfo text: `a penalty of $25,000 shall be assessed for each taxable year with respect to which such failure occurs. The filing of a substantially incomplete Form 5472 constitutes a failure to file Form 5472.`

GovInfo small-corporation text: `The District Director shall apply the reasonable cause exception liberally in the case of a small corporation that had no knowledge of the requirements imposed by section 6038A; has limited presence in and contact with the United States; and promptly and fully complies with all requests by the District Director to file Form 5472, and to furnish books, records, or other materials relevant to the reportable transaction. A small corporation is a corporation whose gross receipts for a taxable year are $20,000,000 or less.` The fetched eCFR body also contains `25,000`, `small corporation`, and `Monetary penalty`. CCA 202617012 discusses the same rule and is not precedent. See `CCA-202617012.md`.
