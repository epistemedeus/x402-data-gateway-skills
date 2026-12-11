// SPDX-License-Identifier: MIT
// Read-only harvest of the public ERC-8004 agent index. GET and HEAD only here.
// Agent probes go through validateWire, which may POST MCP initialize and tools/list.

import { createHash } from "node:crypto";
import { assertBenchmarkClean, canonicalJson, hashAgent, hashTarget, hashText, stableStringify } from "./anonymize.mjs";
import { keccak256 } from "./keccak256.mjs";
import { CHECKS, PROTOCOL_MAX } from "./score.mjs";
import { classifyNetError, pinnedRequest, validateWire, zeroScore } from "./validate.mjs";

const STATS_URL = "https://8004scan.io/api/v1/public/stats";
const LIST_URL = "https://8004scan.io/api/v1/agents";
const TARGET_HTTPS = 110;
const MIN_HTTPS = 100;
const MAX_ROWS = 500;
const PAGE_LIMIT = 50;

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function integer(value, label) {
  if (!Number.isInteger(value)) throw new Error(`bad_integer_${label}`);
  return value;
}

async function pacedGet(url) {
  const started = Date.now();
  const response = await pinnedRequest(url, { method: "GET", timeoutMs: 20000, maxBytes: 262144 });
  const elapsed = Date.now() - started;
  if (elapsed < 400) await delay(400 - elapsed);
  return response;
}

function candidateUrls(agent) {
  const urls = [];
  const raw = agent && agent.raw_metadata && agent.raw_metadata.offchain_uri;
  if (typeof raw === "string" && raw.trim()) urls.push(raw.trim());
  if (agent && typeof agent.agent_url === "string" && agent.agent_url.trim()) urls.push(agent.agent_url.trim());
  if (agent && typeof agent.a2a_endpoint === "string" && agent.a2a_endpoint.trim()) urls.push(agent.a2a_endpoint.trim());
  const services = agent && agent.services;
  if (services && typeof services === "object") {
    for (const value of Object.values(services)) {
      if (typeof value === "string" && value.trim()) urls.push(value.trim());
      else if (value && typeof value.endpoint === "string" && value.endpoint.trim()) urls.push(value.endpoint.trim());
    }
  }
  return urls;
}

function firstHttps(urls) {
  for (const value of urls) {
    try {
      const url = new URL(value);
      if (url.protocol === "https:") return url.href;
    } catch {
      // Keep scanning.
    }
  }
  return "";
}

function hostOf(href) {
  return new URL(href).host.toLowerCase();
}

function blankRow(agentHash, outcome, extra = {}) {
  const zeros = zeroScore();
  return {
    agent_hash: agentHash,
    target_hash: extra.target_hash || null,
    outcome,
    skip_reason: extra.skip_reason || null,
    score: outcome === "not_attempted" ? null : 0,
    latency_ms: extra.latency_ms || 0,
    failure_codes: [],
    protocols: zeros.protocols,
    earned: zeros.earned,
  };
}

function hostGate(max) {
  const active = new Map();
  const waiters = new Map();
  return async function run(host, fn) {
    while ((active.get(host) || 0) >= max) {
      await new Promise((resolve) => {
        const queue = waiters.get(host) || [];
        queue.push(resolve);
        waiters.set(host, queue);
      });
    }
    active.set(host, (active.get(host) || 0) + 1);
    try {
      return await fn();
    } finally {
      active.set(host, active.get(host) - 1);
      const next = (waiters.get(host) || []).shift();
      if (next) next();
    }
  };
}

async function mapPool(items, limit, worker) {
  const out = new Array(items.length);
  let cursor = 0;
  async function run() {
    while (cursor < items.length) {
      const index = cursor;
      cursor += 1;
      out[index] = await worker(items[index], index);
    }
  }
  const width = Math.min(limit, items.length);
  if (width > 0) await Promise.all(Array.from({ length: width }, () => run()));
  return out;
}

