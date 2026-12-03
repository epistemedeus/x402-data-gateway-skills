# ERC-8004 registries and Bazaar KYA, 2026-12-03

Contact: contact@neomorphic.io. Base commit: `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e`. Written at 2026-12-03T07:21:31Z.

This packet follows x-twitter-agentic-research v1.4. Tier 1 is a body this run fetched or a field in a public HTTP JSON response. Tier 2 is an official spec or doc that returned HTTP 200. Tier 3 is an X post, and an X post is a signal rather than a count, a price, or a receipt. This run did not call X. Tier 3 has no inputs. No t.co URL was expanded. The receipt bar stays at receipts actually read. This run paid nothing and read 0 settlement receipts, so the bar is 0. A 402 amount does not increment it.

Catalog first: registry, spec, explorer, and Bazaar search GETs were done before any page classification. API probes sent GET only, with `User-Agent: Pilot-ERC8004-WebMCP/1.4 (contact@neomorphic.io)`, `X-Pilot-QA: 1`, `Accept-Encoding: identity`, and `Connection: close`. Those probes did not follow redirects. The WebMCP page scan in the sibling survey used `webmcp-lint` and does follow up to 5 HTTPS or loopback redirects. Both clients are unpaid and both cite the same contact.

Lane A is what the fetched wire and the official documents support building now. Lane B is a lab item. A missing paid receipt does not remove a Lane B item. Cards are in `cards.json`.

## Lane A

1. The WebMCP call shape in card A1, and the 30 page count in card A2. The survey file is `WEBMCP-SURVEY-2026-12-03.md`.
2. The ERC-8004 field map in card A3, taken from the raw ERC, with the contracts README caveat quoted beside the validation section.
3. The named Ethereum identity and reputation proxies in card A4.
4. The nine fresh HTTP 402 responses whose `extensions.bazaar` info and schema were present, in card A5.
5. The seller-doc sentence that a route with no settlement for 30 days is removed, in card A6.

## Lane B

1. The three `/api/lab/v1/attestation/preview` URLs returned HTTP 404. A later preview can use the registration file and optional `proofOfPayment` fields. This packet does not pick an amount. Card B1.
2. No document saved in this run names a Validation Registry address. Card B2.

## ERC-8004 fields

Source: `https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md`, HTTP 200, 24470 bytes, SHA-256 `249dc3d96ad7bbe4afd25cacd14be942eb87751abcf1608bab19a610f3c3f8a9`.

The EIP HTML page `https://eips.ethereum.org/EIPS/eip-8004` returned HTTP 200, 74013 bytes, SHA-256 `8f293d534475249fab246624438a2650ce19e2d56b7706ae7977180463f70e17`. Field names below are from the raw markdown, not from the HTML rendering.

### Registration file

The file MUST use the structure in the spec example. `type` is `https://eips.ethereum.org/EIPS/eip-8004#registration-v1`. The example keys are `name`, `description`, `image`, `services`, `x402Support`, `active`, `registrations`, and `supportedTrust`.

`type`, `name`, `description`, and `image` SHOULD stay compatible with ERC-721 apps. A service has `name` and `endpoint`. `version` is a SHOULD. OASF `skills` and `domains` are optional. `supportedTrust` is optional. The example values are `reputation`, `crypto-economic`, and `tee-attestation`. If it is absent or empty, the ERC is used for discovery and not for trust.

An agent SHOULD have at least one `registrations` entry. Every field in that entry is mandatory: `agentId`, and `agentRegistry` as `{namespace}:{chainId}:{identityRegistry}`.

Optional endpoint-domain verification is `https://{endpoint-domain}/.well-known/agent-registration.json` containing at least a `registrations` list. The spec says the extra check is not needed when that domain already serves the primary registration file.

### Identity registry, on chain

`register(string agentURI, MetadataEntry[] metadata)`, `register(string agentURI)`, and `register()` return `agentId`. `setAgentURI(uint256 agentId, string newURI)` updates it. `getMetadata` and `setMetadata` take `agentId`, `metadataKey`, and, for the write, `metadataValue`. `setAgentWallet(uint256 agentId, address newWallet, uint256 deadline, bytes signature)` and `getAgentWallet` / `unsetAgentWallet` cover the reserved wallet. Events in the file: `MetadataSet`, `Registered`, `URIUpdated`.

