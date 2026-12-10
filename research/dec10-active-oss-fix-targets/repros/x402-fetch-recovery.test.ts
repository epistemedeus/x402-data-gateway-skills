import path from "node:path";
import { pathToFileURL } from "node:url";
import { expect, it } from "vitest";

const root = process.env.X402_ROOT ?? "/tmp/upstream/x402";
const fetchUrl = pathToFileURL(path.join(root, "typescript/packages/http/fetch/src/index.ts")).href;

function paymentIdentifier(payload: {
  extensions?: Record<string, unknown>;
  payload?: Record<string, unknown>;
}): unknown {
  return payload.extensions?.["payment-identifier"] ?? payload.payload?.paymentIdentifier ?? null;
}

it("ties a recovered payment retry to the same payment identifier (issue 4367 client path)", async () => {
  const { wrapFetchWithPayment } = await import(fetchUrl);
  const payloads: Array<{ id: string; extensions?: Record<string, unknown>; payload?: Record<string, unknown> }> = [];
  const client = {
    async createPaymentPayload() {
      const payload = { id: `payload-${payloads.length + 1}`, x402Version: 2, accepted: { scheme: "exact" } };
      payloads.push(payload);
      return payload;
    },
  };
  let calls = 0;
  const fetchImpl = async () => {
    calls += 1;
    if (calls === 1) {
      return new Response(
        JSON.stringify({
          x402Version: 2,
          resource: { url: "https://example.test/paid" },
          accepts: [{ scheme: "exact", network: "eip155:8453", amount: "1", asset: "0xusdc" }],
        }),
        { status: 402, headers: { "content-type": "application/json" } },
      );
    }
    return new Response("ok", { status: 200 });
  };
  const paid = wrapFetchWithPayment(fetchImpl as typeof fetch, client as never);
  const response = await paid("https://example.test/paid");
  expect(response.status).toBe(200);
  expect(payloads.length).toBe(2);
  expect(paymentIdentifier(payloads[0])).toBeTruthy();
  expect(paymentIdentifier(payloads[1])).toBe(paymentIdentifier(payloads[0]));
});
