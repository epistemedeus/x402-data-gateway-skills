// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { FORBIDDEN_PII_KEYS, assertAnonymized, assertNoForbiddenPii, sha256Host } from "./anonymize.mjs";
import { detectCommandMcp } from "./command-mcp-detect.mjs";
import { SARIF_RULES, toSarif } from "./sarif.mjs";
import { auditTools, collectTools } from "./safety-annotations.mjs";
import {
  assessAddress,
  classifySocket,
  fetchDocument,
  parseRpc,
  readAiCatalog,
  readServerCard,
  scanRemote,
} from "./scanner-preflight.mjs";
import { inspectManifest, inspectString } from "./unicode-hygiene.mjs";

export {
  FORBIDDEN_PII_KEYS,
  SARIF_RULES,
  assertAnonymized,
  assertNoForbiddenPii,
  assessAddress,
  auditTools,
  classifySocket,
  collectTools,
  detectCommandMcp,
  fetchDocument,
  inspectManifest,
  inspectString,
  parseRpc,
  readAiCatalog,
  readServerCard,
  scanRemote,
  sha256Host,
  toSarif,
};

export function checkManifest(manifest) {
  const unicode = inspectManifest(manifest);
  const commands = detectCommandMcp(unicode.sanitized);
  const safety = auditTools(collectTools(unicode.sanitized));
  const findings = [
    ...unicode.findings,
    ...commands.map((item) => ({
      code: "chatgpt_command_mcp_detected",
      severity: "error",
      path: item.path,
      message: `Local command MCP detected (${item.launcher})`,
      launcher: item.launcher,
    })),
    ...safety,
  ];
  return {
    kind: "manifest-preflight",
    ok: findings.length === 0,
    finding_count: findings.length,
    findings,
    sanitized_manifest: unicode.sanitized,
    scaffolds: commands.map((item) => ({
      path: item.path,
      launcher: item.launcher,
      catalog_spec_version: item.scaffold.ai_catalog.specVersion,
      server_card_has_spec_version: Object.hasOwn(item.scaffold.server_card, "specVersion"),
      templates: item.scaffold.templates,
    })),
  };
}

export function fixManifest(manifest) {
  const unicode = inspectManifest(manifest);
  return {
    manifest: unicode.sanitized,
    removals: unicode.findings.map((item) => ({
      path: item.path,
      codepoints: item.codepoints,
    })),
  };
}

function looksLikeManifest(doc) {
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) return false;
  return Boolean(doc.author || doc.mcpServers || doc.tools || doc.openapi || doc.name_for_human || doc.schema_version || doc.servers);
}

export function mergeReports(manifestReport, remote) {
  const findings = [...manifestReport.findings, ...remote.findings];
  return {
    kind: "manifest-preflight",
    ok: findings.length === 0,
    finding_count: findings.length,
    findings,
    sanitized_manifest: manifestReport.sanitized_manifest,
    scaffolds: manifestReport.scaffolds,
    outcome: remote.outcome,
    target_hash: remote.target_hash,
    http_status: remote.http_status,
    initialize_ok: remote.initialize_ok,
    tools_list_ok: remote.tools_list_ok,
    tool_count: remote.tool_count,
    cors_ok: remote.cors_ok,
    oauth_review_gap: remote.oauth_review_gap,
    catalog_spec_version: remote.catalog_spec_version,
    server_card_present: remote.server_card_present,
    server_card_has_spec_version: remote.server_card_has_spec_version,
    server_card_accepted: remote.server_card_accepted,
    safety_block: remote.safety_block,
  };
}

export async function checkTarget(spec, options = {}) {
  if (typeof spec === "string" && /^https?:\/\//i.test(spec)) {
    let pathname = "";
    try {
      pathname = new URL(spec).pathname;
    } catch {
      pathname = "";
    }
    if (pathname.endsWith(".json") || pathname.includes("manifest") || pathname.includes("ai-plugin")) {
      try {
        const doc = await fetchDocument(spec, options);
        if (doc.json && looksLikeManifest(doc.json)) {
          const report = checkManifest(doc.json);
          if (options.remote) return mergeReports(report, await scanRemote(options.remote, options));
          return report;
        }
      } catch {
        // The URL is probed as a remote MCP endpoint below.
      }
    }
    return scanRemote(spec, options);
  }
  const report = checkManifest(spec);
  if (options.remote) return mergeReports(report, await scanRemote(options.remote, options));
  return report;
}
