// SPDX-License-Identifier: MIT
// SARIF 2.1.0 for GitHub code scanning.

import { WARN_CODES } from "./diagnose.mjs";

const RULE_TEXT = {
  a2a_invalid_or_missing_card: "Agent card is missing name, a url or supportedInterfaces field, or a skills array.",
  cors_missing_payment_required: "HTTP 402 is missing Access-Control-Allow-Origin or does not expose PAYMENT-REQUIRED.",
  erc8004_fabricated_zero_hash: "Registration document contains a fabricated all-zero Keccak hash.",
  erc8004_invalid_registration: "agent-registration.json is missing the registration-v1 type or registrations array.",
  erc8004_response_hash_mismatch: "X-ERC8004-Response-Hash does not match Keccak-256 of the response bytes.",
  mcp_initialize_failed: "MCP initialize did not return protocolVersion, capabilities, and serverInfo.name.",
  mcp_missing_readonly_hint: "A tool is missing opposite boolean readOnlyHint and destructiveHint values.",
  mcp_tools_list_failed: "MCP tools/list did not return a tools array.",
  mpp_missing_openapi_offers: "OpenAPI 3.1 document is missing x-payment-info.offers entries.",
  mpp_missing_payment_expose: "MPP 402 is missing the Payment challenge or exposed payment headers.",
  sep2127_missing_ai_catalog: "AI catalog is missing specVersion 0.9, host.displayName, or a valid entry.",
  sep2127_missing_canonical_server_card: "Server card is missing, carries specVersion, or fails ETag, HEAD, OPTIONS, or 304 parity.",
  ssrf_blocked: "The URL was rejected by the address guard.",
  x402_header_over_6500: "PAYMENT-REQUIRED is between 6501 and 8192 bytes.",
  x402_header_overflow_8192: "PAYMENT-REQUIRED or the header block is larger than 8192 bytes.",
  x402_invalid_payment_required: "PAYMENT-REQUIRED is not valid base64 JSON or raw JSON.",
  x402_missing_bazaar_extension: "The payment challenge has no extensions.bazaar object.",
  x402_not_402: "GET or HEAD did not return HTTP 402.",
};

function ruleText(code) {
  return RULE_TEXT[code] || code;
}

export function toSarif(report, version = "1.0.0") {
  const rules = [];
  const seen = new Set();
  const results = [];
  for (const code of report.failureCodes || []) {
    if (!seen.has(code)) {
      seen.add(code);
      rules.push({
        id: code,
        shortDescription: { text: ruleText(code) },
        help: { text: ruleText(code) },
        defaultConfiguration: { level: WARN_CODES.has(code) ? "warning" : "error" },
      });
    }
    results.push({
      ruleId: code,
      level: WARN_CODES.has(code) ? "warning" : "error",
      message: { text: ruleText(code) },
      locations: [{
        physicalLocation: {
          artifactLocation: { uri: report.url || "" },
        },
      }],
    });
  }
  return {
    $schema: "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/main/sarif-2.1/schema/sarif-schema-2.1.0.json",
    version: "2.1.0",
    runs: [{
      tool: {
        driver: {
          name: "wire-conformance-doctor",
          version,
          informationUri: "https://github.com/epistemedeus/x402-data-gateway-skills",
          rules,
        },
      },
      results,
    }],
  };
}
