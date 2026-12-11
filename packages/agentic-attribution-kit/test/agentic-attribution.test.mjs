import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { generateKeyPairSync, sign } from "node:crypto";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const COMPETITOR_NAMES = [
  String.fromCharCode(104, 121, 114, 111, 115),
  String.fromCharCode(112, 101, 101, 99),
  String.fromCharCode(112, 114, 111, 102, 111, 117, 110, 100),
  String.fromCharCode(112, 111, 115, 116, 104, 111, 103),
];

import {
  FORBIDDEN_PII_KEYS,
  VENDOR_FEEDS,
  acceptStripeSettlement,
  applyStripeCheckoutAttribution,
  assertNoForbiddenPii,
  buildAttributionEvent,
  buildWebBotAuthBase,
  canonicalSettlementId,
  canonicalTxHash,
  classifyQuote,
  classifyX402Settlement,
  createAttributionMiddleware,
  createLedger,
  ed25519JwkThumbprint,
  loadVendorFeeds,
  matchVendorCidr,
  normalizeSettlementRefs,
  parseSignatureAgent,
  propagateMcpBaggage,
  readDirectoryJwks,
  readMcpBaggage,
  stripeDualMetadata,
  summarizeHops,
  verifyWebBotAuth,
} from "../agentic-attribution.mjs";

const TX = `0x${"ab".repeat(32)}`;
const ID = "cs_test_abcdefgh";
const REF = "123e4567-e89b-12d3-a456-426614174000";
const ZW = String.fromCodePoint(0x200b);

function fullwidth(text) {
  return [...text].map((ch) => String.fromCodePoint(ch.codePointAt(0) + 0xfee0)).join("");
}

function codeOf(error) {
  return error && error.code;
}

test("canonical settlement refs agree for space, invisible, and NFKC input", () => {
  const dirtyTx = ` ${ZW}${TX}${ZW} `;
  const dirtyId = `${ZW} ${ID} `;
  const wideTx = fullwidth(TX);
  assert.equal(canonicalTxHash(dirtyTx), TX);
  assert.equal(canonicalTxHash(wideTx), TX);
  assert.equal(canonicalSettlementId(dirtyId), ID);
  assert.equal(normalizeSettlementRefs({ tx_hash: dirtyTx, settlement_id: dirtyId }).tx_hash, TX);
  assert.equal(normalizeSettlementRefs({ transaction: wideTx }).tx_hash, TX);

  const x402 = classifyX402Settlement({
    success: true,
    transaction: dirtyTx,
    settlement_id: dirtyId,
    httpStatus: 200,
  });
  const built = buildAttributionEvent({
    success: true,
    transaction: ` ${TX}`,
    settlement_id: dirtyId,
    httpStatus: 200,
  });
  const stored = createLedger().commit({
    isReceipt: true,
    transaction: dirtyTx,
    settlement_id: dirtyId,
    livemode: true,
    httpStatus: 200,
    partition: "live",
  });
  const stripe = acceptStripeSettlement({
    livemode: true,
    type: "checkout.session.completed",
    data: { object: { id: dirtyId, livemode: true, payment_status: "paid" } },
  }, {}, { webhookVerified: true });

  assert.equal(x402.tx_hash, TX);
  assert.equal(x402.settlement_id, ID);
  assert.equal(built.tx_hash, TX);
  assert.equal(built.settlement_id, ID);
  assert.equal(stored.tx_hash, TX);
  assert.equal(stored.settlement_id, ID);
  assert.equal(stripe.settlement_id, ID);
  assert.equal(stripe.tx_hash, undefined);
});

