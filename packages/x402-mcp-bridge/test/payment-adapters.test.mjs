import assert from "node:assert/strict";
import { test } from "node:test";
import { createCostGuard } from "../src/cost-guard.mjs";
import { createGuardedPaymentHeaders, inspectPaymentChallenge } from "../src/payment-adapters.mjs";

const PAYEE = `0x${"11".repeat(20)}`;
const OTHER = `0x${"22".repeat(20)}`;
const ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";

function x402Header(resourceUrl = "https://example.com/paid") {
  const payload = {
    x402Version: 2,
    resource: { url: resourceUrl, mimeType: "application/json" },
    accepts: [{
      scheme: "exact",
      network: "eip155:8453",
      asset: ASSET,
      amount: "10000",
      payTo: PAYEE,
      maxTimeoutSeconds: 60,
      extra: { name: "USD Coin", version: "2" },
    }],
  };
  return Buffer.from(JSON.stringify(payload)).toString("base64");
}

function mppHeader() {
  const request = Buffer.from(JSON.stringify({
    amount: "0.00312",
    currency: "USDC",
    recipient: PAYEE,
    network: "eip155:8453",
  })).toString("base64url");
  return `Payment id="challenge-1", realm="shop.example", method="tempo", intent="charge", request="${request}"`;
}

test("spend guard rejects session caps and unapproved recipients before a signer exists", () => {
  const session = createCostGuard({ maxSessionUsd: "0.02", maxPerCallUsd: "1", allowHosts: ["ok.test"] });
  const first = session.reserve({ amountUsdMicros: 15_000n, host: "ok.test" });
  assert.equal(first.ok, true);
  assert.equal(session.commit(first.id).ok, true);
  const second = session.reserve({ amountUsdMicros: 15_000n, host: "ok.test" });
  assert.equal(second.ok, false);
  assert.equal(second.reason, "session_cap");
  assert.equal(session.snapshot().sessionUsd, "0.015");

  const released = createCostGuard({ maxSessionUsd: "0.02", allowHosts: ["ok.test"] });
  const held = released.reserve({ amountUsdMicros: 15_000n, host: "ok.test" });
  assert.equal(released.release(held.id).ok, true);
  assert.equal(released.reserve({ amountUsdMicros: 15_000n, host: "ok.test" }).ok, true);

  const recipients = createCostGuard({ allowHosts: ["ok.test"], allowRecipients: [PAYEE] });
  const denied = recipients.reserve({ amountUsdMicros: 1_000n, host: "ok.test", recipient: OTHER });
  assert.equal(denied.ok, false);
  assert.equal(denied.reason, "recipient_denied");
  const allowed = recipients.evaluate({ amountUsdMicros: 1_000n, host: "ok.test", recipient: PAYEE.toUpperCase() });
  assert.equal(allowed.ok, true);
  const missing = recipients.reserve({ amountUsdMicros: 1_000n, host: "ok.test" });
  assert.equal(missing.reason, "recipient_denied");
});

test("x402 and MPP challenges dispatch through the official clients only after approval", async () => {
  const header = x402Header();
  const x402 = inspectPaymentChallenge({ paymentRequired: header });
  assert.equal(x402.ok, true);
  assert.equal(x402.adapter, "x402");
  assert.equal(x402.official.x402Version, 2);
  assert.equal(x402.official.accepts[0].payTo, PAYEE);
  assert.equal(x402.parsed.offer.priceUsd, "0.01");

  const raw = inspectPaymentChallenge({
    paymentRequired: JSON.stringify({ x402Version: 2, accepts: [{ amount: "1" }] }),
  });
  assert.equal(raw.ok, false);
  assert.equal(raw.reason, "x402_decode_failed");

  const mpp = inspectPaymentChallenge({ wwwAuthenticate: mppHeader() });
  assert.equal(mpp.ok, true);
  assert.equal(mpp.adapter, "mpp");
  assert.equal(mpp.official.method, "tempo");
  assert.equal(mpp.official.intent, "charge");
  assert.equal(mpp.official.request.recipient, PAYEE);
  assert.equal(mpp.parsed.offer.priceUsd, "0.00312");
  assert.equal(mpp.parsed.offer.payTo, PAYEE);

  let calls = 0;
  await assert.rejects(() => createGuardedPaymentHeaders({
    approved: false,
    protocol: "x402",
    official: x402.official,
    parsed: x402.parsed,
    challenge: header,
    resourceUrl: "https://example.com/paid",
    signer() {
      calls += 1;
      return { headers: { "PAYMENT-SIGNATURE": "should-not-run" } };
    },
  }), /spend_guard/);
  assert.equal(calls, 0);

  const signed = await createGuardedPaymentHeaders({
    approved: true,
    protocol: "x402",
    official: x402.official,
    parsed: x402.parsed,
    challenge: header,
    resourceUrl: "https://example.com/paid",
    signer(quote) {
      calls += 1;
      assert.equal(quote.protocol, "x402");
      assert.equal(quote.paymentRequired.x402Version, 2);
      assert.equal(quote.offer.payTo, PAYEE);
      return { headers: { "PAYMENT-SIGNATURE": "test-signature" } };
    },
  });
  assert.equal(calls, 1);
  assert.equal(signed["payment-signature"], "test-signature");

  const encoded = await createGuardedPaymentHeaders({
    approved: true,
    protocol: "x402",
    official: x402.official,
    parsed: x402.parsed,
    challenge: header,
    resourceUrl: "https://example.com/paid",
    signer() {
      return { x402Version: 2, payload: { signature: "abc" } };
    },
  });
  const decoded = JSON.parse(Buffer.from(encoded["payment-signature"], "base64").toString("utf8"));
  assert.equal(decoded.payload.signature, "abc");
  assert.equal(decoded.accepted.payTo, PAYEE);

  let mppCalls = 0;
  await assert.rejects(() => createGuardedPaymentHeaders({
    approved: false,
    protocol: "mpp",
    official: mpp.official,
    parsed: mpp.parsed,
    challenge: mppHeader(),
    resourceUrl: "https://shop.example/charge",
    signer() {
      mppCalls += 1;
      return { headers: { "Payment-Authorization": "nope" } };
    },
  }), /spend_guard/);
  assert.equal(mppCalls, 0);
  const mppHeaders = await createGuardedPaymentHeaders({
    approved: true,
    protocol: "mpp",
    official: mpp.official,
    parsed: mpp.parsed,
    challenge: mppHeader(),
    resourceUrl: "https://shop.example/charge",
    signer(quote) {
      mppCalls += 1;
      assert.equal(quote.paymentChallenge.method, "tempo");
      assert.equal(quote.offer.priceUsd, "0.00312");
      return { headers: { "Payment-Authorization": "mpp-credential" } };
    },
  });
  assert.equal(mppCalls, 1);
  assert.equal(mppHeaders["payment-authorization"], "mpp-credential");
});
