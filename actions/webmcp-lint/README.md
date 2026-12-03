# WebMCP lint

Zero-dependency MIT GitHub Action and Python 3 CLI, version 2.1.0. It scans local HTML, JavaScript, and TypeScript, or it GETs one public page, for the published WebMCP registration shape and for declarative form tools.

The Web Machine Learning Community Group report is https://webmachinelearning.github.io/webmcp/ . That report's call shape is `document.modelContext.registerTool(tool, options)`. The tool object carries `name`, `description`, `inputSchema`, `annotations`, and `execute`. The options object carries `signal`, an `AbortSignal` that unregisters the tool when aborted. The report is a Community Group draft. It is not a W3C Recommendation. This checker follows that call shape.

The checker sends HTTP GET only. It does not submit a form, pay, or send usage telemetry. A live page request uses `X-Pilot-QA: 1` and a User-Agent that cites contact@neomorphic.io. `X-Pilot-QA: 1` marks a synthetic read-only probe. Do not count it as customer revenue, and do not count it as traffic from outside an agent. `--url` also GETs up to 6 script URLs from that page, same host first, and skips common analytics hosts. `--path` scans the files you pass and does not fetch their script tags.

## Three surfaces

1. Canonical `document.modelContext.registerTool(tool, { signal })`.
2. `navigator.modelContext`. Error. Deprecated in Chrome 150 and removed in Chrome 152.0.7943.0. See https://developer.chrome.com/docs/ai/webmcp/updates .
3. `window.toolManager` (also `globalThis.toolManager` and `self.toolManager`). Informational. Chromium CL 8806158 adds this experimental WebMCPv2 facade: https://chromium-review.googlesource.com/c/chromium/src/+/8806158 . It is distinct from canonical `document.modelContext`. The report field `surface` is `document.modelContext`, `navigator.modelContext`, `window.toolManager`, `declarative.form`, or `absent`. `surfaces` lists every executable script surface and a live declarative form on that target. A live form does not replace the three script surfaces.

## Real script versus docs mention (v1.6 and v1.7)

`registerTool(` inside an inline or bundled JavaScript `<script>` is a real registration. The same text in HTML documentation, a blog, or spec prose is a docs mention. `<pre>`, `<code>`, and non-JavaScript `<script>` blocks (for example `type="text/plain"`) are prose. Docs mentions do not produce registration findings, and a docs-only page does not get `webmcp.missing_declaration`. A product page that names `x402`, `llms.txt`, `agent-card.json`, `mcp.json`, or `/.well-known/mcp` still gets that warning when no real script registers a tool and no live declarative form is present. The report field `mentionFilter` is `v1.7`. v1.7 keeps the v1.6 script rule and applies the same split to form attributes. `docsMentionOnly` is true when the filter kept the page out of the registration buckets.

## Declarative forms

A live `<form>` may declare a tool with `toolname`, `tooldescription`, and optional `toolautosubmit`. Chrome documents that shape at https://developer.chrome.com/docs/ai/webmcp/declarative-api . The report surface is `declarative.form`. It is not `document.modelContext`, and it is not a `registerTool` call.

`toolname` uses the same 1 to 128 character rule as an imperative name. `tooldescription` is required and must not be empty. `toolautosubmit` may be absent, bare, `true`, or `false`. A different value is an error. An ordinary form, and a `data-toolname` attribute, are not tools. A sample inside `<pre>`, `<code>`, a comment, or a script is a docs mention in `markupDeclarativeFormMentions`.

When a page has both a real script and a live form, `surfaces` lists both. If the script uses `document.modelContext`, that stays the primary `surface`.

## What it checks

1. Each canonical `document.modelContext.registerTool` call, and each `window.toolManager.registerTool` call. A tool object literal, or a local `const` / `let` / `var` object, must include `name`, `description`, `inputSchema`, `execute`, and `annotations.readOnlyHint`, `annotations.consequentialHint`, plus `annotations.untrustedContentHint` as boolean literals. An omitted hint is not the same as false (WebMCP #358). `untrustedContentHint` marks tool output as untrusted from the author's point of view. An object-literal `inputSchema` without `type` is a warning. The second argument must be an object with `signal`. Declarative forms do not use these annotation keys.
2. Missing AbortSignal cleanup (WebMCP #346). If the signal expression is `controller.signal`, the same script must call `controller.abort()`. The starter and the migration do this on `pagehide`. Aborting the signal unregisters the tool. There is no `unregisterTool` method. A missing signal is an error. A signal whose controller is never aborted is a warning.
3. `navigator.modelContext`. Error, with this migration:

```javascript
const controller = new AbortController();
await document.modelContext.registerTool({
  name: "lookup_offer",
  description: "Read one public offer. This tool does not pay or submit.",
  inputSchema: { type: "object", properties: { query: { type: "string" } }, required: ["query"] },
  annotations: { readOnlyHint: true, consequentialHint: false, untrustedContentHint: false },
  execute: async (input, { signal }) => ({ query: input.query, aborted: signal.aborted })
}, { signal: controller.signal });
window.addEventListener("pagehide", () => controller.abort());
```

4. `window.toolManager`. Info. The finding cites CL 8806158. It does not by itself fail the run.
5. An agentic or MCP page with no executable `document.modelContext`, `navigator.modelContext`, or `window.toolManager`, and no live declarative form. Warning, with a 15 line starter, unless the v1.6 filter classifies the page as docs-only prose. A form sample in prose does not remove the warning. The finding also names https://neomorphic.io/lab/conformance-index/ as optional reading. The checker does not fetch that index.
6. CSP or iframe sandbox warnings (WebMCP #389):
   - `webmcp.csp_blocks_inline_tool` when `script-src` or `default-src` blocks the inline script that registers a tool. A matching nonce or `sha256` hash is accepted. `unsafe-inline` is accepted only when the policy has no nonce or hash source.
   - `webmcp.csp_sandbox` when CSP `sandbox` omits `allow-scripts` on a page that has a real registration.
   - `webmcp.iframe_sandbox` when an iframe `sandbox` omits `allow-scripts` and the frame has `allow="tools"` or a `srcdoc` that names a tool API.
   - `webmcp.iframe_tool_exposure` when `allow="tools"` is delegated to a cross-origin or sandboxed iframe and CSP `frame-ancestors` is absent.

   A sample inside `<pre>` or `<code>` is not treated as a live iframe or a live CSP meta tag.

Agentic detection matches the page text or URL against `modelcontextprotocol`, `llms.txt`, `agent-card.json`, `webmcp`, `x402`, `mcp.json`, and `/.well-known/mcp`. `--agentic` forces the missing-declaration check. `--no-agentic` skips it. Comments and string literals are not treated as executable calls.

`tool.name`, when it is a string literal, must be 1 to 128 characters from ASCII letters, digits, underscore, hyphen, and dot.

## Run

```bash
python3 actions/webmcp-lint/webmcp_lint.py --path page.html --json
python3 actions/webmcp-lint/webmcp_lint.py --url https://example.com --json
```

`https://example.com` is a placeholder, not a claim that this host publishes WebMCP tools.

`--json` prints the report. `--annotations` prints GitHub `::error::`, `::warning::`, and `::notice::` lines. Info findings use `::notice::`. `--strict` makes warnings fail. Exit 0 means no errors. Exit 1 means a failed check, or a warning when `--strict` is set. Exit 2 means the arguments were not usable. Info does not fail the process.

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
