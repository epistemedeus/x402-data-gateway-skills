import { CLAWHUB_CATEGORY_SLUGS } from "./clawhub-rules.mjs";
import { scoreLibrarySnippets, scoreSnippetRanks } from "./context7-rules.mjs";
import { assertPublicRecord, sha256Hex } from "./anonymize.mjs";

const QA_HEADER_NAME = ["X", "Pil" + "ot", "QA"].join("-");
const USER_AGENT = "skill-discovery-auditor/0.1.0";
const GAP_MS = 300;
const TIMEOUT_MS = 20000;
const MAX_BYTES = 1_000_000;
const ROW_CAP = 25;
const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const LABEL_RE = /^[A-Z][a-z]+(?: [A-Z][a-z]+)*$/;
const TOKEN_RE = /^[a-z][a-z-]{0,32}$/;
const ID_RE = /^\/[A-Za-z0-9_./-]+$/;
const TITLE_RE = /^[A-Za-z0-9 .()+-]{1,80}$/;
const ISO_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/;
const MONTHS = {
  Jan: "01",
  Feb: "02",
  Mar: "03",
  Apr: "04",
  May: "05",
  Jun: "06",
  Jul: "07",
  Aug: "08",
  Sep: "09",
  Oct: "10",
  Nov: "11",
  Dec: "12",
};

const URLS = {
  categories: "https://clawhub.ai/api/v1/skills/-/categories",
  downloads: "https://clawhub.ai/api/v1/skills?limit=15&sort=downloads",
  trending: "https://clawhub.ai/api/v1/trending?kind=skills",
  search: "https://clawhub.ai/api/v1/search?q=mcp&limit=10",
  context7V2: "https://context7.com/api/v2/libs/search?query=react",
  context7V3:
    "https://context7.com/api/v3/search?query=How%20do%20coding%20agents%20discover%20library%20documentation&type=json",
  skillsAllTime: "https://skills.sh/api/v1/skills?per_page=10&view=all-time",
  skillsTrending: "https://skills.sh/api/v1/skills?per_page=10&view=trending",
  skillsHot: "https://skills.sh/api/v1/skills?per_page=10&view=hot",
};

export function qaHeaderName() {
  return QA_HEADER_NAME;
}

export function requestInit() {
  return {
    method: "GET",
    redirect: "follow",
    headers: {
      Accept: "application/json",
      "User-Agent": USER_AGENT,
      [QA_HEADER_NAME]: "1",
    },
  };
}

