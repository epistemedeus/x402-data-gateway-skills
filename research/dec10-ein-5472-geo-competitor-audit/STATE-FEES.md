# State formation fees

Fifty states and the District of Columbia. A formation amount is LIVE only when the quote below was found in a fetched body. Snapshot cents are source_claim from epistemedeus/ein-llc lib/fee-snapshot.json at commit 3ea36fbaeed57ccb3a99260624a49a433a921f50 (2026-11-25T14:42:04Z), content SHA-256 e8afc119081ea755cf615097b9d05f6024a989786c4dd56d1b45f8b9344137a9. They are not reused as the live fee.

LIVE amount rows: 39. Insufficient-evidence rows: 12.

| State | Class | What the fetched text supports | Snapshot source_claim |
| --- | --- | --- | --- |
| AL | LIVE | 200 USD domestic LLC filing fee. Name reservation 25 USD. The LLC page requires the reservation before formation. 225 USD is the sum of those two quotes, not a total printed on one line. | 22500 cents; sum of two quotes matches snapshot |
| AK | LIVE | 250 USD for articles of organization, form 08-0484. | 25000 cents; matches |
| AZ | LIVE | 50 USD filing fee on the articles of organization instructions. Expedite fees on the same PDF are additional. | 5000 cents; matches |
| AR | LIVE | Certificate of organization LL-01 is 45 USD online and 50 USD on paper. | 4500 cents; matches the online figure |
| CA | LIVE | 70 USD LLC-1 filing fee. The form also points to a separate California franchise-tax minimum. | 7000 cents; matches |
| CO | insufficient-evidence | The only snapshot URL returned HTTP 403, a Cloudflare challenge page. That body is not a fee schedule. No formation amount is asserted. | 5000 cents; not checked against a fee page |
| CT | LIVE | 120 USD filing fee on the certificate of organization form. | 12000 cents; matches |
| DE | LIVE | Two official texts disagree. The formation PDF and the August 2026 fee schedule say domestic LLC formation is 110 USD. The fetched code text says the certificate of formation fee is 70 USD. This audit does not collapse those into one number. Annual tax on the Division page is 400 USD. | 11000 cents; matches the SOS schedule and form, not the 70 USD statute sentence |
| DC | LIVE | 99 USD certificate of organization for a domestic limited liability company. | 9900 cents; matches |
| FL | LIVE | 2026 statute: 100 USD to file original articles of organization. Sunbiz fee page: 100 USD filing fee, 25 USD registered-agent fee, and a printed total of 125 USD for a new LLC. | 12500 cents; matches the printed Sunbiz total |
| GA | LIVE | georgia.gov: 100 USD online and 110 USD by mail or in person. The snapshot figure is neither of those. | 10500 cents; differs |
| HI | LIVE | 50 USD to file domestic articles of organization (Form LLC-1). The snapshot figure is 51 USD. | 5100 cents; differs |
| ID | insufficient-evidence | The only fetched form is on archive.sos.idaho.gov. It says a 100 USD base filing fee and a 120 USD fee line for the typed paper form. Those sentences are real text in that PDF. They are not established here as the current fee. | 10000 cents; matches the archived base line only |
| IL | LIVE | 805 ILCS 180/50-10: 150 USD to file domestic articles of organization. The Secretary of State HTML URLs returned curl exit 92 and no body. | 15000 cents; matches |
| IN | insufficient-evidence | The inbiz page text did not contain a fee, and the forms download URL returned a short HTML page rather than the form. | 10000 cents; no live amount |
| IA | LIVE | Iowa Code 2026 section 489.122: 50 USD for a certificate of organization. The Secretary of State fee pages returned HTTP 403. | 5000 cents; matches |
| KS | LIVE | Form DL: 85 USD online articles of organization and 90 USD on paper. | 8500 cents; matches the online figure |
| KY | LIVE | 40 USD filing fee on the articles of organization form. | 4000 cents; matches |
| LA | LIVE | Articles of organization form 365 is 125 USD. The same page says Commercial Division fees increased effective October 1, 2026. The snapshot figure is 100 USD. | 10000 cents; differs |
| ME | LIVE | 175 USD to file a certificate of formation under the cited Maine statute. | 17500 cents; matches |
| MD | insufficient-evidence | Both SDAT PDF URLs returned HTTP 403. No fee amount is asserted. | 10000 cents; not checked against a fee page |
| MA | LIVE | 500 USD to file the certificate of organization, on the mass.gov LLC page. | 50000 cents; matches |
| MI | LIVE | MCL 450.5101: 50 USD for articles of organization. The SOS forms URL returned HTTP 403. | 5000 cents; matches |
| MN | insufficient-evidence | The fee-schedule URL returned HTTP 200, but the extracted text did not contain a limited-liability filing amount. | 15500 cents; not checked against a fee sentence |
| MS | LIVE | The fee PDF text extraction is columnar. One extracted line reads Certificate of Formation of MS LLC followed by .$50. Treat 50 USD as the amount on that line, and re-open the PDF before relying on column alignment. | 5000 cents; matches that extracted line |
| MO | LIVE | RSMo 347.179: 100 USD for original articles of organization, and 45 USD for the original articles filed online. The snapshot figure is 50 USD. | 5000 cents; differs |
| MT | insufficient-evidence | The Secretary of State fee URL returned HTTP 403. No formation amount is asserted. | 3500 cents; not checked against a fee page |
| NE | LIVE | Certificate of organization is 110 USD in office and 100 USD online. | 11000 cents; matches the in-office figure |
| NV | LIVE | NRS text: 75 USD for filing the original articles of organization. The host is leg.state.nv.us, not .gov. nvsos.gov returned an Incapsula shell, so a .gov fee amount was not obtained. The snapshot 425 USD total is not this articles sentence. | 42500 cents; does not match the articles sentence |
| NH | insufficient-evidence | The form PDF returned HTTP 503 and the fee page returned HTTP 403. No formation amount is asserted. | 10000 cents; not checked against a fee page |
| NJ | LIVE | The Division of Revenue page says the certificate of formation fee is 100 USD for for-profit entities. The snapshot figure is 125 USD. | 12500 cents; differs |
| NM | insufficient-evidence | The hashed .gov pages did not yield a current LLC formation dollar amount. The 2008 revenue index was fetched and was not used as a current fee. The portal response was an application shell. | 5000 cents; not checked against a current fee sentence |
| NY | LIVE | 200 USD to file articles of organization. | 20000 cents; matches |
| NC | LIVE | 125 USD for articles of organization on the Secretary of State fee page. | 12500 cents; matches |
| ND | LIVE | 135 USD registration for a domestic or foreign LLC on the Secretary of State LLC page. | 13500 cents; matches |
| OH | LIVE | ORC 111.16: ninety-nine dollars to file articles of organization of a limited liability company. The SOS forms URL returned HTTP 403 and a maintenance page. | 9900 cents; matches |
| OK | LIVE | 100 USD filing fee on the articles of organization instructions. | 10000 cents; matches |
| OR | LIVE | 100 USD for articles of organization on the business-registry fee schedule. | 10000 cents; matches |
| PA | LIVE | 125 USD for a certificate of organization. | 12500 cents; matches |
| RI | LIVE | The extracted text places 150 USD after the Limited Liability Company row that cites R.I. Gen. Laws Chapter 7-16. | 15000 cents; matches |
| SC | insufficient-evidence | The fetched chapter discusses filing fees being paid and does not state an articles-of-organization dollar amount in the verified text. | 11000 cents; not checked against a dollar sentence |
| SD | LIVE | Domestic articles of organization: 150 USD filed electronically and 165 USD on paper. | 15000 cents; matches the electronic figure |
| TN | insufficient-evidence | sos.tn.gov and the snapshot CDN PDF returned HTTP 403. A 2007 commission docket was fetched and is not used as the current fee. | per-member formula; per-member keys present |
| TX | LIVE | 300 USD for a certificate of formation on forms that include Form 205, on the sos.texas.gov fee schedule. | 30000 cents; matches |
| UT | LIVE | 59 USD for an LLC certificate of organization in currentfees.pdf. The URL path contains 2023/04. | 5900 cents; matches |
| VT | LIVE | 155 USD for articles of organization in the fetched statute section. | 15500 cents; matches |
| VA | LIVE | 100 USD to form a new Virginia LLC on the SCC forms-and-fees page. | 10000 cents; matches |
| WA | LIVE | 180 USD to file a certificate of formation on the form whose URL path contains 6.2025. The snapshot figure is 200 USD. | 20000 cents; differs |
| WV | insufficient-evidence | The snapshot PDF returned HTTP 404. The tax registration page did not state a formation fee. code.wvlegislature.gov timed out. No formation amount is asserted. | 10000 cents; not checked against a fee page |
| WI | insufficient-evidence | The DFI fee page returned HTTP 200, but an LLC formation amount was not isolated in the text. | 13000 cents; not checked against an LLC fee sentence |
| WY | LIVE | 100 USD filing fee on the articles of organization form. The business fee schedule also places articles of organization under limited liability companies. | 10000 cents; matches |

