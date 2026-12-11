#!/usr/bin/env node
import { createHash } from "node:crypto";
import { readdir, readFile } from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { assertBenchmarkClean, canonicalJson } from "../src/anonymize.mjs";
import { keccak256 } from "../src/keccak256.mjs";
import { CHECKS, PROTOCOL_MAX } from "../src/score.mjs";

const PACKAGE_ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const PRICE = new RegExp("\\$" + "49(?:\\.00)?\\b");
const OUTCOMES = [
  "checked",
  "not_attempted",
  "ssrf_blocked",
  "dns_unresolved",
  "tls_failed",
  "timeout",
  "connect_failed",
  "non_http_uri",
];

export function packageRoot() {
  return PACKAGE_ROOT;
}

export async function listSealFiles(root = PACKAGE_ROOT) {
  const files = ["LICENSE-CC0", "LICENSE-MIT", "README.md"];
  for (const dir of ["bin", "data", "schema", "src"]) {
    files.push(...await walk(join(root, dir), root));
  }
  return files.filter((file) => file !== "SHA256SUMS.json").sort();
}

async function walk(dir, root) {
  const out = [];
  let entries = [];
  try {
    entries = await readdir(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const name of entries) {
    if (name.name === "node_modules" || name.name.startsWith(".")) continue;
    const full = join(dir, name.name);
    if (name.isDirectory()) out.push(...await walk(full, root));
    else if (name.isFile()) out.push(relative(root, full).split("\\").join("/"));
  }
  return out;
}

export async function fileDigest(root, rel) {
  const bytes = await readFile(join(root, rel));
  return {
    path: rel,
    bytes: bytes.length,
    sha256: createHash("sha256").update(bytes).digest("hex"),
  };
}

export async function buildChecksums(root = PACKAGE_ROOT) {
  const files = [];
  for (const rel of await listSealFiles(root)) files.push(await fileDigest(root, rel));
  return {
    schema: "neomorphic.erc8004.sha256sums.v1",
    algorithm: "sha256",
    files,
  };
}

function typeOf(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return "array";
  if (Number.isInteger(value)) return "integer";
  return typeof value;
}

function matchesType(value, type) {
  const types = Array.isArray(type) ? type : [type];
  const actual = typeOf(value);
  return types.some((item) => item === actual || (item === "number" && actual === "integer"));
}

function deepEqual(left, right) {
  return JSON.stringify(left) === JSON.stringify(right);
}

function resolveRef(root, ref) {
  const parts = ref.slice(2).split("/");
  let cursor = root;
  for (const part of parts) {
    if (!cursor || typeof cursor !== "object") throw new Error(`bad_ref ${ref}`);
    cursor = cursor[part];
  }
  if (!cursor || typeof cursor !== "object") throw new Error(`bad_ref ${ref}`);
  return cursor;
}

export function validateSchema(schema, value, path = "$", root = schema) {
  const current = schema && schema.$ref ? resolveRef(root, schema.$ref) : schema;
  schema = current;
  if (schema.const !== undefined && !deepEqual(value, schema.const)) throw new Error(`${path} const`);
  if (schema.enum && !schema.enum.some((item) => deepEqual(item, value))) throw new Error(`${path} enum`);
  if (schema.type && !matchesType(value, schema.type)) throw new Error(`${path} type ${schema.type}`);
  if (typeof value === "string") {
    if (schema.minLength != null && value.length < schema.minLength) throw new Error(`${path} minLength`);
    if (schema.maxLength != null && value.length > schema.maxLength) throw new Error(`${path} maxLength`);
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) throw new Error(`${path} pattern`);
  }
  if (typeof value === "number") {
    if (schema.minimum != null && value < schema.minimum) throw new Error(`${path} minimum`);
    if (schema.maximum != null && value > schema.maximum) throw new Error(`${path} maximum`);
  }
  if (Array.isArray(value)) {
    if (schema.minItems != null && value.length < schema.minItems) throw new Error(`${path} minItems`);
    if (schema.maxItems != null && value.length > schema.maxItems) throw new Error(`${path} maxItems`);
    if (schema.items) value.forEach((item, index) => validateSchema(schema.items, item, `${path}[${index}]`, root));
  }
  if (value && typeof value === "object" && !Array.isArray(value)) {
    const keys = Object.keys(value);
    for (const key of schema.required || []) {
      if (!Object.prototype.hasOwnProperty.call(value, key)) throw new Error(`${path}.${key} required`);
    }
    const props = schema.properties || {};
    for (const key of keys) {
      if (props[key]) validateSchema(props[key], value[key], `${path}.${key}`, root);
      else if (schema.additionalProperties === false) throw new Error(`${path}.${key} additional`);
      else if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
        validateSchema(schema.additionalProperties, value[key], `${path}.${key}`, root);
      }
    }
  }
}

