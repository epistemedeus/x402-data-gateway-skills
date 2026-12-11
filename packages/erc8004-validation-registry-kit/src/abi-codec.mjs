// SPDX-License-Identifier: MIT OR CC0-1.0
// Pure Solidity ABI codec for the six ValidationRegistryUpgradeable calls.

import { functionSelector, keccak256Bytes } from "./keccak256.mjs";
import { assertNoForbiddenKeys, assertNoSecrets } from "./registration-normalizer.mjs";

const ADDRESS = /^0x[0-9a-fA-F]{40}$/;
const BYTES32 = /^0x[0-9a-fA-F]{64}$/;
const UINT = /^(0|[1-9][0-9]*)$/;
const ZERO = "0x0000000000000000000000000000000000000000";

export const FUNCTIONS = Object.freeze([
  {
    name: "validationRequest",
    signature: "validationRequest(address,uint256,string,bytes32)",
    inputs: [
      { name: "validatorAddress", type: "address", rejectZero: true },
      { name: "agentId", type: "uint256" },
      { name: "requestURI", type: "string" },
      { name: "requestHash", type: "bytes32" },
    ],
    outputs: [],
  },
  {
    name: "validationResponse",
    signature: "validationResponse(bytes32,uint8,string,bytes32,string)",
    inputs: [
      { name: "requestHash", type: "bytes32" },
      { name: "response", type: "uint8", max: 100 },
      { name: "responseURI", type: "string" },
      { name: "responseHash", type: "bytes32" },
      { name: "tag", type: "string" },
    ],
    outputs: [],
  },
  {
    name: "getValidationStatus",
    signature: "getValidationStatus(bytes32)",
    inputs: [{ name: "requestHash", type: "bytes32" }],
    outputs: [
      { name: "validatorAddress", type: "address" },
      { name: "agentId", type: "uint256" },
      { name: "response", type: "uint8", max: 100 },
      { name: "responseHash", type: "bytes32" },
      { name: "tag", type: "string" },
      { name: "lastUpdate", type: "uint256" },
    ],
  },
  {
    name: "getSummary",
    signature: "getSummary(uint256,address[],string)",
    inputs: [
      { name: "agentId", type: "uint256" },
      { name: "validatorAddresses", type: "address[]" },
      { name: "tag", type: "string" },
    ],
    outputs: [
      { name: "count", type: "uint64" },
      { name: "avgResponse", type: "uint8", max: 100 },
    ],
  },
  {
    name: "getAgentValidations",
    signature: "getAgentValidations(uint256)",
    inputs: [{ name: "agentId", type: "uint256" }],
    outputs: [{ name: "requestHashes", type: "bytes32[]" }],
  },
  {
    name: "getValidatorRequests",
    signature: "getValidatorRequests(address)",
    inputs: [{ name: "validatorAddress", type: "address" }],
    outputs: [{ name: "requestHashes", type: "bytes32[]" }],
  },
]);

const BY_NAME = new Map(FUNCTIONS.map((fn) => [fn.name, fn]));

export const EXPECTED_SELECTORS = Object.freeze({
  validationRequest: "0xaaf400c4",
  validationResponse: "0x3d659a96",
  getValidationStatus: "0xff2febfc",
  getSummary: "0x1b7cabd6",
  getAgentValidations: "0x8d5d0c2d",
  getValidatorRequests: "0x4bf3158c",
});

export function assertKnownSelectors() {
  for (const fn of FUNCTIONS) {
    if (functionSelector(fn.signature) !== EXPECTED_SELECTORS[fn.name]) {
      throw new Error(`selector_${fn.name}`);
    }
  }
  return EXPECTED_SELECTORS;
}

export function listSelectors() {
  return FUNCTIONS.map((fn) => ({
    name: fn.name,
    signature: fn.signature,
    selector: functionSelector(fn.signature),
    inputs: fn.inputs.map((field) => `${field.type} ${field.name}`),
    outputs: fn.outputs.map((field) => `${field.type} ${field.name}`),
    broadcast: false,
    unsigned: true,
  }));
}

export function requireFunction(name) {
  const fn = BY_NAME.get(name);
  if (!fn) throw new Error("unknown_function");
  return fn;
}

export function parseUint256(value) {
  return parseUint(value, 256);
}

export function normalizeAddress(value) {
  if (typeof value !== "string" || !ADDRESS.test(value)) throw new Error("bad_address");
  return `0x${value.slice(2).toLowerCase()}`;
}

function parseHex(value, label) {
  if (typeof value !== "string" || !/^0x[0-9a-fA-F]*$/.test(value) || value.length % 2 !== 0) {
    throw new Error(label);
  }
  return Buffer.from(value.slice(2), "hex");
}