## Verified quotes

### AL

- https://www.sos.alabama.gov/business-entities/llcs
  - SHA-256 `8870c66b165dbd831d341c07b09553e41b4ed1b81d2f80cdc05e479d77b785a3`
  - HTTP 200, 42471 bytes
  - Quote: Domestic LLC Filing Filing Fees Secretary of State: $200.00 Domestic LLC Procedures Your ent
- https://www.sos.alabama.gov/sites/default/files/form-files/FeeSchedule.pdf
  - SHA-256 `c510a63223403398c03ecc41ba156ff6893eb2f966afd5163a45ec5f2dc7aaef`
  - HTTP 200, 633835 bytes
  - Quote: Name Reservations $25.00 Ala. Code 10A-1-4.31 (New/Duplic

### AK

- https://www.commerce.alaska.gov/web/cbpl/Corporations/CorporationFormsFees.aspx
  - SHA-256 `64e95781708ee31849446226cc0b4220600661f0b6cc98d5cdb54c8daaa95d68`
  - HTTP 200, 119516 bytes
  - Quote: 08-0484 $250.00 Initial Rep

### AZ

- https://azcc.gov/docs/default-source/corps-files/instructions/l010i-instructions-articles-of-organization.pdf
  - SHA-256 `4f8ab83f0eba67e5be7e79296a4996d65370e39d7686f696f3e270a2f54601f9`
  - HTTP 200, 2954006 bytes
  - Quote: The filing fee is $50.00. authorized 

### AR

- https://www.sos.arkansas.gov/business-commercial-services-bcs/forms-fees/llc
  - SHA-256 `74731e769df50813104af5e6498fa7e105bba5cf7449c3852993849ee9c6d693`
  - HTTP 200, 97038 bytes
  - Quote: LL-01 $45.00 $50.00 ONLINE PDF Cert

### CA

- https://bpd.cdn.sos.ca.gov/llc/forms/llc-1.pdf
  - SHA-256 `beca1ceae4817db71e459cdf62a6aa9a22a93e7ba2b24cd9b265ea7987b41e9d`
  - HTTP 200, 1178253 bytes
  - Quote: Filing Fee - $70.00 Certified Co

### CT

- https://business.ct.gov/-/media/businessonestop/bsd_forms/certificate_of_organization-fillable.pdf
  - SHA-256 `454b45454dc56eb00e89836044b36e0959614e6820eb67894582b7a2cb8d8819`
  - HTTP 200, 1364314 bytes
  - Quote: Filing Fee: $120 Make chec

### DE

- https://corpfiles.delaware.gov/LLC_Forms/LLC%20Formation.pdf
  - SHA-256 `06bb2f16a0dc7ee0bf97a52d9ac1a14fed9176bd27f98104bd87bfc1f508b2c2`
  - HTTP 200, 159664 bytes
  - Quote: The fee to file the Certificate is $110. You
- https://corpfiles.delaware.gov/Fee_Schedule/AugustFee2026.pdf
  - SHA-256 `129f34df2adcf5f88136a54dad1a3a053f415d2d1a0d416f0df1c9eec7a0aacc`
  - HTTP 200, 254794 bytes
  - Quote: Limited Liability Companies Formation - domestic $110.00 $50.00 $100.00 $50.00 Formation Statutory Public B
- https://delcode.delaware.gov/title6/c018/sc11/index.html
  - SHA-256 `fe394ea173e7904410b1ccbb80213561cd958e38e31c2f15c9da42d874342ecd`
  - HTTP 200, 58204 bytes
  - Quote: certificate of formation under 18-201 of this title or a certificate of registered series under 18-218 of this title, a fee in the amount of $70 and upon the receipt for filing of a certificate of limited liability company domestication under 18-212 
- https://corp.delaware.gov/alt-entitytaxinstructions/
  - SHA-256 `15e09abe00701e74c68f69f3cd1617f40cb04265bc6832c0e46da6e90b1e3faf`
  - HTTP 200, 51297 bytes
  - Quote: annual tax of $400.00. There is n

### DC

- https://dlcp.dc.gov/page/corporations-division-fees-limited-liability-company
  - SHA-256 `8b547f9e517a5f23b9d4b1c1ebcca21397ca930e020d7f14232157b7ed9d664b`
  - HTTP 200, 134956 bytes
  - Quote: Certificate of organization $99.00 Domestic Limited Liabi

### FL

- https://www.flsenate.gov/Laws/Statutes/2026/605.0213
  - SHA-256 `351836be7ea7f0824043cb53024b7fc49da3c9fa0745275d67882171adcafd65`
  - HTTP 200, 46572 bytes
  - Quote: original articles of organization or articles of revocation of dissolution, $100.(3) For filing a foreign limited
- https://dos.fl.gov/sunbiz/forms/fees/llc-fees/
  - SHA-256 `6e0b1d9e6043a61c8f13b75b64023246a05ffe6d7d22ad9e2870a4b4694639fd`
  - HTTP 200, 26964 bytes
  - Quote: Total Fee For New Florida/Foreign LLC $ 125.00 Change of Registered
- https://dos.fl.gov/sunbiz/forms/fees/llc-fees/
  - SHA-256 `6e0b1d9e6043a61c8f13b75b64023246a05ffe6d7d22ad9e2870a4b4694639fd`
  - HTTP 200, 26964 bytes
  - Quote: Registered Agent Fee (Required) $ 25.00 Total Fee F

### GA

- https://georgia.gov/register-llc
  - SHA-256 `a3383aeab3ed24e6f5bcd3f4b59fd0a11ee3e897ab9e031efd5f37f22138e51e`
  - HTTP 200, 100548 bytes
  - Quote: Pay the $100 filing fee by 
- https://georgia.gov/register-llc
  - SHA-256 `a3383aeab3ed24e6f5bcd3f4b59fd0a11ee3e897ab9e031efd5f37f22138e51e`
  - HTTP 200, 100548 bytes
  - Quote: Articles of Organization, transmittal, form, and $110 filing fee by check or m

### HI

- https://cca.hawaii.gov/breg/registration/dllc/0/
  - SHA-256 `0d4de08efef40580a426162d4b6db00db3b618404fc4f2deb621ea50248bf86e`
  - HTTP 200, 133366 bytes
  - Quote: Form LLC-1) for a Domestic Limited Liability Company is $50.00, with an add

