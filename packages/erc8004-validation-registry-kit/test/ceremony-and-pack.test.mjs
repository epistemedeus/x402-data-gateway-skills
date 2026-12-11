import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtemp, readdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { promisify } from "node:util";
import { decodeCall } from "../src/abi-codec.mjs";
import { prepareCeremony } from "../src/ceremony.mjs";
import { keccak256 } from "../src/keccak256.mjs";
import { FORBIDDEN_KEYS, REGISTRATION_TYPE } from "../src/registration-normalizer.mjs";
import { assertPublicCopy, listSealFiles, packageRoot } from "../scripts/verify.mjs";

const exec = promisify(execFile);
const ROOT = packageRoot();
const WALLET = `0x${"1".repeat(40)}`;
const REGISTRY = `eip155:1:0x${"2".repeat(40)}`;
const VALIDATOR = `0x${"3".repeat(40)}`;
const CODENAMES = [
  /\bmove[\s-]?37\b/i,
  /\bbe-?delusional\b/i,
  /\bhyros\b/i,
  /\bN-(?:LAB|BTY)-\d+\b/,
  /\bH15-BEE\b/,
  /\bAlpha (?:desk|hunt|round)\b/i,
  /\bSol handoff\b/i,
  /\bowner QA\b/i,
  /\bprivate controller\b/i,
  /\bgrand-phase\b/i,
  /\bPilot\b/,
];
const COMPETITORS = /\b(?:hyros|legalzoom|zenbusiness|firstbase|clerky|incfile|swyft|stripe|paypal|adyen|braintree)\b/i;

function registration(overrides = {}) {
  return {
    type: REGISTRATION_TYPE,
    name: "Sample",
    services: [{ name: "Web", endpoint: "https://example.com/" }],
    agentWallet: WALLET,
    registrations: [{ agentRegistry: REGISTRY, agentId: 22, note: "keep" }],
    ...overrides,
  };
}

function input(overrides = {}) {
  return {
    registration: registration(),
    receipt: { schema: "neomorphic.erc8004.wire-validation.v1", score: 100 },
    requestURI: "https://example.com/request.json",
    responseURI: "https://example.com/response.json",
    validatorAddress: VALIDATOR,
    tag: "wire-conformance-v1",
    response: 100,
    ...overrides,
  };
}

test("ceremony hashes sit outside the bodies and keep minted registrations", () => {
  const body = input();
  const bundle = prepareCeremony(body);
  const again = prepareCeremony(body);
  assert.equal(JSON.stringify(bundle), JSON.stringify(again));
  assert.equal(bundle.broadcast, false);
  assert.equal(bundle.unsigned, true);
  assert.equal(bundle.secretsIncluded, false);
  assert.equal(bundle.to, null);
  assert.equal(bundle.calls.validationRequest.to, null);
  assert.equal(bundle.calls.validationResponse.to, null);
  assert.equal(bundle.calls.validationRequest.broadcast, false);
  assert.equal(bundle.calls.validationResponse.unsigned, true);
  assert.equal(keccak256(bundle.requestBytes), bundle.requestHash);
  assert.equal(keccak256(bundle.receiptBytes), bundle.responseHash);
  assert.equal(bundle.requestBytes.includes(bundle.requestHash.slice(2)), false);
  assert.equal(bundle.receiptBytes.includes(bundle.responseHash.slice(2)), false);
  assert.equal(JSON.stringify(bundle.registration.registrations), JSON.stringify(body.registration.registrations));
  assert.equal(JSON.stringify(bundle.anonymizedRegistration.registrations), JSON.stringify(body.registration.registrations));
  assert.equal(JSON.stringify(bundle.anonymizedRegistration).toLowerCase().includes("1".repeat(40)), false);
  assert.equal(bundle.agentId, "22");
  assert.equal(bundle.registration.registrations[0].agentId, 22);
  const request = decodeCall("validationRequest", bundle.calls.validationRequest.data);
  const response = decodeCall("validationResponse", bundle.calls.validationResponse.data);
  assert.equal(request.values.requestHash, bundle.requestHash);
  assert.equal(response.values.responseHash, bundle.responseHash);
  assert.equal(response.values.tag, "wire-conformance-v1");
  assert.equal(response.values.response, 100);
  assert.equal(bundle.checklist.items.find((item) => item.id === "local-sign").pass, false);
  assert.equal(bundle.checklist.items.filter((item) => item.id !== "local-sign").every((item) => item.pass), true);
  const changed = prepareCeremony(input({ receipt: { schema: "neomorphic.erc8004.wire-validation.v1", score: 90 } }));
  assert.equal(changed.requestHash, bundle.requestHash);
  assert.notEqual(changed.responseHash, bundle.responseHash);
  const described = prepareCeremony(input({
    registration: registration({ description: "other" }),
  }));
  assert.notEqual(described.requestHash, bundle.requestHash);
  assert.equal(described.responseHash, bundle.responseHash);
});

