// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { readFileSync } from "node:fs";

const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));

export const SARIF_RULES = Object.freeze([
  {
    id: "chatgpt_bidi_or_control_char",
    short: "Invisible bidi, zero-width, or control character",
    full: "A manifest field contains a bidi mark, zero-width character, or C0/C1 control character.",
    help: "Remove the reported code points and submit the cleaned manifest.",
  },
  {
    id: "chatgpt_command_mcp_detected",
    short: "Local command or stdio MCP server",
    full: "The manifest starts a local command, stdio transport, or launcher instead of remote Streamable HTTP.",
    help: "Deploy the Node.js 22 bridge or a Cloudflare Worker or Vercel front door and submit that HTTPS endpoint.",
  },
  {
    id: "chatgpt_scanner_unreachable",
    short: "Remote MCP scan did not complete",
    full: "TLS, redirects, GET, HEAD, OPTIONS, initialize, or tools/list did not complete.",
    help: "Serve Streamable HTTP on HTTPS with no open redirect, and answer initialize and tools/list.",
  },
  {
    id: "chatgpt_oauth_review_gap",
    short: "OAuth continuous-review discovery gap",
    full: "A 401 response did not include both WWW-Authenticate and protected-resource metadata.",
    help: "Return WWW-Authenticate and serve /.well-known/oauth-protected-resource.",
  },
  {
    id: "chatgpt_predispatch_safety_block",
    short: "Tool safety annotation block",
    full: "A tool is missing hints, mixes readOnlyHint with destructiveHint, uses an unannotated write verb, or uses schema composition.",
    help: "Set the four hints, keep readOnlyHint and destructiveHint consistent, and use a flat input schema.",
  },
  {
    id: "sep2127_reader",
    short: "AI catalog or MCP server card mismatch",
    full: "AI catalog specVersion must be 0.9 or 1.0 on read. An MCP server card must not include specVersion.",
    help: "Publish specVersion 0.9 or 1.0 on the AI catalog and omit specVersion on the server card.",
  },
]);

export function toSarif(report, options = {}) {
  const uri = options.artifactUri || (report.kind === "remote-preflight" ? "remote" : "manifest.json");
  return {
    version: "2.1.0",
    runs: [
      {
        tool: {
          driver: {
            name: "chatgpt-plugin-preflight",
            version: pkg.version,
            rules: SARIF_RULES.map((rule) => ({
              id: rule.id,
              shortDescription: { text: rule.short },
              fullDescription: { text: rule.full },
              defaultConfiguration: { level: "error" },
              help: { text: rule.help },
            })),
          },
        },
        results: (report.findings || []).map((item) => ({
          ruleId: item.code,
          level: item.severity === "warning" ? "warning" : "error",
          message: { text: item.message },
          locations: [
            {
              physicalLocation: {
                artifactLocation: { uri },
                region: { startLine: 1 },
              },
            },
          ],
        })),
      },
    ],
  };
}
