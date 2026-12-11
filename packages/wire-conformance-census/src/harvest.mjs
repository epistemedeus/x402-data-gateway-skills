// SPDX-License-Identifier: MIT
// Polite collectors for public MCP remotes, x402 discovery resources, and MPP services.

import { probeHeaders } from "./probe.mjs";

export const MCP_REGISTRY = "https://registry.modelcontextprotocol.io/v0.1/servers";
export const BAZAAR_RESOURCES = "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources";
export const MPP_SERVICES = "https://mpp.dev/api/services";

export const KNOWN_ORIGINS = [
  "https://agents.samedaydesk.com",
  "https://api.neomorphic.io",
  "https://ein.llc",
  "https://neomorphic.io",
  "https://samedaydesk.com",
];

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export function normalizeHttps(raw) {
  if (typeof raw !== "string" || raw.length === 0 || raw.length > 2000) return "";
  if (/[\u0000-\u001F\u007F\\]/.test(raw)) return "";
  let url;
  try {
    url = new URL(raw);
  } catch {
    return "";
  }
  if (url.protocol !== "https:" || url.username || url.password) return "";
  url.hash = "";
  url.search = "";
  if (!url.pathname) url.pathname = "/";
  return url.origin + url.pathname;
}

export function mcpRemotesFromPage(page) {
  const found = [];
  const rows = Array.isArray(page?.servers) ? page.servers : [];
  for (const row of rows) {
    const remotes = row?.server?.remotes;
    if (!Array.isArray(remotes)) continue;
    for (const remote of remotes) {
      const type = String(remote?.type || "");
      if (type !== "streamable-http" && type !== "sse") continue;
      const url = normalizeHttps(remote?.url);
      if (url) found.push(url);
    }
  }
  return found;
}

export function bazaarUrlsFromPage(page) {
  const found = [];
  const items = Array.isArray(page?.items) ? page.items : [];
  for (const item of items) {
    const url = normalizeHttps(typeof item?.resource === "string" ? item.resource : "");
    if (url) found.push(url);
  }
  return found;
}

export function mppRoutesFromDocument(doc) {
  const routes = [];
  const services = Array.isArray(doc?.services) ? doc.services : [];
  for (const service of services) {
    const base = normalizeHttps(service?.serviceUrl) || normalizeHttps(service?.url);
    if (!base) continue;
    const endpoints = Array.isArray(service?.endpoints) ? service.endpoints : [];
    const getEndpoint = endpoints.find((endpoint) => {
      const method = String(endpoint?.method || "GET").toUpperCase();
      const path = endpoint?.path;
      return method === "GET" && typeof path === "string" && path.startsWith("/") && !path.includes("?") && !path.includes("@") && !path.includes("\\");
    });
    const url = new URL(base);
    if (getEndpoint) url.pathname = getEndpoint.path;
    url.search = "";
    url.hash = "";
    routes.push(url.origin + url.pathname);
  }
  return { services: services.length, routes };
}

export function capByHost(urls, cap) {
  const counts = new Map();
  const kept = [];
  for (const url of urls) {
    const host = new URL(url).host;
    const seen = counts.get(host) || 0;
    if (seen >= cap) continue;
    counts.set(host, seen + 1);
    kept.push(url);
  }
  return kept;
}

export function dedupe(urls) {
  const seen = new Set();
  const out = [];
  for (const url of urls) {
    if (seen.has(url)) continue;
    seen.add(url);
    out.push(url);
  }
  return out;
}

async function registryGet(fetcher, url) {
  let current = url;
  for (let hop = 0; hop < 3; hop += 1) {
    const response = await fetcher(current, {
      headers: probeHeaders({ Accept: "application/json" }),
      redirect: "manual",
      signal: AbortSignal.timeout(20000),
    });
    if (response.status >= 300 && response.status < 400) {
      const location = response.headers.get("location");
      if (!location) throw new Error(`redirect_${response.status}`);
      const next = new URL(location, current);
      const prior = new URL(current);
      if (next.protocol !== "https:" || next.hostname !== prior.hostname) throw new Error("redirect_rejected");
      current = next.href;
      continue;
    }
    if (!response.ok) throw new Error(`http_${response.status}`);
    return response.json();
  }
  throw new Error("redirect_limit");
}

async function mapPool(items, limit, fn) {
  const out = new Array(items.length);
  let index = 0;
  const workers = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (index < items.length) {
      const current = index;
      index += 1;
      out[current] = await fn(items[current], current);
    }
  });
  await Promise.all(workers);
  return out;
}

