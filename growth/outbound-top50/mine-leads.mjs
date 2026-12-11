#!/usr/bin/env node
/**
 * Read-only lead miner. GET and HEAD only. Never posts, emails, or writes to targets.
 * Run: node growth/outbound-top50/mine-leads.mjs
 */

import { execFile } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = join(HERE, "..", "..");
const AUDIT = join(REPO, "experiments/commercial-cors-audit-v1/results-2026-12-03.json");

const UA = "SameDayDeskReadOnly/1.0 (contact@samedaydesk.com)";
const TIMEOUT_MS = 6000;
const CONCURRENCY = 8;
const OWN = ["samedaydesk.com", "neomorphic.io", "ein.llc"];
const FREE_HOSTS = [
  "vercel.app",
  "workers.dev",
  "onrender.com",
  "fly.dev",
  "railway.app",
  "up.railway.app",
  "replit.app",
  "ngrok.io",
  "ngrok-free.app",
  "trycloudflare.com",
  "github.io",
  "pages.dev",
  "netlify.app",
  "glitch.me",
  "deno.dev",
  "deno.net",
  "herokuapp.com",
  "azurewebsites.net",
  "web.app",
  "firebaseapp.com",
];
const MULTI_LABEL = new Set([
  "github.io",
  "vercel.app",
  "workers.dev",
  "netlify.app",
  "pages.dev",
  "onrender.com",
  "fly.dev",
  "railway.app",
  "replit.app",
  "web.app",
  "firebaseapp.com",
  "herokuapp.com",
  "azurewebsites.net",
  "cloudfront.net",
]);
const SKIP_HOSTS = new Set(["localhost"]);
const NOT_A_CUSTOMER = new Set([
  "modelcontextprotocol.io",
  "static.modelcontextprotocol.io",
  "github.com",
  "raw.githubusercontent.com",
  "objects.githubusercontent.com",
  "api.github.com",
]);

const OFFERS = {
  "$149": {
    name: "Hand one job to AI",
    url: "https://samedaydesk.com/checkout?offer=agent_workflow",
  },
  "$249": {
    name: "One line for your customers' AI",
    url: "https://samedaydesk.com/care/buy?offer=agent_front_door",
  },
  "$349": {
    name: "Put your app inside ChatGPT and Claude",
    url: "https://samedaydesk.com/checkout?offer=agent_mcp_server",
  },
  "$499": {
    name: "Get paid by AI agents",
    url: "https://samedaydesk.com/care/buy?offer=machine_payment_route",
  },
  "$100/mo": {
    name: "Keep it working",
    url: "https://samedaydesk.com/care/buy?offer=keep_it_working",
  },
};

const stats = { get: 0, head: 0 };

function publicSafe(value) {
  return String(value ?? "").replace(/[\u2010-\u2015]/g, "-");
}

function oneLine(value) {
  return publicSafe(value).replace(/\s+/g, " ").trim();
}

function registrable(host) {
  const parts = String(host || "").toLowerCase().replace(/\.$/, "").split(".").filter(Boolean);
  if (parts.length < 2) return parts.join(".") || "";
  const last2 = parts.slice(-2).join(".");
  if (MULTI_LABEL.has(last2) && parts.length >= 3) return parts.slice(-3).join(".");
  return last2;
}

function isOwn(host) {
  const h = host.toLowerCase();
  return OWN.some((domain) => h === domain || h.endsWith(`.${domain}`));
}

function isPublicHttpUrl(raw) {
  let url;
  try {
    url = new URL(raw);
  } catch {
    return false;
  }
  if (url.protocol !== "https:" && url.protocol !== "http:") return false;
  if (url.username || url.password) return false;
  const host = url.hostname.toLowerCase();
  if (!host || SKIP_HOSTS.has(host) || host.endsWith(".local") || host.endsWith(".internal")) return false;
  if (isOwn(host)) return false;
  if (/^\d+\.\d+\.\d+\.\d+$/.test(host)) {
    const [a, b] = host.split(".").map(Number);
    if (a === 10 || a === 127 || a === 0 || a >= 224) return false;
    if (a === 169 && b === 254) return false;
    if (a === 172 && b >= 16 && b <= 31) return false;
    if (a === 192 && b === 168) return false;
    if (a === 100 && b >= 64 && b <= 127) return false;
  }
  if (host.includes(":") && (host === "::1" || host.startsWith("fe80") || host.startsWith("fd") || host.startsWith("fc"))) {
    return false;
  }
  return url.protocol === "https:";
}

function freeHost(host) {
  return FREE_HOSTS.some((suffix) => host === suffix || host.endsWith(`.${suffix}`));
}

function spammy(text) {
  return /mint|airdrop|memecoin|presale|100x|stealth launch/i.test(text || "");
}

async function readLimited(res, max, deadline) {
  if (!res.body) return { body: Buffer.alloc(0), complete: true };
  const reader = res.body.getReader();
  const chunks = [];
  let size = 0;
  let complete = false;
  try {
    while (size < max) {
      const remaining = deadline - Date.now();
      if (remaining <= 0) break;
      let timer;
      const result = await Promise.race([
        reader.read(),
        new Promise((_, reject) => {
          timer = setTimeout(() => reject(new Error("body_timeout")), remaining);
        }),
      ]).finally(() => clearTimeout(timer));
      if (result.done) {
        complete = true;
        break;
      }
      chunks.push(Buffer.from(result.value));
      size += result.value.byteLength;
    }
    if (size >= max) complete = true;
  } catch {
    complete = false;
  } finally {
    reader.cancel().catch(() => {});
  }
  return { body: Buffer.concat(chunks).subarray(0, max), complete };
}

async function requestOnce(rawUrl, method, maxBytes = 24000) {
  if (method !== "GET" && method !== "HEAD") throw new Error("refused_method");
  if (!isPublicHttpUrl(rawUrl)) return { status: 0, error: "url_blocked", finalUrl: rawUrl, hops: 0 };
  let url = rawUrl;
  let currentMethod = method;
  let hops = 0;
  for (;;) {
    const deadline = Date.now() + TIMEOUT_MS;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
    let res;
    try {
      if (currentMethod === "HEAD") stats.head += 1;
      else stats.get += 1;
      res = await fetch(url, {
        method: currentMethod,
        redirect: "manual",
        signal: ctrl.signal,
        headers: {
          "user-agent": UA,
          accept: "application/json, application/mcp-server-card+json, application/ai-catalog+json, application/yaml, text/yaml, */*;q=0.1",
        },
      });
      if ([301, 302, 303, 307, 308].includes(res.status) && hops < 3) {
        const loc = res.headers.get("location");
        await readLimited(res, 1024, deadline);
        if (!loc) return shape(res, url, hops, Buffer.alloc(0));
        const next = new URL(loc, url).href;
        if (!isPublicHttpUrl(next)) {
          return { status: res.status, error: "redirect_blocked", finalUrl: url, hops, date: res.headers.get("date") || "", contentType: "", headers: emptyHeaders(), body: Buffer.alloc(0) };
        }
        url = next;
        hops += 1;
        if (res.status === 303) currentMethod = "GET";
        continue;
      }
      if (currentMethod === "HEAD") return shape(res, url, hops, Buffer.alloc(0));
      const read = await readLimited(res, maxBytes, deadline);
      const type = (res.headers.get("content-type") || "").toLowerCase();
      const jsonBody = /json|yaml|text\/plain/.test(type);
      if (res.status === 200 && jsonBody && !read.complete) {
        return { status: 0, error: "body_timeout", finalUrl: url, hops, date: res.headers.get("date") || "", contentType: "", headers: emptyHeaders(), paymentRequired: "", body: Buffer.alloc(0) };
      }
      return shape(res, url, hops, read.body);
    } finally {
      clearTimeout(timer);
    }
  }
}

