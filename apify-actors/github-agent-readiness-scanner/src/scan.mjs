import { MCP_WIRE_CHECK_URL, REPAIR_CATALOG_URL, repairFields, repairFor, WIRE_CHECK_URL } from './repair.mjs';

const EVENT = 'repo-scanned';
const DEFAULT_API = 'https://api.github.com';
export const LLMS_BYTE_BUDGET = 100_000;
const LLMS_OVERSIZE_PENALTY = 15;
const INTEREST = [
  'SKILL.md',
  'llms.txt',
  'llms-full.txt',
  'context7.json',
  'server.json',
  'glama.json',
  'smithery.yaml',
  'AGENTS.md',
  'CLAUDE.md',
  'package.json',
  'ai-plugin.json',
  '.well-known/ai-plugin.json',
  '.well-known/mcp.json',
  '.well-known/agent-card.json',
  '.well-known/agent.json',
  '.well-known/ai-catalog.json',
  '.well-known/agent-registration.json',
];
const SECRET_FILES = ['.env', '.env.local', 'id_rsa', 'id_dsa', 'credentials.json', 'secrets.json', 'secrets.txt'];
const FRONT_DOOR_URL = 'https://samedaydesk.com/care/buy?offer=agent_front_door';
const WORKFLOW_URL = 'https://samedaydesk.com/checkout?offer=agent_workflow';
const MCP_SERVER_URL = 'https://samedaydesk.com/checkout?offer=agent_mcp_server';
const SECRET_PATTERNS = [
  { kind: 'aws_access_key_id', re: /AKIA[0-9A-Z]{16}/ },
  { kind: 'private_key_block', re: /-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----/ },
  { kind: 'stripe_live_secret', re: /sk_live_[0-9a-zA-Z]{16,}/ },
  { kind: 'github_token', re: /ghp_[A-Za-z0-9]{20,}/ },
  { kind: 'github_fine_grained_token', re: /github_pat_[A-Za-z0-9_]{20,}/ },
  { kind: 'slack_token', re: /xox[baprs]-[A-Za-z0-9-]{10,}/ },
];

export function grade(score) {
  if (score >= 90) return 'A';
  if (score >= 75) return 'B';
  if (score >= 60) return 'C';
  if (score >= 40) return 'D';
  return 'F';
}