### Reputation registry

`initialize` sets the identity registry. `getIdentityRegistry()` returns it.

`giveFeedback(uint256 agentId, int128 value, uint8 valueDecimals, string tag1, string tag2, string endpoint, string feedbackURI, bytes32 feedbackHash)`. `valueDecimals` MUST be 0 through 18. The submitter MUST NOT be the agent owner or an approved operator. `tag1`, `tag2`, `endpoint`, `feedbackURI`, and `feedbackHash` are optional. Where a hash is provided it is keccak256 of the feedback URI content. For a content-addressed URI the hash may be `bytes32(0)`.

Stored with the feedback index: `value`, `valueDecimals`, `tag1`, `tag2`, `isRevoked`. Emitted and not stored: `endpoint`, `feedbackURI`, `feedbackHash`.

Off-chain feedback file, MUST: `agentRegistry`, `agentId`, `clientAddress`, `createdAt`, `value`, `valueDecimals`. Optional: `tag1`, `tag2`, `endpoint`, `mcp` (`tool`, `prompt`, or `resource`), `a2a` (`skills`, `contextId`, `taskId`), `oasf` (`skills`, `domains`), and `proofOfPayment`.

`proofOfPayment` fields in the example: `fromAddress`, `toAddress`, `chainId`, `txHash`. The `chainId` example is the string `1`, not a CAIP-2 string. The spec comment says this object can be used for an x402 proof of payment. The same document says payments are orthogonal to this protocol and are not covered here. The raw file also contains an HTML comment next to the x402 example that questions whether the example is necessary. The field list above is the normative example. The comment is not an extra field.

Reads: `getSummary` returns `count`, `summaryValue`, `summaryValueDecimals`. `readFeedback` returns `value`, `valueDecimals`, `tag1`, `tag2`, `isRevoked`. `readAllFeedback(uint256 agentId, address[] clientAddresses, string tag1, string tag2, bool includeRevoked)` returns `clients`, `feedbackIndexes`, `values`, `valueDecimals`, `tag1s`, `tag2s`, `revokedStatuses`. The spec comment says `agentId` is the only mandatory argument and revoked feedback is omitted by default. Also present: `getResponseCount`, `getClients`, `getLastIndex`, `revokeFeedback`, `appendResponse`. Events: `NewFeedback`, `FeedbackRevoked`, `ResponseAppended`.

### Validation registry

`validationRequest(address validatorAddress, uint256 agentId, string requestURI, bytes32 requestHash)` MUST be called by the owner or operator. `requestHash` is keccak256 of the request payload.

`validationResponse(bytes32 requestHash, uint8 response, string responseURI, bytes32 responseHash, string tag)`. Only `requestHash` and `response` are mandatory. `response` is 0 through 100. Stored: `requestHash`, `validatorAddress`, `agentId`, `response`, `responseHash`, `lastUpdate`, `tag`.

Reads: `getValidationStatus`, `getSummary` (returns `count` and `averageResponse`), `getAgentValidations`, `getValidatorRequests`. Incentives and slashing are outside the registry.

The contracts README at `https://raw.githubusercontent.com/erc-8004/erc-8004-contracts/master/README.md` is HTTP 200, 24943 bytes, SHA-256 `0fa22248188fc2455c0c7c5e31836f09a92cfeb34e27f61e778d1d9e276fb3cb`. Its Validation Registry section says the portion is still under active update and discussion with the TEE community, and that the section will be revised later this year. Both sentences are Tier 2. This packet keeps the field list from the raw ERC and keeps the README warning next to it.

GitHub contents for `erc-8004/erc-8004-contracts` returned HTTP 200, 12347 bytes, SHA-256 `f5404d74002b329583289214db8f700858eabdec181b2b97d80d8a0fadac5fd6`. The listing includes `ERC8004SPEC.md` (24470 bytes in the listing), `README.md`, `UPGRADEABLE_IMPLEMENTATION.md`, `contracts`, and `abis`. `GET .../contents/deployments` returned HTTP 404, 127 bytes, SHA-256 `e45906ce02e79f16fb87a838d86bb4e497e37a9591f97608fa013bbcd8b9cbc2`. This run did not download `ERC8004SPEC.md` from that API, so the matching size is not a byte-identity claim.

