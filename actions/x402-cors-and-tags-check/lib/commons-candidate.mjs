import { createHash } from 'node:crypto';

export const SCHEMA_SOURCE = 'https://neomorphic.io/commons/units.json';

const SURFACES = new Set([
  'x402', 'mpp', 'facilitator', 'bazaar', 'catalog', 'mcp', 'mcp-registry', 'a2a',
  'openapi', 'release', 'irs', 'formation', 'banking', 'payments-platform', 'app-store',
]);
const ESCALATION = { mcp: 'mcp-a2a', 'mcp-registry': 'mcp-a2a', a2a: 'mcp-a2a' };
const SKIP_CODES = new Set([
  'units_unavailable', 'units_unreadable', 'unit_id_absent', 'transport', 'body_too_large',
  'probe_failed', 'spec_fetch_failed', 'catalog_unreadable', 'tools_call_sent',
]);
const PROVIDER_RE = /^[a-z0-9][a-z0-9.-]{1,47}$/;
const CODE_RE = /^[a-z0-9][a-z0-9_.:-]{1,95}$/;
const UNIT_ID_RE = /^ku_[0-9a-f]{32}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const UNIT_KEYS = new Set([
  'id', 'version', 'domains', 'insight', 'context', 'evidence', 'tier', 'created_by', 'flags', 'extensions',
]);

export function clean(text, limit) {
  let value = String(text ?? '').replaceAll('\u2014', '-').replaceAll('\u2013', '-');
  value = value.split(/\s+/).filter(Boolean).join(' ');
  if (value.length > limit) value = `${value.slice(0, limit - 3).trimEnd()}...`;
  return value;
}

export function candidateId(key) {
  return `ku_${createHash('sha256').update(key, 'utf8').digest('hex').slice(0, 32)}`;
}

function providerFor(url, fallback) {
  let host = '';
  if (url) {
    try {
      host = new URL(String(url)).hostname.toLowerCase().replace(/\.$/, '');
    } catch {
      host = '';
    }
  }
  if (PROVIDER_RE.test(host)) return host;
  if (PROVIDER_RE.test(fallback || '')) return fallback;
  return 'local-check';
}

function codeSlug(code) {
  let slug = String(code || '').toLowerCase().replace(/[^a-z0-9_.:-]/g, '-').replace(/-{2,}/g, '-').replace(/^-|-$/g, '');
  if (!CODE_RE.test(slug)) slug = 'unmatched-check';
  return slug.slice(0, 96);
}

function indexRecords(records) {
  const list = Array.isArray(records) ? records : Object.values(records || {});
  const byId = new Map();
  const keys = new Set();
  for (const record of list) {
    if (!record || typeof record.id !== 'string') continue;
    byId.set(record.id, record);
    const key = record.extensions?.['neomorphic:signature']?.key;
    if (typeof key === 'string' && key) keys.add(key);
  }
  return { byId, keys };
}

function classification(finding) {
  if (!finding || finding.severity !== 'error') return 'ignore';
  if (SKIP_CODES.has(String(finding.code || ''))) return 'ignore';
  if (String(finding.unitNote || '').toLowerCase().includes('already matched')) return 'ignore';
  if (finding.unit && finding.unit.id) {
    if (finding.unit.missing === true || finding.unit.catalogMatch === false) return 'known-missing';
    return 'matched';
  }
  return 'unmatched';
}

function surfaceFor(code, url, fallback, kindByUrl) {
  if (String(code).startsWith('openapi_')) return 'openapi';
  const kind = kindByUrl?.get?.(url) || kindByUrl?.[url];
  if (kind === 'mcp' || kind === 'a2a' || kind === 'x402') return kind;
  return SURFACES.has(fallback) ? fallback : 'x402';
}

function httpsUrls(values) {
  const found = [];
  for (const value of values || []) {
    const text = String(value || '');
    try {
      const url = new URL(text);
      if (url.protocol !== 'https:' || url.username || url.password) continue;
      url.search = '';
      url.hash = '';
      if (url.href.length <= 600 && !found.includes(url.href)) found.push(url.href);
    } catch {
      // The local diagnostic retains the original target.
    }
  }
  return found;
}

function clock(now) {
  const date = now instanceof Date ? now : new Date();
  const iso = date.toISOString();
  const day = iso.slice(0, 10);
  const stamp = `${iso.slice(0, 19)}Z`;
  const stale = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate() + 14)).toISOString().slice(0, 10);
  return { day, stamp, stale };
}

function statusOf(finding) {
  for (const key of ['status', 'http']) {
    const value = finding[key];
    if (typeof value === 'number' && Number.isInteger(value) && value >= 100 && value <= 599) return value;
  }
  const nested = finding.http;
  if (nested && Number.isInteger(nested.status) && nested.status >= 100 && nested.status <= 599) return nested.status;
  return null;
}

