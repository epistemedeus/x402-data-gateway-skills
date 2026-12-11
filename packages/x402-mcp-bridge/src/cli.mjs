// SPDX-License-Identifier: MIT

import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";
import { catalogHosts, loadCatalog, PRESETS } from "./catalog.mjs";
import { createContractCache } from "./contract-cache.mjs";
import { createCostGuard, parseUsdMicros } from "./cost-guard.mjs";
import {
  installConfig,
  resolvedClaudePath,
  resolvedCursorPath,
  serverEntry,
  windowsPowershell,
} from "./ide-installer.mjs";
import { createBridgeServer, serveStdio, startHttpServer } from "./mcp-server.mjs";
import { createThreeTools, indexOpenApi, loadOpenApiDocument } from "./openapi-facade.mjs";
import { bridgeHome } from "./quote-parser.mjs";

const pkg = createRequire(import.meta.url)("../package.json");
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

function usage(mode) {
  if (mode === "3tool") {
    return [
      "x402-mcp-3tool [--openapi <url-or-file>]",
      "  [--dry-run | --pay] [--max-per-call-usd <usd>] [--max-daily-usd <usd>]",
      "  [--max-session-usd <usd>] [--allow-hosts host1,host2] [--allow-recipients addr1,addr2]",
      "  [--byte-ceiling <bytes>] [--http <port>]",
      "",
      "Tools: search_endpoints, describe_endpoint, call_endpoint.",
      "The default document is https://agents.samedaydesk.com/openapi.json.",
      "If that fetch fails, the bundled snapshot is used. Pass --openapi for a local file.",
      "Dry-run is the default. /try routes and X-Credits-Token do not need a wallet.",
      "Private keys are not accepted as arguments.",
    ].join("\n");
  }
  return [
    "x402-mcp-bridge [--preset samedaydesk|neomorphic|custom] [--catalog <url>]",
    "  [--mode bridge|3tool] [--openapi <url-or-file>]",
    "  [--dry-run | --pay] [--max-per-call-usd <usd>] [--max-daily-usd <usd>]",
    "  [--max-session-usd <usd>] [--allow-hosts host1,host2] [--allow-recipients addr1,addr2]",
    "  [--byte-ceiling <bytes>] [--http <port>]",
    "  [--install-claude] [--install-cursor] [--print-windows-powershell]",
    "",
    "Dry-run is the default until X402_SIGNER_FILE or X402_SIGNER_CMD is set.",
    "Private keys are not accepted as arguments.",
    "--mode 3tool serves search_endpoints, describe_endpoint, and call_endpoint.",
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

function splitList(value) {
  if (value == null) return null;
  return String(value).split(",").map((item) => item.trim()).filter(Boolean);
}

function readCaps(flags) {
  let perCall = null;
  let daily = null;
  let session = null;
  try {
    if (flags["max-per-call-usd"] != null) perCall = parseUsdMicros(flags["max-per-call-usd"]);
    if (flags["max-daily-usd"] != null) daily = parseUsdMicros(flags["max-daily-usd"]);
    if (flags["max-session-usd"] != null) session = parseUsdMicros(flags["max-session-usd"]);
  } catch {
    fail("USD caps use a positive decimal with at most 6 digits after the point.");
  }
  return { perCall, daily, session };
}

export async function runBridge(argv, { defaultMode = "bridge", entryUrl }) {
  assertNoKey(argv);
  let parsed;
  try {
    parsed = parseArgs({
      args: argv,
      options: {
        preset: { type: "string", default: "samedaydesk" },
        catalog: { type: "string", multiple: true, default: [] },
        mode: { type: "string", default: defaultMode },
        openapi: { type: "string" },
        http: { type: "string" },
        "dry-run": { type: "boolean", default: false },
        pay: { type: "boolean", default: false },
        "max-per-call-usd": { type: "string" },
        "max-daily-usd": { type: "string" },
        "max-session-usd": { type: "string" },
        "allow-hosts": { type: "string" },
        "allow-recipients": { type: "string" },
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
    console.error(usage(defaultMode));
    process.exit(2);
  }

  const flags = parsed.values;
  if (flags.help) {
    console.log(usage(defaultMode));
    return;
  }
  if (flags["dry-run"] && flags.pay) fail("Pass either --dry-run or --pay.");
  const mode = defaultMode === "3tool" ? "3tool" : flags.mode;
  if (defaultMode === "3tool" && flags.mode !== "3tool") {
    fail("x402-mcp-3tool only runs the OpenAPI facade. Use x402-mcp-bridge for catalog mode.");
  }
  if (!["bridge", "3tool"].includes(mode)) fail("--mode must be bridge or 3tool.");
  if (flags.openapi && mode !== "3tool") fail("Pass --mode 3tool to load --openapi.");

  const entry = serverEntry({
    command: process.execPath,
    args: [fileURLToPath(entryUrl), ...forwardArgs(argv)],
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

  const caps = readCaps(flags);
  const byteCeiling = Number(flags["byte-ceiling"]);
  if (!Number.isInteger(byteCeiling) || byteCeiling < 1) fail("--byte-ceiling must be a positive integer.");
  const signer = await loadSigner(process.env);
  const pay = flags.pay || (Boolean(signer) && !flags["dry-run"]);
  if (pay && !signer) fail("--pay needs X402_SIGNER_FILE or X402_SIGNER_CMD. Dry-run needs neither.");
  const home = bridgeHome();
  const recipients = splitList(flags["allow-recipients"]);

  let tools;
  let allowHosts;
  let name = "x402-mcp-bridge";
  let instructions;
  if (mode === "3tool") {
    let loaded;
    try {
      loaded = await loadOpenApiDocument(flags.openapi || null);
    } catch (error) {
      fail(error.message || "Could not load the OpenAPI document.", 1);
    }
    if (loaded.warning) console.error(loaded.warning);
    let index;
    try {
      index = indexOpenApi(loaded.doc, loaded.sourceUrl);
    } catch (error) {
      fail(error.message || "Could not read the OpenAPI document.", 1);
    }
    if (!index.operations.length) fail("The OpenAPI document listed no operations.", 1);
    tools = createThreeTools(index);
    const hosts = [...new Set(index.operations.map((operation) => {
      try {
        return new URL(operation.serverUrl).hostname.toLowerCase();
      } catch {
        return null;
      }
    }).filter(Boolean))];
    allowHosts = flags["allow-hosts"] ? splitList(flags["allow-hosts"]) : hosts;
    name = "x402-mcp-3tool";
    instructions = pay
      ? "Spend Guard checks the host, payee, and USD caps before a payment header is attached. /try routes and X-Credits-Token do not use a wallet."
      : "Dry-run is on. search_endpoints and describe_endpoint only read the OpenAPI document. call_endpoint quotes HTTP 402 and does not pay.";
  } else {
    const preset = flags.preset;
    if (!["samedaydesk", "neomorphic", "custom"].includes(preset)) {
      fail("--preset must be samedaydesk, neomorphic, or custom.");
    }
    const urls = [...(preset === "custom" ? [] : PRESETS[preset]), ...flags.catalog];
    if (!urls.length) fail("Custom preset needs at least one --catalog URL.");
    const loaded = await loadCatalog(urls);
    for (const warning of loaded.warnings) console.error(warning);
    if (!loaded.tools.length) fail("No tools loaded from the catalog.", 1);
    tools = loaded.tools;
    allowHosts = flags["allow-hosts"] ? splitList(flags["allow-hosts"]) : catalogHosts(loaded.tools);
  }

  const guard = createCostGuard({
    maxPerCallUsd: caps.perCall,
    maxDailyUsd: caps.daily,
    maxSessionUsd: caps.session,
    allowHosts,
    allowRecipients: recipients,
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
  const server = createBridgeServer({
    tools,
    ctx,
    version: pkg.version,
    name,
    instructions,
  });

  if (flags.http != null) {
    const port = Number(flags.http);
    if (!Number.isInteger(port) || port < 0 || port > 65535) fail("--http needs a port from 0 through 65535.");
    const running = await startHttpServer({ server, port, host: "127.0.0.1" });
    console.error(`${name} listening ${running.port}`);
    return;
  }

  await serveStdio(server);
}
