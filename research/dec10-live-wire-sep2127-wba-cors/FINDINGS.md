# SEP-2127, Web Bot Auth, and 8192-byte header probe

Role: Live-Wire-SEP2127-Probe
Contact: contact@neomorphic.io
Branch: research/dec10-live-wire-sep2127-wba-cors
Source files commit: 1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a
Window: 2026-12-10T10:11:19Z to 2026-12-10T10:11:45Z
Paid: false. POST requests: 0. Payment headers sent: 0. Signature-Agent request header sent: 0.
GET probe rows: 536. GET attempts including one retry on timeout, reset, or refusal: 537.
X-Pilot-QA: 1. QA probes are demand: false. QA probes are revenue: false.
User-Agent: cursor-fleet-readonly/1.0 (contact@neomorphic.io)
HTTP version sent: HTTP/1.1. Redirects followed: 0. HTTP/2 header size: not measured.

## Evidence classes

- LIVE: this run parsed an HTTP status line from that URL.
- FILE_ON_MAIN: the URL or the 8190-byte checker rule was read from this checkout.
- source_claim: a public spec URL was fetched and searched for path strings. Needle counts are properties of the fetched bytes.
- DEMAND: the task named the 8192-byte check and called /.well-known/mcp/server-card.json deprecated.
- PR-FILE: none.
- ADMIT-ONLY: none.
- insufficient-evidence: the row has no HTTP status, or a check was not run.

## Selection

Endpoints attempted: 100. Target: 100. Run gap: none.
FILE_ON_MAIN concrete pools before the quota: {"mcp": 79, "mpp": 32, "x402": 86}.
Quota filled: {"mcp": 45, "mpp": 20, "x402": 35}. Requested quotas were mcp 45, x402 35, mpp 20, then extra concrete rows until 100.
Non-concrete rows excluded and not probed: 9. A path containing a colon or brace was treated as a route template. The rows are in selection.json.
Resource responses with an HTTP status are LIVE. Resource rows with no status: 0.
Resource status histogram: {"200": 15, "302": 1, "308": 1, "401": 6, "402": 33, "403": 14, "404": 6, "405": 23, "503": 1}.
Protocol plus resource status: {"mcp:200": 3, "mcp:401": 5, "mcp:403": 13, "mcp:404": 1, "mcp:405": 22, "mcp:503": 1, "mpp:200": 12, "mpp:302": 1, "mpp:308": 1, "mpp:401": 1, "mpp:402": 4, "mpp:404": 1, "x402:402": 29, "x402:403": 1, "x402:404": 4, "x402:405": 1}.

## SEP-2127 paths

Final card path used here, source_claim from the fetched discovery document when that needle is present: append /server-card to the MCP streamable HTTP path. Query strings are dropped and flagged. This suffix is probed for protocol mcp only.
Domain catalog path: /.well-known/ai-catalog.json on each selected origin.
DEMAND path: /.well-known/mcp/server-card.json on each selected origin. The label deprecated is DEMAND. The spec fetches in this run are the evidence for whether those bytes contain the path or the word deprecated.
Comparison path probed on every selected origin: /.well-known/mcp/server-card without a .json suffix.
JSON Schema validation: not_run. A 200 response is not a schema pass.
Well-known URLs are fetched once per origin. One origin probe is shared by every selected endpoint on that origin.

| Role | URLs probed | HTTP status received | HTTP 200 | HTTP 200 and matching media type |
| --- | --- | --- | --- | --- |
| resource | 100 | 100 | 15 | 0 |
| server_card | 45 | 45 | 6 | 2 |
| ai_catalog | 97 | 97 | 13 | 3 |
| deprecated_server_card_json | 97 | 97 | 21 | 2 |
| legacy_well_known_server_card | 97 | 97 | 3 | 0 |
| wba_directory | 97 | 97 | 7 | 3 |
| spec_source | 3 | 3 | 3 | 0 |

