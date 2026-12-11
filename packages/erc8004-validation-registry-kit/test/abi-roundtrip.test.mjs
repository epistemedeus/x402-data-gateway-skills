import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";
import {
  assertKnownSelectors,
  decodeCall,
  encodeCall,
  encodeReturn,
  EXPECTED_SELECTORS,
  listSelectors,
} from "../src/abi-codec.mjs";
import { keccak256 } from "../src/keccak256.mjs";

const HASH = `0x${"ab".repeat(32)}`;
const OTHER = `0x${"cd".repeat(32)}`;
const MAX256 = ((1n << 256n) - 1n).toString(10);
const CAFE = `caf${String.fromCharCode(0x00e9)}`;
const CJK = String.fromCharCode(0x72d0, 0x72f8);

function pad(value) {
  return value.padStart(64, "0");
}

test("keccak256 matches the empty, abc, and fox vectors and is not sha3-256", () => {
  assert.equal(keccak256(""), "0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470");
  assert.equal(keccak256("abc"), "0x4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45");
  assert.equal(
    keccak256("The quick brown fox jumps over the lazy dog"),
    "0x4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15",
  );
  assert.equal(keccak256("a".repeat(135)), "0x34367dc248bbd832f4e3e69dfaac2f92638bd0bbd18f2912ba4ef454919cf446");
  assert.equal(keccak256("a".repeat(136)), "0xa6c4d403279fe3e0af03729caada8374b5ca54d8065329a3ebcaeb4b60aa386e");
  assert.equal(keccak256("b".repeat(200)), "0xdbd0c053f63c64c156e3a86a2f0a64fa9cfaa347e61e7d28f7b591b4a6d5d17d");
  assert.notEqual(keccak256(""), `0x${createHash("sha3-256").update("").digest("hex")}`);
  assert.notEqual(keccak256("abc"), `0x${createHash("sha3-256").update("abc").digest("hex")}`);
  assert.notEqual(
    keccak256("The quick brown fox jumps over the lazy dog"),
    `0x${createHash("sha3-256").update("The quick brown fox jumps over the lazy dog").digest("hex")}`,
  );
});

test("the six selectors are the keccak prefixes of the canonical signatures", () => {
  assert.deepEqual(assertKnownSelectors(), EXPECTED_SELECTORS);
  const rows = listSelectors();
  assert.equal(rows.length, 6);
  for (const row of rows) {
    assert.equal(row.selector, EXPECTED_SELECTORS[row.name]);
    assert.equal(row.broadcast, false);
    assert.equal(row.unsigned, true);
    assert.equal(Object.hasOwn(row, "to"), false);
  }
});

test("static calldata layout matches the ABI head words", () => {
  const agent = encodeCall("getAgentValidations", { agentId: 1 });
  assert.equal(agent.data, `0x8d5d0c2d${"0".repeat(63)}1`);
  assert.equal(agent.broadcast, false);
  assert.equal(agent.unsigned, true);
  assert.equal(agent.to, null);
  const calls = encodeCall("getValidatorRequests", { validatorAddress: `0x${"11".repeat(20)}` });
  assert.equal(calls.data, `0x4bf3158c${"0".repeat(24)}${"11".repeat(20)}`);
  const summary = encodeCall("getSummary", { agentId: 0, validatorAddresses: [], tag: "" });
  assert.equal(summary.data, `0x1b7cabd6${pad("0")}${pad("60")}${pad("80")}${"0".repeat(128)}`);
});

test("dynamic address arrays, utf-8 strings, and uint256 edges round-trip", () => {
  const cases = [
    ["validationRequest", {
      validatorAddress: `0x${"AB".repeat(20)}`,
      agentId: 0,
      requestURI: "",
      requestHash: HASH,
    }],
    ["validationRequest", {
      validatorAddress: `0x${"ab".repeat(20)}`,
      agentId: MAX256,
      requestURI: `${CJK}${"x".repeat(40)}`,
      requestHash: OTHER,
    }],
    ["validationResponse", {
      requestHash: HASH,
      response: 0,
      responseURI: "",
      responseHash: OTHER,
      tag: "",
    }],
    ["validationResponse", {
      requestHash: OTHER,
      response: 100,
      responseURI: `https://example.com/${CAFE}`,
      responseHash: HASH,
      tag: CAFE,
    }],
    ["getValidationStatus", { requestHash: HASH }],
    ["getSummary", { agentId: "1", validatorAddresses: [], tag: "" }],
    ["getSummary", {
      agentId: MAX256,
      validatorAddresses: [`0x${"11".repeat(20)}`, `0x${"22".repeat(20)}`, `0x${"33".repeat(20)}`],
      tag: CJK,
    }],
    ["getAgentValidations", { agentId: 0 }],
    ["getAgentValidations", { agentId: MAX256 }],
    ["getValidatorRequests", { validatorAddress: `0x${"Ff".repeat(20)}` }],
  ];
  for (const [name, input] of cases) {
    const encoded = encodeCall(name, input);
    assert.equal(encoded.broadcast, false);
    assert.equal(encoded.unsigned, true);
    assert.equal(encoded.to, null);
    assert.equal(encoded.selector, EXPECTED_SELECTORS[name]);
    const decoded = decodeCall(name, encoded.data);
    assert.equal(decoded.kind, "calldata");
    assert.equal(encodeCall(name, decoded.values).data, encoded.data);
  }
});