function iterFindings(report) {
  const rows = [];
  for (const result of report.results || []) {
    for (const finding of result.findings || []) rows.push([finding, result.target || '']);
  }
  for (const finding of report.findings || []) rows.push([finding, finding.url || report.url || '']);
  return rows;
}

function buildUnit(group, checker, when) {
  const { surface, provider, code } = group;
  const key = `${surface}/${provider}/${code}`;
  const messages = group.messages;
  const summary = clean(messages[0], 500) || clean(`Unmatched ${code.replaceAll('_', ' ')}`, 500);
  const detail = clean(`${messages.join(' ')} Loaded catalog had no matching unit for ${key}. Emitted by ${checker} as a dry run. publish is false. No network write.`, 8000);
  const action = clean(`Correct the ${code.replaceAll('_', ' ')} failure. The checker reported: ${messages[0]}`, 2000);
  let title = clean(`Unmatched ${code.replaceAll('_', ' ')}`, 120);
  if (title.length < 8) title = 'Unmatched check failure';
  let fixSummary = clean(action, 600);
  if (fixSummary.length < 8) fixSummary = 'Correct the unmatched check failure.';
  const steps = messages.slice(0, 12).map((message) => clean(message, 400)).filter(Boolean);
  if (steps.length === 0) steps.push(fixSummary.slice(0, 400));
  const sources = [];
  const observed = httpsUrls([group.url]);
  if (observed.length) {
    sources.push({
      kind: 'observation',
      url: observed[0],
      observed_at: when.day,
      note: clean(messages[0], 400) || 'Unpaid check observation.',
    });
  } else {
    sources.push({
      kind: 'observation',
      observed_at: when.day,
      note: clean(`Target ${group.url}. ${messages[0]}`, 400) || 'Unpaid check observation.',
    });
  }
  for (const spec of httpsUrls(group.specs).slice(0, 4)) {
    sources.push({
      kind: 'doc',
      url: spec,
      observed_at: when.day,
      note: clean(`Spec cited by ${checker} for ${code}.`, 400),
    });
  }
  const signature = {
    surface,
    provider,
    code,
    key,
    versions: clean(`${checker} dry-run`, 120),
    environment: 'unpaid read-only check',
  };
  if (group.http != null) signature.http = group.http;
  return {
    id: candidateId(key),
    version: 1,
    domains: [surface],
    insight: { summary, detail, action },
    context: { pattern: clean(code, 200) || 'unmatched' },
    evidence: {
      confidence: 1,
      confirmations: 1,
      first_observed: when.stamp,
      last_confirmed: when.stamp,
    },
    tier: 'public',
    created_by: clean(`dry-run:${checker}`, 256) || 'dry-run:checker',
    flags: [],
    extensions: {
      'neomorphic:title': title,
      'neomorphic:signature': signature,
      'neomorphic:status': 'open',
      'neomorphic:fix': { summary: fixSummary, steps },
      'neomorphic:sources': sources.slice(0, 12),
      'neomorphic:author': { kind: 'unsigned' },
      'neomorphic:escalation': ESCALATION[surface] || 'seller',
      'neomorphic:observed_at': when.day,
      'neomorphic:updated_at': when.day,
      'neomorphic:stale_after': when.stale,
    },
  };
}

export function buildEnvelope(report, { checker, surface, records, now, kindByUrl, specUrls } = {}) {
  const { byId, keys } = indexRecords(records);
  const when = clock(now);
  const groups = new Map();
  const skipped = [];
  for (const [finding, url] of iterFindings(report)) {
    const kind = classification(finding);
    if (kind === 'ignore' || kind === 'matched') continue;
    const code = codeSlug(finding.code);
    if (kind === 'known-missing') {
      skipped.push({ code, reason: 'known-unit-not-in-catalog', id: finding.unit.id });
      continue;
    }
    const useSurface = surfaceFor(finding.code, url, surface, kindByUrl);
    const provider = providerFor(url, checker);
    const key = `${useSurface}/${provider}/${code}`;
    if (keys.has(key) || byId.has(candidateId(key))) {
      skipped.push({ code, reason: 'signature-already-in-catalog', key });
      continue;
    }
    const message = 'The checker flagged ' + code + '. Review the local finding for details.';
    const specs = [...(finding.spec || []), ...(specUrls || [])];
    const bucket = groups.get(key);
    if (!bucket) {
      groups.set(key, {
        surface: useSurface,
        provider,
        code,
        url: httpsUrls([url])[0] || '',
        messages: [message],
        specs,
        http: statusOf(finding),
      });
    } else if (!bucket.messages.includes(message) && bucket.messages.length < 12) {
      bucket.messages.push(message);
      bucket.specs.push(...specs);
    }
  }
  const units = [...groups.keys()].sort().map((key) => buildUnit(groups.get(key), checker, when));
  const envelope = {
    publish: false,
    schema_source: SCHEMA_SOURCE,
    network_write: false,
    submission: 'human-reviewed pull request only',
    contact: 'contact@neomorphic.io',
    checker,
    units,
  };
  if (skipped.length) envelope.skipped = skipped;
  return envelope;
}

