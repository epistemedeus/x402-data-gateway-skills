import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";
import { validateSchema } from "../scripts/verify.mjs";
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  FORBIDDEN_KEYS,
  normalizeKey,
  normalizeRegistration,
  REGISTRATION_TYPE,
} from "../src/registration-normalizer.mjs";
import {
  assertReputationTag,
  assertTagSeparation,
  assertValidationTag,
  classifyTag,
  VALIDATION_TAGS,
} from "../src/taxonomy.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const WALLET = `0x${"1".repeat(40)}`;
const REGISTRY = `eip155:1:0x${"2".repeat(40)}`;
const CARD_A = "https://example.com/.well-known/agent-card.json";
const CARD_B = "https://example.com/.well-known/agent.json";

function registration(overrides = {}) {
  return {
    type: REGISTRATION_TYPE,
    name: "Web Sample",
    services: [
      { name: "Web", endpoint: "https://example.com/" },
      { name: "oasf", endpoint: "ipfs://cid", version: "v0.8.0", skills: ["search"], domains: ["notes"] },
      { name: "a2a", endpoint: CARD_A, version: "v0.3.0" },
      { name: "mcp", endpoint: "https://example.com/mcp", version: "2025-06-18" },
    ],
    ...overrides,
  };
}

test("validation tags stay apart from reputation tag1 and tag2", () => {
  for (const tag of VALIDATION_TAGS) {
    assert.equal(classifyTag(tag).namespace, "validation");
    assert.equal(assertValidationTag(tag), tag);
    assert.throws(() => assertReputationTag(tag, "tag1"), /tag_is_validation_registry/);
    assert.throws(() => assertReputationTag(tag, "tag2"), /tag_is_validation_registry/);
  }
  for (const tag of ["theft", "starred", "tmp.task.requester", "credit.statement", "ab".repeat(32), `0x${"cd".repeat(32)}`]) {
    const found = classifyTag(tag);
    assert.equal(found.namespace, "reputation");
    assert.equal(assertReputationTag(tag, "tag1"), tag);
    assert.throws(() => assertValidationTag(tag), /tag_is_reputation_feedback/);
  }
  assert.equal(classifyTag("ab".repeat(32)).shape, "bytes32");
  assert.throws(() => assertValidationTag(`wire-conformance-v1${String.fromCharCode(0x202e)}`), /bidi/);
  assert.throws(() => assertReputationTag(`starred${String.fromCharCode(0x200b)}`, "tag1"), /bidi/);
  assert.throws(() => assertValidationTag(`star${String.fromCharCode(0xfeff)}`), /bidi/);
  assert.throws(() => assertValidationTag(`ok${String.fromCharCode(0x00e9)}`), /non_ascii/);
  assert.throws(() => assertValidationTag("Wire-conformance-v1"), /validation_tag_case/);
  assert.throws(() => assertReputationTag("Wire-conformance-v1", "tag2"), /tag_is_validation_registry/);
  assert.throws(() => assertTagSeparation({ tag: "wire-conformance-v1", tag1: "starred" }), /mixed_tag_namespaces/);
  assert.equal(assertTagSeparation({ tag: "mcp-safety-v1" }), true);
  assert.equal(assertTagSeparation({ tag1: "uptime", tag2: "day" }), true);
});

test("wild service shapes canonicalize without rewriting endpoints or minted registrations", async () => {
  const first = registration({
    agentWallet: WALLET,
    description: `pay ${WALLET}`,
    registrations: [{ agentRegistry: REGISTRY, agentId: 22, note: "keep" }],
  });
  const normalized = normalizeRegistration(first);
  assert.deepEqual(normalized.normalized.services.map((service) => service.name), ["web", "OASF", "A2A", "MCP"]);
  assert.equal(normalized.normalized.services[1].version, "0.8.0");
  assert.deepEqual(normalized.normalized.services[1].skills, ["search"]);
  assert.equal(normalized.normalized.services[2].endpoint, CARD_A);
  assert.equal(normalized.normalized.services[2].version, "v0.3.0");
  assert.equal(normalized.normalized.services[3].version, "2025-06-18");
  assert.equal(JSON.stringify(normalized.normalized.registrations), JSON.stringify(first.registrations));
  assert.equal(JSON.stringify(normalized.anonymized.registrations), JSON.stringify(first.registrations));
  assert.equal(normalized.normalized.agentWallet, WALLET);
  assert.match(normalized.anonymized.agentWallet, /^redacted:[0-9a-f]{64}$/);
  assert.equal(JSON.stringify(normalized.anonymized).toLowerCase().includes("1".repeat(40)), false);
  assert.equal(JSON.stringify(normalized.anonymized.registrations).includes("2".repeat(40)), true);
  const token = `redacted:${createHash("sha256").update(`erc8004-agent-wallet:${WALLET}`).digest("hex")}`;
  assert.equal(normalized.anonymized.agentWallet, token);
  assert.equal(normalized.anonymized.description.includes(token), true);

  const second = registration({
    services: [
      { name: "web", endpoint: "https://example.com/already" },
      { name: "OASF", endpoint: "ipfs://cid", version: "0.8.0" },
      { name: "A2A", endpoint: CARD_B, version: "0.3.0" },
      { name: "MCP", endpoint: "https://example.com/mcp" },
      { name: "ENS", endpoint: "example.eth", version: "v1" },
      { name: "email", endpoint: "https://example.com/inbox" },
    ],
  });
  const again = normalizeRegistration(second);
  assert.deepEqual(again.normalized.services.map((service) => [service.name, service.version || ""]), [
    ["web", ""],
    ["OASF", "0.8.0"],
    ["A2A", "0.3.0"],
    ["MCP", ""],
    ["ENS", "v1"],
    ["email", ""],
  ]);
  assert.equal(again.normalized.services[2].endpoint, CARD_B);
  assert.equal(again.normalized.services[5].endpoint, "https://example.com/inbox");
  assert.equal(Object.hasOwn(again.normalized, "registrations"), false);
  assert.equal(again.registrationCount, 0);
  assert.equal(again.registrationsPreserved, true);

  const schema = JSON.parse(await readFile(join(ROOT, "schema/normalized-registration.schema.json"), "utf8"));
  validateSchema(schema, normalized);
  validateSchema(schema, again);
});