test("canonical hashes ignore key order while echoed registrations stay verbatim", () => {
  const left = prepareCeremony(input({
    registration: registration({ registrations: [{ agentId: 4, agentRegistry: REGISTRY }] }),
  }));
  const right = prepareCeremony(input({
    registration: registration({ registrations: [{ agentRegistry: REGISTRY, agentId: 4 }] }),
  }));
  assert.equal(left.requestHash, right.requestHash);
  assert.notEqual(JSON.stringify(left.registration.registrations), JSON.stringify(right.registration.registrations));
  assert.equal(left.registration.registrations[0].agentId, 4);
  assert.equal(right.registration.registrations[0].agentRegistry, REGISTRY);
});

test("caller-supplied registry is kept and missing ids are not invented", () => {
  const registry = `0x${"Ab".repeat(20)}`;
  const bundle = prepareCeremony(input({ registry, response: 0, tag: "sep2127-v1" }));
  assert.equal(bundle.to, `0x${"ab".repeat(20)}`);
  assert.equal(bundle.calls.validationRequest.to, bundle.to);
  assert.equal(bundle.response, 0);
  assert.equal(bundle.tag, "sep2127-v1");
  const open = prepareCeremony(input({
    agentId: 9,
    registration: { type: REGISTRATION_TYPE, name: "Bare", services: [{ name: "web", endpoint: "https://example.com/" }] },
  }));
  assert.equal(open.agentId, "9");
  assert.equal(Object.hasOwn(open.registration, "registrations"), false);
  assert.throws(() => prepareCeremony(input({ registry: "0x1234" })), /bad_address/);
  assert.throws(() => prepareCeremony(input({ tag: "starred" })), /tag_is_reputation_feedback/);
  assert.throws(() => prepareCeremony(input({ tag1: "starred" })), /mixed_tag_namespaces/);
  assert.throws(() => prepareCeremony(input({ response: 101 })), /response_out_of_range/);
  assert.throws(() => prepareCeremony(input({ broadcast: true })), /broadcast_forbidden/);
  assert.throws(() => prepareCeremony(input({ privateKey: "nope" })), /forbidden_secret/);
  assert.throws(() => prepareCeremony(input({ receipt: { responseHash: "0x" + "ab".repeat(32) } })), /hash_in_receipt_body/);
  assert.throws(() => prepareCeremony(input({
    registration: registration({
      registrations: [
        { agentId: 1, agentRegistry: REGISTRY },
        { agentId: 2, agentRegistry: REGISTRY },
      ],
    }),
  })), /agent_id_required/);
  assert.throws(() => prepareCeremony(input({ agentId: 5 })), /agent_id_not_in_registrations/);
  for (const key of FORBIDDEN_KEYS) {
    assert.throws(() => prepareCeremony(input({ [key]: "x" })), /forbidden_key/);
  }
});

