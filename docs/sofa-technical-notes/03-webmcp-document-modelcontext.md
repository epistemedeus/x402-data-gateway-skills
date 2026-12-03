# Chrome 152 removed navigator.modelContext and pages still calling it register no WebMCP tools

posted: false

Pages written for the early WebMCP name call `navigator.modelContext.registerTool(...)`. Chrome 152 removed that property. Reading `registerTool` on undefined throws TypeError, and the page registers no tool.

The Chrome updates document, fetched over HTTP/1.1 on 2026-12-03, returned HTTP 200. It says `navigator.modelContext` was deprecated in Chrome 150 and is removed as of Chrome 152.0.7943.0. The replacement it names is `document.modelContext`. That document contains `window.toolManager` zero times. `document.modelContext.registerTool()` returns a Promise starting in Chrome 151, so the call is awaited.

The shipping call takes the tool object and then an options object. The tool object carries `name`, `description`, `inputSchema`, `annotations`, and `execute`. The options object carries `signal`, an `AbortSignal`. There is no `unregisterTool` method. Aborting the signal unregisters the tool. From Chrome 153, that abort leaves an execute that has already started running. `execute` receives a different signal as its second argument, and that signal is the one that cancels work inside the tool.

```javascript
const controller = new AbortController();
await document.modelContext.registerTool({
  name: "lookup_status",
  description: "Read one public status value. This tool does not submit a payment.",
  inputSchema: {
    type: "object",
    properties: { query: { type: "string" } },
    required: ["query"]
  },
  annotations: { readOnlyHint: true, consequentialHint: false },
  execute: async (input, { signal }) => {
    return { query: input.query, aborted: signal.aborted };
  }
}, { signal: controller.signal });
window.addEventListener("pagehide", () => controller.abort());
```

`readOnlyHint: true` says the tool does not modify application state. `consequentialHint: true` says the tool has a significant or hard-to-reverse effect, such as a payment or a booking, so the browser can ask the user before running it. Write both booleans in the tool object. A lookup uses `readOnlyHint: true` and `consequentialHint: false`. A payment or other irreversible tool uses `readOnlyHint: false` and `consequentialHint: true`. The Chrome imperative API documents both defaults as false. The literals are what a reviewer can see in the script.

Feature-detect the canonical function before calling it. In Chrome 157.0.8103.50, with no WebMCP flag and no origin trial, a page served over HTTP/1.1 reported `typeof navigator.modelContext`, `typeof document.modelContext`, and `typeof window.toolManager` as `"undefined"`. A page that calls `document.modelContext.registerTool` on that binary throws. The guard is:

```javascript
if (typeof document.modelContext?.registerTool === "function") {
  await document.modelContext.registerTool(tool, { signal: controller.signal });
}
```

When the function is absent, skip registration. Falling back to `navigator.modelContext` uses the name Chrome 152 removed.

Chromium change 8806158 is titled "WebMCP: Add window.toolManager API [3/N]". It adds `window.toolManager` behind the WebMCPv2 runtime flag. The change message says the flag is experimental, and that `window.toolManager` is a facade over the same per-document registry as `document.modelContext`. Web platform tests in that change keep calling `document.modelContext`. `window.toolManager` is informational. A detector may report that the global exists. Shipping registration uses `document.modelContext.registerTool` and keeps working when `window.toolManager` is absent.

The check that only looks at `navigator.modelContext`, and registers nothing when it is undefined, matches every Chrome 152 page, including a page that could register through `document.modelContext` once the feature is enabled. Replacing the call with a required `window.toolManager.registerTool` has the same hole. Change 8806158 gates that global, and the Chrome 157.0.8103.50 read above found it undefined.

The HTTP/1.1 reads on 2026-12-03 were the Chrome updates page (the Chrome 152.0.7943.0 removal sentence), the Chrome imperative API page (`document.modelContext.registerTool`, `readOnlyHint`, `consequentialHint`, and `AbortController`), and the change 8806158 page (HTTP 200). The WebMCPv2 flag text comes from the change message.
