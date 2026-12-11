import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  canonicalJson,
  collectForbiddenKeys,
  publicCopyFindings,
  sha256Hex,
} from "../src/anonymize.mjs";
import { CLAWHUB_CATEGORY_SLUGS } from "../src/clawhub-rules.mjs";
import { jaccardOverlap } from "../src/live-discovery.mjs";

const packageRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT_FILES = ["LICENSE-CC0", "LICENSE-MIT", "README.md"];
const SEAL_DIRS = ["bin", "data", "schema", "src"];

function jsonType(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return "array";
  if (typeof value === "number") return Number.isInteger(value) ? "integer" : "number";
  return typeof value;
}

function same(left, right) {
  return Object.is(left, right);
}

export function validateSchema(schema, value, at = "$") {
  const errors = [];
  check(schema, value, at, errors);
  return errors;
}

function check(schema, value, at, errors) {
  if (Object.prototype.hasOwnProperty.call(schema, "const") && !same(value, schema.const)) {
    errors.push(at + " const");
  }
  if (schema.enum && !schema.enum.some((item) => same(item, value))) errors.push(at + " enum");
  const types = schema.type == null ? null : Array.isArray(schema.type) ? schema.type : [schema.type];
  const actual = jsonType(value);
  if (types && !types.some((type) => type === actual || (type === "number" && actual === "integer"))) {
    errors.push(at + " type");
    return;
  }
  if (actual === "string") {
    if (schema.minLength != null && value.length < schema.minLength) errors.push(at + " minLength");
    if (schema.maxLength != null && value.length > schema.maxLength) errors.push(at + " maxLength");
    if (schema.pattern && !new RegExp(schema.pattern, "u").test(value)) errors.push(at + " pattern");
    return;
  }
  if (actual === "integer" || actual === "number") {
    if (schema.minimum != null && value < schema.minimum) errors.push(at + " minimum");
    if (schema.maximum != null && value > schema.maximum) errors.push(at + " maximum");
    return;
  }
  if (actual === "boolean" || actual === "null") return;
  if (actual === "array") {
    if (schema.minItems != null && value.length < schema.minItems) errors.push(at + " minItems");
    if (schema.maxItems != null && value.length > schema.maxItems) errors.push(at + " maxItems");
    if (schema.items) {
      value.forEach((item, index) => check(schema.items, item, at + "[" + index + "]", errors));
    }
    return;
  }
  if (actual === "object") {
    const props = schema.properties || {};
    for (const key of schema.required || []) {
      if (!Object.prototype.hasOwnProperty.call(value, key)) errors.push(at + "." + key + " required");
    }
    for (const key of Object.keys(value)) {
      if (props[key]) check(props[key], value[key], at + "." + key, errors);
      else if (schema.additionalProperties === false) errors.push(at + "." + key + " additional");
      else if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
        check(schema.additionalProperties, value[key], at + "." + key, errors);
      }
    }
  }
}

function walkFiles(dir, root, out, { skip = new Set() } = {}) {
  if (!existsSync(dir)) return;
  for (const name of readdirSync(dir)) {
    if (name === "node_modules" || name === ".git" || skip.has(name)) continue;
    const abs = path.join(dir, name);
    const info = statSync(abs);
    if (info.isDirectory()) walkFiles(abs, root, out, { skip });
    else if (info.isFile()) out.push(path.relative(root, abs).split(path.sep).join("/"));
  }
}

export function sealedPaths(root = packageRoot) {
  const files = ROOT_FILES.filter((name) => existsSync(path.join(root, name)));
  for (const dir of SEAL_DIRS) walkFiles(path.join(root, dir), root, files);
  return files.sort();
}

export function writeSums(root = packageRoot) {
  const files = sealedPaths(root).map((rel) => ({
    path: rel,
    sha256: sha256Hex(readFileSync(path.join(root, rel))),
  }));
  writeFileSync(path.join(root, "SHA256SUMS.json"), canonicalJson({ algorithm: "sha256", files }));
}

function loadJson(root, rel) {
  return JSON.parse(readFileSync(path.join(root, rel), "utf8"));
}

function allowContact(rel) {
  return rel === "README.md" || rel === "package.json";
}