### ID

- https://archive.sos.idaho.gov/CORP/forms/LLC/LLC%20Cert%20Org.pdf
  - SHA-256 `b9ba3d5c4a2ac5512f18887e19294b257bed71dcc70b8d9da5d3362596f13d80`
  - HTTP 200, 548247 bytes
  - Quote: Base Filing fee: $100.00 + $20.00 fo
- https://archive.sos.idaho.gov/CORP/forms/LLC/LLC%20Cert%20Org.pdf
  - SHA-256 `b9ba3d5c4a2ac5512f18887e19294b257bed71dcc70b8d9da5d3362596f13d80`
  - HTTP 200, 548247 bytes
  - Quote: The fee is $120.00 b. If 

### IL

- https://ilga.gov/Documents/legislation/ilcs/documents/080501800K50-10.htm
  - SHA-256 `97af79b128b91e714c800e51bb35f0e870fc06a22d48bef9b6bcc104eb46d013`
  - HTTP 200, 14316 bytes
  - Quote: Filing articles of organization (domestic), application for admission (foreign), and restated articles of organization (domestic), $150. Notwithstanding the foregoing, the fee for filing articles of organization (domestic)

### IA

- https://www.legis.iowa.gov/docs/code/2026/489.122.pdf
  - SHA-256 `2c3cfe5221c3503a30d856f901c685f2267fac479e4497d99c366bd083472780`
  - HTTP 200, 38316 bytes
  - Quote: Certificate of organization ........................................... $ 50 d. Application for use of indistinguishable name ......................................................... $ 1

