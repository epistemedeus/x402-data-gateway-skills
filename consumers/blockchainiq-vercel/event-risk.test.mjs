import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test, { before } from "node:test";
import { generateText } from "ai";
import { MockLanguageModelV4 } from "ai/test";
import { z } from "zod";
import { createBuyerReceiver, createEventRiskTool, eventRiskCalendar, eventRiskOutput } from "./event-risk.mjs";

before(() => {
  globalThis.fetch = () => assert.fail("fixtures must use their injected transport");
});

const input = { days: 7, minImportance: 2 };
const url = "https://www.blockchainiq.co/api/x402/v1/event-risk?days=7&minImportance=2";
const baseOffer = {
  scheme: "exact",
  network: "eip155:8453",
  asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
  payTo: "0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e",
  amount: "50000",
  maxTimeoutSeconds: 300,
  extra: { name: "USD Coin", version: "2" },
};
const original = {
  url,
  amountAtomic: "50000",
  purposeId: "fixture-event-risk",
  intentId: `intent_${"a".repeat(24)}`,
  bindingId: `execbind_${"b".repeat(32)}`,
};
const reference = { purposeId: original.purposeId, intentId: original.intentId, bindingId: original.bindingId };
const receiptId = `sddr_${"c".repeat(64)}`;
const fixtureCalendar = {
  source: "Blockchain IQ",
  disclaimer: "Synthetic fixture.",
  terms: "https://www.blockchainiq.co/terms",
  count: 1,
  data: {
    from: "2026-01-01",
    days: 7,
    highImportance: 1,
    events: [{
      id: "fixture-release",
      date: "2026-01-03",
      time: "08:30",
      category: "Macro",
      region: "US",
      title: "Example statistics release",
      importance: 3,
      firm: true,
      source: "Fixture source",
      sourceUrl: "https://example.invalid/releases",
    }],
  },
};

function challengeResponse(change = () => {}) {
  const offer = {
    x402Version: 2,
    resource: { url, mimeType: "application/json" },
    accepts: [
      { ...baseOffer, network: "eip155:137" },
      structuredClone(baseOffer),
    ],
  };
  change(offer, offer.accepts[1]);
  return new Response(null, {
    status: 402,
    headers: { "payment-required": Buffer.from(JSON.stringify(offer)).toString("base64") },
  });
}

function unsignedFixtureFetch(change) {
  return async (target, init) => {
    assert.equal(target, url);
    assert.equal(init.method, "GET");
    assert.equal(init.redirect, "error");
    assert.equal(init.credentials, "omit");
    assert.equal(init.referrerPolicy, "no-referrer");
    assert.equal(init.body, undefined);
    assert.deepEqual([...new Headers(init.headers)], [["accept", "application/json"]]);
    return challengeResponse(change);
  };
}

async function invoke(eventRisk, args = input) {
  const model = new MockLanguageModelV4({
    doGenerate: {
      content: [{ type: "tool-call", toolCallId: "fixture-call", toolName: "eventRisk", input: JSON.stringify(args) }],
      finishReason: { unified: "tool-calls", raw: undefined },
      usage: { inputTokens: { total: 0 }, outputTokens: { total: 0 } },
      warnings: [],
    },
  });
  const result = await generateText({ model, prompt: "Inspect the calendar.", tools: { eventRisk }, maxRetries: 0 });
  assert.equal(model.doGenerateCalls.length, 1);
  assert.equal(result.toolResults.length, 1);
  return result.toolResults[0].output;
}

function buyerFixture(t, { body = Buffer.from(JSON.stringify(fixtureCalendar)) } = {}) {
  const stateDirectory = mkdtempSync(join(tmpdir(), "biq-event-risk-fixture-"));
  t.after(() => rmSync(stateDirectory, { recursive: true }));
  writeFileSync(join(stateDirectory, "ledger.json"), "fixture marker");
  const attempts = {};
  const row = {
    ...original,
    protocol: "x402",
    method: "GET",
    asset: baseOffer.asset,
    recipient: baseOffer.payTo,
    network: baseOffer.network,
    phase: "completed",
    terminal: {
      kind: "receipt",
      settled: true,
      outputValid: true,
      settlementState: "reconciled",
      httpStatus: 200,
      amountAtomic: "50000",
      receiptId,
    },
  };
  const durable = {
    loadDurableLedger(path) {
      assert.equal(path, stateDirectory);
      return { attempts };
    },
    readExecutionBody(attempt) {
      assert.equal(attempt.bindingId, original.bindingId);
      return body;
    },
  };
  return { attempts, row, receiveOriginal: createBuyerReceiver({ durable, stateDirectory }) };
}

test("Vercel invokes an unsigned tool by default with a checked Base quote", async () => {
  let calls = 0;
  const fetchImpl = unsignedFixtureFetch();
  const eventRisk = createEventRiskTool({
    fetchImpl(...args) {
      calls += 1;
      return fetchImpl(...args);
    },
  });
  assert.equal(calls, 0);
  const result = await invoke(eventRisk);
  assert.equal(calls, 1);
  assert.deepEqual(eventRiskOutput.parse(result), {
    status: "consent_required",
    offer: {
      url, method: "GET", protocol: "x402", network: "eip155:8453", scheme: "exact",
      asset: baseOffer.asset, recipient: baseOffer.payTo, amountAtomic: "50000",
    },
  });
});

