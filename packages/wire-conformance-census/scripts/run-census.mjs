#!/usr/bin/env node
// SPDX-License-Identifier: MIT
import { mkdir, rename, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { assertNoSensitiveValues, hashTarget, stableStringify } from "../src/anonymize.mjs";
import { buildFixBundles } from "../src/fix-bundle.mjs";
import { agentCardUrl, harvest } from "../src/harvest.mjs";
import { probeAll, probeHeaders, summarize } from "../src/probe.mjs";
import { cachedLookup } from "../src/ssrf.mjs";
import { buildChecksums, verifyPackage } from "./verify.mjs";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const DATA = join(ROOT, "data");

function buildTargets(collected) {
  const targets = [];
  const seen = new Set();
  const add = (url, protocol) => {
    const key = `${protocol} ${url}`;
    if (!url || seen.has(key)) return;
    seen.add(key);
    targets.push({ url, protocol });
  };
  for (const url of collected.mcp) add(url, "mcp");
  for (const url of collected.bazaar) add(url, "x402");
  for (const url of collected.mpp) add(url, "mpp");
  const origins = [];
  const originSeen = new Set();
  const known = new Set(collected.knownOrigins.map((url) => new URL(url).origin));
  for (const url of [...collected.mcp, ...collected.bazaar, ...collected.mpp, ...collected.knownOrigins]) {
    const origin = new URL(url).origin;
    if (originSeen.has(origin)) continue;
    originSeen.add(origin);
    origins.push(origin);
  }
  let checked = 0;
  for (const origin of origins) {
    if (checked >= 400 && !known.has(origin)) continue;
    add(agentCardUrl(origin), "a2a");
    checked += 1;
  }
  return { targets, originsSeen: origins.length, originsChecked: checked };
}

function percent(part, whole) {
  if (!whole) return null;
  return Math.round((part * 1000) / whole) / 10;
}

function buildIndex(census, predecessor) {
  const x402 = census.by_protocol.x402 || {};
  const mcp = census.by_protocol.mcp || {};
  const http402 = x402.http_402 || 0;
  const ready = x402.pass || 0;
  return {
    schema: "neomorphic.lab.conformance-index.v1",
    artifact: "2026-12-11-v5-candidate",
    index_date: "2026-12-11",
    generated_at: census.generated_at,
    finished_at: census.finished_at,
    title: "Live public agent protocol conformance index",
    predecessor: {
      http_status: predecessor.http_status,
      artifact: predecessor.artifact,
      targets: predecessor.targets,
    },
    funnel: census.funnel,
    bazaar_header_ready: {
      http_402: http402,
      ready,
      not_ready: Math.max(0, http402 - ready),
      percent: percent(ready, http402),
    },
    sep2127_adoption: {
      mcp_targets: mcp.targets || 0,
      mcp_http: mcp.http_responded || 0,
      canonical_ok: mcp.server_card_ok || 0,
      canonical_status_200: mcp.server_card_status_200 || 0,
      canonical_media_ok: mcp.server_card_media_ok || 0,
      canonical_schema_ok: mcp.server_card_schema_ok || 0,
      canonical_etag: mcp.server_card_etag || 0,
      canonical_acao_star: mcp.server_card_acao_star || 0,
      catalog_ok: mcp.catalog_ok || 0,
      catalog_status_200: mcp.catalog_status_200 || 0,
      catalog_media_ok: mcp.catalog_media_ok || 0,
      legacy_status_200: mcp.legacy_status_200 || 0,
      initialize_ok: mcp.initialize_ok || 0,
      protocol_match: mcp.protocol_match || 0,
    },
    mcp_readonly_hint_coverage: {
      endpoints_with_tools_list: mcp.tools_list_ok || 0,
      tools: mcp.tools || 0,
      tools_with_hint: mcp.tools_with_hint || 0,
      tools_missing_hint: mcp.tools_missing_hint || 0,
      percent_tools_with_hint: percent(mcp.tools_with_hint || 0, mcp.tools || 0),
    },
    by_protocol: census.by_protocol,
    by_failure_code: census.by_failure_code,
    entries: census.targets.map((target) => ({
      target_hash: target.target_hash,
      protocol: target.protocol,
      verdict: target.verdict,
      failure_codes: target.failure_codes,
    })),
  };
}

function predecessorTargetCount(doc) {
  const candidates = [
    Array.isArray(doc?.entries) ? doc.entries.length : undefined,
    Array.isArray(doc?.results) ? doc.results.length : undefined,
    doc?.totals?.measured,
    doc?.counts?.targets,
    doc?.delta?.afterTargets,
  ];
  for (const value of candidates) {
    if (Number.isInteger(value) && value >= 0) return value;
  }
  return 0;
}

async function readPredecessor() {
  try {
    const response = await fetch("https://api.neomorphic.io/api/lab/v1/conformance-index", {
      headers: probeHeaders({ Accept: "application/json" }),
      redirect: "manual",
      signal: AbortSignal.timeout(8000),
    });
    const doc = await response.json();
    const artifact = typeof doc.artifact === "string" && /^[0-9]{4}-[0-9]{2}-[0-9]{2}-v[0-9]+$/.test(doc.artifact)
      ? doc.artifact
      : "";
    return { http_status: response.status, artifact, targets: predecessorTargetCount(doc) };
  } catch {
    return { http_status: 0, artifact: "", targets: 0 };
  }
}

async function writeJson(rel, value, mode) {
  assertNoSensitiveValues(value, mode);
  const text = stableStringify(value);
  assertNoSensitiveValues(JSON.parse(text), mode);
  const full = join(ROOT, rel);
  await mkdir(dirname(full), { recursive: true });
  const temp = `${full}.tmp`;
  await writeFile(temp, text);
  await rename(temp, full);
}

async function sealOnly() {
  const sums = await buildChecksums(ROOT);
  await writeJson("SHA256SUMS.json", sums, "census");
  const result = await verifyPackage(ROOT);
  console.log(JSON.stringify({ sealed: true, ...result }));
}

async function main() {
  if (process.argv.includes("--seal-only")) {
    await sealOnly();
    return;
  }
  const started = new Date();
  const predecessor = await readPredecessor();
  const collected = await harvest({
    mcpTarget: 1200,
    bazaarTarget: 800,
  });
  const built = buildTargets(collected);
  collected.sources.known_a2a.origins_seen = built.originsSeen;
  collected.sources.known_a2a.origins_checked = built.originsChecked;
  console.error(JSON.stringify({ phase: "harvested", sources: collected.sources, targets: built.targets.length }));
  const lookup = cachedLookup();
  const probed = await probeAll(built.targets, {
    concurrency: 24,
    timeoutMs: 6000,
    deadlineMs: 420000,
    lookup,
    onProgress: (count) => {
      console.error(JSON.stringify({ phase: "probe", completed: count }));
    },
  });
  const summary = summarize(probed.results, built.targets.length);
  const finished = new Date();
  const targets = probed.results.map((result) => ({
    target_hash: hashTarget(result.url),
    protocol: result.protocol,
    status_code: result.statusCode,
    verdict: result.verdict,
    failure_codes: [...result.failureCodes].sort(),
    metrics: result.metrics,
  })).sort((a, b) => a.protocol.localeCompare(b.protocol) || a.target_hash.localeCompare(b.target_hash) || a.status_code - b.status_code);
  const census = {
    schema: "neomorphic.wire.census.v1",
    generated_at: started.toISOString(),
    finished_at: finished.toISOString(),
    run: {
      concurrency: 24,
      timeout_ms: 6000,
      max_body_bytes: 131072,
      max_redirects: 2,
      deadline_ms: 420000,
    },
    funnel: summary.funnel,
    sources: collected.sources,
    by_protocol: summary.byProtocol,
    by_failure_code: summary.byFailure,
    targets,
  };
  const bundles = buildFixBundles(summary.byFailure);
  bundles.generated_at = finished.toISOString();
  const index = buildIndex(census, predecessor);
  await writeJson("data/dec11-live-census.json", census, "census");
  await writeJson("data/conformance-index-v5-candidate.json", index, "census");
  await writeJson("data/fix-bundles.json", bundles, "patches");
  const sums = await buildChecksums(ROOT);
  await writeJson("SHA256SUMS.json", sums, "census");
  const verified = await verifyPackage(ROOT);
  console.log(JSON.stringify({
    ok: true,
    elapsed_ms: finished.getTime() - started.getTime(),
    funnel: census.funnel,
    by_failure_code: census.by_failure_code,
    predecessor,
    verified,
  }));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((error) => {
    console.error(error instanceof Error ? error.message : "census_failed");
    process.exitCode = 1;
  });
}
