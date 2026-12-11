#!/usr/bin/env node
import { createHash } from "node:crypto";
import { readdir, readFile } from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { assertKnownSelectors, decodeCall, encodeCall, encodeReturn } from "../src/abi-codec.mjs";
import { prepareCeremony } from "../src/ceremony.mjs";
import { keccak256 } from "../src/keccak256.mjs";
import {
  assertNoForbiddenKeys,
  assertNoSecrets,
  normalizeRegistration,
  REGISTRATION_TYPE,
} from "../src/registration-normalizer.mjs";

const PACKAGE_ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const PRICE = new RegExp("\\$" + "49(?:\\.00)?\\b");
const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;
const EM = String.fromCharCode(0x2014);
const EN = String.fromCharCode(0x2013);
const CHECKLIST_IDS = [
  "read-registration",
  "request-hash",
  "response-hash",
  "validation-tag",
  "destination",
  "local-sign",
  "no-key-export",
  "hold-broadcast",
];

export function packageRoot() {
  return PACKAGE_ROOT;
}

async function walk(dir, root) {
  const out = [];
  let entries = [];
  try {
    entries = await readdir(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const name of entries) {
    if (name.name === "node_modules" || name.name.startsWith(".")) continue;
    const full = join(dir, name.name);
    if (name.isDirectory()) out.push(...await walk(full, root));
    else if (name.isFile()) out.push(relative(root, full).split("\\").join("/"));
  }
  return out;
}

export async function listSealFiles(root = PACKAGE_ROOT) {
  const files = ["LICENSE-CC0", "LICENSE-MIT", "README.md"];
  for (const dir of ["bin", "schema", "src", "templates"]) {
    const found = await walk(join(root, dir), root);
    if (found.length === 0) throw new Error(`empty_${dir}`);
    files.push(...found);
  }
  return files.filter((file) => file !== "SHA256SUMS.json").sort();
}

export async function fileDigest(root, rel) {
  const bytes = await readFile(join(root, rel));
  return {
    path: rel,
    bytes: bytes.length,
    sha256: createHash("sha256").update(bytes).digest("hex"),
  };
}

export async function buildChecksums(root = PACKAGE_ROOT) {
  const files = [];
  for (const rel of await listSealFiles(root)) files.push(await fileDigest(root, rel));
  return {
    schema: "neomorphic.erc8004.validation-registry.sha256sums.v1",
    algorithm: "sha256",
    files,
  };
}

function typeOf(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return "array";
  if (Number.isInteger(value)) return "integer";
  return typeof value;
}

function matchesType(value, type) {
  const types = Array.isArray(type) ? type : [type];
  const actual = typeOf(value);
  return types.some((item) => item === actual || (item === "number" && actual === "integer"));
}

function deepEqual(left, right) {
  return JSON.stringify(left) === JSON.stringify(right);
}

function resolveRef(root, ref) {
  if (!ref.startsWith("#/")) throw new Error(`bad_ref ${ref}`);
  let cursor = root;
  for (const part of ref.slice(2).split("/")) {
    const key = part.replace(/~1/g, "/").replace(/~0/g, "~");
    if (!cursor || typeof cursor !== "object") throw new Error(`bad_ref ${ref}`);
    cursor = cursor[key];
  }
  if (!cursor || typeof cursor !== "object") throw new Error(`bad_ref ${ref}`);
  return cursor;
}

export function validateSchema(schema, value, path = "$", root = schema) {
  if (!schema || typeof schema !== "object") throw new Error(`${path} schema`);
  if (schema.$ref) schema = resolveRef(root, schema.$ref);
  if (Array.isArray(schema.anyOf)) {
    let matched = false;
    for (const branch of schema.anyOf) {
      try {
        validateSchema(branch, value, path, root);
        matched = true;
        break;
      } catch {
        // The next branch may match.
      }
    }
    if (!matched) throw new Error(`${path} anyOf`);
  }
  if (schema.const !== undefined && !deepEqual(value, schema.const)) throw new Error(`${path} const`);
  if (schema.enum && !schema.enum.some((item) => deepEqual(item, value))) throw new Error(`${path} enum`);
  if (schema.type && !matchesType(value, schema.type)) throw new Error(`${path} type ${schema.type}`);
  if (typeof value === "string") {
    if (schema.minLength != null && value.length < schema.minLength) throw new Error(`${path} minLength`);
    if (schema.maxLength != null && value.length > schema.maxLength) throw new Error(`${path} maxLength`);
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) throw new Error(`${path} pattern`);
  }
  if (typeof value === "number") {
    if (schema.minimum != null && value < schema.minimum) throw new Error(`${path} minimum`);
    if (schema.maximum != null && value > schema.maximum) throw new Error(`${path} maximum`);
  }
  if (Array.isArray(value)) {
    if (schema.minItems != null && value.length < schema.minItems) throw new Error(`${path} minItems`);
    if (schema.maxItems != null && value.length > schema.maxItems) throw new Error(`${path} maxItems`);
    if (schema.items) value.forEach((item, index) => validateSchema(schema.items, item, `${path}[${index}]`, root));
  }
  if (value && typeof value === "object" && !Array.isArray(value)) {
    for (const key of schema.required || []) {
      if (!Object.prototype.hasOwnProperty.call(value, key)) throw new Error(`${path}.${key} required`);
    }
    const props = schema.properties || {};
    for (const key of Object.keys(value)) {
      if (props[key]) validateSchema(props[key], value[key], `${path}.${key}`, root);
      else if (schema.additionalProperties === false) throw new Error(`${path}.${key} additional`);
      else if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
        validateSchema(schema.additionalProperties, value[key], `${path}.${key}`, root);
      }
    }
  }
}

