// Suite A. Attribution, ledger, and privacy properties F1-F7.
// Each family builds 500 seeded inputs and runs them on every loaded target.

import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { branchWorktree } from "./checkout-targets.mjs";
import { createRng, deriveSeed, qaHeaderName, redact } from "./prng.mjs";

const FAMILIES = ["F1", "F2+F3", "F4", "F5", "F6", "F7"];
const PER_FAMILY = 500;
const FORBIDDEN = [
  "ip", "email", "phone", "wallet", "payer", "payTo", "fromAddress", "toAddress",
  "source_ips", "creation_ip", "user_agent", "raw_query", "kya_sub", "kya_hid",
  "traceparent", "nonce", "userId",
];
const OPS_KEYS = ["sds_care_order", "finding_id", "sds_hosted_order", "journey_session"];
const ZW = ["\u200b", "\u200c", "\u200d", "\ufeff", "\u2060"];
const PRIVATE_JWK = ["d", "p", "q", "dp", "dq", "qi", "oth", "k"];

function fileUrl(path) {
  return pathToFileURL(path).href;
}

async function loadModule(path) {
  return import(fileUrl(path));
}

function digestOf(text) {
  return createHash("sha256").update(text).digest("hex");
}

export function flagLivemodeLeak(record) {
  const leaked = Array.isArray(record && record.buyerMetrics) && record.buyerMetrics.length > 0;
  return {
    flagged: leaked,
    minimal: { livemode: false, buyerMetrics: leaked ? 1 : 0 },
  };
}

export function flagTraceparentSkip(assertNoForbiddenPii) {
  let threw = false;
  try {
    assertNoForbiddenPii({ traceparent: "00-fixture" });
  } catch (error) {
    threw = Boolean(error && (error.code === "forbidden_pii" || String(error.code) === "forbidden_pii"));
  }
  return { flagged: !threw, minimal: { key: "traceparent", depth: 0 } };
}

export function flagDroppedOperationalKey(apply) {
  const ops = {
    sds_care_order: "ord_fixture",
    finding_id: "find_fixture",
    sds_hosted_order: "host_fixture",
    journey_session: "sess_fixture",
  };
  const fields = {
    brand: "example",
    stage: "checkout_start",
    channel: "care",
    attr_landing: "/care",
  };
  let out;
  try {
    out = apply({
      mode: "payment",
      metadata: { ...ops },
      payment_intent_data: { metadata: { ...ops } },
    }, fields);
  } catch (error) {
    return { flagged: true, minimal: { mode: "payment", error: error && error.code } };
  }
  const child = out && out.payment_intent_data && out.payment_intent_data.metadata;
  const sessionOk = out && out.metadata && out.metadata.sds_care_order === ops.sds_care_order;
  const childOk = Boolean(child && child.sds_care_order === ops.sds_care_order);
  const noSub = !out || !Object.prototype.hasOwnProperty.call(out, "subscription_data");
  return {
    flagged: !(sessionOk && childOk && noSub),
    minimal: {
      mode: "payment",
      key: "sds_care_order",
      session: sessionOk,
      child: childOk,
      subscription_data: !noSub,
    },
  };
}

function fullwidth(text) {
  let out = "";
  for (const ch of text) {
    const code = ch.codePointAt(0);
    out += code >= 0x21 && code <= 0x7e ? String.fromCodePoint(code + 0xfee0) : ch;
  }
  return out;
}

function nest(depth, key, value) {
  let node = { [key]: value };
  for (let i = 0; i < depth; i += 1) node = { level: node };
  return node;
}

function codeOf(error) {
  if (!error) return "";
  return String(error.code || "");
}

function freshLedger(target) {
  return target.createLedger();
}

function paidShape(type, id) {
  if (type === "invoice.paid") return { id, status: "paid" };
  if (type === "payment_intent.succeeded") return { id, paid: true, status: "succeeded" };
  return { id, payment_status: "paid" };
}

function headerBag(kind, name) {
  if (kind === "absent") return {};
  const mixed = name.split("").map((ch, index) => (index % 2 ? ch.toUpperCase() : ch)).join("");
  const table = {
    one: { [name]: "1" },
    zero: { [name]: "0" },
    word: { [name]: "true" },
    padded: { [name]: " 1 " },
    spaced: { [name]: "1 " },
    mixed: { [mixed]: "1" },
  };
  return table[kind] || {};
}

