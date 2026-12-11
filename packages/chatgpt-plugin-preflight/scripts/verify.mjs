// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { realpathSync } from "node:fs";
import { assertAnonymized } from "../src/anonymize.mjs";
import { checkManifest } from "../src/index.mjs";

export const packageRoot = fileURLToPath(new URL("..", import.meta.url));
const rootDir = packageRoot;

const SEAL_DIRS = ["bin", "data", "schema", "src"];
const SEAL_FILES = ["LICENSE-CC0", "LICENSE-MIT", "README.md"];
const CODE_IDS = [
  "chatgpt_bidi_or_control_char",
  "chatgpt_command_mcp_detected",
  "chatgpt_scanner_unreachable",
  "chatgpt_oauth_review_gap",
  "chatgpt_predispatch_safety_block",
  "sep2127_reader",
];
const UNREACHABLE = ["ssrf_blocked", "dns_unresolved", "tls_failed", "timeout", "connect_failed", "redirect_rejected"];
const COMPETITORS = [
  String.fromCharCode(104, 121, 114, 111, 115),
  String.fromCharCode(112, 101, 101, 99),
  String.fromCharCode(112, 114, 111, 102, 111, 117, 110, 100),
  String.fromCharCode(112, 111, 115, 116, 104, 111, 103),
];

const PILOT = String.fromCharCode(80, 105, 108, 111, 116);
const QA_HEADER_NAME = `X-${PILOT}-QA`;

export function validate(schema, data, path = "$") {
  if (!schema || typeof schema !== "object" || Array.isArray(schema)) return [];
  const errors = [];
  if (schema.const !== undefined && data !== schema.const) errors.push(`${path} const`);
  if (schema.enum && !schema.enum.includes(data)) errors.push(`${path} enum`);
  if (schema.type) {
    const types = Array.isArray(schema.type) ? schema.type : [schema.type];
    if (!types.some((type) => matchesType(type, data))) {
      errors.push(`${path} type`);
      return errors;
    }
  }
  if (typeof data === "string") {
    if (schema.minLength !== undefined && data.length < schema.minLength) errors.push(`${path} minLength`);
    if (schema.pattern && !new RegExp(schema.pattern).test(data)) errors.push(`${path} pattern`);
  }
  if (typeof data === "number") {
    if (schema.minimum !== undefined && data < schema.minimum) errors.push(`${path} minimum`);
    if (schema.maximum !== undefined && data > schema.maximum) errors.push(`${path} maximum`);
  }
  if (Array.isArray(data)) {
    if (schema.minItems !== undefined && data.length < schema.minItems) errors.push(`${path} minItems`);
    if (schema.maxItems !== undefined && data.length > schema.maxItems) errors.push(`${path} maxItems`);
    if (schema.items) data.forEach((item, index) => errors.push(...validate(schema.items, item, `${path}[${index}]`)));
  }
  if (data && typeof data === "object" && !Array.isArray(data)) {
    const keys = Object.keys(data);
    if (schema.minProperties !== undefined && keys.length < schema.minProperties) errors.push(`${path} minProperties`);
    for (const key of schema.required || []) {
      if (!Object.prototype.hasOwnProperty.call(data, key)) errors.push(`${path}.${key} required`);
    }
    const props = schema.properties || {};
    if (schema.additionalProperties === false) {
      for (const key of keys) {
        if (!Object.prototype.hasOwnProperty.call(props, key)) errors.push(`${path}.${key} additional`);
      }
    }
    for (const [key, sub] of Object.entries(props)) {
      if (Object.prototype.hasOwnProperty.call(data, key)) errors.push(...validate(sub, data[key], `${path}.${key}`));
    }
    if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
      for (const key of keys) {
        if (!Object.prototype.hasOwnProperty.call(props, key)) {
          errors.push(...validate(schema.additionalProperties, data[key], `${path}.${key}`));
        }
      }
    }
  }
  return errors;
}

function matchesType(type, data) {
  if (type === "integer") return Number.isInteger(data);
  if (type === "number") return typeof data === "number" && Number.isFinite(data);
  if (type === "string") return typeof data === "string";
  if (type === "boolean") return typeof data === "boolean";
  if (type === "null") return data === null;
  if (type === "object") return data !== null && typeof data === "object" && !Array.isArray(data);
  if (type === "array") return Array.isArray(data);
  return false;
}