function percentile(values, percent) {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((left, right) => left - right);
  const index = Math.min(sorted.length - 1, Math.max(0, Math.ceil((percent / 100) * sorted.length) - 1));
  return sorted[index];
}

function assertFunnel(benchmark) {
  const funnel = benchmark.funnel;
  const agents = benchmark.agents;
  if (funnel.harvested !== agents.length) throw new Error("harvested_rows");
  if (funnel.https_probes < 100) throw new Error("https_probes_below_100");
  const counts = Object.fromEntries(OUTCOMES.map((name) => [name, 0]));
  const seen = new Set();
  const failure = {};
  const protocol = {};
  for (const name of Object.keys(PROTOCOL_MAX)) protocol[name] = { points_sum: 0, full: 0 };
  let scoreSum = 0;
  const scores = [];
  const latencies = [];
  for (const agent of agents) {
    if (seen.has(agent.agent_hash)) throw new Error("duplicate_agent");
    seen.add(agent.agent_hash);
    if (!OUTCOMES.includes(agent.outcome)) throw new Error("bad_outcome");
    counts[agent.outcome] += 1;
    if (agent.outcome !== "not_attempted") latencies.push(agent.latency_ms);
    if (agent.earned.length !== CHECKS.length) throw new Error("earned_width");
    const earnedSum = agent.earned.reduce((sum, value) => sum + value, 0);
    if (agent.outcome === "checked" && agent.score !== earnedSum) throw new Error("score_earned");
    if (agent.outcome === "not_attempted" && agent.score !== null) throw new Error("skip_score");
    if (agent.outcome !== "not_attempted" && agent.outcome !== "checked" && agent.score !== 0) {
      throw new Error("unreachable_score");
    }
    if (agent.outcome !== "checked") continue;
    scoreSum += agent.score;
    scores.push(agent.score);
    for (const code of agent.failure_codes) failure[code] = (failure[code] || 0) + 1;
    for (const name of Object.keys(PROTOCOL_MAX)) {
      protocol[name].points_sum += agent.protocols[name];
      if (agent.protocols[name] === PROTOCOL_MAX[name]) protocol[name].full += 1;
    }
  }
  for (const name of OUTCOMES) {
    if (funnel[name] !== counts[name]) throw new Error(`outcome_mismatch_${name}`);
  }
  const unreachable = funnel.ssrf_blocked + funnel.dns_unresolved + funnel.tls_failed
    + funnel.timeout + funnel.connect_failed + funnel.non_http_uri;
  if (unreachable !== funnel.unreachable) throw new Error("unreachable_sum");
  if (funnel.checked + funnel.unreachable !== funnel.attempted) throw new Error("attempted_sum");
  if (funnel.attempted + funnel.not_attempted !== funnel.harvested) throw new Error("harvest_sum");
  if (funnel.https_probes !== funnel.attempted - funnel.non_http_uri) throw new Error("https_probe_sum");
  if (benchmark.score_sum !== scoreSum) throw new Error("score_sum");
  const scoreMin = scores.length ? Math.min(...scores) : 0;
  const scoreMax = scores.length ? Math.max(...scores) : 0;
  if (benchmark.score_min !== scoreMin || benchmark.score_max !== scoreMax) throw new Error("score_range");
  for (const [code, count] of Object.entries(failure)) {
    if (benchmark.by_failure_code[code] !== count) throw new Error(`failure_mismatch_${code}`);
  }
  for (const code of Object.keys(benchmark.by_failure_code)) {
    if (failure[code] !== benchmark.by_failure_code[code]) throw new Error(`failure_extra_${code}`);
  }
  for (const name of Object.keys(PROTOCOL_MAX)) {
    if (benchmark.by_protocol[name].points_sum !== protocol[name].points_sum) throw new Error(`protocol_sum_${name}`);
    if (benchmark.by_protocol[name].full !== protocol[name].full) throw new Error(`protocol_full_${name}`);
  }
  const checked = funnel.checked;
  const mean = checked === 0 ? 0 : Math.round(scoreSum / checked);
  if (benchmark.receipt.score !== mean) throw new Error("receipt_score");
  CHECKS.forEach((check, index) => {
    const row = benchmark.receipt.checks[index];
    if (!row || row.id !== check.id || row.max !== check.max) throw new Error(`check_id_${check.id}`);
    let earned = 0;
    if (checked > 0) {
      earned = agents.filter((agent) => agent.outcome === "checked")
        .reduce((min, agent) => Math.min(min, agent.earned[index]), check.max);
    }
    if (row.earned !== earned || row.pass !== (checked > 0 && earned === check.max)) {
      throw new Error(`check_min_${check.id}`);
    }
  });
  for (const name of Object.keys(PROTOCOL_MAX)) {
    const min = checked === 0 ? 0 : agents.filter((agent) => agent.outcome === "checked")
      .reduce((current, agent) => Math.min(current, agent.protocols[name]), PROTOCOL_MAX[name]);
    if (benchmark.receipt.protocols[name] !== min) throw new Error(`protocol_min_${name}`);
  }
  const codes = Object.keys(failure).sort();
  if (JSON.stringify(benchmark.receipt.failure_codes) !== JSON.stringify(codes)) throw new Error("receipt_failures");
  if (benchmark.latency_ms.p50 !== percentile(latencies, 50)) throw new Error("latency_p50");
  if (benchmark.latency_ms.p95 !== percentile(latencies, 95)) throw new Error("latency_p95");
  if (benchmark.latency_ms.max !== (latencies.length ? Math.max(...latencies) : 0)) throw new Error("latency_max");
  const hash = keccak256(canonicalJson(benchmark.receipt)).slice(2);
  if (hash !== benchmark.response_hash) throw new Error("response_hash_mismatch");
  if (canonicalJson(benchmark.receipt).includes("responseHash")) throw new Error("response_hash_in_body");
}