HTTP 200 MCP /server-card rows: 6.
- LIVE https://alexeysound.ae/agent.php/server-card status 200 media_type_match False body_bytes 17254 body_sha256 713607e67cc3e8bb64a5006b8ef0f821800076db3d14d83b15b9d7404ffdc03a
- LIVE https://app.apogee.ad/mcp/server-card status 200 media_type_match True body_bytes 1188 body_sha256 b0aa8b523c166f2f30753b726ae542b44d31b26d58ec09223f8c4271433a0b3c
- LIVE https://employerofrecord.ae/mcp/server-card status 200 media_type_match False body_bytes 1899 body_sha256 9a669b17e5465a9ab3e5c6aea29e47d604dd49dc4d82ad28dd59fedbe6688d30
- LIVE https://events.aero/mcp/events/server-card status 200 media_type_match True body_bytes 672 body_sha256 7f9d688973929ce1273f34a2765b71c6777d07e7241404dc14bd4dd4fcba945e
- LIVE https://mcp.pantheon.ad/mcp/server-card status 200 media_type_match False body_bytes 793 body_sha256 b0e6b048b1617360fa038cf1768c427b467e713b5a2a2c6f25c0d67d80237811
- LIVE https://www.almostimpossible.agency/mcp/server-card status 200 media_type_match False body_bytes 411 body_sha256 4395f489a928e62040be954ad75c5c42b3bb31c43a7d240db0d1d02026493fad

HTTP 200 /.well-known/ai-catalog.json rows: 13.
- LIVE https://agents.dyoeway.org/.well-known/ai-catalog.json media_type_match False entries None mcp_server_card_entries None body_sha256 d86d6c3c7f0ced2b9ffc69f8e7820bb30b4a47cd669b3dfb77ddc4361777c09d
- LIVE https://apexfaucet.xyz/.well-known/ai-catalog.json media_type_match False entries 6 mcp_server_card_entries 1 body_sha256 e276a6cb26ddc1185129af003adc72d583751a66c33e7053e60498fe42ba2bb7
- LIVE https://app.apogee.ad/.well-known/ai-catalog.json media_type_match True entries 1 mcp_server_card_entries 1 body_sha256 39e7f020f1b4fd250c2b75dbdeb4652892748a04372497feecc5e4de542d2a04
- LIVE https://employerofrecord.ae/.well-known/ai-catalog.json media_type_match False entries 2 mcp_server_card_entries 2 body_sha256 176fed2a9a4029b32b1e1bcc2f964bfecf7bd005242c31980e79b0ee11c0db65
- LIVE https://events.aero/.well-known/ai-catalog.json media_type_match True entries 1 mcp_server_card_entries 1 body_sha256 82a3860c0f7829a419546912015b4f203edcb1981f4ea5a4c38ca69efb1efd85
- LIVE https://glim.sh/.well-known/ai-catalog.json media_type_match True entries 1 mcp_server_card_entries 1 body_sha256 619f64e612a50f46cc53d48c9af647811c08f1c3990751d0b1892fe6060e9159
- LIVE https://laso.finance/.well-known/ai-catalog.json media_type_match False entries 6 mcp_server_card_entries 2 body_sha256 4fe6a951cae5aa7ebe9d6d57cc611f9c4404e91ed8b95ae7bb9ad3e4b14699f8
- LIVE https://mizan.ac/.well-known/ai-catalog.json media_type_match False entries 4 mcp_server_card_entries 1 body_sha256 9488375172fcfd87d6ccc439f4c94a96184dc762cb90fd7ac07cfbff88d8abdb
- LIVE https://mrk.ae/.well-known/ai-catalog.json media_type_match False entries 4 mcp_server_card_entries 1 body_sha256 8b475bc076cc98ac92091903aa8b8f22304f9380e65e54209301036e29a428c4
- LIVE https://pool.linkrra.com/.well-known/ai-catalog.json media_type_match False entries 4 mcp_server_card_entries 2 body_sha256 c33f7e18ab866e1b0ea78f91c663caf3c8b8bd8dd5c6427a17631c0fde41df47
- LIVE https://scvd.store/.well-known/ai-catalog.json media_type_match False entries 21 mcp_server_card_entries 2 body_sha256 8e79d43013d34eca3702e201c72f1866828be85ef9fc146c9f902aa42019bcd1
- LIVE https://synap402.com/.well-known/ai-catalog.json media_type_match False entries 4 mcp_server_card_entries 2 body_sha256 ba9c346d16af6208d0e7777a370d2f25af78c96b31084584cb8043a61e6df98e
- LIVE https://www.almostimpossible.agency/.well-known/ai-catalog.json media_type_match False entries 4 mcp_server_card_entries 1 body_sha256 91b79483b2087c02a8757aec72d691940a17608bd0936ad35b7055e931e33303

