// SPDX-License-Identifier: MIT

import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { hashCard, hashHost, stableStringify } from "../src/anonymize.mjs";
import { PULSE_METHODS, hostRecord, probeDocument, probeHost } from "../src/host-probe.mjs";
import { WINDOW_END, WINDOW_START, walkA2aRegistry, walkMcpRegistry } from "../src/registry-walk.mjs";
import { packageRoot, writeChecksums } from "./verify.mjs";

const HOST_CONCURRENCY = 24;
const MIN_ATTEMPTED = 250;
const A2A_NEWEST = 24;
const HARD_STOP_MS = 200000;

function log(message) {
  process.stderr.write(`${message}\n`);
}

async function pool(items, concurrency, shouldStop, worker) {
  const results = new Array(items.length);
  let cursor = 0;
  async function run() {
    for (;;) {
      if (cursor >= items.length) return;
      if (shouldStop(cursor)) return;
      const index = cursor;
      cursor += 1;
      results[index] = await worker(items[index]);
    }
  }
  const width = Math.min(concurrency, items.length);
  await Promise.all(Array.from({ length: width }, () => run()));
  return results;
}

function countOutcomes(records, outcomes) {
  const counts = Object.fromEntries(outcomes.map((name) => [name, 0]));
  for (const record of records) {
    if (record && counts[record.outcome] != null) counts[record.outcome] += 1;
  }
  return counts;
}

