# Blocked-founder multilingual matrix

Role: Blocked-Founder-Multilingual-Matrix. Public pages only. No Pilot key, credential, or customer record was read or written.

This file records what official pages say about 25 countries. A row that names a country is a LIVE finding. A country-specific yes or no that the page does not state is insufficient-evidence. A missing sentence is not turned into a yes or a no.

Quotes had typographic dashes, curly apostrophes, and curly quotation marks normalized to ASCII. SHA-256 values are of the original response bodies.

Synthetic QA probes are not outside demand or revenue.

## Evidence classes

- LIVE: the sentence or table row was read from a response body fetched on this VM on 2026-12-10, and the SHA-256 in matrix.json is of that body.
- FILE_ON_MAIN: `git grep` of origin/main at `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`.
- DEMAND: the 11 ISO codes named in the task: MA, EG, DZ, IN, ID, NG, PK, BD, BR, TR, MX.
- insufficient-evidence: the fetched page does not settle the country question, or the fetch returned 403 or 404.
- PR-FILE, ADMIT-ONLY, and source_claim were not used. The ein.llc availability file was fetched, and only its country keys and dates were used. Its platform status strings were not copied.

## How these 25 countries were chosen

origin/main has no provider-country target list. `git grep` for clemta, doola, bizee, firstbase, and stripe.com/global returned no hits. The only `top 25` hits are Fix-Your-Score handback cards under experiments/fix-your-score-v2. That is FILE_ON_MAIN, and those cards are a different topic.

The task names 11 ISO codes (DEMAND). https://ein.llc/api/availability.json returned HTTP 200 (LIVE). Its country keys, in file order, are PK, NG, IN, BD, TR, EG, VN, ID, BR, NP, SA, AE, MA. generated is 2026-07-01. copyUpdated is 2026-11-23. Four of those keys are outside the 11: VN, NP, SA, AE.

The union of those sources is 15 countries. The other 10 are the largest 2025 populations in World Bank indicator SP.POP.TOTL after dropping aggregates (`region.id` NA) and dropping the 15. The population response is HTTP 200, lastupdated 2026-11-11, observation date 2025, 265 rows before the filter and 217 after it. The 10 fill codes, in population order, are CN, US, RU, ET, JP, PH, CD, IR, DE, TH. This fill is a disclosed scope rule for a 25-row file. It is not a list any provider published as its top 25 targets.

Population rank among those 217, LIVE from the same response: Morocco 41, Algeria 33. A population top 25 would not have included either code. They are here because the task names them. Morocco is also a key in the ein.llc file.

## Fetch

User-Agent: `Blocked-Founder-Multilingual-Matrix/1.0 (+https://github.com/epistemedeus/x402-data-gateway-skills; contact@neomorphic.io)`.

HTTP status is the last status line in the saved response headers. Byte counts and SHA-256 are of the saved bodies after curl `--compressed` decoded them. Response dates below are the last HTTP `date` header on that response.