## Live registry reads

The README repeats two address pairs. The string `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` occurs 50 times and `0x8004BAa17C55a88189AE136b182e5fdA19dE9b63` occurs 50 times. The string `0x8004A818BFB912233c491871b3d84c89A494BD9e` occurs 49 times and `0x8004B663056A597Dffe9eCcC1965A193B7388713` occurs 49 times. Those are string counts, not a chain census. The README contains 0 occurrences of `0x8004Cc`.

Ethereum identity, Blockscout `GET /api/v2/addresses/0x8004A169FB4a3325136EB29fA0ceB6D2e539a432`: HTTP 200, 1216 bytes, SHA-256 `b95cdd95e936311092a7d242581ba168c1c849eb71f23198a69c7a412ede7334`. `name` AgentIdentity, `is_contract` true, `is_verified` true, `proxy_type` eip1967, implementation name IdentityRegistryUpgradeable, implementation `0x7274e874CA62410a93Bd8bf61c69d8045E399c02`, creation transaction `0xd0adc6f92123673d7e0b9132d160cf73f11df11bf8e1a253d8b73ebedc726cf3`, creator `0x914d7Fec6aaC8cd542e72Bca78B30650d45643d7`, creation status success.

Ethereum reputation, Blockscout `GET /api/v2/addresses/0x8004BAa17C55a88189AE136b182e5fdA19dE9b63`: HTTP 200, 834 bytes, SHA-256 `bd82607bedf9a7f22a2f6d24fff70fb57dc1889349998a84dc2aef721b420587`. `name` ERC1967Proxy, `is_contract` true, `is_verified` true, `proxy_type` eip1967, implementation name ReputationRegistryUpgradeable, implementation `0x16e0FA7f7C56B9a767E34B192B51f921BE31dA34`, creation transaction `0x8391a493cbf4f4d27e1fed668d7f0e9bb704a38523106e6602bd5ca28117991b`.

Sourcify v2, chain 1, identity: HTTP 200, 187 bytes, SHA-256 `10bdfda8644794f306dd4cfbb0e1aca5813b6fee6a016328c993f9424aa7d40a`, matchId 15589831, creationMatch null, runtimeMatch match, verifiedAt 2026-01-29T10:26:50Z. Reputation: HTTP 200, SHA-256 `54744d22129c05c3921a02a76c39a1997b8b93ccd45e901a9b7566b1f30da284`, matchId 15589832, the same verifiedAt, creationMatch null, runtimeMatch match. Neither JSON contains a contract name.

Routescan `eth_getCode` on chain 1, as a GET, for the identity address, the reputation address, and `0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58` returned three identical JSON bodies, each 298 bytes, SHA-256 `a460c162ed22a2d7a1cfc8f87a158b4a5bb27252359177b29ad76dc91ba54c7a`. The `result` hex is 130 code bytes, SHA-256 `e3b1c1b4c04b34f90557a867aaef6bf2d57c5674e7a9f24994ae498ffd0f6f85`. The tail contains the solc 0.8.24 marker `64736f6c6343000818`. Identical proxy bytecode is not a name. Only the Blockscout identity and reputation reads above supplied names.

Base Routescan `eth_getCode` for the identity address returned HTTP 200, 60 bytes, SHA-256 `c40ab24ce30c550fc0c2a637e174da8b9583744b7517e408d1572e71fcd6a10b`, body `{"status":"0","message":"chain not supported","result":null}`. Base bytecode was not read. `https://base.blockscout.com/api/v2/addresses/0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` returned HTTP 403, 5747 bytes, SHA-256 `d638c5ad01f90c233d205ea9032533240b26155f99f24cc221b8284f115d25cb`, HTML title Just a moment. That body is not a registry record.

