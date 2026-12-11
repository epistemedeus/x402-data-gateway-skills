// SPDX-License-Identifier: MIT

import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { assertPulseClean, stableStringify } from "../src/anonymize.mjs";

const PACKAGE_ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const PRICE = new RegExp("\\$" + "49(?:\\.00)?\\b");
const CODENAMES = [
  /\bPilot\b/,
  /\bMove-37\b/i,
  /\bN-LAB\b/,
  /\bowner QA\b/i,
  /\bprivate controller\b/i,
  /\bAlpha desk\b/i,
  /\bH15-BEE\b/,
];
const COMPETITORS = [
  /\bapify\b/i,
  /\bbotpatch\b/i,
  /\bglama\b/i,
  /\bsmithery\b/i,
  /\bcomposio\b/i,
];
const HOST_FLAGS = [
  "canonical_200",
  "legacy_200",
  "initialize_ok",
  "tools_list_ok",
  "all_readonly_hint",
  "agent_card_200",
  "registration_200",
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
    schema: "neomorphic-mcp-registry-pulse-sha256sums-v1",
    algorithm: "sha256",
    files,
  };
}

export async function writeChecksums(root = PACKAGE_ROOT) {
  const sums = await buildChecksums(root);
  await writeFile(join(root, "SHA256SUMS.json"), stableStringify(sums));
  return sums;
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

export function validateSchema(schema, value, path = "$") {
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
    if (schema.items) value.forEach((item, index) => validateSchema(schema.items, item, `${path}[${index}]`));
  }
  if (value && typeof value === "object" && !Array.isArray(value)) {
    const keys = Object.keys(value);
    for (const key of schema.required || []) {
      if (!Object.prototype.hasOwnProperty.call(value, key)) throw new Error(`${path}.${key} required`);
    }
    const props = schema.properties || {};
    for (const key of keys) {
      if (props[key]) validateSchema(props[key], value[key], `${path}.${key}`);
      else if (schema.additionalProperties === false) throw new Error(`${path}.${key} additional`);
      else if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
        validateSchema(schema.additionalProperties, value[key], `${path}.${key}`);
      }
    }
  }
}

function assertFunnel(pulse) {
  const funnel = pulse.funnel;
  const hosts = pulse.hosts;
  if (funnel.distinct_https_hosts !== hosts.length) throw new Error("distinct_hosts");
  if (funnel.distinct_https_hosts !== funnel.attempted + funnel.not_attempted) throw new Error("distinct_sum");
  if (funnel.attempted !== funnel.checked + funnel.unreachable) throw new Error("attempted_sum");
  const unreachable = funnel.ssrf_blocked + funnel.dns_unresolved + funnel.tls_failed + funnel.timeout + funnel.connect_failed;
  if (funnel.unreachable !== unreachable) throw new Error("unreachable_sum");
  if (funnel.https_remotes !== funnel.distinct_https_hosts + funnel.remotes_collapsed) throw new Error("remote_sum");
  if (funnel.probes_per_origin !== 1) throw new Error("probe_cap");
  if (funnel.attempted < 250) throw new Error("attempted_below_250");
  if (funnel.mcp_registry_versions_dec11 < 1) throw new Error("versions");
  if (pulse.wall_clock_ms > 240000) throw new Error("wall_clock");
  if (pulse.a2a.newest_attempted < 20) throw new Error("a2a_newest");
  if (pulse.a2a.newest.length !== pulse.a2a.newest_attempted) throw new Error("a2a_newest_len");

  const counts = {
    checked: 0,
    not_attempted: 0,
    unreachable: 0,
    ssrf_blocked: 0,
    dns_unresolved: 0,
    tls_failed: 0,
    timeout: 0,
    connect_failed: 0,
  };
  const seen = new Set();
  let collapsed = 0;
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
    if (seen.has(host.host_hash)) throw new Error("duplicate_host");
    seen.add(host.host_hash);
    collapsed += host.collapsed;
    if (host.outcome === "not_attempted") {
      counts.not_attempted += 1;
      if (host.catalog !== "absent") throw new Error("unattempted_catalog");
      for (const flag of HOST_FLAGS) {
        if (host[flag] !== 0) throw new Error("unattempted_signal");
      }
      if (host.server_card_spec_version !== 0) throw new Error("unattempted_signal");
      continue;
    }
    if (host.outcome === "checked") counts.checked += 1;
    else {
      counts.unreachable += 1;
      counts[host.outcome] += 1;
    }
    if (host.catalog === "0_9") {
      adoption.ai_catalog_spec_0_9 += 1;
      adoption.ai_catalog_json_found += 1;
    } else if (host.catalog === "1_0") {
      adoption.ai_catalog_spec_1_0 += 1;
      adoption.ai_catalog_json_found += 1;
    } else if (host.catalog === "other") {
      adoption.ai_catalog_spec_other += 1;
      adoption.ai_catalog_json_found += 1;
    } else if (host.catalog !== "absent") {
      throw new Error("catalog_class");
    }
    adoption.server_card_canonical_200 += host.canonical_200;
    adoption.server_card_legacy_200 += host.legacy_200;
    adoption.server_card_has_spec_version += host.server_card_spec_version;
    adoption.mcp_initialize_ok += host.initialize_ok;
    adoption.mcp_tools_list_ok += host.tools_list_ok;
    adoption.mcp_all_readonly_hint_present += host.all_readonly_hint;
    adoption.a2a_agent_card_200 += host.agent_card_200;
    adoption.erc8004_registration_200 += host.registration_200;
    if (host.all_readonly_hint === 1 && host.tools_list_ok !== 1) throw new Error("readonly_without_tools");
  }
  for (const [key, value] of Object.entries(counts)) {
    if (funnel[key] !== value) throw new Error(`funnel_${key}`);
  }
  if (funnel.remotes_collapsed !== collapsed) throw new Error("collapsed_sum");
  for (const [key, value] of Object.entries(adoption)) {
    if (pulse.adoption[key] !== value) throw new Error(`adoption_${key}`);
  }
  if (adoption.ai_catalog_json_found !== adoption.ai_catalog_spec_0_9 + adoption.ai_catalog_spec_1_0 + adoption.ai_catalog_spec_other) {
    throw new Error("catalog_sum");
  }

  const a2aCounts = { checked: 0, unreachable: 0, card_200: 0 };
  const a2aSeen = new Set();
  const a2aFail = { ssrf_blocked: 0, dns_unresolved: 0, tls_failed: 0, timeout: 0, connect_failed: 0 };
  for (const card of pulse.a2a.newest) {
    if (a2aSeen.has(card.card_hash)) throw new Error("duplicate_card");
    a2aSeen.add(card.card_hash);
    if (card.outcome === "checked") a2aCounts.checked += 1;
    else {
      a2aCounts.unreachable += 1;
      a2aFail[card.outcome] += 1;
    }
    a2aCounts.card_200 += card.card_200;
    if (card.card_200 === 1 && card.outcome !== "checked") throw new Error("card_200_outcome");
  }
  if (pulse.a2a.newest_checked !== a2aCounts.checked) throw new Error("a2a_checked");
  if (pulse.a2a.newest_unreachable !== a2aCounts.unreachable) throw new Error("a2a_unreachable");
  if (pulse.a2a.newest_checked + pulse.a2a.newest_unreachable !== pulse.a2a.newest_attempted) {
    throw new Error("a2a_attempt_sum");
  }
  if (pulse.a2a.card_200 !== a2aCounts.card_200) throw new Error("a2a_card_200");
  const a2aUnreachable = Object.values(a2aFail).reduce((sum, value) => sum + value, 0);
  if (a2aUnreachable !== pulse.a2a.newest_unreachable) throw new Error("a2a_unreachable_sum");
}

