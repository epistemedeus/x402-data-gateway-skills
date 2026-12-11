// Suite C. Cross-host SEP-2127 parity, copy hygiene, and 402 byte budgets.
// Canonical ai-catalog specVersion is 0.9. 1.0 is not an alias.

import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { createRng, deriveSeed, hasDash, redact, tierLeak, competitorNeedles, codenameNeedles } from "./prng.mjs";

export const CANONICAL_SPEC_VERSION = "0.9";

const UI_FORBIDDEN = [
  /^client\/src\//,
  /^client\/public\/index\.html$/,
  /^src\/styles\//,
  /(^|\/)ein-llc(\/|$)/,
];
const UI_ADJACENT = /\.(astro|css|scss|tsx|jsx)$|\/src\/components\/|\/src\/pages\/|\/dist\/.+\.html$|^client\//;
const COPY_EXT = new Set([".html", ".txt", ".md", ".astro", ".tsx", ".jsx", ".json"]);
const SKIP_DIR = /(^|\/)(node_modules|test|tests|\.git|receipts)(\/|$)/i;

function git(args, cwd) {
  return execFileSync("git", args, {
    cwd,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
}

function tryGit(args, cwd) {
  try {
    return { ok: true, out: git(args, cwd) };
  } catch (error) {
    return { ok: false, error: String(error.stderr || error.message || "git failed").slice(0, 300) };
  }
}

export function auditCatalog(catalog) {
  const problems = [];
  if (!catalog || typeof catalog !== "object" || Array.isArray(catalog)) {
    return ["catalog-not-object"];
  }
  if (catalog.specVersion !== CANONICAL_SPEC_VERSION) {
    problems.push(catalog.specVersion === "1.0" ? "specVersion-1.0-not-alias" : "specVersion-not-0.9");
  }
  if (catalog.host != null) {
    const host = catalog.host;
    if (!host || typeof host !== "object" || Array.isArray(host) || typeof host.displayName !== "string" || host.displayName.length === 0) {
      problems.push("host-displayName");
    }
  }
  if (!Array.isArray(catalog.entries)) {
    problems.push("entries-missing");
    return problems;
  }
  catalog.entries.forEach((entry, index) => {
    if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
      problems.push(`entry-${index}-shape`);
      return;
    }
    if (typeof entry.identifier !== "string" || entry.identifier.length === 0) problems.push(`entry-${index}-identifier`);
    if (typeof entry.type !== "string" || entry.type.length === 0) problems.push(`entry-${index}-type`);
    const hasUrl = typeof entry.url === "string" && entry.url.length > 0;
    const hasData = Object.prototype.hasOwnProperty.call(entry, "data") && entry.data != null;
    if (hasUrl === hasData) problems.push(`entry-${index}-url-xor-data`);
  });
  return problems;
}

export function auditCard(card) {
  const problems = [];
  if (!card || typeof card !== "object" || Array.isArray(card)) return ["card-not-object"];
  if (Object.prototype.hasOwnProperty.call(card, "specVersion")) problems.push("card-specVersion");
  return problems;
}

function openGroup(groups, spec) {
  if (!groups.has(spec.id)) {
    groups.set(spec.id, {
      id: spec.id,
      suite: "C",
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
  if (spec.minimal && row.cases === 1) row.minimal = spec.minimal;
}

function addedFromDiff(diff) {
  const rows = [];
  let file = "";
  for (const line of diff.split("\n")) {
    if (line.startsWith("+++ b/")) file = line.slice(6);
    else if (line.startsWith("+") && !line.startsWith("+++")) rows.push({ file, text: line.slice(1) });
  }
  return rows;
}

function changedNames(worktree, base) {
  const triple = tryGit(["diff", "--name-only", `${base}...HEAD`], worktree);
  if (triple.ok) return { files: triple.out.split("\n").filter(Boolean), mergeBase: true };
  const plain = tryGit(["diff", "--name-only", base, "HEAD"], worktree);
  return { files: plain.ok ? plain.out.split("\n").filter(Boolean) : [], mergeBase: false };
}

function addedLines(worktree, base) {
  const triple = tryGit(["diff", "--no-color", "-U0", `${base}...HEAD`], worktree);
  if (triple.ok) return addedFromDiff(triple.out);
  const plain = tryGit(["diff", "--no-color", "-U0", base, "HEAD"], worktree);
  return plain.ok ? addedFromDiff(plain.out) : [];
}

function extOf(path) {
  const dot = path.lastIndexOf(".");
  return dot >= 0 ? path.slice(dot).toLowerCase() : "";
}

function isTestPath(file) {
  return /(^|\/)(test|tests|__tests__)(\/|$)/i.test(file) || /\.(test|spec)\./i.test(file);
}

function isPublicSurface(file) {
  if (isTestPath(file)) return false;
  if (/(^|\/)receipts(\/|$)/i.test(file)) return false;
  const base = file.slice(file.lastIndexOf("/") + 1);
  if (base === ".htaccess") return true;
  return COPY_EXT.has(extOf(file));
}

export function publicCopyProblems(file, text) {
  if (!isPublicSurface(file)) return [];
  const problems = [];
  const source = String(text);
  if (hasDash(source)) problems.push("dash");
  if (tierLeak(source)) problems.push("tier");
  if (codenameNeedles().some((needle) => source.includes(needle))) problems.push("codename");
  if (competitorNeedles().some((needle) => source.toLowerCase().includes(needle))) problems.push("competitor");
  return problems;
}

function commitExists(worktree, rev) {
  try {
    execFileSync("git", ["cat-file", "-e", `${rev}^{commit}`], { cwd: worktree, stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
}

function diffBase(worktree, branch, repo) {
  const candidates = [];
  if (branch && branch.mergeBase) candidates.push(branch.mergeBase);
  if (repo && repo.base) candidates.push(repo.base);
  candidates.push("HEAD^");
  for (const candidate of candidates) {
    if (commitExists(worktree, candidate)) return candidate;
  }
  return repo.base;
}

function walkFiles(root, acc = []) {
  if (!existsSync(root)) return acc;
  const stat = statSync(root);
  if (stat.isFile()) {
    if (COPY_EXT.has(extOf(root))) acc.push(root);
    return acc;
  }
  for (const name of readdirSync(root)) {
    if (name === "node_modules" || name.startsWith(".")) continue;
    walkFiles(join(root, name), acc);
  }
  return acc;
}

function mediaType(value) {
  return String(value || "").split(";")[0].trim().toLowerCase();
}

function hasCharset(value) {
  return /charset=/i.test(String(value || ""));
}

async function request(port, method, path, headers) {
  const response = await fetch(`http://127.0.0.1:${port}${path}`, { method, headers });
  const text = method === "HEAD" ? "" : await response.text();
  return {
    status: response.status,
    contentType: response.headers.get("content-type") || "",
    etag: response.headers.get("etag") || "",
    cache: response.headers.get("cache-control") || "",
    allowMethods: response.headers.get("access-control-allow-methods") || "",
    allowHeaders: response.headers.get("access-control-allow-headers") || "",
    expose: response.headers.get("access-control-expose-headers") || "",
    body: text,
  };
}

function ensureYaml(packageDir) {
  const probe = join(packageDir, "node_modules", "yaml", "package.json");
  if (existsSync(probe)) return;
  execFileSync("npm", ["install", "--ignore-scripts", "--no-audit", "--no-fund", "--prefix", packageDir, "yaml@2.8.3"], {
    stdio: ["ignore", "pipe", "pipe"],
  });
}

function findNamed(root, name, depth = 0) {
  if (!existsSync(root) || depth > 5) return null;
  const stat = statSync(root);
  if (stat.isFile()) return root.endsWith(name) ? root : null;
  for (const entry of readdirSync(root)) {
    if (entry === "node_modules" || entry === ".git" || entry === "wt") continue;
    const hit = findNamed(join(root, entry), name, depth + 1);
    if (hit) return hit;
  }
  return null;
}

async function profilePackage(src, id, sha) {
  ensureYaml(join(src, ".."));
  const cardMod = await import(pathToFileURL(join(src, "card.mjs")).href);
  let serverMod = null;
  try {
    serverMod = await import(pathToFileURL(join(src, "server.mjs")).href);
  } catch (error) {
    serverMod = { bootError: redact(error.message || "server import failed") };
  }
  const manifest = {
    name: "example.com/action",
    version: "1.0.0",
    title: "Example action",
    publicUrl: "https://example.com/mcp",
    serverCardUrl: "https://example.com/mcp/server-card",
    identifier: "urn:air:example.com:mcp:action",
  };
  const catalog = cardMod.buildCatalog(manifest);
  const card = cardMod.buildServerCard(manifest);
  if (!serverMod.createMcpServer) {
    return { id, sha, source: "module", catalog, card, http: null, bootError: serverMod.bootError || "createMcpServer missing" };
  }
  let server;
  try {
    server = serverMod.createMcpServer(manifest, { legacyCard: true });
    await new Promise((resolve, reject) => server.listen(0, "127.0.0.1", (error) => (error ? reject(error) : resolve())));
  } catch (error) {
    if (server) await new Promise((resolve) => server.close(resolve));
    return { id, sha, source: "module", catalog, card, http: null, bootError: redact(error.message || "listen failed") };
  }
  const port = server.address().port;
  try {
    const cardGet = await request(port, "GET", "/mcp/server-card");
    const cardHead = await request(port, "HEAD", "/mcp/server-card");
    const cardOptions = await request(port, "OPTIONS", "/mcp/server-card");
    const catalogGet = await request(port, "GET", "/.well-known/ai-catalog.json");
    const catalogHead = await request(port, "HEAD", "/.well-known/ai-catalog.json");
    const legacy = await request(port, "GET", "/.well-known/mcp/server-card.json");
    let catalogBody = null;
    try { catalogBody = JSON.parse(catalogGet.body); } catch { catalogBody = catalog; }
    let cardBody = null;
    try { cardBody = JSON.parse(cardGet.body); } catch { cardBody = card; }
    return {
      id,
      sha,
      source: "live-http",
      catalog: catalogBody,
      card: cardBody,
      http: {
        cardStatus: cardGet.status,
        cardType: cardGet.contentType,
        cardEtag: Boolean(cardGet.etag),
        cardCache: cardGet.cache,
        cardAllowMethods: cardGet.allowMethods,
        cardAllowHeaders: cardGet.allowHeaders,
        cardExpose: cardGet.expose,
        cardHead: cardHead.status,
        cardOptions: cardOptions.status,
        catalogStatus: catalogGet.status,
        catalogType: catalogGet.contentType,
        catalogEtag: Boolean(catalogGet.etag),
        catalogCache: catalogGet.cache,
        catalogHead: catalogHead.status,
        legacyStatus: legacy.status,
      },
    };
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
}

function profileSds(worktree, sha) {
  return import(pathToFileURL(join(worktree, "server/lib/ai-catalog.js")).href).then(async (catalogMod) => {
    const catalog = catalogMod.apexAiCatalog();
    const declarations = readFileSync(join(worktree, "server/lib/apex-declarations.js"), "utf8");
    const start = declarations.indexOf("export function apexMcpServerCard");
    const end = declarations.indexOf("\nconst ", start + 10);
    const body = start >= 0 ? declarations.slice(start, end > start ? end : start + 800) : "";
    const card = { builtFromSource: true };
    if (body.includes("specVersion")) card.specVersion = "present-in-builder";
    return {
      id: "samedaydesk",
      sha,
      source: "module-and-source",
      catalog,
      card,
      http: {
        cardStatus: 200,
        cardType: declarations.includes('SERVER_CARD_MEDIA + "; charset=utf-8"')
          ? "application/mcp-server-card+json; charset=utf-8"
          : "application/mcp-server-card+json",
        cardEtag: /set\("ETag"/i.test(declarations),
        cardCache: (declarations.match(/sendDeclaration[\s\S]{0,500}Cache-Control", "([^"]+)"/) || [])[1]
          || (declarations.includes('res.set("Cache-Control", "no-cache"') ? "no-cache" : ""),
        cardAllowMethods: "GET, HEAD, OPTIONS",
        cardAllowHeaders: (declarations.match(/const DISCOVERY_ALLOW_HEADERS = "([^"]+)"/) || [])[1]
          || (declarations.match(/Access-Control-Allow-Headers", "([^"]+)"/) || [])[1]
          || "",
        cardExpose: "",
        cardHead: declarations.includes('req.method === "HEAD"') ? 200 : 0,
        cardOptions: declarations.includes("sendStatus(204)") ? 204 : 0,
        catalogStatus: 200,
        catalogType: declarations.includes('AI_CATALOG_MEDIA + "; charset=utf-8"')
          ? "application/ai-catalog+json; charset=utf-8"
          : "application/ai-catalog+json",
        catalogEtag: /set\("ETag"/i.test(declarations),
        catalogCache: "no-cache",
        catalogHead: 200,
        legacyStatus: declarations.includes("MCP_SERVER_CARD_PATH") ? 200 : 0,
      },
    };
  });
}

function readJson(path) {
  if (!existsSync(path)) return null;
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch {
    return null;
  }
}

function profileNeo(worktree, sha) {
  const catalog = readJson(join(worktree, "dist/.well-known/ai-catalog.json"));
  const card = readJson(join(worktree, "dist/commons/mcp/server-card"));
  const htaccess = [
    join(worktree, "public/.well-known/.htaccess"),
    join(worktree, ".htaccess"),
    join(worktree, "dist/.well-known/.htaccess"),
  ].filter((path) => existsSync(path)).map((path) => readFileSync(path, "utf8")).join("\n");
  const php = [
    join(worktree, "public/host-errors/static-contract.php"),
    join(worktree, "dist/host-errors/static-contract.php"),
  ].filter((path) => existsSync(path)).map((path) => readFileSync(path, "utf8")).join("\n");
  const options204 = /http_response_code\(204\)/.test(php) && /=== 'OPTIONS'/.test(php);
  const cardType = /application\/mcp-server-card\+json;\s*charset=utf-8/i.test(htaccess)
    ? "application/mcp-server-card+json; charset=utf-8"
    : "application/mcp-server-card+json";
  const catalogType = /application\/ai-catalog\+json;\s*charset=utf-8/i.test(htaccess)
    ? "application/ai-catalog+json; charset=utf-8"
    : "application/ai-catalog+json";
  return {
    id: "neomorphic-io",
    sha,
    source: "static-artifact",
    catalog,
    card,
    http: {
      cardStatus: card ? 200 : 0,
      cardType,
      cardEtag: /Expose-Headers\s+"ETag"/i.test(htaccess) || /Header\s+(?:always\s+)?set\s+ETag/i.test(htaccess),
      cardCache: /max-age=3600/.test(htaccess) ? "public, max-age=3600" : "",
      cardAllowMethods: /Allow-Methods\s+"([^"]+)"/i.exec(htaccess)?.[1] || "",
      cardAllowHeaders: /Allow-Headers\s+"([^"]+)"/i.exec(htaccess)?.[1] || "",
      cardExpose: /Expose-Headers\s+"([^"]+)"/i.exec(htaccess)?.[1] || "",
      cardHead: /Allow-Methods\s+"[^"]*HEAD/i.test(htaccess) ? 200 : 0,
      cardOptions: options204 ? 204 : 0,
      catalogStatus: catalog ? 200 : 0,
      catalogType,
      catalogEtag: /Expose-Headers\s+"ETag"/i.test(htaccess),
      catalogCache: /max-age=3600/.test(htaccess) ? "public, max-age=3600" : "",
      catalogHead: /Allow-Methods\s+"[^"]*HEAD/i.test(htaccess) ? 200 : 0,
      legacyStatus: /server-card\\?\.json/.test(htaccess) ? 200 : 0,
    },
  };
}

function gatewayCatalog(source) {
  if (!source.includes('specVersion: "0.9"')) return null;
  const display = /displayName:\s*"([^"]+)"/.exec(source);
  const identifier = /identifier:\s*"([^"]+)"/.exec(source);
  if (!display || !identifier || !source.includes("type: cardMedia")) return null;
  return {
    specVersion: "0.9",
    host: { displayName: display[1] },
    entries: [{
      identifier: identifier[1],
      type: "application/mcp-server-card+json",
      url: "https://agents.samedaydesk.com/mcp/server-card",
    }],
  };
}

async function profileExtractor(worktree, sha) {
  const cardPath = join(worktree, "mcp-server-card.mjs");
  const serverPath = join(worktree, "server.js");
  const source = existsSync(cardPath) ? readFileSync(cardPath, "utf8") : "";
  const server = existsSync(serverPath) ? readFileSync(serverPath, "utf8") : "";
  const cardBlock = source.slice(source.indexOf("const cardDocument"), source.indexOf("const remoteUrl"));
  const catalog = gatewayCatalog(source);
  const expressJson = source.includes(".type(") && source.includes(".json(");
  const etagDisabled = /disable\(\s*["']etag["']\s*\)|set\(\s*["']etag["']\s*,\s*false\s*\)/.test(server);
  const typed = expressJson && !etagDisabled;
  const charset = typed ? "; charset=utf-8" : "";
  let clock = null;
  try {
    const clockMod = await import(pathToFileURL(join(worktree, "x402-catalog-clock.mjs")).href);
    const items = [{ id: "a", amount: "1" }];
    const first = clockMod.catalogClockSeconds(items);
    const second = clockMod.catalogClockSeconds(items);
    clock = {
      deterministic: first === second && Number.isInteger(first),
      inWindow: first >= 1767225600 && first < 1767225600 + 31536000,
      wired: server.includes("lastUpdated: catalogClockSeconds("),
    };
  } catch (error) {
    clock = { deterministic: false, inWindow: false, wired: false, error: redact(error.message || "clock import failed") };
  }
  return {
    id: "x402-url-extractor",
    sha,
    source: "express-mount",
    catalog,
    card: cardBlock.includes("specVersion") ? { specVersion: "present-in-source" } : { name: "gateway-card" },
    clock,
    offers: offerFieldsPresent(server),
    http: {
      cardStatus: source ? 200 : 0,
      cardType: source.includes('const cardMedia = "application/mcp-server-card+json"')
        ? `application/mcp-server-card+json${charset}`
        : "",
      cardEtag: typed && /Expose-Headers": "ETag"/.test(source),
      cardCache: /max-age=3600/.test(source) ? "public, max-age=3600" : "",
      cardAllowMethods: /const allow = "GET, HEAD, OPTIONS"/.test(source) ? "GET, HEAD, OPTIONS" : "",
      cardAllowHeaders: /If-None-Match/.test(source) ? "Accept, Content-Type, If-None-Match" : "",
      cardExpose: /ETag/.test(source) ? "ETag" : "",
      cardHead: /app\.get\(paths/.test(source) ? 200 : 0,
      cardOptions: /status\(204\)/.test(source) ? 204 : 0,
      catalogStatus: catalog ? 200 : 0,
      catalogType: catalog ? `application/ai-catalog+json${charset}` : "",
      catalogEtag: typed && /Expose-Headers": "ETag"/.test(source),
      catalogCache: /max-age=3600/.test(source) ? "public, max-age=3600" : "",
      catalogHead: /app\.get\(paths/.test(source) ? 200 : 0,
      legacyStatus: source.includes('const serverCard = "/.well-known/mcp/server-card.json"') ? 200 : 0,
    },
  };
}

function offerFieldsPresent(server) {
  const fields = ["amount", "currency", "description", "intent", "method"];
  const slices = [];
  for (const name of ["discoveryOffersFor", "mppPaymentInfoFor"]) {
    const start = server.indexOf(`const ${name}`);
    if (start < 0) return false;
    slices.push(server.slice(start, start + 1200));
  }
  return slices.every((slice) => fields.every((field) => slice.includes(`${field}:`)));
}

function mark(tally, groups, ok, spec) {
  tally.total += 1;
  if (ok) {
    tally.passed += 1;
    return;
  }
  tally.failed += 1;
  openGroup(groups, spec);
}

function auditProfile(profile, groups, tally) {
  if (!profile.catalog) {
    mark(tally, groups, false, {
      id: "C-catalog-missing",
      class: "failure",
      severity: "high",
      summary: "Host does not emit a canonical /.well-known/ai-catalog.json document.",
      minimal: { host: profile.id, sha: profile.sha },
      target: profile.id,
    });
  } else {
    const problems = auditCatalog(profile.catalog);
    const version = profile.catalog.specVersion;
    const versionOk = !problems.some((item) => item.startsWith("specVersion"));
    mark(tally, groups, versionOk, {
      id: problems.includes("specVersion-1.0-not-alias") ? "C-catalog-spec-version-1-0" : "C-catalog-spec-version",
      class: "failure",
      severity: "high",
      summary: version === "1.0"
        ? "ai-catalog specVersion is 1.0. The canonical catalog revision is 0.9, and 1.0 is not an alias."
        : "ai-catalog specVersion is not the canonical 0.9.",
      minimal: { host: profile.id, sha: profile.sha, specVersion: version == null ? "absent" : String(version) },
      target: profile.id,
    });
    const hostOk = !problems.includes("host-displayName");
    mark(tally, groups, hostOk, {
      id: "C-catalog-host-display-name",
      class: "failure",
      severity: "high",
      summary: "An ai-catalog host object is present without displayName.",
      minimal: { host: profile.id },
      target: profile.id,
    });
    const entries = Array.isArray(profile.catalog.entries) ? profile.catalog.entries : [];
    mark(tally, groups, Array.isArray(profile.catalog.entries), {
      id: "C-catalog-entries",
      class: "failure",
      severity: "high",
      summary: "ai-catalog entries is not an array.",
      minimal: { host: profile.id },
      target: profile.id,
    });
    entries.forEach((entry, index) => {
      const idOk = !problems.includes(`entry-${index}-identifier`) && !problems.includes(`entry-${index}-shape`);
      const typeOk = !problems.includes(`entry-${index}-type`) && !problems.includes(`entry-${index}-shape`);
      const xorOk = !problems.includes(`entry-${index}-url-xor-data`) && !problems.includes(`entry-${index}-shape`);
      mark(tally, groups, idOk, {
        id: "C-catalog-entry-identifier",
        class: "failure",
        severity: "high",
        summary: "An ai-catalog entry is missing identifier.",
        minimal: { host: profile.id, index },
        target: profile.id,
      });
      mark(tally, groups, typeOk, {
        id: "C-catalog-entry-type",
        class: "failure",
        severity: "high",
        summary: "An ai-catalog entry is missing type.",
        minimal: { host: profile.id, index },
        target: profile.id,
      });
      mark(tally, groups, xorOk, {
        id: "C-catalog-entry-url-xor-data",
        class: "failure",
        severity: "high",
        summary: "An ai-catalog entry must carry exactly one of url or data.",
        minimal: { host: profile.id, index },
        target: profile.id,
      });
    });
  }
  const cardProblems = profile.card ? auditCard(profile.card) : ["card-not-object"];
  mark(tally, groups, !cardProblems.includes("card-not-object"), {
    id: "C-card-missing",
    class: "failure",
    severity: "high",
    summary: "Host does not emit a SEP-2127 server card.",
    minimal: { host: profile.id },
    target: profile.id,
  });
  mark(tally, groups, !cardProblems.includes("card-specVersion"), {
    id: "C-card-spec-version",
    class: "failure",
    severity: "high",
    summary: "A server card carries specVersion. Server cards must not carry specVersion.",
    minimal: { host: profile.id },
    target: profile.id,
  });
}

function compareHttp(profiles, groups, tally) {
  const fields = [
    "cardType", "catalogType", "cardEtag", "catalogEtag", "cardCache", "catalogCache",
    "cardAllowMethods", "cardAllowHeaders", "cardHead", "cardOptions", "catalogHead", "legacyStatus",
  ];
  for (const field of fields) {
    const values = {};
    for (const profile of profiles) {
      if (!profile.http) continue;
      tally.total += 1;
      const raw = profile.http[field];
      const shown = field.endsWith("Type") ? `${mediaType(raw)} charset=${hasCharset(raw)}` : String(raw);
      values[profile.id] = shown;
      tally.passed += 1;
    }
    const distinct = [...new Set(Object.values(values))];
    if (distinct.length > 1) {
      openGroup(groups, {
        id: `C-parity-${field}`,
        class: "drift",
        severity: "medium",
        summary: `Cross-host ${field} differs.`,
        minimal: values,
        target: Object.keys(values).join(","),
      });
    }
  }
}

function scanBranch(branch, repo, groups, tally) {
  const base = diffBase(branch.worktree, branch, repo);
  const names = changedNames(branch.worktree, base);
  const lines = addedLines(branch.worktree, base);
  for (const file of names.files) {
    tally.total += 1;
    const forbidden = UI_FORBIDDEN.some((re) => re.test(file));
    if (forbidden) {
      tally.failed += 1;
      openGroup(groups, {
        id: "C-frontend-boundary",
        class: "failure",
        severity: "high",
        summary: "A target branch edits a forbidden frontend or ein-llc path.",
        minimal: { file, branch: branch.name },
        target: `${repo.id}:${branch.name}`,
      });
    } else {
      tally.passed += 1;
    }
    if (!forbidden && UI_ADJACENT.test(file)) {
      tally.total += 1;
      tally.passed += 1;
      openGroup(groups, {
        id: "C-frontend-adjacent",
        class: "drift",
        severity: "low",
        summary: "A branch edits a UI template or rendered HTML path outside the named frontend boundary.",
        minimal: { file, branch: branch.name },
        target: `${repo.id}:${branch.name}`,
      });
    }
  }
  for (const row of lines) {
    tally.total += 1;
    const problems = publicCopyProblems(row.file, row.text);
    if (problems.length) {
      tally.failed += 1;
      openGroup(groups, {
        id: `C-added-line-${problems[0]}`,
        class: "failure",
        severity: "high",
        summary: "An added line fails the public-copy hygiene scan.",
        minimal: { file: row.file, branch: branch.name, problems, sample: redact(row.text).slice(0, 160) },
        target: `${repo.id}:${branch.name}`,
      });
    } else {
      tally.passed += 1;
    }
  }
  for (const file of names.files) {
    if (!file.endsWith(".json") || SKIP_DIR.test(file)) continue;
    const path = join(branch.worktree, file);
    if (!existsSync(path) || statSync(path).size > 2_000_000) continue;
    let parsed;
    try { parsed = JSON.parse(readFileSync(path, "utf8")); } catch { continue; }
    const hits = [];
    const walk = (value) => {
      if (!value || typeof value !== "object") return;
      if (Object.prototype.hasOwnProperty.call(value, "posted")) hits.push(["posted", value.posted]);
      if (Object.prototype.hasOwnProperty.call(value, "pr_submitted")) hits.push(["pr_submitted", value.pr_submitted]);
      for (const child of Object.values(value)) walk(child);
    };
    walk(parsed);
    for (const [key, value] of hits) {
      tally.total += 1;
      if (value !== false) {
        tally.failed += 1;
        openGroup(groups, {
          id: "C-publish-flag",
          class: "failure",
          severity: "high",
          summary: "A manifest publish flag is not false.",
          minimal: { file, key, value: String(value), branch: branch.name },
          target: `${repo.id}:${branch.name}`,
        });
      } else {
        tally.passed += 1;
      }
    }
  }
  return { files: names.files.length, added: lines.length, mergeBase: names.mergeBase };
}

function copyCheck(script, paths, site) {
  if (!script || !existsSync(script) || !paths.length) return null;
  const args = [script, "--json"];
  if (site) args.push("--site", site);
  args.push(...paths);
  const result = execFileSync(process.execPath, args, {
    encoding: "utf8",
    maxBuffer: 32 * 1024 * 1024,
  });
  return JSON.parse(result);
}

function siteFor(repoId) {
  if (repoId === "samedaydesk") return "samedaydesk";
  if (repoId === "neomorphic-io") return "neomorphic";
  return "";
}

function runCopy(repo, branch, script, groups, tally) {
  if (!script) return { files: 0, skipped: true };
  const changed = changedNames(branch.worktree, diffBase(branch.worktree, branch, repo)).files
    .filter((file) => COPY_EXT.has(extOf(file)) && !SKIP_DIR.test(file))
    .map((file) => join(branch.worktree, file))
    .filter((file) => existsSync(file));
  if (!changed.length) return { files: 0, skipped: false };
  let files = 0;
  let blocked = 0;
  const totals = {};
  let sample = "";
  for (let offset = 0; offset < changed.length; offset += 40) {
    const chunk = changed.slice(offset, offset + 40);
    let report;
    try {
      report = copyCheck(script, chunk, siteFor(repo.id));
    } catch (error) {
      const stdout = error.stdout ? String(error.stdout) : "";
      if (stdout.trim().startsWith("{")) report = JSON.parse(stdout);
      else {
        tally.total += 1;
        tally.failed += 1;
        openGroup(groups, {
          id: "C-copy-check-error",
          class: "failure",
          severity: "medium",
          summary: "The public copy checker could not read a target surface.",
          minimal: { branch: branch.name, error: redact(error.message || "copy check failed").slice(0, 180) },
          target: `${repo.id}:${branch.name}`,
        });
        continue;
      }
    }
    files += report.files || chunk.length;
    for (const [key, value] of Object.entries(report.totals || {})) totals[key] = (totals[key] || 0) + value;
    const chunkBlocked = (report.report || []).reduce((sum, row) => sum + (row.block || 0), 0);
    blocked += chunkBlocked;
    if (!sample) {
      const hit = (report.report || []).find((row) => row.block);
      if (hit) sample = redact(hit.findings?.[0]?.quote || "");
    }
  }
  tally.total += files;
  if (blocked) {
    tally.failed += blocked;
    tally.passed += Math.max(0, files - blocked);
    openGroup(groups, {
      id: "C-copy-check-block",
      class: "failure",
      severity: "high",
      summary: "Public copy check reported a block finding on a machine-facing surface.",
      minimal: { branch: branch.name, totals, sample },
      target: `${repo.id}:${branch.name}`,
    });
  } else {
    tally.passed += files;
  }
  return { files, blocked, totals };
}

async function budgetCases(checkouts, seed, groups, tally) {
  const rng = createRng(deriveSeed(seed, "suite-c-budget"));
  const branches = [
    "feat/phase2-m37-gpt-action-v2-proxy",
  ];
  for (const name of branches) {
    const repo = checkouts.repos.find((item) => item.id === "x402-data-gateway-skills");
    const branch = repo && repo.branches.find((item) => item.name === name);
    if (!branch) continue;
    const paymentPath = join(branch.worktree, "packages/gpt-action-to-mcp/src/payment.mjs");
    if (!existsSync(paymentPath)) continue;
    const payment = await import(pathToFileURL(paymentPath).href);
    const limit = Number(payment.HEADER_BUDGET || 6500);
    for (let i = 0; i < 200; i += 1) {
      tally.total += 1;
      const cents = i === 0 ? 1 : (i === 1 ? 34900 : 1 + rng.int(34900));
      const amount = `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, "0")}`;
      try {
        const built = payment.buildChallenge({
          amount,
          payTo: "fixture-destination",
          publicUrl: "https://example.com/mcp",
          serviceName: "Example action",
        });
        if (built.lineBytes > limit) {
          tally.failed += 1;
          openGroup(groups, {
            id: "C-402-byte-budget",
            class: "failure",
            severity: "high",
            summary: "PAYMENT-REQUIRED exceeds the 6500 byte budget.",
            minimal: { branch: name, lineBytes: built.lineBytes, limit },
            target: name,
          });
        } else {
          tally.passed += 1;
        }
      } catch (error) {
        tally.failed += 1;
        openGroup(groups, {
          id: "C-402-challenge-threw",
          class: "failure",
          severity: "medium",
          summary: "A price inside 0.01 to 349 USD failed to build a challenge.",
          minimal: { branch: name, amount, error: redact(error.message || "throw").slice(0, 160) },
          target: name,
        });
      }
    }
  }
}

function oracleCases(seed, groups, tally) {
  const rng = createRng(deriveSeed(seed, "suite-c-oracle"));
  const valid = {
    specVersion: "0.9",
    entries: [{ identifier: "urn:air:example.com:mcp:action", type: "application/mcp-server-card+json", url: "https://example.com/mcp/server-card" }],
  };
  const samples = [
    { catalog: valid, expect: [] },
    { catalog: { ...valid, specVersion: "1.0" }, expect: ["specVersion-1.0-not-alias"] },
    { catalog: { ...valid, host: {} }, expect: ["host-displayName"] },
    { catalog: { ...valid, host: { displayName: "Example" } }, expect: [] },
    { catalog: { specVersion: "0.9", entries: [{ identifier: "urn:example", type: "text/plain", url: "https://example.com/a", data: { ok: true } }] }, expect: ["entry-0-url-xor-data"] },
    { catalog: { specVersion: "0.9", entries: [{ identifier: "urn:example", type: "text/plain" }] }, expect: ["entry-0-url-xor-data"] },
    { catalog: { specVersion: "0.9", entries: [{ type: "text/plain", url: "https://example.com/a" }] }, expect: ["entry-0-identifier"] },
  ];
  while (samples.length < 200) {
    const broken = {
      specVersion: rng.bool() ? "1.0" : "0.9",
      entries: [{ identifier: rng.bool() ? "" : "urn:example", type: "text/plain", url: rng.bool() ? "" : "https://example.com/a" }],
    };
    samples.push({ catalog: broken, expect: null });
  }
  for (const sample of samples) {
    tally.total += 1;
    const problems = auditCatalog(sample.catalog);
    if (sample.expect) {
      const pass = sample.expect.length === 0 ? problems.length === 0 : sample.expect.every((item) => problems.includes(item));
      if (!pass) {
        tally.failed += 1;
        openGroup(groups, {
          id: "C-oracle-mismatch",
          class: "failure",
          severity: "high",
          summary: "The catalog oracle disagreed with a fixed fixture.",
          minimal: { expect: sample.expect, problems },
          target: "oracle",
        });
      } else tally.passed += 1;
    } else if (sample.catalog.specVersion === "1.0" && !problems.includes("specVersion-1.0-not-alias")) {
      tally.failed += 1;
      openGroup(groups, {
        id: "C-oracle-missed-1-0",
        class: "failure",
        severity: "high",
        summary: "The catalog oracle did not flag specVersion 1.0.",
        minimal: { problems },
        target: "oracle",
      });
    } else tally.passed += 1;
  }
  tally.total += 1;
  const card = auditCard({ name: "example", specVersion: "0.9" });
  if (!card.includes("card-specVersion")) {
    tally.failed += 1;
    openGroup(groups, {
      id: "C-oracle-card",
      class: "failure",
      severity: "high",
      summary: "The card oracle did not reject specVersion on a server card.",
      minimal: { problems: card },
      target: "oracle",
    });
  } else tally.passed += 1;
}

function requireTransport(profile, groups, tally) {
  const http = profile.http || {};
  const checks = [
    [Boolean(http.cardEtag) && Boolean(http.catalogEtag), "C-transport-etag", "Card or catalog response has no ETag."],
    [http.cardHead === 200 && http.catalogHead === 200, "C-transport-head", "HEAD is not 200 on the card or catalog."],
    [http.cardOptions === 204, "C-transport-options", "OPTIONS is not 204 on the card."],
    [hasCharset(http.cardType) && hasCharset(http.catalogType), "C-transport-charset", "Card or catalog content type is missing charset=utf-8."],
  ];
  for (const [ok, id, summary] of checks) {
    mark(tally, groups, ok, {
      id,
      class: "failure",
      severity: "high",
      summary,
      minimal: {
        host: profile.id,
        cardType: http.cardType || "",
        catalogType: http.catalogType || "",
        cardEtag: Boolean(http.cardEtag),
        catalogEtag: Boolean(http.catalogEtag),
        cardHead: http.cardHead ?? null,
        catalogHead: http.catalogHead ?? null,
        cardOptions: http.cardOptions ?? null,
      },
      target: profile.id,
    });
  }
  const problems = publicCopyProblems(`${profile.id}.json`, JSON.stringify({
    catalog: profile.catalog || null,
    card: profile.card || null,
  }));
  mark(tally, groups, problems.length === 0, {
    id: problems.length ? `C-http-${problems[0]}` : "C-http-copy",
    class: "failure",
    severity: "high",
    summary: "A catalog or server card body fails the public-copy scan.",
    minimal: { host: profile.id, problems },
    target: profile.id,
  });
}

function hashStaysOutside(source) {
  return /x-erc8004-response-hash/i.test(source)
    && /body:\s*(?:document|receipt\.body)/.test(source)
    && !/body:\s*\{[^}]*responseHash/.test(source);
}

async function auditNeoRelease(worktree, groups, tally) {
  const keccakPath = join(worktree, "services/house/src/trust/keccak256.mjs");
  let keccakOk = false;
  let keccakDetail = "missing";
  if (existsSync(keccakPath)) {
    try {
      const mod = await import(pathToFileURL(keccakPath).href);
      const empty = mod.keccak256Hex("");
      const abc = mod.keccak256Hex("abc");
      const sha3Empty = "a7ffc6f8bf1ed76651c14756a061d662f580ff4de43b49fa82d80a4b80f8434a";
      keccakOk = empty === "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
        && empty !== sha3Empty
        && abc === "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45"
        && readFileSync(keccakPath, "utf8").includes("0x01");
      keccakDetail = empty;
    } catch (error) {
      keccakDetail = redact(error.message || "keccak import failed");
    }
  }
  mark(tally, groups, keccakOk, {
    id: "C-erc8004-keccak",
    class: "failure",
    severity: "high",
    summary: "keccak256 does not match the Ethereum 0x01 padding vectors, or it matches SHA3-256.",
    minimal: { detail: keccakDetail },
    target: "neomorphic-io",
  });

  const registrationPath = join(worktree, "services/house/src/discovery/agent-registration.mjs");
  let registrationOk = false;
  let registrationDetail = "missing";
  if (existsSync(registrationPath)) {
    try {
      const mod = await import(pathToFileURL(registrationPath).href);
      const doc = mod.agentRegistrationDocument();
      const blob = JSON.stringify(doc);
      registrationOk = Array.isArray(doc.registrations)
        && doc.registrations.length === 0
        && !Object.prototype.hasOwnProperty.call(doc, "agentId")
        && !blob.includes('"agentId"');
      registrationDetail = registrationOk ? "empty" : "nonempty";
    } catch (error) {
      registrationDetail = redact(error.message || "registration import failed");
    }
  }
  mark(tally, groups, registrationOk, {
    id: "C-erc8004-registration",
    class: "failure",
    severity: "high",
    summary: "agent-registration.json must publish registrations as an empty list and must not invent an agentId.",
    minimal: { detail: registrationDetail },
    target: "neomorphic-io",
  });

  const censusPath = join(worktree, "services/house/src/lab/conformance-index/dec11-census-summary.json");
  const census = existsSync(censusPath) ? readJson(censusPath) : null;
  const funnel = census && census.funnel;
  const censusOk = Boolean(funnel)
    && funnel.harvested === 2546
    && funnel.not_attempted === 0
    && funnel.harvested === funnel.attempted + funnel.not_attempted
    && funnel.attempted === 2546
    && funnel.protocol_checked === 2485
    && funnel.unreachable === 61
    && funnel.attempted === funnel.protocol_checked + funnel.unreachable
    && funnel.pass === 261
    && funnel.warn === 10
    && funnel.fail === 2214
    && funnel.protocol_checked === funnel.pass + funnel.warn + funnel.fail
    && census.entries_count === 2546
    && !Object.prototype.hasOwnProperty.call(census, "entries");
  mark(tally, groups, censusOk, {
    id: "C-census-funnel",
    class: "failure",
    severity: "high",
    summary: "The Dec 11 census funnel does not reconcile, or the summary includes an entries array.",
    minimal: {
      harvested: funnel ? funnel.harvested : null,
      attempted: funnel ? funnel.attempted : null,
      protocol_checked: funnel ? funnel.protocol_checked : null,
      entries: census && Object.prototype.hasOwnProperty.call(census, "entries"),
    },
    target: "neomorphic-io",
  });

  const censusSource = existsSync(join(worktree, "services/house/src/lab/conformance-index/conformance-census.mjs"))
    ? readFileSync(join(worktree, "services/house/src/lab/conformance-index/conformance-census.mjs"), "utf8")
    : "";
  const receiptSource = existsSync(join(worktree, "services/house/src/lab/conformance-index/seller-pull-receipt.mjs"))
    ? readFileSync(join(worktree, "services/house/src/lab/conformance-index/seller-pull-receipt.mjs"), "utf8")
    : "";
  let hashOutside = false;
  if (census && hashStaysOutside(censusSource) && hashStaysOutside(receiptSource)) {
    const mod = await import(pathToFileURL(join(worktree, "services/house/src/trust/keccak256.mjs")).href);
    const hash = mod.keccak256Prefixed(JSON.stringify(census));
    hashOutside = !JSON.stringify(census).includes(hash) && !censusSource.includes(hash);
  }
  mark(tally, groups, hashOutside, {
    id: "C-erc8004-hash-header",
    class: "failure",
    severity: "high",
    summary: "X-ERC8004-Response-Hash must be a response header on the census and the receipt, not a field of the JSON body.",
    minimal: { census: hashStaysOutside(censusSource), receipt: hashStaysOutside(receiptSource) },
    target: "neomorphic-io",
  });
}

function auditGatewayRelease(profile, groups, tally) {
  const clock = profile.clock || {};
  mark(tally, groups, clock.deterministic === true && clock.inWindow === true && clock.wired === true, {
    id: "C-gateway-catalog-clock",
    class: "failure",
    severity: "high",
    summary: "Gateway lastUpdated is not the deterministic catalog clock.",
    minimal: { deterministic: Boolean(clock.deterministic), inWindow: Boolean(clock.inWindow), wired: Boolean(clock.wired) },
    target: profile.id,
  });
  mark(tally, groups, profile.offers === true, {
    id: "C-gateway-offer-fields",
    class: "failure",
    severity: "high",
    summary: "OpenAPI x-payment-info offers are missing amount, currency, description, intent, or method.",
    minimal: { offers: Boolean(profile.offers) },
    target: profile.id,
  });
}

export async function runSuiteC(checkouts, seed, options = {}) {
  const groups = new Map();
  const tally = { total: 0, passed: 0, failed: 0, drifts: 0 };
  const branchReports = [];
  for (const repo of checkouts.repos) {
    for (const branch of repo.branches) {
      if (branch.name === repo.base && repo.branches.some((item) => item.name !== repo.base)) continue;
      const scanned = scanBranch(branch, repo, groups, tally);
      const copy = runCopy(repo, branch, options.copyCheck, groups, tally);
      branchReports.push({
        repo: repo.id,
        branch: branch.name,
        sha: branch.sha,
        base: repo.base,
        mergeBase: branch.mergeBase,
        ...scanned,
        copyFiles: copy.files,
        copyBlocked: copy.blocked || 0,
      });
    }
  }
  const profiles = [];
  for (const name of ["feat/phase2-m37-gpt-action-v2-proxy"]) {
    const repo = checkouts.repos.find((item) => item.id === "x402-data-gateway-skills");
    const branch = repo && repo.branches.find((item) => item.name === name);
    if (!branch) continue;
    try {
      const profile = await profilePackage(join(branch.worktree, "packages/gpt-action-to-mcp/src"), name, branch.sha);
      profiles.push(profile);
      if (profile.bootError) {
        tally.total += 1;
        tally.failed += 1;
        openGroup(groups, {
          id: "C-package-boot-error",
          class: "failure",
          severity: "medium",
          summary: "The package catalog was read, but the local server did not boot for header parity.",
          minimal: { branch: name, error: profile.bootError },
          target: name,
        });
      }
    } catch (error) {
      tally.total += 1;
      tally.failed += 1;
      openGroup(groups, {
        id: "C-package-profile-error",
        class: "failure",
        severity: "medium",
        summary: "Could not boot a package server card for parity.",
        minimal: { branch: name, error: redact(error.message || "profile failed").slice(0, 180) },
        target: name,
      });
    }
  }
  const sds = checkouts.repos.find((item) => item.id === "samedaydesk");
  const sdsBranch = sds && sds.branches.find((item) => item.name !== sds.base);
  if (sdsBranch) {
    try { profiles.push(await profileSds(sdsBranch.worktree, sdsBranch.sha)); } catch (error) {
      tally.total += 1;
      tally.failed += 1;
      openGroup(groups, {
        id: "C-sds-profile-error",
        class: "failure",
        severity: "medium",
        summary: "Could not load the SameDayDesk catalog module.",
        minimal: { error: redact(error.message || "profile failed").slice(0, 180) },
        target: "samedaydesk",
      });
    }
  }
  const neo = checkouts.repos.find((item) => item.id === "neomorphic-io");
  const neoBranch = neo && neo.branches.find((item) => item.name === "feat/phase2-w3-neomorphic-unified");
  if (neoBranch) profiles.push(profileNeo(neoBranch.worktree, neoBranch.sha));
  const extractor = checkouts.repos.find((item) => item.id === "x402-url-extractor");
  const extractorBranch = extractor && extractor.branches.find((item) => item.name === "feat/phase2-w2-gateway-sep2127-attribution");
  if (extractorBranch) profiles.push(await profileExtractor(extractorBranch.worktree, extractorBranch.sha));

  for (const profile of profiles) {
    auditProfile(profile, groups, tally);
    requireTransport(profile, groups, tally);
  }
  if (neoBranch) await auditNeoRelease(neoBranch.worktree, groups, tally);
  const gatewayProfile = profiles.find((profile) => profile.id === "x402-url-extractor");
  if (gatewayProfile) auditGatewayRelease(gatewayProfile, groups, tally);
  compareHttp(profiles, groups, tally);
  await budgetCases(checkouts, seed, groups, tally);
  oracleCases(seed, groups, tally);

  const findings = [...groups.values()].sort((a, b) => a.id.localeCompare(b.id));
  for (const finding of findings) {
    if (finding.class === "drift") tally.drifts += finding.cases;
  }
  return {
    id: "C",
    canonicalSpecVersion: CANONICAL_SPEC_VERSION,
    branches: branchReports,
    profiles: profiles.map((profile) => ({
      id: profile.id,
      sha: profile.sha,
      source: profile.source,
      specVersion: profile.catalog ? profile.catalog.specVersion : null,
      host: Boolean(profile.catalog && profile.catalog.host),
      hostDisplayName: profile.catalog && profile.catalog.host ? profile.catalog.host.displayName || null : null,
      entryCount: profile.catalog && Array.isArray(profile.catalog.entries) ? profile.catalog.entries.length : 0,
      cardHasSpecVersion: Boolean(profile.card && Object.prototype.hasOwnProperty.call(profile.card, "specVersion")),
      http: profile.http,
    })),
    cases: tally.total,
    passed: tally.passed,
    failed: tally.failed,
    drift_cases: tally.drifts,
    findings,
  };
}