async function scanTree(root) {
  const files = await walk(root, root);
  for (const rel of files) {
    const text = await readFile(join(root, rel), "utf8");
    if (text.includes("\u2014") || text.includes("\u2013")) throw new Error(`dash ${rel}`);
    if (PRICE.test(text)) throw new Error(`price ${rel}`);
  }
}

async function readJson(root, rel) {
  return JSON.parse(await readFile(join(root, rel), "utf8"));
}

export async function verifyPackage(root = PACKAGE_ROOT) {
  const benchmark = await readJson(root, "data/dec11-erc8004-benchmark.json");
  const sums = await readJson(root, "SHA256SUMS.json");
  const benchmarkSchema = await readJson(root, "schema/benchmark.schema.json");
  const receiptSchema = await readJson(root, "schema/validation-receipt.schema.json");
  const sumsSchema = await readJson(root, "schema/sha256sums.schema.json");
  validateSchema(benchmarkSchema, benchmark);
  validateSchema(receiptSchema, benchmark.receipt);
  validateSchema(sumsSchema, sums);
  assertBenchmarkClean(benchmark);
  assertBenchmarkClean(sums);
  assertFunnel(benchmark);
  const expected = await buildChecksums(root);
  if (sums.files.length !== expected.files.length) throw new Error("sum_count");
  for (let index = 0; index < expected.files.length; index += 1) {
    const left = sums.files[index];
    const right = expected.files[index];
    if (left.path !== right.path || left.bytes !== right.bytes || left.sha256 !== right.sha256) {
      throw new Error(`sum_mismatch ${right.path}`);
    }
  }
  await scanTree(root);
  return {
    ok: true,
    files: sums.files.length,
    harvested: benchmark.funnel.harvested,
    attempted: benchmark.funnel.attempted,
    checked: benchmark.funnel.checked,
    https_probes: benchmark.funnel.https_probes,
    unreachable: benchmark.funnel.unreachable,
  };
}

async function main() {
  try {
    const result = await verifyPackage();
    console.log(JSON.stringify(result));
  } catch (error) {
    console.error(error instanceof Error ? error.message : "verify_failed");
    process.exitCode = 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