test("invalid settlement refs reject with one code", () => {
  const brokenTx = `${TX.slice(0, 10)} ${TX.slice(10)}`;
  const brokenId = `${ID.slice(0, 4)} ${ID.slice(4)}`;
  const runs = [
    () => canonicalTxHash(brokenTx),
    () => canonicalTxHash(ZW),
    () => canonicalSettlementId(` ${ZW} `),
    () => canonicalSettlementId(brokenId),
    () => normalizeSettlementRefs({ tx_hash: brokenTx }),
    () => normalizeSettlementRefs({ settlement_id: brokenId }),
    () => classifyX402Settlement({ success: true, transaction: brokenTx, httpStatus: 200 }),
    () => buildAttributionEvent({ success: true, transaction: brokenTx, httpStatus: 200 }),
    () => createLedger().commit({
      isReceipt: true,
      transaction: brokenTx,
      livemode: true,
      httpStatus: 200,
    }),
    () => acceptStripeSettlement({
      livemode: true,
      data: { object: { id: brokenId, livemode: true, payment_status: "paid" } },
    }, {}, { webhookVerified: true }),
  ];
  for (const run of runs) {
    assert.throws(run, (error) => codeOf(error) === "invalid_canonical_ref");
  }
});

test("forbidden PII keys fail closed at the root, nested, and in arrays", () => {
  for (const key of FORBIDDEN_PII_KEYS) {
    assert.equal(FORBIDDEN_PII_KEYS.length, 17);
    assert.throws(() => assertNoForbiddenPii({ [key]: "x" }), (error) => codeOf(error) === "forbidden_pii");
    assert.throws(
      () => assertNoForbiddenPii({ channel: { nested: { [key]: "x" } } }),
      (error) => codeOf(error) === "forbidden_pii",
    );
    assert.throws(
      () => assertNoForbiddenPii({ rows: [{ [key]: "x" }] }),
      (error) => codeOf(error) === "forbidden_pii",
    );
    assert.throws(
      () => assertNoForbiddenPii({ [key.toUpperCase()]: "x" }),
      (error) => codeOf(error) === "forbidden_pii",
    );
    assert.throws(
      () => buildAttributionEvent({ [key]: "x", success: true, transaction: TX, httpStatus: 200 }),
      (error) => codeOf(error) === "forbidden_pii",
    );
    assert.throws(
      () => stripeDualMetadata({ [key]: "mcp" }),
      (error) => codeOf(error) === "forbidden_pii" || codeOf(error) === "stripe_metadata",
    );
  }
  assert.throws(() => assertNoForbiddenPii({ "user-agent": "raw" }), (error) => codeOf(error) === "forbidden_pii");
});

test("HTTP 402 quotes are not receipts", () => {
  const claimed = classifyQuote({ httpStatus: 402, isReceipt: true, transaction: TX });
  assert.equal(claimed.isReceipt, false);
  assert.equal(claimed.accepted, false);
  assert.equal(claimed.reason, "false_edge_quote");
  assert.equal(claimed.falseEdgesAdmitted, 0);
  const plain = classifyX402Settlement({ httpStatus: 402, success: true, transaction: TX, isReceipt: false });
  assert.equal(plain.isReceipt, false);
  assert.equal(plain.accepted, true);
  assert.equal(plain.falseEdgesAdmitted, 0);
  const unverified = classifyX402Settlement({
    httpStatus: 200,
    success: false,
    transaction: TX,
    isReceipt: true,
  });
  assert.equal(unverified.isReceipt, false);
  assert.equal(unverified.accepted, false);
  assert.equal(unverified.reason, "false_edge_unverified");
  const settled = classifyX402Settlement({
    httpStatus: 200,
    success: true,
    transaction: TX,
    payer: "payer-secret-value",
    payTo: "payto-secret-value",
  });
  assert.equal(settled.isReceipt, true);
  assert.equal(settled.buyerMetrics, true);
  assert.equal(settled.falseEdgesAdmitted, 0);
  const encoded = JSON.stringify(settled);
  assert.equal(encoded.includes("payer-secret-value"), false);
  assert.equal(encoded.includes("payto-secret-value"), false);
  assert.equal(Object.hasOwn(settled, "payer"), false);
  assert.equal(Object.hasOwn(settled, "payTo"), false);
});

