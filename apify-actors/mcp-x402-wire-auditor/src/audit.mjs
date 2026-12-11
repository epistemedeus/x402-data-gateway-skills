import { classifyUrl, fetchPublic } from './http.mjs';
import { fixesFor } from './fixes.mjs';
import { badgeUrlFor, repairFields, repairFor, WIRE_CHECK_URL } from './repair.mjs';

const HOST_EVENT = 'host-audited';
const LINE_LIMIT = 8190;
const WARN_LIMIT = 6500;
const LLMS_STORE_BYTES = 131072;
const LLMS_COUNT_CAP = 262144;
const LLMS_BYTE_BUDGET = 100000;
const LLMS_OVERSIZE_PENALTY = 15;
const DISCOVERY_REPAIR_URL = 'https://samedaydesk.com/care/buy?offer=agent_front_door';
const BIDI = /[\u202A-\u202E\u2066-\u2069\u200B-\u200F\uFEFF]/;
const LOCAL_URL = /https?:\/\/(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?::\d+)?(?:[/?#]|$)/i;

export function clampInt(value, fallback, min, max) {
  const number = Number(value);
  if (!Number.isInteger(number)) return fallback;
  return Math.min(max, Math.max(min, number));
}

export function normalizeUrlList(value, max = 200) {
  const raw = Array.isArray(value) ? value : [];
  const seen = new Set();
  const accepted = [];
  let dropped = 0;
  for (const item of raw) {
    const text = String(item ?? '').trim();
    if (!text || seen.has(text)) continue;
    seen.add(text);
    if (accepted.length >= max) {
      dropped += 1;
      continue;
    }
    accepted.push(text);
  }
  return { accepted, dropped };
}

export const TRIAL_URL = 'https://agents.samedaydesk.com';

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

export function resolveUrlList(input, max = 200) {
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

export function grade(score) {
  if (score >= 90) return 'A';
  if (score >= 75) return 'B';
  if (score >= 60) return 'C';
  if (score >= 40) return 'D';
  return 'F';
}

export function toScore(earned, applicable) {
  if (applicable <= 0) return 0;
  return Math.round((100 * earned) / applicable);
}

function parseJson(text) {
  try {
    const value = JSON.parse(text);
    if (!value || typeof value !== 'object' || Array.isArray(value)) return { ok: false, value: null };
    return { ok: true, value };
  } catch {
    return { ok: false, value: null };
  }
}

function validEntry(entry) {
  if (!entry || typeof entry !== 'object' || Array.isArray(entry)) return false;
  if (typeof entry.identifier !== 'string' || entry.identifier.length === 0) return false;
  if (typeof entry.type !== 'string' || entry.type.length === 0) return false;
  const hasUrl = typeof entry.url === 'string' && entry.url.length > 0;
  const hasData = entry.data !== undefined && entry.data !== null;
  return hasUrl !== hasData;
}

function walk(node, visit) {
  if (!node || typeof node !== 'object') return;
  visit(node);
  for (const value of Object.values(node)) {
    if (value && typeof value === 'object') walk(value, visit);
  }
}

function findBidi(node, path = '$') {
  if (typeof node === 'string') return BIDI.test(node) ? path : null;
  if (!node || typeof node !== 'object') return null;
  const entries = Array.isArray(node) ? node.entries() : Object.entries(node);
  for (const [key, value] of entries) {
    const found = findBidi(value, `${path}.${key}`);
    if (found) return found;
  }
  return null;
}

function findLocalUrl(node) {
  if (typeof node === 'string') return LOCAL_URL.test(node);
  if (!node || typeof node !== 'object') return false;
  return Object.values(node).some((value) => findLocalUrl(value));
}

function isCommandMcp(node) {
  let found = false;
  walk(node, (value) => {
    if (found || !value || Array.isArray(value)) return;
    const transport = String(value.transport || value.type || '').toLowerCase();
    if (transport === 'stdio' || transport === 'command') found = true;
    if (typeof value.command === 'string' && value.command.trim()) found = true;
  });
  return found;
}

function toolHints(card) {
  const tools = Array.isArray(card?.tools) ? card.tools : [];
  const missing = [];
  const contradictory = [];
  for (const tool of tools) {
    const name = typeof tool?.name === 'string' ? tool.name : 'unnamed';
    const readOnly = tool?.annotations?.readOnlyHint ?? tool?.readOnlyHint;
    const destructive = tool?.annotations?.destructiveHint ?? tool?.destructiveHint;
    if (typeof readOnly !== 'boolean') missing.push(name);
    if (readOnly === true && destructive === true) contradictory.push(name);
  }
  return {
    toolCount: tools.length,
    missing,
    contradictory,
    ok: missing.length === 0 && contradictory.length === 0,
  };
}

function headerBytes(value) {
  if (value == null) return { valueBytes: null, lineBytes: null };
  const valueBytes = Buffer.byteLength(value);
  const lineBytes = Buffer.byteLength(`PAYMENT-REQUIRED: ${value}\r\n`);
  return { valueBytes, lineBytes };
}

function exposesPayment(headers) {
  const raw = headers?.get?.('access-control-expose-headers') || '';
  const names = raw.split(',').map((part) => part.trim().toLowerCase()).filter(Boolean);
  if (names.includes('*') && names.length === 1) return false;
  return names.includes('payment-required') && names.includes('payment-response');
}

async function fetchJson(url, options) {
  const result = await fetchPublic(url, { ...options, accept: 'application/json, */*;q=0.8', maxBytes: 1_000_000 });
  const parsed = result.status === 200 ? parseJson(result.body) : { ok: false, value: null };
  return { ...result, json: parsed.ok ? parsed.value : null };
}

async function firstJson(urls, options) {
  let last = null;
  for (const url of urls) {
    const result = await fetchJson(url, options);
    last = result;
    if (result.json) return result;
  }
  return last || { status: null, json: null, body: '', finalUrl: null, error: 'network', headers: new Headers() };
}

function catalogCheck(result) {
  const json = result?.json;
  const specVersion = typeof json?.specVersion === 'string' ? json.specVersion : null;
  const entries = Array.isArray(json?.entries) ? json.entries : [];
  const validEntries = entries.filter(validEntry).length;
  const versionOk = specVersion === '0.9' || specVersion === '1.0';
  const host = json?.host;
  const hostOk = !host || (typeof host === 'object' && typeof host.displayName === 'string' && host.displayName.trim().length > 0);
  const shapeOk = Boolean(json) && versionOk && validEntries > 0;
  return {
    status: result?.status ?? null,
    specVersion,
    validEntries,
    hostDisplayName: hostOk,
    ok: shapeOk,
    points: { shape: shapeOk ? 20 : 0, host: hostOk ? 5 : 0 },
  };
}

function serverCardCheck(result) {
  const json = result?.json;
  const hasSpecVersion = Boolean(json && Object.prototype.hasOwnProperty.call(json, 'specVersion'));
  const name = typeof json?.name === 'string' ? json.name : (typeof json?.serverInfo?.name === 'string' ? json.serverInfo.name : null);
  const hints = toolHints(json);
  const ok = Boolean(json) && !hasSpecVersion && typeof name === 'string' && name.length > 0;
  return {
    status: result?.status ?? null,
    path: result?.finalUrl || null,
    hasSpecVersion,
    name,
    tools: hints,
    ok,
    points: { card: ok ? 20 : 0, hints: hints.ok ? 10 : 0 },
  };
}

function namedDoc(result, extraOk) {
  const json = result?.json;
  const name = typeof json?.name === 'string' ? json.name : null;
  const ok = Boolean(json) && extraOk(json);
  return { status: result?.status ?? null, name, ok };
}

function formatGrouped(value) {
  return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

function llmsText(result) {
  if (!result || result.status !== 200) return false;
  const body = String(result.body || '').trim();
  if (!body) return false;
  const head = body.slice(0, 240).toLowerCase();
  if (head.startsWith('<!doctype') || head.startsWith('<html') || head.includes('<head>')) return false;
  return true;
}

function llmsByteLength(result) {
  if (result && Number.isSafeInteger(result.byteLength) && result.byteLength >= 0) return result.byteLength;
  return Buffer.byteLength(result?.body || '');
}

function llmsPresence(result) {
  const pass = llmsText(result);
  const status = result?.status ?? 0;
  return {
    id: 'llms_txt',
    status,
    pass,
    detail: pass ? 'HTTP 200 text' : `HTTP ${status}`,
  };
}

function llmsOversizedCheck(result) {
  const byteLength = llmsByteLength(result);
  const oversized = Boolean(result && result.status === 200 && byteLength > LLMS_BYTE_BUDGET);
  if (!oversized) {
    const detail = result && result.status === 200
      ? `HTTP 200, ${formatGrouped(byteLength)} bytes within the 100,000 byte budget.`
      : 'No oversized llms.txt. The 100,000 byte budget applies to HTTP 200.';
    return {
      id: 'llms_txt_oversized',
      pass: true,
      skipped: false,
      points: 0,
      earned: 0,
      detail,
      ...(result && result.status === 200 ? { byteLength } : {}),
    };
  }
  const detail = [
    `context-bloat: ${formatGrouped(byteLength)} bytes > 100,000 byte budget.`,
    'Keep /llms.txt as a compact index under 100 KB and put verbose docs at /llms-full.txt.',
    'Keep an index in the first 80,000 characters.',
    `Discovery repair: One line for your customers' AI (${DISCOVERY_REPAIR_URL}).`,
  ].join(' ');
  return {
    id: 'llms_txt_oversized',
    pass: false,
    skipped: false,
    points: LLMS_OVERSIZE_PENALTY,
    earned: -LLMS_OVERSIZE_PENALTY,
    detail,
    byteLength,
  };
}

function paymentCheck(result) {
  const value = result?.headers?.get?.('payment-required') || null;
  const sizes = headerBytes(value);
  let jsonObject = false;
  let bazaarPresent = false;
  if (value) {
    const parsed = parseJson(value);
    jsonObject = parsed.ok;
    bazaarPresent = jsonObject && parsed.value?.extensions?.bazaar != null;
  }
  const over6500 = (sizes.valueBytes != null && sizes.valueBytes > WARN_LIMIT) || (sizes.lineBytes != null && sizes.lineBytes > WARN_LIMIT);
  const over8190 = (sizes.valueBytes != null && sizes.valueBytes > LINE_LIMIT) || (sizes.lineBytes != null && sizes.lineBytes > LINE_LIMIT);
  const corsOk = result?.status === 402 && exposesPayment(result.headers);
  const ok = result?.status === 402 && jsonObject && !over8190;
  return {
    httpStatus: result?.status ?? null,
    paymentRequiredBytes: sizes.valueBytes,
    paymentRequiredLineBytes: sizes.lineBytes,
    jsonObject,
    bazaarPresent,
    over6500,
    over8190,
    corsExposesPaymentHeaders: corsOk,
    ok,
    corsApplies: result?.status === 402,
    points: { payment: ok ? 10 : 0, cors: corsOk ? 5 : 0 },
  };
}

function blockersFor({ catalog, card, hints, documents }) {
  const blockers = [];
  const bidiPath = findBidi(catalog) || findBidi(card);
  if (bidiPath) {
    blockers.push({
      code: 'chatgpt_bidi_or_control_char',
      path: bidiPath,
      message: 'A display name or manifest string contains a hidden control character (U+202A). ChatGPT rejects that text.',
    });
  }
  if (isCommandMcp(card) || isCommandMcp(catalog)) {
    blockers.push({
      code: 'chatgpt_command_mcp_detected',
      message: 'Command MCP Server detected. ChatGPT needs a remote Streamable HTTP server, not a local stdio command.',
    });
  }
  if (hints?.missing?.length) {
    blockers.push({
      code: 'chatgpt_missing_readonly_hint',
      tools: hints.missing,
      message: 'A tool is missing readOnlyHint. Add a boolean annotation before you submit the app.',
    });
  }
  if (hints?.contradictory?.length) {
    blockers.push({
      code: 'chatgpt_contradictory_safety_hints',
      tools: hints.contradictory,
      message: 'A tool sets readOnlyHint and destructiveHint to true together. That is the shape behind a ChatGPT block that fires before the call reaches your machine.',
    });
  }
  if (findLocalUrl(catalog) || findLocalUrl(card) || documents.some((doc) => findLocalUrl(doc))) {
    blockers.push({
      code: 'chatgpt_localhost_url',
      message: 'A manifest URL points at localhost. Publish an HTTPS host instead.',
    });
  }
  return blockers;
}

function applyPoints(checks, preflight) {
  let earned = checks.catalog.points.shape + checks.catalog.points.host + checks.serverCard.points.card + checks.serverCard.points.hints;
  earned += checks.a2a.ok ? 15 : 0;
  earned += checks.registration.ok ? 10 : 0;
  earned += checks.x402.points.payment;
  let applicable = 20 + 5 + 20 + 10 + 15 + 10 + 10;
  if (checks.x402.corsApplies) {
    earned += checks.x402.points.cors;
    applicable += 5;
  }
  if (preflight) {
    applicable += 5;
    if (checks.chatGpt.blockers.length === 0) earned += 5;
  }
  const score = toScore(earned, applicable);
  return { earned, applicable, score, grade: grade(score) };
}

async function auditEndpoint(pageUrl, settings, options) {
  const origin = new URL(pageUrl).origin;
  const [catalogResult, cardResult, agentCard, legacyAgent, registration, payment, llmsResult] = await Promise.all([
    fetchJson(new URL('/.well-known/ai-catalog.json', origin).href, options),
    firstJson([
      new URL('/mcp/server-card', origin).href,
      new URL('/.well-known/mcp/server-card.json', origin).href,
    ], options),
    fetchJson(new URL('/.well-known/agent-card.json', origin).href, options),
    fetchJson(new URL('/.well-known/agent.json', origin).href, options),
    fetchJson(new URL('/.well-known/agent-registration.json', origin).href, options),
    fetchPublic(pageUrl, { ...options, accept: '*/*', maxBytes: 200_000 }),
    fetchPublic(new URL('/llms.txt', origin).href, {
      ...options,
      accept: 'text/plain, text/markdown, */*;q=0.1',
      maxBytes: LLMS_STORE_BYTES,
      countCap: LLMS_COUNT_CAP,
      measure: true,
    }),
  ]);
  const a2aResult = agentCard.json ? agentCard : legacyAgent;
  const catalog = catalogCheck(catalogResult);
  const serverCard = serverCardCheck(cardResult);
  const a2a = {
    ...namedDoc(a2aResult, (json) => typeof json.name === 'string' && json.name.length > 0 && (
      typeof json.url === 'string' || typeof json.serviceEndpoint === 'string' || (json.endpoints && typeof json.endpoints === 'object')
    )),
    legacyPath: !agentCard.json && Boolean(legacyAgent.json),
  };
  const registrationList = registration.json?.registrations;
  const registrationCheck = {
    status: registration.status ?? null,
    registrations: Array.isArray(registrationList) ? registrationList.length : null,
    ok: Array.isArray(registrationList),
  };
  const x402 = paymentCheck(payment);
  const llmsTxt = llmsPresence(llmsResult);
  const llmsTxtOversized = llmsOversizedCheck(llmsResult);
  const chatDocuments = [catalogResult.json, cardResult.json, a2aResult.json, registration.json].filter(Boolean);
  const blockers = settings.checkChatGptPreflight
    ? blockersFor({
      catalog: catalogResult.json,
      card: cardResult.json,
      hints: serverCard.tools,
      documents: chatDocuments,
    })
    : [];
  const checks = {
    aiCatalog: catalog,
    mcpServerCard: serverCard,
    a2aAgentCard: a2a,
    erc8004Registration: registrationCheck,
    x402,
    llmsTxt,
    llmsTxtOversized,
    chatGptPreflight: { enabled: settings.checkChatGptPreflight, blockers },
  };
  const scored = applyPoints({
    catalog,
    serverCard,
    a2a,
    registration: registrationCheck,
    x402,
    chatGpt: checks.chatGptPreflight,
  }, settings.checkChatGptPreflight);
  const penalty = llmsTxtOversized.pass ? 0 : LLMS_OVERSIZE_PENALTY;
  const score = Math.max(0, scored.score - penalty);
  const earnedPoints = Math.max(0, scored.earned - penalty);
  const failures = [];
  if (!catalog.ok) failures.push('Publish /.well-known/ai-catalog.json with specVersion 0.9 or 1.0 and at least one entry that sets url or data, not both.');
  if (!catalog.hostDisplayName) failures.push('Add host.displayName when the catalog includes a host object.');
  if (!serverCard.ok) failures.push('Publish /mcp/server-card as JSON with a name and without specVersion.');
  if (!serverCard.tools.ok) failures.push('Set annotations.readOnlyHint on every MCP tool, and do not combine readOnlyHint true with destructiveHint true.');
  if (!a2a.ok) failures.push('Publish /.well-known/agent-card.json with a name and an HTTPS url.');
  if (!registrationCheck.ok) failures.push('Publish /.well-known/agent-registration.json with a registrations array.');
  if (!x402.ok) failures.push('Return HTTP 402 with a JSON object in PAYMENT-REQUIRED, and keep the header line at or under 8190 bytes.');
  if (x402.corsApplies && !x402.corsExposesPaymentHeaders) failures.push('Set Access-Control-Expose-Headers to name PAYMENT-REQUIRED and PAYMENT-RESPONSE. A bare star does not count.');
  if (!llmsTxtOversized.pass) failures.push('Keep /llms.txt as a compact index under 100 KB and put verbose docs at /llms-full.txt. Keep an index in the first 80,000 characters.');
  for (const blocker of blockers) failures.push(blocker.message);
  const repair = repairFor(checks);
  return toDatasetItem({
    url: pageUrl,
    origin,
    score,
    grade: grade(score),
    earnedPoints,
    applicablePoints: scored.applicable,
    catalogStatus: catalog.status,
    serverCardStatus: serverCard.status,
    a2aStatus: a2a.status,
    registrationStatus: registrationCheck.status,
    paymentRequiredLineBytes: x402.paymentRequiredLineBytes,
    blockerCount: blockers.length,
    badgeUrl: badgeUrlFor(pageUrl),
    wireCheckUrl: WIRE_CHECK_URL,
    ...repairFields(repair),
    checks,
    fixSnippets: settings.includeFixSnippets ? fixesFor(failures) : null,
    error: null,
    charged: false,
    fetchedAt: new Date().toISOString(),
  });
}

export const OUTPUT_KEYS = [
  'url',
  'origin',
  'score',
  'grade',
  'earnedPoints',
  'applicablePoints',
  'catalogStatus',
  'serverCardStatus',
  'a2aStatus',
  'registrationStatus',
  'paymentRequiredLineBytes',
  'blockerCount',
  'badgeUrl',
  'wireCheckUrl',
  'repairUsd',
  'repairName',
  'repairOffer',
  'repairCheckoutUrl',
  'checks',
  'fixSnippets',
  'repair',
  'charged',
  'error',
  'fetchedAt',
];

export function toDatasetItem(item) {
  const out = {};
  for (const key of OUTPUT_KEYS) out[key] = item[key] === undefined ? null : item[key];
  return out;
}

function rejectedItem(url, reason) {
  return toDatasetItem({
    url,
    origin: null,
    score: 0,
    grade: 'F',
    earnedPoints: 0,
    applicablePoints: 0,
    catalogStatus: null,
    serverCardStatus: null,
    a2aStatus: null,
    registrationStatus: null,
    paymentRequiredLineBytes: null,
    blockerCount: 0,
    badgeUrl: badgeUrlFor(url),
    wireCheckUrl: WIRE_CHECK_URL,
    ...repairFields(null),
    checks: null,
    fixSnippets: null,
    error: reason,
    charged: false,
    fetchedAt: new Date().toISOString(),
  });
}

function roomFor(result, eventName) {
  const room = result?.chargeableWithinLimit?.[eventName];
  return typeof room === 'number' ? room : Number.POSITIVE_INFINITY;
}

export async function run(input, runtime, options = {}) {
  const fetchOptions = {
    fetchImpl: options.fetchImpl || globalThis.fetch,
    allowLoopback: options.allowLoopback === true,
  };
  const { accepted, dropped } = resolveUrlList(input, 200);
  if (accepted.length === 0) throw new Error('Add at least one URL.');
  if (dropped > 0) runtime.log.warning(`Dropped ${dropped} URLs over the 200 URL cap.`);
  const settings = {
    checkChatGptPreflight: input?.checkChatGptPreflight !== false,
    includeFixSnippets: input?.includeFixSnippets !== false,
  };
  const planned = [];
  for (const raw of accepted) {
    const classified = classifyUrl(raw, fetchOptions);
    if (!classified.ok) {
      await runtime.pushData(rejectedItem(raw, classified.reason));
      continue;
    }
    planned.push(classified.url.href);
  }
  runtime.log.info(`Auditing ${planned.length} hosts.`);
  let budget = null;
  let audited = 0;
  for (const pageUrl of planned) {
    if (budget == null && typeof runtime.canAfford === 'function' && !runtime.canAfford([HOST_EVENT])) {
      runtime.log.warning('Spending limit is below one audited host. No hosts were billed.');
      break;
    }
    if (budget != null && roomFor(budget, HOST_EVENT) < 1) break;
    const item = await auditEndpoint(pageUrl, settings, fetchOptions);
    const charge = await runtime.charge({
      eventName: HOST_EVENT,
      idempotencyKey: `host:${pageUrl}`,
    });
    if (charge.chargedCount !== 1) {
      runtime.log.warning('Spending limit reached. This host was not billed.');
      break;
    }
    item.charged = true;
    audited += 1;
    await runtime.pushData(item);
    budget = charge;
    if (roomFor(charge, HOST_EVENT) < 1) break;
  }
  if (audited === 0) {
    throw new Error('No hosts were audited. Empty run is free.');
  }
}
