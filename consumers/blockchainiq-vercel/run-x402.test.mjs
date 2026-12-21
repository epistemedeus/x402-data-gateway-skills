import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import test from "node:test";
import {
  decodePaymentSignatureHeader, encodePaymentRequiredHeader, encodePaymentResponseHeader,
} from "@x402/core/http";
import { runX402, runX402Cli } from "./run-x402.mjs";

const origin = "https://www.blockchainiq.co";
const briefUrl = `${origin}/api/x402/v1/brief`;
const eventUrl = `${origin}/api/x402/v1/event-risk?days=7&minImportance=2`;
const network = "eip155:8453";
const asset = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const recipient = "0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e";
const payer = "0x0000000000000000000000000000000000001111";
const signature = `0x${"00".repeat(65)}`;
const transaction = `0x${"ab".repeat(32)}`;
const partnerFixture = "synthetic-partner-never-transmitted-outside-fixture";
const common = { source: "Blockchain IQ", disclaimer: "Synthetic response", terms: `${origin}/terms` };
const brief = {
  ...common, flagCount: 1, eventCount: 0,
  data: {
    asOf: "2026-11-25T07:10:24.000Z",
    coins: [
      { coinId: "bitcoin", symbol: "btc", price: 80000, change24h: 0, change7d: -2, change30d: null, marketCapRank: 1, priceSource: "biq" },
    ],
    events: [], flags: ["Fixture flag"],
  },
};
const eventRisk = {
  ...common, count: 1,
  data: {
    from: "2026-11-25", days: 7, highImportance: 1,
    events: [{
      id: "synthetic", date: "2026-11-26", time: "12:30", category: "Macro", region: "US",
      title: "Fixture event", importance: 3, firm: true, source: "Fixture", sourceUrl: "https://example.invalid/calendar",
    }],
  },
};

function quote(url = briefUrl, amount = "10000", example = brief) {
  const terms = { scheme: "exact", amount, maxTimeoutSeconds: 300, extra: { name: "USD Coin", version: "2" } };
  return {
    x402Version: 2,
    error: "Payment required",
    resource: { url, mimeType: "application/json", description: "Synthetic fixture" },
    accepts: [
      { ...structuredClone(terms), network: "eip155:137", asset: "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", payTo: recipient },
      { ...structuredClone(terms), network, asset, payTo: recipient },
      {
        ...terms, network: "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp",
        asset: "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
        payTo: "HJF8qQWbgwHM3yzVSnsGDupTaZ2mfpjwwyzUfgqwvZUu",
        extra: { feePayer: "BENrLoUbndxoNMUS5JXApGMtNykLjFXXixMtpDwDR9SP" },
      },
    ],
    extensions: {
      bazaar: {
        info: { input: { type: "http", queryParams: url === briefUrl ? {} : { days: 7, minImportance: 2 }, method: "GET" },
          output: { type: "json", example: structuredClone(example) } },
        schema: { type: "object" },
      },
    },
  };
}

const challenge = offer => new Response("{}", {
  status: 402,
  headers: { "payment-required": encodePaymentRequiredHeader(offer) },
});
const wireReceipt = patch => encodePaymentResponseHeader({ success: true, transaction, network, payer, ...patch });
const output = (body, receipt = wireReceipt({}), status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: {
    "content-type": "application/json; charset=utf-8",
    ...(receipt ? { "payment-response": receipt } : {}),
  },
});