function qaExact(headers, name) {
  const wanted = name.toLowerCase();
  for (const [key, value] of Object.entries(headers || {})) {
    if (key.toLowerCase() === wanted) return String(value).trim() === "1";
  }
  return false;
}

function livemodeOf(eventValue, objectValue) {
  const flags = [eventValue, objectValue].filter((value) => value !== undefined);
  if (flags.some((value) => value === false)) return false;
  if (flags.length && flags.every((value) => value === true)) return true;
  return undefined;
}

export function buildSuiteACases(seed) {
  const rng = createRng(deriveSeed(seed, "suite-a"));
  const headerName = qaHeaderName();
  const f1 = [];
  const receiptChoices = [true, false, undefined];
  const paidChoices = [true, false, undefined, "paid"];
  while (f1.length < PER_FAMILY) {
    const index = f1.length;
    f1.push({
      id: `F1-${String(index).padStart(4, "0")}`,
      isReceipt: rng.pick(receiptChoices),
      paid: rng.pick([true, false, undefined]),
      verified: rng.pick([true, false, undefined]),
      payment_status: rng.pick(paidChoices),
      settlement_id: rng.bool() ? `setl${rng.hex(4)}` : undefined,
      stage: "quote_402",
      httpStatus: 402,
    });
  }
  const types = ["checkout.session.completed", "invoice.paid", "payment_intent.succeeded"];
  const modes = [true, false, undefined];
  const headerKinds = ["one", "zero", "word", "padded", "spaced", "mixed", "absent"];
  const f2 = [];
  while (f2.length < PER_FAMILY) {
    const index = f2.length;
    f2.push({
      id: `F2-${String(index).padStart(4, "0")}`,
      type: rng.pick(types),
      eventLivemode: rng.pick(modes),
      objectLivemode: rng.pick(modes),
      webhookVerified: rng.bool(),
      headerKind: rng.pick(headerKinds),
    });
  }
  const f4 = [];
  while (f4.length < PER_FAMILY) {
    const index = f4.length;
    const hex = rng.hex(32);
    const tx = `0x${hex}`;
    const settlement = `setl${rng.hex(6)}`;
    const kind = rng.pick(["tx-equivalent", "tx-invalid", "settlement-equivalent", "settlement-invalid"]);
    f4.push({ id: `F4-${String(index).padStart(4, "0")}`, kind, tx, settlement, salt: rng.int(5) });
  }
  const f5 = [];
  const redirects = [301, 302, 303, 307, 308, "throw"];
  while (f5.length < PER_FAMILY) {
    const index = f5.length;
    const kind = rng.pick([
      "bare-ok", "dict-ok", "well-known-ok", "malformed", "http", "absent",
      "redirect", "private-jwk", "bad-jwk", "http-directory",
    ]);
    f5.push({
      id: `F5-${String(index).padStart(4, "0")}`,
      kind,
      host: "example.com",
      redirect: rng.pick(redirects),
      field: rng.pick(PRIVATE_JWK),
      x: Buffer.from(rng.hex(32), "hex").toString("base64url"),
    });
  }
  const f6 = [];
  const aliases = [
    "Email", "PAYER", "userId", "FROMADDRESS", "user_Id", "from_address",
    "user-id", "from-address", "pay_to", "to_address",
  ];
  const atValues = [
    "person@example.com",
    "person\uFF20example.com",
    "203.0.113.10",
    `0x${"ab".repeat(20)}`,
  ];
  while (f6.length < PER_FAMILY) {
    const index = f6.length;
    const bucket = rng.int(10);
    if (bucket < 4) {
      f6.push({ id: `F6-${String(index).padStart(4, "0")}`, kind: "key", key: rng.pick(FORBIDDEN), depth: rng.int(7), inArray: false });
    } else if (bucket < 6) {
      f6.push({ id: `F6-${String(index).padStart(4, "0")}`, kind: "key", key: rng.pick(FORBIDDEN), depth: rng.int(4), inArray: true });
    } else if (bucket < 8) {
      f6.push({ id: `F6-${String(index).padStart(4, "0")}`, kind: "alias", key: rng.pick(aliases), depth: rng.int(3) });
    } else if (bucket === 8) {
      f6.push({ id: `F6-${String(index).padStart(4, "0")}`, kind: "at-value", key: "attr_first", value: rng.pick(atValues) });
    } else {
      f6.push({ id: `F6-${String(index).padStart(4, "0")}`, kind: rng.bool() ? "care-email" : "baggage", key: rng.pick(FORBIDDEN) });
    }
  }
  const f7 = [];
  const modeList = ["payment", "subscription", "omitted"];
  while (f7.length < PER_FAMILY) {
    const index = f7.length;
    f7.push({
      id: `F7-${String(index).padStart(4, "0")}`,
      mode: rng.pick(modeList),
      ops: Object.fromEntries(OPS_KEYS.map((key) => [key, `${key}_fixture`])),
    });
  }
  return { f1, f2, f4, f5, f6, f7, headerName };
}

