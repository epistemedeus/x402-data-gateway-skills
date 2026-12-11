import { PACKAGE_VERSION } from "./text.mjs";

const INSTALLER =
  /\bcurl\b|\bwget\b|\bnpx\b|\bpip3?\s+install\b|\bnpm\s+install\b|\|\s*(?:ba)?sh\b|invoke-webrequest|\biwr\b|\birm\b/i;

export function lintSkill(text) {
  const findings = [];
  if (!text.startsWith("---\n")) findings.push("frontmatter");
  if (!/^name: [a-z0-9-]{1,64}$/m.test(text)) findings.push("name");
  if (!/^description: .+$/m.test(text)) findings.push("description");
  if (!/[0-9a-f]{64}/.test(text)) findings.push("sha256");
  if (INSTALLER.test(text)) findings.push("installer");
  if (text.includes(String.fromCharCode(0x2014)) || text.includes(String.fromCharCode(0x2013))) {
    findings.push("dash");
  }
  if (text.includes(`${"$"}49`)) findings.push("price");
  if (text.includes(`contact@${"samedaydesk.com"}`)) findings.push("contact");
  if (text.includes(`support@${"ein.llc"}`)) findings.push("contact");
  return findings;
}

export function renderSkill(manifest) {
  const lines = manifest.tools.map((tool) => {
    const mode = tool.annotations.readOnlyHint ? "read-only" : "destructive";
    return `- ${tool.name} | ${mode}`;
  });
  const text = `---
name: openapi-action-mcp
description: Call the converted OpenAPI action through a Streamable HTTP MCP server.
license: MIT
compatibility: Requires Node.js 22. No remote installer.
metadata:
  author: neomorphic
  version: "${PACKAGE_VERSION}"
---

# OpenAPI action MCP server

Contact: contact@neomorphic.io

Serve the checked-in package against the generated manifest:

    node bin/gpt-action-to-mcp.mjs serve --manifest manifest.json

Manifest SHA-256: ${manifest.manifestSha256}
Server card SHA-256: ${manifest.cardSha256}
Source SHA-256: ${manifest.sourceSha256}

Tools: ${manifest.tools.length}

${lines.join("\n")}
`;
  const findings = lintSkill(text);
  if (findings.length) throw new Error(`SKILL.md failed the local scan: ${findings.join(",")}`);
  return text;
}