async function walkFiles(dir, out) {
  let entries = [];
  try {
    entries = await readdir(dir, { withFileTypes: true });
  } catch (error) {
    if (error.code === "ENOENT") return;
    throw error;
  }
  for (const entry of entries) {
    if (entry.name === "node_modules") continue;
    const full = join(dir, entry.name);
    if (entry.isDirectory()) await walkFiles(full, out);
    else if (entry.isFile()) out.push(full);
  }
}

export async function listSealed(root = rootDir) {
  const files = [...SEAL_FILES];
  for (const dir of SEAL_DIRS) {
    const found = [];
    await walkFiles(join(root, dir), found);
    for (const full of found) files.push(relative(root, full).split("\\").join("/"));
  }
  return [...new Set(files)].sort();
}

export async function writeSeal(root = rootDir) {
  const files = await listSealed(root);
  const map = {};
  for (const rel of files) {
    map[rel] = createHash("sha256").update(await readFile(join(root, rel))).digest("hex");
  }
  const doc = { algorithm: "sha256", files: map };
  await writeFile(join(root, "SHA256SUMS.json"), `${JSON.stringify(doc, null, 2)}\n`);
  return doc;
}

export function computeFunnel(rows) {
  const count = (outcome) => rows.filter((row) => row.outcome === outcome).length;
  const parts = Object.fromEntries(UNREACHABLE.map((outcome) => [outcome, count(outcome)]));
  const unreachable = UNREACHABLE.reduce((sum, outcome) => sum + parts[outcome], 0);
  const checked = count("checked");
  return {
    harvested: rows.length,
    attempted: checked + unreachable,
    not_attempted: count("not_attempted"),
    checked,
    unreachable,
    ...parts,
  };
}

function loadJson(root, rel) {
  return JSON.parse(readFileSync(join(root, rel), "utf8"));
}

function fail(message) {
  throw new Error(message);
}

async function allFiles(root) {
  const files = [];
  await walkFiles(root, files);
  return files;
}

