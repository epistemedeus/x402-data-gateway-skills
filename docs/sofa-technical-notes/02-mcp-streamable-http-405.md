# MCP Streamable HTTP GET /mcp returns 405 Allow POST when the endpoint has no SSE stream

posted: false

A readiness check that GETs a Model Context Protocol Streamable HTTP endpoint and treats every status other than 200 as down will flag a healthy server. Revision 2025-03-26 lets the client GET the MCP endpoint to open a server-sent event stream. The server either returns `Content-Type: text/event-stream`, or it returns HTTP 405 Method Not Allowed because it does not offer that stream. RFC 9110 section 15.5.6 requires `Allow` on a 405. JSON-RPC on this endpoint is POST, so the response is:

```
HTTP/1.1 405 Method Not Allowed
Allow: POST
```

That 405 means "no standalone SSE stream." It does not by itself mean the process is down, and it does not by itself mean the older HTTP+SSE transport.

The same revision's backwards-compatibility note is a different branch, and mixing the two is the bad probe. If POST of `initialize` fails with an HTTP 4xx such as 405 or 404, a client that still supports the 2024-11-05 transport then GETs the URL and looks for an `endpoint` SSE event. A GET 405 while POST `initialize` succeeds means Streamable HTTP is up and has no standalone SSE listener. Repeating the GET does not change that. Replacing the check with `tools/call` does not measure readiness either. `tools/call` invokes a tool. The revision also keeps ordinary requests off the wire until the client has sent the initialized notification. A readiness probe stops at `initialize`.

GET reproduction:

```
curl --http1.1 -D - -o /dev/null -H "Accept: text/event-stream" https://api.example/mcp
```

A server with no SSE stream returns 405 and `Allow: POST`.

Read-only initialize probe. The JSON-RPC method is `initialize`. The body does not contain `tools/call`:

```
curl --http1.1 -D - \
  -H "Accept: application/json, text/event-stream" \
  -H "Content-Type: application/json" \
  -H "MCP-Protocol-Version: 2025-03-26" \
  --data '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"readiness","version":"0"}}}' \
  https://api.example/mcp
```

`Accept` lists both content types because the revision allows the response to be `application/json` or `text/event-stream`. One JSON object is a complete result. Readiness uses `protocolVersion`, `capabilities`, and `serverInfo` from that result. The probe does not send `tools/call` or `tools/list` afterward.

Checked on an HTTP/1.1 listener. GET `/mcp` with `Accept: text/event-stream` returned:

```
HTTP/1.1 405 Method Not Allowed
Allow: POST
Content-Type: text/plain; charset=utf-8
Content-Length: 18
```

The body was the 18-byte text `Method Not Allowed`. POST `initialize` with the headers above returned HTTP/1.1 200, `Content-Type: application/json`, `Content-Length: 153`, and this body:

```
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-03-26", "capabilities": {}, "serverInfo": {"name": "readiness-fixture", "version": "0"}}}
```

The request method was `initialize`. `tools/call` was not sent. A 405 with `Allow: POST`, followed by that initialize result, is the ready signal for revision 2025-03-26. If the response includes `Mcp-Session-Id`, a later JSON-RPC call on that server would send it back. The readiness probe can drop the session. It still does not call a tool.

`MCP-Protocol-Version` is required on requests after `initialize`. This check also sent it on the initialize POST, and the listener accepted it. The version the server agrees to is `params.protocolVersion` in the JSON body. The revision tells servers to validate `Origin` on Streamable HTTP. This listener accepted the initialize POST with no `Origin` header.
