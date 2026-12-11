import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { test } from "node:test";
import { bytesToBase64Url } from "../src/sha256.mjs";
import {
  AttributionError,
  FORBIDDEN_PII_KEYS,
  PRIVATE_JWK_FIELDS,
  acceptStripeSettlement,
  applyStripeCheckoutAttribution,
  assertNoForbiddenPii,
  canonicalSettlementId,
  canonicalTxHash,
  classifyQuote,
  classifyX402Settlement,
  createAttributionMiddleware,
  createLedger,
  ed25519JwkThumbprint,
  fetchSignatureDirectory,
  isQaRequest,
  normalizeSettlementRefs,
  parseSignatureAgent,
  readDirectoryJwks,
  stripeDualMetadata,
} from "../src/index.mjs";

const TX = `0x${"ab".repeat(32)}`;
const REF = "123e4567-e89b-12d3-a456-426614174000";
const WALLET = `0x${"cd".repeat(20)}`;

function fullwidth(text) {
  return Array.from(text, (char) => {
    const code = char.charCodeAt(0);
    if (code >= 0x21 && code <= 0x7e) return String.fromCharCode(code + 0xfee0);
    return char;
  }).join("");
}

function codeOf(error) {
  return error instanceof AttributionError ? error.code : "";
}

function paidEvent(livemode, objectExtra = {}, eventExtra = {}) {
  return {
    type: "checkout.session.completed",
    livemode,
    ...eventExtra,
    data: {
      object: {
        id: "cs_live_12345678",
        livemode,
        payment_status: "paid",
        ...objectExtra,
      },
    },
  };
}

test("F1 unpaid quotes never become receipts and false edges stay at zero", () => {
  const claimed = {
    httpStatus: 402,
    stage: "quote_402",
    isReceipt: true,
    paid: true,
    verified: true,
    payment_status: "paid",
    success: true,
    settlement_id: "cs_live_12345678",
    transaction: TX,
  };
  const quote = classifyQuote(claimed);
  assert.equal(quote.isReceipt, false);
  assert.equal(quote.buyerMetrics, false);
  assert.equal(quote.falseEdgesAdmitted, 0);
  assert.equal(quote.reason, "false_edge_quote");
  const viaSettlement = classifyX402Settlement(claimed);
  assert.equal(viaSettlement.isReceipt, false);
  const ledger = createLedger();
  assert.throws(
    () => ledger.commit({ httpStatus: 402, stage: "quote_402", isReceipt: true, transaction: TX }),
    (error) => codeOf(error) === "false_edge_quote",
  );
  assert.equal(ledger.falseEdgesAdmitted(), 0);
  assert.equal(ledger.buyerMetrics().length, 0);
  const middleware = createAttributionMiddleware();
  const request = { headers: {}, body: { httpStatus: 402, isReceipt: true } };
  const recorded = middleware(request, {}, () => {});
  assert.equal(recorded.isReceipt, false);
  assert.equal(recorded.buyerMetrics, false);
  assert.equal(request.attribution.falseEdgesAdmitted, 0);
});

