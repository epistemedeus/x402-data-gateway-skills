// SPDX-License-Identifier: MIT
// Paginated read-only walks of the public MCP registry and the public A2A registry.
// One origin is kept. Template placeholders are counted and skipped.

import { requestPublic } from "./host-probe.mjs";

export const UPDATED_SINCE = "2026-12-11T00:00:00Z";
export const WINDOW_START = "2026-12-11T00:00:00.000Z";
export const WINDOW_END = "2026-12-12T00:00:00.000Z";
export const MCP_REGISTRY = "https://registry.modelcontextprotocol.io/v0.1/servers";
export const A2A_REGISTRY = "https://api.a2a-registry.org/public/agents";

const WINDOW_START_MS = Date.parse(WINDOW_START);
const WINDOW_END_MS = Date.parse(WINDOW_END);

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function createdOnDec11(value, startMs = WINDOW_START_MS, endMs = WINDOW_END_MS) {
  let ms = NaN;
  if (typeof value === "number" && Number.isFinite(value)) {
    ms = value > 1e12 ? value : value * 1000;
  } else if (typeof value === "string" && value.trim()) {
    ms = Date.parse(value);
  }
  if (!Number.isFinite(ms)) return 0;
  return ms >= startMs && ms < endMs ? 1 : 0;
}

export function httpsRemote(raw) {
  if (typeof raw !== "string" || /[{}]/.test(raw)) return null;
  let url;
  try {
    url = new URL(raw);
  } catch {
    return null;
  }
  if (url.protocol !== "https:") return null;
  if (/[{}]/.test(url.hostname)) return null;
  const query = url.search.length > 0;
  url.username = "";
  url.password = "";
  url.search = "";
  url.hash = "";
  return { origin: url.origin, href: url.href, query };
}

export function collectMcpRemotes(rows) {
  const hosts = new Map();
  let httpsRemotes = 0;
  let templatePlaceholderSkipped = 0;
  let queryStringsDropped = 0;
  for (const row of Array.isArray(rows) ? rows : []) {
    const server = row && row.server ? row.server : row;
    const remotes = server && Array.isArray(server.remotes) ? server.remotes : [];
    for (const remote of remotes) {
      if (!remote || remote.type !== "streamable-http" || typeof remote.url !== "string") continue;
      if (/[{}]/.test(remote.url)) {
        templatePlaceholderSkipped += 1;
        continue;
      }
      const parsed = httpsRemote(remote.url);
      if (!parsed) continue;
      httpsRemotes += 1;
      if (parsed.query) queryStringsDropped += 1;
      const existing = hosts.get(parsed.origin);
      if (existing) {
        existing.collapsed += 1;
      } else {
        hosts.set(parsed.origin, {
          origin: parsed.origin,
          remote: parsed.href,
          collapsed: 0,
        });
      }
    }
  }
  return {
    hosts: [...hosts.values()],
    httpsRemotes,
    templatePlaceholderSkipped,
    queryStringsDropped,
  };
}

export function mergeHosts(into, extra) {
  for (const host of extra) {
    const existing = into.get(host.origin);
    if (existing) {
      existing.collapsed += 1 + host.collapsed;
    } else {
      into.set(host.origin, { origin: host.origin, remote: host.remote, collapsed: host.collapsed });
    }
  }
  return into;
}

function decodeJson(response) {
  const text = response.body.toString("utf8");
  return JSON.parse(text);
}

async function getJson(url, options, attempts = 3) {
  let last = new Error("registry_request_failed");
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try {
      const response = await requestPublic(url, {
        method: "GET",
        timeoutMs: options.timeoutMs || 20000,
        maxBody: options.maxBody || 8000000,
        allowLoopbackForTests: options.allowLoopbackForTests === true,
        lookup: options.lookup,
      });
      if (response.statusCode === 200) return decodeJson(response);
      last = new Error(`registry_status_${response.statusCode}`);
      if (response.statusCode !== 429 && response.statusCode < 500) throw last;
    } catch (error) {
      last = error;
      if (error && error.name === "SsrfError") throw error;
    }
    if (attempt + 1 < attempts) await delay(400 * (attempt + 1));
  }
  throw last;
}

function updatedOnDec11(row) {
  const meta = row && row._meta && row._meta["io.modelcontextprotocol.registry/official"];
  const stamp = meta && (meta.updatedAt || meta.publishedAt);
  return createdOnDec11(stamp);
}