function file(t) {
  const dir = mkdtempSync(join(tmpdir(), "biq-x402-fixture-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return join(dir, "attempt.json");
}

function executeArgs(path, url = briefUrl, amount = "10000") {
  return ["--execute", "--url", url, "--origin", origin, "--network", network, "--asset", asset,
    "--recipient", recipient, "--max-atomic", amount, "--attempt-file", path];
}

const forbidden = () => assert.fail("Unexpected use of signer, transport or partner key");
const offline = { fetchImpl: forbidden, getSigner: forbidden, getPartnerKey: forbidden };
const read = path => JSON.parse(readFileSync(path, "utf8"));
const checkSha256 = body => createHash("sha256").update(body).digest("hex");

function sdkFixture(path, { offer = quote(), reply = () => output(brief), partnerKey } = {}) {
  const requests = [];
  const typedData = [];
  return {
    requests, typedData,
    getPartnerKey: () => partnerKey,
    getSigner: async () => ({
      address: payer,
      signTypedData: async message => {
        const row = read(path);
        assert.equal(row.response, null);
        assert.equal(row.authorizationNonce, null);
        assert.equal(row.binding.amountAtomic, String(message.message.value));
        typedData.push(message);
        return signature;
      },
    }),
    fetchImpl: async request => {
      requests.push(request);
      assert.equal(request.url, offer.resource.url);
      assert.equal(request.method, "GET");
      assert.equal(request.redirect, "error");
      assert.equal(request.credentials, "omit");
      assert.ok(request.headers.get("x-biq-partner-key") === (partnerKey ?? null), "Unexpected partner header");
      assert.equal(request.headers.has("x-biq-partner"), false);
      assert.equal(request.headers.get("x-payment"), null);
      const payment = request.headers.get("payment-signature");
      if (requests.length === 1) {
        assert.equal(payment, null);
        return challenge(offer);
      }
      assert.equal(requests.length, 2);
      const payload = decodePaymentSignatureHeader(payment);
      const row = read(path);
      assert.equal(payload.x402Version, 2);
      assert.equal(payload.resource.url, row.binding.url);
      assert.equal(payload.payload.signature, signature);
      assert.equal(payload.accepted.network, network);
      assert.equal(payload.accepted.asset, asset);
      assert.equal(payload.accepted.payTo, recipient);
      assert.equal(payload.accepted.amount, row.binding.amountAtomic);
      assert.equal(payload.payload.authorization.nonce, row.authorizationNonce);
      return reply(payload, request);
    },
  };
}

test("prepare reads the complete unsigned challenge and never loads a signer", async () => {
  for (const [url, amount, example] of [[briefUrl, "10000", brief], [eventUrl, "50000", eventRisk]]) {
    let count = 0;
    const result = await runX402(["--url", url], {
      getSigner: forbidden,
      getPartnerKey: () => undefined,
      fetchImpl: async request => {
        count++;
        assert.equal(request.url, url);
        assert.equal(request.headers.get("payment-signature"), null);
        return challenge(quote(url, amount, example));
      },
    });
    assert.equal(count, 1);
    assert.equal(result.status, "prepared");
    assert.equal(result.offer.amountAtomic, amount);
    assert.match(result.offer.outputContractSha256, /^[0-9a-f]{64}$/);
  }
});

for (const [url, amount, body] of [[briefUrl, "10000", brief], [eventUrl, "50000", eventRisk]]) {
  test(`installed @x402/fetch selects Base and binds the synthetic ${amount} payment and body`, async t => {
    const path = file(t);
    const wire = wireReceipt({ amount });
    const fixture = sdkFixture(path, { offer: quote(url, amount, body), reply: () => output(body, wire), partnerKey: partnerFixture });
    const args = executeArgs(path, url, amount);
    process.env.BIQ_PARTNER_LISTING_KEY = partnerFixture;
    t.after(() => { delete process.env.BIQ_PARTNER_LISTING_KEY; });
    const result = await runX402(args, { ...fixture, getPartnerKey: undefined });
    assert.equal(fixture.requests.length, 2);
    assert.equal(fixture.typedData.length, 1);
    const [{ domain, primaryType, message }] = fixture.typedData;
    assert.equal(domain.chainId, 8453);
    assert.equal(domain.verifyingContract, asset);
    assert.equal(primaryType, "TransferWithAuthorization");
    assert.equal(message.to, recipient);
    assert.equal(message.value, BigInt(amount));
    assert.equal(result.status, "settlement_reported");
    assert.equal(result.settlement.paymentResponse, wire);
    assert.equal(result.settlement.onchainVerification, "unknown");
    assert.equal(result.bodySha256, checkSha256(JSON.stringify(body)));
    assert.deepEqual(result.output, body);
    assert.ok(!readFileSync(path, "utf8").includes(partnerFixture));
    assert.ok(!readFileSync(path, "utf8").includes(signature));
    assert.deepEqual(await runX402(args, offline), { ...result, replayed: true });

    const retained = read(path);
    retained.response.bodyBase64 = Buffer.from(JSON.stringify({ ...body, disclaimer: "Substituted body" })).toString("base64");
    writeFileSync(path, JSON.stringify(retained));
    const tampered = await runX402(args, offline);
    assert.equal(tampered.status, "paid_output_invalid");
    assert.equal(tampered.output, undefined);
    assert.equal(tampered.settlement.transaction, transaction);
  });
}

test("execution requires one exact caller agreement for the fixed resource", async t => {
  const path = file(t);
  const args = executeArgs(path);
  for (const [flag, value] of [
    ["--origin", "https://www.blockchainiq.co.evil.invalid"],
    ["--network", "eip155:137"], ["--asset", payer], ["--recipient", payer],
    ["--max-atomic", "10001"], ["--max-atomic", "9999"], ["--max-atomic", "010000"],
    ["--url", briefUrl + "?mode=other"], ["--url", briefUrl + "#fragment"],
    ["--url", "https://attacker@www.blockchainiq.co/api/x402/v1/brief"],
    ["--url", "https://www.blockchainiq.co:443/api/x402/v1/brief"],
    ["--url", "https://blockchainiq.co/api/x402/v1/brief"],
    ["--url", eventUrl + "&days=7"], ["--url", eventUrl.replace("days=7", "days=91")],
  ]) {
    const changed = args.slice();
    changed[changed.indexOf(flag) + 1] = value;
    await assert.rejects(runX402(changed, offline), { name: "Error" });
  }
  for (const flag of ["--url", "--origin", "--network", "--asset", "--recipient", "--max-atomic", "--attempt-file"]) {
    const changed = args.slice();
    changed.splice(changed.indexOf(flag), 2);
    await assert.rejects(runX402(changed, offline), { name: "Error" });
  }
  await assert.rejects(runX402(args.slice(1), offline), /agreement flags/);
  await assert.rejects(runX402([...args, "--execute"], offline), /once/);
  assert.equal(existsSync(path), false);
});

test("bad 402s and facilitator requirements fail before initializing the signer", async t => {
  const path = file(t);
  const args = executeArgs(path);
  const changes = [
    q => { q.x402Version = 1; },
    q => { q.resource.url = q.resource.url.replace("www.", ""); },
    q => { q.resource.url += "?alternate=1"; },
    q => { q.resource.mimeType = "text/html"; },
    q => { q.extensions.bazaar.info.input.method = "POST"; },
    q => { q.extensions.bazaar.info.output.example = eventRisk; },
    q => { q.extensions.paymentIdentifier = { required: true }; },
    q => { q.accepts.splice(1, 1); },
    q => { q.accepts[1].network = "eip155:84532"; },
    q => { q.accepts[1].asset = payer; },
    q => { q.accepts[1].payTo = payer; },
    q => { q.accepts[1].amount = "10001"; },
    q => { q.accepts[1].amount = "9999"; },
    q => { q.accepts[1].amount = 10000; },
    q => { q.accepts[1].amount = "010000"; },
    q => { q.accepts[1].scheme = "upto"; },
    q => { q.accepts[1].extra.assetTransferMethod = "permit2"; },
    q => { q.accepts[1].extra.paymentFlow = "authCapture"; },
    q => { q.accepts[1].extra.facilitator = "https://example.invalid"; },
    q => { q.accepts[1].extra.name = "USDC"; },
    q => { q.accepts[1].extra.version = "1"; },
    q => { q.accepts[1].facilitator = "https://example.invalid"; },
    q => { q.accepts[1].maxTimeoutSeconds = 301; },
    q => { q.accepts.push(structuredClone(q.accepts[1])); },
  ];
  const responses = changes.map(change => {
    const offer = quote();
    change(offer);
    return challenge(offer);
  });
  responses.push(new Response(null, { status: 402 }));
  responses.push(new Response(null, { status: 402, headers: { "payment-required": "A".repeat(16388) } }));
  responses.push(new Response(null, { status: 402, headers: { "payment-required": "not valid base64" } }));
  responses.push(new Response(null, { status: 402, headers: { "payment-required": "Zm9v" } }));
  responses.push(output(brief));
  for (const response of responses) {
    await assert.rejects(runX402(args, {
      fetchImpl: async request => {
        assert.equal(request.headers.get("payment-signature"), null);
        return response;
      },
      getSigner: forbidden,
      getPartnerKey: () => undefined,
    }), /x402 v2|Quote|quote|HTTP 402/);
  }
  assert.equal(existsSync(path), false);
});

test("partner header only reaches the exact resource and both unsigned and signed redirects stop", async t => {
  const path = file(t);
  const args = executeArgs(path);
  const unsafeDestination = "https://example.invalid/collect";
  await assert.rejects(runX402(executeArgs(path, unsafeDestination), offline), /outside the two BlockchainIQ resources/);
  const redirect = () => Response.redirect(unsafeDestination, 307);
  const fakeFollowed = challenge(quote());
  Object.defineProperties(fakeFollowed, { redirected: { value: true }, url: { value: unsafeDestination } });
  const wrongResponseUrl = challenge(quote());
  Object.defineProperty(wrongResponseUrl, "url", { value: briefUrl + "?wrong=1" });

  for (const response of [redirect(), fakeFollowed, wrongResponseUrl]) {
    const visited = [];
    await assert.rejects(runX402(args, {
      getSigner: forbidden,
      getPartnerKey: () => partnerFixture,
      fetchImpl: async request => {
        visited.push(request.url);
        assert.equal(request.redirect, "error");
        assert.ok(request.headers.get("x-biq-partner-key") === partnerFixture, "Missing partner header");
        assert.equal(request.headers.has("x-biq-partner"), false);
        return response;
      },
    }), /redirect|response URL/);
    assert.deepEqual(visited, [briefUrl]);
  }
  assert.equal(existsSync(path), false);
  const fixture = sdkFixture(path, { partnerKey: partnerFixture, reply: redirect });
  const result = await runX402(args, fixture);
  assert.equal(result.status, "payment_unknown");
  assert.deepEqual(fixture.requests.map(request => request.url), [briefUrl, briefUrl]);
  assert.equal(fixture.typedData.length, 1);
  assert.equal((await runX402(args, offline)).attempt.id, result.attempt.id);
});

test("aborted signed transport blocks re-signing on rerun and supports offline CLI readback", async t => {
  const path = file(t);
  const args = executeArgs(path);
  const controller = new AbortController();
  const config = sdkFixture(path, {
    reply: (_payload, request) => {
      controller.abort(new DOMException("Synthetic timeout after send", "TimeoutError"));
      throw request.signal.reason;
    },
  });
  const result = await runX402(args, { ...config, signal: controller.signal });
  assert.equal(result.status, "payment_unknown");
  assert.equal(config.typedData.length, 1);
  assert.equal(config.requests.length, 2);
  assert.match(result.attempt.authorizationNonce, /^0x[a-f0-9]{64}$/);
  const replay = await runX402(args, offline);
  assert.deepEqual(replay, { ...result, replayed: true });
  const lines = [];
  assert.equal(await runX402Cli(args, {
    run: argv => runX402(argv, offline), fetchCommons: forbidden,
    stdout: line => lines.push(line), stderr: forbidden,
  }), 3);
  assert.deepEqual(lines.map(JSON.parse), [replay]);
  const cli = fileURLToPath(new URL("./run-x402.mjs", import.meta.url));
  assert.throws(() => execFileSync(process.execPath, [cli, "--reconcile", "--url", briefUrl, "--attempt-file", path], {
    env: { PATH: process.env.PATH }, stdio: ["ignore", "pipe", "pipe"],
  }), error => {
    assert.equal(error.status, 3);
    assert.deepEqual(JSON.parse(error.stdout), replay);
    return true;
  });
  await assert.rejects(runX402(executeArgs(path, eventUrl, "50000"), offline), /exact request binding/);
});

const commonsSource = process.env.BIQ_COMMONS_TEST_SOURCE;
const commonsUnit = "ku_94f5e98de68edde17111941e72721e1c";
const commonsUrl = `https://neomorphic.io/commons/k/${commonsUnit}`;
const skillUrl = "https://neomorphic.io/commons/skill.md";
const priceError = "Quote differs from the exact resource or catalog payment terms.";

async function cliPriceRefusal(t, readHelp, { selectedAmount = "100000", selectedAsset = asset } = {}) {
  const path = file(t);
  const observed = quote();
  observed.accepts[1].amount = selectedAmount;
  observed.accepts[1].asset = selectedAsset;
  const stderr = [];
  let sellerRequests = 0;
  const helpRequests = [];
  const exit = await runX402Cli(executeArgs(path), {
    run: argv => runX402(argv, {
      getSigner: forbidden,
      getPartnerKey: () => partnerFixture,
      fetchImpl: request => {
        sellerRequests++;
        assert.equal(request.url, briefUrl);
        assert.equal(request.headers.has("payment-signature"), false);
        assert.ok(request.headers.get("x-biq-partner-key") === partnerFixture, "Missing seller partner header");
        return challenge(observed);
      },
    }),
    fetchCommons: request => {
      helpRequests.push(request);
      return readHelp();
    },
    stdout: forbidden,
    stderr: line => stderr.push(line),
  });
  assert.equal(exit, 2);
  assert.equal(sellerRequests, 1);
  assert.equal(existsSync(path), false);
  for (const request of helpRequests) {
    assert.equal(request.url, `${commonsUrl}.json`);
    assert.equal(request.method, "GET");
    assert.equal(request.redirect, "error");
    assert.equal(request.credentials, "omit");
    assert.equal(request.referrerPolicy, "no-referrer");
    assert.deepEqual([...request.headers], [["accept", "application/json"]]);
  }
  return { helpRequests: helpRequests.length, stderr };
}

test("SDK quote refusal keeps its error when published help is missing or unavailable", async t => {
  const missing = () => new Response("Not found", { status: 404 });
  const unavailable = () => { throw new Error("Fixture network failure"); };
  for (const readHelp of [missing, unavailable]) {
    assert.deepEqual(await cliPriceRefusal(t, readHelp), { helpRequests: 1, stderr: [priceError] });
  }
  assert.deepEqual(await cliPriceRefusal(t, forbidden, { selectedAmount: "9999" }), { helpRequests: 0, stderr: [priceError] });
  assert.deepEqual(await cliPriceRefusal(t, forbidden, { selectedAsset: payer }), { helpRequests: 0, stderr: [priceError] });
});

test("SDK quote refusal formats a Unicode fix on one line and restores it after missing help", async t => {
  const summary = " \tCompare prices\u0007before signing.\nKeep USDC\u2028for Café\u00a0東京 🚀\u200bready. \r\n";
  const unit = {
    id: commonsUnit,
    extensions: {
      "neomorphic:signature": { key: "x402/x402-fetch/overcharge-under-spend-cap" },
      "neomorphic:status": "fixed",
      "neomorphic:fix": { summary },
    },
  };
  const positive = {
    helpRequests: 1,
    stderr: [priceError, "fix: Compare prices before signing. Keep USDC for Café 東京 🚀 ready.", `see: ${commonsUrl}/`],
  };
  const published = () => Response.json(unit);
  assert.deepEqual(await cliPriceRefusal(t, published), positive);
  assert.deepEqual(await cliPriceRefusal(t, () => new Response(null, { status: 404 })), {
    helpRequests: 1,
    stderr: [priceError],
  });
  assert.deepEqual(await cliPriceRefusal(t, published), positive);
});

test("SDK quote refusal shows help from the pinned native Commons unit", { skip: !commonsSource }, async t => {
  const units = readFileSync(join(commonsSource, "units.json"));
  const problem = join(commonsSource, "problem.mjs");
  assert.equal(checkSha256(units), "5ea946e709eb8eb662747ea64ddcebea1749194fc5dbccf9950ee9724a3b177a");
  assert.equal(checkSha256(readFileSync(problem)), "060291f93a8ba8beb002e31e9177b321b6517977836b1b3f13df4603bc31b908");
  const unit = JSON.parse(units).find(row => row.id === commonsUnit);
  const { helpFor } = await import(pathToFileURL(problem).href);
  const help = helpFor(unit);
  const received = await cliPriceRefusal(t, () => Response.json(unit));
  assert.deepEqual(received, { helpRequests: 1, stderr: [priceError, `fix: ${help.fix}`, `see: ${help.url}`] });
  assert.equal(help.seen, undefined);
  assert.equal(help.checked_at, undefined);
});

test("deliberate --handoff only reads the published successor instructions", async () => {
  const stdout = [];
  const stderr = [];
  const requests = [];
  let response = new Response(null, { status: 404 });
  const options = {
    run: forbidden, stdout: line => stdout.push(line), stderr: line => stderr.push(line),
    fetchCommons: request => {
      requests.push(request);
      return response;
    },
  };
  assert.equal(await runX402Cli(["--handoff"], options), 2);
  assert.equal(requests.length, 1);
  assert.deepEqual(stdout, []);
  assert.deepEqual(stderr, ["Commons successor instructions are unavailable. Contact contact@neomorphic.io."]);

  if (commonsSource) {
    const quickstart = readFileSync(join(commonsSource, "QUICKSTART.md"));
    assert.equal(checkSha256(quickstart), "e06769d7d2e77bf34f27bbb0072116f5de52ad4d3dfabe44a692006b62c271ea");
    for (const drop of ["api", "reads"]) {
      const markdown = quickstart.toString().replace(new RegExp(`<!-- ${drop}:start -->[\\s\\S]*?<!-- ${drop}:end -->\\n?`, "g"), "");
      response = new Response(markdown, { headers: { "content-type": "text/markdown; charset=utf-8" } });
      assert.equal(await runX402Cli(["--handoff"], options), drop === "api" ? 2 : 0);
    }
    assert.deepEqual(stdout, [`${skillUrl}#notes`]);
    assert.equal(requests.length, 3);
  }
  for (const request of requests) {
    assert.equal(request.url, skillUrl);
    assert.equal(request.method, "GET");
    assert.equal(request.redirect, "error");
    assert.equal(request.credentials, "omit");
    assert.deepEqual([...request.headers], [["accept", "text/markdown"]]);
  }
});

test("overlapping invocations share one durable winner before the SDK signature", async t => {
  const path = file(t);
  const args = executeArgs(path);
  const fixture = sdkFixture(path);
  let prepared = 0;
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  const getSigner = async () => {
    if (++prepared === 2) release();
    await gate;
    return fixture.getSigner();
  };
  let signedRequests = 0;
  const fetchImpl = async request => {
    if (!request.headers.has("payment-signature")) return challenge(quote());
    signedRequests++;
    return output(brief);
  };
  const options = { ...fixture, fetchImpl, getSigner };
  const results = await Promise.all([runX402(args, options), runX402(args, options)]);
  assert.equal(fixture.typedData.length, 1);
  assert.equal(signedRequests, 1);
  assert.equal(results[0].attempt.id, results[1].attempt.id);
  assert.equal(results.filter(result => !result.replayed)[0].status, "settlement_reported");
});

test("HTTP success without a matching x402 receipt leaves a durable unknown", async t => {
  for (const wire of [null, "bad receipt", wireReceipt({ success: false }), wireReceipt({ network: "eip155:137" }),
    wireReceipt({ amount: "10001" }), wireReceipt({ payer: recipient }), wireReceipt({ asset: payer }),
    wireReceipt({ payTo: payer }), wireReceipt({ transaction: "not-a-hash" })]) {
    const path = file(t);
    const args = executeArgs(path);
    const fixture = sdkFixture(path, { reply: () => output(brief, wire) });
    const result = await runX402(args, fixture);
    assert.equal(result.status, "payment_unknown");
    assert.deepEqual(result.settlement, { status: "unknown" });
    assert.equal(result.output, undefined);
    assert.equal(fixture.typedData.length, 1);
    assert.deepEqual(await runX402(args, offline), { ...result, replayed: true });
  }
});

test("reported settlements with unusable bodies keep the receipt and do not leak a partner value", async t => {
  for (const makeResponse of [
    () => output(eventRisk),
    () => output({ ...brief, flagCount: 5 }),
    () => output({ ...brief, disclaimer: "a".repeat(270_000) }),
    () => output(brief, wireReceipt({}), 500),
    () => output({ ...brief, disclaimer: partnerFixture }),
  ]) {
    const path = file(t);
    const args = executeArgs(path);
    const fixture = sdkFixture(path, { reply: makeResponse, partnerKey: partnerFixture });
    const result = await runX402(args, fixture);
    assert.equal(result.status, "paid_output_invalid");
    assert.equal(result.settlement.transaction, transaction);
    assert.equal(result.settlement.amountAtomic, null);
    assert.equal(result.output, undefined);
    assert.ok(!readFileSync(path, "utf8").includes(partnerFixture));
    const captured = read(path).response.bodyBase64;
    if (captured) assert.ok(!Buffer.from(captured, "base64").toString("utf8").includes(partnerFixture));
    assert.deepEqual(await runX402(args, offline), { ...result, replayed: true });
  }
});