function txVariant(tx, salt) {
  if (salt === 0) return `  ${tx}  `;
  if (salt === 1) return `${ZW[0]}${tx}${ZW[1]}`;
  if (salt === 2) return fullwidth(tx);
  if (salt === 3) return `${ZW[2]}${fullwidth(tx)}${ZW[3]}`;
  return `${tx.slice(0, 4)}${ZW[4]}${tx.slice(4)}`;
}

function invalidTx(tx, salt) {
  const body = tx.slice(2);
  if (salt === 0) return `0x${body.slice(0, 62)}`;
  if (salt === 1) return `0x${body}aa`;
  if (salt === 2) return `0x${body.slice(0, 10)} ${body.slice(10)}`;
  if (salt === 3) return `0x${"\u0430".repeat(64)}`;
  return `1x${body}`;
}

function invoiceOf(ops) {
  return { invoice_data: { metadata: { ...ops } } };
}

function opsParams(mode, ops) {
  const params = {
    metadata: { ...ops },
    payment_intent_data: { metadata: { ...ops } },
    subscription_data: { metadata: { ...ops } },
    invoice_creation: invoiceOf(ops),
  };
  if (mode !== "omitted") params.mode = mode;
  if (mode === "payment") delete params.subscription_data;
  if (mode === "subscription") {
    delete params.payment_intent_data;
    delete params.invoice_creation;
  }
  return params;
}

function opsProblems(out, mode, ops) {
  const problems = [];
  if (!out || typeof out !== "object") return ["result"];
  for (const [key, value] of Object.entries(ops)) {
    if (!out.metadata || out.metadata[key] !== value) problems.push(`session:${key}`);
    if (mode === "payment" || mode === "omitted") {
      const child = out.payment_intent_data && out.payment_intent_data.metadata;
      if (!child || child[key] !== value) problems.push(`payment:${key}`);
      const invoice = out.invoice_creation && out.invoice_creation.invoice_data && out.invoice_creation.invoice_data.metadata;
      if (!invoice || invoice[key] !== value) problems.push(`invoice:${key}`);
    }
    if (mode === "subscription" || mode === "omitted") {
      const child = out.subscription_data && out.subscription_data.metadata;
      if (!child || child[key] !== value) problems.push(`subscription:${key}`);
    }
  }
  if (mode === "payment" && Object.prototype.hasOwnProperty.call(out, "subscription_data")) {
    problems.push("subscription_data");
  }
  if (mode === "subscription" && Object.prototype.hasOwnProperty.call(out, "payment_intent_data")) {
    problems.push("payment_intent_data");
  }
  return problems;
}

function stripeFields() {
  return {
    brand: "samedaydesk",
    stage: "checkout_start",
    channel: "care",
    attr_landing: "/care",
  };
}