| id | status | bytes | sha256 | response date |
| --- | ---: | ---: | --- | --- |
| stripe-global | 200 | 512499 | `a8ce439420665b8be52dcba330586c2e578c3ee4ea6cd3dc77f3752d730cf16b` | 2026-12-10T10:41:25Z |
| stripe-india | 200 | 20160 | `6cf38abd64900b0f83d264e938c02ff418ff2118aa0ca44feffd4fa94c8d4e4a` | 2026-12-10T10:42:44Z |
| stripe-indonesia | 200 | 25499 | `7a664bacbc4ab4e086d2b498bf13535346ce95b6465cc57f55829e09e718ee55` | 2026-12-10T10:42:45Z |
| stripe-another | 200 | 21013 | `470668a485e3de6ec488663a82564fc8cb5618e2bfd02d6c87f783e423373c69` | 2026-12-10T10:42:44Z |
| stripe-mx | 200 | 21889 | `26d4e5316e60a99cd60e6cc8c9795ef771c27fe9dbfc5a3c5d4cecd92ab07a9d` | 2026-12-10T10:45:28Z |
| stripe-br | 200 | 22144 | `7ca249e268c1e06c5695f24bd113897e01fda8cffc39518ca82d23ee1d085adf` | 2026-12-10T10:45:28Z |
| stripe-th | 200 | 22957 | `d7f57bd76377e7d5c939f35ef0af8cdbb06fce2ff6e7e990b41538ab6ddde9c9` | 2026-12-10T10:45:28Z |
| stripe-atlas-countries | 404 | 15358 | `0eceb00a043ca3f5749628eb70d6a6d8a310af7d7d5fa40e236bde77e45444d5` | 2026-12-10T10:42:44Z |
| stripe-atlas | 200 | 788701 | `33ab78a04626580a4cd3e22bb230113641197b533cb0c610bb4eea927c273806` | 2026-12-10T10:42:44Z |
| stripe-docs-atlas | 200 | 462562 | `493dfccb2e18f17a24af8201954f0e2368c610c5e1293428e696e6ad111f2fee` | 2026-12-10T10:42:44Z |
| stripe-docs-atlas-md | 200 | 4419 | `6f770ec25e6ba9eff5a3db0013b960250d60d018056f3e592fd336c71c4e5626` | 2026-12-10T10:42:44Z |
| atlas-india | 200 | 10961 | `59bb2b28f3e8b7b3dfc13101ac7cd32e3543b722c0cf905fc390d6b24c0a3fc9` | 2026-12-10T10:45:28Z |
| stripe-restricted | 200 | 218698 | `fe01d9e50a630012b6876976137d6c780810b214c7cf4ef6ad1bd8cef5e73b2b` | 2026-12-10T10:42:44Z |
| stripe-atlas-legal | 200 | 914226 | `fd01265ab41ff2e02c05109ec277b935ec1a1cf96d142b078f19552e782b461b` | 2026-12-10T10:42:44Z |
| stripe-ng-probe | 404 | 15052 | `6480b984d76e3be6eac5d964ebe291cc7feba3a644bbba88d394b7f843019858` | 2026-12-10T10:45:28Z |
| stripe-ng-home | 404 | 384113 | `d1a4a4968dc1a2095b9ca72e514ef497950a0093f8b2ca19cc539284a8a701ec` | 2026-12-10T10:45:28Z |
| paypal-seller-onboarding | 200 | 498957 | `375a031f60b74edea01b5afa4be191e6a81b8eca0b0c29f4dd86592a29a92391` | 2026-12-10T10:42:44Z |
| paypal-country-codes | 200 | 214635 | `7bbec62c0b865d70e7948f9c41bb8ce1b9316df6e50c780069d5c03ab9116dfa` | 2026-12-10T10:42:44Z |
| paypal-ww-linked | 403 | 3570 | `925028ada59807e8904d6560bf4414820189fd212d78471b6ccf9fe7ca09c001` | 2026-12-10T10:52:55Z |
| paypal-ww-us | 403 | 4981 | `a98048d51d243b7b0dcdaafc1f31860f621e3e314dbe0de07078491d9330a902` | 2026-12-10T10:52:55Z |
| gplay | 200 | 1711032 | `ed79bf89e33483f6c11029ae1b6a7709fea742f63bebd11c5534b2fd7df6f921` | 2026-12-10T10:41:25Z |
| gplay-table-old | 200 | 1711215 | `995e8b1c7892c3dfa6c4a970a70c58aa3c5cb728d48358a9fcc4c2efe113ab3b` | 2026-12-10T10:42:44Z |
| gplay-buyers | 200 | 1664671 | `ec9b2dff169f3f25ab60b6fc560121339e40b5e627374cbeaf18b1cb45ed83ad` | 2026-12-10T10:42:44Z |
| firstbase-terms | 200 | 191863 | `816dd10881674c2a32f85dea941cbcd7ee68edd470496c9a0a50a17c17c83acc` | 2026-12-10T10:42:44Z |
| firstbase-restricted | 403 | 5902 | `1ba3c6dc6aa809d4e56313705bd1e78eb9c22b4e30013e41a3eb3a55c5d85a44` | 2026-12-10T10:42:44Z |
| firstbase-nonresident | 403 | 5991 | `24fd2f255a62f511882094b9f83c425ab0de0b963f8ef20de1a643acf997337a` | 2026-12-10T10:42:44Z |
| clemta-home | 200 | 199915 | `cd0ea2f7ab08e0432f2d2d4a695d7880a142779639fb8beea9379aa2107c2ed0` | 2026-12-10T10:42:44Z |
| clemta-impact | 200 | 125240 | `0079a68b0a4c30d0690f121b27c209d073bc16d2159ee274f497bf6f3fd28907` | 2026-12-10T10:42:44Z |
| doola-terms | 200 | 257825 | `a15d4cce6ade75128d50ddc42ee2adbb71a5c1dd7358e6dc4a67f4d0d0431dba` | 2026-12-10T10:42:44Z |
| doola-citizen | 200 | 117074 | `ce789672df2677eeefa4b3c8a9835a498f053b92c0a85128c76ac664ab2ae223` | 2026-12-10T10:42:44Z |
| doola-guide-p1 | 200 | 384539 | `db1377d25d5a4287dcde5ca7428cc4b090c993c9bee1822e0e497bfbefe03836` | 2026-12-10T10:53:19Z |
| bizee-nonresident | 200 | 166406 | `d893a4688e1ef01ccb039f5c50075648fdd0777bf3be32c85b71b099af5c1c00` | 2026-12-10T10:42:44Z |
| wb-pop | 200 | 50763 | `0ec9b9de4d08d163abd37dd353565a8c5a87c1abb47270b8889841e073018ab6` | 2026-12-10T10:41:25Z |
| wb-cty | 200 | 113954 | `c9acf3932785191a649cbc04c3056af4cf64a236e5c3b49d49be25ddb0440bce` | 2026-12-10T10:41:25Z |
| ein-availability | 200 | 52395 | `caedffa65663ef213b1c273d73a85f3413f043994292097f86a13aababf68b06` | 2026-12-10T10:39:35Z |

