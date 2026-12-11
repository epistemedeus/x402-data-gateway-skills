// SPDX-License-Identifier: MIT
// Unsigned ABI calldata for validationResponse(bytes32,uint8,string,bytes32,string).

import { functionSelector, VALIDATION_RESPONSE_SIG } from "./keccak256.mjs";

const BYTES32 = /^0x[0-9a-f]{64}$/;
const ADDRESS = /^0x[0-9a-fA-F]{40}$/;
const TAG = /^[\x21-\x7e]{1,32}$/;

function requireBytes32(value, label) {
  if (typeof value !== "string" || !BYTES32.test(value)) {
    throw new Error(`bad_${label}`);
  }
  return Buffer.from(value.slice(2), "hex");
}

function wordUint(value) {
  const word = Buffer.alloc(32);
  let rest = BigInt(value);
  for (let index = 31; index >= 0; index -= 1) {
    word[index] = Number(rest & 0xffn);
    rest >>= 8n;
  }
  return word;
}

function tailString(value) {
  const bytes = Buffer.from(value, "utf8");
  const pad = (32 - (bytes.length % 32)) % 32;
  return Buffer.concat([wordUint(bytes.length), bytes, Buffer.alloc(pad)]);
}

function assertHttpsUri(value) {
  if (typeof value !== "string" || !value.startsWith("https://")) throw new Error("response_uri");
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new Error("response_uri");
  }
  if (url.protocol !== "https:" || url.username || url.password) throw new Error("response_uri");
  return value;
}

export function encodeValidationResponse(input) {
  const requestHash = requireBytes32(input.requestHash, "request_hash");
  const responseHash = requireBytes32(input.responseHash, "response_hash");
  if (!Number.isInteger(input.response) || input.response < 0 || input.response > 100) {
    throw new Error("response_out_of_range");
  }
  const responseURI = assertHttpsUri(input.responseURI);
  if (typeof input.tag !== "string" || !TAG.test(input.tag)) throw new Error("bad_tag");
  let to = null;
  if (input.registry != null && input.registry !== "") {
    if (typeof input.registry !== "string" || !ADDRESS.test(input.registry)) throw new Error("bad_registry");
    to = input.registry;
  }
  const uriTail = tailString(responseURI);
  const tagTail = tailString(input.tag);
  const uriOffset = 5 * 32;
  const tagOffset = uriOffset + uriTail.length;
  const head = Buffer.concat([
    requestHash,
    wordUint(input.response),
    wordUint(uriOffset),
    responseHash,
    wordUint(tagOffset),
  ]);
  const selector = functionSelector(VALIDATION_RESPONSE_SIG);
  const data = Buffer.concat([Buffer.from(selector.slice(2), "hex"), head, uriTail, tagTail]);
  return {
    broadcast: false,
    unsigned: true,
    to,
    selector,
    signature: VALIDATION_RESPONSE_SIG,
    data: `0x${data.toString("hex")}`,
  };
}
