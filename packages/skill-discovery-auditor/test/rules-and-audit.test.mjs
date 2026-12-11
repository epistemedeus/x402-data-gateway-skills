import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import {
  collectForbiddenKeys,
  hasIpv4,
  hasWallet,
  normalizeKey,
  publicCopyFindings,
} from "../src/anonymize.mjs";
import { CLAWHUB_CATEGORY_SLUGS, auditSkillText } from "../src/clawhub-rules.mjs";
import { auditContext7Text, scoreLibrarySnippets, scoreSnippetRanks } from "../src/context7-rules.mjs";
import { jaccardOverlap, qaHeaderName, requestInit } from "../src/live-discovery.mjs";
import { auditRepo } from "../src/repo-auditor.mjs";

const AT = String.fromCharCode(64);
const EM = String.fromCharCode(0x2014);
const EN = String.fromCharCode(0x2013);
const repoRoot = path.resolve(import.meta.dirname, "../../..");
const miniRoot = path.join(import.meta.dirname, "fixtures", "mini-repo");

function skillDoc({ name = "sample-skill", description = "Check a public skill file before install.", category = "security", extra = "" } = {}) {
  return `---\nname: ${name}\ndescription: ${description}\ncategory: ${category}\n${extra}---\n\n# Check\n\nRead the file, then decide.\n`;
}

function countSkillFiles(dir) {
  let count = 0;
  for (const name of readdirSync(dir)) {
    const abs = path.join(dir, name);
    if (statSync(abs).isDirectory()) count += countSkillFiles(abs);
    else if (name === "SKILL.md") count += 1;
  }
  return count;
}

test("fourteen ClawHub slugs are the canonical set", () => {
  assert.deepEqual(CLAWHUB_CATEGORY_SLUGS, [
    "integrations",
    "automation",
    "research",
    "development",
    "productivity",
    "communication",
    "creative",
    "knowledge",
    "agents",
    "operations",
    "security",
    "finance",
    "lifestyle",
    "other",
  ]);
  for (const slug of CLAWHUB_CATEGORY_SLUGS) {
    const report = auditSkillText(skillDoc({ category: slug }), { dirName: "sample-skill" });
    assert.equal(report.installability, "installable", slug);
    assert.deepEqual(report.categories, [slug]);
    assert.deepEqual(report.findings, []);
  }
});

test("invalid category slug is rejected", () => {
  const report = auditSkillText(skillDoc({ category: "not-a-real-slug" }), { dirName: "sample-skill" });
  assert.equal(report.installability, "blocked");
  assert.ok(report.findings.includes("category_invalid"));
  assert.deepEqual(report.categories, []);
});

test("nested clawhub category slug is accepted", () => {
  const text = [
    "---",
    "name: sample-skill",
    "description: Check a public skill file before install.",
    "metadata:",
    "  clawhub:",
    "    category: agents",
    "---",
    "",
    "# Check",
    "",
    "Read the file, then decide.",
    "",
  ].join("\n");
  const report = auditSkillText(text, { dirName: "sample-skill" });
  assert.equal(report.installability, "installable");
  assert.deepEqual(report.categories, ["agents"]);
});

test("U+202A and the other bidi and control ranges are rejected", () => {
  for (const code of [0x202a, 0x202e, 0x2066, 0x2069, 0x200b, 0x200f, 0xfeff]) {
    const description = "Check a public skill file before install." + String.fromCharCode(code);
    const report = auditSkillText(skillDoc({ description }), { dirName: "sample-skill" });
    assert.ok(report.findings.includes("bidi_or_control"), "U+" + code.toString(16));
    assert.equal(report.installability, "blocked");
    assert.equal(JSON.stringify(report).includes(String.fromCharCode(code)), false);
  }
});

