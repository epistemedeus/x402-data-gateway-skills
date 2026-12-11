// SPDX-License-Identifier: MIT
// Call one catalog tool. Dry-run stops at the quote. Paid mode reserves spend before signing.

import { USER_AGENT } from "./catalog.mjs";
import { createGuardedPaymentHeaders, inspectPaymentChallenge } from "./payment-adapters.mjs";
import { filterPaymentHeaders } from "./payment-headers.mjs";
import { appendReceipt } from "./quote-parser.mjs";

export { filterPaymentHeaders };

const HARD_READ_LIMIT = 8_000_000;

export function buildHttpRequest(tool, args) {
  const input = args && typeof args === "object" && !Array.isArray(args) ? args : {};
  const properties = tool.inputSchema && tool.inputSchema.properties ? tool.inputSchema.properties : {};
  const names = new Set(Object.keys(properties));
  const allowExtra = tool.inputSchema && tool.inputSchema.additionalProperties === true;
  const clean = {};
  for (const [key, value] of Object.entries(input)) {
    if (names.size > 0 && !names.has(key) && !allowExtra) continue;
    if (names.size === 0 && !allowExtra) continue;
    if (typeof value === "string" && /[\r\n]/.test(value)) {
      throw new Error("invalid_argument");
    }
    clean[key] = value;
  }
  const base = new URL(tool.url);
  let route = tool.route || base.pathname;
  for (const [key, value] of Object.entries(clean)) {
    const token = `{${key}}`;
    if (!route.includes(token)) continue;
    route = route.replaceAll(token, encodeURIComponent(String(value)));
    delete clean[key];
  }
  const url = new URL(route, base.origin);
  if (url.origin !== base.origin) throw new Error("origin_mismatch");
  if ((tool.location || "query") === "body") {
    return { url, method: tool.method || "POST", body: JSON.stringify(clean) };
  }
  for (const [key, value] of Object.entries(clean)) {
    if (value == null) continue;
    if (Array.isArray(value)) url.searchParams.set(key, value.map((item) => String(item)).join(","));
    else if (typeof value === "object") url.searchParams.set(key, JSON.stringify(value));
    else url.searchParams.set(key, String(value));
  }
  return { url, method: tool.method || "GET", body: null };
}

async function readBounded(response, limit) {
  const reader = response.body && response.body.getReader ? response.body.getReader() : null;
  if (!reader) return { overflow: false, bytes: new Uint8Array() };
  const chunks = [];
  let total = 0;
  try {
    while (true) {
      const step = await reader.read();
      if (step.done) break;
      total += step.value.byteLength;
      if (total > limit) {
        await reader.cancel().catch(() => {});
        return { overflow: true, bytes: concat(chunks) };
      }
      chunks.push(step.value);
    }
  } finally {
    try {
      reader.releaseLock?.();
    } catch {
      // cancel() already released the reader.
    }
  }
  return { overflow: false, bytes: concat(chunks) };
}

function concat(chunks) {
  const total = chunks.reduce((sum, chunk) => sum + chunk.byteLength, 0);
  const out = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return out;
}

function headerValue(headers, name) {
  return headers.get(name) || headers.get(name.toLowerCase()) || null;
}

function decodeText(bytes) {
  return new TextDecoder("utf-8", { fatal: false }).decode(bytes);
}

function cacheKey(tool, url, byteCeiling) {
  return {
    url: url.toString(),
    schemaDigest: tool.schemaDigest,
    mediaType: tool.mediaType || "application/json",
    byteCeiling,
  };
}

function maybeStore(cache, key, bytes, mediaType) {
  const actual = (mediaType || "").split(";")[0].trim().toLowerCase();
  const declared = String(key.mediaType || "").toLowerCase();
  if (declared && actual && actual !== declared) return;
  cache.set(key, bytes);
}

async function requestOnce(spec, paymentHeaders, timeoutMs) {
  const headers = {
    accept: "application/json, text/event-stream",
    "user-agent": USER_AGENT,
  };
  if (spec.body != null) headers["content-type"] = "application/json";
  Object.assign(headers, paymentHeaders || {});
  const response = await fetch(spec.url, {
    method: spec.method,
    headers,
    body: spec.body,
    redirect: "manual",
    signal: AbortSignal.timeout(timeoutMs),
  });
  if (response.status >= 300 && response.status < 400) {
    await response.body?.cancel?.().catch(() => {});
    return { redirect: true, status: response.status };
  }
  return { redirect: false, response };
}