export async function harvest(options = {}) {
  const fetcher = options.fetchImpl || globalThis.fetch;
  const mcpTarget = options.mcpTarget || 1200;
  const bazaarTarget = options.bazaarTarget || 800;
  const sources = {
    mcp_registry: { pages: 0, rows_seen: 0, remote_endpoints: 0 },
    bazaar: { reported_total: 0, pages_fetched: 0, items_seen: 0, unique_endpoints: 0 },
    mpp: { reported_services: 0, service_routes: 0 },
    known_a2a: { origins: KNOWN_ORIGINS.length },
  };
  const mcpUrls = [];
  const mcpSeen = new Set();
  let cursor = "";
  for (let page = 0; page < 30 && mcpSeen.size < mcpTarget + 400; page += 1) {
    const url = new URL(MCP_REGISTRY);
    url.searchParams.set("version", "latest");
    url.searchParams.set("limit", "100");
    if (cursor) url.searchParams.set("cursor", cursor);
    const doc = await registryGet(fetcher, url.href);
    const rows = Array.isArray(doc?.servers) ? doc.servers.length : 0;
    sources.mcp_registry.pages += 1;
    sources.mcp_registry.rows_seen += rows;
    for (const remote of mcpRemotesFromPage(doc)) {
      if (mcpSeen.has(remote)) continue;
      mcpSeen.add(remote);
      mcpUrls.push(remote);
    }
    const next = typeof doc?.metadata?.nextCursor === "string" ? doc.metadata.nextCursor : "";
    if (!next || next === cursor) break;
    cursor = next;
    await sleep(options.pageDelayMs ?? 20);
  }
  sources.mcp_registry.remote_endpoints = mcpUrls.length;

  const firstUrl = new URL(BAZAAR_RESOURCES);
  firstUrl.searchParams.set("limit", "20");
  firstUrl.searchParams.set("offset", "0");
  const first = await registryGet(fetcher, firstUrl.href);
  const reportedTotal = Number(first?.pagination?.total) || 0;
  const pageLimit = Number(first?.pagination?.limit) || 20;
  sources.bazaar.reported_total = reportedTotal;
  const offsets = new Set([0]);
  const earlyStop = Math.min(reportedTotal, 2000);
  for (let offset = pageLimit; offset < earlyStop; offset += pageLimit) offsets.add(offset);
  const stride = Math.max(pageLimit, Math.floor(reportedTotal / 50 / pageLimit) * pageLimit);
  for (let offset = 0; offset < reportedTotal; offset += stride) offsets.add(offset);
  const offsetList = [...offsets].sort((a, b) => a - b).slice(0, 140);
  const pages = await mapPool(offsetList, 4, async (offset) => {
    if (offset === 0) return first;
    const url = new URL(BAZAAR_RESOURCES);
    url.searchParams.set("limit", "20");
    url.searchParams.set("offset", String(offset));
    try {
      const doc = await registryGet(fetcher, url.href);
      if (Number(doc?.pagination?.offset) !== offset) return null;
      return doc;
    } catch {
      return null;
    }
  });
  const bazaarUrls = [];
  const bazaarSeen = new Set();
  for (const page of pages) {
    if (!page) continue;
    sources.bazaar.pages_fetched += 1;
    const urls = bazaarUrlsFromPage(page);
    sources.bazaar.items_seen += urls.length;
    for (const url of urls) {
      if (bazaarSeen.has(url)) continue;
      bazaarSeen.add(url);
      bazaarUrls.push(url);
    }
  }
  sources.bazaar.unique_endpoints = bazaarUrls.length;

  const mppDoc = await registryGet(fetcher, MPP_SERVICES);
  const mpp = mppRoutesFromDocument(mppDoc);
  sources.mpp.reported_services = mpp.services;
  sources.mpp.service_routes = dedupe(mpp.routes).length;

  let mcpCap = 3;
  let mcpKept = capByHost(mcpUrls, mcpCap);
  while (mcpKept.length < mcpTarget && mcpCap < 25) {
    mcpCap += 1;
    mcpKept = capByHost(mcpUrls, mcpCap);
    if (mcpKept.length === mcpUrls.length) break;
  }
  mcpKept = mcpKept.slice(0, Math.max(mcpTarget, 1000));

  let bazaarCap = 4;
  let bazaarKept = capByHost(bazaarUrls, bazaarCap);
  while (bazaarKept.length < bazaarTarget && bazaarCap < 30) {
    bazaarCap += 1;
    bazaarKept = capByHost(bazaarUrls, bazaarCap);
    if (bazaarKept.length === bazaarUrls.length) break;
  }
  bazaarKept = bazaarKept.slice(0, bazaarTarget);

  return {
    mcp: mcpKept,
    bazaar: bazaarKept,
    mpp: dedupe(mpp.routes),
    knownOrigins: KNOWN_ORIGINS.map((origin) => normalizeHttps(origin)).filter(Boolean),
    sources,
  };
}

export function agentCardUrl(origin) {
  const url = new URL(origin);
  url.pathname = "/.well-known/agent-card.json";
  url.search = "";
  url.hash = "";
  return url.origin + url.pathname;
}
