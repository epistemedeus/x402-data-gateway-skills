import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import {
  CHECKER_NAME,
  CHECKER_VERSION,
  CONTACT,
  CORS_UNIT_ID,
  DEFAULT_UNITS_URL,
  FETCH_SPEC_URL,
  HANDOFF_LINKS,
  HEADER_SIZE_UNIT_ID,
  ISSUE_3803_URL,
  RESEARCH_METHOD,
  SAFE_BUDGET_BYTES,
  SPEC_BAZAAR_URL,
  SPEC_HTTP_URL,
} from './constants.mjs';
import { compareCatalog } from './catalog.mjs';
import { parseAndCheckOpenApi } from './openapi.mjs';
import { assertProbeUrl, fetchText, probeUrl } from './probe.mjs';
import {
  checkTags,
  evaluateBrowserReadable,
  evaluateChallenge,
  evaluatePreflight,
  unavailableBrowserReadable,
} from './rules.mjs';
import { buildEnvelope } from './commons-candidate.mjs';
import { attachUnits, recordsFromUnits } from './units.mjs';

const HELP = `${CHECKER_NAME} ${CHECKER_VERSION}
Unpaid checks for an x402 URL or an OpenAPI spec.
Contact: ${CONTACT}

  node bin/check.mjs --url https://api.example/resource --spec openapi.json

Options:
  --url URL              HTTPS URL to GET unpaid. Repeat for more than one.
  --spec PATH_OR_URL     OpenAPI JSON or YAML file, or an https URL. Repeatable.
  --units-url URL        Commons units.json. Default: ${DEFAULT_UNITS_URL}
  --units-file PATH      Read units.json from disk and do not fetch it.
  --catalog PATH_OR_URL  Optional discovery catalog. Compare resource.tags.
  --origin URL           Origin request header. Default: https://example.com
  --timeout-ms N         Per request timeout, 1 to 120000. Default: 20000
  --no-preflight         Do not OPTIONS the URL.
  --strict               Warnings fail the process.
  --report-to-commons    Emit a publish false Commons candidate for an unmatched error. No network write.
  --allow-http-loopback  Allow http://127.0.0.1, localhost, and ::1. Tests only.
  --json                 Print the JSON report on stdout.
  --help                 Show this help.

The process exits 0 when there is no error. It exits 1 when a check fails.
It exits 2 when the arguments are not usable.
No wallet, signature, payment, or telemetry is sent.
Probes send X-Pilot-QA: 1. Count them as agent traffic. Do not count them as customer revenue.
browser_readable_402 requires curl_visible_bazaar_header, an explicit PAYMENT-REQUIRED
expose name (* does not expose it on a credentialed request), Access-Control-Allow-Origin
of * or the probe origin, and an OPTIONS preflight that allows payment-signature and GET.
The safe budget is ${SAFE_BUDGET_BYTES} bytes. Above ${SAFE_BUDGET_BYTES} and at or under 8190 warns.
`;

function splitList(value) {
  return String(value ?? '')
    .split(/[\n,]/)
    .map((part) => part.trim())
    .filter((part) => part.length > 0);
}

export function parseArgs(argv) {
  const options = {
    urls: [],
    specs: [],
    unitsUrl: DEFAULT_UNITS_URL,
    unitsFile: '',
    catalog: '',
    origin: 'https://example.com',
    timeoutMs: 20_000,
    preflight: true,
    strict: false,
    reportToCommons: false,
    json: false,
    allowLoopback: false,
    help: false,
  };
  const args = [...argv];
  for (let index = 0; index < args.length; index += 1) {
    const arg = args[index];
    const take = () => {
      const value = args[index + 1];
      if (value == null || value.startsWith('--')) {
        const error = new Error(`Missing value for ${arg}`);
        error.code = 'usage';
        throw error;
      }
      index += 1;
      return value;
    };
    if (arg === '--help' || arg === '-h') options.help = true;
    else if (arg === '--url') options.urls.push(take());
    else if (arg === '--spec') options.specs.push(take());
    else if (arg === '--units-url') options.unitsUrl = take();
    else if (arg === '--units-file') options.unitsFile = take();
    else if (arg === '--catalog') options.catalog = take();
    else if (arg === '--origin') options.origin = take();
    else if (arg === '--timeout-ms') options.timeoutMs = Number(take());
    else if (arg === '--no-preflight') options.preflight = false;
    else if (arg === '--strict') options.strict = true;
    else if (arg === '--report-to-commons') options.reportToCommons = true;
    else if (arg === '--json') options.json = true;
    else if (arg === '--allow-http-loopback') options.allowLoopback = true;
    else {
      const error = new Error(`Unknown argument: ${arg}`);
      error.code = 'usage';
      throw error;
    }
  }
  if (!Number.isInteger(options.timeoutMs) || options.timeoutMs < 1 || options.timeoutMs > 120_000) {
    const error = new Error('--timeout-ms must be an integer from 1 to 120000.');
    error.code = 'usage';
    throw error;
  }
  try {
    const origin = new URL(options.origin);
    if ((origin.protocol !== 'https:' && origin.protocol !== 'http:') || origin.username || origin.password) {
      throw new Error('bad origin');
    }
  } catch {
    const error = new Error('--origin must be an http(s) origin without credentials.');
    error.code = 'usage';
    throw error;
  }
  return options;
}

