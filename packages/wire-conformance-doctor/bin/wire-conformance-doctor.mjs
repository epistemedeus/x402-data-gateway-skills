#!/usr/bin/env node
// SPDX-License-Identifier: MIT

import { writeFile } from "node:fs/promises";
import { diagnose, exitCodeFor } from "../src/diagnose.mjs";
import { serveStdio, startMcpHttpServer } from "../src/mcp-server.mjs";
import { generatePatch } from "../src/patches/index.mjs";
import { toSarif } from "../src/sarif.mjs";

function parseArgs(argv) {
  const [command, ...rest] = argv;
  const flags = {};
  const positionals = [];
  for (let i = 0; i < rest.length; i += 1) {
    const token = rest[i];
    if (token === "--") {
      positionals.push(...rest.slice(i + 1));
      break;
    }
    if (token.startsWith("--")) {
      const key = token.slice(2);
      const next = rest[i + 1];
      if (next == null || next.startsWith("--")) flags[key] = true;
      else {
        flags[key] = next;
        i += 1;
      }
    } else {
      positionals.push(token);
    }
  }
  return { command, flags, positionals };
}

function usage() {
  return [
    "wire-conformance-doctor check <url> [--protocols mcp,x402,mpp,a2a,erc8004] [--format json|sarif|text] [--allow-loopback] [--fail-on fail|warn] [--sarif-out file] [--summary-out file]",
    "wire-conformance-doctor patch --framework <express|hono|fastify|nextjs|cloudflare|vercel|nginx> --codes <csv>",
    "wire-conformance-doctor mcp [--stdio|--http --port <n>]",
  ].join("\n");
}

function textReport(report) {
  const lines = [
    `verdict: ${report.verdict}`,
    `responseHash: ${report.responseHash}`,
    `failureCodes: ${report.failureCodes.join(", ") || "none"}`,
  ];
  for (const [name, detail] of Object.entries(report.protocols)) {
    lines.push(`${name}: ${detail.outcome} ${detail.failureCodes.join(", ")}`.trim());
  }
  return `${lines.join("\n")}\n`;
}

async function runCheck(flags, positionals) {
  const url = positionals[0];
  if (!url) {
    process.stderr.write("missing url\n");
    return 2;
  }
  const format = flags.format || "text";
  if (!["json", "sarif", "text"].includes(format)) {
    process.stderr.write("unknown format\n");
    return 2;
  }
  const failOn = flags["fail-on"] || "fail";
  if (!["fail", "warn"].includes(failOn)) {
    process.stderr.write("unknown fail-on\n");
    return 2;
  }
  let report;
  try {
    report = await diagnose(url, {
      protocols: flags.protocols,
      allowLoopback: flags["allow-loopback"] === true,
    });
  } catch (error) {
    process.stderr.write(`${error.message || "check_failed"}\n`);
    return 2;
  }
  const sarif = toSarif(report);
  if (flags["sarif-out"]) await writeFile(flags["sarif-out"], `${JSON.stringify(sarif, null, 2)}\n`);
  if (flags["summary-out"]) await writeFile(flags["summary-out"], `${JSON.stringify(report, null, 2)}\n`);
  if (format === "json") process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
  else if (format === "sarif") process.stdout.write(`${JSON.stringify(sarif, null, 2)}\n`);
  else process.stdout.write(textReport(report));
  return exitCodeFor(report, failOn);
}

async function runPatch(flags) {
  try {
    const patch = generatePatch({ framework: flags.framework, codes: flags.codes });
    if (flags.format === "json") process.stdout.write(`${JSON.stringify(patch, null, 2)}\n`);
    else process.stdout.write(patch.source);
    return 0;
  } catch (error) {
    process.stderr.write(`${error.message || "patch_failed"}\n`);
    return 2;
  }
}

async function runMcp(flags) {
  const httpMode = flags.http === true;
  const stdioMode = flags.stdio === true || !httpMode;
  if (httpMode && stdioMode && flags.stdio === true) {
    process.stderr.write("choose --stdio or --http\n");
    return 2;
  }
  if (httpMode) {
    const port = flags.port == null ? 8080 : Number(flags.port);
    if (!Number.isInteger(port) || port < 0 || port > 65535) {
      process.stderr.write("invalid port\n");
      return 2;
    }
    const server = await startMcpHttpServer({ port, host: "127.0.0.1" });
    process.stderr.write(`listening ${server.url}\n`);
    await new Promise((resolve) => {
      process.on("SIGINT", resolve);
      process.on("SIGTERM", resolve);
    });
    await server.close();
    return 0;
  }
  await serveStdio();
  return 0;
}

const { command, flags, positionals } = parseArgs(process.argv.slice(2));
let code = 2;
if (command === "check") code = await runCheck(flags, positionals);
else if (command === "patch") code = await runPatch(flags);
else if (command === "mcp") code = await runMcp(flags);
else process.stderr.write(`${usage()}\n`);
process.exit(code);