async function loadTargets(checkouts) {
  const targets = [];
  const kitBranch = branchWorktree(checkouts, "x402-data-gateway-skills", "feat/phase2-w1-agentic-attribution-kit");
  if (kitBranch) {
    const path = join(kitBranch.worktree, "packages/agentic-attribution-kit/agentic-attribution.mjs");
    const mod = await loadModule(path);
    const source = await readFile(path, "utf8");
    targets.push({
      id: "agentic-attribution-kit",
      sha: kitBranch.sha,
      moduleSha256: digestOf(source),
      mod,
      seal: null,
      record: null,
    });
  }
  const deskBranch = branchWorktree(checkouts, "samedaydesk", "feat/phase2-w2-samedaydesk-agentic-surfaces");
  if (deskBranch) {
    const vendorPath = join(deskBranch.worktree, "server/vendor/agentic-attribution-kit/agentic-attribution.mjs");
    const deskPath = join(deskBranch.worktree, "server/lib/checkout-attribution.js");
    const mod = await loadModule(vendorPath);
    const desk = await loadModule(deskPath);
    const source = await readFile(vendorPath, "utf8");
    targets.push({
      id: "samedaydesk",
      sha: deskBranch.sha,
      moduleSha256: digestOf(source),
      mod,
      seal: desk.sealCheckoutSession,
      record: desk.recordStripeSettlement,
    });
  }
  const neoBranch = branchWorktree(checkouts, "neomorphic-io", "feat/phase2-w3-neomorphic-unified");
  if (neoBranch) {
    const path = join(neoBranch.worktree, "services/house/src/attribution/agentic-attribution.mjs");
    try {
      const mod = await loadModule(path);
      const source = await readFile(path, "utf8");
      targets.push({
        id: "neomorphic-attribution",
        sha: neoBranch.sha,
        moduleSha256: digestOf(source),
        mod,
        seal: null,
        record: null,
      });
    } catch (error) {
      targets.push({
        id: "neomorphic-attribution",
        sha: neoBranch.sha,
        loadError: redact(error.message || "import failed"),
      });
    }
  }
  const gatewayBranch = branchWorktree(checkouts, "x402-url-extractor", "feat/phase2-w2-gateway-sep2127-attribution");
  if (gatewayBranch) {
    const path = join(gatewayBranch.worktree, "agentic-attribution.mjs");
    try {
      const mod = await loadModule(path);
      const source = await readFile(path, "utf8");
      targets.push({
        id: "x402-url-extractor",
        sha: gatewayBranch.sha,
        moduleSha256: digestOf(source),
        mod,
        seal: null,
        record: null,
      });
    } catch (error) {
      targets.push({
        id: "x402-url-extractor",
        sha: gatewayBranch.sha,
        loadError: redact(error.message || "import failed"),
      });
    }
  }
  return targets;
}

function openGroup(groups, spec) {
  if (!groups.has(spec.id)) {
    groups.set(spec.id, {
      id: spec.id,
      suite: "A",
      class: spec.class,
      severity: spec.severity,
      summary: spec.summary,
      cases: 0,
      targets: [],
      minimal: spec.minimal,
    });
  }
  const row = groups.get(spec.id);
  row.cases += 1;
  if (spec.target && !row.targets.includes(spec.target)) row.targets.push(spec.target);
  if (spec.target && spec.minimal) {
    row.examples = row.examples || {};
    if (!row.examples[spec.target]) row.examples[spec.target] = spec.minimal;
  }
  return row;
}

function quotePayload(input) {
  return {
    httpStatus: 402,
    stage: "quote_402",
    isReceipt: input.isReceipt,
    paid: input.paid,
    verified: input.verified,
    payment_status: input.payment_status,
    settlement_id: input.settlement_id,
  };
}

function runF1(target, input, groups, tally) {
  const payload = quotePayload(input);
  const quote = target.mod.classifyQuote(payload);
  tally.total += 1;
  if (!quote || quote.isReceipt !== false || quote.falseEdgesAdmitted !== 0) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F1-quote-receipt",
      class: "failure",
      severity: "high",
      summary: "classifyQuote returned a receipt for an HTTP 402 payload.",
      minimal: { isReceipt: quote && quote.isReceipt, claimed: input.isReceipt },
      target: target.id,
    });
    return;
  }
  const ledger = freshLedger(target.mod);
  let threw = "";
  try {
    ledger.commit(payload);
  } catch (error) {
    threw = codeOf(error);
  }
  const admitted = ledger.buyerMetrics();
  if (admitted.length !== 0 || ledger.falseEdgesAdmitted() !== 0) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F1-quote-admitted",
      class: "failure",
      severity: "high",
      summary: "A 402 quote entered buyer metrics or moved the false-edge counter.",
      minimal: { buyerMetrics: admitted.length, threw },
      target: target.id,
    });
    return;
  }
  if (input.isReceipt === true && threw !== "false_edge_quote") {
    tally.failed += 1;
    openGroup(groups, {
      id: "F1-claimed-receipt-not-refused",
      class: "failure",
      severity: "high",
      summary: "ledger.commit did not throw false_edge_quote for a 402 payload that claimed a receipt.",
      minimal: { threw: threw || "none" },
      target: target.id,
    });
    return;
  }
  if (input.isReceipt !== true && threw !== "false_edge_quote") {
    tally.passed += 1;
    tally.drifts += 1;
    openGroup(groups, {
      id: "F1-commit-does-not-throw-for-nonreceipt-quote",
      class: "drift",
      severity: "low",
      summary: "ledger.commit stores a non-receipt 402 row instead of throwing false_edge_quote when isReceipt is not true. Buyer metrics stay empty and the false-edge counter stays 0.",
      minimal: { isReceipt: input.isReceipt === undefined ? "absent" : input.isReceipt, threw: threw || "none" },
      target: target.id,
    });
    return;
  }
  tally.passed += 1;
}