function emptyHeaders() {
  return { etag: "", acao: "", expose: "", allow: "", wwwAuthenticate: "" };
}

function shape(res, url, hops, body) {
  return {
    status: res.status,
    statusText: res.statusText || "",
    finalUrl: url,
    hops,
    date: res.headers.get("date") || "",
    contentType: (res.headers.get("content-type") || "").split(";")[0].trim().toLowerCase(),
    headers: {
      etag: res.headers.get("etag") || "",
      acao: res.headers.get("access-control-allow-origin") || "",
      expose: res.headers.get("access-control-expose-headers") || "",
      allow: res.headers.get("allow") || "",
      wwwAuthenticate: (res.headers.get("www-authenticate") || "").slice(0, 160),
    },
    paymentRequired: res.headers.get("payment-required") || "",
    body,
  };
}

async function request(url, method = "GET", maxBytes = 24000) {
  try {
    return await requestOnce(url, method, maxBytes);
  } catch (again) {
    const code = again?.cause?.code || again?.name || again?.message || "network_error";
    return { status: 0, error: String(code).slice(0, 180), finalUrl: url, hops: 0, date: "", contentType: "", headers: emptyHeaders(), paymentRequired: "", body: Buffer.alloc(0) };
  }
}

async function pool(items, limit, fn) {
  const out = new Array(items.length);
  let index = 0;
  async function worker() {
    while (index < items.length) {
      const current = index;
      index += 1;
      try {
        out[current] = await fn(items[current], current);
      } catch (error) {
        out[current] = { error: String(error?.message || error).slice(0, 180) };
      }
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, () => worker()));
  return out;
}

function htmlTitle(body) {
  const match = body.toString("utf8").slice(0, 2500).match(/<title>([^<]{1,90})<\/title>/i);
  return match ? oneLine(match[1]) : "";
}

function errorHint(body) {
  const text = body.toString("utf8").slice(0, 4000);
  try {
    const json = JSON.parse(text);
    const msg = json?.error?.message || json?.error || json?.message || json?.detail;
    if (typeof msg === "string") return oneLine(msg).slice(0, 160);
  } catch {
    /* not json */
  }
  return "";
}

function statusPhrase(res) {
  const title = res.contentType.includes("html") ? htmlTitle(res.body) : "";
  const hint = errorHint(res.body);
  const bits = [`HTTP ${res.status}${res.statusText ? ` ${res.statusText}` : ""}`];
  if (res.contentType) bits.push(res.contentType);
  if (res.date) bits.push(`Date ${res.date}`);
  if (title) bits.push(`title "${title}"`);
  if (hint && !title) bits.push(`body "${hint}"`);
  if (res.finalUrl) bits.push(`final ${res.finalUrl}`);
  return bits.join(", ");
}

function decodePayment(value) {
  if (!value) return { encoding: 0, bazaar: -1 };
  const text = value.trim();
  const read = (raw, encoding) => {
    try {
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return { encoding: 0, bazaar: -1 };
      const bazaar = parsed.extensions && Object.prototype.hasOwnProperty.call(parsed.extensions, "bazaar");
      return { encoding, bazaar: bazaar ? 1 : 0 };
    } catch {
      return null;
    }
  };
  if (text.startsWith("{")) return read(text, 2) || { encoding: 0, bazaar: -1 };
  try {
    const decoded = Buffer.from(text, "base64").toString("utf8");
    if (!decoded || decoded.includes("\uFFFD")) return { encoding: 0, bazaar: -1 };
    return read(decoded, 1) || { encoding: 0, bazaar: -1 };
  } catch {
    return { encoding: 0, bazaar: -1 };
  }
}

function exposeListsPayment(expose) {
  return expose.split(",").some((token) => token.trim().toLowerCase() === "payment-required");
}

function cardUrl(remote) {
  const url = new URL(remote);
  url.search = "";
  url.hash = "";
  let path = url.pathname || "/";
  if (path.endsWith("/")) path = path.slice(0, -1);
  if (!path.endsWith("/server-card")) path = `${path}/server-card`;
  url.pathname = path || "/server-card";
  return url.href;
}

function originPath(remote, path) {
  const url = new URL(remote);
  return `${url.origin}${path}`;
}

function endpointUp(res) {
  if (!res || res.status === 0) return false;
  if ([400, 401, 403, 405, 406].includes(res.status)) return true;
  if (res.status === 200 && /event-stream|json|text\/plain/.test(res.contentType)) return true;
  const allow = res.headers?.allow || "";
  if (allow && /post/i.test(allow)) return true;
  return false;
}

function cardFacts(res, label) {
  if (!res || res.status === 0) return null;
  if (res.status === 401 || res.status === 403 || res.status === 429) return null;
  if (res.status === 405) {
    const hint = `${errorHint(res.body)} ${res.headers?.allow || ""}`;
    if (/json-rpc|send mcp|method not allowed|use post|\bpost\b/i.test(hint)) return null;
  }
  if (res.status !== 200) {
    return {
      severity: res.status >= 500 ? 100 : 90,
      detail: `${label} ${statusPhrase(res)}`,
    };
  }
  let json = null;
  try {
    json = JSON.parse(res.body.toString("utf8"));
  } catch {
    json = null;
  }
  if (!json || typeof json !== "object" || Array.isArray(json)) {
    return { severity: 80, detail: `${label} ${statusPhrase(res)} and the body is not a JSON object` };
  }
  const missing = [];
  if (typeof json.$schema !== "string" || json.$schema.length === 0) missing.push("$schema");
  if (typeof json.name !== "string" || json.name.length === 0) missing.push("name");
  if (!Array.isArray(json.remotes) || json.remotes.length === 0) missing.push("remotes");
  if (missing.length) {
    return { severity: 70, detail: `${label} HTTP 200 JSON is missing ${missing.join(", ")} (${res.contentType || "no content-type"}, Date ${res.date || "absent"})` };
  }
  if (res.contentType !== "application/mcp-server-card+json") {
    return {
      severity: 55,
      detail: `${label} HTTP 200 JSON has name and remotes, but Content-Type is ${res.contentType || "missing"} instead of application/mcp-server-card+json (Date ${res.date || "absent"})`,
    };
  }
  const soft = [];
  if (!res.headers.etag) soft.push("no ETag");
  if (res.headers.acao.trim() !== "*") {
    soft.push(`Access-Control-Allow-Origin is ${res.headers.acao ? res.headers.acao : "missing"} instead of *`);
  }
  if (soft.length) {
    return {
      severity: 30,
      detail: `${label} HTTP 200 application/mcp-server-card+json with ${soft.join("; ")} (Date ${res.date || "absent"})`,
    };
  }
  return null;
}

