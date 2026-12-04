import assert from "node:assert/strict";
import { decodePaymentSignatureHeader, encodePaymentRequiredHeader } from "@x402/core/http";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { wrapFetchWithPayment, x402Client } from "@x402/fetch";

// Caller-approved terms fixed before the first request. All I/O below is in memory.
const expected = Object.freeze({
  method: "GET",
  url: "https://resource.invalid/brief",
  network: "eip155:8453",
  asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
  payTo: "0x0000000000000000000000000000000000001111",
  amount: "10000",
});
const capAtomic = "1000000"; // $1 USDC

async function exercise(quotedAmount) {
  let policyCalls = 0;
  let beforeSignCalls = 0;
  let signingCalls = 0;
  let signedFixtureRequests = 0;
  let fixtureRequests = 0;
  const inertStop = new Error("Inert fixture stopped before any network send");
  const refusal = `Exact amount mismatch: expected ${expected.amount}, received ${quotedAmount} atomic USDC.`;
  const signer = {
    address: "0x0000000000000000000000000000000000002222",
    async signTypedData({ domain, message }) {
      signingCalls++;
      assert.equal(domain.chainId, 8453);
      assert.equal(domain.verifyingContract, expected.asset);
      assert.equal(message.to, expected.payTo);
      assert.equal(message.value, BigInt(expected.amount));
      return `0x${"00".repeat(65)}`; // Deliberately invalid signature for the instrumented control
    },
  };
  const sameRail = terms => terms.scheme === "exact" && terms.network === expected.network &&
    terms.asset.toLowerCase() === expected.asset.toLowerCase() && terms.payTo.toLowerCase() === expected.payTo.toLowerCase();

  const client = new x402Client()
    .register(expected.network, new ExactEvmScheme(signer))
    .setSpendControls({ maxAmountPerPayment: "$1" })
    .registerPolicy((version, terms) => {
      policyCalls++;
      return version === 2 ? terms.filter(sameRail) : [];
    })
    .onBeforePaymentCreation(async ({ paymentRequired, selectedRequirements }) => {
      beforeSignCalls++;
      if (paymentRequired.resource?.url !== expected.url || !sameRail(selectedRequirements)) {
        return { abort: true, reason: "The selected resource or rail differs from the caller agreement." };
      }
      if (selectedRequirements.amount !== expected.amount) {
        return {
          abort: true,
          reason: `Exact amount mismatch: expected ${expected.amount}, received ${selectedRequirements.amount} atomic USDC.`,
        };
      }
    });

  const fixtureTransport = async request => {
    fixtureRequests++;
    assert.equal(request.method, expected.method);
    assert.equal(request.url, expected.url);
    assert.equal(request.redirect, "error");
    const signature = request.headers.get("payment-signature");
    if (signature) {
      signedFixtureRequests++;
      const payload = decodePaymentSignatureHeader(signature);
      assert.equal(payload.resource.url, expected.url);
      assert.equal(payload.accepted.amount, expected.amount);
      throw inertStop;
    }
    return new Response(null, {
      status: 402,
      headers: { "payment-required": encodePaymentRequiredHeader({
        x402Version: 2,
        resource: { url: expected.url },
        accepts: [{
          scheme: "exact", network: expected.network, asset: expected.asset, payTo: expected.payTo,
          amount: quotedAmount, maxTimeoutSeconds: 60, extra: { name: "USD Coin", version: "2" },
        }],
      }) },
    });
  };

  const fetchWithPayment = wrapFetchWithPayment(fixtureTransport, client);
  const isExpected = quotedAmount === expected.amount;
  let diagnostic;
  await assert.rejects(fetchWithPayment(expected.url, { method: expected.method, redirect: "error" }), error => {
    diagnostic = error.message;
    if (isExpected) return error === inertStop;
    return diagnostic === `Failed to create payment payload: Payment creation aborted: ${refusal}`;
  });
  assert.equal(policyCalls, 1);
  assert.equal(beforeSignCalls, 1);
  assert.equal(signingCalls, Number(isExpected));
  assert.equal(signedFixtureRequests, Number(isExpected));
  assert.equal(fixtureRequests, 1 + Number(isExpected));
  assert.ok(BigInt(quotedAmount) < BigInt(capAtomic));
  console.log(`${isExpected ? "inert control" : "refused"}: expected=${expected.amount} quoted=${quotedAmount} cap=${capAtomic}`);
  console.log(diagnostic);
  console.log(`policyCalls=${policyCalls} beforeSignCalls=${beforeSignCalls} signingCalls=${signingCalls} signedFixtureRequests=${signedFixtureRequests} networkRequests=0`);
}

await exercise("100000");
await exercise(expected.amount);
