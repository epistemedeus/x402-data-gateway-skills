// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { realpathSync } from "node:fs";
import { assertAnonymized, sha256Host } from "../src/anonymize.mjs";
import { probeHeaders, scanRemote } from "../src/scanner-preflight.mjs";
import { computeFunnel, validate, writeSeal } from "./verify.mjs";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const CODE_IDS = [
  "chatgpt_bidi_or_control_char",
  "chatgpt_command_mcp_detected",
  "chatgpt_scanner_unreachable",
  "chatgpt_oauth_review_gap",
  "chatgpt_predispatch_safety_block",
  "sep2127_reader",
];

export function createHarvest() {
  return {
    hosts: new Map(),
    versions_seen: 0,
    https_remotes_seen: 0,
    remotes_collapsed: 0,
    template_placeholder_skipped: 0,
    non_https_skipped: 0,
    command_mcp_definitions_seen: 0,
    registry_pages: 0,
  };
}

function transportOf(item) {
  if (!item || typeof item !== "object") return "";
  if (typeof item.transport === "string") return item.transport;
  if (typeof item.type === "string") return item.type;
  if (typeof item.transport?.type === "string") return item.transport.type;
  return "";
}

function hasStdio(server) {
  const items = [...(server?.packages || []), ...(server?.remotes || [])];
  return items.some((item) => transportOf(item).toLowerCase() === "stdio");
}

export function collectRegistryServers(servers, harvest = createHarvest()) {
  for (const row of servers || []) {
    const server = row?.server || row;
    if (!server || typeof server !== "object") continue;
    harvest.versions_seen += 1;
    if (hasStdio(server)) harvest.command_mcp_definitions_seen += 1;
    for (const remote of server.remotes || []) {
      const raw = String(remote?.url || "");
      let parsed;
      try {
        parsed = new URL(raw);
      } catch {
        harvest.non_https_skipped += 1;
        continue;
      }
      if (parsed.protocol !== "https:") {
        harvest.non_https_skipped += 1;
        continue;
      }
      const host = parsed.hostname.toLowerCase().replace(/\.$/, "");
      if (!host || raw.includes("{") || raw.includes("}") || host.includes("{") || host.includes("}") || host.includes("%7b")) {
        harvest.template_placeholder_skipped += 1;
        continue;
      }
      harvest.https_remotes_seen += 1;
      const prev = harvest.hosts.get(host);
      if (prev) {
        prev.remotes += 1;
        harvest.remotes_collapsed += 1;
      } else {
        harvest.hosts.set(host, { host, remotes: 1, url: parsed.toString() });
      }
    }
  }
  return harvest;
}

async function fetchRegistryPage(cursor) {
  const url = new URL("https://registry.modelcontextprotocol.io/v0.1/servers");
  url.searchParams.set("updated_since", "2026-12-11T00:00:00Z");
  url.searchParams.set("version", "latest");
  url.searchParams.set("limit", "100");
  if (cursor) url.searchParams.set("cursor", cursor);
  const response = await fetch(url, {
    redirect: "manual",
    signal: AbortSignal.timeout(20000),
    headers: probeHeaders({ accept: "application/json" }),
  });
  if (response.status !== 200) {
    const error = new Error("registry_http");
    error.code = `registry_http_${response.status}`;
    throw error;
  }
  return response.json();
}

function emptyRow(host, outcome) {
  return {
    target_hash: sha256Host(host),
    outcome,
    http_status: null,
    initialize_ok: false,
    tools_list_ok: false,
    tool_count: 0,
    cors_ok: false,
    oauth_review_gap: false,
    catalog_spec_version: null,
    server_card_present: false,
    server_card_has_spec_version: false,
    safety_block: false,
    codes: outcome === "not_attempted" ? [] : ["chatgpt_scanner_unreachable"],
  };
}

function rowFrom(scan) {
  return {
    target_hash: scan.target_hash,
    outcome: scan.outcome,
    http_status: scan.http_status ?? null,
    initialize_ok: Boolean(scan.initialize_ok),
    tools_list_ok: Boolean(scan.tools_list_ok),
    tool_count: scan.tool_count || 0,
    cors_ok: Boolean(scan.cors_ok),
    oauth_review_gap: Boolean(scan.oauth_review_gap),
    catalog_spec_version: scan.catalog_spec_version ?? null,
    server_card_present: Boolean(scan.server_card_present),
    server_card_has_spec_version: Boolean(scan.server_card_has_spec_version),
    safety_block: Boolean(scan.safety_block),
    codes: [...new Set((scan.findings || []).map((item) => item.code))].sort(),
  };
}

async function mapPool(items, limit, worker) {
  const results = new Array(items.length);
  let cursor = 0;
  async function run() {
    while (cursor < items.length) {
      const index = cursor;
      cursor += 1;
      results[index] = await worker(items[index], index);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, () => run()));
  return results;
}