function percentile(values, percent) {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((left, right) => left - right);
  const index = Math.min(sorted.length - 1, Math.max(0, Math.ceil((percent / 100) * sorted.length) - 1));
  return sorted[index];
}

function summarize(agents, source, started) {
  const funnel = {
    harvested: agents.length,
    not_attempted: 0,
    attempted: 0,
    checked: 0,
    unreachable: 0,
    ssrf_blocked: 0,
    dns_unresolved: 0,
    tls_failed: 0,
    timeout: 0,
    connect_failed: 0,
    non_http_uri: 0,
    https_probes: 0,
  };
  const failure = {};
  const protocol = {};
  for (const name of Object.keys(PROTOCOL_MAX)) protocol[name] = { points_sum: 0, full: 0 };
  let scoreSum = 0;
  const checkedScores = [];
  const latencies = [];
  for (const agent of agents) {
    funnel[agent.outcome] += 1;
    if (agent.outcome !== "not_attempted") latencies.push(agent.latency_ms);
    if (agent.outcome !== "checked") continue;
    scoreSum += agent.score;
    checkedScores.push(agent.score);
    for (const code of agent.failure_codes) failure[code] = (failure[code] || 0) + 1;
    for (const name of Object.keys(PROTOCOL_MAX)) {
      protocol[name].points_sum += agent.protocols[name];
      if (agent.protocols[name] === PROTOCOL_MAX[name]) protocol[name].full += 1;
    }
  }
  funnel.unreachable = funnel.ssrf_blocked + funnel.dns_unresolved + funnel.tls_failed
    + funnel.timeout + funnel.connect_failed + funnel.non_http_uri;
  funnel.attempted = funnel.checked + funnel.unreachable;
  funnel.https_probes = funnel.attempted - funnel.non_http_uri;
  const checked = funnel.checked;
  const mins = CHECKS.map((check, index) => {
    let earned = 0;
    if (checked > 0) {
      earned = agents.filter((agent) => agent.outcome === "checked")
        .reduce((min, agent) => Math.min(min, agent.earned[index]), check.max);
    }
    return { id: check.id, max: check.max, earned, pass: checked > 0 && earned === check.max };
  });
  const protocolMins = {};
  for (const name of Object.keys(PROTOCOL_MAX)) {
    protocolMins[name] = checked === 0 ? 0 : agents.filter((agent) => agent.outcome === "checked")
      .reduce((min, agent) => Math.min(min, agent.protocols[name]), PROTOCOL_MAX[name]);
  }
  const receipt = {
    schema: "neomorphic.erc8004.wire-validation.v1",
    tag: "wire-conformance-v1",
    score: checked === 0 ? 0 : Math.round(scoreSum / checked),
    target_hash: hashText(`neomorphic-erc8004-benchmark-v1:${source.stats_sha256}:${funnel.https_probes}`),
    checks: mins,
    failure_codes: Object.keys(failure).sort(),
    protocols: protocolMins,
  };
  return { funnel, failure, protocol, scoreSum, latencies, receipt, checkedScores };
}