test("cli encode, decode, normalize, and ceremony stay unsigned", async () => {
  const dir = await mkdtemp(join(tmpdir(), "erc8004-kit-"));
  try {
    const bin = join(ROOT, "bin/erc8004-validation-registry-kit.mjs");
    const selectors = JSON.parse((await exec(process.execPath, [bin, "selectors"], { cwd: ROOT })).stdout);
    assert.equal(selectors.length, 6);
    assert.equal(selectors.every((row) => row.broadcast === false && row.unsigned === true), true);
    assert.equal(/0x[0-9a-fA-F]{40}/.test(JSON.stringify(selectors)), false);
    const callPath = join(dir, "call.json");
    await writeFile(callPath, JSON.stringify({
      requestHash: `0x${"ab".repeat(32)}`,
      response: 100,
      responseURI: "https://example.com/evidence",
      responseHash: `0x${"cd".repeat(32)}`,
      tag: "wire-conformance-v1",
    }));
    const encoded = JSON.parse((await exec(process.execPath, [bin, "encode", "validationResponse", callPath], { cwd: ROOT })).stdout);
    assert.equal(encoded.broadcast, false);
    assert.equal(encoded.unsigned, true);
    assert.equal(encoded.to, null);
    const decoded = JSON.parse((await exec(process.execPath, [bin, "decode", "validationResponse", encoded.data], { cwd: ROOT })).stdout);
    assert.equal(decoded.kind, "calldata");
    assert.equal(decoded.values.response, 100);
    const registry = `0x${"44".repeat(20)}`;
    const directed = JSON.parse((await exec(process.execPath, [bin, "encode", "validationResponse", callPath, "--registry", registry], { cwd: ROOT })).stdout);
    assert.equal(directed.to, registry);
    assert.equal(directed.broadcast, false);
    const regPath = join(dir, "registration.json");
    await writeFile(regPath, JSON.stringify(registration()));
    const normalized = JSON.parse((await exec(process.execPath, [bin, "normalize-registration", regPath], { cwd: ROOT })).stdout);
    assert.equal(JSON.stringify(normalized.normalized.registrations), JSON.stringify(registration().registrations));
    assert.equal(normalized.normalized.services[0].name, "web");
    const ceremonyPath = join(dir, "ceremony.json");
    await writeFile(ceremonyPath, JSON.stringify(input()));
    const ceremony = JSON.parse((await exec(process.execPath, [bin, "prepare-ceremony", ceremonyPath], { cwd: ROOT })).stdout);
    assert.equal(ceremony.broadcast, false);
    assert.equal(ceremony.unsigned, true);
    assert.equal(ceremony.to, null);
    assert.equal(ceremony.secretsIncluded, false);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test("checksum verifier, copy rules, and pack allowlist", { timeout: 120000 }, async () => {
  const verified = await exec(process.execPath, ["scripts/verify.mjs"], { cwd: ROOT });
  const report = JSON.parse(verified.stdout);
  assert.equal(report.ok, true);
  assert.equal(report.selectors, 6);
  assert.equal(report.roundTrip, true);
  await assertPublicCopy(ROOT);
  const npm = await exec("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], { cwd: ROOT });
  const listing = JSON.parse(npm.stdout);
  const files = listing[0].files.map((file) => file.path.replace(/^package\//, ""));
  assert.equal(files.some((file) => file.startsWith("test/") || file.includes("/test/")), false);
  const expected = new Set(["package.json"]);
  const allow = ["LICENSE-CC0", "LICENSE-MIT", "README.md", "SHA256SUMS.json", "bin", "schema", "scripts", "src", "templates"];
  async function walk(dir, prefix) {
    for (const name of await readdir(dir, { withFileTypes: true })) {
      if (name.name === "node_modules" || name.name.startsWith(".")) continue;
      const rel = prefix ? `${prefix}/${name.name}` : name.name;
      if (name.isDirectory()) await walk(join(dir, name.name), rel);
      else expected.add(rel);
    }
  }
  for (const entry of allow) {
    const full = join(ROOT, entry);
    const info = await stat(full);
    if (info.isDirectory()) await walk(full, entry);
    else expected.add(entry);
  }
  for (const file of files) assert.ok(expected.has(file), file);
  for (const file of expected) assert.ok(files.includes(file), file);
  const rels = [...await listSealFiles(ROOT), "SHA256SUMS.json", "package.json", "scripts/verify.mjs"];
  for (const rel of rels) {
    const text = await readFile(join(ROOT, rel), "utf8");
    for (const rule of CODENAMES) {
      rule.lastIndex = 0;
      assert.equal(rule.test(text), false, rel);
    }
    COMPETITORS.lastIndex = 0;
    assert.equal(COMPETITORS.test(text), false, rel);
  }
  assert.equal(listing[0].name, "@neomorphic/erc8004-validation-registry-kit");
  assert.equal(listing[0].version, "1.0.0");
});