function pause(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function getBytes(url) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(url, { ...requestInit(), signal: ctrl.signal });
    const buf = Buffer.from(await response.arrayBuffer());
    if (buf.length > MAX_BYTES) throw new Error("response too large");
    return {
      url,
      status: response.status,
      date: response.headers.get("date") || "",
      bytes: buf.length,
      sha256: sha256Hex(buf),
      body: buf,
    };
  } catch (error) {
    if (error?.name === "AbortError") throw new Error("GET timed out");
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

function readJson(res) {
  try {
    return JSON.parse(res.body.toString("utf8"));
  } catch {
    throw new Error("response was not JSON");
  }
}

function probe(res) {
  return {
    url: res.url,
    status: res.status,
    date: res.date,
    bytes: res.bytes,
    sha256: res.sha256,
  };
}

function asInt(value) {
  return Number.isInteger(value) ? value : null;
}

function asFinite(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function tokenOrNull(value) {
  if (value === null || value === undefined) return null;
  return typeof value === "string" && TOKEN_RE.test(value) ? value : null;
}

function cleanCategories(values) {
  if (!Array.isArray(values)) return [];
  const out = [];
  for (const value of values) {
    if (typeof value === "string" && SLUG_RE.test(value) && !out.includes(value)) out.push(value);
  }
  return out;
}

function capRows(rows, dropped) {
  if (rows.length <= ROW_CAP) return { rows, dropped, returned: rows.length };
  return {
    rows: rows.slice(0, ROW_CAP),
    dropped: dropped + (rows.length - ROW_CAP),
    returned: ROW_CAP,
  };
}

function countTokens(rows, key) {
  const counts = new Map();
  for (const row of rows) {
    const verdict = typeof row[key] === "string" ? row[key] : "unknown";
    counts.set(verdict, (counts.get(verdict) ?? 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([verdict, count]) => ({ verdict, count }));
}

function range(rows, key) {
  const values = rows.map((row) => row[key]);
  return { min: Math.min(...values), max: Math.max(...values) };
}

export function recordDayFromHttpDate(date) {
  const match = /^[A-Za-z]{3}, (\d{2}) ([A-Za-z]{3}) (\d{4}) /.exec(date || "");
  if (!match || !MONTHS[match[2]]) return "";
  return `${match[3]}-${MONTHS[match[2]]}-${match[1]}`;
}

export function jaccardOverlap(left, right) {
  const a = new Set(left);
  const b = new Set(right);
  let intersection = 0;
  for (const slug of a) if (b.has(slug)) intersection += 1;
  const union = a.size + b.size - intersection;
  const overlap = [...a].filter((slug) => b.has(slug)).sort();
  return {
    downloadsCount: left.length,
    trendingCount: right.length,
    intersection,
    union,
    ratio: union === 0 ? "1.000000" : (intersection / union).toFixed(6),
    overlap,
  };
}

function safeErrorCode(body) {
  try {
    const parsed = JSON.parse(body.toString("utf8"));
    if (parsed && typeof parsed.error === "string" && /^[a-z0-9_]+$/.test(parsed.error)) {
      return parsed.error;
    }
  } catch {
    return null;
  }
  return null;
}

async function fetchAll() {
  const urls = [
    URLS.categories,
    URLS.downloads,
    URLS.trending,
    URLS.search,
    URLS.context7V2,
    URLS.context7V3,
    URLS.skillsAllTime,
    URLS.skillsTrending,
    URLS.skillsHot,
  ];
  const out = [];
  for (let i = 0; i < urls.length; i += 1) {
    if (i > 0) await pause(GAP_MS);
    out.push(await getBytes(urls[i]));
  }
  return out;
}

function categoriesBlock(res) {
  const data = readJson(res);
  if (!data || !Array.isArray(data.categories)) throw new Error("categories payload rejected");
  const rows = [];
  let dropped = 0;
  for (const item of data.categories) {
    if (!item || typeof item.slug !== "string" || !SLUG_RE.test(item.slug)) {
      dropped += 1;
      continue;
    }
    const row = { slug: item.slug };
    if (typeof item.label === "string" && LABEL_RE.test(item.label)) row.label = item.label;
    rows.push(row);
  }
  const slugs = rows.map((row) => row.slug);
  return {
    ...probe(res),
    slugCount: slugs.length,
    canonicalMatch: slugs.join("\n") === CLAWHUB_CATEGORY_SLUGS.join("\n"),
    dropped,
    categories: rows,
  };
}

function downloadsBlock(res) {
  const data = readJson(res);
  if (!data || !Array.isArray(data.items)) throw new Error("downloads payload rejected");
  const rows = [];
  let dropped = 0;
  for (const item of data.items) {
    const slug = typeof item?.slug === "string" && SLUG_RE.test(item.slug) ? item.slug : null;
    const downloads = asInt(item?.stats?.downloads);
    const installs = asInt(item?.stats?.installs);
    const stars = asInt(item?.stats?.stars);
    if (!slug || downloads === null || installs === null || stars === null) {
      dropped += 1;
      continue;
    }
    rows.push({
      slug,
      categories: cleanCategories(item.categories),
      downloads,
      installs,
      stars,
    });
  }
  const capped = capRows(rows, dropped);
  return {
    ...probe(res),
    sort: "downloads",
    limit: 15,
    returned: capped.returned,
    dropped: capped.dropped,
    rows: capped.rows,
  };
}

function trendingBlock(res) {
  const data = readJson(res);
  if (!data || !Array.isArray(data.items)) throw new Error("trending payload rejected");
  const rows = [];
  let dropped = 0;
  for (const item of data.items) {
    const slug = typeof item?.slug === "string" && SLUG_RE.test(item.slug) ? item.slug : null;
    const rank = asInt(item?.rank);
    const trending24hDownloads = asInt(item?.metrics?.trending24hDownloads);
    const lifetimeInstalls = asInt(item?.metrics?.lifetimeInstalls);
    if (!slug || rank === null || trending24hDownloads === null || lifetimeInstalls === null) {
      dropped += 1;
      continue;
    }
    rows.push({
      rank,
      slug,
      categories: cleanCategories(item.categories),
      trending24hDownloads,
      lifetimeInstalls,
      installability: tokenOrNull(item?.trust?.installability),
      verdict: tokenOrNull(item?.trust?.clawHubVerdict),
    });
  }
  const capped = capRows(rows, dropped);
  const rankingVersion =
    typeof data.rankingVersion === "string" && /^[a-z0-9][a-z0-9.-]{0,64}$/.test(data.rankingVersion)
      ? data.rankingVersion
      : "";
  const generatedAt = typeof data.generatedAt === "string" && ISO_RE.test(data.generatedAt) ? data.generatedAt : "";
  return {
    ...probe(res),
    rankingVersion,
    windowHours: asInt(data.windowHours) ?? 0,
    totalItems: asInt(data.totalItems) ?? 0,
    generatedAt,
    returned: capped.returned,
    dropped: capped.dropped,
    installability: countTokens(capped.rows, "installability"),
    rows: capped.rows,
  };
}

function searchBlock(res) {
  const data = readJson(res);
  if (!data || !Array.isArray(data.results)) throw new Error("search payload rejected");
  const rows = [];
  let dropped = 0;
  for (const item of data.results) {
    const slug = typeof item?.slug === "string" && SLUG_RE.test(item.slug) ? item.slug : null;
    const score = asInt(item?.score);
    const downloads = asInt(item?.downloads);
    if (!slug || score === null || downloads === null) {
      dropped += 1;
      continue;
    }
    rows.push({
      slug,
      score,
      downloads,
      categories: cleanCategories(item.categories),
      installability: tokenOrNull(item?.trust?.installability),
    });
  }
  const capped = capRows(rows, dropped);
  const scoreOf = (slug) => capped.rows.find((row) => row.slug === slug)?.score ?? null;
  return {
    ...probe(res),
    query: "mcp",
    limit: 10,
    returned: capped.returned,
    dropped: capped.dropped,
    mcpScore: scoreOf("mcp"),
    mcporterScore: scoreOf("mcporter"),
    rows: capped.rows,
  };
}

function context7V2Block(res) {
  const data = readJson(res);
  if (!data || !Array.isArray(data.results)) throw new Error("context7 v2 payload rejected");
  const rows = [];
  let dropped = 0;
  for (const item of data.results) {
    const trustScore = asFinite(item?.trustScore);
    const benchmarkScore = asFinite(item?.benchmarkScore);
    const totalSnippets = asInt(item?.totalSnippets);
    const totalTokens = asInt(item?.totalTokens);
    if (typeof item?.id !== "string" || !ID_RE.test(item.id) || trustScore === null || benchmarkScore === null) {
      dropped += 1;
      continue;
    }
    if (totalSnippets === null || totalTokens === null) {
      dropped += 1;
      continue;
    }
    const row = {
      id: item.id,
      trustScore,
      benchmarkScore,
      totalSnippets,
      totalTokens,
      snippetsPerThousandTokens: scoreLibrarySnippets({ totalSnippets, totalTokens }).snippetsPerThousandTokens,
    };
    if (typeof item.title === "string" && TITLE_RE.test(item.title)) row.title = item.title;
    rows.push(row);
  }
  const capped = capRows(rows, dropped);
  const trust = capped.rows.length ? range(capped.rows, "trustScore") : { min: null, max: null };
  const benchmark = capped.rows.length ? range(capped.rows, "benchmarkScore") : { min: null, max: null };
  const snippets = capped.rows.length ? range(capped.rows, "totalSnippets") : { min: null, max: null };
  const density = capped.rows.length ? range(capped.rows, "snippetsPerThousandTokens") : { min: null, max: null };
  return {
    ...probe(res),
    query: "react",
    resultCount: capped.returned,
    dropped: capped.dropped,
    trustScoreMin: trust.min,
    trustScoreMax: trust.max,
    benchmarkScoreMin: benchmark.min,
    benchmarkScoreMax: benchmark.max,
    totalSnippetsMin: snippets.min,
    totalSnippetsMax: snippets.max,
    totalSnippetsSum: capped.rows.reduce((sum, row) => sum + row.totalSnippets, 0),
    snippetsPerThousandTokensMin: density.min,
    snippetsPerThousandTokensMax: density.max,
    rows: capped.rows,
  };
}

function context7V3Block(res) {
  const data = readJson(res);
  if (!data || !Array.isArray(data.codeSnippets) || !Array.isArray(data.infoSnippets)) {
    throw new Error("context7 v3 payload rejected");
  }
  const ranks = [];
  const counts = new Map();
  for (const item of [...data.codeSnippets, ...data.infoSnippets]) {
    if (!item || typeof item !== "object") continue;
    if (Number.isInteger(item.rank)) ranks.push(item.rank);
    if (typeof item.libraryId === "string" && ID_RE.test(item.libraryId)) {
      counts.set(item.libraryId, (counts.get(item.libraryId) ?? 0) + 1);
    }
  }
  const rankStats = scoreSnippetRanks(ranks);
  return {
    ...probe(res),
    query: "How do coding agents discover library documentation",
    codeSnippetCount: data.codeSnippets.length,
    infoSnippetCount: data.infoSnippets.length,
    rankMin: rankStats.min,
    rankMax: rankStats.max,
    libraries: [...counts.entries()]
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([id, count]) => ({ id, count })),
  };
}

function skillsView(view, res) {
  return {
    view,
    ...probe(res),
    error: safeErrorCode(res.body),
  };
}

function assertLiveContract(snapshot) {
  const problems = [];
  const probes = [
    snapshot.clawhub.categories,
    snapshot.clawhub.downloads,
    snapshot.clawhub.trending,
    snapshot.clawhub.search,
    snapshot.context7.v2,
    snapshot.context7.v3,
    ...snapshot.skillsSh.views,
  ];
  if (snapshot.recordDay !== "2026-12-11") problems.push("recordDay");
  if (!snapshot.clawhub.categories.canonicalMatch || snapshot.clawhub.categories.slugCount !== 14) {
    problems.push("categories");
  }
  if (snapshot.clawhub.trending.rankingVersion !== "skills-trending-v6") problems.push("rankingVersion");
  if (snapshot.clawhub.trending.windowHours !== 24) problems.push("windowHours");
  if (!ISO_RE.test(snapshot.clawhub.trending.generatedAt || "")) problems.push("generatedAt");
  for (const part of probes.slice(0, 6)) {
    if (part.status !== 200) problems.push("status");
    if (!part.date.includes("11 Dec 2026")) problems.push("http date");
  }
  if (!snapshot.skillsSh.oidcRequired) problems.push("skills.sh");
  for (const view of snapshot.skillsSh.views) {
    if (view.status !== 401 || view.error !== "authentication_required") problems.push("skills.sh status");
    if (!view.date.includes("11 Dec 2026")) problems.push("skills.sh date");
  }
  if (!Number.isInteger(snapshot.clawhub.search.mcpScore)) problems.push("mcp score");
  if (!Number.isInteger(snapshot.clawhub.search.mcporterScore)) problems.push("mcporter score");
  if (snapshot.context7.v2.resultCount < 1 || snapshot.context7.v3.codeSnippetCount + snapshot.context7.v3.infoSnippetCount < 1) {
    problems.push("context7 snippets");
  }
  if (problems.length) throw new Error("live contract rejected: " + [...new Set(problems)].join(", "));
}

export async function captureLiveDiscovery() {
  const [categoriesRes, downloadsRes, trendingRes, searchRes, v2Res, v3Res, allTime, trendingView, hot] =
    await fetchAll();
  const categories = categoriesBlock(categoriesRes);
  const downloads = downloadsBlock(downloadsRes);
  const trending = trendingBlock(trendingRes);
  const search = searchBlock(searchRes);
  const skillsViews = [
    skillsView("all-time", allTime),
    skillsView("trending", trendingView),
    skillsView("hot", hot),
  ];
  return {
    recordDay: recordDayFromHttpDate(categories.date),
    clawhub: {
      categories,
      downloads,
      trending,
      search,
      divergence: jaccardOverlap(
        downloads.rows.map((row) => row.slug),
        trending.rows.map((row) => row.slug),
      ),
    },
    context7: {
      v2: context7V2Block(v2Res),
      v3: context7V3Block(v3Res),
    },
    skillsSh: {
      oidcRequired: skillsViews.every(
        (view) => view.status === 401 && view.error === "authentication_required",
      ),
      views: skillsViews,
    },
  };
}

export function assembleSnapshot(live, localAudit) {
  const snapshot = {
    schemaVersion: "1.0.0",
    recordDay: live.recordDay,
    readOnly: true,
    method: "GET",
    qaMarker: 1,
    clawhub: live.clawhub,
    context7: live.context7,
    skillsSh: live.skillsSh,
    localAudit,
  };
  assertLiveContract(snapshot);
  assertPublicRecord(snapshot);
  return snapshot;
}