Requested URLs and final URLs are in matrix.json under `fetches`. Per-country page hashes are on each country cell.

## URLs that were not HTTP 200

- https://support.stripe.com/questions/which-countries-does-stripe-atlas-support returned 404. The HTTP 200 replacements used for Atlas are https://stripe.com/atlas, https://docs.stripe.com/atlas, and https://docs.stripe.com/atlas.md. None of those three pages names the 25 countries one by one. India has a separate HTTP 200 guide at https://docs.stripe.com/atlas/indian-founder-guide.md.
- https://support.stripe.com/questions/stripe-extended-network returned 404. https://stripe.com/en-ng returned 404. Nigeria remains on https://stripe.com/global with the label Extended network. What that label means is insufficient-evidence.
- https://support.google.com/googleplay/android-developer/table/3539140?hl=en returned 301, then 200 at https://support.google.com/googleplay/android-developer/answer/9306917?hl=en. That is a redirect, not a 404. The merchant table in this matrix is the English answer page.
- https://support.google.com/googleplay/android-developer/table/3541286?hl=en returned 301 to answer 10532353. That destination is the buyer-location page. It was not used for merchant marks.
- https://www.paypal.com/webapps/mpp/country-worldwide is the offerings link on the HTTP 200 country-codes page. It returned 403. https://www.paypal.com/us/webapps/mpp/country-worldwide also returned 403. Both bodies are DataDome challenges. The HTTP 200 seller table used here is https://developer.paypal.com/platforms/seller-onboarding/.
- The two Firstbase Help Center articles in matrix.json returned 403. The HTTP 200 page used for Firstbase country lists is https://www.firstbase.io/terms. Country-specific marketing URLs from the Firstbase sitemap were fetched separately and are on each cell.
- Guessed doola slugs for Nigeria, Pakistan, Turkey, Turkiye, Vietnam, Viet Nam, Russia, Ethiopia, and Iran returned 404. The HTTP 200 country-guide index does not use those names in its 160 headings.