test("secret markers, price token, dashes, email, ipv4, and wallet are rejected", () => {
  const secret = auditSkillText(
    skillDoc({ extra: "" }) + "-----BEGIN " + "PRIVATE KEY-----\n",
    { dirName: "sample-skill" },
  );
  assert.ok(secret.findings.includes("secret"));

  const price = auditSkillText(
    skillDoc({ description: "Check a public skill file before install. " + "$" + "49" }),
    { dirName: "sample-skill" },
  );
  assert.ok(price.findings.includes("price_token"));
  assert.equal(JSON.stringify(price).includes("$" + "49"), false);

  const dash = auditSkillText(skillDoc({ description: "Check a public file" + EN + " then install." }), {
    dirName: "sample-skill",
  });
  assert.ok(dash.findings.includes("en_dash"));
  assert.equal(JSON.stringify(dash).includes(EN), false);

  const em = auditSkillText(skillDoc({ description: "Check a public file" + EM + " then install." }), {
    dirName: "sample-skill",
  });
  assert.ok(em.findings.includes("em_dash"));

  const email = "user" + AT + "example.com";
  const mailed = auditSkillText(skillDoc() + email + "\n", { dirName: "sample-skill" });
  assert.ok(mailed.findings.includes("email"));
  assert.equal(JSON.stringify(mailed).includes(AT), false);

  const wide = auditSkillText(skillDoc() + "user" + String.fromCharCode(0xff20) + "example.com\n", {
    dirName: "sample-skill",
  });
  assert.ok(wide.findings.includes("email"));

  const addressed = auditSkillText(skillDoc() + "203.0.113.10\n", { dirName: "sample-skill" });
  assert.ok(addressed.findings.includes("ipv4"));
  assert.equal(JSON.stringify(addressed).includes("203.0.113.10"), false);

  const wallet = "0x" + "ab".repeat(20);
  const walled = auditSkillText(skillDoc() + wallet + "\n", { dirName: "sample-skill" });
  assert.ok(walled.findings.includes("wallet"));
  assert.equal(hasWallet(JSON.stringify(walled)), false);
});

test("forbidden personal-data keys are rejected in frontmatter and nested values", () => {
  assert.equal(normalizeKey("from_address"), normalizeKey("fromAddress"));
  assert.deepEqual(
    collectForbiddenKeys({
      notes: [{ pay_to: "x" }],
      user_Id: "y",
      "E-mail": "z",
      "source-ips": ["a"],
    }),
    ["email", "payTo", "source_ips", "userId"],
  );
  const text = [
    "---",
    "name: sample-skill",
    "description: Check a public skill file before install.",
    "category: security",
    "metadata:",
    "  userId: abc",
    "---",
    "",
    "# Check",
    "",
    "Read the file, then decide.",
    "",
  ].join("\n");
  const report = auditSkillText(text, { dirName: "sample-skill" });
  assert.ok(report.findings.includes("forbidden_pii"));
  assert.equal(report.installability, "blocked");
});

test("context7.json validation and snippet density", () => {
  const valid = {
    projectTitle: "Mini skill repo",
    description: "Sample skills for the discovery auditor.",
    folders: ["skills/good-security"],
    excludeFolders: ["experiments"],
    rules: ["Keep category slugs inside the canonical list."],
  };
  const ok = auditContext7Text(JSON.stringify(valid));
  assert.equal(ok.ok, true);
  assert.equal(ok.snippetDensity.ruleCount, 1);
  assert.ok(["sparse", "moderate", "dense"].includes(ok.snippetDensity.band));

  const missing = auditContext7Text(JSON.stringify({ ...valid, projectTitle: "" }));
  assert.equal(missing.ok, false);
  assert.ok(missing.findings.includes("schema_invalid"));

  const broken = auditContext7Text("{");
  assert.equal(broken.ok, false);
  assert.ok(broken.findings.includes("invalid_json"));
  assert.equal(broken.snippetDensity, null);

  const bidi = auditContext7Text(JSON.stringify({ ...valid, description: "Sample" + String.fromCharCode(0x202a) }));
  assert.ok(bidi.findings.includes("bidi_or_control"));

  const dashed = auditContext7Text(JSON.stringify({ ...valid, rules: ["Keep the list" + EM] }));
  assert.ok(dashed.findings.includes("em_dash"));

  const keyed = auditContext7Text(JSON.stringify({ ...valid, userId: "abc" }));
  assert.ok(keyed.findings.includes("forbidden_pii"));

  const secret = auditContext7Text(
    JSON.stringify({ ...valid, rules: ["-----BEGIN " + "PRIVATE KEY-----"] }),
  );
  assert.ok(secret.findings.includes("secret"));

  assert.equal(scoreLibrarySnippets({ totalSnippets: 1000, totalTokens: 1000 }).snippetsPerThousandTokens, 1000);
  assert.equal(scoreLibrarySnippets({ totalSnippets: 5, totalTokens: 0 }).snippetsPerThousandTokens, 0);
  assert.deepEqual(scoreSnippetRanks([3, 1, 8]), { count: 3, min: 1, max: 8 });
  assert.deepEqual(scoreSnippetRanks([]), { count: 0, min: null, max: null });
});