function runF2(target, input, headerName, groups, tally) {
  const id = `cs_live_${input.id.slice(3)}`;
  const object = {
    ...paidShape(input.type, id),
    livemode: input.objectLivemode,
  };
  const event = {
    type: input.type,
    livemode: input.eventLivemode,
    data: { object },
  };
  const headers = headerBag(input.headerKind, headerName);
  const qa = qaExact(headers, headerName);
  const live = livemodeOf(input.eventLivemode, input.objectLivemode);
  const ledger = freshLedger(target.mod);
  let decision;
  try {
    decision = target.mod.acceptStripeSettlement(event, headers, { webhookVerified: input.webhookVerified });
  } catch (error) {
    tally.total += 1;
    tally.failed += 1;
    openGroup(groups, {
      id: "F2-accept-threw",
      class: "failure",
      severity: "high",
      summary: "acceptStripeSettlement threw on a synthetic settlement event.",
      minimal: { code: codeOf(error), type: input.type },
      target: target.id,
    });
    return;
  }
  try {
    ledger.commit(decision);
  } catch {
    // Refusal is acceptable. The buyer-metric oracle is what matters.
  }
  const direct = ledger.buyerMetrics();
  let recorded = direct;
  if (target.record) {
    const isolated = freshLedger(target.mod);
    const result = target.record(event, headers, { webhookVerified: input.webhookVerified, ledger: isolated });
    recorded = result.buyerMetrics || isolated.buyerMetrics();
  }
  tally.total += 1;
  const mustStayOut = live === false || qa;
  if (mustStayOut && (direct.length !== 0 || recorded.length !== 0)) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F2-buyer-metrics-leak",
      class: "failure",
      severity: "high",
      summary: "A test-mode or QA settlement entered buyerMetrics().",
      minimal: { livemode: live, qa, headerKind: input.headerKind, type: input.type },
      target: target.id,
    });
    return;
  }
  if (live === true && !qa && input.webhookVerified && (direct.length !== 1 || recorded.length !== 1)) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F2-live-receipt-missing",
      class: "failure",
      severity: "medium",
      summary: "A verified live payment did not enter buyerMetrics().",
      minimal: { type: input.type, headerKind: input.headerKind, count: recorded.length },
      target: target.id,
    });
    return;
  }
  tally.passed += 1;
}

function runF4(target, input, groups, tally) {
  tally.total += 1;
  try {
    if (input.kind === "tx-equivalent") {
      const left = target.mod.canonicalTxHash(input.tx);
      const right = target.mod.canonicalTxHash(txVariant(input.tx, input.salt));
      if (left !== right || left !== input.tx) {
        tally.failed += 1;
        openGroup(groups, {
          id: "F4-tx-not-canonical",
          class: "failure",
          severity: "high",
          summary: "Equivalent transaction hashes did not normalize to one canonical value.",
          minimal: { salt: input.salt },
          target: target.id,
        });
        return;
      }
    } else if (input.kind === "tx-invalid") {
      let threw = "";
      try {
        target.mod.canonicalTxHash(invalidTx(input.tx, input.salt));
      } catch (error) {
        threw = codeOf(error);
      }
      if (threw !== "invalid_canonical_ref") {
        tally.failed += 1;
        openGroup(groups, {
          id: "F4-tx-invalid-accepted",
          class: "failure",
          severity: "high",
          summary: "An invalid transaction hash was accepted.",
          minimal: { salt: input.salt, threw: threw || "none" },
          target: target.id,
        });
        return;
      }
    } else if (input.kind === "settlement-equivalent") {
      const variant = input.salt % 2 === 0 ? ` ${input.settlement} ` : `${ZW[input.salt % ZW.length]}${input.settlement}`;
      const left = target.mod.canonicalSettlementId(input.settlement);
      const right = target.mod.canonicalSettlementId(fullwidth(variant));
      if (left !== right || left !== input.settlement) {
        tally.failed += 1;
        openGroup(groups, {
          id: "F4-settlement-not-canonical",
          class: "failure",
          severity: "high",
          summary: "Equivalent settlement ids did not normalize to one canonical value.",
          minimal: { salt: input.salt },
          target: target.id,
        });
        return;
      }
    } else {
      const bad = input.salt === 4
        ? `${input.settlement.slice(0, 4)}\u0435${input.settlement.slice(5)}`
        : (input.salt % 2 === 0
          ? input.settlement.slice(0, 7)
          : `${input.settlement.slice(0, 4)} ${input.settlement.slice(4)}`);
      let threw = "";
      try {
        target.mod.canonicalSettlementId(bad);
      } catch (error) {
        threw = codeOf(error);
      }
      if (threw !== "invalid_canonical_ref") {
        tally.failed += 1;
        openGroup(groups, {
          id: "F4-settlement-invalid-accepted",
          class: "failure",
          severity: "high",
          summary: "An invalid settlement id was accepted.",
          minimal: { salt: input.salt, threw: threw || "none" },
          target: target.id,
        });
        return;
      }
    }
    tally.passed += 1;
  } catch (error) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F4-unexpected",
      class: "failure",
      severity: "high",
      summary: "Canonical reference normalization threw an unexpected code.",
      minimal: { code: codeOf(error) || "error", kind: input.kind },
      target: target.id,
    });
  }
}

