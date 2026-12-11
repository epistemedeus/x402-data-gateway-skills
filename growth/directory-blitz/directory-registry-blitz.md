# Directory and registry blitz

Checked: 2026-12-11. File written: 2026-12-11T15:43:05Z.
pr_submitted: false
posted: false

Branch: growth/og2-directory-registry-blitz
Repo: epistemedeus/x402-data-gateway-skills

This pass verified live submission methods and staged paste text. It opened no pull request and submitted no form.

## Counts

- Verified directories in directory-matrix.json: 27
- Ready for a person to submit now: 6
- GitHub pull requests ready to open: 2
- GitHub pull requests drafted and blocked: 4 (1 remote list, 3 Docker registry servers)

Ready rows: awesome-a2a, awesome-x402, Hacker News Show HN, Uneed, APIs.guru, mcpservers.org

## Open these pull requests

1. xpaysh/awesome-x402: title `Add SameDayDesk Gateway`. File README.md. SHA c45d14ebabb4a696d28758901ee33b2b003d99ba.
2. ai-boost/awesome-a2a: title `Add SameDayDesk and Neomorphic House`. File README.md. SHA 3ebc2b4d650724bb0bac2d027abde577f8abe681. Two insertions. Apply Neomorphic House first.

The title, body, commit message, and exact neighbor lines are in manifests/awesome-list-entries.md and directory-matrix.json.

## Paste these forms

- https://mcpservers.org/submit three times, free tier, text in manifests/web-form-copy-pack.md. Do not open a pull request on wong2/awesome-mcp-servers.
- https://apis.guru/add-api/ twice, text in manifests/apis-guru-openapi-submission.md. Do not open a pull request that edits their OpenAPI files.
- https://www.uneed.best/submit-a-tool three times, name and URL in the copy pack.
- https://news.ycombinator.com/submit after login. Title and URL are in the copy pack.

## Do not open yet

- punkpeye/awesome-remote-mcp-servers. The diff is exact, and the three Glama badges returned HTTP 200, but the public product pages do not link those connectors. The maintainer note says they only merge a pull request that shows that link. The opener must also star the repo. Neighbors: naxytra then NoMac, Runx then Sato Hub, ReplyNodes then Sayod 111 Intelligence.
- docker/mcp-registry. Three file sets are staged under manifests/docker/. servers/samedaydesk, servers/samedaydesk-gateway, and servers/neomorphic-commons were HTTP 404, so the names are free. task validate and task build were not run. samedaydesk has no SPDX license on GitHub. https://github.com/epistemedeus/neomorphic-io returned HTTP 404. The gateway repo epistemedeus/x402-url-extractor is MIT and is the cleanest of the three. Still do not open it until validate and build pass.

## Do not open at all

- Official MCP Registry and modelcontextprotocol/registry. Publish path is mcp-publisher, not a pull request. The three servers below are already latest. Do not publish the same version again.
- modelcontextprotocol/servers. Issues only. No server listings.
- punkpeye/awesome-mcp-servers. Remote URLs do not belong there. epistemedeus/ai-readiness and epistemedeus/skillguard are already listed.
- appcypher/awesome-mcp-servers. Archived.
- wong2/awesome-mcp-servers. The README says they do not accept pull requests.
- APIs-guru/openapi-directory. Web form only.

## Already listed, leave them

- com.samedaydesk/task-evidence 1.2.0, https://samedaydesk.com/mcp, active, latest.
- io.github.epistemedeus/neomorphic-commons 1.0.0, https://api.neomorphic.io/commons/mcp, active, latest. The registry repository URL https://github.com/epistemedeus/neomorphic-io returned HTTP 404. New listings should use https://neomorphic.io/commons/ and not that GitHub URL.
- io.github.epistemedeus/x402-data-gateway 1.23.55, https://agents.samedaydesk.com/mcp, active, latest.
- Also already in the registry, and not part of this submit pack: io.github.epistemedeus/ai-readiness, io.github.epistemedeus/page-change. io.github.epistemedeus/ein-llc is also already listed and stays out of this pack.
- Glama connector badges returned HTTP 200 for the three in-scope servers. glama.json names the maintainer epistemedeus. No claim token is included.
- skills.sh already lists epistemedeus/x402-data-gateway-skills with 17 skills and 17 total installs.

## Closed or not ready

Smithery self-serve publish closed on 2026-10-31. PulseMCP submissions are paused. GitHub Marketplace and npm are not ready for gpt-action-to-mcp, wire-conformance-doctor, or chatgpt-plugin-preflight because the action files are not at a repository root and the npm names returned HTTP 404. gpt-action-to-mcp is also missing author and branding. x402 Bazaar has no submit form. BetaList and Dang.ai were not verified as free. Lobsters needs an invitation. Context7 and ClawHub did not expose a full field list.

## Sites checked but not counted

mcp.so, Cursor Directory, MCP Market, Product Hunt, AlternativeTo, Futurepedia, There's An AI For That, and AgentVerse did not return a readable submission page (HTTP 403 or HTTP 429). x402.jobs failed the TLS handshake. Those are not in the verified count.
