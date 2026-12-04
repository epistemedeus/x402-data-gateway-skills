# Agent trust receipt graph

posted: false

contact: contact@neomorphic.io

method: x-twitter-agentic-research v1.8, dual lane, three evidence tiers

generated_at: 2026-12-04T14:00:37Z

paid: false

settlement_receipts: 0

x_posts_used_as_counts: 0

output_dir: research/agent-trust-receipt-graph-20261204/

branch: research/agent-trust-receipt-graph-20261204

base: 1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a

## Method

Lane A, Validated Core, is a fact a fetched wire document or an on-chain read supports building now. Lane B, Open Possibilities, is a lab composition. A missing paid receipt does not drop a Lane B item. This run paid nothing and read zero settlement receipts.

Evidence tiers:

- Tier 1: a primary body this run fetched, with the HTTP status recorded here, or a JSON-RPC result this run received from a public endpoint.
- Tier 2: a reputable secondary body this run fetched, with the HTTP status recorded here.
- Tier 3: an inference, a limit, or a synthesis. The schema in section 10 is tier 3. The fields it cites are tier 1 only when a source in this file was fetched.

Redirects were not followed. A 301, 302, or 308 is that status. A later GET of Location is a separate fetch. Probe headers on HTTP GETs were `User-Agent: x402-trust-receipt-research/1.0 (unpaid GET; contact@neomorphic.io)`, `X-Pilot-QA: 1`, and `Accept-Encoding: identity`, over HTTP/1.1. No X post was read or written. No private key, credential, or customer row was read. Endpoint rows inside the live conformance index were not copied into this packet.

`cards.json` in this folder repeats each claim with `evidence_tier`, the fetched URL, the HTTP status, and an integration hook.

## 1. The ledger this graph couples to

The task names `pilot.attribution-event.v1`. That string is absent from the public measurement packet.

Fetched: `https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/b61fd02b16cae9d9495b5d8b68a2f5ccf826e90c/research/agentic-traffic-attribution-20261204/REPORT.md`

- HTTP 200, 47684 bytes, sha256 `5daf46cebabda55c15385d05fc4b8dc65431a6c2e60426b91169c7f976fb3ba7`
- `contains_pilot_attribution_event_v1`: false
- `contains_agentic_traffic_attribution_1`: true
- JSON schema mentions in that body: 1

The ledger id in that packet is `agentic-traffic-attribution/1`. Stages named there are `crawl`, `citation_gsc`, `discovery`, `quote_402`, `settlement`, and `ltv`. `journey_id` is a collector UUID. That packet's zero-PII defaults omit raw IP, a full User-Agent, a raw query, email, wallet, payer, and payTo. `is_receipt` is false on a 402 challenge. This graph packet does not edit that folder and does not add a stage.

`pilot.graph-signal.v1` therefore stores `ledger.schema` as `agentic-traffic-attribution/1` and records `requested_name_present: false` for `pilot.attribution-event.v1`.

## 2. ERC-8004 identity, reputation, and validation

### 2.1 Spec identity

Fetched primary text:

- `https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md` HTTP 200, 24470 bytes, sha256 `249dc3d96ad7bbe4afd25cacd14be942eb87751abcf1608bab19a610f3c3f8a9`
- `https://eips.ethereum.org/EIPS/eip-8004` HTTP 200, 74013 bytes, sha256 `8f293d534475249fab246624438a2650ce19e2d56b7706ae7977180463f70e17`

The raw ERC is status Draft, created 2025-08-13, and requires EIP-155, EIP-712, EIP-721, and EIP-1271. Identity is an ERC-721 with URI storage. `agentId` is the token id. `agentRegistry` is `{namespace}:{chainId}:{identityRegistry}`. `agentURI` is the token URI and must resolve to the registration file (`ipfs`, `https`, or `data:application/json;base64`). The registration type URL is `https://eips.ethereum.org/EIPS/eip-8004#registration-v1`.

Registration keys in the ERC example: `type`, `name`, `description`, `image`, `services` (each service has `name` and `endpoint`; `version` should be set), optional OASF `skills` and `domains`, `x402Support`, `active`, `registrations` (`agentId` and `agentRegistry` mandatory), and optional `supportedTrust`. The example `supportedTrust` values include `reputation`, `crypto-economic`, and `tee-attestation`. If `supportedTrust` is absent or empty, the ERC is discovery only. An optional domain proof is `https://{endpoint-domain}/.well-known/agent-registration.json` whose `registrations` list points back at the on-chain agent.

Identity functions: `register(string agentURI, MetadataEntry[])`, `register(string agentURI)`, `register()`, `setAgentURI`, `getMetadata`, `setMetadata`. The reserved metadata key `agentWallet` is set with `setAgentWallet` (EIP-712 or ERC-1271), read with `getAgentWallet`, and cleared with `unsetAgentWallet`. The wallet is cleared on transfer. Events: `MetadataSet`, `Registered`, `URIUpdated`.

### 2.2 Reputation and proofOfPayment

`ReputationRegistry` is initialized with `initialize(identityRegistry)` and exposes `getIdentityRegistry()`.

`giveFeedback(agentId, int128 value, uint8 valueDecimals, tag1, tag2, endpoint, feedbackURI, bytes32 feedbackHash)`:

- `valueDecimals` must be 0 through 18.
- The submitter must not be the owner or an approved operator.
- `tag1`, `tag2`, `endpoint`, `feedbackURI`, and `feedbackHash` are optional.
- `feedbackHash` is keccak256 of the `feedbackURI` content. For a content-addressed URI it may be `bytes32(0)`.
- Stored: `value`, `valueDecimals`, `tag1`, `tag2`, `isRevoked`, plus a 1-indexed per-client `feedbackIndex`.
- Emitted and not stored: `endpoint`, `feedbackURI`, `feedbackHash`.

Off-chain feedback must include `agentRegistry`, `agentId`, `clientAddress`, `createdAt`, `value`, and `valueDecimals`. Optional keys include `tag1`, `tag2`, `endpoint`, `mcp` (`tool`, `prompt`, `resource`), `a2a` (`skills`, `contextId`, `taskId`), `oasf` (`skills`, `domains`), and `proofOfPayment`.

The `proofOfPayment` example fields are `fromAddress`, `toAddress`, `chainId` as the string `"1"` (not CAIP-2), and `txHash`. A comment in the same ERC says that object can be an x402 proof of payment. The same ERC says payments are orthogonal and are not specified by the registry. This packet does not store `fromAddress`, `toAddress`, or any wallet. A public `txHash` is optional and only with `tx_stored: true`.