test("model arguments cannot set URLs, credentials, consent or noncatalog input", async () => {
  const eventRisk = createEventRiskTool({ fetchImpl: () => assert.fail("unexpected network") });
  for (const args of [
    { ...input, url: "https://example.invalid" },
    { ...input, consent: true },
    { ...input, apiKey: "fake" },
    { ...input, days: 91 },
    { ...input, days: 1.5 },
    { ...input, minImportance: "2" },
  ]) await assert.rejects(eventRisk.execute(args));
  assert.throws(() => createEventRiskTool({ maxAtomic: 50_001 }));
  assert.throws(() => createEventRiskTool({ maxAtomic: 0.05 }));
});

test("the calendar exports a JSON Schema for the existing buyer output contract", () => {
  const schema = z.toJSONSchema(eventRiskCalendar, { io: "input" });
  assert.deepEqual(schema.required, ["source", "disclaimer", "terms", "count", "data"]);
  assert.deepEqual(schema.properties.data.required, ["from", "days", "events", "highImportance"]);
  assert.equal(schema.properties.data.properties.events.items.properties.date.format, "date");
});

test("rejects unsafe or malformed unsigned offers before approval or execution", async t => {
  const cases = [
    ["wrong exact query", offer => { offer.resource.url = url.replace("days=7", "days=8"); }, "route_mismatch"],
    ["credentialed URL", offer => { offer.resource.url = url.replace("//", "//user:pass@"); }, "route_mismatch"],
    ["wrong network", (_, offer) => { offer.network = "eip155:1"; }, "route_mismatch"],
    ["wrong asset", (_, offer) => { offer.asset = offer.payTo; }, "route_mismatch"],
    ["wrong payee", (_, offer) => { offer.payTo = offer.asset; }, "route_mismatch"],
    ["different transfer scheme", (_, offer) => { offer.extra.assetTransferMethod = "permit2"; }, "route_mismatch"],
    ["different settlement flow", (_, offer) => { offer.extra.paymentFlow = "pre-settlement"; }, "route_mismatch"],
    ["ambiguous Base offer", (offer, base) => { offer.accepts.push(base); }, "route_mismatch"],
    ["excessive signature lifetime", (_, offer) => { offer.maxTimeoutSeconds = 301; }, "route_mismatch"],
    ["over cap", (_, offer) => { offer.amount = "50001"; }, "price_cap"],
    ["fractional", (_, offer) => { offer.amount = "50000.1"; }, "malformed_challenge"],
    ["zero", (_, offer) => { offer.amount = "0"; }, "malformed_challenge"],
    ["wrong version", offer => { offer.x402Version = 1; }, "malformed_challenge"],
  ];
  for (const [name, mutate, reason] of cases) {
    await t.test(name, async () => {
      const eventRisk = createEventRiskTool({
        fetchImpl: unsignedFixtureFetch(mutate),
        payment: {
          original,
          receiveOriginal: () => ({ phase: "ready" }),
          requestConsent: () => assert.fail("unexpected consent"),
          executeAuthorized: () => assert.fail("unexpected execution"),
        },
      });
      assert.deepEqual(await eventRisk.execute(input), { status: "unavailable", reason });
    });
  }
  const lowerCap = createEventRiskTool({ fetchImpl: unsignedFixtureFetch(), maxAtomic: 49_999 });
  assert.equal((await lowerCap.execute(input)).reason, "price_cap");
});

test("rejects redirects, free/missing challenges and oversized headers", async () => {
  const redirected = challengeResponse();
  Object.defineProperty(redirected, "url", { value: "https://example.invalid/" });
  const cases = [
    [redirected, "route_mismatch"],
    [Response.redirect("https://example.invalid/"), "expected_402"],
    [new Response(null, { status: 200 }), "expected_402"],
    [new Response('{"x402Version":2}', { status: 402 }), "malformed_challenge"],
    [new Response(null, { status: 402, headers: { "payment-required": "A".repeat(16_385) } }), "malformed_challenge"],
    [new Response(null, { status: 402, headers: { "payment-required": "not, base64" } }), "malformed_challenge"],
  ];
  for (const [response, reason] of cases) {
    const eventRisk = createEventRiskTool({ fetchImpl: async () => response });
    assert.deepEqual(await eventRisk.execute(input), { status: "unavailable", reason });
  }
});

test("the unsigned deadline expires even if the transport ignores cancellation", async () => {
  const eventRisk = createEventRiskTool({ fetchImpl: () => new Promise(() => {}), timeoutMs: 20 });
  assert.deepEqual(await eventRisk.execute(input), { status: "unavailable", reason: "aborted" });
  const abort = AbortSignal.abort();
  const cancelled = createEventRiskTool({ fetchImpl: () => assert.fail("unexpected network") });
  assert.equal((await cancelled.execute(input, { abortSignal: abort })).reason, "aborted");
});

