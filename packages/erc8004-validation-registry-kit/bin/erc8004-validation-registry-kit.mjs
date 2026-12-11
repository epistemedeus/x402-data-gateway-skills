#!/usr/bin/env node
// SPDX-License-Identifier: MIT OR CC0-1.0

import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { decodeCall, encodeCall, listSelectors } from "../src/abi-codec.mjs";
import { prepareCeremony } from "../src/ceremony.mjs";
import { normalizeRegistration } from "../src/registration-normalizer.mjs";

function usage() {
  console.error("Usage: erc8004-validation-registry-kit <selectors|encode|decode|normalize-registration|prepare-ceremony|verify> [args]");
  console.error("encode FUNCTION INPUT.json [--registry ADDRESS]");
  console.error("decode FUNCTION HEX");
  console.error("normalize-registration FILE.json");
  console.error("prepare-ceremony INPUT.json [--registry ADDRESS]");
}

function parseArgs(args) {
  let registry;
  const positionals = [];
  for (let index = 0; index < args.length; index += 1) {
    const arg = args[index];
    if (arg === "--registry") {
      registry = args[index + 1];
      if (!registry || registry.startsWith("--")) throw new Error("bad_registry");
      index += 1;
      continue;
    }
    if (arg.startsWith("--")) throw new Error("unknown_flag");
    positionals.push(arg);
  }
  return { registry, positionals };
}

async function readJson(path) {
  return JSON.parse(await readFile(path, "utf8"));
}

async function main() {
  const [command, ...args] = process.argv.slice(2);
  if (!command || command === "--help" || command === "-h") {
    usage();
    process.exitCode = command ? 0 : 2;
    return;
  }
  const { registry, positionals } = parseArgs(args);
  if (command === "selectors") {
    if (positionals.length || registry) throw new Error("bad_args");
    console.log(JSON.stringify(listSelectors(), null, 2));
    return;
  }
  if (command === "encode") {
    const [fn, file] = positionals;
    if (!fn || !file || positionals.length !== 2) throw new Error("bad_args");
    const input = await readJson(file);
    if (registry) input.registry = registry;
    console.log(JSON.stringify(encodeCall(fn, input), null, 2));
    return;
  }
  if (command === "decode") {
    const [fn, hex] = positionals;
    if (!fn || !hex || positionals.length !== 2 || registry) throw new Error("bad_args");
    console.log(JSON.stringify(decodeCall(fn, hex), null, 2));
    return;
  }
  if (command === "normalize-registration") {
    if (positionals.length !== 1 || registry) throw new Error("bad_args");
    console.log(JSON.stringify(normalizeRegistration(await readJson(positionals[0])), null, 2));
    return;
  }
  if (command === "prepare-ceremony") {
    if (positionals.length !== 1) throw new Error("bad_args");
    const input = await readJson(positionals[0]);
    if (registry) input.registry = registry;
    console.log(JSON.stringify(prepareCeremony(input), null, 2));
    return;
  }
  if (command === "verify") {
    if (positionals.length || registry) throw new Error("bad_args");
    const { verifyPackage } = await import("../scripts/verify.mjs");
    console.log(JSON.stringify(await verifyPackage(), null, 2));
    return;
  }
  usage();
  process.exitCode = 2;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    await main();
  } catch (error) {
    console.error(error instanceof Error ? error.message : "failed");
    process.exitCode = 1;
  }
}