## Stripe

https://stripe.com/global says: "Stripe is currently supported in the following countries/regions, with more to come." The parsed list has 51 entries. Labeled entries: Côte d'Ivoire (Extended network); Ghana (Extended network); India (Preview); Indonesia (Preview); Kenya (Extended network); Nigeria (Extended network); South Africa (Extended network). Every other entry has no Preview or Extended network badge.

Named in this 25 with no Preview or Extended network badge: Brazil, Mexico, United Arab Emirates, United States, Japan, Germany, Thailand. Mexico, Brazil, and Thailand also have HTTP 200 support articles that ask for a business address in that country. Article modified times: Mexico 2026-12-03T13:42:57Z, Brazil 2026-12-10T10:23:09Z, Thailand 2026-11-28T12:17:35Z.

List-item links, LIVE from the same page: India /contact/sales, Indonesia /contact/sales, Nigeria https://paystack.com/stripe/nigeria. The link is not a definition of the Preview or Extended network badge.

India is Preview, and the invite-only article (modified 2026-12-08T19:11:10Z) says: "Stripe services are invite-only in India. Businesses from India are not able to sign up for a new Stripe account through our website, and instead need to [request an invite](https://stripe.com/contact/sales)."

Indonesia is Preview, and the account article (modified 2026-12-09T03:47:24Z) says: "Stripe is available in Indonesia as an invite-only program." It also says: "We don't support non-IDR bank account." and "We don't support cross-border or international transactions from Stripe account based in Indonesia."

Absent from the 51-entry list: MA, EG, DZ, PK, BD, TR, VN, NP, SA, CN, RU, ET, PH, CD, IR. The same page, in the block after the list, says: "Is your business outside of a supported country/region? Use Stripe Treasury with stablecoins to manage your money globally- accessible from the USA and 100+ additional countries/regions . Payments not supported yet." The fetched sentence uses U+2014 before "accessible". This quote uses an ASCII hyphen. The block says payments are not supported yet. It is not a second supported-country list.

The another-country article (modified 2026-12-06T22:25:04Z) says: "To open a Stripe account in a country different from your primary business country, you need a legal entity, tax ID, physical location, phone number, government-issued ID, working website, and physical bank account in that country. Stripe must also support processing payments there." It tells the reader to confirm support on https://stripe.com/global. It does not place an unlisted country onto that list.

https://stripe.com/legal/restricted-businesses says, for Stripe services: "Persons located in, resident in, or a citizen of, or products or services originating from jurisdictions that Stripe has determined for various reasons, including legal, contractual, and commercial reasons, to be prohibited, including, Cuba, Iran, North Korea, and Syria, and the Crimea, Donetsk, and Luhansk regions." Iran is the only code in this 25 named in that sentence. The Atlas marketing page does not contain the word Cuba and does not name Iran.

## PayPal

The seller-onboarding page says: "only onboard sellers that are not in the send-only countries. Sellers in send-only countries cannot receive payments. This limitation is only for payment integrations."

Eight flags follow each country, in this order: business before PayPal Checkout, business after, casual before, casual after, business before Expanded Checkout, casual before, business after, casual after. The parser found 197 country rows. Flags are Yes or No as printed. A Yes on a send-only row is still a send-only row. The page says those sellers cannot receive payments.

Send only in this 25: Nigeria, Nepal, Ethiopia. Named and not marked send only: Algeria, Egypt, Morocco, India, Indonesia, Brazil, Mexico, Vietnam, Saudi Arabia, United Arab Emirates, China, United States, Russia, Japan, Philippines, Germany, Thailand. Not named: Pakistan, Bangladesh, Turkey, Iran, and Congo, Dem. Rep. The table does name Congo-Brazzaville as send only. That row was not applied to CD. Country-home URLs for MA, EG, DZ, PK, BD, TR, NG, IN, ID, BR, and MX returned 403.

https://developer.paypal.com/reference/country-codes/ is an API country-code page, last updated July 1, 2026 on that page. It was not used as the receive table.