test("livemode false stays out of the live buyer ledger", () => {
  const event = {
    livemode: false,
    type: "checkout.session.completed",
    data: {
      object: {
        id: ID,
        livemode: false,
        payment_status: "paid",
        customer_details: { name: "Ada" },
        metadata: { attr_first: "mcp" },
      },
    },
  };
  const blocked = acceptStripeSettlement(event, {}, { webhookVerified: true });
  assert.equal(blocked.accepted, false);
  assert.equal(blocked.reason, "livemode_false");
  assert.equal(blocked.isReceipt, false);
  assert.equal(blocked.ledger, "none");
  assert.equal(blocked.buyerMetrics, false);
  const ledger = createLedger();
  assert.throws(
    () => ledger.commit({
      isReceipt: true,
      settlement_id: ID,
      livemode: false,
      partition: "live",
      httpStatus: 200,
    }),
    (error) => codeOf(error) === "livemode_false",
  );
  assert.equal(ledger.buyerMetrics().length, 0);
  assert.equal(ledger.falseEdgesAdmitted(), 0);

  const qa = acceptStripeSettlement(event, { "X-Pilot-QA": "1" }, { webhookVerified: true });
  assert.equal(qa.accepted, true);
  assert.equal(qa.partition, "qa");
  assert.equal(qa.ledger, "qa");
  assert.equal(qa.buyerMetrics, false);
  assert.equal(qa.isReceipt, true);
  assert.equal(qa.qaExcluded, true);
  const qaLedger = createLedger();
  qaLedger.commit(qa);
  assert.equal(qaLedger.buyerMetrics().length, 0);
  assert.equal(qaLedger.qaRows().length, 1);

  const live = acceptStripeSettlement({
    livemode: true,
    type: "checkout.session.completed",
    data: {
      object: {
        id: ID,
        livemode: true,
        payment_status: "paid",
        customer_details: { email: "person@example.com" },
        metadata: { attr_first: "mcp" },
      },
    },
  }, { "x-pilot-qa": "1" }, { webhookVerified: true });
  assert.equal(live.partition, "qa");
  assert.equal(live.buyerMetrics, false);
  assert.equal(JSON.stringify(live).includes("person@example.com"), false);
  assert.throws(
    () => acceptStripeSettlement({
      livemode: true,
      data: {
        object: {
          id: ID,
          livemode: true,
          payment_status: "paid",
          metadata: { email: "person@example.com" },
        },
      },
    }, {}, { webhookVerified: true }),
    (error) => codeOf(error) === "forbidden_pii",
  );
  const unverified = acceptStripeSettlement({
    livemode: true,
    data: { object: { id: ID, livemode: true, payment_status: "paid" } },
  }, {});
  assert.equal(unverified.isReceipt, false);
  assert.equal(unverified.buyerMetrics, false);
  const missing = acceptStripeSettlement({
    data: { object: { id: ID, payment_status: "paid" } },
  }, {}, { webhookVerified: true });
  assert.equal(missing.reason, "livemode_missing");
  assert.equal(missing.isReceipt, false);
  assert.equal(missing.ledger, "none");
});

test("stripe helper sets both child metadata maps", () => {
  const fields = { attr_first: "mcp", attr_last: "direct", hop: "1", ref: REF };
  const dual = stripeDualMetadata(fields);
  assert.deepEqual(dual.payment_intent_data.metadata, dual.subscription_data.metadata);
  assert.deepEqual(dual.metadata, dual.payment_intent_data.metadata);
  assert.equal(dual.invoice_creation.invoice_data.metadata.ref, REF);
  assert.equal(dual.payment_intent_data.metadata.attr_first, "mcp");
  const unspecified = applyStripeCheckoutAttribution({ mode: undefined }, fields);
  assert.equal(unspecified.payment_intent_data.metadata.hop, "1");
  assert.equal(unspecified.subscription_data.metadata.attr_last, "direct");
  const payment = applyStripeCheckoutAttribution({ mode: "payment" }, fields);
  assert.equal(payment.payment_intent_data.metadata.attr_first, "mcp");
  assert.equal(payment.subscription_data, undefined);
  assert.equal(payment.invoice_creation.invoice_data.metadata.attr_first, "mcp");
  const subscription = applyStripeCheckoutAttribution({ mode: "subscription" }, fields);
  assert.equal(subscription.subscription_data.metadata.attr_first, "mcp");
  assert.equal(subscription.payment_intent_data, undefined);
});