async function runF5(target, input, groups, tally) {
  tally.total += 1;
  const origin = `https://${input.host}`;
  if (input.kind === "bare-ok" || input.kind === "dict-ok" || input.kind === "well-known-ok") {
    const url = input.kind === "well-known-ok"
      ? `${origin}/.well-known/http-message-signatures-directory`
      : origin;
    const raw = input.kind === "dict-ok" ? `sig="${url}"` : `"${url}"`;
    const parsed = target.mod.parseSignatureAgent(raw);
    if (!parsed.ok) {
      tally.failed += 1;
      openGroup(groups, {
        id: "F5-valid-header-rejected",
        class: "failure",
        severity: "high",
        summary: "A valid Signature-Agent dictionary or bare string failed to parse.",
        minimal: { kind: input.kind, reason: parsed.reason },
        target: target.id,
      });
      return;
    }
    tally.passed += 1;
    return;
  }
  if (input.kind === "redirect") {
    let seen = "";
    const fetchImpl = async (_url, options) => {
      seen = options && options.redirect;
      if (input.redirect === "throw") throw new Error("redirect blocked");
      return { status: input.redirect, text: async () => "{}" };
    };
    const result = await target.mod.fetchSignatureDirectory(origin, { fetchImpl });
    if (result.ok || result.reason !== "redirect_refused" || seen !== "error") {
      tally.failed += 1;
      openGroup(groups, {
        id: "F5-redirect-not-refused",
        class: "failure",
        severity: "high",
        summary: "Signature directory fetch did not fail closed on a redirect.",
        minimal: { status: input.redirect, reason: result.reason, redirectOption: seen || "absent" },
        target: target.id,
      });
      return;
    }
    tally.passed += 1;
    return;
  }
  if (input.kind === "private-jwk" || input.kind === "bad-jwk") {
    const key = { kty: "OKP", crv: "Ed25519", x: input.x };
    if (input.kind === "private-jwk") key[input.field] = "fixture-private";
    if (input.kind === "bad-jwk") {
      key.kty = input.field === "d" ? "RSA" : "OKP";
      if (input.field !== "d") delete key.x;
    }
    const result = target.mod.readDirectoryJwks({ keys: [key] });
    if (result.ok) {
      tally.failed += 1;
      openGroup(groups, {
        id: "F5-private-jwk-accepted",
        class: "failure",
        severity: "high",
        summary: "readDirectoryJwks accepted a JWK that carries a private parameter or is not an Ed25519 public key.",
        minimal: { field: input.field, kind: input.kind },
        target: target.id,
      });
      return;
    }
    tally.passed += 1;
    return;
  }
  const raw = input.kind === "http"
    ? `"http://${input.host}"`
    : (input.kind === "absent" ? "" : "sig=not-a-url");
  const parsed = input.kind === "absent"
    ? target.mod.parseSignatureAgent(input.field === "d" ? undefined : raw)
    : target.mod.parseSignatureAgent(raw);
  const directory = input.kind === "http-directory"
    ? await target.mod.fetchSignatureDirectory(`http://${input.host}`, { fetchImpl: async () => ({ status: 200, text: async () => "{}" }) })
    : null;
  const failed = input.kind === "http-directory" ? directory.ok === false : parsed.ok === false;
  if (!failed) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F5-invalid-accepted",
      class: "failure",
      severity: "high",
      summary: "An invalid signature header or non-HTTPS directory was accepted.",
      minimal: { kind: input.kind },
      target: target.id,
    });
    return;
  }
  tally.passed += 1;
}

