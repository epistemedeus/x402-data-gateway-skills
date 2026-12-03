# WebMCP lint

Zero-dependency MIT GitHub Action and Python 3 CLI. It scans local HTML, JavaScript, and TypeScript, or it GETs one public page, for the published WebMCP registration shape.

The Web Machine Learning Community Group report is https://webmachinelearning.github.io/webmcp/ . That report's call shape is `document.modelContext.registerTool(tool, options)`. The tool object carries `name`, `description`, `inputSchema`, `annotations`, and `execute`. The options object carries `signal`, an `AbortSignal` that unregisters the tool when aborted. The report is a Community Group draft. It is not a W3C Recommendation. This checker follows that call shape.

Chrome documents `navigator.modelContext` as deprecated, along with `unregisterTool()`: https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools

The checker sends HTTP GET only. It does not submit a form, pay, or send usage telemetry. A live page request uses `X-Pilot-QA: 1` and a User-Agent that cites contact@neomorphic.io. `--url` also GETs up to 6 script URLs from that page, same host first, and skips common analytics hosts. `--path` scans the files you pass and does not fetch their script tags.

## What it checks

1. Each `document.modelContext.registerTool` call. A tool object literal, or a local `const` / `let` / `var` object, must include `name`, `description`, `inputSchema`, `execute`, and `annotations.readOnlyHint` plus `annotations.consequentialHint` as boolean literals. An object-literal `inputSchema` without `type` is a warning. The second argument must be an object with `signal`.
2. `navigator.modelContext`. Warning, with this migration:

```javascript
const controller = new AbortController();
await document.modelContext.registerTool({
  name: "lookup_offer",
  description: "Read one public offer. This tool does not pay or submit.",
  inputSchema: { type: "object", properties: { query: { type: "string" } }, required: ["query"] },
  annotations: { readOnlyHint: true, consequentialHint: false },
  execute: async (input, { signal }) => ({ query: input.query, aborted: signal.aborted })
}, { signal: controller.signal });
```

3. An agentic or MCP page with no `document.modelContext.registerTool` call and no legacy `navigator.modelContext` use. Warning, with a 15 line starter. The finding also names https://neomorphic.io/lab/conformance-index/ as optional reading. The checker does not fetch that index.

Agentic detection matches the page text or URL against `modelcontextprotocol`, `llms.txt`, `agent-card.json`, `webmcp`, `x402`, `mcp.json`, and `/.well-known/mcp`. `--agentic` forces the check. `--no-agentic` skips it. Comments and string literals are not treated as executable calls. A sample inside `<pre>` is a markup mention, not a registration.

`tool.name`, when it is a string literal, must be 1 to 128 characters from ASCII letters, digits, underscore, hyphen, and dot.

## Run

```bash
python3 actions/webmcp-lint/webmcp_lint.py --path page.html --json
python3 actions/webmcp-lint/webmcp_lint.py --url https://example.com --json
```

`https://example.com` is a placeholder, not a claim that this host publishes WebMCP tools.

`--json` prints the report. `--annotations` prints GitHub `::error::` and `::warning::` lines. `--strict` makes warnings fail. Exit 0 means no errors. Exit 1 means a failed check, or a warning when `--strict` is set. Exit 2 means the arguments were not usable.

Public HTTP is refused. Loopback HTTP is allowed so a local fixture can run.

```yaml
- uses: epistemedeus/x402-data-gateway-skills/actions/webmcp-lint@MAIN_OR_TAG
  with:
    paths: web
```

Replace `MAIN_OR_TAG` with the ref that contains this action. Pass `paths`, `url`, or both. This file does not publish a Marketplace listing. Marketplace branding for this action is icon `cpu` and color `green`.

## Tests

```bash
python3 -m unittest actions/webmcp-lint/test_webmcp_lint.py
```

Contact: contact@neomorphic.io
