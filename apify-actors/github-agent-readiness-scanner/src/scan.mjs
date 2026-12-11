const EVENT = 'repo-scanned';
const DEFAULT_API = 'https://api.github.com';
const INTEREST = [
  'SKILL.md',
  'llms.txt',
  'context7.json',
  'server.json',
  'package.json',
  'ai-plugin.json',
  '.well-known/ai-plugin.json',
];
const SECRET_FILES = ['.env', '.env.local', 'id_rsa', 'id_dsa', 'credentials.json', 'secrets.json', 'secrets.txt'];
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

export function cleanToken(value) {
  if (typeof value !== 'string') return null;
  const token = value.trim();
  if (!token || /\s/.test(token)) return null;
  return token;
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

function fileText(json) {
  if (!json || Array.isArray(json) || json.type !== 'file') return null;
  if (typeof json.size === 'number' && json.size > 200_000) return { skipped: true, text: '' };
  if (json.encoding === 'base64' && typeof json.content === 'string') {
    return { skipped: false, text: Buffer.from(json.content.replace(/\n/g, ''), 'base64').toString('utf8') };
  }
  if (typeof json.content === 'string' && json.encoding !== 'base64') return { skipped: false, text: json.content };
  return { skipped: false, text: '' };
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
    serverJson: signals.serverJson ? 20 : 0,
    skillMd: signals.skillMd ? 15 : 0,
    llmsTxt: signals.llmsTxt ? 10 : 0,
    context7Json: signals.context7Json && signals.context7JsonValid ? 10 : 0,
    noGptActionManifest: signals.aiPluginJson ? 0 : 15,
    license: signals.licensePresent ? 10 : 0,
    noSecretAlerts: signals.securityAlerts.length === 0 && signals.secretFilenames.length === 0 ? 10 : 0,
    dependencyHygiene: signals.packageJsonPresent && signals.wildcardDependencies.length === 0 ? 10 : 0,
  };
  const score = Object.values(breakdown).reduce((sum, points) => sum + points, 0);
  return { score, grade: grade(score), breakdown };
}