async function getJson(url) {
  const res = await request(url, "GET", 5_000_000);
  if (res.status !== 200) {
    console.log(`json HTTP ${res.status} ${res.error || ""} ${url}`);
    return { res, json: null };
  }
  try {
    return { res, json: JSON.parse(res.body.toString("utf8")) };
  } catch (error) {
    console.log(`json parse failed bytes ${res.body?.length || 0} ${url} ${error.message}`);
    return { res, json: null };
  }
}

async function harvestMcp() {
  const rows = [];
  let cursor = "";
  for (let page = 0; page < 25; page += 1) {
    const base = "https://registry.modelcontextprotocol.io/v0.1/servers?updated_since=2026-12-11T00:00:00Z&version=latest&limit=100";
    const url = cursor ? `${base}&cursor=${encodeURIComponent(cursor)}` : base;
    const { res, json } = await getJson(url);
    if (!json?.servers?.length) {
      console.log(`mcp registry page ${page + 1} stopped at HTTP ${res.status}`);
      break;
    }
    rows.push(...json.servers);
    cursor = json.metadata?.nextCursor || "";
    console.log(`mcp registry page ${page + 1}: ${json.servers.length} rows, total ${rows.length}`);
    if (!cursor) break;
  }
  const byHost = new Map();
  for (const row of rows) {
    const server = row.server || {};
    const official = row._meta?.["io.modelcontextprotocol.registry/official"] || {};
    if (official.status && official.status !== "active") continue;
    const remote = (server.remotes || []).find((item) => item?.url && isPublicHttpUrl(item.url));
    if (!remote) continue;
    let host = "";
    try {
      host = new URL(remote.url).hostname.toLowerCase();
    } catch {
      continue;
    }
    if (host === "mcp.apify.com") continue;
    const website = typeof server.websiteUrl === "string" ? server.websiteUrl : "";
    const repo = server.repository?.url || "";
    let score = 0;
    if (website.startsWith("https://")) score += 4;
    if (repo.includes("github.com/")) score += 3;
    try {
      if (website && registrable(new URL(website).hostname) === registrable(host)) score += 5;
    } catch {
      /* ignore bad website */
    }
    if (freeHost(host)) score -= 3;
    if ((server.description || "").length > 80) score += 1;
    if (spammy(`${server.title || ""} ${server.description || ""}`)) score -= 5;
    const current = byHost.get(host);
    if (!current || score > current.score) {
      byHost.set(host, {
        score,
        host,
        remote: remote.url,
        name: server.title || server.name || host,
        registryName: server.name || "",
        description: server.description || "",
        version: server.version || "",
        website,
        repo,
        updatedAt: official.updatedAt || "",
      });
    }
  }
  return [...byHost.values()].sort((a, b) => b.score - a.score);
}

function harvestX402() {
  const audit = JSON.parse(readFileSync(AUDIT, "utf8"));
  const grouped = new Map();
  for (const row of audit.endpoints || []) {
    if (!isPublicHttpUrl(row.url)) continue;
    const path = new URL(row.url).pathname;
    if (path.includes(":") || path.includes("{")) continue;
    const host = new URL(row.url).hostname.toLowerCase();
    const key = registrable(host);
    const preferFail = row.browser_silent_expose_fail ? 2 : 0;
    const current = grouped.get(key);
    if (!current || preferFail > current.preferFail) {
      grouped.set(key, {
        preferFail,
        vendor: row.vendor || key,
        url: row.url,
        host,
        manifest: row.manifest_url || "",
      });
    }
  }
  return [...grouped.values()];
}