export function optionsFromEnv(env) {
  return {
    urls: splitList(env.INPUT_URLS),
    specs: splitList(env.INPUT_SPECS),
    unitsUrl: env.INPUT_UNITS_URL || DEFAULT_UNITS_URL,
    unitsFile: env.INPUT_UNITS_FILE || '',
    catalog: env.INPUT_CATALOG || '',
    origin: env.INPUT_ORIGIN || 'https://example.com',
    timeoutMs: Number(env.INPUT_TIMEOUT_MS || 20_000),
    preflight: String(env.INPUT_PREFLIGHT ?? 'true').toLowerCase() !== 'false',
    strict: String(env.INPUT_STRICT ?? 'false').toLowerCase() === 'true',
    reportToCommons: ['1', 'true', 'yes'].includes(String(env.INPUT_REPORT_TO_COMMONS || '').trim().toLowerCase()),
    json: false,
    allowLoopback: false,
    help: false,
    fromAction: true,
  };
}

function count(findings, severity) {
  return findings.filter((finding) => finding.severity === severity).length;
}

async function loadUnits(options) {
  try {
    if (options.unitsFile) {
      const text = await readFile(resolve(options.unitsFile), 'utf8');
      const records = recordsFromUnits(JSON.parse(text));
      return { source: options.unitsFile, status: null, records: records.length, list: records, error: '' };
    }
    assertProbeUrl(options.unitsUrl, options.allowLoopback);
    const fetched = await fetchText(options.unitsUrl, options);
    if (fetched.status !== 200) {
      return {
        source: options.unitsUrl,
        status: fetched.status,
        records: 0,
        list: [],
        error: `units.json returned HTTP ${fetched.status}.`,
      };
    }
    const records = recordsFromUnits(JSON.parse(fetched.text));
    return { source: fetched.finalUrl, status: fetched.status, records: records.length, list: records, error: '' };
  } catch (error) {
    return {
      source: options.unitsFile || options.unitsUrl,
      status: null,
      records: 0,
      list: [],
      error: error.message,
    };
  }
}

async function loadCatalog(options) {
  if (!options.catalog) return null;
  if (/^https?:\/\//i.test(options.catalog)) {
    const fetched = await fetchText(options.catalog, options);
    if (fetched.status !== 200) {
      const error = new Error(`Catalog returned HTTP ${fetched.status}.`);
      error.code = 'catalog_fetch';
      throw error;
    }
    return JSON.parse(fetched.text);
  }
  return JSON.parse(await readFile(resolve(options.catalog), 'utf8'));
}

function applyUnits(findings, units) {
  return attachUnits(findings, units.list).findings;
}

function previewTags(tags) {
  if (!Array.isArray(tags)) return tags ?? null;
  return tags.slice(0, 20).map((tag) => (typeof tag === 'string' ? [...tag].slice(0, 64).join('') : tag));
}