export async function walkMcpRegistry(options = {}) {
  const limit = options.limit || 100;
  const maxPages = options.maxPages || 40;
  const hosts = new Map();
  const seenCursors = new Set();
  let cursor = "";
  let versions = 0;
  let updated = 0;
  let pages = 0;
  let httpsRemotes = 0;
  let templatePlaceholderSkipped = 0;
  let queryStringsDropped = 0;
  while (pages < maxPages) {
    const url = new URL(MCP_REGISTRY);
    url.searchParams.set("updated_since", options.updatedSince || UPDATED_SINCE);
    url.searchParams.set("version", "latest");
    url.searchParams.set("limit", String(limit));
    if (cursor) url.searchParams.set("cursor", cursor);
    const page = await getJson(url, options);
    const rows = Array.isArray(page.servers) ? page.servers : [];
    pages += 1;
    versions += rows.length;
    for (const row of rows) updated += updatedOnDec11(row);
    const collected = collectMcpRemotes(rows);
    httpsRemotes += collected.httpsRemotes;
    templatePlaceholderSkipped += collected.templatePlaceholderSkipped;
    queryStringsDropped += collected.queryStringsDropped;
    mergeHosts(hosts, collected.hosts);
    const next = page.metadata && typeof page.metadata.nextCursor === "string"
      ? page.metadata.nextCursor
      : "";
    if (!next || rows.length === 0) {
      return finish(hosts, {
        versions, updated, pages, httpsRemotes, templatePlaceholderSkipped, queryStringsDropped, truncated: false,
      });
    }
    if (seenCursors.has(next)) {
      return finish(hosts, {
        versions, updated, pages, httpsRemotes, templatePlaceholderSkipped, queryStringsDropped, truncated: true,
      });
    }
    seenCursors.add(next);
    cursor = next;
    if (rows.length < limit) {
      return finish(hosts, {
        versions, updated, pages, httpsRemotes, templatePlaceholderSkipped, queryStringsDropped, truncated: false,
      });
    }
  }
  return finish(hosts, {
    versions, updated, pages, httpsRemotes, templatePlaceholderSkipped, queryStringsDropped, truncated: true,
  });
}

function finish(hosts, stats) {
  const list = [...hosts.values()];
  const remotesCollapsed = list.reduce((sum, host) => sum + host.collapsed, 0);
  return { ...stats, remotesCollapsed, hosts: list };
}

export function httpsManifest(raw) {
  if (typeof raw !== "string" || /[{}]/.test(raw)) return "";
  let url;
  try {
    url = new URL(raw);
  } catch {
    return "";
  }
  if (url.protocol !== "https:" || url.username || url.password) return "";
  if (/[{}]/.test(url.hostname)) return "";
  url.search = "";
  url.hash = "";
  return url.href;
}

export async function walkA2aRegistry(options = {}) {
  const limit = options.limit || 50;
  const maxPages = options.maxPages || 6;
  const minHttps = options.minHttps || 24;
  const manifests = [];
  const seen = new Set();
  let registryTotal = 0;
  let agentsWalked = 0;
  let created = 0;
  let pages = 0;
  for (let page = 1; page <= maxPages; page += 1) {
    const url = new URL(A2A_REGISTRY);
    url.searchParams.set("limit", String(limit));
    url.searchParams.set("page", String(page));
    const body = await getJson(url, options);
    const agents = Array.isArray(body.agents) ? body.agents : [];
    pages += 1;
    if (Number.isInteger(body.total) && body.total >= 0) registryTotal = body.total;
    for (const agent of agents) {
      agentsWalked += 1;
      const flag = createdOnDec11(agent && agent.createdAt);
      created += flag;
      const manifest = httpsManifest(agent && agent.manifestUrl);
      if (manifest && !seen.has(manifest)) {
        seen.add(manifest);
        manifests.push({ manifest, createdOnDec11: flag });
      }
    }
    if (agents.length < limit) break;
    const last = agents[agents.length - 1];
    if (manifests.length >= minHttps && createdOnDec11(last && last.createdAt) === 0) break;
  }
  if (!registryTotal) registryTotal = agentsWalked;
  return {
    registryTotal,
    agentsWalked,
    pages,
    createdOnDec11: created,
    manifests,
  };
}
