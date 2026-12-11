import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const EM = Buffer.from([0xe2, 0x80, 0x94]);
const EN = Buffer.from([0xe2, 0x80, 0x93]);
const PRICE = ["$", "49"].join("");
const SPEC_ALIASES = [
  ["specVersion: ", '"', "1", ".", "0", '"'].join(""),
  ["specVersion: ", "'", "1", ".", "0", "'"].join(""),
  ['"', "specVersion", '": "', "1", ".", "0", '"'].join(""),
];
const COMPETITOR_NAMES = [
  String.fromCharCode(104, 121, 114, 111, 115),
  String.fromCharCode(112, 101, 101, 99),
  String.fromCharCode(112, 114, 111, 102, 111, 117, 110, 100),
  String.fromCharCode(112, 111, 115, 116, 104, 111, 103),
];
const PURE = [
  "src/keccak256.mjs",
  "src/sha256.mjs",
  "src/discovery.mjs",
  "src/x402-quote.mjs",
  "src/mpp-offers.mjs",
  "src/attribution.mjs",
  "src/index.mjs",
  "src/adapters/fetch.mjs",
  "src/adapters/express.mjs",
  "src/adapters/vercel.mjs",
];

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (name === "node_modules") continue;
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, out);
    else out.push(path);
  }
  return out;
}

function allowed(rel) {
  return rel === "package.json"
    || rel === "LICENSE"
    || rel === "README.md"
    || rel === "context7.json"
    || rel.startsWith("src/")
    || rel.startsWith("test/");
}

test("sources stay free of dashes, price leaks, runtime deps, and node imports on the edge path", () => {
  const pkg = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));
  assert.equal(pkg.license, "MIT");
  assert.equal(pkg.dependencies, undefined);
  assert.equal(pkg.optionalDependencies, undefined);
  assert.equal(pkg.peerDependencies, undefined);
  assert.match(pkg.engines.node, />=22/);
  const files = walk(root);
  assert.ok(files.length > 0);
  for (const path of files) {
    const bytes = readFileSync(path);
    assert.equal(bytes.includes(EM), false, path);
    assert.equal(bytes.includes(EN), false, path);
    const text = bytes.toString("utf8");
    assert.equal(text.includes(PRICE), false, path);
    for (const alias of SPEC_ALIASES) assert.equal(text.includes(alias), false, path);
    const lower = text.toLowerCase();
    for (const name of COMPETITOR_NAMES) assert.equal(lower.includes(name), false, path);
  }
  for (const rel of PURE) {
    const text = readFileSync(join(root, rel), "utf8");
    assert.equal(/(?:from|import)\s*["']node:/.test(text), false, rel);
  }
  const nodeAdapter = readFileSync(join(root, "src/adapters/node.mjs"), "utf8");
  const nodeSpecifiers = [...nodeAdapter.matchAll(/["']node:([^"']+)["']/g)].map((match) => match[1]);
  assert.deepEqual(nodeSpecifiers, ["http"]);
  assert.equal(readFileSync(join(root, "src/index.mjs"), "utf8").includes("adapters/node.mjs"), false);
});

test("npm pack ships only the public allowlist", () => {
  const raw = execFileSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, npm_config_loglevel: "error" },
  });
  const parsed = JSON.parse(raw.slice(raw.indexOf("[")));
  const entry = Array.isArray(parsed) ? parsed[0] : parsed;
  const files = entry.files.map((file) => String(file.path).replace(/^\.?\//, "").replace(/^package\//, ""));
  assert.ok(files.includes("package.json"));
  assert.ok(files.includes("LICENSE"));
  assert.ok(files.includes("README.md"));
  assert.ok(files.includes("context7.json"));
  assert.ok(files.includes("src/index.mjs"));
  assert.ok(files.includes("src/keccak256.mjs"));
  assert.ok(files.includes("src/adapters/fetch.mjs"));
  assert.ok(files.includes("test/discovery-parity.test.mjs"));
  for (const rel of files) {
    assert.equal(allowed(rel), true, rel);
    const text = readFileSync(join(root, rel), "utf8").toLowerCase();
    for (const name of COMPETITOR_NAMES) assert.equal(text.includes(name), false, rel);
  }
  assert.equal(entry.filename.includes("agent-rail-kit-0.1.0"), true);
});