test("repo auditor checks collisions, coverage, and context7 on a sample repo", () => {
  const report = auditRepo(miniRoot);
  assert.equal(report.skillCount, 4);
  assert.equal(report.installableCount, 3);
  assert.equal(report.blockedCount, 1);
  assert.deepEqual(report.slugCollisions, [
    {
      name: "shared-name",
      paths: ["skills/other-copy/SKILL.md", "skills/shared-name/SKILL.md"],
    },
  ]);
  const other = report.skills.find((skill) => skill.path === "skills/other-copy/SKILL.md");
  assert.deepEqual(other.findings, ["name_dir_mismatch"]);
  assert.deepEqual(report.categoryCoverage.used, ["research", "security", "finance"]);
  assert.equal(report.categoryCoverage.missing.length, 11);
  assert.equal(report.context7.present, true);
  assert.equal(report.context7.ok, true);
  assert.equal(report.context7.snippetDensity.folderCount, 2);
  const again = auditRepo(miniRoot);
  assert.deepEqual(again, report);
});

test("repo auditor reads this repository skills directory without copying skill text", () => {
  const report = auditRepo(repoRoot, { include: ["skills"] });
  const skillsDir = path.join(repoRoot, "skills");
  assert.equal(report.skillCount, countSkillFiles(skillsDir));
  assert.equal(report.skillCount > 0, true);
  assert.equal(report.skills.some((skill) => skill.findings.includes("frontmatter_invalid")), false);
  assert.equal(report.skills.every((skill) => skill.findings.includes("category_missing")), true);
  assert.equal(report.installableCount, 0);
  assert.equal(report.slugCollisions.length, 0);
  assert.equal(report.context7.present, true);
  assert.equal(report.context7.ok, false);
  assert.ok(report.context7.findings.includes("email"));
  assert.equal(report.context7.snippetDensity.band, "dense");
  assert.deepEqual(report.categoryCoverage.used, []);
  assert.equal(report.categoryCoverage.missing.length, CLAWHUB_CATEGORY_SLUGS.length);
  for (const skill of report.skills) {
    assert.equal(skill.name, path.basename(path.dirname(skill.path)));
    assert.equal(skill.path.startsWith("skills/"), true);
  }
  const web = report.skills.find((skill) => skill.path === "skills/web-extract/SKILL.md");
  const commerce = report.skills.find((skill) => skill.path === "skills/samedaydesk-machine-commerce/SKILL.md");
  assert.deepEqual(web.findings, ["category_missing"]);
  assert.ok(commerce.findings.includes("en_dash"));
  assert.equal(report.skills.some((skill) => skill.findings.includes("email")), true);
  const packed = JSON.stringify(report);
  assert.equal(packed.includes(AT), false);
  assert.equal(packed.includes(EM), false);
  assert.equal(packed.includes(EN), false);
  assert.equal(packed.includes("N-BTY"), false);
  assert.equal(packed.includes("n-bty"), false);
  assert.equal(packed.includes("owner QA"), false);
  assert.deepEqual(publicCopyFindings(packed), []);
  assert.equal(hasIpv4(packed), false);
  assert.equal(hasWallet(packed), false);
  assert.deepEqual(auditRepo(repoRoot, { include: ["skills"] }), report);
});

test("catalog reads are GET with a QA marker and no authorization header", () => {
  const init = requestInit();
  assert.equal(init.method, "GET");
  assert.equal(init.headers.Authorization, undefined);
  assert.equal(init.headers[qaHeaderName()], "1");
  const expected = "X-" + String.fromCharCode(80, 105, 108, 111, 116) + "-QA";
  assert.equal(qaHeaderName(), expected);
  assert.deepEqual(jaccardOverlap(["alpha", "beta"], ["beta", "gamma"]), {
    downloadsCount: 2,
    trendingCount: 2,
    intersection: 1,
    union: 3,
    ratio: "0.333333",
    overlap: ["beta"],
  });
});

test("package metadata stays dependency free", () => {
  const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
  assert.equal(pkg.name, "@neomorphic/skill-discovery-auditor");
  assert.equal(pkg.license, "MIT OR CC0-1.0");
  assert.equal(pkg.engines.node, ">=22");
  assert.equal(pkg.dependencies, undefined);
  assert.equal(pkg.devDependencies, undefined);
  assert.equal(pkg.files.includes("test"), false);
});