export async function runPulse(options = {}) {
  const started = Date.now();
  const root = options.root || packageRoot();
  const hardStop = started + (options.hardStopMs || HARD_STOP_MS);
  log("walk_mcp");
  const mcp = await walkMcpRegistry(options.mcp || {});
  if (mcp.truncated) throw new Error("mcp_walk_truncated");
  log(`mcp_versions ${mcp.versions} hosts ${mcp.hosts.length} pages ${mcp.pages}`);
  if (mcp.hosts.length < MIN_ATTEMPTED) throw new Error("distinct_https_hosts_below_250");
  log("walk_a2a");
  const a2a = await walkA2aRegistry(options.a2a || {});
  log(`a2a_total ${a2a.registryTotal} walked ${a2a.agentsWalked} https_cards ${a2a.manifests.length}`);
  const newest = a2a.manifests.slice(0, A2A_NEWEST);
  if (newest.length < 20) throw new Error("a2a_newest_below_20");

  const probeOptions = {
    timeoutMs: options.timeoutMs || 2200,
    dnsTimeoutMs: options.dnsTimeoutMs || 1200,
  };
  const safeProbe = async (fn) => {
    try {
      return await fn();
    } catch {
      return {
        outcome: "connect_failed",
        catalog: "absent",
        canonical_200: 0,
        legacy_200: 0,
        server_card_spec_version: 0,
        initialize_ok: 0,
        tools_list_ok: 0,
        all_readonly_hint: 0,
        agent_card_200: 0,
        registration_200: 0,
        json_200: 0,
      };
    }
  };
  log("probe_a2a");
  const a2aProbed = await pool(newest, 8, () => false, (item) => safeProbe(() => probeDocument(item.manifest, probeOptions)));
  log("probe_mcp");
  const hostProbed = await pool(
    mcp.hosts,
    HOST_CONCURRENCY,
    (cursor) => cursor >= MIN_ATTEMPTED && Date.now() > hardStop,
    (item) => safeProbe(() => probeHost(item.remote, probeOptions)),
  );

  const hosts = mcp.hosts.map((item, index) => hostRecord(
    hashHost(item.origin),
    item.collapsed,
    hostProbed[index],
  )).sort((left, right) => left.host_hash.localeCompare(right.host_hash));

  const outcomeNames = ["checked", "not_attempted", "ssrf_blocked", "dns_unresolved", "tls_failed", "timeout", "connect_failed"];
  const outcomeCounts = countOutcomes(hosts, outcomeNames);
  const attempted = hosts.length - outcomeCounts.not_attempted;
  const unreachable = outcomeCounts.ssrf_blocked + outcomeCounts.dns_unresolved + outcomeCounts.tls_failed
    + outcomeCounts.timeout + outcomeCounts.connect_failed;
  const adoption = {
    ai_catalog_json_found: 0,
    ai_catalog_spec_0_9: 0,
    ai_catalog_spec_1_0: 0,
    ai_catalog_spec_other: 0,
    server_card_canonical_200: 0,
    server_card_legacy_200: 0,
    server_card_has_spec_version: 0,
    mcp_initialize_ok: 0,
    mcp_tools_list_ok: 0,
    mcp_all_readonly_hint_present: 0,
    a2a_agent_card_200: 0,
    erc8004_registration_200: 0,
  };
  for (const host of hosts) {
    if (host.outcome === "not_attempted") continue;
    if (host.catalog === "0_9") adoption.ai_catalog_spec_0_9 += 1;
    else if (host.catalog === "1_0") adoption.ai_catalog_spec_1_0 += 1;
    else if (host.catalog === "other") adoption.ai_catalog_spec_other += 1;
    if (host.catalog !== "absent") adoption.ai_catalog_json_found += 1;
    adoption.server_card_canonical_200 += host.canonical_200;
    adoption.server_card_legacy_200 += host.legacy_200;
    adoption.server_card_has_spec_version += host.server_card_spec_version;
    adoption.mcp_initialize_ok += host.initialize_ok;
    adoption.mcp_tools_list_ok += host.tools_list_ok;
    adoption.mcp_all_readonly_hint_present += host.all_readonly_hint;
    adoption.a2a_agent_card_200 += host.agent_card_200;
    adoption.erc8004_registration_200 += host.registration_200;
  }

  const cards = newest.map((item, index) => {
    const probed = a2aProbed[index];
    const outcome = probed && probed.outcome ? probed.outcome : "timeout";
    const card200 = probed && probed.json_200 === 1 && outcome === "checked" ? 1 : 0;
    return {
      card_hash: hashCard(item.manifest),
      created_on_dec11: item.createdOnDec11,
      outcome,
      card_200: card200,
    };
  }).sort((left, right) => left.card_hash.localeCompare(right.card_hash));
  const cardCounts = countOutcomes(cards, ["checked", "ssrf_blocked", "dns_unresolved", "tls_failed", "timeout", "connect_failed"]);
  const newestUnreachable = cardCounts.ssrf_blocked + cardCounts.dns_unresolved + cardCounts.tls_failed
    + cardCounts.timeout + cardCounts.connect_failed;

  const wall = Date.now() - started;
  const pulse = {
    schema: "neomorphic-mcp-registry-pulse-v1",
    window_start: WINDOW_START,
    window_end: WINDOW_END,
    generated_at: new Date().toISOString(),
    wall_clock_ms: wall,
    methods: PULSE_METHODS,
    funnel: {
      mcp_registry_versions_dec11: mcp.versions,
      mcp_registry_pages: mcp.pages,
      updated_on_dec11: mcp.updated,
      https_remotes: mcp.httpsRemotes,
      template_placeholder_skipped: mcp.templatePlaceholderSkipped,
      query_strings_dropped: mcp.queryStringsDropped,
      remotes_collapsed: mcp.remotesCollapsed,
      distinct_https_hosts: hosts.length,
      attempted,
      not_attempted: outcomeCounts.not_attempted,
      checked: outcomeCounts.checked,
      unreachable,
      ssrf_blocked: outcomeCounts.ssrf_blocked,
      dns_unresolved: outcomeCounts.dns_unresolved,
      tls_failed: outcomeCounts.tls_failed,
      timeout: outcomeCounts.timeout,
      connect_failed: outcomeCounts.connect_failed,
      probes_per_origin: 1,
    },
    adoption,
    a2a: {
      registry_total: a2a.registryTotal,
      agents_walked: a2a.agentsWalked,
      pages: a2a.pages,
      created_on_dec11: a2a.createdOnDec11,
      newest_attempted: cards.length,
      newest_checked: cardCounts.checked,
      newest_unreachable: newestUnreachable,
      card_200: cards.reduce((sum, card) => sum + card.card_200, 0),
      newest: cards,
    },
    hosts,
  };
  if (wall > 240000) throw new Error(`wall_clock_exceeded ${wall}`);
  if (attempted < MIN_ATTEMPTED) throw new Error(`attempted_below_250 ${attempted}`);
  await mkdir(join(root, "data"), { recursive: true });
  await writeFile(join(root, "data", "dec11-mcp-registry-pulse.json"), stableStringify(pulse));
  await writeChecksums(root);
  log(`sealed attempted ${attempted} wall_ms ${wall}`);
  return {
    ok: true,
    wall_clock_ms: wall,
    mcp_registry_versions_dec11: mcp.versions,
    distinct_https_hosts: hosts.length,
    attempted,
    checked: outcomeCounts.checked,
    unreachable,
    not_attempted: outcomeCounts.not_attempted,
    a2a_newest_attempted: cards.length,
    a2a_registry_total: a2a.registryTotal,
  };
}

async function main() {
  try {
    const result = await runPulse();
    process.stdout.write(`${JSON.stringify(result)}\n`);
    process.exit(0);
  } catch (error) {
    process.stderr.write(`${error instanceof Error ? error.message : "pulse_failed"}\n`);
    process.exit(1);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}

export { packageRoot };
