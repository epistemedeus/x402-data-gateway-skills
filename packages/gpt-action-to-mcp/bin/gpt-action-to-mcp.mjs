#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { convertOpenApi, writeBundle } from "../src/convert.mjs";
import { createMcpServer, listen } from "../src/server.mjs";
import { verifyLive } from "../src/verify-live.mjs";

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (!token.startsWith("--")) {
      out._.push(token);
      continue;
    }
    const key = token.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) out[key] = true;
    else {
      out[key] = next;
      i += 1;
    }
  }
  return out;
}

function usage() {
  console.error("Usage: gpt-action-to-mcp <convert|serve|check|verify-live> [options]");
  process.exit(2);
}

function enabled(value) {
  return value === true || value === "true" || value === "1" || value === "yes";
}

const args = parseArgs(process.argv.slice(2));
const command = args._[0];

try {
  if (command === "convert" || command === "check") {
    if (!args.schema) usage();
    const text = readFileSync(args.schema, "utf8");
    const bundle = convertOpenApi(text, {
      publicUrl: args["public-url"] || "https://example.com/mcp",
      name: args.name,
      baseUrl: args["base-url"],
      price: args.price,
      network: args.network,
      asset: args.asset,
      mpp: enabled(args.mpp),
      mppNetwork: args["mpp-network"],
      conformanceReceipt: args["conformance-receipt"],
      fallbackTool: enabled(args["fallback-tool"]),
    });
    if (command === "convert") {
      if (!args.out) usage();
      writeBundle(args.out, bundle, { target: args.target || "node" });
      console.log(`tools=${bundle.manifest.tools.length} rejections=${bundle.manifest.rejections.length}`);
    } else {
      const blocked = bundle.manifest.declaredServers.filter((server) => server.blocked).length;
      console.log(JSON.stringify({
        tools: bundle.manifest.tools.length,
        rejections: bundle.manifest.rejections.length,
        blockedServers: blocked,
        callServer: bundle.manifest.callServer,
        parser: bundle.manifest.parser,
        skillSha256: bundle.skillSha256,
        warnings: bundle.manifest.warnings,
      }));
    }
  } else if (command === "serve") {
    if (!args.manifest) usage();
    const manifest = JSON.parse(readFileSync(args.manifest, "utf8"));
    const server = createMcpServer(manifest, {
      payTo: process.env.GPT_ACTION_PAY_TO || "",
      legacyCard: true,
      env: process.env,
    });
    const host = args.host || "127.0.0.1";
    const port = Number(args.port || 8787);
    const address = await listen(server, host, port);
    const path = new URL(manifest.publicUrl).pathname || "/mcp";
    console.log(`listening http://${host}:${address.port}${path}`);
  } else if (command === "verify-live") {
    const dir = args._[1];
    if (!dir) usage();
    const result = await verifyLive(dir, {
      target: args.target || "node",
      payTo: process.env.GPT_ACTION_PAY_TO || "",
      monetize: typeof args.monetize === "string" ? args.monetize : "",
    });
    console.log(JSON.stringify(result));
    if (!result.ok) process.exitCode = 1;
  } else {
    usage();
  }
} catch (error) {
  console.error(error instanceof Error ? error.message : "convert failed");
  process.exit(1);
}