test("fuzz counterexamples reject private jwk fields, disguised pii keys, and identity metadata", () => {
  const now = Math.floor(Date.now() / 1000);
  const { jwk } = signedRequest("sf_string", now);
  for (const field of ["d", "p", "q", "dp", "dq", "qi", "oth", "k"]) {
    assert.equal(
      readDirectoryJwks({ keys: [{ ...jwk, [field]: "secret" }] }).reason,
      "jwk_private_field",
      field,
    );
  }
  assert.equal(readDirectoryJwks({ keys: [jwk] }).ok, true);

  for (const key of [
    "from_address",
    "user-id",
    "user_Id",
    "from-address",
    "pay_to",
    "to_address",
    "sourceips",
    "creationip",
    "useragent",
    "rawquery",
    "kyasub",
    "kyahid",
  ]) {
    assert.throws(
      () => assertNoForbiddenPii({ [key]: "x" }),
      (error) => codeOf(error) === "forbidden_pii",
      key,
    );
    assert.throws(
      () => assertNoForbiddenPii({ channel: { nested: { [key]: "x" } } }),
      (error) => codeOf(error) === "forbidden_pii",
      key,
    );
  }

  const email = ["ada", "example.com"].join("@");
  assert.throws(
    () => applyStripeCheckoutAttribution({}, { attr_first: email }),
    (error) => codeOf(error) === "stripe_metadata",
  );
  assert.throws(
    () => applyStripeCheckoutAttribution({ metadata: { attr_first: email } }, { hop: "1" }),
    (error) => codeOf(error) === "stripe_metadata",
  );
  assert.throws(
    () => stripeDualMetadata({ attr_first: "203.0.113.10" }),
    (error) => codeOf(error) === "stripe_metadata",
  );
  assert.throws(
    () => applyStripeCheckoutAttribution({ mode: "payment" }, { attr_last: `0x${"ab".repeat(20)}` }),
    (error) => codeOf(error) === "stripe_metadata",
  );

  const fields = { attr_first: "mcp", hop: "1", ref: REF };
  const payment = applyStripeCheckoutAttribution({
    mode: "payment",
    payment_intent_data: { metadata: { sds_care_order: "ord_1", finding_id: "find_1" } },
  }, fields);
  assert.equal(payment.payment_intent_data.metadata.sds_care_order, "ord_1");
  assert.equal(payment.payment_intent_data.metadata.finding_id, "find_1");
  assert.equal(payment.payment_intent_data.metadata.attr_first, "mcp");
  assert.equal(payment.payment_intent_data.metadata.hop, "1");
  assert.equal(payment.subscription_data, undefined);

  const omitted = applyStripeCheckoutAttribution({
    payment_intent_data: { metadata: { sds_care_order: "ord_pi", finding_id: "find_pi" } },
    subscription_data: { metadata: { sds_care_order: "ord_sub", finding_id: "find_sub" } },
  }, fields);
  assert.equal(omitted.payment_intent_data.metadata.sds_care_order, "ord_pi");
  assert.equal(omitted.payment_intent_data.metadata.finding_id, "find_pi");
  assert.equal(omitted.subscription_data.metadata.sds_care_order, "ord_sub");
  assert.equal(omitted.subscription_data.metadata.finding_id, "find_sub");
  assert.equal(omitted.payment_intent_data.metadata.attr_first, "mcp");
  assert.equal(omitted.subscription_data.metadata.ref, REF);

  const subscription = applyStripeCheckoutAttribution({
    mode: "subscription",
    subscription_data: { metadata: { sds_care_order: "ord_s", finding_id: "find_s" } },
  }, { attr_last: "direct" });
  assert.equal(subscription.subscription_data.metadata.sds_care_order, "ord_s");
  assert.equal(subscription.subscription_data.metadata.finding_id, "find_s");
  assert.equal(subscription.subscription_data.metadata.attr_last, "direct");
  assert.equal(subscription.payment_intent_data, undefined);
});