## Google Play merchant

Canonical English page: https://support.google.com/googleplay/android-developer/answer/9306917?hl=en. Title: Supported locations for developer and merchant registration. The legend says a check means the location supports merchant registration, a cross means it does not, and a star means the location does not support merchants. Footnote [1]: "Developers in these countries will be paid in USD or EUR, depending on their location."

214 location rows. Merchant cross, with a star in the currency cell: Morocco, Nepal, Ethiopia. Merchant check: Algeria USD, Egypt EGP[1], India INR, Indonesia IDR[1], Nigeria USD, Pakistan PKR[1], Bangladesh USD, Brazil BRL, Türkiye TRY, Mexico MXN, Vietnam VND[1], Saudi Arabia SAR[1], United Arab Emirates AED[1], China USD, United States USD, Russia USD, Japan JPY, Philippines PHP[1], Congo (DRC) USD, Germany EUR, Thailand THB[1]. The English table spells that location Türkiye. The World Bank name for TR in this population response is Turkiye, with an ASCII y. Developer registration is a check on every one of those rows. Iran has no row. A cross was not invented for Iran.

Congo (Republic) is a different row, merchant cross. It was not applied to CD.

## Stripe Atlas

https://stripe.com/atlas says: "Apply online from almost anywhere in the world." and "Atlas costs $500, including Delaware filing fees and your first year of registered agent service." and "After the first year, registered agent service costs $100 per year." https://docs.stripe.com/atlas.md says: "Start a US company from anywhere in the world." No country in this 25 is named on those pages. A per-country Atlas yes or no is insufficient-evidence from those pages.

The India guide says: "You can use Stripe Atlas to create a US company while complying with the Reserve Bank of India's Overseas Direct Investment" and then a link whose visible text is ODI, then "regulations." It also says "This guide only applies to:" The first applicability bullet is residents of India for FEMA purposes. The page then gives incorporation steps. Those steps are in the hashed body and are not copied here.

https://stripe.com/legal/atlas redirected to https://stripe.com/legal/ssa-service-terms#stripe-atlas-services (HTTP 200). This matrix does not treat that redirect target as a country list.

## Firstbase

The terms page has three lists, and they do not match. All three are quoted from the same HTTP 200 body.

1. All-caps citizen list, beginning "WE UNABLE TO PROVIDE SERVICES TO FROM CITIZENS OF" and ending before "DUE TO GOVERNMENT RESTRICTIONS FOR BUSINESS FORMATION." It includes DEMOCRATIC REPUBLIC OF THE CONGO, IRAN, and RUSSIA.
2. A title-case citizen list with the same countries, including Democratic Republic of the Congo, Iran, and Russia.
3. "We do not process incorporations for customers from the following list:" Belarus, Cuba, Iran, North Korea, Russia, Syria, and countries and regions subject to U.S. or international sanctions or embargoes. Democratic Republic of the Congo is not in this short list.

Banking partners, described on the page as a residence requirement: Belarus, Burundi, Central African Republic, Cuba, the Democratic Republic of Congo, Iran, Iraq, Lebanon, Libya, Nicaragua, North Korea, Somalia, South Sudan, Sudan, Syria, Ukraine, Yemen, Zimbabwe. Russia is not in that banking sentence. Iran and Democratic Republic of Congo are.

Of this 25, Russia and Iran are on the short incorporation list and the long citizen lists. Congo, Dem. Rep. is on the long citizen lists and the banking list, and is absent from the short incorporation list. The other 22 codes are not named on these lists. The terms page does not add a positive country-by-country acceptance sentence for those 22.

Sitemap country pages returned HTTP 200 for 22 codes, from 101076 to 101166 bytes, and each contains: "No, you can incorporate a US business from almost anywhere." Russia, Iran, https://www.firstbase.io/country-specific/democratic-republic-of-the-congo, and https://www.firstbase.io/country-specific/dr-congo returned 404. Hashes are on the country cells. The 200 country pages repeat the general sentence and point at the restricted list. They were not read as a per-country acceptance beyond that sentence.

