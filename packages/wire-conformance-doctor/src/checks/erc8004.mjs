// SPDX-License-Identifier: MIT
// ERC-8004 registration document and optional out-of-body Keccak-256 header.

import { keccak256Hex } from "../keccak256.mjs";

const TYPE_MARK = "eip-8004#registration-v1";
const ZERO_HASH = /^0x0{64}$/i;

function walkStrings(node, out, depth = 0) {
  if (depth > 12 || node == null) return;
  if (typeof node === "string") {
    out.push(node);
    return;
  }
  if (Array.isArray(node)) {
    for (const item of node) walkStrings(item, out, depth + 1);
    return;
  }
  if (typeof node === "object") {
    for (const value of Object.values(node)) walkStrings(value, out, depth + 1);
  }
}

export async function checkErc8004(pageUrl, ctx) {
  let target;
  try {
    const url = new URL(pageUrl);
    target = url.pathname === "/.well-known/agent-registration.json"
      ? url
      : new URL("/.well-known/agent-registration.json", url.origin);
  } catch {
    return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["invalid_url"] };
  }
  const res = await ctx.request(target, { method: "GET", headers: { Accept: "application/json" } });
  if (!res.ok) {
    if (res.code === "ssrf_blocked") return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["erc8004_blocked"] };
    return { outcome: "unreachable", failureCodes: [], reasons: ["erc8004_unreachable"] };
  }
  const body = ctx.parseJson(res);
  const failureCodes = [];
  const reasons = [];
  const type = body && typeof body.type === "string" ? body.type : "";
  const registrations = body && body.registrations;
  if (res.statusCode !== 200 || !body || !type.includes(TYPE_MARK) || !Array.isArray(registrations)) {
    reasons.push("erc8004_document");
    failureCodes.push("erc8004_invalid_registration");
  }
  const strings = [];
  if (body) walkStrings(body, strings);
  const header = (ctx.headers(res, "x-erc8004-response-hash")[0] || "").trim();
  if (header) strings.push(header);
  if (strings.some((value) => ZERO_HASH.test(value.trim()))) {
    reasons.push("erc8004_zero");
    failureCodes.push("erc8004_fabricated_zero_hash");
  }
  if (header && !ZERO_HASH.test(header)) {
    const actual = keccak256Hex(res.body);
    if (!/^0x[0-9a-fA-F]{64}$/.test(header) || header.toLowerCase() !== actual) {
      reasons.push("erc8004_hash");
      failureCodes.push("erc8004_response_hash_mismatch");
    }
  }
  return {
    outcome: "http",
    failureCodes: [...new Set(failureCodes)].sort(),
    reasons,
    metrics: { registrationOk: failureCodes.length === 0 ? 1 : 0 },
  };
}