test("return tuples for status, summary, and hash arrays round-trip", () => {
  const status = {
    validatorAddress: `0x${"44".repeat(20)}`,
    agentId: "99",
    response: 7,
    responseHash: HASH,
    tag: CAFE,
    lastUpdate: MAX256,
  };
  const statusHex = encodeReturn("getValidationStatus", status);
  const statusDecoded = decodeCall("getValidationStatus", statusHex);
  assert.equal(statusDecoded.kind, "return");
  assert.equal(statusDecoded.values.agentId, "99");
  assert.equal(statusDecoded.values.response, 7);
  assert.equal(statusDecoded.values.tag, CAFE);
  assert.equal(statusDecoded.values.lastUpdate, MAX256);
  assert.equal(encodeReturn("getValidationStatus", statusDecoded.values), statusHex);
  const summaryHex = encodeReturn("getSummary", { count: ((1n << 64n) - 1n).toString(10), avgResponse: 0 });
  const summaryDecoded = decodeCall("getSummary", summaryHex);
  assert.equal(summaryDecoded.values.count, ((1n << 64n) - 1n).toString(10));
  assert.equal(summaryDecoded.values.avgResponse, 0);
  const hashes = encodeReturn("getAgentValidations", { requestHashes: [] });
  assert.equal(decodeCall("getAgentValidations", hashes).values.requestHashes.length, 0);
  assert.equal(Buffer.from(hashes.slice(2), "hex").subarray(0, 32).toString("hex"), pad("20"));
  const two = encodeReturn("getValidatorRequests", { requestHashes: [HASH, OTHER] });
  assert.deepEqual(decodeCall("getValidatorRequests", two).values.requestHashes, [HASH, OTHER]);
});

test("uint8 bounds, padding, and address words fail closed", () => {
  const base = {
    requestHash: HASH,
    response: 100,
    responseURI: "https://example.com/a",
    responseHash: OTHER,
    tag: "ab",
  };
  assert.equal(encodeCall("validationResponse", { ...base, response: 0 }).broadcast, false);
  assert.equal(encodeCall("validationResponse", { ...base, response: 100 }).broadcast, false);
  assert.throws(() => encodeCall("validationResponse", { ...base, response: 101 }), /response_out_of_range/);
  assert.throws(() => encodeCall("validationResponse", { ...base, response: -1 }), /bad_uint/);
  assert.throws(() => encodeCall("validationResponse", { ...base, response: 1.5 }), /bad_uint/);
  assert.throws(() => encodeCall("getAgentValidations", { agentId: ((1n << 256n)).toString(10) }), /bad_uint/);
  const encoded = encodeCall("validationResponse", base);
  const buf = Buffer.from(encoded.data.slice(2), "hex");
  assert.equal(buf[4 + 63], 100);
  buf[4 + 63] = 101;
  assert.throws(() => decodeCall("validationResponse", `0x${buf.toString("hex")}`), /response_out_of_range/);
  const wide = Buffer.from(encoded.data.slice(2), "hex");
  wide[4 + 62] = 1;
  wide[4 + 63] = 0;
  assert.throws(() => decodeCall("validationResponse", `0x${wide.toString("hex")}`), /uint_overflow/);
  const text = encodeCall("getSummary", { agentId: 1, validatorAddresses: [], tag: "a" });
  const dirty = Buffer.from(text.data.slice(2), "hex");
  dirty[dirty.length - 1] = 1;
  assert.throws(() => decodeCall("getSummary", `0x${dirty.toString("hex")}`), /bad_padding/);
  const who = encodeCall("getValidatorRequests", { validatorAddress: `0x${"11".repeat(20)}` });
  const high = Buffer.from(who.data.slice(2), "hex");
  high[4] = 1;
  assert.throws(() => decodeCall("getValidatorRequests", `0x${high.toString("hex")}`), /bad_address/);
  assert.throws(() => encodeCall("validationRequest", {
    validatorAddress: "0x0000000000000000000000000000000000000000",
    agentId: 1,
    requestURI: "https://example.com/",
    requestHash: HASH,
  }), /bad_validator/);
});

test("destination stays null unless the caller passes a registry", () => {
  const input = { requestHash: HASH };
  assert.equal(encodeCall("getValidationStatus", input).to, null);
  assert.throws(() => encodeCall("getValidationStatus", { ...input, broadcast: true }), /broadcast_forbidden/);
  assert.throws(() => encodeCall("getValidationStatus", { ...input, unsigned: false }), /unsigned_required/);
  assert.throws(() => encodeCall("getValidationStatus", { ...input, registry: "0x1234" }), /bad_address/);
  assert.throws(() => encodeCall("nope", input), /unknown_function/);
  const registry = `0x${"Aa".repeat(20)}`;
  const encoded = encodeCall("getValidationStatus", { ...input, registry });
  assert.equal(encoded.to, `0x${"aa".repeat(20)}`);
  assert.equal(encoded.broadcast, false);
  assert.equal(encoded.unsigned, true);
  assert.throws(() => encodeReturn("getSummary", { count: "1", avgResponse: 101 }), /uint_bound/);
});