function fixesFor(signals) {
  const fixes = [];
  if (!signals.serverJson) fixes.push('Add server.json so agents can find the remote MCP server.');
  if (!signals.skillMd) fixes.push('Add SKILL.md at the repository root for agent installers.');
  if (!signals.llmsTxt) fixes.push('Add llms.txt with a short map of the docs an agent should read.');
  if (!signals.context7Json || !signals.context7JsonValid) fixes.push('Add a valid context7.json object.');
  if (signals.aiPluginJson) fixes.push('This repo still ships ai-plugin.json, the ChatGPT Custom GPT Action manifest. Move the integration to a remote MCP server and add server.json.');
  if (!signals.licensePresent) fixes.push('Add an SPDX license so agents can tell whether reuse is allowed.');
  for (const path of signals.secretFilenames) fixes.push(`Remove ${path} from the repository and rotate any credential that was in it.`);
  for (const alert of signals.securityAlerts) {
    if (!signals.secretFilenames.includes(alert.path)) fixes.push(`Remove the ${alert.kind} pattern from ${alert.path} and rotate that credential.`);
  }
  for (const name of signals.wildcardDependencies) fixes.push(`Pin ${name}. A wildcard or latest version is not a lock.`);
  if (!signals.packageJsonPresent) fixes.push('Add package.json, or ignore this note if the repo is not a Node package.');
  return fixes;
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
    surfaces: {
      skillMd: false,
      llmsTxt: false,
      context7Json: false,
      context7JsonValid: false,
      serverJson: false,
      aiPluginJson: false,
    },
    gptActionMigrationRisk: 'none',
    hygiene: { licensePresent: false, wildcardDependencies: [], secretFilenames: [] },
    securityAlerts: [],
    fixes: [],
    scoreBreakdown: {},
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
    if (response.error === 'rate_limited') {
      files.set(filePath, { rateLimited: true });
      return;
    }
    const text = fileText(response.json);
    files.set(filePath, text ? { ...text, status: response.status } : { status: response.status, skipped: false, text: '' });
  }));
  if ([...files.values()].some((file) => file.rateLimited)) {
    const item = emptyItem(owner, repo, 'rate_limited');
    item.rateLimited = true;
    item.stars = meta.json.stargazers_count ?? null;
    item.forks = meta.json.forks_count ?? null;
    return item;
  }
  const read = (filePath) => files.get(filePath);
  const present = (filePath) => {
    const file = read(filePath);
    return Boolean(file && file.status === 200 && file.text && file.text.trim());
  };
  let context7 = null;
  if (present('context7.json')) {
    try {
      context7 = JSON.parse(read('context7.json').text);
    } catch {
      context7 = null;
    }
  }
  let serverJson = false;
  if (present('server.json')) {
    try {
      const parsed = JSON.parse(read('server.json').text);
      serverJson = Boolean(parsed && typeof parsed === 'object' && !Array.isArray(parsed));
    } catch {
      serverJson = false;
    }
  }
  let packageJson = null;
  if (present('package.json')) {
    try {
      packageJson = JSON.parse(read('package.json').text);
    } catch {
      packageJson = null;
    }
  }
  const aiPluginJson = present('ai-plugin.json') || present('.well-known/ai-plugin.json');
  const secretFilenames = SECRET_FILES.filter((name) => names.has(name) || present(name));
  const securityAlerts = [];
  for (const [filePath, file] of files) {
    if (!file?.text) continue;
    securityAlerts.push(...secretAlerts(filePath, file.text));
  }
  const signals = {
    serverJson,
    skillMd: present('SKILL.md'),
    llmsTxt: present('llms.txt'),
    context7Json: present('context7.json'),
    context7JsonValid: Boolean(context7 && typeof context7 === 'object' && !Array.isArray(context7)),
    aiPluginJson,
    licensePresent: Boolean(license) || names.has('LICENSE') || names.has('LICENSE.md'),
    packageJsonPresent: Boolean(packageJson && typeof packageJson === 'object'),
    wildcardDependencies: packageJson ? wildcardDependencies(packageJson) : [],
    secretFilenames,
    securityAlerts,
  };
  const scored = scoreSignals(signals);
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
      context7Json: signals.context7Json,
      context7JsonValid: signals.context7JsonValid,
      serverJson: signals.serverJson,
      aiPluginJson: signals.aiPluginJson,
    },
    gptActionMigrationRisk: signals.aiPluginJson ? 'high' : 'none',
    hygiene: {
      licensePresent: signals.licensePresent,
      wildcardDependencies: signals.wildcardDependencies,
      secretFilenames: signals.secretFilenames,
    },
    securityAlerts: signals.securityAlerts,
    fixes: fixesFor(signals),
    scoreBreakdown: scored.breakdown,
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
  const { accepted, invalid, dropped } = normalizeRepos(input?.repos, 100);
  if (accepted.length === 0 && invalid.length === 0) throw new Error('Add at least one GitHub repository.');
  if (dropped > 0) runtime.log.warning(`Dropped ${dropped} repositories over the 100 repo cap.`);
  for (const raw of invalid) {
    const item = emptyItem(null, null, 'invalid_repo');
    item.repo = raw;
    await runtime.pushData(item);
  }
  if (accepted.length === 0) return;
  const started = await runtime.charge({ eventName: 'actor-start', idempotencyKey: 'actor-start' });
  if (started.chargedCount !== 1) {
    runtime.log.warning('Spending limit is below the actor start price. No repositories were scanned.');
    return;
  }
  runtime.log.info(`Scanning ${accepted.length} repositories.`);
  let budget = started;
  for (const target of accepted) {
    if (roomFor(budget) < 1) break;
    const item = await scanRepo(target, token, apiBase, fetchImpl);
    const charge = await runtime.charge({
      eventName: EVENT,
      idempotencyKey: `repo:${target.owner}/${target.repo}`,
    });
    item.charged = charge.chargedCount === 1;
    await runtime.pushData(item);
    budget = charge;
    if (item.rateLimited || charge.chargedCount !== 1 || roomFor(charge) < 1) return;
  }
}
