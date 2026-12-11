#!/usr/bin/env node
// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { readFileSync, writeFileSync } from "node:fs";
import { basename } from "node:path";
import { checkTarget, fixManifest, toSarif } from "../src/index.mjs";

const usage = `chatgpt-plugin-preflight

  check <manifest-or-url> [--remote <url>] [--json <file>] [--sarif <file>]
  fix <manifest> [--write]
  scan-remote <url> [--json <file>] [--sarif <file>]
  benchmark
  sarif <report.json> [--out <file>]
`;

function parseArgs(argv) {
  const flags = {};
  const positionals = [];
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--write") flags.write = true;
    else if (arg === "--json" || arg === "--sarif" || arg === "--remote" || arg === "--out") {
      const value = argv[i + 1];
      if (!value) throw new Error(`missing value for ${arg}`);
      flags[arg.slice(2)] = value;
      i += 1;
    } else if (arg.startsWith("--")) {
      throw new Error(`unknown flag ${arg}`);
    } else positionals.push(arg);
  }
  return { flags, positionals };
}

function emit(report, flags, artifactUri) {
  const text = `${JSON.stringify(report, null, 2)}\n`;
  if (flags.json) writeFileSync(flags.json, text);
  if (flags.sarif) {
    writeFileSync(flags.sarif, `${JSON.stringify(toSarif(report, { artifactUri }), null, 2)}\n`);
  }
  process.stdout.write(text);
}

async function main() {
  const [command, ...rest] = process.argv.slice(2);
  if (!command || command === "--help" || command === "-h") {
    process.stderr.write(usage);
    process.exit(command ? 0 : 2);
  }
  const { flags, positionals } = parseArgs(rest);
  if (command === "check") {
    const target = positionals[0];
    if (!target) throw new Error("manifest required");
    const spec = /^https?:\/\//i.test(target) ? target : JSON.parse(readFileSync(target, "utf8"));
    const report = await checkTarget(spec, { remote: flags.remote });
    emit(report, flags, /^https?:\/\//i.test(target) ? "remote" : basename(target));
    process.exit(report.ok ? 0 : 1);
  }
  if (command === "fix") {
    const target = positionals[0];
    if (!target) throw new Error("manifest required");
    const fixed = fixManifest(JSON.parse(readFileSync(target, "utf8")));
    const text = `${JSON.stringify(fixed.manifest, null, 2)}\n`;
    if (flags.write) writeFileSync(target, text);
    process.stdout.write(`${JSON.stringify({ changed: fixed.removals.length > 0, removals: fixed.removals, manifest: fixed.manifest }, null, 2)}\n`);
    return;
  }
  if (command === "scan-remote") {
    const target = positionals[0];
    if (!target) throw new Error("url required");
    const report = await checkTarget(target, {});
    emit(report, flags, "remote");
    process.exit(report.ok ? 0 : 1);
  }
  if (command === "benchmark") {
    const { runBenchmark } = await import("../scripts/run-benchmark.mjs");
    const summary = await runBenchmark();
    process.stdout.write(`${JSON.stringify(summary)}\n`);
    return;
  }
  if (command === "sarif") {
    const target = positionals[0];
    if (!target) throw new Error("report required");
    const report = JSON.parse(readFileSync(target, "utf8"));
    const text = `${JSON.stringify(toSarif(report, { artifactUri: basename(target) }), null, 2)}\n`;
    if (flags.out) writeFileSync(flags.out, text);
    process.stdout.write(text);
    return;
  }
  throw new Error(`unknown command ${command}`);
}

main().catch((error) => {
  process.stderr.write(`${String(error.message || "failed").replace(/https?:\/\/\S+/g, "[url]")}\n`);
  process.exit(1);
});
