import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { canonicalJson } from "../src/anonymize.mjs";
import { assembleSnapshot, captureLiveDiscovery } from "../src/live-discovery.mjs";
import { auditRepo } from "../src/repo-auditor.mjs";
import { verifyPackage, writeSums } from "./verify.mjs";

const packageRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = path.resolve(packageRoot, "../..");

export async function main() {
  const localAudit = auditRepo(repoRoot, { include: ["skills"] });
  const live = await captureLiveDiscovery();
  const snapshot = assembleSnapshot(live, localAudit);
  const destDir = path.join(packageRoot, "data");
  mkdirSync(destDir, { recursive: true });
  writeFileSync(path.join(destDir, "dec11-skill-discovery-snapshot.json"), canonicalJson(snapshot));
  writeSums(packageRoot);
  const failures = verifyPackage(packageRoot);
  if (failures.length) {
    console.error(failures.join("\n"));
    process.exit(1);
  }
  console.log(
    [
      "snapshot ok",
      "recordDay " + snapshot.recordDay,
      "categories " + snapshot.clawhub.categories.slugCount,
      "ranking " + snapshot.clawhub.trending.rankingVersion,
      "windowHours " + snapshot.clawhub.trending.windowHours,
      "jaccard " + snapshot.clawhub.divergence.ratio,
      "mcp " + snapshot.clawhub.search.mcpScore,
      "mcporter " + snapshot.clawhub.search.mcporterScore,
      "skills " + snapshot.localAudit.skillCount,
      "installable " + snapshot.localAudit.installableCount,
    ].join("\n"),
  );
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(error?.message || "snapshot failed");
    process.exit(1);
  });
}