test("MCP baggage keeps hop and ref and rejects other keys", () => {
  const dirtyRef = ` ${REF}${ZW}`;
  const propagated = propagateMcpBaggage({ hop: "1", ref: dirtyRef });
  assert.deepEqual(propagated, { _meta: { baggage: { hop: 1, ref: REF } } });
  assert.deepEqual(readMcpBaggage({ _meta: { baggage: { hop: 2, ref: REF } } }), { hop: 2, ref: REF });
  assert.throws(
    () => propagateMcpBaggage({ hop: 1, ref: REF, color: "blue" }),
    (error) => codeOf(error) === "baggage_unknown_key",
  );
  assert.throws(
    () => readMcpBaggage({ _meta: { baggage: { hop: 1, userId: "abc" } } }),
    (error) => codeOf(error) === "forbidden_pii",
  );
  assert.throws(
    () => propagateMcpBaggage({ hop: 9, ref: REF }),
    (error) => codeOf(error) === "baggage_hop",
  );
});

test("vendor prefix match keeps the address out of the result", async () => {
  assert.equal(VENDOR_FEEDS.length, 9);
  const urls = new Set(VENDOR_FEEDS.map((feed) => feed.url));
  assert.equal(urls.size, 9);
  assert.equal(urls.has("https://claude.com/.well-known/sail"), true);
  assert.equal(urls.has("https://developers.google.com/static/crawling/ipranges/user-triggered-agents.json"), true);
  const tables = [{
    id: "openai-chatgpt-user",
    org: "openai",
    role: "ai_live_user_agent",
    prefixes: ["203.0.113.0/24", "2001:db8::/32"],
  }];
  const hit = matchVendorCidr("203.0.113.10", tables);
  assert.equal(hit.verifiedBotOrg, "openai");
  assert.equal(hit.matched, true);
  assert.equal(JSON.stringify(hit).includes("203.0.113.10"), false);
  assert.equal(matchVendorCidr("203.0.113.20", [{ ...tables[0], prefixes: ["203.0.113.0/28"] }]).matched, false);
  assert.equal(matchVendorCidr("2001:db8::1", tables).matched, true);
  const anthropic = matchVendorCidr("203.0.113.9", [{
    id: "anthropic-bots",
    org: "anthropic",
    role: "anthropic_shared",
    prefixes: ["203.0.113.0/24"],
  }], { uaClass: "Claude-SearchBot" });
  assert.equal(anthropic.actorClass, "ai_search_crawler");
  assert.equal(anthropic.verifiedBotOrg, "anthropic");
  const rawClass = matchVendorCidr("203.0.113.9", tables, { uaClass: "Mozilla/5.0 (raw)" });
  assert.equal(rawClass.matched, false);
  assert.equal(JSON.stringify(rawClass).includes("Mozilla"), false);

  const calls = [];
  const loaded = await loadVendorFeeds({
    fetchImpl: async (url, init) => {
      calls.push({ url, redirect: init.redirect, method: init.method });
      if (url.includes("/.well-known/sail")) {
        return { status: 302, text: async () => "" };
      }
      return {
        status: 200,
        text: async () => JSON.stringify({ prefixes: [{ ipv4Prefix: "198.51.100.0/24" }] }),
      };
    },
  });
  assert.equal(calls.length, 9);
  assert.equal(calls.every((call) => call.redirect === "error" && call.method === "GET"), true);
  assert.equal(loaded.failures.some((item) => item.id === "anthropic-sail" && item.reason === "redirect_refused"), true);
  assert.equal(loaded.tables.some((table) => table.id === "anthropic-sail"), false);
  const loadedHit = loaded.match("198.51.100.8");
  assert.equal(loadedHit.matched, true);
  assert.equal(JSON.stringify(loadedHit).includes("198.51.100.8"), false);
});