async function checkUrl(target, options, units, catalog) {
  let probed;
  try {
    probed = await probeUrl(target, options);
  } catch (error) {
    const findings = applyUnits([{
      severity: 'error',
      code: 'probe_failed',
      message: `Probe failed for ${target}: ${error.message}`,
    }], units);
    return {
      target,
      kind: 'url',
      http: null,
      browserReadable: unavailableBrowserReadable('probe_failed'),
      findings,
    };
  }
  if (probed.overflow) {
    const findings = applyUnits([{
      severity: 'error',
      code: 'payment_required_unreadable',
      message: `The unpaid GET failed before a 402 could be read (${probed.message}). Node reports this when response headers exceed its limit. aiohttp's documented line limit is 8190 bytes (${ISSUE_3803_URL}). This checker did not execute aiohttp.`,
    }], units);
    return {
      target,
      kind: 'url',
      http: { overflow: true },
      browserReadable: unavailableBrowserReadable('payment_required_unreadable'),
      findings,
    };
  }
  const evaluated = evaluateChallenge(probed.get);
  const findings = [...evaluated.findings];
  const browser = evaluateBrowserReadable({
    status: probed.get.status,
    paymentRequired: probed.get.paymentRequired,
    exposeHeaders: probed.get.exposeHeaders,
    allowOrigin: probed.get.allowOrigin,
    probeOrigin: options.origin,
    preflight: options.preflight ? probed.preflight : null,
  });
  findings.push(...browser.findings);
  let tags = evaluated.tags;
  if (tags == null && probed.get.bodyTags != null) {
    tags = probed.get.bodyTags;
    findings.push({
      severity: 'warning',
      code: 'tags_from_body',
      message: 'resource.tags were read from the JSON body because the PAYMENT-REQUIRED header did not include them. The header is the protocol field.',
    });
    findings.push(...checkTags(tags));
  }
  if (probed.preflight) {
    if (probed.preflight.error) {
      findings.push({
        severity: 'warning',
        code: 'preflight_unreachable',
        message: `OPTIONS failed for ${target}: ${probed.preflight.error.message}`,
      });
    } else {
      findings.push(...evaluatePreflight(probed.preflight));
    }
  }
  if (catalog) {
    try {
      findings.push(...compareCatalog(probed.get.finalUrl || target, tags, catalog));
    } catch (error) {
      findings.push({
        severity: 'error',
        code: 'catalog_unreadable',
        message: `Catalog comparison failed: ${error.message}`,
      });
    }
  }
  applyUnits(findings, units);
  return {
    target,
    kind: 'url',
    http: {
      status: probed.get.status,
      finalUrl: probed.get.finalUrl,
      redirects: probed.get.chain,
      exposeHeaders: probed.get.exposeHeaders,
      allowOrigin: probed.get.allowOrigin,
      allowHeaders: probed.preflight && !probed.preflight.error ? probed.preflight.allowHeaders : null,
      preflightStatus: probed.preflight && !probed.preflight.error ? probed.preflight.status : null,
      valueBytes: evaluated.size ? evaluated.size.valueBytes : null,
      lineBytes: evaluated.size ? evaluated.size.lineBytes : null,
      headerBand: evaluated.size ? evaluated.size.band : null,
      tags: previewTags(tags),
    },
    browserReadable: {
      researchMethod: browser.researchMethod,
      curl_visible_bazaar_header: browser.curl_visible_bazaar_header,
      browser_exposable_bazaar_header: browser.browser_exposable_bazaar_header,
      allow_origin_covers_probe: browser.allow_origin_covers_probe,
      preflight_allows_payment_signature: browser.preflight_allows_payment_signature,
      preflight_allows_get: browser.preflight_allows_get,
      preflight_allow_origin_covers_probe: browser.preflight_allow_origin_covers_probe,
      browser_readable_402: browser.browser_readable_402,
      expose_wildcard: browser.expose_wildcard,
    },
    findings,
  };
}

async function checkSpec(source, options, units) {
  try {
    let text;
    let label = source;
    if (/^https?:\/\//i.test(source)) {
      const fetched = await fetchText(source, options);
      if (fetched.status !== 200) {
        const findings = applyUnits([{
          severity: 'error',
          code: 'spec_fetch_failed',
          message: `${source} returned HTTP ${fetched.status}.`,
        }], units);
        return { target: source, kind: 'spec', http: { status: fetched.status, finalUrl: fetched.finalUrl }, findings };
      }
      text = fetched.text;
      label = fetched.finalUrl;
    } else {
      text = await readFile(resolve(source), 'utf8');
    }
    const parsed = parseAndCheckOpenApi(text, label);
    const findings = applyUnits(parsed.findings, units);
    return { target: source, kind: 'spec', http: null, findings };
  } catch (error) {
    const findings = applyUnits([{
      severity: 'error',
      code: 'spec_fetch_failed',
      message: `Spec ${source} could not be read: ${error.message}`,
    }], units);
    return { target: source, kind: 'spec', http: null, findings };
  }
}