## Clemta

Homepage, HTTP 200: "Trusted Worldwide: Serving Across 170+ Countries" The page does not name these 25 countries. Impact page, HTTP 200: "Can I apply from any country? Yes, with one exception: we cannot form a company for anyone subject to US sanctions or resident in a sanctioned country." The exception does not name a country. Country-specific yes or no is insufficient-evidence. The impact page is the page that carries the sanctions sentence; the homepage quote above does not.

Language sitemaps returned HTTP 200: en-US, tr-TR, ar-SA, pt-BR, and es. Loc counts are in matrix.json. Blog and event URLs in those sitemaps were not fetched and are not findings.

## doola

Help Center, HTTP 200: "No, you don't! We work with entrepreneurs from around the world to get their businesses incorporated." No country in this 25 is named there.

Country-guide pages 1 through 16 all returned HTTP 200. Each page's "Form an US entity from ... Learn more" headings are the same 160 names, in the same order. Nigeria, Pakistan, Turkey, Vietnam, Russia, Ethiopia, and Iran are not among them. Algeria, Egypt, Morocco, India, Indonesia, Bangladesh, Brazil, Mexico, Nepal, Saudi Arabia, United Arab Emirates, China, Japan, Philippines, DR Congo, Germany, Thailand, and United States of America are. Page hashes are in matrix.json. A heading is the index's own phrase. It is not the bank-residence list.

One check on that distinction: the same 160 headings include Syria, and the terms bank list also includes Syria. The bank sentence is a residence rule for bank-account help. The heading is a separate line on the guide index.

Terms sentence, HTTP 200, ASCII-normalized: "We cannot help with opening bank accounts for founders living in the following countries (this is a residence requirement, so if you don't live in these countries there shouldn't be an issue): Belarus, Burundi, Central African Republic, Cuba, the Democratic Republic of the Congo, Iran, Iraq, Lebanon, Libya, Nicaragua, North Korea, Somalia, South Sudan, Sudan, Syria, Ukraine, Venezuela, Yemen, and Zimbabwe." Of this 25, Congo, Dem. Rep. and Iran are named. The other 23 are not named on that list. DR Congo also has a guide heading. Both findings are kept.

The United States guide URL https://www.doola.com/country-guide/how-to-register-a-business-in-the-us-from-united-states/ returned 200 and the final URL uses united-states-of-america. https://www.doola.com/country-guide/how-to-register-a-business-in-the-us-from-usa/ returned 404.

## Bizee

https://bizee.com/llc-guides/can-non-us-residents-be-llc-members returned HTTP 200 and says: "Yes, non-U.S. residents and foreign companies can own and be members of a U.S. LLC." The fetched page does not name any country in this 25. A country-specific exception is insufficient-evidence. The page is about non-U.S. residents and foreign companies. It is not a sentence about a founder whose country is the United States.

## Multilingual pages

Google Play `hl` fetches all returned HTTP 200 with 214 data rows. The Morocco row index matches the English table, and the merchant mark on that row is a cross in every locale fetched: fr, ar, es, pt-BR, tr, id, hi, de, ja, ru, zh-CN, vi, th, bn. Location strings differ. French uses Maroc, Arabic uses the Arabic name, Spanish Marruecos, Portuguese Marrocos, Turkish Fas, Indonesian Maroko, Hindi the Hindi name, German Marokko, Japanese the Japanese name, Russian the Russian name, and the zh-CN request ended at hl=zh-Hans with the Chinese name. Vietnamese and Bengali still use the English word Morocco on that row. The Bengali response's html lang attribute is en. Hashes and the exact location strings are in matrix.json.

Stripe India invite-only titles, HTTP 200: fr-FR, pt-BR, and es-419. Stripe Indonesia titles, HTTP 200: id-ID and fr-FR. The titles are in matrix.json. They are the translated titles of the same articles, not a new country list.

PayPal country homes listed above returned 403, so no localized PayPal country rule was read.