### KS

- https://sos.ks.gov/forms/business_services/DL.pdf
  - SHA-256 `8fb43908b0a52552b15074ec036e9dcb6eb0ef6a6768b8c353c46eabe8077759`
  - HTTP 200, 715692 bytes
  - Quote: Online Articles of Organization:...................... $85 Paper Articles of Organ
- https://sos.ks.gov/forms/business_services/DL.pdf
  - SHA-256 `8fb43908b0a52552b15074ec036e9dcb6eb0ef6a6768b8c353c46eabe8077759`
  - HTTP 200, 715692 bytes
  - Quote: Paper Articles of Organization:....................... $90 Checks and credit/debit cards ar

### KY

- https://web.sos.ky.gov/forms/corp/KLC-Articles%20of%20Organization-Profit%20Limited%20Liability%20Company.pdf
  - SHA-256 `dc00a0e60bee61babd8303dfff75e1f45c743266dc642a71eda00c0bdfe2eed3`
  - HTTP 200, 413349 bytes
  - Quote: The filing fee for the document is $40.00. Your c

### LA

- https://www.sos.la.gov/business-services/forms-fee-schedule
  - SHA-256 `b853ac65b61deaec26588ffff3aaceb520cbd894dd96e6b3cc8c15d75fd63633`
  - HTTP 200, 115072 bytes
  - Quote: Articles of Organization-Louisiana Limited Liability Company #365 $125 Articles of Organization-Loui
