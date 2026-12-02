#!/usr/bin/env node
import { writeFileSync } from 'node:fs';
import { execute } from '../lib/cli.mjs';

const targets = [
  ['coingecko-ids', 'https://pro-api.coingecko.com/api/v3/x402/simple/price?ids=bitcoin&vs_currencies=usd'],
  ['coingecko-docs-symbols', 'https://pro-api.coingecko.com/api/v3/x402/simple/price?vs_currencies=usd&symbols=btc'],
  ['x402atlas-websearch', 'https://websearch.use.x402atlas.com/search'],
  ['x402atlas-price', 'https://coingecko.use.x402atlas.com/price'],
  ['seller-integrity-audit', 'https://agents.samedaydesk.com/commerce/seller-integrity-audit?origin=https%3A%2F%2Fagents.samedaydesk.com&route=%2Fcommerce%2Fpayment-offer-preflight&method=GET'],
];

const report = await execute({
  urls: targets.map(([, url]) => url),
  specs: ['https://agents.samedaydesk.com/openapi.json'],
  unitsUrl: 'https://neomorphic.io/commons/units.json',
  unitsFile: '',
  catalog: '',
  origin: 'https://example.com',
  timeoutMs: 25_000,
  preflight: true,
  strict: false,
  json: true,
  allowLoopback: false,
});

const compact = {
  ok: report.ok,
  errorCount: report.errorCount,
  warningCount: report.warningCount,
  units: report.units,
  results: report.results.map((result) => ({
    target: result.target,
    kind: result.kind,
    http: result.http,
    findings: result.findings.map((finding) => ({
      severity: finding.severity,
      code: finding.code,
      message: finding.message,
      unitId: finding.unit?.id ?? null,
      unitMissing: Boolean(finding.unit?.missing),
    })),
  })),
};

const out = '/tmp/x402-wave6/smoke-report.json';
writeFileSync(out, `${JSON.stringify(compact, null, 2)}\n`);
process.stdout.write(`${JSON.stringify(compact, null, 2)}\n`);
const blocked = compact.results.some((result) => result.findings.some((finding) => finding.code === 'probe_failed' || finding.code === 'spec_fetch_failed' || finding.code === 'units_unavailable'));
process.exit(blocked ? 1 : 0);