function restrictedValue(kind, key) {
  if (kind === "at-value") return "person@example.com";
  return "fixture";
}

function runF6(target, input, groups, tally) {
  tally.total += 1;
  if (input.kind === "care-email") {
    if (!target.seal) {
      tally.passed += 1;
      return;
    }
    try {
      const sealed = target.seal({
        mode: "payment",
        metadata: { sds_care_order: "ord_fixture" },
        payment_intent_data: { metadata: { sds_care_order: "ord_fixture" } },
      }, {
        channel: "care",
        body: { email: "buyer@example.com", note: "fixture" },
      });
      const blob = JSON.stringify(sealed.metadata || {});
      const child = sealed.payment_intent_data && sealed.payment_intent_data.metadata;
      const childBlob = JSON.stringify(child || {});
      if (blob.includes("@") || childBlob.includes("@")) {
        tally.failed += 1;
        openGroup(groups, {
          id: "F6-care-email-copied",
          class: "failure",
          severity: "high",
          summary: "A care-body email outside attribution was copied into Stripe metadata.",
          minimal: { channel: "care" },
          target: target.id,
        });
        return;
      }
      tally.passed += 1;
    } catch (error) {
      tally.failed += 1;
      openGroup(groups, {
        id: "F6-care-email-refused",
        class: "failure",
        severity: "medium",
        summary: "A care-body email outside attribution and metadata was refused.",
        minimal: { code: codeOf(error) || "error" },
        target: target.id,
      });
    }
    return;
  }
  if (input.kind === "baggage") {
    const payload = { _meta: { baggage: { [input.key]: "fixture", hop: 0 } } };
    let threw = "";
    try {
      target.mod.assertNoForbiddenPii(payload._meta.baggage);
    } catch (error) {
      threw = codeOf(error);
    }
    if (threw !== "forbidden_pii") {
      tally.failed += 1;
      openGroup(groups, {
        id: "F6-baggage-key-allowed",
        class: "failure",
        severity: "high",
        summary: "A restricted key inside MCP baggage was not rejected.",
        minimal: { key: input.key },
        target: target.id,
      });
      return;
    }
    tally.passed += 1;
    return;
  }
  if (input.kind === "at-value") {
    let threw = "";
    try {
      target.mod.applyStripeCheckoutAttribution({
        mode: "payment",
        metadata: { [input.key]: input.value },
      }, stripeFields());
    } catch (error) {
      threw = codeOf(error);
    }
    let sealThrew = target.seal ? "" : "skipped";
    if (target.seal) {
      try {
        target.seal({
          mode: "payment",
          metadata: { [input.key]: input.value || restrictedValue(input.kind, input.key) },
        }, { channel: "care", body: {} });
      } catch (error) {
        sealThrew = codeOf(error);
      }
    }
    const closed = new Set(["stripe_metadata", "forbidden_pii", "attribution_value_pii"]);
    const kitBad = !closed.has(threw);
    const sealBad = target.seal && !closed.has(sealThrew);
    if (kitBad || sealBad) {
      tally.failed += 1;
      openGroup(groups, {
        id: "F6-at-sign-metadata-kept",
        class: "failure",
        severity: "high",
        summary: "An allowlisted attr_* value containing @, a fullwidth commercial at, an IPv4 address, or a 0x wallet was kept.",
        minimal: { key: input.key, apply: threw || "none", seal: sealThrew || "none" },
        target: target.id,
      });
      return;
    }
    tally.passed += 1;
    return;
  }
  const value = restrictedValue(input.kind, input.key);
  const body = input.inArray
    ? { items: [nest(input.depth, input.key, value)] }
    : nest(input.depth || 0, input.key, value);
  let threw = "";
  try {
    target.mod.assertNoForbiddenPii(body);
  } catch (error) {
    threw = codeOf(error);
  }
  const shouldThrow = input.kind === "key" || input.kind === "alias";
  if (shouldThrow && threw !== "forbidden_pii") {
    tally.failed += 1;
    openGroup(groups, {
      id: "F6-restricted-key-allowed",
      class: "failure",
      severity: "high",
      summary: "assertNoForbiddenPii allowed a restricted key, including a mixed-case or snake_case alias of a camelCase key.",
      minimal: { key: input.key, depth: input.depth || 0, inArray: Boolean(input.inArray), threw: threw || "none" },
      target: target.id,
    });
    return;
  }
  if (!shouldThrow && threw === "forbidden_pii") {
    tally.failed += 1;
    openGroup(groups, {
      id: "F6-alias-false-positive",
      class: "failure",
      severity: "medium",
      summary: "assertNoForbiddenPii rejected a key that does not normalize to a restricted name.",
      minimal: { key: input.key },
      target: target.id,
    });
    return;
  }
  if (target.seal && shouldThrow) {
    let sealThrew = "";
    try {
      target.seal({ mode: "payment" }, { channel: "care", body: { attribution: body } });
    } catch (error) {
      sealThrew = codeOf(error);
    }
    if (sealThrew !== "forbidden_pii" && sealThrew !== "stripe_metadata") {
      tally.failed += 1;
      openGroup(groups, {
        id: "F6-seal-allowed-restricted-key",
        class: "failure",
        severity: "high",
        summary: "sealCheckoutSession did not refuse a restricted key inside attribution.",
        minimal: { key: input.key, code: sealThrew || "none" },
        target: target.id,
      });
      return;
    }
  }
  tally.passed += 1;
}