Sourcify v2 on Base (chain 8453) did return runtimeMatch match for the identity address (matchId 16514180), the reputation address (matchId 16514181), and `0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58` (matchId 16514184). All three have creationMatch null and verifiedAt 2026-02-03T11:14:29Z. Body sizes are 190 bytes. Digests: `a543fe06fd57f919383bb6d52ef2353aff315a9e7b2270dd348427cf36ee0911`, `85fe25cdb1fd7ee1c52e3d787c2f58ed8cee36dca370ab73f2bb04ffdbb3e79b`, `9b342ce1ad137f8ec0d4e801ec13372de58d7c73db8797d09269bf6d839132c2`.

Sourcify v2 on Arbitrum (chain 42161) for the identity address: HTTP 200, 194 bytes, SHA-256 `22969500870c9c1f302cffeb5617e1d80ca88733228dbb25644c7bc2498bcb98`, matchId 17127822, creationMatch match, runtimeMatch match, verifiedAt 2026-02-06T18:12:29Z. This run did not request the Arbitrum reputation address.

`GET https://repo.sourcify.dev/contracts/full_match/1/0x8004A169FB4a3325136EB29fA0ceB6D2e539a432/metadata.json` returned HTTP 307, 118 bytes, SHA-256 `ee62a5dfe404e01da79134aebdbeb5e33c9d3700326c3164af6835d8b9c50de5`, location `https://sourcify.dev/server/repository/contracts/full_match/1/0x8004A169FB4a3325136EB29fA0ceB6D2e539a432/metadata.json`. The probe did not follow it. A later separate GET of that location returned HTTP 404, 1131 bytes, SHA-256 `54a61cd60b962988a522293bbd54961b194b66ee10026191595d68f32a83c211`, and the body says API v1 is removed. The same 404 body was returned for the reputation and the third address. Contract names in this packet come from Blockscout, not from that metadata URL.

The third address is in this section because this run fetched it. No saved document names it as the Validation Registry. Card B2 says not to ship it as one.

## Bazaar search, exact token rule

Each search is `GET /platform/v2/x402/discovery/search?query=<token>&limit=20`. `x402Version` on these bodies is 2. `searchMethod` is hybrid. `partialResults` is false. The buyer doc says a search returns at most 20 resources. A row counts as a token hit when the query token appears anywhere in that row's JSON, folded to lower case. Rows that do not contain the token are reported in the last column. This run's non-match count is 0 for every query below.

| Query | Rows | Rows containing the token | Rows without the token | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `kya` | 8 | 8 | 0 | `1ae4621de95fa65e93d1c30fe3c39358ba8db96be22dd27935e9da78264c1b0c` |
| `attestation` | 12 | 12 | 0 | `63ebfb5e6f70e7b13f04304d1bc89a37eda466708f546d3c87baf74201cc77cf` |
| `erc-8004` | 19 | 19 | 0 | `882ac0c5022da5a3ec62d508009e5d36d95e109caa3898d8b820ffb3aba51cb3` |
| `8004` | 12 | 12 | 0 | `5ac8a5f22028c5327bb0b286ea803e2add7f79da17d9312e857dd218aec0c813` |
| `compliance` | 6 | 6 | 0 | `dd64b52029c1d5fa862ebe075214aec456c478a1686db490753178c405ae5544` |
| `reputation` | 17 | 17 | 0 | `b8e80f33c1d2f710619bcfe32b7ff8098f742346624bcaf56c8cceeace302b45` |
| `validation` | 5 | 5 | 0 | `063c39e54bf4a85b985509b539361b58a5cba3e2b31ab3680b994a61ad1b3e11` |

The list `GET /platform/v2/x402/discovery/resources?type=http&limit=20&offset=0` returned HTTP 200, 55813 bytes, SHA-256 `cf63bde2562c198c8dae72b4bcd5bdae680822803d4158c66cce1831c70e8d60`. `pagination` is limit 20, offset 0, total 92910. The body has 20 items. The word settled occurs twice, both inside a JSON Schema description: ok once the execution fee is settled. That is not a settled-call count.

Catalog `extensions.bazaar.info` and `extensions.bazaar.schema` were both objects on every kya, attestation, erc-8004, compliance, and validation row parsed for this packet. The fresh 402 section below is the score that v1.4 asks for. The catalog flag is not a substitute for it.

