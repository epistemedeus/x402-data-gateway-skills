#!/usr/bin/env node
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { encodeValidationResponse } from "../src/abi-encode.mjs";
import { sealBenchmark } from "../src/harvest-8004scan.mjs";
import { keccak256 } from "../src/keccak256.mjs";
import { validateWire } from "../src/validate.mjs";
import { buildChecksums } from "../scripts/verify.mjs";
import { stableStringify } from "../src/anonymize.mjs";
import { writeFile } from "node:fs/promises";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const [command, arg, ...rest] = process.argv.slice(2);

function flag(name) {
  const index = rest.indexOf(name);
  if (index < 0) return "";
  return rest[index + 1] || "";
}

function usage() {
  console.error("Usage: erc8004-wire-validator <validate|encode-calldata|verify-receipt|benchmark> [path-or-url]");
  process.exitCode = 2;
}

if (command === "validate" && arg) {
  const result = await validateWire(arg, {
    allowLoopbackForTests: rest.includes("--allow-loopback"),
    responseUri: flag("--response-uri") || null,
    registry: flag("--registry") || null,
  });
  console.log(JSON.stringify(result, null, 2));
} else if (command === "encode-calldata" && arg) {
  const input = JSON.parse(await readFile(arg, "utf8"));
  const registry = flag("--registry") || input.registry || null;
  const encoded = encodeValidationResponse({ ...input, registry });
  console.log(JSON.stringify(encoded, null, 2));
} else if (command === "verify-receipt" && arg) {
  const bundle = JSON.parse(await readFile(arg, "utf8"));
  const bytes = String(bundle.receiptBytes || "");
  const actual = keccak256(bytes);
  const parsed = JSON.parse(bytes);
  if (Object.prototype.hasOwnProperty.call(parsed, "responseHash") || bytes.includes("responseHash")) {
    console.error("response_hash_in_body");
    process.exitCode = 1;
  } else if (actual !== bundle.responseHash) {
    console.error("response_hash_mismatch");
    process.exitCode = 1;
  } else {
    console.log(JSON.stringify({ ok: true, responseHash: actual, score: parsed.score }));
  }
} else if (command === "benchmark") {
  const document = await sealBenchmark(root);
  const sums = await buildChecksums(root);
  await writeFile(join(root, "SHA256SUMS.json"), stableStringify(sums));
  console.log(JSON.stringify({
    ok: true,
    harvested: document.funnel.harvested,
    attempted: document.funnel.attempted,
    checked: document.funnel.checked,
    https_probes: document.funnel.https_probes,
  }));
} else {
  usage();
}