function receiptBase(tool, url, extra) {
  return {
    tool: tool.name,
    host: url.hostname,
    path: url.pathname,
    ...extra,
  };
}

function quoteFields(parsed) {
  return {
    protocol: parsed.protocol,
    asset: parsed.offer.asset,
    network: parsed.offer.network,
    amount: parsed.offer.amount,
    priceUsd: parsed.offer.priceUsd,
    payTo: parsed.offer.payTo,
    headerBytes: parsed.bytes,
  };
}

async function callRemoteMcp(tool, args) {
  const headers = {
    accept: "application/json, text/event-stream",
    "content-type": "application/json",
    "user-agent": USER_AGENT,
  };
  if (tool.session) headers["mcp-session-id"] = tool.session;
  const response = await fetch(tool.mcpUrl, {
    method: "POST",
    headers,
    redirect: "manual",
    signal: AbortSignal.timeout(30000),
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "tools/call",
      params: { name: tool.remoteName, arguments: args && typeof args === "object" ? args : {} },
    }),
  });
  if (response.status >= 300 && response.status < 400) {
    await response.body?.cancel?.().catch(() => {});
    return { isError: true, text: JSON.stringify({ error: "redirect_blocked" }) };
  }
  const body = await response.json();
  if (body.error) {
    return { isError: true, text: JSON.stringify({ error: body.error.message || "remote_tool_error" }) };
  }
  const result = body.result || {};
  const text = Array.isArray(result.content)
    ? result.content.map((part) => (part && part.text) || "").filter(Boolean).join("\n")
    : JSON.stringify(result);
  return { isError: result.isError === true, text };
}