test("five hop fixture stays an open non-receipt", () => {
  const doc = JSON.parse(readFileSync(new URL("../fixtures/valid/fixture-five-hop-open.json", import.meta.url), "utf8"));
  const summary = summarizeHops(doc.hops);
  assert.equal(summary.touch_count, 2);
  assert.equal(summary.earliest_touch, "hop-play-ok");
  assert.equal(summary.latest_touch, "hop-mcp-handle");
  assert.equal(summary.page_string_match, true);
  assert.equal(summary.click_id_string_match, true);
  assert.equal(summary.signature_agent_claims, 1);
  assert.equal(summary.session_headers_ignored, 1);
  assert.equal(summary.identity_attached, 0);
  assert.equal(summary.settlement_events, 0);
  assert.equal(summary.isReceipt, false);
  assert.equal(summary.falseEdgesAdmitted, 0);
  assert.equal(summary.closed_attribution, false);
  const bare = JSON.parse(readFileSync(new URL("../fixtures/valid/fixture-signature-bare-string.json", import.meta.url), "utf8"));
  assert.equal(summarizeHops(bare.hops).signature_agent_bare_string, 1);
});

function directoryFetch(jwk, status = 200) {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, redirect: init.redirect, method: init.method });
    return {
      status,
      type: status >= 300 && status < 400 ? "basic" : "basic",
      text: async () => JSON.stringify({ keys: [jwk] }),
    };
  };
  return { calls, fetchImpl };
}

function signedRequest(headerForm, now) {
  const { publicKey, privateKey } = generateKeyPairSync("ed25519");
  const jwk = publicKey.export({ format: "jwk" });
  const keyid = ed25519JwkThumbprint(jwk);
  const created = now - 5;
  const expires = now + 300;
  const agent = headerForm === "dictionary"
    ? "sig1=\"https://bot.example\""
    : "\"https://bot.example\"";
  const covered = headerForm === "dictionary"
    ? "\"signature-agent\";key=\"sig1\""
    : "\"signature-agent\"";
  const signatureInput = `sig1=("@authority" ${covered});created=${created};keyid="${keyid}";alg="ed25519";expires=${expires};tag="web-bot-auth"`;
  const request = {
    method: "GET",
    authority: "example.com",
    path: "/mcp",
    headers: {
      "signature-agent": agent,
      "signature-input": signatureInput,
    },
  };
  const base = buildWebBotAuthBase(request, { now });
  const raw = sign(null, Buffer.from(base), privateKey);
  request.headers.signature = `sig1=:${Buffer.from(raw).toString("base64")}:`;
  return { request, jwk, privateKey };
}

