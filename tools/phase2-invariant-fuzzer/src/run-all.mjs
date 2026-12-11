// Runs suites A, B, and C and writes reports/fuzz-proof-summary.json.
// This harness does not open a pull request and does not post results.

import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { SUPERSEDED, checkoutTargets } from "./checkout-targets.mjs";
import { DEFAULT_SEED } from "./prng.mjs";
import { runSuiteA } from "./suite-a-attribution.mjs";
import { runSuiteB } from "./suite-b-url-openapi.mjs";
import { CANONICAL_SPEC_VERSION, runSuiteC } from "./suite-c-crosshost-copy.mjs";

const root = dirname(dirname(fileURLToPath(import.meta.url)));

function arg(name) {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : "";
}

const seed = Number(arg("--seed") || process.env.FUZZ_SEED || DEFAULT_SEED);
const copyCheck = arg("--copy-check");
const checkouts = checkoutTargets();
const suiteA = await runSuiteA(checkouts, seed);
const suiteB = await runSuiteB(checkouts, seed);
const suiteC = await runSuiteC(checkouts, seed, { copyCheck });
const findings = [...suiteA.findings, ...suiteB.findings, ...suiteC.findings];

const summary = {
  seed,
  posted: false,
  pr_submitted: false,
  generated_at: new Date().toISOString(),
  canonical_spec_version: CANONICAL_SPEC_VERSION,
  superseded: SUPERSEDED,
  checkouts: checkouts.repos.map((repo) => ({
    id: repo.id,
    source: repo.source,
    error: repo.error,
    base: repo.base,
    missing: repo.missing,
    branches: repo.branches.map((branch) => ({
      name: branch.name,
      sha: branch.sha,
      mergeBase: branch.mergeBase,
    })),
  })),
  suites: {
    A: suiteA,
    B: suiteB,
    C: suiteC,
  },
  totals: {
    cases: suiteA.cases + suiteB.cases + suiteC.cases,
    passed: suiteA.passed + suiteB.passed + suiteC.passed,
    failed: suiteA.failed + suiteB.failed + suiteC.failed,
    drift_cases: suiteA.drift_cases + suiteB.drift_cases + suiteC.drift_cases,
    findings: findings.length,
  },
  findings,
};

const reportDir = join(root, "reports");
mkdirSync(reportDir, { recursive: true });
writeFileSync(join(reportDir, "fuzz-proof-summary.json"), `${JSON.stringify(summary, null, 2)}\n`);
const brief = {
  cases: summary.totals.cases,
  passed: summary.totals.passed,
  failed: summary.totals.failed,
  drift_cases: summary.totals.drift_cases,
  findings: findings.map((finding) => ({
    id: finding.id,
    class: finding.class,
    severity: finding.severity,
    cases: finding.cases,
    targets: finding.targets,
  })),
};
console.log(JSON.stringify(brief, null, 2));
if (summary.totals.cases < 10000) process.exitCode = 2;