Clemta publishes en-US, tr-TR, ar-SA, pt-BR, and es sitemaps. That shows a multilingual site. Those sitemaps do not state a per-country yes or no.

## Country grid

Tokens are defined above. PayPal flags are eight Y/N letters in the column order already stated. Google currency is the English table's currency cell.

| ISO | WB name | Why included | Stripe | PayPal | Play merchant | Atlas | Firstbase | Clemta | doola | Bizee |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MA | Morocco | DEMAND | absent from list | named YYNNNNNN | no star | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| EG | Egypt, Arab Rep. | DEMAND | absent from list | named YYNNNNNN | yes EGP[1] | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| DZ | Algeria | DEMAND | absent from list | named YYNNNNNN | yes USD | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| IN | India | DEMAND | listed Preview; invite-only article | named YYNNNNNN | yes INR | not named; India guide 200 | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| ID | Indonesia | DEMAND | listed Preview; invite-only article | named YYYNNNNN | yes IDR[1] | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| NG | Nigeria | DEMAND | listed Extended network; label undefined | send only YYNNNNNN | yes USD | not named | not named on the three lists; page 200 | country not named | no guide heading; not on bank list | country not named |
| PK | Pakistan | DEMAND | absent from list | not named | yes PKR[1] | not named | not named on the three lists; page 200 | country not named | no guide heading; not on bank list | country not named |
| BD | Bangladesh | DEMAND | absent from list | not named | yes USD | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| BR | Brazil | DEMAND | listed; requirements article | named YYYNNNNN | yes BRL | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| TR | Turkiye | DEMAND | absent from list | not named | yes TRY | not named | not named on the three lists; page 200 | country not named | no guide heading; not on bank list | country not named |
| MX | Mexico | DEMAND | listed; requirements article | named YYNNNNNN | yes MXN | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| VN | Viet Nam | ein.llc key | absent from list | named YYYNNNNN | yes VND[1] | not named | not named on the three lists; page 200 | country not named | no guide heading; not on bank list | country not named |
| NP | Nepal | ein.llc key | absent from list | send only YYNNNNNN | no star | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| SA | Saudi Arabia | ein.llc key | absent from list | named YYYNNNNN | yes SAR[1] | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| AE | United Arab Emirates | ein.llc key | listed | named YYNNNNNN | yes AED[1] | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| CN | China | population fill | absent from list | named YYYNNNNN | yes USD | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| US | United States | population fill | listed | named YYYNYNNN | yes USD | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| RU | Russian Federation | population fill | absent from list | named YYYNNNNN | yes USD | not named | on short list and citizen lists; page 404 | country not named | no guide heading; not on bank list | country not named |
| ET | Ethiopia | population fill | absent from list | send only YYNNNNNN | no star | not named | not named on the three lists; page 200 | country not named | no guide heading; not on bank list | country not named |
| JP | Japan | population fill | listed | named YYYNNNNN | yes JPY | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| PH | Philippines | population fill | absent from list | named YYYNNNNN | yes PHP[1] | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| CD | Congo, Dem. Rep. | population fill | absent from list | not named | yes USD | not named | citizen and banking lists; absent from short list; page 404 | country not named | guide heading; bank residence list | country not named |
| IR | Iran, Islamic Rep. | population fill | absent from list; restricted-businesses names Iran | not named | not named | not named | on short list and citizen lists; page 404 | country not named | no guide heading; bank residence list | country not named |
| DE | Germany | population fill | listed | named YYNNNNNN | yes EUR | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |
| TH | Thailand | population fill | listed; requirements article | named YYNNNNNN | yes THB[1] | not named | not named on the three lists; page 200 | country not named | guide heading; not on bank list | country not named |

Clemta and Bizee are country not named on every row. The LIVE general sentences are in the sections above. Population figures and ranks for all 25 rows are in matrix.json.

## Files

matrix.json holds the fetch records, the 51 Stripe list entries, the 160 doola headings, the Firstbase list members, locale hashes, and one object per country. This report is the reading guide. No pull request was opened.