test("web bot auth accepts dictionary and sf_string, refuses redirects, and rejects private JWK d", async () => {
  const now = Math.floor(Date.now() / 1000);
  for (const headerForm of ["dictionary", "sf_string"]) {
    const { request, jwk } = signedRequest(headerForm, now);
    const { calls, fetchImpl } = directoryFetch(jwk);
    const result = await verifyWebBotAuth(request, { fetchImpl, now, clockSkewSeconds: 0 });
    assert.equal(result.verified, true, headerForm);
    assert.equal(result.headerForm, headerForm);
    assert.equal(result.isReceipt, false);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].redirect, "error");
    assert.equal(calls[0].method, "GET");
    assert.equal(calls[0].url, "https://bot.example/.well-known/http-message-signatures-directory");
    assert.equal(Object.hasOwn(result, "nonce"), false);
  }

  const parsedDict = parseSignatureAgent("g=\"https://agent.bot.goog\"");
  assert.equal(parsedDict.ok, true);
  assert.equal(parsedDict.headerForm, "dictionary");
  const parsedString = parseSignatureAgent("\"https://chatgpt.com\"");
  assert.equal(parsedString.ok, true);
  assert.equal(parsedString.headerForm, "sf_string");
  assert.equal(parseSignatureAgent("\"http://bot.example\"").reason, "signature_agent_not_https");
  assert.equal(parseSignatureAgent("https://bot.example").ok, false);

  const fresh = signedRequest("sf_string", now);
  const redirectCalls = [];
  const redirected = await verifyWebBotAuth(fresh.request, {
    now,
    clockSkewSeconds: 0,
    fetchImpl: async (url, init) => {
      redirectCalls.push({ url, redirect: init.redirect });
      return { status: 302, headers: { location: "https://evil.example/collect" }, text: async () => "{\"keys\":[]}" };
    },
  });
  assert.equal(redirected.verified, false);
  assert.equal(redirected.reason, "redirect_refused");
  assert.equal(redirectCalls.length, 1);
  assert.equal(redirectCalls[0].redirect, "error");
  assert.equal(redirectCalls[0].url.includes("evil.example"), false);

  const privateMaterial = { ...fresh.jwk, d: "private-material-field" };
  assert.equal(readDirectoryJwks({ keys: [privateMaterial] }).reason, "jwk_private_field");
  assert.equal(readDirectoryJwks({
    keys: [fresh.jwk, { kty: "OKP", crv: "Ed25519", x: fresh.jwk.x, d: "other" }],
  }).reason, "jwk_private_field");
  const rejected = await verifyWebBotAuth(fresh.request, {
    now,
    clockSkewSeconds: 0,
    fetchImpl: async () => ({ status: 200, text: async () => JSON.stringify({ keys: [privateMaterial] }) }),
  });
  assert.equal(rejected.verified, false);
  assert.equal(rejected.reason, "jwk_private_field");

  const tampered = signedRequest("dictionary", now);
  tampered.request.headers.signature = `sig1=:${Buffer.from(sign(null, Buffer.from("other-base"), generateKeyPairSync("ed25519").privateKey)).toString("base64")}:`;
  const bad = await verifyWebBotAuth(tampered.request, {
    now,
    clockSkewSeconds: 0,
    fetchImpl: async (_url, init) => {
      assert.equal(init.redirect, "error");
      return { status: 200, text: async () => JSON.stringify({ keys: [tampered.jwk] }) };
    },
  });
  assert.equal(bad.verified, false);
  assert.equal(bad.reason, "bad_signature");
});

test("middleware partitions QA and does not store the matched address", () => {
  const logs = [];
  const original = console.log;
  console.log = (...args) => logs.push(args.map(String).join(" "));
  try {
    const middleware = createAttributionMiddleware({
      brand: "neomorphic",
      vendorTables: [{
        id: "openai-chatgpt-user",
        org: "openai",
        role: "ai_live_user_agent",
        prefixes: ["203.0.113.0/24"],
      }],
      resolveAddress() {
        return "203.0.113.44";
      },
    });
    const req = { headers: {}, body: { _meta: { baggage: { hop: 0, ref: REF } } } };
    const record = middleware(req, {}, () => {});
    assert.equal(record.verifiedBotOrg, "openai");
    assert.equal(record.isReceipt, false);
    assert.equal(record.buyerMetrics, false);
    assert.equal(record.baggage.hop, 0);
    assert.equal(JSON.stringify(record).includes("203.0.113.44"), false);
    const qa = middleware({ headers: { "X-Pilot-QA": "1" }, body: {} }, {}, () => {});
    assert.equal(qa.partition, "qa");
    assert.equal(qa.buyerMetrics, false);
    assert.equal(qa.evidenceTier, "QA_EXCLUDED");
    const quote = middleware({ headers: {}, body: { httpStatus: 402, isReceipt: true } }, {}, () => {});
    assert.equal(quote.isReceipt, false);
    assert.equal(quote.reason, "false_edge_quote");
    assert.equal(quote.falseEdgesAdmitted, 0);
    let nextError = null;
    const rejected = middleware({
      headers: {},
      body: { _meta: { baggage: { hop: 1, ref: REF, traceparent: "00-aa" } } },
    }, {}, (error) => {
      nextError = error;
    });
    assert.equal(rejected, undefined);
    assert.equal(nextError.code, "forbidden_pii");
  } finally {
    console.log = original;
  }
  assert.equal(logs.length, 0);
});