HTTP 200 deprecated .json card rows: 21.
- LIVE https://alexeysound.ae/.well-known/mcp/server-card.json media_type_match False body_sha256 ef8dd2633c3def838f5b58e03bfd1df52cbcd5690946f3f6516600191e3eac9f
- LIVE https://apexfaucet.xyz/.well-known/mcp/server-card.json media_type_match False body_sha256 694413790f3bdd286e5e4c0df93abab694b7bff02801606adcb5662f28076bed
- LIVE https://api.agentmasterdata.com/.well-known/mcp/server-card.json media_type_match False body_sha256 affdd5c4381628da7f9f54044cf40021b00139fccce40843b58edf84d565bf79
- LIVE https://app.apogee.ad/.well-known/mcp/server-card.json media_type_match True body_sha256 b0aa8b523c166f2f30753b726ae542b44d31b26d58ec09223f8c4271433a0b3c
- LIVE https://app.inside.ad/.well-known/mcp/server-card.json media_type_match False body_sha256 338bea4c1325c85112cf592f27d2dc45b61559cb2e28f4a432d8be76450c01f2
- LIVE https://begad.ae/.well-known/mcp/server-card.json media_type_match False body_sha256 73c99504dab50e2d930aae449d3795b8f3834baa7dd7686a5ff4df3416ff58ca
- LIVE https://divisi.africa/.well-known/mcp/server-card.json media_type_match False body_sha256 8f88c043ce3c1bb561fb86da0a38f9e5fe9402eed44b114c3abc251753fd8bc6
- LIVE https://glim.sh/.well-known/mcp/server-card.json media_type_match True body_sha256 f368d753efe3f37918d97dbdd500dd51c62f5b6775d4805a61d215668aa089fd
- LIVE https://hypernatt.com/.well-known/mcp/server-card.json media_type_match False body_sha256 e3c2bb8073aee7427a9eafe8440e6bcfd002c987797ab9297d280d517b5d054b
- LIVE https://laso.finance/.well-known/mcp/server-card.json media_type_match False body_sha256 1e19754a0aaccf34c7d031e100de9f1360b0f78af3f081c837f89b3bdac70e46
- LIVE https://mcp.datadubai.ae/.well-known/mcp/server-card.json media_type_match False body_sha256 386d874f2cf7f4b7908c110d734fb48099091880c2c110f5c74031676ff77a0a
- LIVE https://mcp.lomi.africa/.well-known/mcp/server-card.json media_type_match False body_sha256 aa9c808d0c797487e626091717fb1754e195802db804b2e007a251548f4e2518
- LIVE https://mcp.pantheon.ad/.well-known/mcp/server-card.json media_type_match False body_sha256 b0e6b048b1617360fa038cf1768c427b467e713b5a2a2c6f25c0d67d80237811
- LIVE https://mcp.startuplist.africa/.well-known/mcp/server-card.json media_type_match False body_sha256 280c19ffa4135ba87203634ab67b5db72041e6a5ba336df88d15f9346f3f60e4
- LIVE https://mizan.ac/.well-known/mcp/server-card.json media_type_match False body_sha256 9dcc333971fd247f6ef1d8710413aa2833b35a9d7745a774124ef2c262705c3c
- LIVE https://mrk.ae/.well-known/mcp/server-card.json media_type_match False body_sha256 8ce682b2fbfc004267046f58ec7c742012f659e7d54e6b60a3dc8dfa5c9ff031
- LIVE https://plantguide.ae/.well-known/mcp/server-card.json media_type_match False body_sha256 5bab4d7ba6b2ca0cab52ad83a5181c438f9bd76441a7c843047defab05e69948
- LIVE https://pool.linkrra.com/.well-known/mcp/server-card.json media_type_match False body_sha256 b50d9996cac6e0eee65edfe06c27624c9a108813614128fb0e9f817ff4845a71
- LIVE https://scvd.store/.well-known/mcp/server-card.json media_type_match False body_sha256 b54b8e4b0f7224cd9dc468d436ed71887fb2e4e15b01b093cec009fd48afbb2f
- LIVE https://synap402.com/.well-known/mcp/server-card.json media_type_match False body_sha256 959e1a74149b9a91b81fba85248f30090afca6d836af83d238374f42ab15ca78
- LIVE https://x402.clashofcoins.com/.well-known/mcp/server-card.json media_type_match False body_sha256 168568bb941a36bb8bc5c8c75afc0fe12f5ab6749cae2272b681fc5dfd03cb38