`query=validation` returned 5 token hits. They are email validation, e-invoice validation, a path whose description is Current path for validation test, and an email or domain or phone or IBAN check. They are not reads of the ERC-8004 Validation Registry. `query=compliance` returned 6 token hits, including a federal banking rules lookup and a SOC 2 / ISO mapper. They are not agent-registry reads. `query=attestation` returned 12 token hits. One description begins `ERC-8004 validation attestation` and the catalog URL is `https://7mavs5vu7ggbhtxvbavdgs26qa0cbawg.lambda-url.us-east-1.on.aws/paid/validation-attest`, catalog method POST, amount string `1000000`, `l30DaysTotalCalls` 1, `l30DaysUniquePayers` 1, `lastCalledAt` 2026-12-02T23:16:27.801Z. This run did not GET that POST URL. The other attestation rows are token hits for other attestation products.

Bazaar extension spec: `https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md`, HTTP 200, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. It defines `info` plus `schema`, and says the schema validates `info`.

## KYA catalog rows

All 8 rows from `query=kya`. Amounts are the catalog `accepts[0].amount` strings. This run did not apply a decimals divisor and does not report a US dollar price. The first row's `extra.name` is USD Coin and `extra.version` is 2. Asset on every row in this table is `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`. Network is `eip155:8453`. Scheme is `exact`. `quality` keys on the row are `l30DaysTotalCalls`, `l30DaysUniquePayers`, and `lastCalledAt`. The buyer doc says that quality field reports call count and unique payer count over the last 30 days, plus when it was last called. Those catalog numbers are not receipts.

| Amount | Method | Calls | Payers | Last called | URL |
| --- | --- | ---: | ---: | --- | --- |
| `100000` | POST | 6 | 1 | 2026-12-02T23:16:26.54Z | https://7mavs5vu7ggbhtxvbavdgs26qa0cbawg.lambda-url.us-east-1.on.aws/paid/kya-verify |
| `10000` | GET | 1 | 1 | 2026-11-10T22:19:52.361Z | https://kya-br-agents.marcelfons.workers.dev/v1/agents/:id/allowed |
| `7000` | GET | 3 | 1 | 2026-11-28T15:53:22.987Z | https://relay.imagiolabs.com/kya-check |
| `100000` | GET | 1 | 1 | 2026-12-01T13:28:45.953Z | https://kya.lonestaroracle.xyz/check |
| `9000` | GET | 1 | 1 | 2026-11-12T18:10:25.995Z | https://agentrxi.com/v1/kya |
| `250000` | POST | 1 | 1 | 2026-11-28T13:10:15.868Z | https://x402.quantumatlas.xyz/trust/kya/register |
| `20000` | POST | 3 | 1 | 2026-12-02T16:35:36.247Z | https://x402.quantumatlas.xyz/trust/kya/verify |
| `250000` | POST | 1 | 1 | 2026-11-28T14:03:02.146Z | https://x402.quantumatlas.xyz/trust/kya/verify-domain |

`payTo` on those rows, in the same order: `0xB684898D3f4437D93848456141445c66Aa322B13`, `0xb5a72bb9106975869165C380E52D157388346626`, `0xcdd03e4def16d1327295163580a67794a8b8fb9d`, `0x52Ab53912D37759B2ad364f22dD06B16714b6C06`, `0xD2bc1DaA83F64729BfB3f825e690F3fce13e1AA2`, `0x9b527Bc9D84B3bb7fDcf5C75C43AE6ea51286A24`, `0x9b527Bc9D84B3bb7fDcf5C75C43AE6ea51286A24`, `0x9b527Bc9D84B3bb7fDcf5C75C43AE6ea51286A24`.

## Fresh unpaid GETs

Fourteen URLs were fetched again with a raw GET and no redirect follow. Eight are the kya rows. Six are erc-8004 rows whose catalog `info.input.method` was GET. No POST was sent. `/platform/v2/x402/validate` was not called.

Header sizes are raw socket bytes. `value_len` is the header value after the colon and the following space. `line_len` is that header line including the trailing CRLF. `block` is the status line, the header lines, and the blank line that ends the headers.