Reads: `getSummary` requires a non-empty `clientAddresses` array (the ERC notes Sybil resistance is the caller's job). `readFeedback`, `readAllFeedback` (`agentId` is the only mandatory argument; revoked rows are omitted by default), `getResponseCount`, `getClients`, `getLastIndex`. Writes besides feedback: `revokeFeedback`, `appendResponse`. Events: `NewFeedback`, `FeedbackRevoked`, `ResponseAppended`.

### 2.3 Validation is the third-party receipt

`validationRequest(validatorAddress, agentId, requestURI, requestHash)` must be called by the owner or operator. `requestHash` is keccak256 of the request payload.

`validationResponse(requestHash, uint8 response, responseURI, responseHash, tag)` must be called by the `validatorAddress` named in the request. Only `requestHash` and `response` are mandatory. `response` is 0 through 100. The same request hash can receive more than one response (progressive tags). Stored: `requestHash`, `validatorAddress`, `agentId`, `response`, `responseHash`, `lastUpdate`, `tag`. Reads: `getValidationStatus`, `getSummary` (count and average response), `getAgentValidations`, `getValidatorRequests`. Incentives and slashing are outside the registry.

A neutral verifier is the `validatorAddress`. It publishes `responseURI`. That URI is the live trust receipt. A buyer agent calls `getValidationStatus` or `getSummary` before it pays, then GETs `responseURI`. The seller does not need to copy the receipt body. The seller's registration file, agent card, or MCP `resource_link` points at the URI.

Fetched contracts README: `https://raw.githubusercontent.com/erc-8004/erc-8004-contracts/master/README.md` HTTP 200, 24943 bytes, sha256 `0fa22248188fc2455c0c7c5e31836f09a92cfeb34e27f61e778d1d9e276fb3cb`.

That README names:

- IdentityRegistry `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432`
- ReputationRegistry `0x8004BAa17C55a88189AE136b182e5fdA19dE9b63`

It says the same CREATE2 pair is on Ethereum mainnet and Base mainnet. It names a testnet pair: Identity `0x8004A818BFB912233c491871b3d84c89A494BD9e`, Reputation `0x8004B663056A597Dffe9eCcC1965A193B7388713`. The README contains zero occurrences of `0x8004Cc`. It warns that the Validation Registry portion is still under active update and discussion with the TEE community and will be revised later this year. It still lists `validationRequest`, `validationResponse`, and the four read functions. The normative spec file in that repo is `ERC8004SPEC.md`. The repo root at commit `b9e466c250744a7e06b13dff9d3c2844ed64f825` has no `LICENSE` file. A raw GET of `LICENSE` at that commit returned HTTP 404. This repo is not one of the 19 license-verified repos in section 6.

Adjacent EIP HTML pages were fetched and were not used as the field source for ERC-8004: EIP-8126 HTTP 200, 100209 bytes, sha256 `dcfa9d034c6865856fcb4c22135d6dae1e9123db38fc72eb3bf4605653e6ffe0`; EIP-8294 HTTP 200, 88313 bytes, sha256 `4606f4b919617c8ac5c255576fd522f65a7951176fdcf596dd453a2f127c8893`. No status line or field list from those two pages is claimed here.

### 2.4 On-chain state this run read

Public RPCs, no keys: `https://ethereum.publicnode.com` and `https://mainnet.base.org`. Selector `getIdentityRegistry()` is `0xbc4d861b` (keccak of the canonical signature). `name()` is `0x06fdde03`. `totalSupply()` is `0x18160ddd`.

All six proxies (identity, reputation, and `0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58` on chain id 1 and chain id 8453) returned `eth_getCode` of 130 bytes. The six code blobs share sha256 `e3b1c1b4c04b34f90557a867aaef6bf2d57c5674e7a9f24994ae498ffd0f6f85`.

EIP-1967 implementation slot `0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc`:

| proxy | chain ids | implementation |
| --- | --- | --- |
| `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` | 1 and 8453 | `0x7274e874ca62410a93bd8bf61c69d8045e399c02` |
| `0x8004BAa17C55a88189AE136b182e5fdA19dE9b63` | 1 and 8453 | `0x16e0fa7f7c56b9a767e34b192b51f921be31da34` |
| `0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58` | 1 and 8453 | `0xdb31f5d9167f8ebc8b30fbbf814c4d297c2d7f99` |

`name()` on the identity proxy returned the ABI string `AgentIdentity` on both chains. `totalSupply()` on the identity proxy reverted (`execution reverted`, data `0x`) on the calls this run made. This packet does not state an agent count.

`name()` reverted on the reputation proxy and on `0x8004Cc...`. `getIdentityRegistry()` on the reputation proxy and on `0x8004Cc...` returned `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` on both Ethereum and Base. That is the same initialize pattern the ERC specifies for a registry that stores the identity registry address. It does not, by itself, name the `0x8004Cc` contract.

Sourcify v2 `GET https://sourcify.dev/server/v2/contract/{chain}/{address}` HTTP 200. The small JSON has no contract name. `runtimeMatch` is `match`. `creationMatch` is null.

| chain | address | matchId | verifiedAt | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| 1 | identity | 15589831 | 2026-01-29T10:26:50Z | 187 | `10bdfda8644794f306dd4cfbb0e1aca5813b6fee6a016328c993f9424aa7d40a` |
| 1 | reputation | 15589832 | 2026-01-29T10:26:50Z | 187 | `54744d22129c05c3921a02a76c39a1997b8b93ccd45e901a9b7566b1f30da284` |
| 1 | `0x8004Cc...` | 15589833 | 2026-01-29T10:26:50Z | 187 | `3e62c6e7b5f5afda8e2c1d7fde3580b21780d22fd901d85a593090f39a1ae711` |
| 8453 | identity | 16514180 | 2026-02-03T11:14:29Z | 190 | `a543fe06fd57f919383bb6d52ef2353aff315a9e7b2270dd348427cf36ee0911` |
| 8453 | reputation | 16514181 | 2026-02-03T11:14:29Z | 190 | `85fe25cdb1fd7ee1c52e3d787c2f58ed8cee36dca370ab73f2bb04ffdbb3e79b` |
| 8453 | `0x8004Cc...` | 16514184 | 2026-02-03T11:14:29Z | 190 | `9b342ce1ad137f8ec0d4e801ec13372de58d7c73db8797d09269bf6d839132c2` |

Blockscout `GET https://eth.blockscout.com/api/v2/addresses/0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` HTTP 200, 1217 bytes, sha256 `4e91370fe99b51abc7a844020046af49ec3520d411ae85d2bfd07d265d521ee9`. Parsed fields: `name` `AgentIdentity`, `is_contract` true, `is_verified` true, `proxy_type` `eip1967`, implementation name `IdentityRegistryUpgradeable`, implementation `0x7274e874CA62410a93Bd8bf61c69d8045E399c02`.

The same API for the reputation proxy returned HTTP 500, 23 bytes, body `"Internal server error"`, sha256 `002daad979c11a92a893da4185124693c96b290f1162d89eb88e9bb48d125e24`. The same API for `0x8004Cc...` returned HTTP 500, 0 bytes. This run does not name the reputation or `0x8004Cc` implementation contracts from an explorer.

### 2.5 QuickNode label (tier 2)

Fetched: `https://erc-8004.quicknode.com/docs/contracts` HTTP 200, 203812 bytes, sha256 `15f7563111f9cfe8b88d691e3f819295c6d2147d3973cc8ca73b184706ffd0a1`.

The table headers are Chain, Identity Registry, Reputation Registry, Validation Registry, Identity deploy block. The first data row's address links, in that order, are:

- `https://etherscan.io/address/0x8004A169FB4a3325136EB29fA0ceB6D2e539a432`
- `https://etherscan.io/address/0x8004BAa17C55a88189AE136b182e5fdA19dE9b63`
- `https://etherscan.io/address/0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58`

The Validation Registry name for `0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58` is tier 2. The official contracts README fetched above does not publish that address. A buyer can still call `getIdentityRegistry()` on it, which this run did, and can treat a later `validationResponse` as a receipt only after the contract name is confirmed from a primary source. This run did not get that name from Sourcify or from a successful Blockscout read.

### 2.6 Solana is a port, not the ERC

ERC-8004 as fetched does not mention Solana.

Fetched README: `https://raw.githubusercontent.com/QuantuLabs/8004-solana/main/README.md` HTTP 200, 10283 bytes, sha256 `ad5f5149356211710c889de0cb79b73e4915a62d35c25c60206147c2f7d2f17c`.

Addresses named in that README:

- Devnet agent registry `8oo4J9tBB3Hna1jRQ3rWvJjojqM5DYTDJo5cejUuJy3C`
- Mainnet agent registry `8oo4dC4JvBLwy5tGgiH3WwK4B9PWxL9Z4XjA2jzkQMbQ`
- atom-engine mainnet `AToMw53aiPQ8j7iHVb4fGt6nzUNxUhcPc3tbPBZuzVVb`

The README says the validation module is archived for a future upgrade. It says `feedback_index` is a global per-agent 0-based counter, which is not the ERC's per-client 1-based index. It states an expected mainnet ELF hash as of 2026-03-04: `5aeae715714861fd43ac09d80bc51f70836b27a325a2c2131374121c6c05a5c8`. This run did not dump the ELF, so that hash match is unverified (tier 3 if asserted). The same README still has the roadmap checkbox for mainnet deployment unchecked.

`getAccountInfo` on mainnet (`https://api.mainnet-beta.solana.com`) for `8oo4dC4JvBLwy5tGgiH3WwK4B9PWxL9Z4XjA2jzkQMbQ`: HTTP 200, `executable` true, owner `BPFLoaderUpgradeab1e11111111111111111111111`, lamports 8651440, space 36, data length 36. That is the upgradeable-loader account, not the ELF.

Devnet program on the devnet RPC: `executable` true, lamports 1141440, space 36. The same devnet address queried on the mainnet RPC: `executable` false, owner the system program, lamports 3000000, space 0.

`https://doc.qnt.sh/agent-registry/8004-solana/` HTTP 200, 32768 bytes, sha256 `71bf9e6ad557434129a9cf1fa173b34f23e0dc4436d32619697e1d7412f4bb7e`. It was not used to add addresses beyond the README and the account reads.

`QuantuLabs/8004-atom` has a 2026 commit (`5c60f808c48c02f99ecb738c170db7c513fd689f`, 2026-03-04T11:16:16Z) and no root `LICENSE` (raw GET HTTP 404). It is not in the license set.

## 3. Cross-hop provenance with zero PII

### 3.1 RFC 9421 is not Web Bot Auth

`https://www.rfc-editor.org/rfc/rfc9421.txt` HTTP 200, 241160 bytes, sha256 `612655786bf4293bfc486e4177571467fbb3de6e6f0eea90cb74c346a34fdf3c`. That text contains zero occurrences of `Signature-Agent` and zero occurrences of `web-bot-auth`.

`https://www.rfc-editor.org/rfc/rfc9421` HTTP 301, 0 bytes, sha256 of the empty body `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, `Location: https://www.rfc-editor.org/info/rfc9421/`. That Location was not followed.

RFC 9421 is the signature primitive. It does not define an agent identity header.

### 3.2 Web Bot Auth draft-01

Current text fetched: `https://www.ietf.org/archive/id/draft-ietf-webbotauth-httpsig-protocol-01.txt` HTTP 200, 94987 bytes, sha256 `28d85996810063563cd3fd65611275b2b118d7dbc68d380bc51c24b180ba1193`.

Authors on that draft: Meunier (Cloudflare) and Major (Google). Date on the draft: 29 October 2026. Expires: 2 May 2027.

`https://www.ietf.org/archive/id/draft-ietf-webbotauth-httpsig-protocol-02.txt` HTTP 404, 77424 bytes, sha256 `a773549b412260a591a1392095f6bf29c4f3cbf441e801abccf6ada95111c273`. The unversioned datatracker HTML `https://datatracker.ietf.org/doc/draft-ietf-webbotauth-httpsig-protocol/` HTTP 200, 138337 bytes, sha256 `f05aa3533a2e858744984a4a37d0d464b4542d5e9a13b666909f526c17b673de`, lists revision `-01` only.

Normative points used here, from the `-01` text:

- `Signature-Agent` is an RFC 8941 Dictionary. Member values must be absolute `https` URIs. No parameters. Signers must send the dictionary. Verifiers may accept a legacy bare quoted string.
- `tag` must be `web-bot-auth`.
- `keyid` must be the base64url JWK SHA-256 thumbprint. RFC 7638 was not fetched this run.
- `created` and `expires` are required. `expires` should be no more than 24 hours after `created`.
- A signature that covers only `@authority` is replayable until `expires`. The body is not covered unless `Content-Digest` is sent and covered.
- Section 5.2.2: a request may contain more than one signature. A signer may cover another signer's signature members. That preserves evidence that another signer contributed on the same request. It is not an automatic two-hop referral.
- A verifier must not attribute a request to an unresolved `Signature-Agent` URL. Directories must not be followed across a redirect.
- The directory path is `/.well-known/http-message-signatures-directory`.

Cloudflare's page `https://developers.cloudflare.com/bots/reference/bot-verification/web-bot-auth/` HTTP 200, 157001 bytes, sha256 `bb06f8327f245e09678c1954b7f9a5b621f32d27e81e8a2dbccf0524cc91cad4` still documents the legacy quoted-string `Signature-Agent` and says it does not accept the dictionary form.

Google's page `https://developers.google.com/crawling/docs/crawlers-fetchers/web-bot-auth` HTTP 200, 72240 bytes, sha256 `d1a06e6ab623195d1151ec54f387ff5b88b1a4331e96a41122e340ffe43a67ee` says participating requests set `Signature-Agent` to `g="https://agent.bot.goog"` and tells the verifier to use the `Signature` and `Signature-Input` labels `g`. It also says to fall back to IP verification because not every request is signed. This graph packet does not store that IP.

A zero-PII hop stores the public `https` directory URL and a collector `hop_ref` UUID. It does not store the client IP, the full User-Agent, or the signature bytes (those bytes can be joined to logs that have IPs). `traceparent_stored` stays false for the same reason.

### 3.3 SEP-2127 does not use the path in the task title

Two primary bodies:

- `https://modelcontextprotocol.io/seps/2127-mcp-server-cards` HTTP 200, 235556 bytes, sha256 `86b5cbae3f2666517eb2dd657830a73a01a3e6143947abb075a30598fcb50591`
- Raw `https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/e1effa02221f6406a7ae04940df16801c9e16351/seps/2127-mcp-server-cards.md` HTTP 200, 17425 bytes, sha256 `b7691eee6daa21f0b556e48f83b73f9cc8e61e9ea2da17c1aaf3aa169b348461`

Status Final. Extensions Track. Created 2026-01-21. Extension id `io.modelcontextprotocol/server-card`. The recommended card location is `GET <streamable-http-url>/server-card`. The domain catalog is `/.well-known/ai-catalog.json`. The string `/.well-known/mcp/server-card.json` is not the current location.

Extension discovery text at commit `28db12c9b4a379489d46e49bf1bd4a991f05c9b7`: `https://raw.githubusercontent.com/modelcontextprotocol/ext-server-card/main/docs/discovery.md` HTTP 200, 13590 bytes, sha256 `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18`. A later GET of the same path pinned to `28db12c9b4a3` returned the same sha256. That file contains one occurrence of `/.well-known/mcp/server-card` and says a `.well-known` URI of that shape was considered and is not recommended, because well-known is for site-wide metadata.

Media type: `application/mcp-server-card+json`. Catalog entries have `identifier`, `type`, and exactly one of `url` or `data`. Clients should send `Accept: application/mcp-server-card+json`.

SEP-414 page `https://modelcontextprotocol.io/seps/414-request-meta` HTTP 200, 207351 bytes, sha256 `e7fb7116a5b2c15e924ae28d1299fbef3f4935fcde4b1df6ca210988c84d5083`. Status Final. `traceparent`, `tracestate`, and `baggage` are unprefixed keys in `params._meta`.

Tools spec `https://modelcontextprotocol.io/specification/2026-07-28/server/tools` HTTP 200, 511026 bytes, sha256 `015691f824692a6cb3f44271cfd5bee9de8be45fbe496941855afe8cfc0651ee`, dated 2026-07-28. A `resource_link` content block in the example has `type`, `uri`, `name`, `description`, and `mimeType`. A tool may return a URI the client can fetch. Resource links are not guaranteed to appear in `resources/list`. The embedded `resource` type includes the bytes. MCP has no protocol-level session. A handle is an ordinary string. The spec example uses `structuredContent.basket_id` and the model carries it forward. Servers should not mark passwords, API keys, tokens, or PII with `x-mcp-header`, because headers are visible to intermediaries.

### 3.4 A2A agent card

`https://a2a-protocol.org/latest/specification/` HTTP 200, 625404 bytes, sha256 `8ffd464d05af789eb2794711ab4fe4a7fdad8ec1595bd2b045da74bd2524b267`.

Servers must publish an Agent Card. The well-known URI is `https://{server_domain}/.well-known/agent-card.json`. The resource must return an AgentCard. Cards should not include sensitive credentials. Cards may be JWS-signed (JCS, RFC 8785; that RFC was not fetched). `supportedInterfaces` should list protocol combinations in preference order. Message and task `metadata` is a key-value map with string keys. Section 7.6: in-band credential exchange can pass credentials across a chain of A2A agents. Credentials should be bound to the originating agent, and sensitive credentials should be readable only by that agent. `TASK_STATE_AUTH_REQUIRED` is not itself authorization. `A2A-Version` is `Major.Minor`. `A2A-Extensions` is a comma-separated list of extension URIs.

Passing a referral across two hops by copying an opaque `hop_ref` into `metadata` is a tier 3 use of a tier 1 map. The spec does not define a referral header. This packet does not forward A2A credentials.

### 3.5 Visa TAP

Specifications HTML `https://developer.visa.com/docs/trusted-agent-protocol/trusted-agent-protocol-specifications` HTTP 200, 710898 bytes, sha256 `4a9fd08d5286fa8d677a1674cd1e31f3eae9b2ba44083614c92e207fb15231d4`. The page spells `RCF 9421` and says the protocol is aligned with web-bot-auth. Required `Signature-Input` fields on that page: `@authority`, `@path`, `created`, `keyid`, `expires`, `tag` (`agent-browser-auth` or `agent-payer-auth`), `alg`, `nonce`. The nonce should be the same across multiple signatures in one header. The verification text says created and expired timestamps should be within 8 minutes. The table field is `expires`. The verification bullet says `expired`. Missing any table field should block.

API markdown `https://developer.visa.com/api-reference/trusted-agent-protocol.md` HTTP 200, 27721 bytes, sha256 `580ab35d5000c96939d6b780ed637e46dd42d99cb32bf69bad9cc133dd4dde99`. Version 1. Host `sandbox.api.visa.com`. Merchant key CRUD under `/vmrs/v1/merchants/{merchantId}/keys/{keyId}`. That markdown does not contain the signature field table.

README `https://raw.githubusercontent.com/visa/trusted-agent-protocol/main/README.md` HTTP 200, 5752 bytes, sha256 `5f5fbaef32d575d1f83a0a2c8051338c37f7224cd6afd464d638b8f2863cada5`. It describes a local sample (ports 8000, 8001, 3001, 3002, 8501) and says signatures include timestamps, a session id, `keyid`, and an algorithm, and that query parameters can carry consumer identifiers, PARs, emails, and phone numbers. Those values are forbidden in `pilot.graph-signal.v1`. The Visa nonce is a session correlator. `nonce_stored` is false.

The default-branch commit is `16d59bdf3f8a542bc538d0962edbb80ea30a02af`, dated 2025-10-28T22:43:43Z. Raw `LICENSE.md` at that full SHA returned HTTP 200, 398 bytes, sha256 `cee4d635152396de86001f9c77f80142ec166c7a751c7f64c3bcae97ce7b91a5`. The first line begins `By using, downloading, or installing this code, you agree to the terms and condi`. API SPDX is `NOASSERTION`. This is not an OSI license grant and the commit is not in 2026, so the repo is outside the active set in section 6.

### 3.6 Mastercard Agent Pay was not readable

`https://www.mastercard.com/us/en/news-and-trends/stories/2025/agentic-commerce-framework.html` HTTP 403, 476 bytes, sha256 `caa6b8366c1ed932d654a7b83b33a32cbe26bb2abf677f3878904fe042203cde`.

`https://www.mastercard.com/global/en/business/artificial-intelligence/mastercard-agent-pay.html` HTTP 403, 470 bytes, sha256 `e7272a451f55293521be3156ad58a6c834a001e9bdd94465b903f17941a88551`.

`https://developer.mastercard.com/` and `https://developer.mastercard.com/agent-pay/documentation/` both HTTP 200, 3554 bytes, sha256 `cbc0092e94572ec07e0ab95662efe79b40350f4db440034817738034684e78f1`, title `Mastercard Developers`. That body is a shell. It is not a signature spec. This run does not state Agent Pay header names, tag values, or DTVC fields. `Mastercard/developers-agent-toolkit` is in the license table as an MIT repo with a 2026 commit. Its README was not fetched, so no toolkit behavior is claimed.

### 3.7 Skyfire KYA: pairwise subject, and IPs that must not be stored

Normative text: `https://www.ietf.org/archive/id/draft-skyfire-oauth-kyapay-token-04.txt` HTTP 200, 103275 bytes, sha256 `50c571133570cf2dd479e81157a243a96016486b42ba6513f6ee44bfddb21026`. Authors Agarwal (Skyfire Systems Inc.) and Jones. Date 16 November 2026. Expires 20 May 2027. `typ` is `kya+jwt`.

Datatracker HTML `https://datatracker.ietf.org/doc/html/draft-skyfire-oauth-kyapay-token` HTTP 200, 256762 bytes, sha256 `e475c562c7c3b4f74ac937f78abce1b1b8f7f581a19b4d9655265310b488f75e`.

Common claims include `iss`, `sub`, `aud`, `iat`, `jti`, `exp`, `tdm`, `ori`, `env`, `tsi`, `itg`, and `cnf`. `sub` must be pairwise, must not be or reveal a directly identifying attribute, and must not be linkable across targets without the issuer. `hid` (human), `apd` (platform), and `aid` (agent) are required. `aid.id` follows the same pairwise rule. `aid.creation_ip` is optional and the draft says it is personal data and must not be treated as sufficient for access control. `aid.source_ips` is optional and holds public IPs, ranges, or DNS names the agent will use.

The informative example also contains email, phone number, organization name, and example IPs. Those example values are not copied here.

Secondary pages fetched and not used to override the IETF text:

- `https://kyapay.org/specifications/kya-claims` HTTP 200, 69624 bytes, sha256 `914a686ce947904b3c6ca2a82f74e1112f51293d7e28c76bbe5a28e3394b59ae`
- `https://docs.skyfire.xyz/docs/verify-and-extract-data-from-tokens` HTTP 200, 207826 bytes, sha256 `bc520e6fa56fcf0d602140043553e099f6231d71b2f5feb95835c16165a1492d`
- `https://kyapay.org/specifications/validation-and-claim-extraction` HTTP 200, 81691 bytes, sha256 `c4915b6550ca883d56ce837766ba2a9bf376f854114541b85339e2b7067c301e`
- `https://docs.skyfire.xyz/docs/kya-token` HTTP 200, 169643 bytes, sha256 `4e00f4b4d620d16e3e45498463a5e9a27af062767d1456f155c72c41c80a4150`

`pilot.graph-signal.v1` does not store `creation_ip`, `source_ips`, `hid`, `sub`, email, phone, or wallets. A KYA token is not a hop carrier.

### 3.8 OpenTelemetry propagation, and what not to copy

`https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/mcp.md` HTTP 200, 113764 bytes, sha256 `063f68c0894de4fbc3bfbfba05ec3f6d9e0095e19d6df5c61f86a4b86cb2c2a1`. Instrumentations should inject configured propagators into `params._meta`. Keys `traceparent`, `tracestate`, and `baggage` should be unprefixed, citing SEP-414. The baggage example on that page includes `userId`. This packet does not use `userId`.

`https://www.w3.org/TR/baggage/` HTTP 200, 55059 bytes, sha256 `ff08151d54f98654d94a9ea9339685dde7edda9b3fd1071ada3ce999ba5e9356`. Baggage may carry sensitive information. Systems must assess the risk and may remove sensitive fields before propagating.

`https://www.w3.org/TR/trace-context/` HTTP 200, 100612 bytes, sha256 `9e7228d2a91c5aa4bef6e7f610366a2000274ee51699053e10c8ac3f0b8965be`.

Allowed baggage keys in this profile are `hop` and `ref` only. `hop` is `0`, `1`, or `2`. `ref` is the `hop_ref` UUID. `traceparent_present` may be true. `traceparent` itself is not stored.

### 3.9 Two hops, tier 3 composition of the tier 1 carriers

This is a design, not a behavior observed on a live agent chain. This run sent no agent-to-agent call.

- Hop 0 mints `hop_ref` as a UUID. It is not a hash of an IP, email, wallet, or query.
- Each hop signs its own HTTP request with Web Bot Auth (`tag` `web-bot-auth`) or, where the Visa table applies, with `agent-browser-auth` or `agent-payer-auth`. The stored identity is the public `https` directory URL. The client IP is not stored. The Visa nonce is not stored.
- If hop 0 and hop 1 both sign one request, hop 1 may cover hop 0's signature members as draft `-01` section 5.2.2 allows. That is one-request multi-signer evidence.
- Across a process boundary, hop 1 copies only `hop` and `ref` into MCP `params._meta` baggage, or the same two keys into A2A message `metadata`. It does not forward a KYA token, `creation_ip`, `source_ips`, or an A2A credential.
- Hop 1 may also return an MCP `resource_link` whose `uri` is the verifier `https` receipt (`responseURI` or the live conformance index). Hop 2 fetches that URL. The link is not assumed to be in `resources/list`.
- Hop 2 repeats the same allowlist. `hop` stops at 2 in this schema so a longer chain is a new signal, not a silent extension.

## 4. Lockfiles, rules, and embedded receipts

### 4.1 skills.sh does not document the lockfile

`https://skills.sh/` HTTP 308, 15 bytes, sha256 `7c040f8633b8823d72ed63da9b3b2dfe9846e912c66a64c9433ec9c4815d76c2`, `Location: https://www.skills.sh/`.

`https://www.skills.sh/` HTTP 200, 914839 bytes, sha256 `e7a8c7ffab3a765bc162664e724adaa3cd4aed2014904d88c97aefb913827b5e`. That HTML contains 0 occurrences of `skills-lock` and 0 occurrences of `computedHash`.

The lockfile mechanics are in `vercel-labs/skills` at commit `71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862`:

`https://raw.githubusercontent.com/vercel-labs/skills/71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862/README.md` HTTP 200, 8405 bytes, sha256 `a0239a7246a211c5890db227b5f1306a00fae07296c0682b8c091490c6e0d09b`.

Project file `skills-lock.json`, version 2. `computedHash` is SHA-256 over the installed files under `.agents/skills/<name>`:

- Exclude `metadata.json`, `.git`, `__pycache__`, and `__pypackages__`.
- Normalize CRLF to LF for text.
- Sort paths by UTF-8 bytes.
- Feed path, NUL, decimal length, NUL, content.

The empty-folder hash is the empty SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. The README test vector `SKILL.md` = `# hi\n` hashes to `93c36952d8843b33e68ae970ebabcc03e1687c9bb0dd1ecaf357060318952f55`. The two-file vector hashes to `b22c4d22aa319d2924312fa18fcbfedc88fa89c74dbd8f298c683e1caf7b7f24`. Git entries record a commit. `install` and `sync --frozen-lockfile` fetch that commit, not the branch tip. `skills update` moves the commit forward. Version 1 locks upgrade locally. Unknown entries get an empty hash and a frozen install fails until the files are re-fetched.

`src/skill-lock.ts` at that SHA returned HTTP 404. This run did not fetch a global `~/.agents/.skill-lock.json` version 3 document. No such schema is claimed.

`docs/agents.md` at the same commit: HTTP 200, 9571 bytes, sha256 `4f8a95fe07798086fd387113aac167e357c000270f9c285e37545aa5c178484a`. The Cursor row says project skills live in `.agents/skills/` and global skills live in `~/.cursor/skills/`. That file contains one occurrence of the string `.cursor` and zero occurrences of `AGENTS.md`. It links `https://cursor.com/docs/context/skills`, which was not fetched as its own GET.

### 4.2 ClawHub lock path, not a fetched JSON schema

`https://docs.openclaw.ai/clawhub/cli` HTTP 200, 440152 bytes, sha256 `81b40dcfd1aede7319fba86bbf7d089a03f7718066e354a9ae90bf2f5fdd9022`.

Pinned raw `https://raw.githubusercontent.com/openclaw/clawhub/eadedbffca484d2a9efba7753a2cb3d8c51d3a65/docs/cli.md` HTTP 200, 46004 bytes, sha256 `eab5e5c22575338808fb7d181f61f650d573a180ab8ad212317aa2f886bfa31d`.

From that CLI document: `install @owner/slug` resolves latest, downloads a zip via `/api/v1/download`, extracts to `<workdir>/<dir>/<slug>`, and writes `<workdir>/.clawhub/lock.json` (legacy `.clawdhub`) plus `<skill>/.clawhub/origin.json`. `pin` and `unpin` exist. `update` computes a fingerprint and refuses a mismatch unless `--force`. Pinned skills are never force-updated. `update --all` skips pinned slugs. `uninstall` deletes the lock entry and does not send uninstall telemetry.

`https://docs.openclaw.ai/clawhub/skill-format` HTTP 200, 277802 bytes, sha256 `26eb186f89fd7ad6c75620aaa84a3f83f3315ffdece101bf41d6c92d026b31a7`. A GitHub code search for `LockfileSchema` returned HTTP 429 and was not retried. Field names such as `installedAt`, `ownerHandle`, `sourceRef`, `sourceKind`, `pinned`, `pinReason`, and `trustLabel` are not claimed. The tier 1 fact is the path and the pin/update behavior.

### 4.3 AGENTS.md and Cursor rules

`https://agents.md/` HTTP 200, 81690 bytes, sha256 `396050f5386c4a5d859399b2a29802ec2d7466baabf15891a8e361d5ac870f64`. The meta description says AGENTS.md is a simple, open format for guiding coding agents, used by over 60k open-source projects. This run did not count repositories. The 60k figure is the page's claim (tier 1 as a claim of that page, not as a census).

`agentsmd/agents.md` README at `d001185d792eb6402a58e4cbef1c228b309ec25d`: HTTP 200, 2015 bytes, sha256 `60ec51c226560aaf2c49a0b8a2452c8cf24459c37a816764979dc917076c7afb`. The minimal example is markdown sections. The format is a predictable markdown file, not a JSON schema. The README example contains a typographic dash. That character is not copied here.

`https://cursor.com/docs/rules` HTTP 308, 15 bytes, sha256 `7c040f8633b8823d72ed63da9b3b2dfe9846e912c66a64c9433ec9c4815d76c2`, `Location: https://docs.grok.com/build/agents-window/rules`.

`https://cursor.com/docs/context/rules` HTTP 308, 15 bytes, same body hash, same Location.

`https://cursor.com/llms.txt` HTTP 308, 15 bytes, same body hash, `Location: https://docs.grok.com/llms.txt`. That Location was not fetched.

`https://docs.grok.com/build/agents-window/rules` HTTP 200, 405425 bytes, sha256 `2e353c40b52e0d825410d202cda073fad8d273b536b7aad8b0622741a39de91e`. Visible text in that body includes: "Project rules live in .cursor/rules as .mdc files and are version-controlled." The same body says "Grok Build supports four types of rules" and names Project Rules stored in `.cursor/rules`, User Rules, and Team Rules. It also says the page covers the Agents Window and, for the Terminal UI, see AGENTS.md. This repo has no `.cursor/rules` files. This run does not invent `.mdc` frontmatter keys beyond the sentence above.

Skills install paths (`.agents/skills/`, `~/.cursor/skills/`) and project rules (`.cursor/rules/*.mdc`) are different directories.

### 4.4 Static badge versus a live receipt a seller can pull

Raw badge at `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`: `https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a/conformance-index/badges/index.json` HTTP 200, 118 bytes, sha256 `3b8c4799c5d5fa16f2df22c7e7a406fbcf6b8b2a4d1953bd61896bd05380647c`.

```json
{
  "schemaVersion": 1,
  "label": "agent conformance",
  "message": "50 pass, 95 warn, 109 fail",
  "color": "red"
}
```

That is a shields-style snapshot in git. It is not a live pull.

Live index: `https://api.neomorphic.io/api/lab/v1/conformance-index` HTTP 200, 28254 bytes, sha256 `427ba79595a98b4c1e6d778906a242cf7cb8a0293744e8b4d0a892d00375b297`, content type `application/json`.

Parsed top-level facts: `schema` `neomorphic.lab.conformance-index.v1`, `artifact` `2026-12-03-v4`, `generatedAt` `2026-12-03T08:46:20Z`. Totals: measured 386, pass 117, warn 112, fail 157, unmeasured 0. `byProtocol` keys include `x402`, `mcp`, `a2a`, and `storefront`. `entries` is a list. Entry field names and endpoint URLs are not copied.

The git badge totals (50 pass, 95 warn, 109 fail) do not match the live totals. A seller who copies the git JSON publishes a stale count.

Seller pull, tier 3 on top of those two tier 1 documents: the seller's endpoint returns a link, not a copy. The link is the ERC-8004 `responseURI`, an agent-card or server-card URL, an MCP `resource_link` URI, or `https://api.neomorphic.io/api/lab/v1/conformance-index`. This run did not find a per-host live receipt URL that sellers already embed. Embedding is a proposal.

## 5. How a buyer queries before paying

Lane A path, using only fields fetched above:

1. Resolve the agent. ERC-8004: read `agentURI`, then the registration file. A2A: `GET /.well-known/agent-card.json`. MCP: `GET <streamable-http-url>/server-card` or a catalog entry in `/.well-known/ai-catalog.json`. Do not request `/.well-known/mcp/server-card.json`.
2. If the registration `supportedTrust` is empty, the ERC says the record is discovery only. Do not treat it as a validation.
3. Read validation. Call `getValidationStatus(requestHash)` or `getSummary` on a registry the buyer has named from a primary source. On Ethereum and Base, identity and reputation addresses in the contracts README match the proxies this run read. The `0x8004Cc` address is a QuickNode label plus an on-chain `getIdentityRegistry()` result, not a README address.
4. GET `responseURI` over HTTPS. That body is the receipt. Record a graph signal with `node.kind` `validation_response` and `ledger.stage` `discovery`, joined by `journey_id`.
5. Pay only after that read. A later `quote_402` or `settlement` stage on the same `journey_id` is the measurement backlink. This run observed zero receipts, so no settlement is attached.

The verifier publishes by calling `validationResponse` with `response` in 0 through 100, a `tag` such as `conformance`, and a `responseURI` it hosts. The verifier does not put `fromAddress` or `toAddress` in the receipt.

## 6. Repository audit

`gh api repos/{owner}/{repo}` plus a raw GET of `LICENSE` at the default-branch commit SHA, redirects not followed. Active means the commit date starts with `2026` and the raw license GET is HTTP 200. 22 repos were inspected. 19 qualify. Star counts are the API `stargazers_count` at fetch time. API SPDX `NOASSERTION` is not upgraded because a file contains the words Apache License. The fetched license path is `LICENSE` except for `ethereum/ERCs` (`LICENSE.md`), `Agent-Card/ai-catalog` (`LICENSE.md`), and `agntcy/oasf` (`LICENSE.md`). `visa/trusted-agent-protocol`, which is outside this table, also uses `LICENSE.md`.

| repo | stars | commit date | sha | API SPDX | license HTTP | bytes | kind | license sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ethereum/ERCs | 780 | 2026-12-04T10:50:12Z | 66b0eef7400a | CC0-1.0 | 200 | 7048 | CC0-text | `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499` |
| QuantuLabs/8004-solana | 13 | 2026-09-10T16:19:21Z | 6b344c9c7187 | MIT | 200 | 1072 | MIT-text | `7e04695c76c8a10b9fc14cd16910cf90b6825236a0d85dc5a012803a656fce6a` |
| modelcontextprotocol/modelcontextprotocol | 9838 | 2026-12-03T17:43:05Z | e1effa02221f | NOASSERTION | 200 | 12227 | transition text | `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a` |
| modelcontextprotocol/ext-server-card | 26 | 2026-11-19T00:11:33Z | 28db12c9b4a3 | Apache-2.0 | 200 | 11357 | Apache-2.0-text | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| a2aproject/A2A | 26821 | 2026-12-04T06:48:10Z | 33e0c1a62d5d | Apache-2.0 | 200 | 11358 | Apache-2.0-text | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| cloudflare/web-bot-auth | 194 | 2026-12-02T15:41:27Z | 6762be269d52 | Apache-2.0 | 200 | 11346 | Apache-2.0-text | `c442cd87211d2bab6c01bce90efc4e8509db3dc712eebf377e44e47f4e1ffded` |
| open-telemetry/semantic-conventions | 702 | 2026-12-04T05:27:47Z | c5d086c70a51 | Apache-2.0 | 200 | 11357 | Apache-2.0-text | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| open-telemetry/semantic-conventions-genai | 583 | 2026-12-04T04:40:52Z | 8fbc6e78211c | Apache-2.0 | 200 | 11357 | Apache-2.0-text | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| vercel-labs/skills | 42313 | 2026-12-04T03:27:36Z | 71e158fd4abf | MIT | 200 | 1069 | MIT-text | `661142e53c313d2bb5e1b055f5c0a39001450ff1b5e27b89dc4bc7de9a6352ca` |
| openclaw/clawhub | 9573 | 2026-12-04T02:31:20Z | eadedbffca48 | MIT | 200 | 1074 | MIT-text | `14293556b79940745123d0160c71d27ed0e9fe9b8a848093f3ed78f4853caafe` |
| x402-foundation/x402 | 6848 | 2026-12-04T13:29:12Z | ab40a491a32d | Apache-2.0 | 200 | 11324 | Apache-2.0-text | `50e6751797c50dedd75ef1b8a0d9e42f5f8472e9fbce91f34718e9f97b0c780a` |
| Mastercard/developers-agent-toolkit | 60 | 2026-10-01T00:52:35Z | 2c6781ce476a | MIT | 200 | 1067 | MIT-text | `3cbce2f90e6111b033e07ccf5b34dbc58addd06e8a151526a509e6b98062f45b` |
| modelcontextprotocol/python-sdk | 25055 | 2026-11-05T10:45:39Z | 77001c96f950 | MIT | 200 | 1071 | MIT-text | `5e13dbbc1d120fc2a03cecde7c91424ae2d7de11b63d58ded2f4431e261ee50d` |
| open-telemetry/opentelemetry-specification | 4413 | 2026-12-03T16:46:28Z | 4e6e200fe911 | Apache-2.0 | 200 | 11357 | Apache-2.0-text | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| agentsmd/agents.md | 25853 | 2026-09-10T18:46:16Z | d001185d792e | MIT | 200 | 1063 | MIT-text | `13df7812ca53ecaae1cb4a868844bb598373047ae1d580e4debfbef1dd5b6915` |
| Agent-Card/ai-catalog | 253 | 2026-11-26T19:47:52Z | 08692c41e676 | NOASSERTION | 200 | 1616 | first line `# Licensing` | `cf0a4c5523a74f989780b3ebb84372bc7d6343a9baef68175c3bca2bb1c5dc97` |
| agntcy/oasf | 348 | 2026-12-02T14:22:52Z | 5d51995762fc | Apache-2.0 | 200 | 9801 | Apache-2.0-text | `94b4e826a54f5e12ac1b1df992642cdde5e2aac2027333588dec11ebcb367910` |
| modelcontextprotocol/typescript-sdk | 13865 | 2026-11-18T17:31:43Z | 5ee54ee30ddc | NOASSERTION | 200 | 12227 | transition text | `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a` |
| open-telemetry/opentelemetry-js | 3550 | 2026-12-03T22:55:03Z | e560e902af83 | Apache-2.0 | 200 | 11357 | Apache-2.0-text | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |

Commit SHAs in the table are the first 12 hex characters. Full SHAs:

- ethereum/ERCs `66b0eef7400a23f98a644a89de34e36c247e1a1c` branch `master`
- QuantuLabs/8004-solana `6b344c9c71871daa35f649a6260e180be33c6810`
- modelcontextprotocol/modelcontextprotocol `e1effa02221f6406a7ae04940df16801c9e16351`
- modelcontextprotocol/ext-server-card `28db12c9b4a379489d46e49bf1bd4a991f05c9b7`
- a2aproject/A2A `33e0c1a62d5d660673b98b73e6ec81ddd73e287d`
- cloudflare/web-bot-auth `6762be269d528d9342c6bdd12667fe967c10f8ae`
- open-telemetry/semantic-conventions `c5d086c70a51511cc290d562e1fb884a4cad9696`
- open-telemetry/semantic-conventions-genai `8fbc6e78211c971c52dc14057eb195eeb33b24f1`
- vercel-labs/skills `71e158fd4abf3aa2f1c9d51d06e83d74a1cfa862`
- openclaw/clawhub `eadedbffca484d2a9efba7753a2cb3d8c51d3a65`
- x402-foundation/x402 `ab40a491a32de8378f86017e680190c52ebb6bfb`
- Mastercard/developers-agent-toolkit `2c6781ce476a222faf93862a735ced7777aa02ae`
- modelcontextprotocol/python-sdk `77001c96f9507be0f4d009b83210a384a5e08bda`
- open-telemetry/opentelemetry-specification `4e6e200fe911984d81c8fa15b12b06a83d631e93`
- agentsmd/agents.md `d001185d792eb6402a58e4cbef1c228b309ec25d`
- Agent-Card/ai-catalog `08692c41e6760d8e57279c98315079c6b4c369d6`
- agntcy/oasf `5d51995762fcb56d14360e3ea80a06fbeb31869b`
- modelcontextprotocol/typescript-sdk `5ee54ee30ddc00a914a3d981880f87fdce0e6246`
- open-telemetry/opentelemetry-js `e560e902af83c2a240461818e241199546d14a6b`

The two MCP spec and TypeScript SDK license files share sha256 `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a`. Their first line begins `The MCP project is undergoing a licensing transition from the MIT License to the`. API SPDX stays `NOASSERTION`.

`Agent-Card/ai-catalog` first line is `# Licensing`. A string scan of that file found the phrase Apache License. API SPDX stays `NOASSERTION`.

`x402-foundation/x402` is in the set because the license and the 2026 commit were fetched. This run did not read that repo's protocol README, so no x402 wire field is claimed from it. The only x402 payment note in this packet is the ERC-8004 comment that `proofOfPayment` can carry an x402 payment, plus the ERC's statement that payments are orthogonal.

Not counted:

- `erc-8004/erc-8004-contracts`, stars 244, commit `b9e466c250744a7e06b13dff9d3c2844ed64f825` at 2026-08-15T16:26:49Z, raw `LICENSE` HTTP 404.
- `QuantuLabs/8004-atom`, stars 1, commit `5c60f808c48c02f99ecb738c170db7c513fd689f` at 2026-03-04T11:16:16Z, raw `LICENSE` HTTP 404.
- `visa/trusted-agent-protocol`, stars 228, commit date 2025-10-28, license body is a custom agreement (section 3.5).

## 7. Schema pilot.graph-signal.v1

Tier 3. No graph signal was observed on a wire this run. Example UUIDs below are placeholders, not events. The live conformance URL in the example is a URL this run fetched.

### 7.1 Required keys

| key | rule |
| --- | --- |
| `schema` | const `pilot.graph-signal.v1` |
| `pii_profile` | const `none` |
| `signal_id` | UUID minted by the collector. Not a hash of an IP, email, wallet, query, or User-Agent. |
| `occurred_at` | RFC3339 UTC |
| `direction` | `ledger_to_graph` or `graph_to_ledger` |
| `ledger.schema` | const `agentic-traffic-attribution/1` |
| `ledger.requested_name` | const `pilot.attribution-event.v1` |
| `ledger.requested_name_present` | const `false` until a fetched document contains that string |
| `ledger.source.commit` | `b61fd02b16cae9d9495b5d8b68a2f5ccf826e90c` for the packet fetched here |
| `ledger.journey_id` | UUID from the ledger event |
| `ledger.stage` | one of `crawl`, `citation_gsc`, `discovery`, `quote_402`, `settlement`, `ltv` |
| `node.kind` | one of `erc8004_agent`, `a2a_card`, `mcp_server_card`, `validation_response`, `conformance_badge`, `signature_agent`, `skill_lock` |
| `node.addresses_stored` | const `false` |
| `node.tx_stored` | boolean, default `false` |
| `propagation.carrier` | `mcp_meta`, `a2a_metadata`, `http_baggage`, `signature_agent`, `resource_link`, or `none` |
| `propagation.hop` | integer 0, 1, or 2 |
| `propagation.hop_ref` | UUID, same minting rule as `signal_id` |
| `propagation.traceparent_stored` | const `false` |
| `propagation.baggage_keys` | const `["hop", "ref"]` when carrier is `mcp_meta` or `http_baggage`, else `[]` |

### 7.2 Optional public identifiers

- `node.chain_id` and `node.registry` (the identity registry address the buyer actually called).
- `node.agent_id` as a decimal string. This run did not read a token id. Leave it null until a call returns one.
- `node.response` integer 0 through 100, `node.response_uri` an `https` URL, `node.tag`, `node.request_hash` a `0x` bytes32.
- `node.card_url` for an A2A card or an MCP server card.
- `node.repo`, `node.commit`, and `node.computed_hash` for a skill lock. `computed_hash` is the skills.sh version 2 hash, or the ClawHub fingerprint once that schema is fetched. Do not invent the ClawHub field.
- `node.signature_agent_uri` an absolute `https` URI, no parameters.
- `resource.url` as scheme, host, and path only. Query and fragment are stripped. `resource.url_stored` is true only in that form.

`node.tx_hash` is allowed only when `node.tx_stored` is true, and only as the public transaction hash. `proofOfPayment.fromAddress` and `toAddress` are not copied.

### 7.3 Forbidden keys

Any occurrence fails the profile: `ip`, `email`, `phone`, `wallet`, `payer`, `payTo`, `fromAddress`, `toAddress`, `source_ips`, `creation_ip`, `user_agent`, `raw_query`, `kya_sub`, `kya_hid`, `traceparent`, `nonce`, `userId`.

Also forbidden: a raw KYA JWT, an A2A credential, a Visa consumer identifier, a PAR, and the body of a feedback file.

### 7.4 Example

```json
{
  "schema": "pilot.graph-signal.v1",
  "pii_profile": "none",
  "signal_id": "00000000-0000-4000-8000-000000000001",
  "occurred_at": "2026-12-04T14:00:37Z",
  "direction": "graph_to_ledger",
  "ledger": {
    "schema": "agentic-traffic-attribution/1",
    "requested_name": "pilot.attribution-event.v1",
    "requested_name_present": false,
    "source": {
      "repo": "epistemedeus/x402-data-gateway-skills",
      "commit": "b61fd02b16cae9d9495b5d8b68a2f5ccf826e90c",
      "path": "research/agentic-traffic-attribution-20261204/REPORT.md"
    },
    "journey_id": "00000000-0000-4000-8000-000000000002",
    "stage": "discovery"
  },
  "node": {
    "kind": "conformance_badge",
    "response_uri": "https://api.neomorphic.io/api/lab/v1/conformance-index",
    "tag": "conformance",
    "addresses_stored": false,
    "tx_stored": false
  },
  "propagation": {
    "carrier": "resource_link",
    "hop": 1,
    "hop_ref": "00000000-0000-4000-8000-000000000003",
    "traceparent_present": false,
    "traceparent_stored": false,
    "baggage_keys": []
  },
  "resource": {
    "url": "https://api.neomorphic.io/api/lab/v1/conformance-index",
    "url_stored": true
  }
}
```

### 7.5 Bidirectional join

`graph_to_ledger`: a public node was queried. The signal stores that node's public id and the ledger `journey_id` plus `stage` of the query. The backlink lives on the signal because the fetched ledger schema has `journey_id` and no graph field.

`ledger_to_graph`: a later stage of the same `journey_id` (`quote_402`, then `settlement` only when a receipt exists) names the same `signal_id`.

Proposed optional field on a future ledger revision, specified here and not patched into the other research folder: `graph_signal_id`, a UUID equal to `signal_id`. Until that field exists, the join key is `journey_id` stored on the graph signal.

## 8. Closed flywheel

Tier 3. The carriers are tier 1. The loop was not executed.

1. A verifier calls `validationResponse` with an `https` `responseURI` it hosts, or it publishes the live conformance index. The git badge stays a snapshot.
2. A seller does not copy the JSON. The seller's registration `services` entry, `/.well-known/agent-registration.json`, A2A card, MCP server card, or `resource_link` points at that URL.
3. A buyer reads the link before paying. The collector writes `pilot.graph-signal.v1` with `direction` `graph_to_ledger`, `stage` `discovery`, and the same `journey_id` the measurement ledger uses.
4. If that journey later quotes or settles, a second signal with `direction` `ledger_to_graph` attaches. No payer, payTo, IP, or wallet is added.
5. The next buyer sees the same public node. The only new fact is another opaque `journey_id`, not an identity.
6. A skill lockfile pins the commit whose instructions tell the next agent to query the same URL. `skills-lock.json` version 2 does this with `computedHash` and a git commit. ClawHub does the path and pin half. Its JSON field list was not fetched.
7. `AGENTS.md` and `.cursor/rules/*.mdc` can name the same URL in instructions that ride along with the locked skill. They are markdown and `.mdc` files, not signatures. They propagate the instruction. They do not prove the agent obeyed it. The proof, when it exists, is the validation `response` plus the graph signal.

That is the compounding loop: measurement (`journey_id`) and the public node (receipt URL or registry id) are one join, and each new seller link or locked skill increases how often buyer agents hit the same node, without a shared PII store.

## 9. Limits

- `pilot.attribution-event.v1` was not found. Coupling uses `agentic-traffic-attribution/1`.
- `totalSupply()` reverted. No agent census.
- `0x8004Cc8439f36fd5F9F049D9fF86523Df6dAAB58` is not in the fetched contracts README. QuickNode labels it Validation Registry (tier 2). On-chain, `getIdentityRegistry()` returns the identity proxy (tier 1). No explorer name was retrieved for its implementation.
- The contracts README says the validation text will be revised. Treat validation field names from the ERC as draft.
- Solana mainnet program account is executable. The README roadmap item for mainnet deployment is still unchecked. The ELF hash was not recomputed.
- `/.well-known/mcp/server-card.json` is not the current SEP-2127 location.
- RFC 9421 does not define `Signature-Agent`. Draft `-02` returned HTTP 404. Cloudflare still documents the quoted-string form.
- Mastercard Agent Pay signature fields were not fetched.
- KYA `creation_ip` is personal data in the draft. It is forbidden here.
- The OTel baggage example contains `userId`. It is forbidden here.
- ClawHub `LockfileSchema` was not fetched (code search HTTP 429).
- A global skills lock version 3 was not fetched.
- Cursor product docs at `cursor.com` returned 308 to `docs.grok.com`. The rules sentence above is from that 200 body.
- Two-hop referral, the seller-pull embedding, and `pilot.graph-signal.v1` are tier 3.
- Paid: false. Settlement receipts: 0. X posts used as counts: 0.