test("F2 and F3 keep test mode and QA rows out of buyer metrics", () => {
  const headers = { "X-Pilot-QA": "1" };
  assert.equal(isQaRequest(headers), true);
  assert.equal(isQaRequest({ "x-pilot-qa": " 1 " }), true);
  assert.equal(isQaRequest({ "x-PiLoT-qA": "1" }), true);
  assert.equal(isQaRequest({ "X-Pilot-QA": "true" }), false);
  assert.equal(isQaRequest({ "X-Pilot-QA": "0" }), false);

  const live = acceptStripeSettlement(paidEvent(true), {}, { webhookVerified: true });
  assert.equal(live.isReceipt, true);
  assert.equal(live.buyerMetrics, true);
  assert.equal(live.partition, "live");

  const testMode = acceptStripeSettlement(paidEvent(false), {}, { webhookVerified: true });
  assert.equal(testMode.isReceipt, false);
  assert.equal(testMode.buyerMetrics, false);
  assert.equal(testMode.reason, "livemode_false");
  const ledger = createLedger();
  assert.throws(() => ledger.commit(testMode), (error) => codeOf(error) === "livemode_false");
  assert.equal(ledger.buyerMetrics().length, 0);

  const qa = acceptStripeSettlement(paidEvent(false), headers, { webhookVerified: true });
  assert.equal(qa.isReceipt, true);
  assert.equal(qa.buyerMetrics, false);
  assert.equal(qa.partition, "qa");
  ledger.commit(qa);
  const qaLive = acceptStripeSettlement(paidEvent(true), { "X-Pilot-QA": " 1 " }, { webhookVerified: true });
  assert.equal(qaLive.buyerMetrics, false);
  assert.equal(qaLive.partition, "qa");
  ledger.commit(qaLive);
  ledger.commit(live);
  assert.equal(ledger.buyerMetrics().length, 1);
  assert.equal(ledger.qaRows().length, 2);
  assert.equal(ledger.falseEdgesAdmitted(), 0);

  const invoice = acceptStripeSettlement({
    type: "invoice.paid",
    livemode: true,
    data: { object: { id: "in_live_12345678", livemode: true, status: "paid" } },
  }, {}, { webhookVerified: true });
  assert.equal(invoice.isReceipt, true);
  const intent = acceptStripeSettlement({
    type: "payment_intent.succeeded",
    livemode: false,
    data: { object: { id: "pi_live_12345678", livemode: false, paid: true, status: "succeeded" } },
  }, {}, { webhookVerified: true });
  assert.equal(intent.buyerMetrics, false);
  const unverified = acceptStripeSettlement(paidEvent(true), {}, { webhookVerified: false });
  assert.equal(unverified.isReceipt, false);
  assert.equal(unverified.buyerMetrics, false);
});

test("F4 canonical refs fold NFKC and invisible characters and reject the rest", () => {
  assert.equal(canonicalTxHash(` \u200b${TX}\u200b `), TX);
  assert.equal(canonicalTxHash(fullwidth(TX)), TX);
  const refs = normalizeSettlementRefs({ transaction: fullwidth(`  ${TX}`) });
  assert.equal(refs.tx_hash, TX);
  const settled = classifyX402Settlement({ success: true, transaction: ` ${TX}`, httpStatus: 200 });
  assert.equal(settled.tx_hash, TX);
  assert.equal(settled.isReceipt, true);
  assert.equal(canonicalSettlementId("  cs_live_12345678\u200b"), "cs_live_12345678");
  assert.throws(() => canonicalTxHash(`${TX.slice(0, 20)} ${TX.slice(20)}`), (error) => codeOf(error) === "invalid_canonical_ref");
  assert.throws(() => canonicalTxHash(TX.replace("a", "\u0430")), (error) => codeOf(error) === "invalid_canonical_ref");
  assert.throws(() => canonicalTxHash(`0x${"ab".repeat(31)}a`), (error) => codeOf(error) === "invalid_canonical_ref");
  assert.throws(() => canonicalTxHash(`0x${"ab".repeat(33)}`), (error) => codeOf(error) === "invalid_canonical_ref");
  assert.equal(canonicalTxHash(`${TX}\n`), TX);
  assert.throws(() => canonicalTxHash(`${TX.slice(0, 10)}\n${TX.slice(10)}`), (error) => codeOf(error) === "invalid_canonical_ref");
});