export async function runBenchmark(options = {}) {
  const started = Date.now();
  const deadline = started + (options.deadlineMs ?? 270000);
  const statsResponse = await pacedGet(STATS_URL);
  if (statsResponse.status !== 200) throw new Error("stats_status");
  const statsJson = JSON.parse(statsResponse.body.toString("utf8"));
  const data = statsJson.data;
  if (!data || typeof data !== "object") throw new Error("stats_shape");
  const source = {
    method: "GET",
    stats_status: 200,
    stats_bytes: statsResponse.body.length,
    stats_sha256: sha256(statsResponse.body),
    stats_date: String(statsResponse.headers.date || ""),
    reported_agents: integer(data.total_agents, "agents"),
    reported_feedbacks: integer(data.total_feedbacks, "feedbacks"),
    reported_validators: integer(data.total_validators, "validators"),
    reported_validations: integer(data.total_validations, "validations"),
    reported_chains: integer(Array.isArray(data.supported_chains) ? data.supported_chains.length : -1, "chains"),
    reported_protocol_mcp: integer(data.protocol_distribution.mcp, "mcp"),
    reported_protocol_a2a: integer(data.protocol_distribution.a2a, "a2a"),
    reported_protocol_unknown: integer(data.protocol_distribution.unknown, "unknown"),
    list_pages: 0,
    list_rows: 0,
    list_status: 200,
  };
  const queries = [
    { has_mcp: "true" },
    { is_endpoint_verified: "true" },
  ];
  const seen = new Set();
  const pending = [];
  const hostCount = new Map();
  let hostCap = 5;
  let selected = 0;
  let examined = 0;
  for (const query of queries) {
    let cursor = "";
    let guard = 0;
    while (examined < MAX_ROWS && selected < TARGET_HTTPS && Date.now() < deadline && guard < 20) {
      guard += 1;
      const url = new URL(LIST_URL);
      url.searchParams.set("limit", String(PAGE_LIMIT));
      url.searchParams.set("is_testnet", "false");
      url.searchParams.set("sort_by", "created_at");
      url.searchParams.set("sort_order", "desc");
      for (const [key, value] of Object.entries(query)) url.searchParams.set(key, value);
      if (cursor) url.searchParams.set("cursor", cursor);
      const page = await pacedGet(url);
      if (page.status !== 200) throw new Error("list_status");
      const json = JSON.parse(page.body.toString("utf8"));
      const items = Array.isArray(json.items) ? json.items : [];
      source.list_pages += 1;
      source.list_rows += items.length;
      for (const item of items) {
        if (examined >= MAX_ROWS || selected >= TARGET_HTTPS || Date.now() > deadline) break;
        if (!item || !/^[0-9]+$/.test(String(item.chain_id)) || !/^[0-9]+$/.test(String(item.token_id))) continue;
        const identity = `${item.chain_id}:${item.token_id}`;
        if (seen.has(identity)) continue;
        seen.add(identity);
        examined += 1;
        if (examined > 350 && selected < MIN_HTTPS) hostCap = 12;
        const agentHash = hashAgent(item.chain_id, item.token_id);
        let detail;
        try {
          detail = await pacedGet(`https://8004scan.io/api/v1/public/agents/${item.chain_id}/${item.token_id}`);
        } catch {
          pending.push(blankRow(agentHash, "not_attempted", { skip_reason: "detail_unavailable" }));
          continue;
        }
        if (detail.status !== 200) {
          pending.push(blankRow(agentHash, "not_attempted", { skip_reason: "detail_unavailable" }));
          continue;
        }
        let body;
        try {
          body = JSON.parse(detail.body.toString("utf8"));
        } catch {
          pending.push(blankRow(agentHash, "not_attempted", { skip_reason: "detail_unavailable" }));
          continue;
        }
        const agent = body && body.data && typeof body.data === "object" ? body.data : body;
        const urls = candidateUrls(agent);
        const httpsUrl = firstHttps(urls);
        if (urls.length === 0) {
          pending.push(blankRow(agentHash, "not_attempted", { skip_reason: "no_uri" }));
          continue;
        }
        if (!httpsUrl) {
          pending.push(blankRow(agentHash, "non_http_uri", {
            target_hash: hashText(`neomorphic-erc8004-wire-2026-12-11:${urls[0]}`),
          }));
          continue;
        }
        const targetHash = hashTarget(httpsUrl);
        const host = hostOf(httpsUrl);
        if ((hostCount.get(host) || 0) >= hostCap) {
          pending.push(blankRow(agentHash, "not_attempted", { skip_reason: "host_cap", target_hash: targetHash }));
          continue;
        }
        hostCount.set(host, (hostCount.get(host) || 0) + 1);
        selected += 1;
        pending.push({
          agent_hash: agentHash,
          target_hash: targetHash,
          outcome: "probe",
          https_url: httpsUrl,
          host,
        });
        if (selected % 25 === 0) console.error(`selected_https=${selected} examined=${examined}`);
      }
      if (!json.has_more || !json.next_cursor || selected >= TARGET_HTTPS) break;
      cursor = String(json.next_cursor);
    }
    if (selected >= TARGET_HTTPS || examined >= MAX_ROWS || Date.now() > deadline) break;
  }
  const gate = hostGate(2);
  let probed = 0;
  const agents = await mapPool(pending, 8, async (row) => {
    if (row.outcome !== "probe") return row;
    if (Date.now() > deadline && probed >= MIN_HTTPS) {
      return blankRow(row.agent_hash, "not_attempted", {
        skip_reason: "deadline",
        target_hash: row.target_hash,
      });
    }
    const probeStarted = Date.now();
    try {
      const result = await gate(row.host, () => validateWire(row.https_url, {
        profile: "benchmark",
        timeoutMs: 1500,
      }));
      probed += 1;
      return {
        agent_hash: row.agent_hash,
        target_hash: row.target_hash,
        outcome: "checked",
        skip_reason: null,
        score: result.receiptJson.score,
        latency_ms: Date.now() - probeStarted,
        failure_codes: result.receiptJson.failure_codes,
        protocols: result.receiptJson.protocols,
        earned: result.receiptJson.checks.map((check) => check.earned),
      };
    } catch (error) {
      probed += 1;
      const outcome = classifyNetError(error);
      const safe = ["ssrf_blocked", "dns_unresolved", "tls_failed", "timeout", "connect_failed"].includes(outcome)
        ? outcome
        : "connect_failed";
      const zeros = zeroScore();
      return {
        agent_hash: row.agent_hash,
        target_hash: row.target_hash,
        outcome: safe,
        skip_reason: null,
        score: 0,
        latency_ms: Date.now() - probeStarted,
        failure_codes: [],
        protocols: zeros.protocols,
        earned: zeros.earned,
      };
    }
  });
  agents.sort((left, right) => left.agent_hash.localeCompare(right.agent_hash));
  const rollup = summarize(agents, source, started);
  if (rollup.funnel.harvested !== rollup.funnel.attempted + rollup.funnel.not_attempted) {
    throw new Error("funnel_harvest");
  }
  if (rollup.funnel.https_probes < MIN_HTTPS) throw new Error("https_probes_below_100");
  const document = {
    schema: "neomorphic.erc8004.wire-benchmark.v1",
    measured_at: new Date().toISOString(),
    wall_clock_ms: Date.now() - started,
    broadcast: false,
    read_only: true,
    source,
    funnel: rollup.funnel,
    score_sum: rollup.scoreSum,
    score_min: rollup.checkedScores.length ? Math.min(...rollup.checkedScores) : 0,
    score_max: rollup.checkedScores.length ? Math.max(...rollup.checkedScores) : 0,
    by_failure_code: rollup.failure,
    by_protocol: rollup.protocol,
    latency_ms: {
      p50: percentile(rollup.latencies, 50),
      p95: percentile(rollup.latencies, 95),
      max: rollup.latencies.length ? Math.max(...rollup.latencies) : 0,
    },
    receipt: rollup.receipt,
    response_hash: keccak256(canonicalJson(rollup.receipt)).slice(2),
    agents,
  };
  assertBenchmarkClean(document);
  return document;
}

export async function sealBenchmark(root) {
  const { join } = await import("node:path");
  const { mkdir, writeFile } = await import("node:fs/promises");
  const document = await runBenchmark();
  const dataPath = join(root, "data", "dec11-erc8004-benchmark.json");
  await mkdir(join(root, "data"), { recursive: true });
  await writeFile(dataPath, stableStringify(document));
  return document;
}