function runF7(target, input, groups, tally) {
  tally.total += 1;
  const params = opsParams(input.mode, input.ops);
  let applyOut;
  let applyCode = "";
  try {
    applyOut = target.mod.applyStripeCheckoutAttribution(params, stripeFields());
  } catch (error) {
    applyCode = codeOf(error);
  }
  const applyProblems = applyCode ? [`throw:${applyCode}`] : opsProblems(applyOut, input.mode, input.ops);
  if (applyProblems.length) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F7-operational-keys-dropped",
      class: "failure",
      severity: "medium",
      summary: "applyStripeCheckoutAttribution dropped operational keys on session metadata, payment_intent_data, subscription_data, or invoice_creation.invoice_data.",
      minimal: { mode: input.mode, problems: applyProblems.slice(0, 4) },
      target: target.id,
    });
  } else {
    tally.passed += 1;
  }
  if (!target.seal) return;
  tally.total += 1;
  let sealed;
  let sealCode = "";
  try {
    sealed = target.seal(params, { channel: "care", body: {} });
  } catch (error) {
    sealCode = codeOf(error);
  }
  const sealProblems = sealCode ? [`throw:${sealCode}`] : opsProblems(sealed, input.mode, input.ops);
  if (sealProblems.length) {
    tally.failed += 1;
    openGroup(groups, {
      id: "F7-seal-operational-keys",
      class: "failure",
      severity: "medium",
      summary: "sealCheckoutSession did not keep operational keys on the session and the legal child metadata.",
      minimal: { mode: input.mode, problems: sealProblems.slice(0, 4) },
      target: target.id,
    });
    return;
  }
  tally.passed += 1;
}

export async function runSuiteA(checkouts, seed) {
  const plan = buildSuiteACases(seed);
  const loaded = await loadTargets(checkouts);
  const groups = new Map();
  const tally = { total: 0, passed: 0, failed: 0, drifts: 0 };
  const runnable = loaded.filter((target) => target.mod);
  for (const target of runnable) {
    for (const input of plan.f1) runF1(target, input, groups, tally);
    for (const input of plan.f2) runF2(target, input, plan.headerName, groups, tally);
    for (const input of plan.f4) runF4(target, input, groups, tally);
    for (const input of plan.f5) await runF5(target, input, groups, tally);
    for (const input of plan.f6) runF6(target, input, groups, tally);
    for (const input of plan.f7) runF7(target, input, groups, tally);
  }
  const findings = [...groups.values()].sort((a, b) => a.id.localeCompare(b.id));
  return {
    id: "A",
    families: FAMILIES,
    inputs_per_family: PER_FAMILY,
    inputs: PER_FAMILY * FAMILIES.length,
    note: "F3 is covered inside the F2 livemode and QA partition cases.",
    targets: loaded.map((target) => ({
      id: target.id,
      sha: target.sha,
      moduleSha256: target.moduleSha256 || null,
      loadError: target.loadError || null,
    })),
    cases: tally.total,
    passed: tally.passed,
    failed: tally.failed,
    drift_cases: tally.drifts,
    findings,
  };
}