function parseUint(value, bits) {
  let parsed;
  if (typeof value === "bigint") parsed = value;
  else if (typeof value === "number") {
    if (!Number.isInteger(value) || value < 0) throw new Error("bad_uint");
    parsed = BigInt(value);
  } else if (typeof value === "string" && UINT.test(value)) parsed = BigInt(value);
  else if (typeof value === "string" && /^0x[0-9a-fA-F]+$/.test(value)) parsed = BigInt(value);
  else throw new Error("bad_uint");
  const max = (1n << BigInt(bits)) - 1n;
  if (parsed < 0n || parsed > max) throw new Error("bad_uint");
  return parsed;
}

function wordUint(value) {
  const word = Buffer.alloc(32);
  let rest = value;
  for (let index = 31; index >= 0; index -= 1) {
    word[index] = Number(rest & 0xffn);
    rest >>= 8n;
  }
  return word;
}

function readUint(buf, offset) {
  if (offset < 0 || offset + 32 > buf.length) throw new Error("abi_truncated");
  let value = 0n;
  for (let index = 0; index < 32; index += 1) value = (value << 8n) | BigInt(buf[offset + index]);
  return value;
}

function isDynamic(type) {
  return type === "string" || type.endsWith("[]");
}

function encodeAddress(value, field) {
  const address = normalizeAddress(value);
  if (field.rejectZero && address === ZERO) throw new Error("bad_validator");
  const word = Buffer.alloc(32);
  Buffer.from(address.slice(2), "hex").copy(word, 12);
  return word;
}

function encodeBytes32(value) {
  if (typeof value !== "string" || !BYTES32.test(value)) throw new Error("bad_bytes32");
  return Buffer.from(value.slice(2), "hex");
}

function encodeStatic(field, value) {
  if (field.type === "address") return encodeAddress(value, field);
  if (field.type === "bytes32") return encodeBytes32(value);
  if (field.type === "uint256" || field.type === "uint64" || field.type === "uint8") {
    const bits = Number(field.type.slice(4));
    const parsed = parseUint(value, bits);
    if (field.max != null && parsed > BigInt(field.max)) {
      throw new Error(field.name === "response" ? "response_out_of_range" : "uint_bound");
    }
    return wordUint(parsed);
  }
  throw new Error("bad_type");
}

function encodeString(value) {
  if (typeof value !== "string") throw new Error("bad_string");
  const bytes = Buffer.from(value, "utf8");
  if (bytes.length > 65536) throw new Error("string_too_long");
  const pad = (32 - (bytes.length % 32)) % 32;
  return Buffer.concat([wordUint(BigInt(bytes.length)), bytes, Buffer.alloc(pad)]);
}

function encodeArray(field, values) {
  if (!Array.isArray(values)) throw new Error("bad_array");
  if (values.length > 1024) throw new Error("array_too_long");
  const element = field.type.slice(0, -2);
  const parts = [wordUint(BigInt(values.length))];
  for (const value of values) {
    if (element === "address") parts.push(encodeAddress(value, {}));
    else if (element === "bytes32") parts.push(encodeBytes32(value));
    else throw new Error("bad_type");
  }
  return Buffer.concat(parts);
}

function encodeDynamic(field, value) {
  if (field.type === "string") return encodeString(value);
  if (field.type.endsWith("[]")) return encodeArray(field, value);
  throw new Error("bad_type");
}

export function encodeTuple(fields, values) {
  const heads = [];
  const tails = [];
  let tailBytes = 0;
  const base = fields.length * 32;
  for (const field of fields) {
    if (!Object.prototype.hasOwnProperty.call(values, field.name) || values[field.name] == null) {
      throw new Error(`missing_${field.name}`);
    }
    if (!isDynamic(field.type)) {
      heads.push(encodeStatic(field, values[field.name]));
    } else {
      const tail = encodeDynamic(field, values[field.name]);
      heads.push(wordUint(BigInt(base + tailBytes)));
      tails.push(tail);
      tailBytes += tail.length;
    }
  }
  return Buffer.concat([...heads, ...tails]);
}

function decodeAddress(buf, offset, field) {
  if (offset + 32 > buf.length) throw new Error("abi_truncated");
  for (let index = 0; index < 12; index += 1) {
    if (buf[offset + index] !== 0) throw new Error("bad_address");
  }
  const address = `0x${buf.subarray(offset + 12, offset + 32).toString("hex")}`;
  if (field.rejectZero && address === ZERO) throw new Error("bad_validator");
  return address;
}

function decodeBytes32(buf, offset) {
  if (offset + 32 > buf.length) throw new Error("abi_truncated");
  return `0x${buf.subarray(offset, offset + 32).toString("hex")}`;
}

function decodeUint(buf, offset, field) {
  const bits = Number(field.type.slice(4));
  const value = readUint(buf, offset);
  if (value >= 1n << BigInt(bits)) throw new Error("uint_overflow");
  if (field.max != null && value > BigInt(field.max)) {
    throw new Error(field.name === "response" ? "response_out_of_range" : "uint_bound");
  }
  if (bits <= 8) return Number(value);
  return value.toString(10);
}