| Status | Amount | Info | Schema | Value | Line | Block | Body | URL |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 405 |  |  |  |  |  | 362 | 31 | https://7mavs5vu7ggbhtxvbavdgs26qa0cbawg.lambda-url.us-east-1.on.aws/paid/kya-verify |
| 402 | 10000 | yes | yes | 2984 | 3004 | 3596 | 2 | https://kya-br-agents.marcelfons.workers.dev/v1/agents/:id/allowed |
| 403 |  |  |  |  |  | 2182 | 5448 | https://relay.imagiolabs.com/kya-check |
| 402 | 100000 | yes | yes | 5656 | 5676 | 5969 | 912 | https://kya.lonestaroracle.xyz/check |
| 402 | 9000 | yes | yes | 3516 | 3536 | 4222 | 1377 | https://agentrxi.com/v1/kya |
| 405 |  |  |  |  |  | 2486 | 282 | https://x402.quantumatlas.xyz/trust/kya/register |
| 405 |  |  |  |  |  | 2476 | 278 | https://x402.quantumatlas.xyz/trust/kya/verify |
| 405 |  |  |  |  |  | 2480 | 292 | https://x402.quantumatlas.xyz/trust/kya/verify-domain |
| 402 | 2006 | yes | yes | 3872 | 3892 | 4794 | 2756 | https://trust-agent.io/v1/reputation |
| 402 | 10001 | yes | yes | 4500 | 4520 | 5422 | 3071 | https://trust-agent.io/v1/registry/agents |
| 402 | 10000 | yes | yes | 5892 | 5912 | 6643 | 4816 | https://horizonpulse.dev/api/agent/identity |
| 402 | 10000 | yes | yes | 3712 | 3732 | 4065 | 4558 | https://scdo.com.au/api/x402/agent-trust |
| 402 | 10000 | yes | yes | 2016 | 2036 | 2344 | 3650 | https://api.moltrust.ch/guard/api/agent/detail/:address |
| 402 | 10000 | yes | yes | 6868 | 6888 | 7634 | 5149 | https://makememoneynomistakes.ai/api/v1/directory/changes |

On each of the 9 responses that were HTTP 402, `x402Version` was 2, `extensions.bazaar.info` and `schema` were objects, the decoded input method was GET, scheme was exact, network was `eip155:8453`, asset was `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, and the amount string matched the catalog amount string. Resource tag counts on those 9 were 5, 5, 6, 5, 5, 5, 5, 4, and 5 in the table order of the 402 rows.

The four HTTP 405 responses are the catalog POST routes. A GET is not the documented method, so the absence of a 402 on those GETs is not a missing bazaar document. The HTTP 403 response had no `payment-required` header. Body digests for all 14 are in the notes below.

- 405 `83c09ba9a8daedb136f90b17a294caa90ad471a016e430df6e229acb5a81e100` 31 bytes, catalog method POST, https://7mavs5vu7ggbhtxvbavdgs26qa0cbawg.lambda-url.us-east-1.on.aws/paid/kya-verify
- 402 `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a` 2 bytes, catalog method GET, https://kya-br-agents.marcelfons.workers.dev/v1/agents/:id/allowed
- 403 `3af9a9d50fedd28fc1029a6e9f8f3d8bd0fa71c16cb98dc164a1acb2be85ba89` 5448 bytes, catalog method GET, https://relay.imagiolabs.com/kya-check
- 402 `3978cd6ac25631fe6f3fd7c4ce920579aa1ce7d6646f52816f7d17666691d7bc` 912 bytes, catalog method GET, https://kya.lonestaroracle.xyz/check
- 402 `db7176334f69b1bf27750127ab5213cbfa43ef94d78acf7fc50a517ba102b452` 1377 bytes, catalog method GET, https://agentrxi.com/v1/kya
- 405 `a0b456f5c422d53a5efa4139fe3373a2f0b5ddb8c789277a67a9b38db328fe89` 282 bytes, catalog method POST, https://x402.quantumatlas.xyz/trust/kya/register
- 405 `9d0e155b70a78485091de6cd0330de0361f81826b4c813fe942babf2037e15d9` 278 bytes, catalog method POST, https://x402.quantumatlas.xyz/trust/kya/verify
- 405 `6b7dec5c6e5d8b8657135c357ee849dd55c3f4f597bfc2c32a349280287b3fde` 292 bytes, catalog method POST, https://x402.quantumatlas.xyz/trust/kya/verify-domain
- 402 `600011d3faa3090d6c8251ed261fa18f4e9f7cb80dfbd725172a467a4eae860d` 2756 bytes, catalog method GET, https://trust-agent.io/v1/reputation
- 402 `0dd317f5744ae283390b04034632b7ca14611208d8f98b9318aff80eb691df12` 3071 bytes, catalog method GET, https://trust-agent.io/v1/registry/agents
- 402 `4e253d61159cfb7de3db8073b9fd4dea3794e9ef2693c22148ae1c137d205275` 4816 bytes, catalog method GET, https://horizonpulse.dev/api/agent/identity
- 402 `fa9902af9317723557bf42f27ad4edee127a49da4a54e1a61dd8d39b505f52b5` 4558 bytes, catalog method GET, https://scdo.com.au/api/x402/agent-trust
- 402 `23c51ec3a47404e34b51e2357aa5adfd58ab45ba27643f7d6ea9663c6c574fc5` 3650 bytes, catalog method GET, https://api.moltrust.ch/guard/api/agent/detail/:address
- 402 `9a03b08eb63569d4d8bd704a6edbc53f9684c50341151ebd5742200e4a672b96` 5149 bytes, catalog method GET, https://makememoneynomistakes.ai/api/v1/directory/changes

## The 30 day sentence

`https://docs.cdp.coinbase.com/x402/seller/get-discovered.md`, HTTP 200, 16949 bytes, SHA-256 `933f03c281545f6501c35152089edad1da63286929f2707ac56f4cad4e50752b`, says:

