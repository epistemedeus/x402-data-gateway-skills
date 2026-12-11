import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { lintSkill } from "../src/skill.mjs";

const ROOT = new URL("..", import.meta.url).pathname;
const EM = String.fromCharCode(0x2014);
const EN = String.fromCharCode(0x2013);
const PRICE = `${"$"}49`;
const BAD_CONTACT = [`contact@${"samedaydesk.com"}`, `support@${"ein.llc"}`, `Neomorphic ${"LLC"}`];
const PUBLIC = ["README.md", "action.yml", "package.json", "SKILL.md", "context7.json", "src/skill.mjs"];
const NAMES = ["Chat" + "GPT", "Open" + "AI", "Anthrop" + "ic", "Cla" + "ude", "Str" + "ipe", "Coin" + "base", "Payon" + "eer", "At" + "las", "Pil" + "ot"];

function walk(dir, files = []) {
  for (const name of readdirSync(dir)) {
    if (name === "node_modules") continue;
    const path = join(dir, name);
    const stat = statSync(path);
    if (stat.isDirectory()) walk(path, files);
    else files.push(path);
  }
  return files;
}

test("package text keeps the public invariants", () => {
  const files = walk(ROOT).filter((path) => !path.endsWith(".png"));
  const hits = [];
  for (const path of files) {
    const text = readFileSync(path, "utf8");
    if (text.includes(EM) || text.includes(EN)) hits.push(`dash ${path}`);
    if (text.includes(PRICE)) hits.push(`price ${path}`);
    for (const token of BAD_CONTACT) {
      if (text.includes(token)) hits.push(`contact ${path}`);
    }
  }
  assert.deepEqual(hits, []);
  const readme = readFileSync(join(ROOT, "README.md"), "utf8");
  assert.equal(readme.includes("contact@neomorphic.io"), true);
  for (const relative of PUBLIC) {
    const text = readFileSync(join(ROOT, relative), "utf8");
    for (const name of NAMES) {
      if (text.includes(name)) hits.push(`name ${relative} ${name}`);
    }
  }
  assert.deepEqual(hits, []);
  const skill = readFileSync(join(ROOT, "SKILL.md"), "utf8");
  assert.deepEqual(lintSkill(skill), []);
  const lock = readFileSync(join(ROOT, "package-lock.json"));
  const digest = createHash("sha256").update(lock).digest("hex");
  assert.equal(skill.includes(digest), true);
  const pkg = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
  assert.equal(pkg.dependencies.yaml, "2.8.3");
  assert.equal(pkg.license, "MIT");
});