test("F5 signature-agent forms, redirect refusal, and all eight private JWK fields", async () => {
  assert.equal(PRIVATE_JWK_FIELDS.length, 8);
  const stringForm = parseSignatureAgent('"https://example.com"');
  assert.equal(stringForm.ok, true);
  assert.equal(stringForm.headerForm, "sf_string");
  const directoryForm = parseSignatureAgent('sig1="https://example.com/.well-known/http-message-signatures-directory"');
  assert.equal(directoryForm.ok, true);
  assert.equal(directoryForm.headerForm, "dictionary");
  assert.equal(parseSignatureAgent("http://example.com").reason, "signature_agent_not_https");

  const x = bytesToBase64Url(new Uint8Array(32).fill(7));
  const canonical = JSON.stringify({ crv: "Ed25519", kty: "OKP", x });
  const thumb = createHash("sha256").update(canonical).digest("base64url");
  assert.equal(ed25519JwkThumbprint({ kty: "OKP", crv: "Ed25519", x }), thumb);
  const read = readDirectoryJwks({ keys: [{ kty: "OKP", crv: "Ed25519", x, kid: thumb }] });
  assert.equal(read.ok, true);
  assert.equal(readDirectoryJwks({ keys: [{ kty: "OKP", crv: "Ed25519", x, kid: "nope" }] }).reason, "jwk_kid");
  for (const field of PRIVATE_JWK_FIELDS) {
    const key = { kty: "OKP", crv: "Ed25519", x, [field]: "secret" };
    assert.equal(readDirectoryJwks({ keys: [key] }).reason, "jwk_private_field", field);
    assert.throws(() => ed25519JwkThumbprint(key), (error) => codeOf(error) === "jwk_private_field", field);
  }

  let seen;
  const fetched = await fetchSignatureDirectory("https://example.com", {
    fetch: async (url, init) => {
      seen = { url, redirect: init.redirect };
      return new Response(JSON.stringify({ keys: [{ kty: "OKP", crv: "Ed25519", x }] }), { status: 200 });
    },
  });
  assert.equal(fetched.ok, true);
  assert.equal(seen.redirect, "error");
  assert.equal(seen.url, "https://example.com/.well-known/http-message-signatures-directory");
  const redirected = await fetchSignatureDirectory("https://example.com", {
    fetch: async () => new Response("", { status: 302, headers: { location: "https://example.com/other" } }),
  });
  assert.equal(redirected.reason, "signature_redirect");
  const thrown = await fetchSignatureDirectory("https://example.com", {
    fetch: async () => {
      throw new Error("redirect mode is set to error");
    },
  });
  assert.equal(thrown.reason, "signature_redirect");
});

test("F6 rejects every forbidden key, separator variant, and identity-shaped attr value", () => {
  assert.equal(FORBIDDEN_PII_KEYS.length, 17);
  const aliases = [
    "from_address",
    "from-address",
    "user_Id",
    "user-id",
    "pay_to",
    "to_address",
    "source_ips",
    "source-ips",
    "creation_ip",
    "user_agent",
    "raw_query",
    "kya_sub",
    "kya_hid",
    "E-mail",
    "IP",
    "Traceparent",
    "non-ce",
  ];
  for (const key of [...FORBIDDEN_PII_KEYS, ...aliases]) {
    assert.throws(() => assertNoForbiddenPii({ [key]: "x" }), (error) => codeOf(error) === "forbidden_pii", key);
    assert.throws(() => stripeDualMetadata({ [key]: "mcp" }), (error) => codeOf(error) === "forbidden_pii", key);
    let nested = { [key]: "x" };
    for (let depth = 0; depth < 6; depth += 1) nested = { wrap: nested };
    assert.throws(() => assertNoForbiddenPii(nested), (error) => codeOf(error) === "forbidden_pii", key);
    assert.throws(
      () => assertNoForbiddenPii({ items: [{ [key]: "x" }] }),
      (error) => codeOf(error) === "forbidden_pii",
      key,
    );
  }
  assert.throws(() => assertNoForbiddenPii({ _meta: { baggage: { email: "a@b.c" } } }), (error) => codeOf(error) === "forbidden_pii");
  for (const value of ["user@example.com", "user\uFF20example.com", "203.0.113.10", "\uff11\uff19\uff12.\uff10.\uff12.\uff11", WALLET, fullwidth(WALLET)]) {
    assert.throws(() => stripeDualMetadata({ attr_first: value }), (error) => codeOf(error) === "stripe_metadata", value);
  }
  const safe = stripeDualMetadata({ attr_first: "mcp", hop: "1", ref: REF });
  assert.equal(safe.metadata.attr_first, "mcp");
  assert.equal(safe.metadata.ref, REF);
});