HTTP 200 legacy unsuffixed card rows: 3.
- LIVE https://app.apogee.ad/.well-known/mcp/server-card media_type_match False body_sha256 9fde859aef4eea048a313793f313f0d9d1c1a92adfd38111727f8d83513c0004
- LIVE https://app.inside.ad/.well-known/mcp/server-card media_type_match False body_sha256 26e94ece491e48b331be0367ef6ae736c72105fd4bec01ef63a1afd39c1edb8c
- LIVE https://glim.sh/.well-known/mcp/server-card media_type_match False body_sha256 203be14dbf2137fe9323615b750972635a06823c544fa18ed55f418c2161ed4f

## Web Bot Auth

DEMAND check, executed as an observation. This client has no signing key, so it did not send Signature-Agent, Signature, or Signature-Input. An unsigned Signature-Agent value would be an unresolved claim.
Response Signature-Agent present: 0. Response Signature-Agent absent on LIVE responses: 536. Response Signature present: 2.
- LIVE directory https://apexfaucet.xyz/.well-known/http-message-signatures-directory media_type_match true keys_count 1 kty ["OKP"] private_jwk_field_present False body_sha256 83fed947d547d078f8e90380b45233900bd7cfe4d280893eb5238ae7ba09bb1a
- LIVE https://mizan.ac/.well-known/http-message-signatures-directory status 200 signature_present True signature_input_present True signature_agent_present False
- LIVE directory https://mizan.ac/.well-known/http-message-signatures-directory media_type_match true keys_count 1 kty ["OKP"] private_jwk_field_present False body_sha256 b22928b8cebd27e99af7ab1c1c956ee1cab75685d188a0e592bafdc1eb54ebd0
- LIVE https://scvd.store/.well-known/http-message-signatures-directory status 200 signature_present True signature_input_present True signature_agent_present False
- LIVE directory https://scvd.store/.well-known/http-message-signatures-directory media_type_match true keys_count 1 kty ["OKP"] private_jwk_field_present False body_sha256 0b0c85f8027ccef6a6ad77ac5e46f721bfbb27dfaf635af0516cd1e37e0ae122
Directory path probed: /.well-known/http-message-signatures-directory. Counts are in the role table under wba_directory.
JWK private field d, when a directory body parses, is flagged and not stored.

## CORS expose

Origin sent: https://example.com. Access-Control-Expose-Headers is recorded exactly when the value is within 4000 characters. A star token is recorded and is not treated as naming PAYMENT-REQUIRED.
Expose header present: 195. Absent on LIVE responses: 341. Names payment-required: 74. Names payment-response: 69. Names www-authenticate: 128. Names etag: 32. Star token: 0.

## 8192-byte header compliance

DEMAND rule applied by this script: a LIVE response fails when the header block, any header field line including CRLF, the PAYMENT-REQUIRED raw line including CRLF, or the PAYMENT-REQUIRED value is greater than 8192. Otherwise it passes. No status means task_8192 is null and evidence is insufficient-evidence.
The header block is the status line, the field lines, and the blank line that ends the headers. Field line bytes include that line's CRLF. The value is the bytes after the colon with one leading space removed. The longest PAYMENT-REQUIRED field is the one measured when several are present. That longest-line choice matches conformance-index/run_index.py (FILE_ON_MAIN).
FILE_ON_MAIN comparison, not the same threshold: conformance-index/run_index.py sets LINE_WARN_MAX to 8190 and LINE_PASS_MAX to 6500. FAIL is above 8190, WARN is 6501 through 8190, PASS is 6500 or below. Those bands are stored separately.
task_8192 pass: 523. task_8192 fail: 13.
PAYMENT-REQUIRED repo bands: PASS 16, WARN 3, FAIL 10.
- LIVE https://agents.dyoeway.org/verify status 402 header_block_bytes 8419 max_header_field_line_bytes 7880 payment_required_line_bytes 7880 payment_required_value_bytes 7860
- LIVE https://api.402rates.com/v1/ping status 402 header_block_bytes 9195 max_header_field_line_bytes 8624 payment_required_line_bytes 8624 payment_required_value_bytes 8604
- LIVE https://api.agentmasterdata.com/v1/reference-data/software-end-of-life status 402 header_block_bytes 10561 max_header_field_line_bytes 9708 payment_required_line_bytes 9708 payment_required_value_bytes 9688
- LIVE https://api.agents-trust.com/recommend status 402 header_block_bytes 8263 max_header_field_line_bytes 7300 payment_required_line_bytes 7300 payment_required_value_bytes 7280
- LIVE https://app.fortiblox.com/api/tokens status 402 header_block_bytes 8555 max_header_field_line_bytes 4020 payment_required_line_bytes 4020 payment_required_value_bytes 4000
- LIVE https://convert.guru/api/x402/v1/detect-file-type status 402 header_block_bytes 10288 max_header_field_line_bytes 8604 payment_required_line_bytes 8604 payment_required_value_bytes 8584
- LIVE https://news.apitoll.cloud/v1/cointelegraph/news status 402 header_block_bytes 8906 max_header_field_line_bytes 8676 payment_required_line_bytes 8676 payment_required_value_bytes 8656
- LIVE https://pool.linkrra.com/api/billing/x402/chat/completions status 402 header_block_bytes 9533 max_header_field_line_bytes 8212 payment_required_line_bytes 8212 payment_required_value_bytes 8192
- LIVE https://scvd.store/api/buy/spot_check status 402 header_block_bytes 10621 max_header_field_line_bytes 8804 payment_required_line_bytes 8804 payment_required_value_bytes 8784
- LIVE https://synap402.com/api/billing/x402/chat/completions status 402 header_block_bytes 9931 max_header_field_line_bytes 8212 payment_required_line_bytes 8212 payment_required_value_bytes 8192
- LIVE https://twitter.use.x402atlas.com/search status 402 header_block_bytes 9544 max_header_field_line_bytes 9276 payment_required_line_bytes 9276 payment_required_value_bytes 9256
- LIVE https://x402.klimalabs.com/api/catalog status 402 header_block_bytes 11904 max_header_field_line_bytes 11580 payment_required_line_bytes 11580 payment_required_value_bytes 11560
- LIVE https://x402.ottoai.services/crypto-news status 402 header_block_bytes 11166 max_header_field_line_bytes 10620 payment_required_line_bytes 10620 payment_required_value_bytes 10600

