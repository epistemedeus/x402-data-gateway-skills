// SPDX-License-Identifier: MIT OR CC0-1.0
// Validation registry tags stay separate from reputation feedback tag1 and tag2.

export const VALIDATION_TAGS = Object.freeze([
  "wire-conformance-v1",
  "sep2127-v1",
  "x402-budget-v1",
  "mpp-challenge-v1",
  "a2a-card-v1",
  "mcp-safety-v1",
]);

const VALIDATION_SET = new Set(VALIDATION_TAGS);
const PRINTABLE = /^[\x21-\x7e]{1,128}$/;

export function bidiCodePoint(value) {
  if (typeof value !== "string") return false;
  for (const char of value) {
    const code = char.codePointAt(0);
    if (code >= 0x200b && code <= 0x200f) return true;
    if (code >= 0x202a && code <= 0x202e) return true;
    if (code >= 0x2066 && code <= 0x2069) return true;
    if (code === 0xfeff) return true;
  }
  return false;
}

export function assertNoBidi(value, path = "$") {
  if (typeof value === "string") {
    if (bidiCodePoint(value)) throw new Error(`bidi_rejected ${path}`);
    return;
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertNoBidi(item, `${path}[${index}]`));
    return;
  }
  if (value && typeof value === "object") {
    for (const [key, item] of Object.entries(value)) {
      if (bidiCodePoint(key)) throw new Error(`bidi_rejected ${path}`);
      assertNoBidi(item, `${path}.${key}`);
    }
  }
}

export function classifyTag(value) {
  if (typeof value !== "string") return { namespace: "rejected", reason: "bad_tag" };
  if (bidiCodePoint(value)) return { namespace: "rejected", reason: "bidi" };
  if (!PRINTABLE.test(value)) return { namespace: "rejected", reason: "non_ascii" };
  const lower = value.toLowerCase();
  for (const tag of VALIDATION_TAGS) {
    if (tag.toLowerCase() !== lower) continue;
    if (tag === value) return { namespace: "validation", tag };
    return { namespace: "rejected", reason: "validation_tag_case" };
  }
  const shape = /^(?:0x)?[0-9a-fA-F]{64}$/.test(value) ? "bytes32" : "text";
  return { namespace: "reputation", tag: value, shape };
}

export function assertValidationTag(value) {
  const found = classifyTag(value);
  if (found.namespace === "reputation") throw new Error("tag_is_reputation_feedback");
  if (found.namespace !== "validation") throw new Error(`bad_validation_tag_${found.reason}`);
  return found.tag;
}

export function assertReputationTag(value, slot = "tag1") {
  const found = classifyTag(value);
  if (found.namespace === "validation" || found.reason === "validation_tag_case") {
    throw new Error("tag_is_validation_registry");
  }
  if (found.namespace !== "reputation") throw new Error(`bad_reputation_${slot}_${found.reason}`);
  return found.tag;
}

export function assertTagSeparation(record) {
  if (!record || typeof record !== "object" || Array.isArray(record)) throw new Error("bad_record");
  const hasValidation = Object.prototype.hasOwnProperty.call(record, "tag");
  const hasFeedback = Object.prototype.hasOwnProperty.call(record, "tag1")
    || Object.prototype.hasOwnProperty.call(record, "tag2");
  if (hasValidation && hasFeedback) throw new Error("mixed_tag_namespaces");
  if (hasValidation) assertValidationTag(record.tag);
  if (Object.prototype.hasOwnProperty.call(record, "tag1")) assertReputationTag(record.tag1, "tag1");
  if (Object.prototype.hasOwnProperty.call(record, "tag2")) assertReputationTag(record.tag2, "tag2");
  return true;
}