async function scanTree(root) {
  const files = await walk(root, root);
  const extras = ["LICENSE-CC0", "LICENSE-MIT", "README.md", "SHA256SUMS.json", "package.json"];
  for (const rel of [...files, ...extras]) {
    let text;
    try {
      text = await readFile(join(root, rel), "utf8");
    } catch {
      continue;
    }
    if (text.includes("\u2014") || text.includes("\u2013")) throw new Error(`dash ${rel}`);
    if (PRICE.test(text)) throw new Error(`price ${rel}`);
    if (rel.endsWith(".md") || rel.endsWith(".json")) {
      for (const rule of CODENAMES) {
        rule.lastIndex = 0;
        if (rule.test(text)) throw new Error(`codename ${rel}`);
      }
      for (const rule of COMPETITORS) {
        rule.lastIndex = 0;
        if (rule.test(text)) throw new Error(`competitor ${rel}`);
      }
    }
  }
}

async function readJson(root, rel) {
  return JSON.parse(await readFile(join(root, rel), "utf8"));
}

export async function verifyPackage(root = PACKAGE_ROOT) {
  const pulse = await readJson(root, "data/dec11-mcp-registry-pulse.json");
  const sums = await readJson(root, "SHA256SUMS.json");
  const pulseSchema = await readJson(root, "schema/pulse-snapshot.schema.json");
  const sumsSchema = await readJson(root, "schema/sha256sums.schema.json");
  validateSchema(pulseSchema, pulse);
  validateSchema(sumsSchema, sums);
  assertPulseClean(pulse);
  assertFunnel(pulse);
  const expected = await buildChecksums(root);
  if (sums.files.length !== expected.files.length) throw new Error("sum_count");
  for (let i = 0; i < expected.files.length; i += 1) {
    const left = sums.files[i];
    const right = expected.files[i];
    if (left.path !== right.path || left.bytes !== right.bytes || left.sha256 !== right.sha256) {
      throw new Error(`sum_mismatch ${right.path}`);
    }
  }
  await scanTree(root);
  return {
    ok: true,
    files: sums.files.length,
    mcp_registry_versions_dec11: pulse.funnel.mcp_registry_versions_dec11,
    distinct_https_hosts: pulse.funnel.distinct_https_hosts,
    attempted: pulse.funnel.attempted,
    checked: pulse.funnel.checked,
    unreachable: pulse.funnel.unreachable,
    not_attempted: pulse.funnel.not_attempted,
    wall_clock_ms: pulse.wall_clock_ms,
    a2a_newest_attempted: pulse.a2a.newest_attempted,
    a2a_registry_total: pulse.a2a.registry_total,
  };
}

async function main() {
  try {
    const result = await verifyPackage();
    process.stdout.write(`${JSON.stringify(result)}\n`);
  } catch (error) {
    process.stderr.write(`${error instanceof Error ? error.message : "verify_failed"}\n`);
    process.exitCode = 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
