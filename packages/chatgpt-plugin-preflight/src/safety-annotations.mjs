// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

const WRITE_VERBS = new Set(["delete", "drop", "transfer", "charge", "post", "create", "update"]);
const HINTS = ["readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"];

export function collectTools(value, path = "$", parentKey = "") {
  const out = [];
  if (Array.isArray(value)) {
    if (parentKey === "tools") {
      value.forEach((item, index) => {
        if (item && typeof item === "object" && typeof item.name === "string") {
          out.push({ tool: item, path: `${path}[${index}]` });
        }
      });
    }
    value.forEach((item, index) => {
      out.push(...collectTools(item, `${path}[${index}]`, ""));
    });
    return out;
  }
  if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) {
      out.push(...collectTools(child, `${path}.${key}`, key));
    }
  }
  return out;
}

export function auditTools(entries) {
  const findings = [];
  for (const entry of entries) {
    findings.push(...auditTool(entry.tool, entry.path));
  }
  return findings;
}

function auditTool(tool, path) {
  const findings = [];
  const annotations = tool.annotations && typeof tool.annotations === "object" ? tool.annotations : {};
  for (const hint of HINTS) {
    if (typeof annotations[hint] !== "boolean") {
      findings.push(safety(path, `Tool is missing boolean ${hint}`, `missing_${hint.replace(/[A-Z]/g, (char) => `_${char.toLowerCase()}`)}`));
    }
  }
  if (annotations.readOnlyHint === true && annotations.destructiveHint === true) {
    findings.push(safety(path, "readOnlyHint and destructiveHint are both true", "contradictory_read_only_and_destructive"));
  }
  if (hasWriteVerb(tool) && !(annotations.destructiveHint === true || annotations.readOnlyHint === false)) {
    findings.push(safety(path, "Write verb without destructiveHint or readOnlyHint set false", "write_verb_unannotated"));
  }
  const schemaHits = [];
  findComposition(tool.inputSchema, `${path}.inputSchema`, schemaHits);
  findComposition(tool.parameters, `${path}.parameters`, schemaHits);
  if (schemaHits.length) {
    findings.push(safety(path, "JSON Schema composition (oneOf, anyOf, or allOf) is unsupported", "schema_composition"));
  }
  return findings;
}

function safety(path, message, reason) {
  return {
    code: "chatgpt_predispatch_safety_block",
    severity: "error",
    path,
    message,
    reason,
  };
}

function tokens(value) {
  return String(value || "")
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter(Boolean);
}

function hasWriteVerb(tool) {
  const words = new Set([...tokens(tool.name), ...tokens(tool.description)]);
  for (const verb of WRITE_VERBS) {
    if (words.has(verb)) return true;
  }
  return false;
}

function findComposition(schema, path, hits) {
  if (!schema || typeof schema !== "object") return;
  if (Array.isArray(schema)) {
    schema.forEach((item, index) => findComposition(item, `${path}[${index}]`, hits));
    return;
  }
  for (const key of ["oneOf", "anyOf", "allOf"]) {
    if (Object.prototype.hasOwnProperty.call(schema, key)) hits.push(`${path}.${key}`);
  }
  for (const [key, child] of Object.entries(schema)) {
    if (child && typeof child === "object") findComposition(child, `${path}.${key}`, hits);
  }
}
