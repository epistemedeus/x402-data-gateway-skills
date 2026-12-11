import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { promisify } from "node:util";
import { encodeValidationResponse } from "../src/abi-encode.mjs";
import { functionSelector, keccak256 } from "../src/keccak256.mjs";
import { canonicalJson } from "../src/anonymize.mjs";

const exec = promisify(execFile);
const FOX = "The quick brown fox jumps over the lazy dog";

test("ethereum keccak256 matches the empty, abc, and fox vectors", () => {
  assert.equal(keccak256(""), "0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470");
  assert.equal(keccak256("abc"), "0x4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45");
  assert.equal(keccak256(FOX), "0x4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15");
  const sha3 = `0x${createHash("sha3-256").update("abc").digest("hex")}`;
  assert.notEqual(keccak256("abc"), sha3);
  assert.equal(keccak256(""), keccak256(Buffer.alloc(0)));
});

test("validationResponse selector is the first four keccak bytes", () => {
  const signature = "validationResponse(bytes32,uint8,string,bytes32,string)";
  assert.equal(functionSelector(signature), "0x3d659a96");
  assert.equal(functionSelector(signature), `0x${keccak256(signature).slice(2, 10)}`);
});

test("unsigned calldata uses head words, tail offsets, and uint8 bounds", () => {
  const requestHash = `0x${"11".repeat(32)}`;
  const responseHash = `0x${"22".repeat(32)}`;
  const responseURI = "https://example.com/r";
  const tag = "wire-conformance-v1";
  const encoded = encodeValidationResponse({
    requestHash,
    response: 100,
    responseURI,
    responseHash,
    tag,
  });
  assert.equal(encoded.broadcast, false);
  assert.equal(encoded.unsigned, true);
  assert.equal(encoded.to, null);
  assert.equal(encoded.selector, "0x3d659a96");
  const data = Buffer.from(encoded.data.slice(2), "hex");
  assert.equal(data.length, 292);
  assert.equal(data.subarray(0, 4).toString("hex"), "3d659a96");
  assert.equal(data.subarray(4, 36).toString("hex"), "11".repeat(32));
  assert.equal(data[67], 100);
  assert.equal(data.readUInt32BE(68 + 28), 160);
  assert.equal(data.subarray(100, 132).toString("hex"), "22".repeat(32));
  assert.equal(data.readUInt32BE(132 + 28), 224);
  assert.equal(data.readUInt32BE(164 + 28), responseURI.length);
  assert.equal(data.subarray(196, 196 + responseURI.length).toString("utf8"), responseURI);
  assert.equal(data.readUInt32BE(228 + 28), tag.length);
  assert.equal(data.subarray(260, 260 + tag.length).toString("utf8"), tag);
  assert.equal(data[259], tag.length);
  assert.equal(data[291], 0);
  assert.throws(() => encodeValidationResponse({
    requestHash,
    response: 101,
    responseURI,
    responseHash,
    tag,
  }), /response_out_of_range/);
  assert.throws(() => encodeValidationResponse({
    requestHash,
    response: -1,
    responseURI,
    responseHash,
    tag,
  }), /response_out_of_range/);
  assert.throws(() => encodeValidationResponse({
    requestHash,
    response: 1,
    responseURI: "http://example.com/r",
    responseHash,
    tag,
  }), /response_uri/);
  const pointed = encodeValidationResponse({
    requestHash,
    response: 0,
    responseURI,
    responseHash,
    tag,
    registry: "0x0000000000000000000000000000000000000001",
  });
  assert.equal(pointed.broadcast, false);
  assert.equal(pointed.unsigned, true);
  assert.equal(pointed.to, "0x0000000000000000000000000000000000000001");
  assert.equal(Object.hasOwn(pointed, "privateKey"), false);
});

test("verify-receipt checks out-of-body keccak and rejects a mismatched hash", async () => {
  const receipt = {
    schema: "neomorphic.erc8004.wire-validation.v1",
    score: 7,
    tag: "wire-conformance-v1",
    target_hash: "ab".repeat(32),
  };
  const receiptBytes = canonicalJson(receipt);
  assert.equal(receiptBytes.includes("responseHash"), false);
  const responseHash = keccak256(receiptBytes);
  const dir = await mkdtemp(join(tmpdir(), "erc8004-"));
  const good = join(dir, "good.json");
  const bad = join(dir, "bad.json");
  await writeFile(good, JSON.stringify({ receiptBytes, responseHash }));
  await writeFile(bad, JSON.stringify({ receiptBytes, responseHash: `0x${"00".repeat(32)}` }));
  const bin = join(import.meta.dirname, "..", "bin", "erc8004-wire-validator.mjs");
  const ok = await exec(process.execPath, [bin, "verify-receipt", good]);
  assert.equal(JSON.parse(ok.stdout).ok, true);
  await assert.rejects(exec(process.execPath, [bin, "verify-receipt", bad]));
});