test("requires host consent, an explicit signer capability and exact original terms", async () => {
  const build = overrides => createEventRiskTool({
    fetchImpl: unsignedFixtureFetch(),
    payment: {
      original,
      receiveOriginal: () => ({ phase: "ready" }),
      requestConsent: () => false,
      executeAuthorized: () => assert.fail("unexpected execution"),
      ...overrides,
    },
  });
  assert.equal((await build({}).execute(input)).status, "consent_required");
  assert.equal((await build({ requestConsent: () => "true" }).execute(input)).status, "consent_required");
  assert.equal((await build({ executeAuthorized: undefined }).execute(input)).status, "signer_required");
  assert.equal((await build({ original: { ...original, amountAtomic: "49000" } }).execute(input)).reason, "original_amount_mismatch");
  assert.equal((await build({}).execute({ ...input, days: 8 })).reason, "original_request_mismatch");
  assert.equal((await build({ receiveOriginal: undefined }).execute(input)).status, "payment_unknown");
});

test("Vercel receives a structured calendar from the original reconciled fixture", async t => {
  const { attempts, row, receiveOriginal } = buyerFixture(t);
  let executions = 0;
  const eventRisk = createEventRiskTool({
    fetchImpl: unsignedFixtureFetch(),
    payment: {
      original, receiveOriginal,
      requestConsent(offer, context) {
        assert.equal(context.original.bindingId, original.bindingId);
        assert.equal(offer.amountAtomic, original.amountAtomic);
        return true;
      },
      executeAuthorized() {
        executions += 1;
        attempts[original.bindingId] = row;
      },
    },
  });
  const expected = { status: "ok", receiptId, calendar: fixtureCalendar };
  assert.deepEqual(eventRiskOutput.parse(await invoke(eventRisk)), expected);
  assert.deepEqual(await eventRisk.execute(input), expected);
  assert.equal(executions, 1);
});

test("lost submission result preserves the original and recovery only reads it", async t => {
  const { attempts, row, receiveOriginal } = buyerFixture(t);
  let probes = 0;
  let executions = 0;
  const fixtureFetch = unsignedFixtureFetch();
  const setup = {
    fetchImpl(...args) {
      probes += 1;
      return fixtureFetch(...args);
    },
    payment: {
      original, receiveOriginal,
      requestConsent: () => true,
      executeAuthorized() {
        executions += 1;
        attempts[original.bindingId] = { ...row, phase: "unknown" };
        throw new Error("synthetic lost result");
      },
    },
  };
  const unknown = { status: "payment_unknown", attempt: reference };
  const eventRisk = createEventRiskTool(setup);
  assert.deepEqual(await eventRisk.execute(input), unknown);
  assert.deepEqual(await eventRisk.execute(input), unknown);
  assert.deepEqual(await createEventRiskTool(setup).execute(input), unknown);
  attempts[original.bindingId] = { ...row, phase: "failed_reconciled" };
  assert.deepEqual(await eventRisk.execute(input), { status: "payment_failed_reconciled", attempt: reference });
  attempts[original.bindingId] = row;
  assert.equal((await eventRisk.execute(input)).status, "ok");
  assert.equal(probes, 1);
  assert.equal(executions, 1);
});

test("an in-flight or timed-out execution cannot trigger a second handoff", async () => {
  let started;
  const firstHandoff = new Promise(resolve => { started = resolve; });
  let executions = 0;
  const eventRisk = createEventRiskTool({
    fetchImpl: unsignedFixtureFetch(),
    timeoutMs: 50,
    payment: {
      original,
      receiveOriginal: () => ({ phase: "ready" }),
      requestConsent: () => true,
      executeAuthorized() {
        executions += 1;
        started();
        return new Promise(() => {});
      },
    },
  });
  const first = eventRisk.execute(input);
  await firstHandoff;
  assert.equal((await eventRisk.execute(input)).status, "payment_unknown");
  assert.equal((await first).status, "payment_unknown");
  assert.equal((await eventRisk.execute(input)).status, "payment_unknown");
  assert.equal(executions, 1);
});

test("same-purpose drift and paid output mismatches stay tied to original receiving", async t => {
  const fixture = { ...fixtureCalendar, count: 2 };
  const { attempts, row, receiveOriginal } = buyerFixture(t, { body: Buffer.from(JSON.stringify(fixture)) });
  const eventRisk = createEventRiskTool({
    fetchImpl: () => assert.fail("unexpected network"),
    payment: { original, receiveOriginal },
  });
  attempts[original.bindingId] = row;
  assert.deepEqual(await eventRisk.execute(input), { status: "paid_output_invalid", attempt: reference });
  attempts[original.bindingId] = { ...row, url: url.replace("days=7", "days=8") };
  assert.deepEqual(await eventRisk.execute(input), { status: "payment_unknown", attempt: reference });
  const missing = createBuyerReceiver({ durable: {}, stateDirectory: "/nonexistent-biq-state-fixture" });
  assert.deepEqual(missing(original), { phase: "unknown" });
});
