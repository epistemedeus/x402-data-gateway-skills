#!/usr/bin/env node
// SPDX-License-Identifier: MIT

import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";
import { catalogHosts, loadCatalog, PRESETS } from "../src/catalog.mjs";
import { createContractCache } from "../src/contract-cache.mjs";
import { createCostGuard, parseUsdMicros } from "../src/cost-guard.mjs";
import {
  installConfig,
  resolvedClaudePath,
  resolvedCursorPath,
  serverEntry,
  windowsPowershell,
} from "../src/ide-installer.mjs";
import { createMcpHandler, serveStdio, startHttpServer } from "../src/mcp-server.mjs";
import { bridgeHome } from "../src/quote-parser.mjs";

const BANNED = new Set(["private-key", "privatekey", "secret", "seed", "mnemonic", "key"]);

function fail(message, code = 2) {
  console.error(message);
  process.exit(code);
}

function assertNoKey(argv) {
  for (const arg of argv) {
    const name = arg.split("=")[0].replace(/^--/, "");
    if (arg.startsWith("--") && BANNED.has(name)) {
      fail("Refusing a private key on the command line. Set X402_SIGNER_FILE or X402_SIGNER_CMD.");
    }
    if (/^0x[0-9a-fA-F]{64}$/.test(arg)) {
      fail("Refusing a private key on the command line. Set X402_SIGNER_FILE or X402_SIGNER_CMD.");
    }
  }
}

function usage() {
  return [
    "x402-mcp-bridge [--preset samedaydesk|neomorphic|custom] [--catalog <url>]",
    "  [--dry-run | --pay] [--max-per-call-usd <usd>] [--max-daily-usd <usd>]",
    "  [--allow-hosts host1,host2] [--byte-ceiling <bytes>] [--http <port>]",
    "  [--install-claude] [--install-cursor] [--print-windows-powershell]",
    "",
    "Dry-run is the default until X402_SIGNER_FILE or X402_SIGNER_CMD is set.",
    "Private keys are not accepted as arguments.",
  ].join("\n");
}

function signerFromCommand(command) {
  return (quote) => new Promise((resolve, reject) => {
    const child = spawn(command, [], { shell: false, stdio: ["pipe", "pipe", "pipe"] });
    const out = [];
    const err = [];
    child.stdout.on("data", (chunk) => out.push(chunk));
    child.stderr.on("data", (chunk) => err.push(chunk));
    child.on("error", reject);
    child.on("close", (code) => {
      if (code !== 0) {
        reject(new Error("signer_command_failed"));
        return;
      }
      try {
        resolve(JSON.parse(Buffer.concat(out).toString("utf8")));
      } catch {
        reject(new Error("signer_output_invalid"));
      }
    });
    child.stdin.end(JSON.stringify({
      protocol: quote.protocol,
      version: quote.version,
      resourceUrl: quote.resourceUrl,
      bytes: quote.bytes,
      offer: quote.offer,
      challenge: quote.challenge,
    }));
    void err;
  });
}

async function loadSigner(env) {
  if (env.X402_SIGNER_FILE) {
    const loaded = await import(pathToFileURL(env.X402_SIGNER_FILE).href);
    const fn = loaded.signPayment || loaded.default;
    if (typeof fn !== "function") fail("X402_SIGNER_FILE must export signPayment.", 2);
    return (quote) => fn(quote);
  }
  if (env.X402_SIGNER_CMD) return signerFromCommand(env.X402_SIGNER_CMD);
  return null;
}

function forwardArgs(argv) {
  const skip = new Set(["--install-claude", "--install-cursor", "--print-windows-powershell", "--http", "--help"]);
  const out = [];
  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    if (skip.has(token)) {
      if (token === "--http" && argv[index + 1] && !argv[index + 1].startsWith("--")) index += 1;
      continue;
    }
    out.push(token);
  }
  return out;
}