test("buyer ledger dedupes one verified settlement and admits zero false edges", () => {
  const ledger = createLedger();
  const first = ledger.commit(classifyX402Settlement({ success: true, transaction: TX, httpStatus: 200 }));
  const second = ledger.commit(classifyX402Settlement({ success: true, transaction: ` ${TX}`, httpStatus: 200 }));
  assert.equal(first.tx_hash, TX);
  assert.equal(second.tx_hash, TX);
  assert.equal(ledger.buyerMetrics().length, 1);
  assert.equal(ledger.falseEdgesAdmitted(), 0);
  assert.throws(
    () => ledger.commit({ httpStatus: 402, stage: "quote_402", isReceipt: true, transaction: TX }),
    (error) => codeOf(error) === "false_edge_quote",
  );
  assert.equal(ledger.buyerMetrics().length, 1);
});

test("package copy stays plain ASCII without price leaks or non-canonical contact", () => {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  const files = [];
  walk(root, files);
  const banned = [
    ["contact", "samedaydesk.com"].join("@"),
    ["support", "ein.llc"].join("@"),
    ["$", "49"].join(""),
  ];
  for (const path of files) {
    const text = readFileSync(path);
    assert.equal(text.includes(Buffer.from([0xe2, 0x80, 0x94])), false, path);
    assert.equal(text.includes(Buffer.from([0xe2, 0x80, 0x93])), false, path);
    const source = text.toString("utf8");
    for (const token of banned) assert.equal(source.includes(token), false, `${path} ${token}`);
  }
  const owned = [
    join(root, "agentic-attribution.mjs"),
    join(root, "package.json"),
    join(root, "test", "agentic-attribution.test.mjs"),
    join(root, "README.md"),
  ];
  for (const path of owned) {
    const source = readFileSync(path, "utf8").toLowerCase();
    assert.equal(/^[\u0000-\u007f]*$/.test(source), true, path);
    for (const name of COMPETITOR_NAMES) assert.equal(source.includes(name), false, path);
  }
});

test("npm pack ships only competitor-free public files", () => {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  const raw = execFileSync(
    "npm",
    ["pack", "--dry-run", "--json", "--ignore-scripts"],
    {
      cwd: root,
      encoding: "utf8",
      env: { ...process.env, npm_config_loglevel: "error" },
    },
  );
  const start = raw.indexOf("[");
  const parsed = JSON.parse(start === -1 ? raw : raw.slice(start));
  const entry = Array.isArray(parsed) ? parsed[0] : parsed;
  const files = entry.files.map((file) => String(file.path).replace(/^\.?\//, "").replace(/^package\//, ""));
  const exact = new Set([
    "agentic-attribution.mjs",
    "LICENSE",
    "README.md",
    "package.json",
    "bench/benchmark.py",
    "bench/test_benchmark.py",
  ]);
  const blocked = [
    "ARCHITECT.md",
    "EVIDENCE.md",
    "bench/live_receipt.py",
    "receipts/ci-receipt.json",
    "receipts/live-fetch-receipt.json",
  ];
  assert.ok(files.length > 0);
  for (const rel of blocked) assert.equal(files.includes(rel), false, rel);
  for (const rel of files) {
    const allowed = exact.has(rel)
      || rel.startsWith("schema/")
      || rel.startsWith("fixtures/")
      || rel.startsWith("test/");
    assert.equal(allowed, true, rel);
    assert.equal(rel.startsWith("receipts/"), false, rel);
    const text = readFileSync(join(root, rel)).toString("utf8").toLowerCase();
    for (const name of COMPETITOR_NAMES) {
      assert.equal(text.includes(name), false, `${rel} mentions ${name}`);
    }
  }
  for (const rel of exact) assert.equal(files.includes(rel), true, rel);
  assert.equal(files.includes("schema/agentic-attribution-journey.schema.json"), true);
  assert.equal(files.includes("test/agentic-attribution.test.mjs"), true);
});

function walk(dir, out) {
  for (const name of readdirSync(dir)) {
    if (name === "node_modules" || name === "__pycache__") continue;
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, out);
    else out.push(path);
  }
}
