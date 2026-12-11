// SPDX-License-Identifier: MIT OR CC0-1.0
// Unsigned first-validator ceremony. Hashes stay outside the bodies they commit to.

import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { encodeCall, normalizeAddress, parseUint256 } from "./abi-codec.mjs";
import { keccak256 } from "./keccak256.mjs";
import {
  assertNoForbiddenKeys,
  assertNoSecrets,
  canonicalJson,
  cloneJson,
  normalizeKey,
  normalizeRegistration,
} from "./registration-normalizer.mjs";
import { assertValidationTag } from "./taxonomy.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const TEMPLATE_PATH = join(ROOT, "templates", "first-validator-ceremony-checklist.json");

function assertUri(value) {
  if (typeof value !== "string" || value.length === 0 || value.length > 2048) throw new Error("bad_uri");
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new Error("bad_uri");
  }
  if (url.username || url.password) throw new Error("bad_uri");
  if (url.protocol !== "https:" && url.protocol !== "ipfs:") throw new Error("bad_uri");
  return value;
}

function hasHashKey(value) {
  if (Array.isArray(value)) return value.some(hasHashKey);
  if (!value || typeof value !== "object") return false;
  for (const key of Object.keys(value)) {
    const normalized = normalizeKey(key);
    if (normalized === "requesthash" || normalized === "responsehash") return true;
    if (hasHashKey(value[key])) return true;
  }
  return false;
}

function sameId(left, right) {
  return parseUint256(left) === parseUint256(right);
}

function selectAgentId(explicit, registrations) {
  const list = registrations || [];
  if (explicit == null) {
    if (list.length !== 1) throw new Error("agent_id_required");
    return parseUint256(list[0].agentId).toString(10);
  }
  if (list.length > 0 && !list.some((entry) => sameId(entry.agentId, explicit))) {
    throw new Error("agent_id_not_in_registrations");
  }
  return parseUint256(explicit).toString(10);
}

function loadChecklist() {
  const template = JSON.parse(readFileSync(TEMPLATE_PATH, "utf8"));
  if (template.broadcast !== false || template.unsigned !== true) throw new Error("checklist_flags");
  return {
    schema: template.schema,
    broadcast: false,
    unsigned: true,
    secretsIncluded: false,
    source: "templates/first-validator-ceremony-checklist.json",
    items: template.items.map((item) => ({
      id: item.id,
      text: item.text,
      pass: item.id === "local-sign" ? false : true,
    })),
  };
}

export function prepareCeremony(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("bad_input");
  assertNoForbiddenKeys(input);
  assertNoSecrets(input);
  if (input.broadcast === true) throw new Error("broadcast_forbidden");
  if (input.unsigned === false) throw new Error("unsigned_required");
  if (Object.prototype.hasOwnProperty.call(input, "tag1") || Object.prototype.hasOwnProperty.call(input, "tag2")) {
    throw new Error("mixed_tag_namespaces");
  }
  const tag = assertValidationTag(input.tag);
  if (!Number.isInteger(input.response) || input.response < 0 || input.response > 100) {
    throw new Error("response_out_of_range");
  }
  const requestURI = assertUri(input.requestURI);
  const responseURI = assertUri(input.responseURI);
  const validatorAddress = normalizeAddress(input.validatorAddress);
  if (validatorAddress === "0x0000000000000000000000000000000000000000") throw new Error("bad_validator");
  let to = null;
  if (input.registry != null && input.registry !== "") to = normalizeAddress(input.registry);
  if (!input.receipt || typeof input.receipt !== "object" || Array.isArray(input.receipt)) {
    throw new Error("bad_receipt");
  }
  const packed = normalizeRegistration(input.registration);
  const registration = packed.normalized;
  if (hasHashKey(registration)) throw new Error("hash_in_request_body");
  const agentId = selectAgentId(input.agentId, registration.registrations);
  const requestBytes = canonicalJson(registration);
  const requestHash = keccak256(requestBytes);
  if (requestBytes.includes(requestHash.slice(2))) throw new Error("hash_in_request_body");
  const receipt = cloneJson(input.receipt);
  assertNoForbiddenKeys(receipt);
  assertNoSecrets(receipt);
  if (hasHashKey(receipt)) throw new Error("hash_in_receipt_body");
  const receiptBytes = canonicalJson(receipt);
  const responseHash = keccak256(receiptBytes);
  if (receiptBytes.includes(responseHash.slice(2))) throw new Error("hash_in_receipt_body");
  const validationRequest = encodeCall("validationRequest", {
    validatorAddress,
    agentId,
    requestURI,
    requestHash,
    registry: to,
  });
  const validationResponse = encodeCall("validationResponse", {
    requestHash,
    response: input.response,
    responseURI,
    responseHash,
    tag,
    registry: to,
  });
  for (const call of [validationRequest, validationResponse]) {
    if (call.broadcast !== false || call.unsigned !== true || call.to !== to) {
      throw new Error("broadcast_forbidden");
    }
  }
  return {
    schema: "neomorphic.erc8004.ceremony-bundle.v1",
    broadcast: false,
    unsigned: true,
    secretsIncluded: false,
    to,
    requestHash,
    responseHash,
    requestURI,
    responseURI,
    tag,
    response: input.response,
    agentId,
    validatorAddress,
    requestBytes,
    receiptBytes,
    registration,
    anonymizedRegistration: packed.anonymized,
    calls: { validationRequest, validationResponse },
    checklist: loadChecklist(),
  };
}