async function main() {
  const argv = process.argv.slice(2);
  assertNoKey(argv);
  let parsed;
  try {
    parsed = parseArgs({
      args: argv,
      options: {
        preset: { type: "string", default: "samedaydesk" },
        catalog: { type: "string", multiple: true, default: [] },
        http: { type: "string" },
        "dry-run": { type: "boolean", default: false },
        pay: { type: "boolean", default: false },
        "max-per-call-usd": { type: "string" },
        "max-daily-usd": { type: "string" },
        "allow-hosts": { type: "string" },
        "byte-ceiling": { type: "string", default: "1048576" },
        "cache-dir": { type: "string" },
        "install-claude": { type: "boolean", default: false },
        "install-cursor": { type: "boolean", default: false },
        "print-windows-powershell": { type: "boolean", default: false },
        help: { type: "boolean", default: false },
      },
      strict: true,
    });
  } catch (error) {
    console.error(error.message || "Could not read arguments.");
    console.error(usage());
    process.exit(2);
  }

  const flags = parsed.values;
  if (flags.help) {
    console.log(usage());
    return;
  }
  if (flags["dry-run"] && flags.pay) fail("Pass either --dry-run or --pay.");

  const entry = serverEntry({
    command: process.execPath,
    args: [fileURLToPath(import.meta.url), ...forwardArgs(argv)],
  });
  if (flags["print-windows-powershell"]) {
    process.stdout.write(windowsPowershell(entry));
    return;
  }
  if (flags["install-claude"]) {
    const file = resolvedClaudePath({
      platform: process.platform,
      home: process.env.HOME || process.env.USERPROFILE || "",
      appData: process.env.APPDATA || "",
    });
    installConfig(file, entry);
    console.log(file);
    return;
  }
  if (flags["install-cursor"]) {
    const file = resolvedCursorPath(process.cwd());
    installConfig(file, entry);
    console.log(file);
    return;
  }

  const preset = flags.preset;
  if (!["samedaydesk", "neomorphic", "custom"].includes(preset)) {
    fail("--preset must be samedaydesk, neomorphic, or custom.");
  }
  const urls = [...(preset === "custom" ? [] : PRESETS[preset]), ...flags.catalog];
  if (!urls.length) fail("Custom preset needs at least one --catalog URL.");

  let perCall = null;
  let daily = null;
  try {
    if (flags["max-per-call-usd"] != null) perCall = parseUsdMicros(flags["max-per-call-usd"]);
    if (flags["max-daily-usd"] != null) daily = parseUsdMicros(flags["max-daily-usd"]);
  } catch {
    fail("USD caps use a positive decimal with at most 6 digits after the point.");
  }
  const byteCeiling = Number(flags["byte-ceiling"]);
  if (!Number.isInteger(byteCeiling) || byteCeiling < 1) fail("--byte-ceiling must be a positive integer.");

  const signer = await loadSigner(process.env);
  const pay = flags.pay || (Boolean(signer) && !flags["dry-run"]);
  if (pay && !signer) fail("--pay needs X402_SIGNER_FILE or X402_SIGNER_CMD. Dry-run needs neither.");

  const loaded = await loadCatalog(urls);
  for (const warning of loaded.warnings) console.error(warning);
  if (!loaded.tools.length) fail("No tools loaded from the catalog.", 1);

  const allowHosts = flags["allow-hosts"]
    ? flags["allow-hosts"].split(",").map((host) => host.trim()).filter(Boolean)
    : catalogHosts(loaded.tools);
  const home = bridgeHome();
  const guard = createCostGuard({
    maxPerCallUsd: perCall,
    maxDailyUsd: daily,
    allowHosts,
    directory: home,
  });
  const cache = createContractCache({ directory: flags["cache-dir"] || path.join(home, "cache") });
  const ctx = {
    pay,
    signer,
    guard,
    cache,
    byteCeiling,
    env: process.env,
    timeoutMs: 30000,
  };
  const handle = createMcpHandler({ tools: loaded.tools, ctx, version: "0.1.0" });

  if (flags.http != null) {
    const port = Number(flags.http);
    if (!Number.isInteger(port) || port < 0 || port > 65535) fail("--http needs a port from 0 through 65535.");
    const running = await startHttpServer({ handle, port, host: "127.0.0.1" });
    console.error(`x402-mcp-bridge listening ${running.port}`);
    return;
  }

  await serveStdio(handle);
}

main().catch((error) => {
  console.error(error.message || "bridge_failed");
  process.exit(1);
});
