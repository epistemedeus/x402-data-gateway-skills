import { redact } from './apify-compat.mjs';
import { classifyUrl } from './http.mjs';
import { measureServer } from './mcp.mjs';
import {
  COMPACT_REFERENCE,
  DEFAULT_TIMEOUT_MS,
  MAX_URLS,
  WIRE_CHECK_URL,
  actionFor,
} from './measure.mjs';

export const EVENT_NAME = 'server-measured';

export const OUTPUT_KEYS = [
  'url',
  'final_url',
  'ok',
  'tool_count',
  'tools_list_bytes',
  'estimated_tokens',
  'bloat_grade',
  'largest_tools',
  'page_count',
  'server_name',
  'server_version',
  'protocol_version',
  'compact_reference',
  'wire_check',
  'action',
  'http_status',
  'charged',
  'error',
  'error_detail',
  'fetched_at',
];

export function normalizeUrlList(value, max = MAX_URLS) {
  const list = Array.isArray(value) ? value : [];
  const seen = new Set();
  const accepted = [];
  let dropped = 0;
  for (const item of list) {
    const text = String(item ?? '').trim();
    if (!text) continue;
    let key = text;
    try {
      const url = new URL(text);
      url.hash = '';
      key = url.href;
    } catch {
      key = text;
    }
    if (seen.has(key)) continue;
    seen.add(key);
    if (accepted.length >= max) {
      dropped += 1;
      continue;
    }
    accepted.push(text);
  }
  return { accepted, dropped };
}

export const TRIAL_URL = COMPACT_REFERENCE;

function owns(input, key) {
  return input != null && Object.hasOwn(input, key);
}

function textItems(value) {
  if (Array.isArray(value)) return value;
  if (typeof value === 'string') return [value];
  return [];
}

function trimmedItems(value) {
  return textItems(value).map((item) => String(item ?? '').trim()).filter(Boolean);
}

function onlyValue(list, value) {
  return list.length > 0 && list.every((item) => item === value);
}

export function resolveUrlList(input, max = MAX_URLS) {
  const singularPresent = owns(input, 'url');
  const pluralPresent = owns(input, 'urls');
  const singular = singularPresent ? trimmedItems(input.url) : [];
  const plural = pluralPresent ? trimmedItems(input.urls) : [];
  if (!singularPresent && !pluralPresent) return normalizeUrlList([TRIAL_URL], max);
  const singularIsTrial = onlyValue(singular, TRIAL_URL);
  const pluralIsTrial = onlyValue(plural, TRIAL_URL);
  if (singular.length > 0 && pluralIsTrial && !singularIsTrial) return normalizeUrlList(singular, max);
  if (plural.length > 0 && singularIsTrial && !pluralIsTrial) return normalizeUrlList(plural, max);
  if (singular.length === 0 && plural.length === 0) return normalizeUrlList([], max);
  return normalizeUrlList([...plural, ...singular], max);
}

function timeoutMsFrom(input, options) {
  if (Number.isInteger(options.timeoutMs) && options.timeoutMs > 0) return options.timeoutMs;
  const secs = input?.timeoutSecs;
  if (Number.isInteger(secs) && secs >= 1 && secs <= 30) return secs * 1000;
  return DEFAULT_TIMEOUT_MS;
}

function publicDetail(value) {
  if (!value) return null;
  const text = redact(String(value).replace(/\s+/g, ' ').trim());
  if (!text) return null;
  return text.slice(0, 160);
}

function safeUrl(raw) {
  const text = String(raw ?? '').trim();
  try {
    const url = new URL(text);
    url.hash = '';
    url.username = '';
    url.password = '';
    return url.href.slice(0, 2000);
  } catch {
    return text.slice(0, 500);
  }
}

export function toDatasetItem(item) {
  const out = {};
  for (const key of OUTPUT_KEYS) out[key] = item[key] === undefined ? null : item[key];
  out.compact_reference = COMPACT_REFERENCE;
  out.wire_check = WIRE_CHECK_URL;
  out.action = actionFor(item.bloat_grade);
  out.largest_tools = Array.isArray(item.largest_tools) ? item.largest_tools : [];
  out.ok = item.ok === true;
  out.charged = item.charged === true;
  out.error_detail = publicDetail(item.error_detail);
  if (!out.fetched_at) out.fetched_at = new Date().toISOString();
  return out;
}

function rejectedItem(url, reason) {
  return toDatasetItem({
    url: safeUrl(url),
    final_url: null,
    ok: false,
    charged: false,
    error: reason,
    fetched_at: new Date().toISOString(),
  });
}

function roomFor(result, eventName) {
  const room = result?.chargeableWithinLimit?.[eventName];
  return typeof room === 'number' ? room : Number.POSITIVE_INFINITY;
}

export async function run(input, runtime, options = {}) {
  const fetchOptions = {
    fetchImpl: options.fetchImpl,
    lookupImpl: options.lookupImpl,
    allowLoopback: options.allowLoopback === true,
    timeoutMs: timeoutMsFrom(input, options),
    notifyTimeoutMs: options.notifyTimeoutMs,
    maxBytes: options.maxBytes,
    redirects: options.redirects,
  };
  const { accepted, dropped } = resolveUrlList(input, MAX_URLS);
  if (accepted.length === 0) throw new Error('Add at least one MCP server URL.');
  if (dropped > 0) runtime.log.warning(`Dropped ${dropped} URLs over the ${MAX_URLS} URL cap.`);
  let budget = null;
  let measured = 0;
  for (const raw of accepted) {
    const classified = classifyUrl(raw, fetchOptions);
    if (!classified.ok) {
      await runtime.pushData(rejectedItem(raw, classified.reason));
      continue;
    }
    if (budget == null && typeof runtime.canAfford === 'function' && !runtime.canAfford([EVENT_NAME])) {
      runtime.log.warning('Spending limit is below one measured server. No servers were billed.');
      break;
    }
    if (budget != null && roomFor(budget, EVENT_NAME) < 1) {
      runtime.log.warning('Spending limit reached. Remaining servers were not measured.');
      break;
    }
    const pageUrl = classified.url.href;
    let outcome;
    try {
      outcome = await measureServer(pageUrl, fetchOptions);
    } catch (error) {
      runtime.log.warning(`Skipped ${redact(pageUrl)}: network`);
      await runtime.pushData(rejectedItem(pageUrl, 'network'));
      continue;
    }
    if (!outcome.ok) {
      runtime.log.warning(`Skipped ${redact(pageUrl)}: ${outcome.fields.error}`);
      await runtime.pushData(toDatasetItem({
        ...outcome.fields,
        url: pageUrl,
        charged: false,
        ok: false,
        fetched_at: new Date().toISOString(),
      }));
      continue;
    }
    const charge = await runtime.charge({
      eventName: EVENT_NAME,
      idempotencyKey: `server:${pageUrl}`,
    });
    if (charge?.chargedCount !== 1) {
      runtime.log.warning('Spending limit reached. This server was not billed.');
      break;
    }
    measured += 1;
    const item = toDatasetItem({
      ...outcome.fields,
      url: pageUrl,
      charged: true,
      ok: true,
      fetched_at: new Date().toISOString(),
    });
    runtime.log.info(`Measured ${redact(pageUrl)}: ${item.tool_count} tools, ${item.tools_list_bytes} bytes, ${item.bloat_grade}`);
    await runtime.pushData(item);
    budget = charge;
  }
  if (measured === 0) throw new Error('No servers were measured. Empty run is free.');
}