async function readJson(root, rel) {
  return JSON.parse(await readFile(join(root, rel), "utf8"));
}

export async function assertPublicCopy(root = PACKAGE_ROOT) {
  for (const rel of await walk(root, root)) {
    const text = await readFile(join(root, rel), "utf8");
    if (text.includes(EM) || text.includes(EN)) throw new Error(`dash ${rel}`);
    if (PRICE.test(text)) throw new Error(`price ${rel}`);
    for (const found of text.match(EMAIL) || []) {
      if (found !== "contact@neomorphic.io") throw new Error(`email ${rel}`);
    }
  }
}

function assertRoundTrip(name, input) {
  const encoded = encodeCall(name, input);
  if (encoded.broadcast !== false || encoded.unsigned !== true || encoded.to !== null) {
    throw new Error(`flags_${name}`);
  }
  const decoded = decodeCall(name, encoded.data);
  if (decoded.kind !== "calldata" || decoded.broadcast !== false || decoded.unsigned !== true || decoded.to !== null) {
    throw new Error(`decode_flags_${name}`);
  }
  const again = encodeCall(name, decoded.values);
  if (again.data !== encoded.data) throw new Error(`round_trip_${name}`);
  return encoded;
}

function assertReturnTrip(name, values) {
  const hex = encodeReturn(name, values);
  const decoded = decodeCall(name, hex);
  if (decoded.kind !== "return") throw new Error(`return_kind_${name}`);
  if (encodeReturn(name, decoded.values) !== hex) throw new Error(`return_trip_${name}`);
}

function assertLayouts() {
  const pad = (value) => value.padStart(64, "0");
  const agent = encodeCall("getAgentValidations", { agentId: 1 });
  if (agent.data !== `0x8d5d0c2d${"0".repeat(63)}1`) throw new Error("layout_agent");
  const summary = encodeCall("getSummary", { agentId: 0, validatorAddresses: [], tag: "" });
  const expected = `0x1b7cabd6${pad("0")}${pad("60")}${pad("80")}${"0".repeat(128)}`;
  if (summary.data !== expected) throw new Error("layout_summary");
}