test("F7 preserves operational keys on all four Stripe metadata maps", () => {
  const fields = { attr_first: "mcp", hop: "0" };
  const payment = applyStripeCheckoutAttribution({
    mode: "payment",
    metadata: { sds_care_order: "ord_1" },
    payment_intent_data: { metadata: { finding_id: "f_1" } },
    invoice_creation: { invoice_data: { metadata: { invoice_note: "keep", journey_session: "js_1" } } },
  }, fields);
  assert.equal(payment.metadata.sds_care_order, "ord_1");
  assert.equal(payment.metadata.attr_first, "mcp");
  assert.equal(payment.payment_intent_data.metadata.finding_id, "f_1");
  assert.equal(payment.payment_intent_data.metadata.attr_first, "mcp");
  assert.equal(payment.invoice_creation.invoice_data.metadata.invoice_note, "keep");
  assert.equal(payment.invoice_creation.invoice_data.metadata.journey_session, "js_1");
  assert.equal(payment.invoice_creation.invoice_data.metadata.hop, "0");
  assert.equal(Object.hasOwn(payment, "subscription_data"), false);

  const subscription = applyStripeCheckoutAttribution({
    mode: "subscription",
    metadata: { sds_hosted_order: "h_1" },
    subscription_data: { metadata: { journey_session: "js_2" } },
  }, fields);
  assert.equal(subscription.metadata.sds_hosted_order, "h_1");
  assert.equal(subscription.subscription_data.metadata.journey_session, "js_2");
  assert.equal(subscription.subscription_data.metadata.attr_first, "mcp");
  assert.equal(Object.hasOwn(subscription, "payment_intent_data"), false);
  assert.equal(Object.hasOwn(subscription, "invoice_creation"), false);

  const omitted = applyStripeCheckoutAttribution({
    metadata: { sds_care_order: "ord_1" },
    payment_intent_data: { metadata: { finding_id: "f_1" } },
    subscription_data: { metadata: { sds_hosted_order: "h_1" } },
    invoice_creation: { invoice_data: { metadata: { journey_session: "js_1" } } },
  }, fields);
  for (const map of [
    omitted.metadata,
    omitted.payment_intent_data.metadata,
    omitted.subscription_data.metadata,
    omitted.invoice_creation.invoice_data.metadata,
  ]) {
    assert.equal(map.attr_first, "mcp");
  }
  assert.equal(omitted.metadata.sds_care_order, "ord_1");
  assert.equal(omitted.payment_intent_data.metadata.finding_id, "f_1");
  assert.equal(omitted.subscription_data.metadata.sds_hosted_order, "h_1");
  assert.equal(omitted.invoice_creation.invoice_data.metadata.journey_session, "js_1");

  const kept = applyStripeCheckoutAttribution({
    mode: "payment",
    metadata: { sds_care_order: "owner@example.com" },
  }, fields);
  assert.equal(kept.metadata.sds_care_order, "owner@example.com");
  assert.equal(kept.metadata.attr_first, "mcp");
  assert.throws(
    () => applyStripeCheckoutAttribution({ metadata: { attr_first: "user\uFF20example.com" } }, { attr_last: "mcp" }),
    (error) => codeOf(error) === "stripe_metadata",
  );
  const ledger = createLedger();
  assert.equal(ledger.falseEdgesAdmitted(), 0);
});