export function parseRepo(raw) {
  const text = String(raw ?? '').trim().replace(/\.git$/, '').replace(/\/+$/, '');
  const remote = text.match(/^https?:\/\/github\.com\/([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)$/);
  const short = text.match(/^([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)$/);
  const match = remote || short;
  if (!match) return null;
  const owner = match[1];
  const repo = match[2];
  if (owner === '.' || owner === '..' || repo === '.' || repo === '..') return null;
  if (owner.includes('..') || repo.includes('..')) return null;
  return { owner, repo };
}

export function normalizeRepos(value, max = 100) {
  const raw = Array.isArray(value) ? value : [];
  const seen = new Set();
  const accepted = [];
  const invalid = [];
  let dropped = 0;
  for (const item of raw) {
    const parsed = parseRepo(item);
    if (!parsed) {
      const text = String(item ?? '').trim();
      if (text) invalid.push(text);
      continue;
    }
    const key = `${parsed.owner}/${parsed.repo}`.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    if (accepted.length >= max) {
      dropped += 1;
      continue;
    }
    accepted.push(parsed);
  }
  return { accepted, invalid, dropped };
}

export const TRIAL_REPO = 'epistemedeus/mcp-wire-check';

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

export function resolveRepoList(input, max = 100) {
  const singularPresent = owns(input, 'repo');
  const pluralPresent = owns(input, 'repos');
  const singular = singularPresent ? trimmedItems(input.repo) : [];
  const plural = pluralPresent ? trimmedItems(input.repos) : [];
  let raw;
  if (!singularPresent && !pluralPresent) raw = [TRIAL_REPO];
  else if (singular.length > 0 && onlyValue(plural, TRIAL_REPO) && !onlyValue(singular, TRIAL_REPO)) raw = singular;
  else if (plural.length > 0 && onlyValue(singular, TRIAL_REPO) && !onlyValue(plural, TRIAL_REPO)) raw = plural;
  else if (singular.length === 0 && plural.length === 0) raw = [];
  else raw = [...plural, ...singular];
  return normalizeRepos(raw, max);
}

export function cleanToken(value) {
  if (typeof value !== 'string') return null;
  const token = value.trim();
  if (!token || /\s/.test(token)) return null;
  return token;
}

export function llmsByteLength(file) {
  if (!file || file.status !== 200) return null;
  if (Number.isSafeInteger(file.size) && file.size >= 0) return file.size;
  if (typeof file.text === 'string') return Buffer.byteLength(file.text);
  return null;
}

export function llmsTxtOversized(file) {
  const byteLength = llmsByteLength(file);
  return byteLength != null && byteLength > LLMS_BYTE_BUDGET;
}

function formatGrouped(value) {
  return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

function gitPath(owner, repo, filePath, ref) {
  const head = `/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`;
  if (!filePath) {
    const url = `${head}/contents`;
    return ref ? `${url}?ref=${encodeURIComponent(ref)}` : url;
  }
  const encoded = filePath.split('/').map((part) => encodeURIComponent(part)).join('/');
  const url = `${head}/contents/${encoded}`;
  return ref ? `${url}?ref=${encodeURIComponent(ref)}` : url;
}

async function fetchGit(apiBase, pathAndQuery, token, fetchImpl, hops = 0) {
  const base = new URL(apiBase.endsWith('/') ? apiBase : `${apiBase}/`);
  const url = new URL(pathAndQuery.replace(/^\//, ''), base);
  if (url.origin !== base.origin) return { status: 0, error: 'refused_off_base', json: null, text: '' };
  const headers = {
    accept: 'application/vnd.github+json',
    'user-agent': 'neomorphic-github-agent-readiness-scanner',
    'x-github-api-version': '2022-11-28',
  };
  if (token) headers.authorization = `Bearer ${token}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 12_000);
  try {
    const response = await fetchImpl(url, { headers, redirect: 'manual', signal: controller.signal });
    if ([301, 302, 303, 307, 308].includes(response.status)) {
      await response.body?.cancel?.();
      if (hops >= 3) return { status: response.status, error: 'too_many_redirects', json: null, text: '' };
      const location = response.headers.get('location');
      if (!location) return { status: response.status, error: 'redirect', json: null, text: '' };
      const next = new URL(location, url);
      if (next.origin !== base.origin) return { status: response.status, error: 'refused_off_base', json: null, text: '' };
      return fetchGit(next.origin, `${next.pathname}${next.search}`, token, fetchImpl, hops + 1);
    }
    const text = await response.text();
    let json = null;
    try {
      json = JSON.parse(text);
    } catch {
      json = null;
    }
    const limited = response.status === 403 || response.status === 429
      ? (response.headers.get('x-ratelimit-remaining') === '0' || /rate limit/i.test(text))
      : false;
    return { status: response.status, error: limited ? 'rate_limited' : null, json, text: '', headers: response.headers };
  } catch (error) {
    return { status: null, error: error?.name === 'AbortError' ? 'timeout' : 'network', json: null, text: '' };
  } finally {
    clearTimeout(timer);
  }
}

function fileMeta(response) {
  if (response?.rateLimited || response?.error === 'rate_limited') {
    return { rateLimited: true, status: response.status, size: null, skipped: false, text: '' };
  }
  const json = response?.json;
  const status = response?.status ?? null;
  if (!json || Array.isArray(json) || json.type !== 'file') {
    return { status, size: null, skipped: false, text: '' };
  }
  const size = Number.isSafeInteger(json.size) && json.size >= 0 ? json.size : null;
  if (size != null && size > 200_000) return { status, size, skipped: true, text: '' };
  if (json.encoding === 'base64' && typeof json.content === 'string') {
    return {
      status,
      size,
      skipped: false,
      text: Buffer.from(json.content.replace(/\n/g, ''), 'base64').toString('utf8'),
    };
  }
  if (typeof json.content === 'string') return { status, size, skipped: false, text: json.content };
  return { status, size, skipped: false, text: '' };
}

function secretAlerts(path, text) {
  const alerts = [];
  for (const pattern of SECRET_PATTERNS) {
    if (pattern.re.test(text)) alerts.push({ path, kind: pattern.kind });
  }
  return alerts;
}

function wildcardDependencies(pkg) {
  const names = [];
  for (const group of ['dependencies', 'devDependencies', 'optionalDependencies']) {
    const deps = pkg?.[group];
    if (!deps || typeof deps !== 'object') continue;
    for (const [name, version] of Object.entries(deps)) {
      if (version === '*' || version === 'latest' || version === '') names.push(name);
    }
  }
  return names;
}

function scoreSignals(signals) {
  const breakdown = {
    mcpManifest: signals.mcpManifest ? 20 : 0,
    skillMd: signals.skillMd ? 15 : 0,
    llmsTxt: signals.llmsTxt ? 10 : 0,
    context7Json: signals.context7Json && signals.context7JsonValid ? 10 : 0,
    noGptActionManifest: signals.aiPluginJson ? 0 : 15,
    license: signals.licensePresent ? 10 : 0,
    noSecretAlerts: signals.securityAlerts.length === 0 && signals.secretFilenames.length === 0 ? 10 : 0,
    dependencyHygiene: signals.packageJsonPresent && signals.wildcardDependencies.length === 0 ? 10 : 0,
  };
  let score = Object.values(breakdown).reduce((sum, points) => sum + points, 0);
  if (signals.llmsTxtOversized) {
    breakdown.llmsTxtOversized = -LLMS_OVERSIZE_PENALTY;
    score = Math.max(0, score - LLMS_OVERSIZE_PENALTY);
  } else {
    breakdown.llmsTxtOversized = 0;
  }
  return { score, grade: grade(score), breakdown };
}

function jsonObject(file) {
  if (!file || file.status !== 200 || !file.text || !file.text.trim()) return false;
  try {
    const parsed = JSON.parse(file.text);
    return Boolean(parsed && typeof parsed === 'object' && !Array.isArray(parsed));
  } catch {
    return false;
  }
}

function textPresent(file) {
  return Boolean(file && file.status === 200 && typeof file.text === 'string' && file.text.trim());
}

function llmsPresent(file) {
  return textPresent(file) || llmsTxtOversized(file);
}

function oversizedCheck(file) {
  const byteLength = llmsByteLength(file);
  const oversized = llmsTxtOversized(file);
  if (!oversized) {
    const detail = byteLength != null
      ? `HTTP 200, ${formatGrouped(byteLength)} bytes within the 100,000 byte budget.`
      : 'No oversized llms.txt. The 100,000 byte budget applies when the file exists.';
    return {
      id: 'llms_txt_oversized',
      pass: true,
      byteLength,
      detail,
    };
  }
  const detail = [
    `context-bloat: ${formatGrouped(byteLength)} bytes > 100,000 byte budget.`,
    'Keep llms.txt as a compact index under 100 KB and put verbose docs at llms-full.txt.',
    'Keep an index in the first 80,000 characters.',
    `Discovery repair: One line for your customers' AI (${FRONT_DOOR_URL}).`,
  ].join(' ');
  return {
    id: 'llms_txt_oversized',
    pass: false,
    byteLength,
    detail,
  };
}

function fixesFor(signals, oversized) {
  const fixes = [];
  if (!signals.mcpManifest) {
    fixes.push(`Add server.json, glama.json, or smithery.yaml so agents can find the MCP server. Published repair: ${FRONT_DOOR_URL}`);
  } else if (!signals.serverJson) {
    fixes.push('Add server.json. Another MCP manifest is already in the repository.');
  }
  if (!signals.skillMd) fixes.push('Add SKILL.md at the repository root for agent installers.');
  if (!signals.agentsMd && !signals.claudeMd) {
    fixes.push(`Add AGENTS.md or CLAUDE.md at the repository root. Re-check the host at ${WIRE_CHECK_URL} and the action at ${MCP_WIRE_CHECK_URL}.`);
  }
  if (signals.llmsTxtOversized) {
    fixes.push(`Shrink llms.txt below 100,000 bytes (${formatGrouped(oversized.byteLength)} bytes now). Put the long form in llms-full.txt. Published repair: ${FRONT_DOOR_URL}`);
  } else if (!signals.llmsTxt) {
    fixes.push('Add llms.txt with a short map of the docs an agent should read.');
  }
  if (!signals.context7Json || !signals.context7JsonValid) fixes.push('Add a valid context7.json object.');
  if (!signals.aiCatalogJson) {
    fixes.push(`Add .well-known/ai-catalog.json. Published repair: ${FRONT_DOOR_URL}`);
  }
  if (!signals.agentCardJson && !signals.agentJson) {
    fixes.push(`Add .well-known/agent-card.json or .well-known/agent.json. Published repair: ${WORKFLOW_URL}`);
  }
  if (signals.aiPluginJson) {
    fixes.push(`This repo still ships ai-plugin.json, the ChatGPT Custom GPT Action manifest. Move the integration to a remote MCP server and add server.json. Published repair: ${MCP_SERVER_URL}`);
  }
  if (!signals.licensePresent) fixes.push('Add an SPDX license so agents can tell whether reuse is allowed.');
  for (const path of signals.secretFilenames) fixes.push(`Remove ${path} from the repository and rotate any credential that was in it.`);
  for (const alert of signals.securityAlerts) {
    if (!signals.secretFilenames.includes(alert.path)) fixes.push(`Remove the ${alert.kind} pattern from ${alert.path} and rotate that credential.`);
  }
  for (const name of signals.wildcardDependencies) fixes.push(`Pin ${name}. A wildcard or latest version is not a lock.`);
  if (!signals.packageJsonPresent) fixes.push('Add package.json, or ignore this note if the repo is not a Node package.');
  return fixes;
}

function discoveryLinks() {
  return {
    wireCheckUrl: WIRE_CHECK_URL,
    mcpWireCheckUrl: MCP_WIRE_CHECK_URL,
    repairCatalogUrl: REPAIR_CATALOG_URL,
  };
}

function blankSurfaces() {
  return {
    skillMd: false,
    llmsTxt: false,
    llmsTxtOversized: false,
    context7Json: false,
    context7JsonValid: false,
    serverJson: false,
    glamaJson: false,
    smitheryYaml: false,
    mcpManifest: false,
    agentsMd: false,
    claudeMd: false,
    aiPluginJson: false,
    wellKnown: {
      aiPluginJson: false,
      mcpJson: false,
      agentCardJson: false,
      agentJson: false,
      aiCatalogJson: false,
      agentRegistrationJson: false,
    },
  };
}

function emptyItem(owner, repo, error) {
  return {
    repo: owner && repo ? `${owner}/${repo}` : null,
    url: owner && repo ? `https://github.com/${owner}/${repo}` : null,
    score: 0,
    grade: 'F',
    stars: null,
    forks: null,
    pushedAt: null,
    license: null,
    defaultBranch: null,
    private: null,
    surfaces: blankSurfaces(),
    checks: {
      llmsTxtOversized: {
        id: 'llms_txt_oversized',
        pass: true,
        byteLength: null,
        detail: 'No oversized llms.txt. The file was not read.',
      },
    },
    gptActionMigrationRisk: 'none',
    hygiene: { licensePresent: false, wildcardDependencies: [], secretFilenames: [] },
    securityAlerts: [],
    fixes: [],
    scoreBreakdown: {},
    ...discoveryLinks(),
    ...repairFields(null),
    error,
    charged: false,
    fetchedAt: new Date().toISOString(),
  };
}

async function scanRepo(target, token, apiBase, fetchImpl) {
  const { owner, repo } = target;
  const meta = await fetchGit(apiBase, `/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`, token, fetchImpl);
  if (meta.error === 'rate_limited') {
    const item = emptyItem(owner, repo, 'rate_limited');
    item.rateLimited = true;
    return item;
  }
  if (meta.status === 404) return emptyItem(owner, repo, 'repo_not_found');
  if (meta.status !== 200 || !meta.json || typeof meta.json !== 'object') {
    return emptyItem(owner, repo, meta.error || `github_${meta.status || 'error'}`);
  }
  const branch = typeof meta.json.default_branch === 'string' ? meta.json.default_branch : 'HEAD';
  const license = meta.json.license && typeof meta.json.license.spdx_id === 'string' && meta.json.license.spdx_id !== 'NOASSERTION'
    ? meta.json.license.spdx_id
    : null;
  const listing = await fetchGit(apiBase, gitPath(owner, repo, '', branch), token, fetchImpl);
  const names = new Set();
  if (Array.isArray(listing.json)) {
    for (const entry of listing.json) {
      if (entry && typeof entry.name === 'string') names.add(entry.name);
    }
  }
  const paths = [...new Set([...INTEREST, ...SECRET_FILES.filter((name) => names.has(name) || SECRET_FILES.includes(name))])];
  const files = new Map();
  await Promise.all(paths.map(async (filePath) => {
    const response = await fetchGit(apiBase, gitPath(owner, repo, filePath, branch), token, fetchImpl);
    files.set(filePath, fileMeta(response));
  }));
  if ([...files.values()].some((file) => file.rateLimited)) {
    const item = emptyItem(owner, repo, 'rate_limited');
    item.rateLimited = true;
    item.stars = meta.json.stargazers_count ?? null;
    item.forks = meta.json.forks_count ?? null;
    return item;
  }
  const read = (filePath) => files.get(filePath);
  const llmsFile = read('llms.txt');
  const oversized = oversizedCheck(llmsFile);
  let context7 = null;
  const context7File = read('context7.json');
  if (textPresent(context7File)) {
    try {
      context7 = JSON.parse(context7File.text);
    } catch {
      context7 = null;
    }
  }
  const serverJson = jsonObject(read('server.json'));
  const glamaJson = jsonObject(read('glama.json'));
  const smitheryYaml = textPresent(read('smithery.yaml'));
  let packageJson = null;
  const packageFile = read('package.json');
  if (textPresent(packageFile)) {
    try {
      packageJson = JSON.parse(packageFile.text);
    } catch {
      packageJson = null;
    }
  }
  const aiPluginJson = textPresent(read('ai-plugin.json')) || textPresent(read('.well-known/ai-plugin.json'));
  const secretFilenames = SECRET_FILES.filter((name) => names.has(name) || textPresent(read(name)));
  const securityAlerts = [];
  for (const [filePath, file] of files) {
    if (!file?.text) continue;
    securityAlerts.push(...secretAlerts(filePath, file.text));
  }
  const wellKnown = {
    aiPluginJson: textPresent(read('.well-known/ai-plugin.json')),
    mcpJson: jsonObject(read('.well-known/mcp.json')),
    agentCardJson: jsonObject(read('.well-known/agent-card.json')),
    agentJson: jsonObject(read('.well-known/agent.json')),
    aiCatalogJson: jsonObject(read('.well-known/ai-catalog.json')),
    agentRegistrationJson: jsonObject(read('.well-known/agent-registration.json')),
  };
  const signals = {
    serverJson,
    glamaJson,
    smitheryYaml,
    mcpManifest: serverJson || glamaJson || smitheryYaml,
    skillMd: textPresent(read('SKILL.md')),
    agentsMd: textPresent(read('AGENTS.md')),
    claudeMd: textPresent(read('CLAUDE.md')),
    llmsTxt: llmsPresent(llmsFile),
    llmsTxtOversized: oversized.pass === false,
    context7Json: textPresent(context7File),
    context7JsonValid: Boolean(context7 && typeof context7 === 'object' && !Array.isArray(context7)),
    aiPluginJson,
    aiCatalogJson: wellKnown.aiCatalogJson,
    agentCardJson: wellKnown.agentCardJson,
    agentJson: wellKnown.agentJson,
    licensePresent: Boolean(license) || names.has('LICENSE') || names.has('LICENSE.md'),
    packageJsonPresent: Boolean(packageJson && typeof packageJson === 'object'),
    wildcardDependencies: packageJson ? wildcardDependencies(packageJson) : [],
    secretFilenames,
    securityAlerts,
  };
  const scored = scoreSignals(signals);
  const repair = repairFor(signals);
  return {
    repo: `${owner}/${repo}`,
    url: `https://github.com/${owner}/${repo}`,
    score: scored.score,
    grade: scored.grade,
    stars: Number.isFinite(meta.json.stargazers_count) ? meta.json.stargazers_count : null,
    forks: Number.isFinite(meta.json.forks_count) ? meta.json.forks_count : null,
    pushedAt: typeof meta.json.pushed_at === 'string' ? meta.json.pushed_at : null,
    license,
    defaultBranch: branch,
    private: meta.json.private === true,
    surfaces: {
      skillMd: signals.skillMd,
      llmsTxt: signals.llmsTxt,
      llmsTxtOversized: signals.llmsTxtOversized,
      context7Json: signals.context7Json,
      context7JsonValid: signals.context7JsonValid,
      serverJson: signals.serverJson,
      glamaJson: signals.glamaJson,
      smitheryYaml: signals.smitheryYaml,
      mcpManifest: signals.mcpManifest,
      agentsMd: signals.agentsMd,
      claudeMd: signals.claudeMd,
      aiPluginJson: signals.aiPluginJson,
      wellKnown,
    },
    checks: { llmsTxtOversized: oversized },
    gptActionMigrationRisk: signals.aiPluginJson ? 'high' : 'none',
    hygiene: {
      licensePresent: signals.licensePresent,
      wildcardDependencies: signals.wildcardDependencies,
      secretFilenames: signals.secretFilenames,
    },
    securityAlerts: signals.securityAlerts,
    fixes: fixesFor(signals, oversized),
    scoreBreakdown: scored.breakdown,
    ...discoveryLinks(),
    ...repairFields(repair),
    error: null,
    charged: false,
    fetchedAt: new Date().toISOString(),
  };
}

function roomFor(result) {
  const room = result?.chargeableWithinLimit?.[EVENT];
  return typeof room === 'number' ? room : Number.POSITIVE_INFINITY;
}

export async function run(input, runtime, options = {}) {
  const apiBase = options.apiBase || DEFAULT_API;
  const fetchImpl = options.fetchImpl || globalThis.fetch;
  const token = cleanToken(input?.githubToken);
  if (typeof input?.githubToken === 'string' && input.githubToken.trim() && !token) {
    runtime.log.warning('GitHub token was ignored because it was empty or contained whitespace.');
  }
  const { accepted, invalid, dropped } = resolveRepoList(input, 100);
  if (accepted.length === 0 && invalid.length === 0) throw new Error('Add at least one GitHub repository.');
  if (dropped > 0) runtime.log.warning(`Dropped ${dropped} repositories over the 100 repo cap.`);
  for (const raw of invalid) {
    const item = emptyItem(null, null, 'invalid_repo');
    item.repo = raw;
    await runtime.pushData(item);
  }
  const noun = accepted.length === 1 ? 'repository' : 'repositories';
  runtime.log.info(`Scanning ${accepted.length} ${noun}.`);
  let budget = null;
  let scanned = 0;
  for (const target of accepted) {
    if (budget == null && typeof runtime.canAfford === 'function' && !runtime.canAfford([EVENT])) {
      runtime.log.warning('Spending limit is below one scanned repository. No repositories were billed.');
      break;
    }
    if (budget != null && roomFor(budget) < 1) break;
    const item = await scanRepo(target, token, apiBase, fetchImpl);
    const charge = await runtime.charge({
      eventName: EVENT,
      idempotencyKey: `repo:${target.owner}/${target.repo}`,
    });
    if (charge.chargedCount !== 1) {
      runtime.log.warning('Spending limit reached. This repository was not billed.');
      break;
    }
    item.charged = true;
    scanned += 1;
    await runtime.pushData(item);
    budget = charge;
    if (item.rateLimited || roomFor(charge) < 1) break;
  }
  if (scanned === 0) throw new Error('No repositories were scanned. Empty run is free.');
}
