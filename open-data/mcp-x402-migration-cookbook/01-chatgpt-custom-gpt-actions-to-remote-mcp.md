# Custom GPT Actions to remote MCP

Queries this page answers: migrate Custom GPT Actions to remote MCP, `U+202A`, `Command MCP Server detected`, `The latest scan did not complete`, `ChatGPT blocked this call before it reached your computer`, `readOnlyHint`.

OpenAI scheduled Custom GPT Actions to retire on 11 December 2026. The replacement a developer submits is a remote MCP server on HTTPS, using Streamable HTTP. A stdio process, a localhost URL, and a tool list with a missing safety hint are rejected before any user traffic arrives.

The counts below are from a read-only preflight of the MCP registry window `updated_since=2026-12-11T00:00:00Z`: 120 distinct HTTPS hosts, all of which returned HTTP. Finding codes overlap. The same day's 2,546-target wire sample is cited where the failure is about tool hints rather than the submission UI.

## 1. U+202A and other hidden characters

Submission error class: a display name or description that contains a bidi or control character. `U+202A` is LEFT-TO-RIGHT EMBEDDING. The same class includes `U+202B` through `U+202E`, `U+2066` through `U+2069`, `U+200B` through `U+200F`, `U+FEFF`, and C0/C1 controls.

On 11 December, 8 of the 120 probed hosts were coded `chatgpt_bidi_or_control_char`.

Strip those characters from the server name, the server description, and every tool name and description before you submit. Reject the document if any remain. The test below looks for the escapes, so this file does not contain the raw bidi characters.

```js
const HIDDEN = /[\u0000-\u001F\u007F-\u009F\u200B-\u200F\u202A-\u202E\u2066-\u2069\uFEFF]/;

export function assertVisible(label, value) {
  if (typeof value !== "string" || HIDDEN.test(value)) {
    throw new Error(`${label} contains a bidi or control character`);
  }
}
```

A character that is legal in a JSON string is still illegal in a name the submission UI prints. Run the check on the strings you will paste, not only on the bytes you store.

## 2. Command MCP Server detected

Submission error: `Command MCP Server detected`.

The UI wants an HTTPS remote MCP endpoint. A server definition whose transport is `command` (stdio, a local binary, `npx`, or `uvx`) is the command form. In the 11 December harvest, 25 command MCP definitions were counted. They were not probed as HTTPS hosts. The probed-host code `chatgpt_command_mcp_detected` was 0, which matches that split.

Publish one HTTPS URL that accepts `POST` with `Accept: application/json, text/event-stream`. Initialize must answer JSON-RPC. If you do not offer a standalone SSE stream, answer the optional `GET` with HTTP 405. The current TypeScript SDK treats 405 as benign and treats 404 and 406 as stream errors. That 404/406 behavior is an open SDK bug; until it ships, 405 is the status that keeps today's clients connected.

Do not point the submission form at `http://localhost`, `http://127.0.0.1`, a private IP, or a host that only resolves inside your VPC. The scanner runs outside your network.

## 3. The latest scan did not complete

Submission error: `The latest scan did not complete`.

The scanner has to finish `initialize` and `tools/list`. If the TCP connection hangs, DNS fails, or the handler waits on a credential the scanner does not have, the scan times out.

On 11 December, 61 of 120 hosts were coded `chatgpt_scanner_unreachable`. `initialize_ok` was 61 and `tools_list_ok` was 60. Those codes overlap, so they are not a partition of the 120.

A scanner-safe initialize result:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2025-11-25",
    "capabilities": { "tools": {} },
    "serverInfo": { "name": "Example", "version": "1.0.0" }
  }
}
```

In the broader wire sample of 1,200 MCP targets the same day, 353 matched protocol version `2025-11-25` and 450 accepted initialize. Return that version when the client requests it. Answer `tools/list` with a JSON array. Do not require an interactive OAuth dance before the unauthenticated scanner probe can see the tool list. If the tools themselves need a user token, say so on the tool and still let `tools/list` return.

5 hosts in the preflight were coded `chatgpt_oauth_review_gap`. A metadata URL that 404s, or a redirect to a login page, is the usual shape.

## 4. ChatGPT blocked this call before it reached your computer

Submission and runtime error: `ChatGPT blocked this call before it reached your computer`.

The client blocks the call before it is sent when a tool is treated as a write. A missing `annotations.readOnlyHint`, or a hint that is the string `"true"` rather than the boolean `true`, is the case this page covers.

```json
{
  "name": "read_record",
  "description": "Read a public record.",
  "inputSchema": { "type": "object", "properties": {} },
  "annotations": { "readOnlyHint": true }
}
```

Every tool needs a boolean. On 11 December, 33 of 120 preflight hosts were coded `chatgpt_predispatch_safety_block`. In the wire sample, 72 of 1,200 MCP targets had at least one tool without a boolean hint. `tools/list` returned 4,548 tools across 404 endpoints: 3,827 had the hint (84.1%) and 721 did not (15.9%).

Set `readOnlyHint: false` on tools that change state. Omitting the field is what gets blocked. Set `destructiveHint` and `openWorldHint` as booleans too when you know the values. The pre-dispatch check this page is about is `readOnlyHint`.

## Checklist

1. HTTPS Streamable HTTP URL, public DNS, no command transport.
2. Names and descriptions pass the hidden-character test.
3. `initialize` and `tools/list` return in a single request, with no human in the loop.
4. Every tool has boolean `annotations.readOnlyHint`.
5. Optional GET SSE returns 405 when you have no stream.
6. `GET <mcp-url>/server-card` and `GET /.well-known/ai-catalog.json` follow the next guide.

Counts and definitions: `../agent-protocol-wire-benchmarks-2026/data/dec11-unified-summary.json`.

Further reading: <https://neomorphic.io/lab/> and <https://samedaydesk.com/>.
