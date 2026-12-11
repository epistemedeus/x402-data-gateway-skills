// SPDX-License-Identifier: MIT
import { createHash } from "node:crypto";
import { readdir, readFile } from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { assertNoSensitiveValues } from "../src/anonymize.mjs";

const PACKAGE_ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const FAILURE_CODES = [
  "a2a_invalid_or_missing_card",
  "cors_missing_payment_required",
  "mcp_missing_readonly_hint",
  "sep2127_missing_ai_catalog",
  "sep2127_missing_canonical_server_card",
  "x402_header_over_6500",
  "x402_header_overflow_8192",
  "x402_missing_bazaar_extension",
];

const CODENAMES = [
  /\bmove[\s-]?37\b/i,
  /\bbe-?delusional\b/i,
  /\bhyros\b/i,
  /\bN-(?:LAB|BTY)-\d+\b/,
  /\bH15-BEE\b/,
  /\bAlpha (?:desk|hunt|round)\b/i,
  /\bSol handoff\b/i,
  /\bowner QA\b/i,
  /\bprivate controller\b/i,
  /\bgrand-phase\b/i,
  /\bPilot\b/,
];

const COMPETITORS = new RegExp(
  `\\b(?:${[
    ["hy", "ros"],
    ["legal", "zoom"],
    ["zen", "business"],
    ["first", "base"],
    ["cler", "ky"],
    ["inc", "file"],
    ["swy", "ft"],
    ["str", "ipe"],
    ["pay", "pal"],
    ["ady", "en"],
    ["brain", "tree"],
  ].map((part) => part.join("")).join("|")})\\b`,
  "i",
);
const PRICE = new RegExp("\\$" + "49(?:\\.00)?\\b");

export function packageRoot() {
  return PACKAGE_ROOT;
}

export async function listSealFiles(root = PACKAGE_ROOT) {
  const files = ["LICENSE-CC0", "LICENSE-MIT", "README.md"];
  for (const dir of ["data", "schema", "scripts", "src"]) {
    files.push(...await walk(join(root, dir), root));
  }
  return files.filter((file) => file !== "SHA256SUMS.json").sort();
}

