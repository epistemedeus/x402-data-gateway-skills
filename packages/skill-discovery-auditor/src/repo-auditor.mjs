import { existsSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import { canonicalJson, sha256Hex } from "./anonymize.mjs";
import { CLAWHUB_CATEGORY_SLUGS, auditSkillFile } from "./clawhub-rules.mjs";
import { auditContext7File } from "./context7-rules.mjs";

function walkSkills(dir, out) {
  if (!existsSync(dir)) return;
  for (const name of readdirSync(dir)) {
    if (name === "node_modules" || name === ".git" || name === ".hg") continue;
    const abs = path.join(dir, name);
    const info = statSync(abs);
    if (info.isDirectory()) walkSkills(abs, out);
    else if (info.isFile() && name === "SKILL.md") out.push(abs);
  }
}

function context7Report(file) {
  if (!existsSync(file)) return { present: false };
  const audited = auditContext7File(file);
  return {
    present: true,
    ok: audited.ok,
    sha256: audited.sha256,
    findings: audited.findings,
    snippetDensity: audited.snippetDensity,
  };
}

export function auditRepo(dir, options = {}) {
  const roots = options.include?.length
    ? options.include.map((rel) => path.join(dir, rel))
    : [dir];
  const files = [];
  for (const root of roots) walkSkills(root, files);
  files.sort((a, b) => a.localeCompare(b));
  const skills = files.map((file) => auditSkillFile(file, dir));
  const byName = new Map();
  for (const skill of skills) {
    if (!skill.name) continue;
    const paths = byName.get(skill.name) ?? [];
    paths.push(skill.path);
    byName.set(skill.name, paths);
  }
  const slugCollisions = [...byName.entries()]
    .filter(([, skillPaths]) => skillPaths.length > 1)
    .map(([name, skillPaths]) => ({ name, paths: [...skillPaths].sort() }))
    .sort((a, b) => a.name.localeCompare(b.name));
  const usedSet = new Set(skills.flatMap((skill) => skill.categories));
  const installableCount = skills.filter((skill) => skill.installability === "installable").length;
  const context7 = context7Report(options.context7File ?? path.join(dir, "context7.json"));
  return {
    schemaVersion: "1.0.0",
    skillCount: skills.length,
    installableCount,
    blockedCount: skills.length - installableCount,
    skills,
    slugCollisions,
    categoryCoverage: {
      used: CLAWHUB_CATEGORY_SLUGS.filter((slug) => usedSet.has(slug)),
      missing: CLAWHUB_CATEGORY_SLUGS.filter((slug) => !usedSet.has(slug)),
    },
    context7,
    manifestSha256: sha256Hex(Buffer.from(canonicalJson(skills))),
  };
}