- https://www.sos.la.gov/business-services/forms-fee-schedule
  - SHA-256 `b853ac65b61deaec26588ffff3aaceb520cbd894dd96e6b3cc8c15d75fd63633`
  - HTTP 200, 115072 bytes
  - Quote: Effective October 1, 2026, the fees for the Commercial Division of the Secretary of State increased in accordance with Act 921 of the 2026 Regular Legislative Session. To view the new f

### ME

- https://legislature.maine.gov/statutes/31/title31sec1680.html
  - SHA-256 `17e3e4ddaa5f4a7195f5dedaa86dcab45212f7bd9d4bbdd403a46b448f23de2b`
  - HTTP 200, 29465 bytes
  - Quote: Certificate of formation. For filing of a certificate of formation under section 1531, a fee of $175; [P

### MA

- https://www.mass.gov/info-details/starting-a-limited-liability-company-llc-in-massachusetts
  - SHA-256 `21909834d5c30bcfc701d2120bf870ec2277c3c7efe28ecd57d77836b33325fb`
  - HTTP 200, 204407 bytes
  - Quote: The filing fee for the Certificate is $500. An LLC o

### MI

- https://legislature.mi.gov/Laws/MCL?objectName=MCL-450-5101
  - SHA-256 `efb502180fcc1ed0ca8c1ace9f816c9d79c6b9dae9c0518117e723835b5d84f8`
  - HTTP 200, 27680 bytes
  - Quote: Articles of organization, $50.00. (c) Amendme

### MS

- https://www.sos.ms.gov/sites/default/files/fees_and_forms/Services%20%26%20Fees%20Document.pdf
  - SHA-256 `fbfdb872f0cd68a46d32e6dd9269efa4e8040733c75c9376dc20cd2d79a97b99`
  - HTTP 200, 728864 bytes
  - Quote: Certificate of Formation of MS LLC..................................... .$50 Application for Amended Certificate o

### MO

- https://revisor.mo.gov/main/OneSection.aspx?section=347.179
  - SHA-256 `1253d082d57adead84f695b118a2b0b1a9206f4995c405579fbd6f389416fe27`
  - HTTP 200, 32860 bytes
  - Quote: original articles of organization, a fee of one hundred dollars; (2) For 
- https://revisor.mo.gov/main/OneSection.aspx?section=347.179
  - SHA-256 `1253d082d57adead84f695b118a2b0b1a9206f4995c405579fbd6f389416fe27`
  - HTTP 200, 32860 bytes
  - Quote: original articles of organization online, in an electronic format prescribed by the secretary of state, a fee of forty-five dollars; (3) Applications for regist

### NE

- https://sos.nebraska.gov/business-services/forms-and-fee-information
  - SHA-256 `0db53889bbf5fb946efcf4c5b42c43bb4154c4f9633179352bc5ca3e7a51c839`
  - HTTP 200, 102929 bytes
  - Quote: Certificate of Organization $110 (In-Office) / $100 (Online) Online

### NV

- https://www.leg.state.nv.us/nrs/nrs-086.html
  - SHA-256 `d619c4ac81a5a772bd4eb8df6807505bf66920fed2b188eca57d3de7fe81e5db`
  - HTTP 200, 336175 bytes
  - Quote: original articles of organization, or for registration of a foreign company, $75; (b) Amending or restating the a

### NJ

- https://www.nj.gov/treasury/revenue/gettingregistered.shtml
  - SHA-256 `7ed85280951a0c47d31831e81a7b6ab68da503fa60443afcf530521c78e7b31b`
  - HTTP 200, 39365 bytes
  - Quote: Certificate of formation/authorization. The fee is $100 for all for-pr

### NY

- https://dos.ny.gov/forming-limited-liability-company-new-york
  - SHA-256 `7e4a3efd2974627ea0b713b6b44a07ace828c169ef569a7a8f84afe878314463`
  - HTTP 200, 46074 bytes
  - Quote: The fee for filing the Articles of Organization is $200. The fee 

### NC

- https://www.sosnc.gov/fees/
  - SHA-256 `76d2fc63277a643e31a724fc2bca7f2f4bae1023f89183fbe4062f2fe8177f98`
  - HTTP 200, 42361 bytes
  - Quote: Articles of Organization $125.00 Application for 

### ND

- https://www.sos.nd.gov/business/business-services/business-structures/limited-liability-company-llc
  - SHA-256 `331bce83b7695d780c6fb358301412ce8d646c27cc507e84876eeecc80ef2adc`
  - HTTP 200, 210019 bytes
  - Quote: Registration (domestic and foreign) - $135 Annual Re

### OH

- https://codes.ohio.gov/ohio-revised-code/section-111.16
  - SHA-256 `ecf546a2ff0d4bae9d34bda2c0d7400672fdb103359fd72675598616dd8dabf5`
  - HTTP 200, 33558 bytes
  - Quote: articles of organization of a limited liability company, for filing and recording an application to become a registered foreign limited liability company, for filing and recording a registration application to become a domestic limited liability partnership, or for filing and recording an application to become a registered foreign limited liability partnership, ninety-nine dollars; (G) For filing and recording a certificate of limited partnership or an application for re

### OK

- https://oklahoma.gov/content/dam/ok/en/sos/documents/businesses/forms/Fm0074.pdf
  - SHA-256 `3439aa74e4a9af39d4b33d7636c15ade8cc8fb1ec8471929eca6e75080d08d98`
  - HTTP 200, 1120025 bytes
  - Quote: a filing fee of $100.00. (Titl

### OR

- https://sos.oregon.gov/business/Documents/business-registry-forms/br-fee-schedule.pdf
  - SHA-256 `d305089edbf3ec699ebcf930e5df9bf676514b6e0b455656c84fc6be9977013b`
  - HTTP 200, 195915 bytes
  - Quote: Articles of Organization $100.00 Articles of Merg

### PA

- https://www.pa.gov/agencies/dos/programs/business/fees-and-payments
  - SHA-256 `3ff2667a50cd2ed098de8e39b8a2ab2255fc5d53605c4c7c91750a1de599f059`
  - HTTP 200, 244276 bytes
  - Quote: Certificate of Organization $125 Each ancillary

### RI

- https://www.sos.ri.gov/divisions/business-services/ri-business/start-your-rhode-island-business
  - SHA-256 `cc1efeb33703c81556cbae44d1e38ba41de4c95740949e8dc9b99d5ab9481834`
  - HTTP 200, 75221 bytes
  - Quote: Chapter 7-16 File Online Online Filing Guide PDF $150 Business Corporation R.I. Gen. Laws Ch

### SD

- https://sdsos.gov/general-information/filing-fees.aspx
  - SHA-256 `b90102acb4b69d586f613cd90ccdb7b61431ba93d0aa5c1c30cdf868be2a00e0`
  - HTTP 200, 95983 bytes
  - Quote: Domestic Articles of Organization Filed Electronically online $150 Filed via Pape
- https://sdsos.gov/general-information/filing-fees.aspx
  - SHA-256 `b90102acb4b69d586f613cd90ccdb7b61431ba93d0aa5c1c30cdf868be2a00e0`
  - HTTP 200, 95983 bytes
  - Quote: Filed via Paper (includes paper filing fee) $165 Foreign Applic

### TX

- https://www.sos.texas.gov/business/fee-schedule
  - SHA-256 `4d54bd8632503238fa8eb056735d0a57fe04f36223cb345d9d169a1095bfcdba`
  - HTTP 200, 108849 bytes
  - Quote: Forms 201, 203, 205, 206) $300 Certificate o

### UT

- https://commerce.utah.gov/wp-content/uploads/2023/04/currentfees.pdf
  - SHA-256 `8867a18b8b65d6252e371f711d2e64878139a57353d788fcf1a3784ed4f0f09a`
  - HTTP 200, 333628 bytes
  - Quote: Limited liability company (LLC) - certificate of organization $59 Limited liability partner

### VT

- https://legislature.vermont.gov/statutes/section/11/025/04012
  - SHA-256 `3fbd4e272d6adbd0bf23eab52b7352650b11d9028118013447be7e35d671abcf`
  - HTTP 200, 65175 bytes
  - Quote: Articles of organization $155.00 (2) Applica

### VA

- https://www.scc.virginia.gov/businesses/forms-and-fees/virginia-limited-liability-companies/
  - SHA-256 `30f762f401c3bdeee7406957f7f6df91074b8deeefd4477c534b9fa263be2ce6`
  - HTTP 200, 28470 bytes
  - Quote: Form a new Virginia LLC (LLC1011) $100 File Online or

### WA

- https://www.sos.wa.gov/sites/default/files/2025-06/6.2025%20-%20LLC%20-%20COF_0.pdf
  - SHA-256 `162eee7ccbb1b846643505d1773b6f259e5c8db602a8b85c77f5e770dad89787`
  - HTTP 200, 878781 bytes
  - Quote: Certificate of Formation of a Limited Liability Company is $180.00 Expedi

### WY

- https://sos.wyo.gov/forms/business/llc/llc-articlesorganization.pdf
  - SHA-256 `e9472093308057fdff97b6b560c1b740e8db898cbb2e137cb19087203a63be40`
  - HTTP 200, 520002 bytes
  - Quote: Filing fee of $100.00. Visa 
- https://sos.wyo.gov/Business/docs/BusinessFees.pdf
  - SHA-256 `bbaefb74edfa885839a01317dfb79006e81d200e47b6d876ded223eadc97bc8b`
  - HTTP 200, 481502 bytes
  - Quote: Limited Liability Companies: Articles of Organization*/Continuance/D
