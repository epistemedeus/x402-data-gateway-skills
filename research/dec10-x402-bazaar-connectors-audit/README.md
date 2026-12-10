# x402 Bazaar and Claude connector audit, 2026-12-10

Public read-only audit for the Bazaar engineer and the Connector engineer. Contact is contact@neomorphic.io. This directory does not contain a Pilot key, a wallet, or a customer record.

The measurement file is `receipts/live-probe.json`. It was produced by `probe.py` on this Cursor Cloud VM. The probe sends GET, HEAD, and OPTIONS. It sends JSON-RPC `initialize`, `notifications/initialized`, and `tools/list`. It sends `tools/call` only for `search_resources` and `validate_endpoint` on `https://api.cdp.coinbase.com/platform/v2/x402/discovery/mcp`, and only when that tool's description says the call does not take payment. It does not send `proxy_tool_call` and it does not attach a payment.

The run is a synthetic read. It is not a demand count and not a revenue count.

Reproduce the offline check:

```bash
python3 research/dec10-x402-bazaar-connectors-audit/test_receipts.py
```

Re-running `probe.py` replaces the receipt. Update `GAP-LIST.md` to the new receipt before committing it. Do not open a pull request from this packet.