> Resources that go 30 days without a settlement are removed from both the catalog and search results, so a listed route needs ongoing traffic to stay listed.

The same page says availability is separate: 30-day platform-measured availability of at least 99 percent, and that quality metrics are recomputed on a six-hour schedule. This run did not count settlements. It does not convert the sentence into a count of routes that have 0 settled calls.

`https://docs.cdp.coinbase.com/x402/buyer/discover-services.md`, HTTP 200, 6174 bytes, SHA-256 `600221a75d8b5c16a61d5b8cb7c53029f79ce0a37f4fb4015ef1bbc92a0530d2`, says each result's quality field reports its call count and unique payer count over the last 30 days, plus when it was last called.

## Pilot preview

Unpaid GET, no redirect follow:

- `https://neomorphic.io/api/lab/v1/attestation/preview`: HTTP 404, 12640 bytes, SHA-256 `7e402ef398b895a0393d20d103ff8e1c88aee32535ba078a764d425f9e679859`. HTML. The title text is No Record Found.
- `https://agents.samedaydesk.com/api/lab/v1/attestation/preview`: HTTP 404, 64 bytes, SHA-256 `2dbccca846503c93014d67078cb4ac5938feafee7e9d76525613bb57019c8b22`. Body: `{"error":"not_found","next":"/.well-known/x402","charged":false}`.
- `https://samedaydesk.com/api/lab/v1/attestation/preview`: HTTP 404, 21 bytes, SHA-256 `c8d3eae160a892e32837db3dcae515e843e5383fef52b8141940c8bcf8b6d59f`. Body: `{"error":"Not found"}`.

`https://neomorphic.io/lab/conformance-index/` returned HTTP 200, 20870 bytes, SHA-256 `363fdc5319770205e19af70c8a893cd9782a8f5054449710c654043c12346ad5`. The checker names that URL as optional reading. This packet did not edit that page.

A future preview that fits the standard can return a registration-shaped object: `type`, `name`, `description`, `services`, `registrations` with `agentId` and `agentRegistry`, and an optional `proofOfPayment` with `fromAddress`, `toAddress`, `chainId`, and `txHash`. The live 402s show the Bazaar challenge shape a client already has to read: `x402Version` 2, `scheme` exact, `network` eip155:8453, the asset address above, and `extensions.bazaar` info plus schema. Choosing an amount for a new route is outside this packet. Listing that route would also sit under the 30 day settlement sentence.

## What this run did not do

No POST. No payment. No call to `/platform/v2/x402/validate`. No `eth_call`. No agent-count query. No US dollar conversion. No X read. No use of the third address as a Validation Registry. No claim that `l30DaysTotalCalls` is a settled-call count.

