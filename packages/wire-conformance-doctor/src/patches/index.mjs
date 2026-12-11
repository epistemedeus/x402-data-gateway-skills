// SPDX-License-Identifier: MIT
// Drop-in patches for the measured wire failure codes.

import { renderPatch } from "./templates.mjs";

export const PATCH_FRAMEWORKS = ["cloudflare", "express", "fastify", "hono", "nextjs", "nginx", "vercel"];

export const CODE_PROTOCOL = {
  a2a_invalid_or_missing_card: "a2a",
  cors_missing_payment_required: "x402",
  erc8004_fabricated_zero_hash: "erc8004",
  erc8004_invalid_registration: "erc8004",
  erc8004_response_hash_mismatch: "erc8004",
  mcp_initialize_failed: "mcp",
  mcp_missing_readonly_hint: "mcp",
  mcp_tools_list_failed: "mcp",
  mpp_missing_openapi_offers: "mpp",
  mpp_missing_payment_expose: "mpp",
  sep2127_missing_ai_catalog: "mcp",
  sep2127_missing_canonical_server_card: "mcp",
  x402_header_over_6500: "x402",
  x402_header_overflow_8192: "x402",
  x402_invalid_payment_required: "x402",
  x402_missing_bazaar_extension: "x402",
  x402_not_402: "x402",
};

export const PATCH_CODES = Object.keys(CODE_PROTOCOL).sort();

const ROOT = {
  a2a_invalid_or_missing_card: "Serve /.well-known/agent-card.json with name, url, and skills.",
  cors_missing_payment_required: "Expose PAYMENT-REQUIRED and send Access-Control-Allow-Origin on HTTP 402.",
  erc8004_fabricated_zero_hash: "Remove all-zero hashes from the registration document.",
  erc8004_invalid_registration: "Serve registration-v1 JSON with a registrations array.",
  erc8004_response_hash_mismatch: "Set X-ERC8004-Response-Hash to Keccak-256 of the raw JSON bytes.",
  mcp_initialize_failed: "Accept initialize and return protocolVersion, capabilities, and serverInfo.name.",
  mcp_missing_readonly_hint: "Set readOnlyHint and destructiveHint to opposite booleans on every tool.",
  mcp_tools_list_failed: "Return a tools array from tools/list.",
  mpp_missing_openapi_offers: "Publish OpenAPI 3.1 with x-payment-info.offers.",
  mpp_missing_payment_expose: "Send WWW-Authenticate Payment and expose WWW-Authenticate and Payment-Receipt.",
  sep2127_missing_ai_catalog: "Serve /.well-known/ai-catalog.json at specVersion 0.9 with host.displayName.",
  sep2127_missing_canonical_server_card: "Serve the server card without specVersion, with a quoted SHA-256 ETag.",
  x402_header_over_6500: "Shrink PAYMENT-REQUIRED to 6500 bytes or fewer.",
  x402_header_overflow_8192: "Keep PAYMENT-REQUIRED and the header block at or under 8192 bytes.",
  x402_invalid_payment_required: "Send PAYMENT-REQUIRED as base64 JSON or raw JSON.",
  x402_missing_bazaar_extension: "Add extensions.bazaar to the payment challenge.",
  x402_not_402: "Return HTTP 402 on GET and HEAD with a compact payment challenge.",
};

export function generatePatch(input = {}) {
  const framework = String(input.framework || "").toLowerCase();
  if (!PATCH_FRAMEWORKS.includes(framework)) throw new Error("unknown_framework");
  const raw = Array.isArray(input.codes) ? input.codes : String(input.codes || "").split(",");
  const codes = [];
  for (const item of raw) {
    const code = String(item).trim();
    if (!code) continue;
    if (!CODE_PROTOCOL[code]) throw new Error(`unknown_failure:${code}`);
    if (!codes.includes(code)) codes.push(code);
  }
  if (codes.length === 0) throw new Error("no_codes");
  codes.sort();
  const protocols = [...new Set(codes.map((code) => CODE_PROTOCOL[code]))].sort();
  return {
    framework,
    codes,
    protocols,
    rootCauses: codes.map((code) => ROOT[code]),
    source: renderPatch({ framework, protocols, codes }),
  };
}