function assertCodec() {
  assertKnownSelectors();
  const hash = `0x${"ab".repeat(32)}`;
  const other = `0x${"cd".repeat(32)}`;
  const cafe = `caf${String.fromCharCode(0x00e9)}`;
  assertRoundTrip("validationRequest", {
    validatorAddress: `0x${"11".repeat(20)}`,
    agentId: 22,
    requestURI: "https://example.com/request.json",
    requestHash: hash,
  });
  assertRoundTrip("validationResponse", {
    requestHash: hash,
    response: 100,
    responseURI: "ipfs://cid",
    responseHash: other,
    tag: cafe,
  });
  assertRoundTrip("getValidationStatus", { requestHash: hash });
  assertRoundTrip("getSummary", {
    agentId: (1n << 256n) - 1n,
    validatorAddresses: [`0x${"22".repeat(20)}`],
    tag: "",
  });
  assertRoundTrip("getAgentValidations", { agentId: "0" });
  assertRoundTrip("getValidatorRequests", { validatorAddress: `0x${"33".repeat(20)}` });
  assertReturnTrip("getValidationStatus", {
    validatorAddress: `0x${"44".repeat(20)}`,
    agentId: "99",
    response: 0,
    responseHash: other,
    tag: "ok",
    lastUpdate: ((1n << 256n) - 1n).toString(10),
  });
  assertReturnTrip("getSummary", { count: ((1n << 64n) - 1n).toString(10), avgResponse: 100 });
  assertReturnTrip("getAgentValidations", { requestHashes: [hash, other] });
  assertReturnTrip("getValidatorRequests", { requestHashes: [] });
  assertLayouts();
  const empty = keccak256("");
  if (empty !== "0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470") {
    throw new Error("keccak_empty");
  }
  if (keccak256("abc") !== "0x4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45") {
    throw new Error("keccak_abc");
  }
  if (keccak256("The quick brown fox jumps over the lazy dog") !== "0x4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15") {
    throw new Error("keccak_fox");
  }
  const sha3 = `0x${createHash("sha3-256").update("").digest("hex")}`;
  if (sha3 === empty) throw new Error("keccak_is_sha3");
}

function sampleRegistration() {
  const wallet = `0x${"1".repeat(40)}`;
  const registry = `eip155:1:0x${"2".repeat(40)}`;
  return {
    wallet,
    registry,
    registration: {
      type: REGISTRATION_TYPE,
      name: "Sample",
      description: `wallet ${wallet}`,
      services: [
        { name: "Web", endpoint: "https://example.com/" },
        { name: "oasf", endpoint: "ipfs://cid", version: "v0.8.0", skills: ["search"] },
      ],
      agentWallet: wallet,
      registrations: [{ agentRegistry: registry, agentId: 22, note: "keep" }],
    },
  };
}