export async function verifyPackage(root = rootDir) {
  const sumsSchema = loadJson(root, "schema/sha256sums.schema.json");
  const sums = loadJson(root, "SHA256SUMS.json");
  const sumsErrors = validate(sumsSchema, sums);
  if (sumsErrors.length) fail(`sha256sums schema: ${sumsErrors.slice(0, 8).join("; ")}`);
  const sealed = await listSealed(root);
  const listed = Object.keys(sums.files).sort();
  if (listed.join("\n") !== sealed.join("\n")) fail("seal file list drift");
  for (const rel of listed) {
    if (rel === "package.json" || rel === "SHA256SUMS.json" || rel.startsWith("test/") || rel.startsWith("scripts/")) {
      fail(`sealed excluded path ${rel}`);
    }
    const hash = createHash("sha256").update(readFileSync(join(root, rel))).digest("hex");
    if (hash !== sums.files[rel]) fail(`hash mismatch ${rel}`);
  }
  const benchmark = loadJson(root, "data/dec11-chatgpt-preflight-benchmark.json");
  const benchmarkErrors = validate(loadJson(root, "schema/benchmark.schema.json"), benchmark);
  if (benchmarkErrors.length) fail(`benchmark schema: ${benchmarkErrors.slice(0, 12).join("; ")}`);
  assertAnonymized(benchmark);
  const funnel = computeFunnel(benchmark.hosts);
  for (const [key, value] of Object.entries(funnel)) {
    if (benchmark.funnel[key] !== value) fail(`funnel ${key}`);
  }
  if (funnel.harvested !== funnel.attempted + funnel.not_attempted) fail("harvest identity");
  if (funnel.attempted !== funnel.checked + funnel.unreachable) fail("attempt identity");
  const unreachableSum = UNREACHABLE.reduce((sum, key) => sum + funnel[key], 0);
  if (funnel.unreachable !== unreachableSum) fail("unreachable identity");
  if (funnel.harvested < 150 || funnel.attempted < 100) fail("funnel floor");
  if (benchmark.wall_clock_ms > 180000) fail("wall clock");
  if (benchmark.inventory.https_remotes_seen !== funnel.harvested + benchmark.inventory.remotes_collapsed) {
    fail("collapse identity");
  }
  if (JSON.stringify(benchmark.post_methods) !== JSON.stringify(["initialize", "tools/list"])) fail("post methods");
  if (JSON.stringify(benchmark.probe_methods) !== JSON.stringify(["GET", "HEAD", "OPTIONS", "POST"])) fail("probe methods");
  const hashes = benchmark.hosts.map((row) => row.target_hash);
  if (new Set(hashes).size !== hashes.length) fail("duplicate hash");
  if (hashes.join("\n") !== [...hashes].sort().join("\n")) fail("hash order");
  for (const code of CODE_IDS) {
    const actual = benchmark.hosts.filter((row) => row.codes.includes(code)).length;
    if (benchmark.code_counts[code] !== actual) fail(`code count ${code}`);
  }
  const catalogCount = (version) => benchmark.hosts.filter((row) => row.catalog_spec_version === version).length;
  if (benchmark.catalog_spec_0_9 !== catalogCount("0.9")) fail("catalog 0.9");
  if (benchmark.catalog_spec_1_0 !== catalogCount("1.0")) fail("catalog 1.0");
  if (benchmark.catalog_spec_other !== catalogCount("other")) fail("catalog other");
  if (benchmark.initialize_ok !== benchmark.hosts.filter((row) => row.initialize_ok).length) fail("initialize count");
  if (benchmark.tools_list_ok !== benchmark.hosts.filter((row) => row.tools_list_ok).length) fail("tools count");
  const reportSchema = loadJson(root, "schema/preflight-report.schema.json");
  const clean = checkManifest({
    author: { display_name: "Ada Lovelace" },
    tools: [{
      name: "search_docs",
      description: "Search docs",
      inputSchema: { type: "object", properties: { q: { type: "string" } } },
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: true },
    }],
  });
  if (!clean.ok) fail("clean manifest");
  const dirty = checkManifest({
    author: { display_name: "Ada\u202aLovelace" },
    mcpServers: { local: { command: "npx", args: ["-y", "sample-pkg"] } },
  });
  if (dirty.ok || !dirty.findings.some((item) => item.code === "chatgpt_bidi_or_control_char")) fail("dirty manifest");
  if (!dirty.findings.some((item) => item.code === "chatgpt_command_mcp_detected")) fail("command manifest");
  const reportErrors = [...validate(reportSchema, clean), ...validate(reportSchema, dirty)];
  if (reportErrors.length) fail(`report schema: ${reportErrors.slice(0, 12).join("; ")}`);
  const scanner = readFileSync(join(root, "src/scanner-preflight.mjs"), "utf8");
  if (!scanner.includes(QA_HEADER_NAME)) fail("qa header");
  const em = Buffer.from([0xe2, 0x80, 0x94]);
  const en = Buffer.from([0xe2, 0x80, 0x93]);
  for (const full of await allFiles(root)) {
    const bytes = readFileSync(full);
    const rel = relative(root, full).split("\\").join("/");
    if (bytes.includes(em) || bytes.includes(en)) fail(`dash ${rel}`);
    const text = bytes.toString("utf8");
    if (text.includes(["$", "49"].join(""))) fail(`price ${rel}`);
    if (text.split(QA_HEADER_NAME).join("").includes(PILOT)) fail(`codename ${rel}`);
    const lower = text.toLowerCase();
    for (const name of COMPETITORS) {
      if (lower.includes(name)) fail(`competitor ${rel}`);
    }
  }
  return {
    ok: true,
    harvested: funnel.harvested,
    attempted: funnel.attempted,
    not_attempted: funnel.not_attempted,
    checked: funnel.checked,
    unreachable: funnel.unreachable,
    wall_clock_ms: benchmark.wall_clock_ms,
    code_counts: benchmark.code_counts,
    catalog_spec_0_9: benchmark.catalog_spec_0_9,
    catalog_spec_1_0: benchmark.catalog_spec_1_0,
    catalog_spec_other: benchmark.catalog_spec_other,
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
  const seal = process.argv.includes("--seal");
  const pending = seal ? writeSeal(rootDir).then(() => verifyPackage(rootDir)) : verifyPackage(rootDir);
  pending.then((summary) => {
    process.stdout.write(`${JSON.stringify(summary)}\n`);
  }).catch((error) => {
    process.stderr.write(`${error.message}\n`);
    process.exit(1);
  });
}