function decodeStatic(field, buf, offset) {
  if (field.type === "address") return decodeAddress(buf, offset, field);
  if (field.type === "bytes32") return decodeBytes32(buf, offset);
  if (field.type.startsWith("uint")) return decodeUint(buf, offset, field);
  throw new Error("bad_type");
}

function decodeString(buf, offset) {
  const length = readUint(buf, offset);
  if (length > 65536n) throw new Error("string_too_long");
  const size = Number(length);
  const start = offset + 32;
  const pad = (32 - (size % 32)) % 32;
  if (start + size + pad > buf.length) throw new Error("abi_truncated");
  for (let index = 0; index < pad; index += 1) {
    if (buf[start + size + index] !== 0) throw new Error("bad_padding");
  }
  return new TextDecoder("utf-8", { fatal: true }).decode(buf.subarray(start, start + size));
}

function decodeArray(field, buf, offset) {
  const count = readUint(buf, offset);
  if (count > 1024n) throw new Error("array_too_long");
  const size = Number(count);
  const start = offset + 32;
  if (start + size * 32 > buf.length) throw new Error("abi_truncated");
  const element = field.type.slice(0, -2);
  const out = [];
  for (let index = 0; index < size; index += 1) {
    const at = start + index * 32;
    if (element === "address") out.push(decodeAddress(buf, at, {}));
    else if (element === "bytes32") out.push(decodeBytes32(buf, at));
    else throw new Error("bad_type");
  }
  return out;
}

function decodeDynamic(field, buf, offset) {
  if (field.type === "string") return decodeString(buf, offset);
  if (field.type.endsWith("[]")) return decodeArray(field, buf, offset);
  throw new Error("bad_type");
}

export function decodeTuple(fields, buf) {
  const headSize = fields.length * 32;
  if (buf.length < headSize) throw new Error("abi_truncated");
  const out = {};
  for (let index = 0; index < fields.length; index += 1) {
    const field = fields[index];
    const headAt = index * 32;
    if (!isDynamic(field.type)) {
      out[field.name] = decodeStatic(field, buf, headAt);
    } else {
      const relative = readUint(buf, headAt);
      if (relative % 32n !== 0n || relative < BigInt(headSize) || relative > BigInt(buf.length)) {
        throw new Error("abi_offset");
      }
      out[field.name] = decodeDynamic(field, buf, Number(relative));
    }
  }
  return out;
}

function resolveRegistry(input) {
  const registry = input.registry;
  const to = input.to;
  const registrySet = registry != null && registry !== "";
  const toSet = typeof to === "string" && to !== "";
  if (registrySet && toSet && normalizeAddress(registry) !== normalizeAddress(to)) {
    throw new Error("registry_mismatch");
  }
  if (!registrySet && !toSet) return null;
  return normalizeAddress(registrySet ? registry : to);
}

function envelope(fn, kind, values, to = null) {
  return {
    broadcast: false,
    unsigned: true,
    to,
    name: fn.name,
    kind,
    selector: functionSelector(fn.signature),
    signature: fn.signature,
    values,
  };
}

function guardInput(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("bad_input");
  assertNoForbiddenKeys(input);
  assertNoSecrets(input);
  if (input.broadcast === true) throw new Error("broadcast_forbidden");
  if (input.unsigned === false) throw new Error("unsigned_required");
}

export function encodeCall(name, input) {
  const fn = requireFunction(name);
  guardInput(input);
  const data = Buffer.concat([
    keccak256Bytes(fn.signature).subarray(0, 4),
    encodeTuple(fn.inputs, input),
  ]);
  const to = resolveRegistry(input);
  return {
    broadcast: false,
    unsigned: true,
    to,
    name: fn.name,
    selector: functionSelector(fn.signature),
    signature: fn.signature,
    data: `0x${data.toString("hex")}`,
  };
}

export function encodeReturn(name, values) {
  const fn = requireFunction(name);
  if (!values || typeof values !== "object" || Array.isArray(values)) throw new Error("bad_input");
  assertNoForbiddenKeys(values);
  assertNoSecrets(values);
  if (fn.outputs.length === 0) throw new Error("no_outputs");
  return `0x${encodeTuple(fn.outputs, values).toString("hex")}`;
}

export function decodeCall(name, hex) {
  const fn = requireFunction(name);
  const bytes = parseHex(hex, "bad_hex");
  const selector = keccak256Bytes(fn.signature).subarray(0, 4);
  if (bytes.length >= 4 && bytes.subarray(0, 4).equals(selector)) {
    return envelope(fn, "calldata", decodeTuple(fn.inputs, bytes.subarray(4)));
  }
  if (fn.outputs.length === 0) throw new Error("selector_mismatch");
  return envelope(fn, "return", decodeTuple(fn.outputs, bytes));
}