function assertCeremony(rootSchemas) {
  const { wallet, registration } = sampleRegistration();
  const normalized = normalizeRegistration(registration);
  validateSchema(rootSchemas.normalized, normalized);
  if (normalized.registrationsPreserved !== true) throw new Error("registrations_flag");
  if (JSON.stringify(normalized.normalized.registrations) !== JSON.stringify(registration.registrations)) {
    throw new Error("registrations_wiped");
  }
  if (JSON.stringify(normalized.anonymized.registrations) !== JSON.stringify(registration.registrations)) {
    throw new Error("anonymized_registrations_wiped");
  }
  if (JSON.stringify(normalized.anonymized).toLowerCase().includes("1".repeat(40))) throw new Error("wallet_leaked");
  if (normalized.normalized.services[0].name !== "web") throw new Error("service_name");
  if (normalized.normalized.services[1].version !== "0.8.0") throw new Error("oasf_version");
  const bundle = prepareCeremony({
    registration,
    receipt: { schema: "neomorphic.erc8004.wire-validation.v1", score: 100 },
    requestURI: "https://example.com/request.json",
    responseURI: "https://example.com/response.json",
    validatorAddress: `0x${"3".repeat(40)}`,
    tag: "wire-conformance-v1",
    response: 100,
  });
  validateSchema(rootSchemas.ceremony, bundle);
  assertNoForbiddenKeys(bundle);
  assertNoSecrets(bundle);
  if (bundle.broadcast !== false || bundle.unsigned !== true || bundle.to !== null || bundle.secretsIncluded !== false) {
    throw new Error("ceremony_flags");
  }
  if (keccak256(bundle.requestBytes) !== bundle.requestHash) throw new Error("request_hash");
  if (keccak256(bundle.receiptBytes) !== bundle.responseHash) throw new Error("response_hash");
  if (bundle.requestBytes.includes(bundle.requestHash.slice(2))) throw new Error("hash_in_request_body");
  if (bundle.receiptBytes.includes(bundle.responseHash.slice(2))) throw new Error("hash_in_receipt_body");
  if (JSON.stringify(bundle.registration.registrations) !== JSON.stringify(registration.registrations)) {
    throw new Error("ceremony_registrations");
  }
  const request = decodeCall("validationRequest", bundle.calls.validationRequest.data);
  const response = decodeCall("validationResponse", bundle.calls.validationResponse.data);
  if (request.values.requestHash !== bundle.requestHash || response.values.responseHash !== bundle.responseHash) {
    throw new Error("call_hash");
  }
  if (response.values.response !== 100 || response.values.tag !== "wire-conformance-v1") throw new Error("call_body");
  if (bundle.checklist.items.map((item) => item.id).join(",") !== CHECKLIST_IDS.join(",")) throw new Error("checklist_ids");
  for (const item of bundle.checklist.items) {
    if (item.id === "local-sign" ? item.pass !== false : item.pass !== true) throw new Error("checklist_pass");
  }
  if (JSON.stringify(bundle.anonymizedRegistration).toLowerCase().includes(wallet.slice(2))) {
    throw new Error("ceremony_wallet_leaked");
  }
}

export async function verifyPackage(root = PACKAGE_ROOT) {
  const pkg = await readJson(root, "package.json");
  if (pkg.dependencies && Object.keys(pkg.dependencies).length) throw new Error("dependencies");
  if (pkg.devDependencies) throw new Error("dev_dependencies");
  if (!pkg.engines || pkg.engines.node !== ">=22") throw new Error("engines");
  if (pkg.license !== "(MIT OR CC0-1.0)") throw new Error("license");
  if ((pkg.files || []).some((item) => item === "test" || item.startsWith("test/"))) throw new Error("files_test");
  const sums = await readJson(root, "SHA256SUMS.json");
  const sumsSchema = await readJson(root, "schema/sha256sums.schema.json");
  const normalizedSchema = await readJson(root, "schema/normalized-registration.schema.json");
  const ceremonySchema = await readJson(root, "schema/ceremony-bundle.schema.json");
  validateSchema(sumsSchema, sums);
  assertNoForbiddenKeys(sums);
  assertNoSecrets(sums);
  const template = await readJson(root, "templates/first-validator-ceremony-checklist.json");
  if (template.broadcast !== false || template.unsigned !== true || template.secretsIncluded !== false) {
    throw new Error("template_flags");
  }
  if (template.items.map((item) => item.id).join(",") !== CHECKLIST_IDS.join(",")) throw new Error("template_ids");
  assertNoForbiddenKeys(template);
  assertNoSecrets(template);
  assertCodec();
  assertCeremony({ normalized: normalizedSchema, ceremony: ceremonySchema });
  const expected = await buildChecksums(root);
  if (sums.files.length !== expected.files.length) throw new Error("sum_count");
  for (let index = 0; index < expected.files.length; index += 1) {
    const left = sums.files[index];
    const right = expected.files[index];
    if (left.path !== right.path || left.bytes !== right.bytes || left.sha256 !== right.sha256) {
      throw new Error(`sum_mismatch ${right.path}`);
    }
  }
  await assertPublicCopy(root);
  return { ok: true, files: sums.files.length, selectors: 6, roundTrip: true };
}

async function main() {
  try {
    console.log(JSON.stringify(await verifyPackage()));
  } catch (error) {
    console.error(error instanceof Error ? error.message : "verify_failed");
    process.exitCode = 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