test("registrations are copied verbatim and invalid entries are not dropped", () => {
  const minted = [{ agentId: 7, agentRegistry: REGISTRY, extra: true }, { agentRegistry: REGISTRY, agentId: "7" }];
  const out = normalizeRegistration(registration({ registrations: minted, services: [{ name: "WEB", endpoint: "https://example.com/" }] }));
  assert.equal(JSON.stringify(out.normalized.registrations), JSON.stringify(minted));
  assert.equal(out.normalized.services[0].name, "web");
  assert.equal(out.registrationCount, 2);
  const sameAddress = `0x${"ab".repeat(20)}`;
  const shared = normalizeRegistration(registration({
    agentWallet: sameAddress,
    registrations: [{ agentId: 1, agentRegistry: `eip155:1:${sameAddress}` }],
    services: [{ name: "Web", endpoint: "https://example.com/" }],
  }));
  assert.equal(shared.normalized.registrations[0].agentRegistry, `eip155:1:${sameAddress}`);
  assert.equal(shared.anonymized.registrations[0].agentRegistry, `eip155:1:${sameAddress}`);
  assert.equal(shared.anonymized.agentWallet.startsWith("redacted:"), true);
  const meta = normalizeRegistration(registration({
    services: [{ name: "Mcp", endpoint: "https://example.com/mcp" }],
    metadata: [{ metadataKey: "agent_wallet", metadataValue: WALLET }],
    agent_wallet: WALLET,
  }));
  assert.equal(meta.normalized.services[0].name, "MCP");
  assert.equal(meta.anonymized.metadata[0].metadataValue.startsWith("redacted:"), true);
  assert.equal(meta.anonymized.agent_wallet.startsWith("redacted:"), true);
  assert.throws(() => normalizeRegistration(registration({
    registrations: [{ agentId: 1, agentRegistry: REGISTRY }, { agentId: 2 }],
  })), /invalid_registration/);
  const bare = normalizeRegistration({ type: REGISTRATION_TYPE, name: "Bare", services: [] });
  assert.deepEqual(bare.normalized.services, []);
  assert.equal(Object.hasOwn(bare.normalized, "registrations"), false);
});

test("forbidden identifier keys, secrets, and bidi text are rejected", () => {
  assert.equal(FORBIDDEN_KEYS.length, 17);
  assert.equal(new Set(FORBIDDEN_KEYS.map((key) => normalizeKey(key))).size, 17);
  for (const key of FORBIDDEN_KEYS) {
    assert.throws(() => normalizeRegistration(registration({ [key]: "x" })), /forbidden_key/);
    assert.throws(() => normalizeRegistration(registration({
      services: [{ name: "web", endpoint: "https://example.com/", [key.toUpperCase()]: "x" }],
    })), /forbidden_key/);
  }
  for (const key of ["from_address", "user-id", "user_Id", "pay_to", "sourceips", "creation-ip", "kya_sub"]) {
    assert.throws(() => normalizeRegistration(registration({ [key]: "x" })), /forbidden_key/);
  }
  assert.doesNotThrow(() => normalizeRegistration(registration({ agentWallet: WALLET })));
  for (const key of ["privateKey", "private_key", "seedPhrase", "mnemonic"]) {
    assert.throws(() => normalizeRegistration(registration({ [key]: "x" })), /forbidden_secret/);
  }
  assert.throws(() => normalizeRegistration(registration({
    description: `hello${String.fromCharCode(0x202e)}`,
  })), /bidi_rejected/);
  const cafe = normalizeRegistration(registration({ description: `caf${String.fromCharCode(0x00e9)}` }));
  assert.equal(cafe.normalized.description, `caf${String.fromCharCode(0x00e9)}`);
});
