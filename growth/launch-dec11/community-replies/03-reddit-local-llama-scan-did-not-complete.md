# r/LocalLLaMA

posted: false

Context string, forum topic 1429415: `The latest scan did not complete`

## Reply

We watched this one today. The portal rescan returned HTTP 200, and the origin logged no scan request. The scanner never opened a socket. A server bound to `127.0.0.1`, a LAN address, or a tunnel that only your laptop can reach will sit in that state forever. The portal has nothing to time out against except itself.

Checks that tell you the scanner can actually arrive:

```bash
curl -sS -D - --http1.1 --max-redirs 0 --max-time 6 \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "MCP-Protocol-Version: 2025-11-25" \
  --data '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"scan","version":"0"}}}' \
  https://YOUR_PUBLIC_HOST/mcp
```

Run that from a network that is not your machine (a VM, a second host, a CI runner). You want an HTTP response, not a timeout. Then confirm `tools/list` works on the same URL and that every tool has boolean `readOnlyHint`.

A local model can keep using a stdio server. The hosted scanner cannot. Give the scanner the public URL, and keep the local process for the local runtime.

Of 959 Dec 11 MCP hosts we checked this morning, 594 passed `initialize` and 556 passed `tools/list`. The hosts that fail this error are the ones the scanner never reached, which is a smaller problem than a bad tool schema, and it is fixed by the URL.

Checker, read-only, no payment sent:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/4303326618ddee47e0bef38468d51fa0a00d4f98/packages/wire-conformance-doctor