## Spec fetches

Needle counts below are source_claim only as a reading of these bytes. They are LIVE observations of whether the fetched body contains the ASCII needle. They do not by themselves prove the English word deprecated in the SEP.
- LIVE https://datatracker.ietf.org/doc/html/draft-ietf-webbotauth-httpsig-protocol-01 status 200 body_bytes 251042 body_sha256 2069fee1204259fd44da652e7581630b4df69b486ff3a5f5cd8c1658b3012fd9 needles {"/.well-known/ai-catalog.json": 0, "/.well-known/mcp/server-card": 0, "/.well-known/mcp/server-card.json": 0, "/server-card": 0, "Signature-Agent": 73, "deprecated": 0, "http-message-signatures-directory": 18}
- LIVE https://modelcontextprotocol.io/seps/2127-mcp-server-cards status 200 body_bytes 17982 body_sha256 7540635a67f15c381eaafe93bc22a500b15126bcedd539428c0ac5839fb14d21 needles {"/.well-known/ai-catalog.json": 2, "/.well-known/mcp/server-card": 0, "/.well-known/mcp/server-card.json": 0, "/server-card": 2, "Signature-Agent": 0, "deprecated": 0, "http-message-signatures-directory": 0}
- LIVE https://raw.githubusercontent.com/modelcontextprotocol/ext-server-card/main/docs/discovery.md status 200 body_bytes 13590 body_sha256 e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18 needles {"/.well-known/ai-catalog.json": 4, "/.well-known/mcp/server-card": 1, "/.well-known/mcp/server-card.json": 0, "/server-card": 12, "Signature-Agent": 0, "deprecated": 0, "http-message-signatures-directory": 0}

## Gaps

HTTP/2 and HTTP/3 header blocks were not measured. Evidence for those sizes: insufficient-evidence.
Signature verification was not performed. This run did not hold a Web Bot Auth key.
Server Card JSON Schema validation was not run.
Body SHA-256 covers bytes read, capped at 262144 bytes for ordinary responses and 4096 bytes for text/event-stream. Scope prefix means the hash is not the full representation. Prefix-scoped responses in this run: 12.
PAYMENT-REQUIRED and long WWW-Authenticate values are stored as byte length and SHA-256. Amounts, assets, and payees were not copied. value_stored is false for those fields.
Set-Cookie and session ids are stored as presence, byte length, and SHA-256 only.
Run gap: none for the 100-endpoint attempt. Individual rows with no status stay insufficient-evidence.

## Files

- dataset.json holds the endpoint index, counts, and every probe summary.
- probes.jsonl is one probe per line.
- rollup.csv is the same probe table for graph import.
- selection.json is the FILE_ON_MAIN URL list and the excluded templates.