export async function executeTool(tool, args, ctx) {
  if (tool.transport === "local") {
    return { isError: false, text: JSON.stringify(tool.record || {}) };
  }
  if (tool.transport === "mcp") return callRemoteMcp(tool, args);

  let spec;
  try {
    spec = buildHttpRequest(tool, args);
  } catch (error) {
    return { isError: true, text: JSON.stringify({ error: error.message || "invalid_argument" }) };
  }

  const key = cacheKey(tool, spec.url, ctx.byteCeiling);
  const hit = ctx.cache.get(key);
  if (hit) {
    appendReceipt(receiptBase(tool, spec.url, { outcome: "cached", priceUsd: "0" }), ctx.env);
    return { isError: false, text: decodeText(hit.bytes), cached: true };
  }

  let unpaid;
  try {
    unpaid = await requestOnce(spec, null, ctx.timeoutMs || 30000);
  } catch (error) {
    return { isError: true, text: JSON.stringify({ error: "request_failed", detail: error.message || "request_failed" }) };
  }
  if (unpaid.redirect) {
    return { isError: true, text: JSON.stringify({ error: "redirect_blocked", status: unpaid.status }) };
  }

  const limit = Math.min(HARD_READ_LIMIT, Math.max(ctx.byteCeiling, 1));
  if (unpaid.response.status === 200) {
    const read = await readBounded(unpaid.response, limit);
    if (read.overflow) {
      return { isError: true, text: JSON.stringify({ error: "response_over_ceiling" }) };
    }
    maybeStore(ctx.cache, key, read.bytes, headerValue(unpaid.response.headers, "content-type"));
    return { isError: false, text: decodeText(read.bytes) };
  }

  if (unpaid.response.status !== 402) {
    const read = await readBounded(unpaid.response, Math.min(limit, 65536));
    return {
      isError: true,
      text: JSON.stringify({
        error: "unexpected_status",
        status: unpaid.response.status,
        body: decodeText(read.bytes).slice(0, 500),
      }),
    };
  }

  const paymentRequired = headerValue(unpaid.response.headers, "payment-required")
    || headerValue(unpaid.response.headers, "x-payment-required");
  const wwwAuthenticate = headerValue(unpaid.response.headers, "www-authenticate");
  await readBounded(unpaid.response, 65536);
  const inspection = inspectPaymentChallenge({ paymentRequired, wwwAuthenticate });
  const parsed = inspection.parsed;
  if (!inspection.ok) {
    appendReceipt(receiptBase(tool, spec.url, {
      outcome: "rejected",
      reason: inspection.reason || (parsed && parsed.reason) || "malformed_header",
      headerBytes: parsed && parsed.bytes,
    }), ctx.env);
    return {
      isError: true,
      text: JSON.stringify({
        error: inspection.reason || (parsed && parsed.reason) || "malformed_header",
        headerBytes: parsed ? parsed.bytes : 0,
        budget: parsed && parsed.budget != null ? parsed.budget : null,
      }),
    };
  }

  const fields = quoteFields(parsed);
  const guardInput = {
    amountUsdMicros: parsed.offer.priceUsdMicros,
    host: spec.url.hostname,
    recipient: parsed.offer.payTo,
  };
  if (!ctx.pay) {
    const guard = ctx.guard.evaluate(guardInput);
    appendReceipt(receiptBase(tool, spec.url, { outcome: "quoted", ...fields }), ctx.env);
    return {
      isError: false,
      text: JSON.stringify({
        mode: "dry-run",
        paid: false,
        quote: {
          protocol: parsed.protocol,
          asset: parsed.offer.asset,
          network: parsed.offer.network,
          amount: parsed.offer.amount,
          priceUsd: parsed.offer.priceUsd,
          payTo: parsed.offer.payTo,
          headerBytes: parsed.bytes,
          resourceUrl: parsed.resourceUrl,
        },
        guard,
      }),
    };
  }

  const reservation = ctx.guard.reserve(guardInput);
  if (!reservation.ok) {
    appendReceipt(receiptBase(tool, spec.url, {
      outcome: "rejected",
      reason: reservation.reason,
      ...fields,
    }), ctx.env);
    return { isError: true, text: JSON.stringify({ error: reservation.reason, quote: fields, guard: reservation }) };
  }

  let paymentHeaders;
  try {
    paymentHeaders = await createGuardedPaymentHeaders({
      approved: true,
      protocol: inspection.protocol,
      official: inspection.official,
      parsed,
      challenge: paymentRequired || wwwAuthenticate,
      resourceUrl: spec.url.toString(),
      signer: ctx.signer,
    });
  } catch (error) {
    ctx.guard.release(reservation.id);
    const reason = error.code === "signer_failed" || error.code === "payment_adapter_failed" || error.code === "spend_guard"
      ? error.code
      : "signer_failed";
    appendReceipt(receiptBase(tool, spec.url, { outcome: "rejected", reason, ...fields }), ctx.env);
    const detail = error.cause && error.cause.message ? error.cause.message : (error.message || reason);
    return { isError: true, text: JSON.stringify({ error: reason === "spend_guard" ? "spend_guard" : "signer_failed", detail }) };
  }

  if (!Object.keys(paymentHeaders).length) {
    ctx.guard.release(reservation.id);
    appendReceipt(receiptBase(tool, spec.url, { outcome: "rejected", reason: "signer_headers_missing", ...fields }), ctx.env);
    return { isError: true, text: JSON.stringify({ error: "signer_headers_missing" }) };
  }

  let paid;
  try {
    paid = await requestOnce(spec, paymentHeaders, ctx.timeoutMs || 30000);
  } catch (error) {
    ctx.guard.release(reservation.id);
    appendReceipt(receiptBase(tool, spec.url, { outcome: "rejected", reason: "paid_request_failed", ...fields }), ctx.env);
    return { isError: true, text: JSON.stringify({ error: "paid_request_failed", detail: error.message || "paid_request_failed" }) };
  }
  if (paid.redirect || paid.response.status !== 200) {
    ctx.guard.release(reservation.id);
    const status = paid.redirect ? paid.status : paid.response.status;
    if (!paid.redirect) await readBounded(paid.response, 65536);
    appendReceipt(receiptBase(tool, spec.url, { outcome: "rejected", reason: "paid_status", status, ...fields }), ctx.env);
    return { isError: true, text: JSON.stringify({ error: "paid_status", status }) };
  }

  const read = await readBounded(paid.response, limit);
  if (read.overflow) {
    ctx.guard.release(reservation.id);
    appendReceipt(receiptBase(tool, spec.url, { outcome: "rejected", reason: "response_over_ceiling", ...fields }), ctx.env);
    return { isError: true, text: JSON.stringify({ error: "response_over_ceiling" }) };
  }
  ctx.guard.commit(reservation.id);
  maybeStore(ctx.cache, key, read.bytes, headerValue(paid.response.headers, "content-type"));
  appendReceipt(receiptBase(tool, spec.url, { outcome: "settled", ...fields }), ctx.env);
  return { isError: false, text: decodeText(read.bytes), paid: true };
}