function checkSnapshot(snapshot, failures) {
  const slugs = snapshot.clawhub?.categories?.categories?.map((row) => row.slug) ?? [];
  if (slugs.join("\n") !== CLAWHUB_CATEGORY_SLUGS.join("\n")) failures.push("category slug order");
  const audit = snapshot.localAudit;
  if (!audit) {
    failures.push("local audit missing");
    return;
  }
  if (audit.skillCount !== audit.skills.length) failures.push("skillCount");
  if (audit.installableCount + audit.blockedCount !== audit.skillCount) failures.push("installable count");
  for (const skill of audit.skills) {
    const expect = skill.findings.length === 0 ? "installable" : "blocked";
    if (skill.installability !== expect) failures.push("installability " + skill.path);
  }
  const used = new Set(audit.categoryCoverage.used);
  const missing = new Set(audit.categoryCoverage.missing);
  if (used.size + missing.size !== CLAWHUB_CATEGORY_SLUGS.length) failures.push("category coverage");
  for (const slug of CLAWHUB_CATEGORY_SLUGS) {
    if (used.has(slug) === missing.has(slug)) failures.push("category partition " + slug);
  }
  const manifest = sha256Hex(Buffer.from(canonicalJson(audit.skills)));
  if (manifest !== audit.manifestSha256) failures.push("manifest hash");
  const divergence = jaccardOverlap(
    snapshot.clawhub.downloads.rows.map((row) => row.slug),
    snapshot.clawhub.trending.rows.map((row) => row.slug),
  );
  if (canonicalJson(divergence) !== canonicalJson(snapshot.clawhub.divergence)) {
    failures.push("jaccard");
  }
  const mcp = snapshot.clawhub.search.rows.find((row) => row.slug === "mcp");
  const mcporter = snapshot.clawhub.search.rows.find((row) => row.slug === "mcporter");
  if (!mcp || mcp.score !== snapshot.clawhub.search.mcpScore) failures.push("mcp score");
  if (!mcporter || mcporter.score !== snapshot.clawhub.search.mcporterScore) failures.push("mcporter score");
  const probes = [
    snapshot.clawhub.categories,
    snapshot.clawhub.downloads,
    snapshot.clawhub.trending,
    snapshot.clawhub.search,
    snapshot.context7.v2,
    snapshot.context7.v3,
    ...snapshot.skillsSh.views,
  ];
  for (const probe of probes) {
    if (!String(probe.date).includes("11 Dec 2026")) failures.push("http date");
  }
}

export function verifyPackage(root = packageRoot) {
  const failures = [];
  const sums = loadJson(root, "SHA256SUMS.json");
  const sumsSchema = loadJson(root, "schema/sha256sums.schema.json");
  const snapshotSchema = loadJson(root, "schema/discovery-snapshot.schema.json");
  const auditSchema = loadJson(root, "schema/audit-report.schema.json");
  for (const error of validateSchema(sumsSchema, sums)) failures.push("sums schema " + error);
  const expected = sealedPaths(root);
  const listed = (sums.files || []).map((file) => file.path);
  if (listed.join("\n") !== expected.join("\n")) failures.push("sealed path list");
  for (const file of sums.files || []) {
    const abs = path.join(root, file.path);
    if (!existsSync(abs)) {
      failures.push("missing " + file.path);
      continue;
    }
    if (sha256Hex(readFileSync(abs)) !== file.sha256) failures.push("hash " + file.path);
  }
  const snapshot = loadJson(root, "data/dec11-skill-discovery-snapshot.json");
  for (const error of validateSchema(snapshotSchema, snapshot)) failures.push("snapshot schema " + error);
  for (const error of validateSchema(auditSchema, snapshot.localAudit)) failures.push("audit schema " + error);
  checkSnapshot(snapshot, failures);

  const files = [];
  walkFiles(root, root, files, { skip: new Set(["test", "node_modules", ".git"]) });
  for (const rel of files) {
    const abs = path.join(root, rel);
    const bytes = readFileSync(abs);
    if (bytes.includes(0)) continue;
    const text = bytes.toString("utf8");
    for (const code of publicCopyFindings(text, { allowContact: allowContact(rel) })) {
      failures.push(rel + " " + code);
    }
    if (rel.endsWith(".json")) {
      try {
        const forbidden = collectForbiddenKeys(JSON.parse(text));
        for (const key of forbidden) failures.push(rel + " forbidden " + key);
      } catch {
        failures.push(rel + " json");
      }
    }
  }
  return failures;
}

export async function main() {
  if (process.argv.includes("--seal")) writeSums(packageRoot);
  const failures = verifyPackage(packageRoot);
  if (failures.length) {
    console.error(failures.join("\n"));
    process.exit(1);
  }
  console.log("verify ok");
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main();
}