function customerHost(host) {
  const h = String(host || "").toLowerCase();
  if (!h || NOT_A_CUSTOMER.has(h) || isOwn(h)) return false;
  return true;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function gh(args, attempt = 0) {
  try {
    const { stdout } = await execFileAsync("gh", args, { maxBuffer: 8_000_000, timeout: 40000 });
    return { ok: true, stdout };
  } catch (error) {
    const text = String(error.stderr || error.message || error).slice(0, 400);
    const waitMs = text.match(/try again in ([0-9.]+)ms/i);
    const waitS = text.match(/try again in ([0-9.]+)s/i);
    const delay = waitMs ? Number(waitMs[1]) : waitS ? Number(waitS[1]) * 1000 : 0;
    if (delay && delay < 20000 && attempt < 3) {
      await sleep(delay + 400);
      return gh(args, attempt + 1);
    }
    return { ok: false, error: text };
  }
}

async function harvestGithub() {
  const queries = [
    "filename:ai-plugin.json",
    "filename:agent-card.json",
  ];
  const hits = [];
  for (const query of queries) {
    const result = await gh(["search", "code", query, "--limit", "12", "--json", "repository,path,url"]);
    if (!result.ok) {
      console.log(`github search failed: ${query}: ${result.error}`);
      await new Promise((resolve) => setTimeout(resolve, 2000));
      continue;
    }
    let rows = [];
    try {
      rows = JSON.parse(result.stdout);
    } catch {
      rows = [];
    }
    console.log(`github ${query}: ${rows.length}`);
    for (const row of rows) {
      if (row.repository?.isFork || row.repository?.isPrivate) continue;
      const ownerRepo = row.repository?.nameWithOwner || "";
      const blob = row.url || "";
      const match = blob.match(/^https:\/\/github\.com\/([^/]+)\/([^/]+)\/blob\/([^/]+)\/(.+)$/);
      if (!match) continue;
      const raw = `https://raw.githubusercontent.com/${match[1]}/${match[2]}/${match[3]}/${match[4]}`;
      hits.push({
        query,
        ownerRepo,
        repoUrl: row.repository?.url || `https://github.com/${ownerRepo}`,
        path: row.path || match[4],
        raw,
        catalog: /\/plugins\//.test(row.path || "") || /OpenAgents|plugins_agent/i.test(ownerRepo + (row.path || "")),
      });
    }
    await sleep(8000);
  }
  const seen = new Set();
  return hits.filter((hit) => {
    if (seen.has(hit.raw)) return false;
    seen.add(hit.raw);
    return true;
  });
}

async function harvestA2a() {
  const agents = [];
  for (let page = 1; page <= 6; page += 1) {
    const { json } = await getJson(`https://api.a2a-registry.org/public/agents?page=${page}&limit=50`);
    const batch = json?.agents || [];
    console.log(`a2a registry page ${page}: ${batch.length}`);
    agents.push(...batch);
    if (batch.length < 50) break;
  }
  return agents.filter((agent) => agent?.manifestUrl && isPublicHttpUrl(agent.manifestUrl));
}

async function harvest8004() {
  const { json } = await getJson("https://api.8004scan.io/api/v1/agents?limit=12&sort_by=total_feedbacks&sort_order=desc");
  const items = (json?.items || []).filter((item) => item && item.chain_id && item.token_id);
  console.log(`8004scan feedback leaders: ${items.length}`);
  const details = await pool(items, 2, async (item) => {
    await sleep(400);
    const { json: detail } = await getJson(`https://api.8004scan.io/api/v1/agents/${item.chain_id}/${item.token_id}`);
    return detail;
  });
  const urls = [];
  for (const detail of details) {
    if (!detail || typeof detail !== "object") continue;
    const endpoint = detail.a2a_endpoint || detail.services?.a2a?.endpoint || "";
    if (!endpoint || !isPublicHttpUrl(endpoint)) continue;
    urls.push({
      name: detail.name || new URL(endpoint).hostname,
      manifestUrl: endpoint,
      description: detail.description || "",
      owner_org_website: `https://${new URL(endpoint).hostname}`,
      source: "8004scan",
    });
  }
  console.log(`8004scan endpoints: ${urls.length}`);
  return urls;
}

function baseLead(partial) {
  return {
    spammy: false,
    freeHost: false,
    stars: 0,
    website: "",
    repo: "",
    repoFirstParty: false,
    maintainer: "",
    email: "",
    x: "",
    endpointDown: false,
    kind: "",
    probedAt: new Date().toISOString(),
    ...partial,
  };
}

async function probeMcp(candidate) {
  const canonical = cardUrl(candidate.remote);
  const legacy = originPath(candidate.remote, "/.well-known/mcp/server-card.json");
  const [remoteRes, canonicalRes, legacyRes] = await Promise.all([
    request(candidate.remote, "GET"),
    request(canonical, "GET"),
    canonical === legacy ? Promise.resolve(null) : request(legacy, "GET"),
  ]);
  let focusRes = canonicalRes;
  let focusUrl = canonical;
  let problem = canonicalRes && canonicalRes.status !== 0 ? cardFacts(canonicalRes, `GET ${canonical}`) : null;
  if (!problem && legacyRes && legacyRes.status === 404) {
    focusRes = legacyRes;
    focusUrl = legacy;
    problem = cardFacts(legacyRes, `GET ${legacy}`);
  }
  if (!problem || problem.severity < 55 || !focusRes || focusRes.status < 400) return null;
  const up = endpointUp(remoteRes);
  const down = remoteRes.status >= 400 && !up;
  let detail = problem.detail;
  if (up) {
    detail += `. The registered remote GET ${candidate.remote} answered HTTP ${remoteRes.status}${remoteRes.headers.allow ? ` Allow ${remoteRes.headers.allow}` : ""}`;
  } else if (down) {
    detail += `. The registered remote GET ${candidate.remote} answered ${statusPhrase(remoteRes)}`;
  }
  if (legacyRes && legacyRes.status === 200) {
    const legacyOk = !cardFacts(legacyRes, `GET ${legacy}`);
    if (legacyOk) detail += `. GET ${legacy} already returns a usable server card`;
  }
  return baseLead({
    channel: "mcp-discovery",
    project: oneLine(candidate.name).slice(0, 120),
    domain: candidate.host,
    website: candidate.website && isPublicHttpUrl(candidate.website) ? candidate.website : `https://${candidate.host}`,
    repo: candidate.repo || "",
    repoFirstParty: Boolean(candidate.repo),
    severity: down ? Math.max(problem.severity, 100) : problem.severity,
    endpointDown: down,
    kind: down ? "remote_down" : "card",
    failure: oneLine(detail),
    evidence: evidence(focusRes, focusUrl),
    fix: mcpFix({ candidate, canonical, legacy, canonicalRes, legacyRes, remoteRes, down }),
    spammy: spammy(candidate.description),
    freeHost: freeHost(candidate.host),
    blurb: candidate.description || "",
  });
}

function mcpFix({ candidate, canonical, legacy, canonicalRes, legacyRes, down }) {
  const lines = [];
  if (down) {
    lines.push(`Restore GET/POST ${candidate.remote}. A probe on ${remoteDate(canonicalRes)} got HTTP ${canonicalRes.status} on the card and the remote did not accept an agent call.`);
  }
  lines.push(`Serve this document at ${canonical}`);
  if (legacy !== canonical) lines.push(`and at ${legacy}`);
  lines.push("with Content-Type application/mcp-server-card+json, Access-Control-Allow-Origin: *, and an ETag.");
  lines.push("");
  lines.push(JSON.stringify({
    $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
    name: candidate.registryName || candidate.host,
    title: candidate.name,
    version: candidate.version || "1.0.0",
    websiteUrl: candidate.website || `https://${candidate.host}`,
    remotes: [{ type: "streamable-http", url: candidate.remote }],
  }, null, 2));
  if (legacyRes && legacyRes.status === 200 && canonicalRes.status !== 200) {
    lines.push("");
    lines.push(`GET ${legacy} is already HTTP 200. Point ${canonical} at that same JSON.`);
  }
  return lines.join("\n");
}

function remoteDate(res) {
  return res?.date || "the probe";
}

function x402Problem(res) {
  if (!res || res.status === 0) return null;
  if (res.status !== 402) {
    if (res.status === 404 || res.status === 410 || res.status >= 500) {
      return {
        severity: res.status >= 500 ? 100 : 88,
        kind: "route_down",
        parts: [`paid URL returned ${statusPhrase(res)}`],
      };
    }
    return null;
  }
  const bytes = Buffer.byteLength(res.paymentRequired || "");
  const exposed = exposeListsPayment(res.headers.expose || "");
  const acao = (res.headers.acao || "").trim();
  const decoded = decodePayment(res.paymentRequired);
  const parts = [];
  let severity = 0;
  let kind = "cors";
  if (!res.paymentRequired) {
    parts.push("HTTP 402 with no PAYMENT-REQUIRED header");
    severity = 92;
    kind = "missing_header";
  } else if (bytes > 8192) {
    parts.push(`PAYMENT-REQUIRED value is ${bytes} bytes, over 8192`);
    severity = 96;
    kind = "overflow";
  } else if (bytes > 6500) {
    parts.push(`PAYMENT-REQUIRED value is ${bytes} bytes, over the 6500 byte line and at or under 8192`);
    severity = 50;
    kind = "warn_header";
  }
  if (!acao || !exposed) {
    if (!acao) parts.push("Access-Control-Allow-Origin is missing");
    else parts.push(`Access-Control-Allow-Origin is ${acao}`);
    if (!exposed) {
      parts.push(`Access-Control-Expose-Headers is ${res.headers.expose || "missing"} and does not list PAYMENT-REQUIRED`);
    }
    severity = Math.max(severity, 86);
    if (kind === "warn_header") kind = "cors";
  }
  if ((decoded.encoding === 1 || decoded.encoding === 2) && decoded.bazaar === 0) {
    parts.push("decoded payment JSON has no extensions.bazaar");
    severity = Math.max(severity, 84);
    kind = kind === "warn_header" ? "bazaar" : kind;
  }
  if (!parts.length) return null;
  if (kind === "warn_header" && (severity > 50 || parts.length > 1)) {
    /* a hard issue outranks the size warning */
  }
  const onlyWarn = parts.length === 1 && kind === "warn_header";
  return { severity: onlyWarn ? 50 : severity, kind: onlyWarn ? "warn_header" : kind, parts, bytes };
}

async function probeX402(candidate) {
  const res = await request(candidate.url, "GET");
  const problem = x402Problem(res);
  if (!problem || problem.severity < 55 && problem.kind !== "warn_header") return null;
  if (problem.severity < 55) return null;
  const detail = `GET ${candidate.url} -> ${statusPhrase(res)}. ${problem.parts.join(". ")}.`;
  return baseLead({
    channel: "x402-payment",
    project: oneLine(candidate.vendor).slice(0, 120),
    domain: candidate.host,
    website: `https://${candidate.host}`,
    severity: problem.severity,
    kind: problem.kind,
    failure: oneLine(detail),
    evidence: evidence(res, candidate.url),
    fix: x402Fix(candidate, problem),
    freeHost: freeHost(candidate.host),
  });
}

function x402Fix(candidate, problem) {
  const lines = [];
  if (problem.kind === "overflow" || problem.kind === "warn_header") {
    lines.push(`On ${candidate.url} keep HTTP 402 and shrink PAYMENT-REQUIRED to 6500 bytes or fewer before base64. The live value is ${problem.bytes} bytes.`);
  }
  if (problem.kind !== "overflow" && problem.kind !== "warn_header") {
    lines.push(`On ${candidate.url} keep HTTP 402 and send Access-Control-Allow-Origin: *.`);
    if (problem.parts.some((part) => part.includes("does not list"))) {
      lines.push("Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE");
      lines.push("A star in Access-Control-Expose-Headers does not expose PAYMENT-REQUIRED. Name that header.");
    }
  } else if (problem.parts.some((part) => /Allow-Origin|does not list/.test(part))) {
    lines.push("Also send Access-Control-Allow-Origin: * and Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE.");
  }
  if (problem.parts.some((part) => part.includes("bazaar"))) {
    lines.push('Put "bazaar" on extensions in the payment JSON, with info and schema objects, and keep the encoded header inside the byte budget.');
  }
  if (problem.kind === "route_down" || problem.kind === "missing_header") {
    lines.push("Return HTTP 402 with a PAYMENT-REQUIRED header a browser agent can read. Do not return an HTML error page for this route.");
  }
  return lines.join("\n");
}

function parsePlugin(text) {
  try {
    const json = JSON.parse(text);
    if (json && typeof json === "object" && (json.api || json.name_for_human || json.schema_version)) {
      return {
        kind: "plugin",
        name: json.name_for_human || json.name_for_model || "",
        email: typeof json.contact_email === "string" ? json.contact_email : "",
        website: typeof json.legal_info_url === "string" ? json.legal_info_url : "",
        apiUrl: typeof json.api?.url === "string" ? json.api.url : "",
        x: typeof json.contact_twitter === "string" ? json.contact_twitter : (typeof json.twitter === "string" ? json.twitter : ""),
      };
    }
    if (json && (json.openapi || json.swagger || json.paths)) {
      const server = json.servers?.[0]?.url || "";
      const path = Object.keys(json.paths || {}).find((item) => item.startsWith("/") && !item.includes("{")) || "";
      const consequential = JSON.stringify(json).includes("x-openai-isConsequential");
      return { kind: "openapi", name: json.info?.title || "", email: "", website: "", apiUrl: "", server, path, consequential };
    }
  } catch {
    /* yaml or text */
  }
  if (!text.includes("x-openai-isConsequential") && !text.includes("ai-plugin")) return null;
  let server = "";
  let inServers = false;
  let path = "";
  for (const line of text.split(/\r?\n/)) {
    if (/^servers:/.test(line)) {
      inServers = true;
      continue;
    }
    if (inServers && /^\S/.test(line)) inServers = false;
    if (inServers && !server) {
      const match = line.match(/url:\s*['"]?(https:\/\/[^'"\s#]+)/);
      if (match) server = match[1];
    }
    if (!path) {
      const match = line.match(/^  (\/[^:{]+):\s*$/);
      if (match && !match[1].includes("{")) path = match[1];
    }
  }
  return { kind: "yaml", name: "", email: "", website: "", apiUrl: "", server, path, consequential: text.includes("x-openai-isConsequential") };
}

async function probeGithubFile(hit) {
  const file = await request(hit.raw, "GET");
  if (file.status !== 200) return null;
  const parsed = parsePlugin(file.body.toString("utf8"));
  if (!parsed) return null;
  if (hit.path.endsWith("agent-card.json") || hit.query.includes("agent-card")) {
    return probeAgentFile(hit, file, parsed);
  }
  let target = "";
  if (parsed.kind === "plugin" && parsed.apiUrl && isPublicHttpUrl(parsed.apiUrl)) target = parsed.apiUrl;
  else if (parsed.server && isPublicHttpUrl(parsed.server)) {
    const serverUrl = new URL(parsed.server);
    if (serverUrl.pathname && serverUrl.pathname !== "/") target = serverUrl.href;
  }
  if (!target || !customerHost(new URL(target).hostname)) return null;
  const live = await request(target, "GET");
  console.log(`github live ${new URL(target).hostname} HTTP ${live?.status || 0}`);
  if (!live || live.status === 0 || live.status < 400) return null;
  if (live.status === 401 || live.status === 403) return null;
  const host = new URL(live.finalUrl || target).hostname.toLowerCase();
  if (!customerHost(host)) return null;
  const detail = `GET ${target} -> ${statusPhrase(live)}. Source file ${hit.repoUrl} path ${hit.path} names this URL for a ChatGPT action.`;
  return baseLead({
    channel: "chatgpt-sunset",
    project: oneLine(parsed.name || host).slice(0, 120),
    domain: host,
    website: parsed.website && isPublicHttpUrl(parsed.website) ? parsed.website : `https://${host}`,
    repo: hit.catalog ? "" : hit.repoUrl,
    repoFirstParty: !hit.catalog,
    maintainer: hit.catalog ? "" : hit.ownerRepo.split("/")[0],
    email: isPublicEmail(parsed.email) ? parsed.email : "",
    x: publicHandle(parsed.x),
    severity: live.status >= 500 ? 100 : 90,
    kind: "action_url",
    failure: oneLine(detail),
    evidence: evidence(live, target),
    fix: chatgptFix(target, live),
    freeHost: freeHost(host),
    blurb: hit.path,
  });
}

function isPublicEmail(value) {
  return /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i.test(String(value || "")) && !value.endsWith("@example.com");
}

function publicHandle(value) {
  const text = String(value || "").trim();
  if (!text || text.length > 40) return "";
  if (!/^@?[A-Za-z0-9_]{1,15}$/.test(text.replace(/^https:\/\/(x|twitter)\.com\//, ""))) return "";
  return text.startsWith("@") ? text : `@${text.replace(/^https:\/\/(x|twitter)\.com\//, "")}`;
}

function chatgptFix(target, live) {
  return [
    `The ChatGPT action URL ${target} returned HTTP ${live.status} ${live.contentType || ""}.`.trim(),
    "Publish a remote MCP server for the same operations and a server card at /.well-known/mcp/server-card.json.",
    "Content-Type: application/mcp-server-card+json",
    "Access-Control-Allow-Origin: *",
    "Custom GPT actions stop being a reliable front door on Dec 11, 2026. The MCP card is the line agents read next.",
    "Keep the OpenAPI document on an HTTPS URL that returns HTTP 200 application/json, then point the card remotes[].url at the live MCP endpoint.",
  ].join("\n");
}

async function probeAgentFile(hit, file, parsed) {
  let declared = "";
  try {
    const json = JSON.parse(file.body.toString("utf8"));
    declared = typeof json.url === "string" ? json.url : "";
    parsed.name = parsed.name || json.name || "";
  } catch {
    return null;
  }
  if (!declared || !isPublicHttpUrl(declared) || !customerHost(new URL(declared).hostname)) return null;
  const liveUrl = `${new URL(declared).origin}/.well-known/agent-card.json`;
  const live = await request(liveUrl, "GET");
  const problem = agentProblem(live, liveUrl);
  if (!problem) return null;
  const host = new URL(declared).hostname.toLowerCase();
  return baseLead({
    channel: "a2a-erc8004",
    project: oneLine(parsed.name || host).slice(0, 120),
    domain: host,
    website: declared,
    repo: hit.catalog ? "" : hit.repoUrl,
    repoFirstParty: !hit.catalog,
    maintainer: hit.catalog ? "" : hit.ownerRepo.split("/")[0],
    severity: problem.severity,
    kind: "agent_card",
    failure: oneLine(`GET ${liveUrl} -> ${problem.detail}. GitHub ${hit.repoUrl} publishes ${hit.path}.`),
    evidence: evidence(live, liveUrl),
    fix: agentFix(liveUrl, parsed.name || host, declared),
    freeHost: freeHost(host),
  });
}

function agentProblem(res, label) {
  if (!res || res.status === 0) return null;
  if (res.status === 401 || res.status === 403 || res.status === 429) return null;
  if (res.status !== 200) {
    return { severity: res.status >= 500 ? 100 : res.status === 402 ? 92 : 90, detail: `${label} ${statusPhrase(res)}` };
  }
  let json = null;
  try {
    json = JSON.parse(res.body.toString("utf8"));
  } catch {
    json = null;
  }
  if (!json || typeof json !== "object") {
    return { severity: 80, detail: `${statusPhrase(res)} and the body is not a JSON object` };
  }
  const missing = [];
  if (typeof json.name !== "string" || !json.name) missing.push("name");
  const hasUrl = typeof json.url === "string" || (json.supportedInterfaces && typeof json.supportedInterfaces === "object");
  if (!hasUrl) missing.push("url");
  if (!Array.isArray(json.skills)) missing.push("skills");
  if (!missing.length) return null;
  return { severity: 70, detail: `${label} ${statusPhrase(res)} JSON is missing ${missing.join(", ")}` };
}

function agentFix(cardUrlValue, name, site) {
  return [
    `Serve JSON at ${cardUrlValue} with HTTP 200 and Content-Type application/json.`,
    JSON.stringify({
      name,
      url: site,
      version: "1.0.0",
      skills: [{ id: "primary", name: "Primary task", description: "The job this agent completes." }],
      capabilities: { streaming: false },
      defaultInputModes: ["text/plain"],
      defaultOutputModes: ["application/json"],
    }, null, 2),
  ].join("\n");
}

async function probeA2a(agent) {
  const res = await request(agent.manifestUrl, "GET");
  const problem = agentProblem(res, `GET ${agent.manifestUrl}`);
  if (!problem || problem.severity < 55) return null;
  let host = "";
  try {
    host = new URL(res.finalUrl || agent.manifestUrl).hostname.toLowerCase();
  } catch {
    return null;
  }
  if (!customerHost(host)) return null;
  const name = agent.displayName || agent.name || host;
  const description = agent.description || "";
  return baseLead({
    channel: "a2a-erc8004",
    project: oneLine(name).slice(0, 120),
    domain: host,
    website: agent.owner_org_website && isPublicHttpUrl(agent.owner_org_website)
      ? agent.owner_org_website
      : `https://${host}`,
    severity: problem.severity,
    kind: res.status === 402 ? "payment_wall" : "agent_card",
    failure: oneLine(problem.detail),
    evidence: evidence(res, agent.manifestUrl),
    fix: res.status === 402
      ? `GET ${agent.manifestUrl} returned HTTP 402, so other agents cannot read the card. Serve that URL as HTTP 200 JSON. Put payment on the task call.\n${agentFix(agent.manifestUrl, oneLine(name), `https://${host}`)}`
      : agentFix(agent.manifestUrl, oneLine(name), `https://${host}`),
    spammy: spammy(description),
    freeHost: freeHost(host),
    blurb: description,
  });
}

function evidence(res, url) {
  return {
    method: "GET",
    url,
    final_url: res?.finalUrl || url,
    http_status: res?.status || 0,
    content_type: res?.contentType || "",
    response_date: res?.date || "",
    probed_at: new Date().toISOString(),
  };
}

function skuFor(lead) {
  if (lead.channel === "x402-payment") return "$499";
  if (lead.kind === "payment_wall") return "$499";
  if (lead.channel === "chatgpt-sunset") return "$349";
  if (lead.channel === "mcp-discovery") {
    if (lead.endpointDown) return "$349";
    if (lead.severity <= 40) return "$149";
    return "$249";
  }
  if (lead.severity >= 100) return "$349";
  if (lead.severity >= 90) return "$249";
  return "$149";
}

function valueScore(lead) {
  let score = lead.severity;
  if (lead.channel === "x402-payment" || lead.kind === "payment_wall") score += 36;
  if (lead.website) score += 8;
  if (lead.repoFirstParty && lead.repo) score += 8;
  if (lead.email) score += 8;
  if (lead.stars) score += Math.min(lead.stars, 80) / 20;
  if (lead.endpointDown) score += 12;
  if (lead.sku === "$499") score += 18;
  if (lead.sku === "$349") score += 10;
  if (lead.sku === "$249") score += 4;
  if (lead.freeHost) score -= 12;
  if (lead.spammy) score -= 45;
  if (lead.severity < 55) score -= 30;
  return score;
}

function messageFor(lead) {
  const offer = OFFERS[lead.sku];
  const who = lead.project || lead.domain;
  const url = lead.evidence.url;
  const first = {
    "x402-payment": lead.kind === "overflow"
      ? `${who} can keep paid agent calls working by shrinking the PAYMENT-REQUIRED header on ${url} to 6500 bytes or fewer.`
      : lead.kind === "route_down" || lead.kind === "missing_header"
        ? `${who} can take paid agent calls on ${url} by answering HTTP 402 with a PAYMENT-REQUIRED header a browser can read.`
        : lead.failure.includes("does not list PAYMENT-REQUIRED")
          ? `${who} can let a browser agent read the payment terms on ${url} by sending Access-Control-Allow-Origin: * and Access-Control-Expose-Headers: PAYMENT-REQUIRED.`
          : `${who} can let a browser agent read the payment terms on ${url} by sending Access-Control-Allow-Origin: *.`,
    "chatgpt-sunset": `${who} can keep this action callable by publishing a remote MCP server and a server card, and by making ${url} return HTTP 200.`,
    "mcp-discovery": lead.endpointDown
      ? `${who} can take agent calls again by restoring ${lead.domain} and publishing the server card at the URL below.`
      : `${who} can be discovered by agents with one JSON document at ${url}: HTTP 200, Content-Type application/mcp-server-card+json, Access-Control-Allow-Origin: *.`,
    "a2a-erc8004": lead.kind === "payment_wall"
      ? `${who} can be discovered if ${url} returns the agent card as HTTP 200 JSON. That URL currently returns HTTP 402, so agents cannot read the card.`
      : `${who} can be called by other agents once ${url} returns HTTP 200 JSON with name, url, and skills.`,
  }[lead.channel];
  return [
    first,
    "",
    `I requested it today. ${lead.failure}`,
    "",
    `SameDayDesk will ship that fix for ${lead.sku} (${offer.name}). It works or we keep fixing it.`,
    `Order: ${offer.url}`,
    "contact@samedaydesk.com",
  ].join("\n");
}

async function addStars(leads) {
  const repos = [...new Set(leads.filter((lead) => lead.repoFirstParty && lead.repo.includes("github.com/")).map((lead) => lead.repo))];
  const info = new Map();
  await pool(repos.slice(0, 80), 5, async (repoUrl) => {
    const match = repoUrl.match(/github\.com\/([^/]+)\/([^/#]+)/);
    if (!match) return null;
    const result = await gh(["api", `repos/${match[1]}/${match[2]}`, "--jq", "{stars:.stargazers_count,login:.owner.login,homepage:.homepage,email:.owner.email}"]);
    if (!result.ok) return null;
    try {
      info.set(repoUrl.replace(/\.git$/, ""), JSON.parse(result.stdout));
    } catch {
      /* ignore */
    }
    return null;
  });
  for (const lead of leads) {
    const found = info.get(lead.repo);
    if (!found) continue;
    lead.stars = Number(found.stars) || 0;
    if (!lead.maintainer && found.login) lead.maintainer = found.login;
    if (!lead.email && isPublicEmail(found.email)) lead.email = found.email;
    if (found.homepage && isPublicHttpUrl(found.homepage) && (!lead.website || freeHost(new URL(lead.website).hostname))) {
      lead.website = found.homepage;
    }
  }
}

function dedupe(leads) {
  const best = new Map();
  for (const lead of leads) {
    const key = registrable(lead.domain);
    const current = best.get(key);
    if (!current || valueScore(lead) > valueScore(current)) best.set(key, lead);
  }
  return [...best.values()];
}

function selectTop(leads) {
  const quota = {
    "x402-payment": 20,
    "chatgpt-sunset": 8,
    "a2a-erc8004": 6,
    "mcp-discovery": 24,
  };
  const sorted = [...leads].sort((a, b) => valueScore(b) - valueScore(a));
  const picked = [];
  const seen = new Set();
  for (const channel of Object.keys(quota)) {
    const rows = sorted.filter((lead) => lead.channel === channel);
    for (const lead of rows) {
      if (picked.filter((item) => item.channel === channel).length >= quota[channel]) break;
      const key = registrable(lead.domain);
      if (seen.has(key)) continue;
      seen.add(key);
      picked.push(lead);
    }
  }
  for (const lead of sorted) {
    if (picked.length >= 50) break;
    const key = registrable(lead.domain);
    if (seen.has(key)) continue;
    seen.add(key);
    picked.push(lead);
  }
  return picked.slice(0, 50);
}

function contacts(lead) {
  const out = {};
  if (lead.repoFirstParty && lead.repo) {
    out.github_repo = lead.repo;
    out.github_issues = `${lead.repo.replace(/\/$/, "")}/issues`;
  }
  if (lead.maintainer) out.maintainer = lead.maintainer;
  if (lead.website) out.website = lead.website;
  if (lead.email) out.email = lead.email;
  if (lead.x) out.x = lead.x;
  return out;
}

function toRecord(lead, rank) {
  return {
    rank,
    project_name: lead.project,
    domain_or_repo: lead.repoFirstParty && lead.repo ? `${lead.domain} (${lead.repo.replace("https://github.com/", "")})` : lead.domain,
    channel_category: lead.channel,
    observed_live_failure: lead.failure,
    contact_surfaces: contacts(lead),
    recommended_samedaydesk_sku: lead.sku,
    bespoke_fix_snippet: publicSafe(lead.fix),
    draft_outreach_message: publicSafe(lead.draft),
    evidence: lead.evidence,
    value_score: Math.round(valueScore(lead) * 10) / 10,
  };
}

function markdown(records, generatedAt) {
  const counts = records.reduce((acc, row) => {
    acc[row.channel_category] = (acc[row.channel_category] || 0) + 1;
    return acc;
  }, {});
  const header = [
    "# Top 50 outbound leads",
    "",
    `Generated ${generatedAt}. Every failure below was observed with a read-only GET on that date. Nothing was emailed, posted, or submitted.`,
    "",
    "posted: false",
    "pr_submitted: false",
    "",
    `Counts: ChatGPT action ${counts["chatgpt-sunset"] || 0}, MCP discovery ${counts["mcp-discovery"] || 0}, x402 payment ${counts["x402-payment"] || 0}, agent card ${counts["a2a-erc8004"] || 0}.`,
    "",
    "| Rank | Project | Channel | Domain | Live failure | Offer | Contact |",
    "| --- | --- | --- | --- | --- | --- | --- |",
  ];
  const labels = {
    "chatgpt-sunset": "ChatGPT action",
    "mcp-discovery": "MCP discovery",
    "x402-payment": "x402 payment",
    "a2a-erc8004": "Agent card",
  };
  const rows = records.map((row) => {
    const contact = row.contact_surfaces.email
      || row.contact_surfaces.github_issues
      || row.contact_surfaces.website
      || "";
    const cells = [
      row.rank,
      row.project_name,
      labels[row.channel_category] || row.channel_category,
      row.domain_or_repo,
      row.observed_live_failure,
      `${row.recommended_samedaydesk_sku} ${OFFERS[row.recommended_samedaydesk_sku].name}`,
      contact,
    ].map((cell) => oneLine(cell).replace(/\|/g, "/").slice(0, 220));
    return `| ${cells.join(" | ")} |`;
  });
  const drafts = records.slice(0, 15).flatMap((row) => [
    "",
    `## ${row.rank}. ${row.project_name}`,
    "",
    `- Domain: ${row.domain_or_repo}`,
    `- Offer: ${row.recommended_samedaydesk_sku} ${OFFERS[row.recommended_samedaydesk_sku].name}`,
    `- Order: ${OFFERS[row.recommended_samedaydesk_sku].url}`,
    `- Observed: ${row.observed_live_failure}`,
    "",
    "### Ready to send",
    "",
    row.draft_outreach_message,
    "",
    "### Patch",
    "",
    "```",
    row.bespoke_fix_snippet,
    "```",
  ]);
  return [...header, ...rows, "", "# Top 15 ready-to-send drafts", ...drafts, ""].join("\n");
}

function assertClean(records) {
  if (records.length !== 50) throw new Error(`expected 50 records, got ${records.length}`);
  const banned = ["\u2014", "\u2013", "SEP-2127", "Jakub", "Neomorphic", "OG-1", "codename"];
  const skus = new Set(Object.keys(OFFERS));
  const domains = new Set();
  for (const row of records) {
    for (const key of ["rank", "project_name", "domain_or_repo", "channel_category", "observed_live_failure", "contact_surfaces", "recommended_samedaydesk_sku", "bespoke_fix_snippet", "draft_outreach_message"]) {
      if (row[key] === undefined || row[key] === "") throw new Error(`missing ${key} on rank ${row.rank}`);
    }
    if (!skus.has(row.recommended_samedaydesk_sku)) throw new Error(`bad sku ${row.recommended_samedaydesk_sku}`);
    if (!/HTTP \d{3}/.test(row.observed_live_failure)) throw new Error(`failure missing HTTP status on rank ${row.rank}`);
    if (!row.evidence || row.evidence.http_status < 400) throw new Error(`evidence status ${row.evidence?.http_status} on rank ${row.rank}`);
    const blob = `${row.observed_live_failure}\n${row.bespoke_fix_snippet}\n${row.draft_outreach_message}`;
    for (const token of banned) {
      if (blob.includes(token)) throw new Error(`banned token ${token} on rank ${row.rank}`);
    }
    if (/\$49(?!\d)/.test(blob)) throw new Error(`banned price on rank ${row.rank}`);
    const key = registrable(row.domain_or_repo.split(" ")[0]);
    if (domains.has(key)) throw new Error(`duplicate domain ${key}`);
    domains.add(key);
  }
}

async function main() {
  console.log("harvest start");
  const [mcp, x402, githubHits, a2a, scan8004] = await Promise.all([
    harvestMcp(),
    Promise.resolve(harvestX402()),
    harvestGithub(),
    harvestA2a(),
    harvest8004(),
  ]);
  console.log(`candidates mcp ${mcp.length}, x402 ${x402.length}, github ${githubHits.length}, a2a ${a2a.length}, 8004 ${scan8004.length}`);

  const leads = [];
  const mcpRanked = mcp.filter((row) => row.score >= 1).concat(mcp.filter((row) => row.score < 1));
  for (let offset = 0; offset < mcpRanked.length && offset < 200; offset += 25) {
    const hard = dedupe(leads.filter((lead) => lead.channel === "mcp-discovery" && lead.severity >= 55));
    if (hard.length >= 36) break;
    const batch = mcpRanked.slice(offset, offset + 25);
    console.log(`probe mcp ${offset + 1}-${offset + batch.length}`);
    const found = (await pool(batch, CONCURRENCY, probeMcp)).filter(Boolean);
    leads.push(...found);
    console.log(`mcp batch kept ${found.length}, running ${leads.filter((lead) => lead.channel === "mcp-discovery").length}`);
  }

  console.log(`probe x402 ${x402.length}`);
  leads.push(...(await pool(x402, CONCURRENCY, probeX402)).filter(Boolean));

  console.log(`probe github files ${githubHits.length}`);
  leads.push(...(await pool(githubHits, 5, probeGithubFile)).filter(Boolean));

  const a2aQueue = [...a2a.map((agent) => ({ ...agent, source: "a2a-registry" })), ...scan8004]
    .filter((agent) => !spammy(`${agent.displayName || ""} ${agent.description || ""} ${agent.name || ""}`) || agent.is_verified || agent.isVerified);
  for (let offset = 0; offset < a2aQueue.length && offset < 180; offset += 20) {
    const hard = dedupe(leads.filter((lead) => lead.channel === "a2a-erc8004" && lead.severity >= 55));
    if (hard.length >= 24) break;
    const batch = a2aQueue.slice(offset, offset + 20);
    console.log(`probe a2a ${offset + 1}-${offset + batch.length}`);
    const found = await pool(batch, CONCURRENCY, probeA2a);
    leads.push(...found.filter(Boolean));
  }

  const viable = dedupe(leads.filter((lead) => lead && lead.severity >= 55 && lead.evidence?.http_status >= 400));
  const byChannel = viable.reduce((acc, lead) => {
    acc[lead.channel] = (acc[lead.channel] || 0) + 1;
    return acc;
  }, {});
  console.log(`viable before stars ${viable.length} ${JSON.stringify(byChannel)}`);
  await addStars(viable);
  for (const lead of viable) {
    lead.sku = skuFor(lead);
    lead.draft = messageFor(lead);
  }
  const selected = selectTop(viable.filter((lead) => lead.severity >= 55));
  if (selected.length < 50) {
    throw new Error(`only ${selected.length} verified failures; refusing to pad`);
  }
  const generatedAt = new Date().toISOString();
  const records = selected.map((lead, index) => toRecord(lead, index + 1));
  assertClean(records);
  const payload = {
    posted: false,
    pr_submitted: false,
    generated_at: generatedAt,
    probe: {
      methods: ["GET"],
      head_supported: true,
      user_agent: UA,
      requests: { ...stats },
    },
    counts: records.reduce((acc, row) => {
      acc[row.channel_category] = (acc[row.channel_category] || 0) + 1;
      return acc;
    }, {}),
    targets: records,
  };
  const jsonPath = join(HERE, "top50-targets.json");
  const mdPath = join(HERE, "top50-targets.md");
  writeFileSync(jsonPath, `${JSON.stringify(payload, null, 2)}\n`);
  writeFileSync(mdPath, markdown(records, generatedAt));
  console.log(`wrote ${records.length} leads, GET ${stats.get}, HEAD ${stats.head}`);
  console.log(records.slice(0, 5).map((row) => `${row.rank} ${row.project_name} ${row.recommended_samedaydesk_sku} ${row.domain_or_repo}`).join("\n"));
}

const isDirect = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isDirect) {
  main().catch((error) => {
    console.error(error);
    process.exit(1);
  });
}
