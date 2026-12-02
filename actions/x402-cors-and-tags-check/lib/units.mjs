import { CORS_UNIT_ID, HEADER_SIZE_UNIT_ID, TAG_CODES, UNIT_ID_BY_CODE } from './constants.mjs';

export function recordsFromUnits(doc) {
  if (Array.isArray(doc)) return doc;
  if (doc && Array.isArray(doc.data)) return doc.data;
  const error = new Error('units document has no data array.');
  error.code = 'units_unreadable';
  throw error;
}

export function summarizeUnit(record) {
  const extensions = record && record.extensions && typeof record.extensions === 'object' ? record.extensions : {};
  const fix = extensions['neomorphic:fix'] && typeof extensions['neomorphic:fix'] === 'object'
    ? extensions['neomorphic:fix']
    : {};
  const insight = record && record.insight && typeof record.insight === 'object' ? record.insight : {};
  const steps = Array.isArray(fix.steps) ? fix.steps.filter((step) => typeof step === 'string') : [];
  const sources = Array.isArray(extensions['neomorphic:sources'])
    ? extensions['neomorphic:sources']
      .filter((source) => source && typeof source.url === 'string')
      .map((source) => ({ kind: source.kind ?? '', url: source.url }))
    : [];
  const fixSummary = typeof fix.summary === 'string'
    ? fix.summary
    : (typeof insight.action === 'string' ? insight.action : '');
  return {
    id: record.id,
    title: typeof extensions['neomorphic:title'] === 'string' ? extensions['neomorphic:title'] : '',
    fixSummary,
    steps,
    sources,
  };
}

export function findTagCapUnit(records) {
  for (const record of records) {
    const code = String(record?.extensions?.['neomorphic:signature']?.code || '');
    const summary = JSON.stringify(record?.insight ?? {}).toLowerCase();
    const fix = JSON.stringify(record?.extensions?.['neomorphic:fix'] ?? {}).toLowerCase();
    const blob = `${code.toLowerCase()} ${summary} ${fix}`;
    const aboutTags = blob.includes('resource.tags') || (blob.includes('tags') && blob.includes('bazaar'));
    const aboutCap = blob.includes('at most 5') || blob.includes('5 entries') || blob.includes('more than 5') || blob.includes('tag cap');
    if (aboutTags && aboutCap && record.id !== HEADER_SIZE_UNIT_ID && record.id !== CORS_UNIT_ID) return record;
  }
  return null;
}

export function attachUnits(findings, records) {
  const list = Array.isArray(records) ? records : [];
  const byId = new Map(list.filter((record) => record && record.id).map((record) => [record.id, record]));
  const tagUnit = findTagCapUnit(list);
  const missing = new Set();
  for (const finding of findings) {
    if (TAG_CODES.has(finding.code)) {
      finding.unit = tagUnit ? summarizeUnit(tagUnit) : null;
      if (!tagUnit) finding.unitNote = 'No Commons unit in this file matched the 5-tag cap. The cited rule is the official bazaar extension.';
      continue;
    }
    const id = UNIT_ID_BY_CODE[finding.code];
    if (!id) continue;
    const record = byId.get(id);
    if (!record) {
      finding.unit = { id, missing: true };
      missing.add(id);
      continue;
    }
    finding.unit = summarizeUnit(record);
  }
  return { findings, missingUnitIds: [...missing] };
}
