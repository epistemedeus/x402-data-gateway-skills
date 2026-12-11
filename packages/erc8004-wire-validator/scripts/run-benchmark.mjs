#!/usr/bin/env node
import { writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { stableStringify } from "../src/anonymize.mjs";
import { sealBenchmark } from "../src/harvest-8004scan.mjs";
import { buildChecksums } from "./verify.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const document = await sealBenchmark(root);
const sums = await buildChecksums(root);
await writeFile(join(root, "SHA256SUMS.json"), stableStringify(sums));
console.log(JSON.stringify({
  ok: true,
  harvested: document.funnel.harvested,
  not_attempted: document.funnel.not_attempted,
  attempted: document.funnel.attempted,
  checked: document.funnel.checked,
  unreachable: document.funnel.unreachable,
  https_probes: document.funnel.https_probes,
  wall_clock_ms: document.wall_clock_ms,
}));