export function validateUnit(unit) {
  const errors = [];
  if (!unit || typeof unit !== 'object') return ['unit is not an object'];
  for (const key of Object.keys(unit)) {
    if (!UNIT_KEYS.has(key)) errors.push(`unexpected unit keys: ${key}`);
  }
  if (Object.hasOwn(unit, 'publish')) errors.push('publish belongs on the envelope, not the unit');
  if (!UNIT_ID_RE.test(String(unit.id || ''))) errors.push('id');
  if (unit.version !== 1) errors.push('version');
  if (!Array.isArray(unit.domains) || unit.domains.length === 0) errors.push('domains');
  const insight = unit.insight || {};
  if (JSON.stringify(Object.keys(insight).sort()) !== JSON.stringify(['action', 'detail', 'summary'])) errors.push('insight keys');
  for (const [name, limit] of [['summary', 500], ['detail', 8000], ['action', 2000]]) {
    if (typeof insight[name] !== 'string' || insight[name].length === 0 || insight[name].length > limit) errors.push(`insight.${name}`);
  }
  if (typeof unit.evidence?.confidence !== 'number' || unit.evidence.confidence < 0 || unit.evidence.confidence > 1) errors.push('confidence');
  if (unit.evidence?.confirmations !== 1) errors.push('confirmations');
  if (unit.tier !== 'public') errors.push('tier');
  if (typeof unit.created_by !== 'string' || unit.created_by.length > 256) errors.push('created_by');
  if (!Array.isArray(unit.flags) || unit.flags.length !== 0) errors.push('flags');
  const extensions = unit.extensions || {};
  for (const field of [
    'neomorphic:title', 'neomorphic:signature', 'neomorphic:status', 'neomorphic:author',
    'neomorphic:observed_at', 'neomorphic:updated_at', 'neomorphic:escalation',
    'neomorphic:fix', 'neomorphic:sources', 'neomorphic:stale_after',
  ]) {
    if (!(field in extensions)) errors.push('extensions required');
  }
  const title = extensions['neomorphic:title'];
  if (typeof title !== 'string' || title.length < 8 || title.length > 120) errors.push('title');
  const signature = extensions['neomorphic:signature'] || {};
  if (!SURFACES.has(signature.surface)) errors.push('surface');
  if (!PROVIDER_RE.test(String(signature.provider || ''))) errors.push('provider');
  if (!CODE_RE.test(String(signature.code || ''))) errors.push('code');
  if (signature.key !== `${signature.surface}/${signature.provider}/${signature.code}`) errors.push('key');
  if (extensions['neomorphic:status'] !== 'open') errors.push('status');
  if (JSON.stringify(extensions['neomorphic:author']) !== JSON.stringify({ kind: 'unsigned' })) errors.push('author');
  if (!['seller', 'buyer', 'mcp-a2a', 'company', 'sell'].includes(extensions['neomorphic:escalation'])) errors.push('escalation');
  for (const field of ['neomorphic:observed_at', 'neomorphic:updated_at', 'neomorphic:stale_after']) {
    if (!DATE_RE.test(String(extensions[field] || ''))) errors.push(field);
  }
  const fix = extensions['neomorphic:fix'] || {};
  if (typeof fix.summary !== 'string' || fix.summary.length < 8 || fix.summary.length > 600) errors.push('fix.summary');
  if (!Array.isArray(fix.steps) || fix.steps.length === 0 || fix.steps.some((step) => typeof step !== 'string' || step.length < 1 || step.length > 400)) errors.push('fix.steps');
  if (!Array.isArray(extensions['neomorphic:sources']) || extensions['neomorphic:sources'].length === 0) errors.push('sources');
  for (const source of extensions['neomorphic:sources'] || []) {
    if (!['observation', 'issue', 'pull-request', 'release', 'doc', 'transaction', 'unit'].includes(source.kind)) errors.push('source.kind');
    if (!DATE_RE.test(String(source.observed_at || ''))) errors.push('source.observed_at');
    if (typeof source.note !== 'string' || source.note.length < 1 || source.note.length > 400) errors.push('source.note');
    if (source.url != null && !String(source.url).startsWith('https://')) errors.push('source.url');
  }
  const blob = JSON.stringify(unit);
  if (blob.includes('\u2014') || blob.includes('\u2013')) errors.push('forbidden mark');
  return errors;
}

export function validateEnvelope(envelope) {
  const errors = [];
  if (!envelope || typeof envelope !== 'object') return ['envelope is not an object'];
  if (envelope.publish !== false) errors.push('publish');
  if (envelope.network_write !== false) errors.push('network_write');
  if (envelope.schema_source !== SCHEMA_SOURCE) errors.push('schema_source');
  if (!Array.isArray(envelope.units)) return [...errors, 'units'];
  for (const unit of envelope.units) errors.push(...validateUnit(unit));
  return errors;
}
