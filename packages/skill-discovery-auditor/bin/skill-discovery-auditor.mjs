#!/usr/bin/env node
import path from "node:path";
import { canonicalJson } from "../src/anonymize.mjs";
import { auditSkillFile } from "../src/clawhub-rules.mjs";
import { auditContext7File } from "../src/context7-rules.mjs";
import { auditRepo } from "../src/repo-auditor.mjs";

const [cmd, target] = process.argv.slice(2);

function usage() {
  console.error(
    "Usage: skill-discovery-auditor <audit-repo|audit-skill|audit-context7|snapshot|verify> [path]",
  );
  process.exit(2);
}

if (!cmd) usage();

if (cmd === "snapshot") {
  const { main } = await import("../scripts/run-snapshot.mjs");
  await main();
} else if (cmd === "verify") {
  const { main } = await import("../scripts/verify.mjs");
  await main();
} else if (!target) {
  usage();
} else if (cmd === "audit-skill") {
  const report = auditSkillFile(path.resolve(target));
  process.stdout.write(canonicalJson(report));
  process.exit(report.installability === "installable" ? 0 : 1);
} else if (cmd === "audit-context7") {
  const report = auditContext7File(path.resolve(target));
  process.stdout.write(canonicalJson(report));
  process.exit(report.ok ? 0 : 1);
} else if (cmd === "audit-repo") {
  const report = auditRepo(path.resolve(target));
  process.stdout.write(canonicalJson(report));
  const blocked = report.blockedCount > 0 || report.slugCollisions.length > 0 || (report.context7.present && !report.context7.ok);
  process.exit(blocked ? 1 : 0);
} else {
  usage();
}