export async function runBenchmark() {
  const started = Date.now();
  const harvest = createHarvest();
  let cursor = "";
  while (harvest.hosts.size < 150 && harvest.registry_pages < 30) {
    const page = await fetchRegistryPage(cursor);
    harvest.registry_pages += 1;
    collectRegistryServers(page.servers || [], harvest);
    cursor = page.metadata?.nextCursor || "";
    if (!cursor) break;
  }
  if (harvest.hosts.size < 150) {
    const error = new Error("harvest_short");
    error.code = "harvest_short";
    throw error;
  }
  const all = [...harvest.hosts.values()];
  const attemptTarget = Math.min(all.length, 120);
  const deadline = started + 165000;
  const probed = await mapPool(all, 20, async (entry, index) => {
    if (index >= attemptTarget || Date.now() >= deadline) return emptyRow(entry.host, "not_attempted");
    const scan = await scanRemote(entry.url, {
      timeoutMs: 3000,
      supplementalTimeoutMs: 1500,
      dnsTimeoutMs: 2000,
      deadline: Math.min(deadline, Date.now() + 8000),
    });
    return rowFrom(scan);
  });
  const hosts = probed.sort((a, b) => (a.target_hash < b.target_hash ? -1 : a.target_hash > b.target_hash ? 1 : 0));
  const funnel = computeFunnel(hosts);
  const finished = Date.now();
  const wall = finished - started;
  if (funnel.attempted < 100) {
    const error = new Error("attempt_short");
    error.code = "attempt_short";
    throw error;
  }
  if (wall > 180000) {
    const error = new Error("wall_clock");
    error.code = "wall_clock";
    throw error;
  }
  const codeCounts = Object.fromEntries(CODE_IDS.map((code) => [code, hosts.filter((row) => row.codes.includes(code)).length]));
  const doc = {
    kind: "dec11-chatgpt-preflight-benchmark",
    window_start: "2026-12-11T00:00:00Z",
    started_at: new Date(started).toISOString(),
    finished_at: new Date(finished).toISOString(),
    wall_clock_ms: wall,
    read_only: true,
    post_methods: ["initialize", "tools/list"],
    probe_methods: ["GET", "HEAD", "OPTIONS", "POST"],
    inventory: {
      registry_pages: harvest.registry_pages,
      versions_seen: harvest.versions_seen,
      https_remotes_seen: harvest.https_remotes_seen,
      remotes_collapsed: harvest.remotes_collapsed,
      template_placeholder_skipped: harvest.template_placeholder_skipped,
      non_https_skipped: harvest.non_https_skipped,
      command_mcp_definitions_seen: harvest.command_mcp_definitions_seen,
    },
    funnel,
    code_counts: codeCounts,
    catalog_spec_0_9: hosts.filter((row) => row.catalog_spec_version === "0.9").length,
    catalog_spec_1_0: hosts.filter((row) => row.catalog_spec_version === "1.0").length,
    catalog_spec_other: hosts.filter((row) => row.catalog_spec_version === "other").length,
    initialize_ok: hosts.filter((row) => row.initialize_ok).length,
    tools_list_ok: hosts.filter((row) => row.tools_list_ok).length,
    hosts,
  };
  assertAnonymized(doc);
  const schema = JSON.parse(readFileSync(join(ROOT, "schema/benchmark.schema.json"), "utf8"));
  const errors = validate(schema, doc);
  if (errors.length) {
    const error = new Error(`benchmark_schema ${errors.slice(0, 8).join("; ")}`);
    error.code = "benchmark_schema";
    throw error;
  }
  writeFileSync(join(ROOT, "data/dec11-chatgpt-preflight-benchmark.json"), `${JSON.stringify(doc, null, 2)}\n`);
  await writeSeal(ROOT);
  return {
    harvested: funnel.harvested,
    attempted: funnel.attempted,
    not_attempted: funnel.not_attempted,
    checked: funnel.checked,
    unreachable: funnel.unreachable,
    wall_clock_ms: wall,
    code_counts: codeCounts,
    catalog_spec_0_9: doc.catalog_spec_0_9,
    catalog_spec_1_0: doc.catalog_spec_1_0,
    catalog_spec_other: doc.catalog_spec_other,
    initialize_ok: doc.initialize_ok,
    tools_list_ok: doc.tools_list_ok,
  };
}

function isDirectRun() {
  const entry = process.argv[1];
  if (!entry) return false;
  try {
    return import.meta.url === pathToFileURL(realpathSync(entry)).href;
  } catch {
    return false;
  }
}

if (isDirectRun()) {
  runBenchmark().then((summary) => {
    process.stdout.write(`${JSON.stringify(summary)}\n`);
  }).catch((error) => {
    process.stderr.write(`${String(error.code || error.message || "benchmark_failed").replace(/https?:\/\/\S+/g, "[url]")}\n`);
    process.exit(1);
  });
}