export function renderReport(report) {
  const lines = [
    `${CHECKER_NAME} ${CHECKER_VERSION}`,
    `units: ${report.units.source} records ${report.units.records}${report.units.status == null ? '' : ` HTTP ${report.units.status}`}`,
    `method: ${RESEARCH_METHOD}`,
    `rules: expose PAYMENT-REQUIRED and PAYMENT-RESPONSE (${CORS_UNIT_ID}); resource.tags cap 5; PAYMENT-REQUIRED over 8190 bytes (${HEADER_SIZE_UNIT_ID}); safe budget ${SAFE_BUDGET_BYTES} bytes`,
    `browser_readable_402: curl-visible bazaar info and schema, explicit PAYMENT-REQUIRED expose, Allow-Origin, OPTIONS payment-signature and GET`,
    `specs: ${SPEC_HTTP_URL}`,
    `       ${SPEC_BAZAAR_URL}`,
    `       ${FETCH_SPEC_URL}`,
    `       ${ISSUE_3803_URL}`,
  ];
  for (const result of report.results) {
    const errors = result.findings.filter((finding) => finding.severity === 'error');
    const mark = errors.length > 0 ? 'FAIL' : 'PASS';
    lines.push('', `${mark} ${result.kind} ${result.target}`);
    if (result.http && result.http.status != null) {
      lines.push(`  HTTP ${result.http.status} ${result.http.finalUrl || ''}`.trimEnd());
      if (result.http.exposeHeaders != null) lines.push(`  access-control-expose-headers: ${result.http.exposeHeaders}`);
      if (result.http.preflightStatus != null) {
        lines.push(`  OPTIONS ${result.http.preflightStatus} access-control-allow-headers: ${result.http.allowHeaders ?? '(absent)'}`);
      }
      if (result.http.valueBytes != null) {
        lines.push(`  PAYMENT-REQUIRED value ${result.http.valueBytes} bytes, reconstructed line ${result.http.lineBytes} bytes`);
      }
      if (result.http.tags) lines.push(`  resource.tags (${result.http.tags.length} shown up to 20): ${JSON.stringify(result.http.tags)}`);
    }
    if (result.browserReadable) {
      const browser = result.browserReadable;
      lines.push(`  browser_readable_402 ${browser.browser_readable_402} curl_visible_bazaar_header ${browser.curl_visible_bazaar_header} browser_exposable_bazaar_header ${browser.browser_exposable_bazaar_header}`);
    }
    if (result.findings.length === 0) lines.push('  no findings');
    for (const finding of result.findings) {
      lines.push(`  ${finding.severity} ${finding.code}: ${finding.message}`);
      if (finding.unit && finding.unit.id) {
        const suffix = finding.unit.missing ? ' (not in the loaded units file)' : '';
        lines.push(`  commons unit ${finding.unit.id}${suffix}`);
        if (finding.unit.fixSummary) lines.push(`  fix: ${finding.unit.fixSummary}`);
        for (const step of finding.unit.steps || []) lines.push(`  step: ${step}`);
        for (const source of finding.unit.sources || []) lines.push(`  source: ${source.url}`);
      } else if (finding.unitNote) {
        lines.push(`  ${finding.unitNote}`);
      }
    }
  }
  lines.push(
    '',
    `${report.errorCount} errors, ${report.warningCount} warnings`,
    'Optional handoff links. This checker does not change those sites:',
    ...HANDOFF_LINKS,
    `Contact: ${CONTACT}`,
  );
  if (report.commonsCandidates) {
    lines.push('', 'commons_candidates publish false', JSON.stringify(report.commonsCandidates, null, 2));
  }
  return `${lines.join('\n')}\n`;
}

