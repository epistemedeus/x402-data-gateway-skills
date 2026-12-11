import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import { publicCopyFindings } from "../src/anonymize.mjs";
import { CLAWHUB_CATEGORY_SLUGS } from "../src/clawhub-rules.mjs";
import { auditRepo } from "../src/repo-auditor.mjs";
import { validateSchema, verifyPackage } from "../scripts/verify.mjs";

const packageRoot = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(packageRoot, "../..");

function addTree(abs, allow) {
  if (statSync(abs).isDirectory()) {
    for (const name of readdirSync(abs)) addTree(path.join(abs, name), allow);
    return;
  }
  allow.add(path.relative(packageRoot, abs).split(path.sep).join("/"));
}

test("verify.mjs accepts the sealed snapshot and schemas", () => {
  const failures = verifyPackage(packageRoot);
  assert.deepEqual(failures, []);
  const child = spawnSync(process.execPath, ["scripts/verify.mjs"], {
    cwd: packageRoot,
    encoding: "utf8",
  });
  assert.equal(child.status, 0, child.stderr);
  assert.match(child.stdout, /verify ok/);
});

test("snapshot matches the schema, the live contract, and a fresh skills audit", () => {
  const snapshot = JSON.parse(readFileSync(path.join(packageRoot, "data", "dec11-skill-discovery-snapshot.json"), "utf8"));
  const schema = JSON.parse(readFileSync(path.join(packageRoot, "schema", "discovery-snapshot.schema.json"), "utf8"));
  const auditSchema = JSON.parse(readFileSync(path.join(packageRoot, "schema", "audit-report.schema.json"), "utf8"));
  assert.deepEqual(validateSchema(schema, snapshot), []);
  assert.deepEqual(validateSchema(auditSchema, snapshot.localAudit), []);
  assert.deepEqual(
    snapshot.clawhub.categories.categories.map((row) => row.slug),
    [...CLAWHUB_CATEGORY_SLUGS],
  );
  assert.equal(snapshot.clawhub.trending.rankingVersion, "skills-trending-v6");
  assert.equal(snapshot.clawhub.trending.windowHours, 24);
  assert.equal(snapshot.context7.v2.status, 200);
  assert.equal(snapshot.context7.v3.status, 200);
  assert.equal(snapshot.context7.v2.resultCount > 0, true);
  assert.equal(snapshot.skillsSh.oidcRequired, true);
  assert.equal(snapshot.skillsSh.views.length, 3);
  for (const view of snapshot.skillsSh.views) {
    assert.equal(view.status, 401);
    assert.equal(view.error, "authentication_required");
  }
  const mcp = snapshot.clawhub.search.rows.find((row) => row.slug === "mcp");
  const mcporter = snapshot.clawhub.search.rows.find((row) => row.slug === "mcporter");
  assert.equal(Number.isInteger(mcp.score), true);
  assert.equal(Number.isInteger(mcporter.score), true);
  assert.equal(snapshot.clawhub.search.mcpScore, mcp.score);
  assert.equal(snapshot.clawhub.search.mcporterScore, mcporter.score);
  assert.equal(snapshot.clawhub.divergence.intersection < snapshot.clawhub.divergence.union, true);
  const fresh = auditRepo(repoRoot, { include: ["skills"] });
  assert.deepEqual(fresh, snapshot.localAudit);
  const text = readFileSync(path.join(packageRoot, "data", "dec11-skill-discovery-snapshot.json"), "utf8");
  assert.deepEqual(publicCopyFindings(text), []);
});

test("npm pack dry run ships the allowlist and leaves tests out", () => {
  const pkg = JSON.parse(readFileSync(path.join(packageRoot, "package.json"), "utf8"));
  const allow = new Set(["package.json"]);
  for (const entry of pkg.files) addTree(path.join(packageRoot, entry), allow);
  const child = spawnSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], {
    cwd: packageRoot,
    encoding: "utf8",
  });
  assert.equal(child.status, 0, child.stderr);
  const parsed = JSON.parse(child.stdout);
  const doc = Array.isArray(parsed) ? parsed[0] : parsed;
  const packed = doc.files.map((file) => String(file.path || file).replace(/^package\//, "")).sort();
  for (const rel of packed) {
    assert.equal(rel.startsWith("test/") || rel.includes("/test/"), false, rel);
    assert.equal(allow.has(rel), true, rel);
    const text = readFileSync(path.join(packageRoot, rel), "utf8");
    const allowContact = rel === "README.md" || rel === "package.json";
    assert.deepEqual(publicCopyFindings(text, { allowContact }), [], rel);
  }
  assert.deepEqual(packed, [...allow].sort());
});