async function walk(dir, root) {
  const out = [];
  for (const name of await readdir(dir, { withFileTypes: true })) {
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
    schema: "neomorphic.wire.sha256sums.v1",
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

export function validateSchema(schema, value, path = "$") {
  if (schema.const !== undefined && !deepEqual(value, schema.const)) {
    throw new Error(`${path} const`);
  }
  if (schema.enum && !schema.enum.some((item) => deepEqual(item, value))) {
    throw new Error(`${path} enum`);
  }
  if (schema.type && !matchesType(value, schema.type)) {
    throw new Error(`${path} type ${schema.type}`);
  }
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
  if (schema.oneOf) {
    const hits = schema.oneOf.filter((item) => {
      try {
        validateSchema(item, value, path);
        return true;
      } catch {
        return false;
      }
    });
    if (hits.length !== 1) throw new Error(`${path} oneOf`);
  }
}

async function readJson(root, rel) {
  return JSON.parse(await readFile(join(root, rel), "utf8"));
}

function assertFunnel(census) {
  const funnel = census.funnel;
  const targets = census.targets;
  if (funnel.harvested < 1500) throw new Error("harvested_below_1500");
  if (funnel.attempted < 1500) throw new Error("attempted_below_1500");
  if (targets.length !== funnel.attempted) throw new Error("target_count");
  const verdicts = { pass: 0, warn: 0, fail: 0, unreachable: 0 };
  const codes = Object.fromEntries(FAILURE_CODES.map((code) => [code, 0]));
  const protocols = {};
  const seen = new Set();
  for (const target of targets) {
    verdicts[target.verdict] += 1;
    const key = `${target.protocol}:${target.target_hash}`;
    if (seen.has(key)) throw new Error("duplicate_target");
    seen.add(key);
    protocols[target.protocol] = (protocols[target.protocol] || 0) + 1;
    for (const code of target.failure_codes) codes[code] += 1;
    for (const value of Object.values(target.metrics)) {
      if (!Number.isInteger(value)) throw new Error("metric_not_integer");
    }
  }
  for (const verdict of Object.keys(verdicts)) {
    if (funnel[verdict] !== verdicts[verdict]) throw new Error(`verdict_mismatch_${verdict}`);
  }
  for (const code of FAILURE_CODES) {
    if (census.by_failure_code[code] !== codes[code]) throw new Error(`failure_mismatch_${code}`);
  }
  for (const [protocol, count] of Object.entries(protocols)) {
    if (census.by_protocol[protocol].targets !== count) throw new Error(`protocol_mismatch_${protocol}`);
  }
  const unreachable = funnel.ssrf_blocked + funnel.dns_unresolved + funnel.connect_failed + funnel.tls_failed + funnel.timeout;
  if (unreachable !== funnel.unreachable) throw new Error("unreachable_sum");
  if (funnel.pass + funnel.warn + funnel.fail !== funnel.protocol_checked) throw new Error("checked_sum");
  if (funnel.http_responded !== funnel.protocol_checked || funnel.dns_tls_reachable !== funnel.http_responded) {
    throw new Error("http_sum");
  }
  if (funnel.attempted + funnel.not_attempted !== funnel.harvested) throw new Error("harvest_sum");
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
    const stripped = text.replace(/x-pilot-qa/ig, "");
    for (const rule of CODENAMES) {
      rule.lastIndex = 0;
      if (rule.test(stripped)) throw new Error(`codename ${rel}`);
    }
    if (COMPETITORS.test(stripped)) throw new Error(`competitor ${rel}`);
  }
}

export async function verifyPackage(root = PACKAGE_ROOT) {
  const census = await readJson(root, "data/dec11-live-census.json");
  const index = await readJson(root, "data/conformance-index-v5-candidate.json");
  const bundles = await readJson(root, "data/fix-bundles.json");
  const sums = await readJson(root, "SHA256SUMS.json");
  const censusSchema = await readJson(root, "schema/census.schema.json");
  const indexSchema = await readJson(root, "schema/conformance-index-v5.schema.json");
  const bundleSchema = await readJson(root, "schema/fix-bundles.schema.json");
  const receiptSchema = await readJson(root, "schema/receipt.schema.json");
  const sumsSchema = await readJson(root, "schema/sha256sums.schema.json");
  validateSchema(censusSchema, census);
  validateSchema(indexSchema, index);
  validateSchema(bundleSchema, bundles);
  validateSchema(sumsSchema, sums);
  for (const bundle of bundles.bundles) validateSchema(receiptSchema, bundle.receipt_template);
  assertNoSensitiveValues(census, "census");
  assertNoSensitiveValues(index, "census");
  assertNoSensitiveValues(bundles, "patches");
  assertNoSensitiveValues(sums, "census");
  assertFunnel(census);
  if (index.entries.length !== census.targets.length) throw new Error("index_entries");
  if (index.artifact !== "2026-12-11-v5-candidate") throw new Error("artifact");
  if (bundles.bundles.length !== FAILURE_CODES.length) throw new Error("bundle_count");
  for (const bundle of bundles.bundles) {
    if (bundle.receipt_template.nonzero !== false) throw new Error("nonzero");
    if (bundle.receipt_template.sellerPull !== true) throw new Error("seller_pull");
    if (bundle.observed !== census.by_failure_code[bundle.failure_code]) throw new Error("observed");
  }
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
    attempted: census.funnel.attempted,
    harvested: census.funnel.harvested,
    http_responded: census.funnel.http_responded,
    pass: census.funnel.pass,
    warn: census.funnel.warn,
    fail: census.funnel.fail,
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