function writeGithub(report, text) {
  return import('node:fs').then((fs) => {
    if (process.env.GITHUB_STEP_SUMMARY) {
      const summary = [
        '## x402 CORS and tags check',
        '',
        `- errors: ${report.errorCount}`,
        `- warnings: ${report.warningCount}`,
        `- units: ${report.units.records} records from ${report.units.source}`,
        `- CORS unit: ${CORS_UNIT_ID}`,
        `- header size unit: ${HEADER_SIZE_UNIT_ID}`,
        '',
        '```',
        text.trimEnd(),
        '```',
        '',
      ].join('\n');
      fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, summary);
    }
    if (process.env.GITHUB_OUTPUT) {
      const raw = JSON.stringify(report);
      const json = raw.length > 20_000 ? JSON.stringify({
        truncated: true,
        ok: report.ok,
        errorCount: report.errorCount,
        warningCount: report.warningCount,
      }) : raw;
      const marker = 'X402_JSON_END';
      fs.appendFileSync(process.env.GITHUB_OUTPUT, `error_count=${report.errorCount}\nwarning_count=${report.warningCount}\njson<<${marker}\n${json}\n${marker}\n`);
    }
  });
}

export async function execute(options) {
  if (options.urls.length === 0 && options.specs.length === 0) {
    const error = new Error('Provide at least one --url or --spec.');
    error.code = 'usage';
    throw error;
  }
  const units = await loadUnits(options);
  let catalog = null;
  const results = [];
  if (options.catalog) {
    try {
      catalog = await loadCatalog(options);
    } catch (error) {
      results.push({
        target: options.catalog,
        kind: 'catalog',
        http: null,
        findings: [{
          severity: 'error',
          code: 'catalog_unreadable',
          message: `Catalog was not loaded: ${error.message}`,
        }],
      });
    }
  }
  for (const url of options.urls) results.push(await checkUrl(url, options, units, catalog));
  for (const spec of options.specs) results.push(await checkSpec(spec, options, units));
  const missing = new Set();
  for (const result of results) {
    for (const id of attachUnits(result.findings, units.list).missingUnitIds) missing.add(id);
  }
  if (units.error) {
    results.unshift({
      target: units.source,
      kind: 'units',
      http: { status: units.status },
      findings: [{
        severity: 'error',
        code: 'units_unavailable',
        message: `Commons units were not loaded from ${units.source}: ${units.error}`,
      }],
    });
  } else if (missing.size > 0) {
    results.unshift({
      target: units.source,
      kind: 'units',
      http: { status: units.status },
      findings: [{
        severity: 'warning',
        code: 'unit_id_absent',
        message: `Pinned unit id not in the loaded file: ${[...missing].join(', ')}.`,
      }],
    });
  }
  const findings = results.flatMap((result) => result.findings);
  const errorCount = count(findings, 'error');
  const warningCount = count(findings, 'warning');
  const report = {
    checker: CHECKER_NAME,
    version: CHECKER_VERSION,
    researchMethod: RESEARCH_METHOD,
    ok: errorCount === 0 && (!options.strict || warningCount === 0),
    errorCount,
    warningCount,
    contact: CONTACT,
    units: {
      source: units.source,
      status: units.status,
      records: units.records,
      error: units.error,
    },
    handoff: HANDOFF_LINKS,
    results,
  };
  if (options.reportToCommons) {
    report.commonsCandidates = buildEnvelope(report, {
      checker: CHECKER_NAME,
      surface: 'x402',
      records: units.list,
      now: options.now,
      specUrls: [SPEC_HTTP_URL, SPEC_BAZAAR_URL, ISSUE_3803_URL],
    });
  }
  return report;
}

export async function main(argv, env = process.env) {
  try {
    const options = env.X402_CHECK_FROM_ENV === '1' ? optionsFromEnv(env) : parseArgs(argv);
    if (options.help) {
      process.stdout.write(HELP);
      return 0;
    }
    const report = await execute(options);
    const text = renderReport(report);
    if (options.fromAction) await writeGithub(report, text);
    process.stdout.write(options.json ? `${JSON.stringify(report, null, 2)}\n` : text);
    return report.ok ? 0 : 1;
  } catch (error) {
    if (error.code === 'usage') {
      process.stderr.write(`${error.message}\n${HELP}`);
      return 2;
    }
    process.stderr.write(`${CHECKER_NAME}: ${error.message}\n`);
    return 2;
  }
}
