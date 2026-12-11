import { parse as parseYaml } from "yaml";
import { classifyUrl } from "./ssrf.mjs";
import { isDualMethod, isHttpMethod, toolAnnotations, toolDescription, toolTitle } from "./hints.mjs";
import { cleanText } from "./text.mjs";

const PATH_SKIP = new Set([
  "parameters",
  "servers",
  "summary",
  "description",
  "$ref",
  "externaldocs",
  "callbacks",
]);

const YAML_FOLD = /: '([^'\n]*)\n([ \t]+)([^'\n]*)\n\n'\n/g;

export function repairYaml(text) {
  return text.replace(YAML_FOLD, (_match, first, _indent, second) => {
    return ` : '${first} ${second.trim()}'\n`;
  });
}

export function parseDocument(text) {
  const source = String(text);
  try {
    return { document: JSON.parse(source), parser: "json" };
  } catch {
    // YAML covers invalid JSON and the folded quote in one corpus file.
  }
  try {
    return { document: parseYaml(source), parser: "yaml" };
  } catch {
    return { document: parseYaml(repairYaml(source)), parser: "yaml-relaxed" };
  }
}

function pointer(doc, ref) {
  if (typeof ref !== "string" || !ref.startsWith("#/")) return null;
  const parts = ref
    .slice(2)
    .split("/")
    .map((part) => part.replaceAll("~1", "/").replaceAll("~0", "~"));
  let cursor = doc;
  for (const part of parts) {
    if (!cursor || typeof cursor !== "object" || !(part in cursor)) return null;
    cursor = cursor[part];
  }
  return cursor;
}

function convertSchema(schema, doc, depth, seen) {
  if (!schema || typeof schema !== "object" || depth > 8) return { type: "object" };
  if (typeof schema.$ref === "string") {
    if (!schema.$ref.startsWith("#/")) return { type: "object" };
    if (seen.has(schema.$ref) || seen.size > 12) return { type: "object" };
    const target = pointer(doc, schema.$ref);
    if (!target) return { type: "object" };
    seen.add(schema.$ref);
    const resolved = convertSchema(target, doc, depth + 1, seen);
    seen.delete(schema.$ref);
    if (typeof schema.description === "string") {
      resolved.description = cleanText(schema.description, 300);
    }
    return resolved;
  }
  const out = {};
  if (Array.isArray(schema.type)) out.type = schema.type.map(String);
  else if (typeof schema.type === "string") out.type = schema.type;
  if (typeof schema.description === "string") out.description = cleanText(schema.description, 300);
  if (Array.isArray(schema.enum)) {
    out.enum = schema.enum.filter((item) => ["string", "number", "boolean"].includes(typeof item)).slice(0, 32);
  }
  if (typeof schema.format === "string") out.format = cleanText(schema.format, 40);
  if (schema.properties && typeof schema.properties === "object") {
    out.properties = {};
    const names = Object.keys(schema.properties).slice(0, 64);
    for (const name of names) {
      out.properties[name] = convertSchema(schema.properties[name], doc, depth + 1, seen);
    }
  }
  if (Array.isArray(schema.required)) {
    out.required = schema.required.filter((item) => typeof item === "string").slice(0, 64);
  }
  if (schema.items) out.items = convertSchema(schema.items, doc, depth + 1, seen);
  if (Array.isArray(schema.anyOf)) out.anyOf = schema.anyOf.slice(0, 8).map((item) => convertSchema(item, doc, depth + 1, seen));
  if (Array.isArray(schema.oneOf)) out.oneOf = schema.oneOf.slice(0, 8).map((item) => convertSchema(item, doc, depth + 1, seen));
  if (Array.isArray(schema.allOf)) out.allOf = schema.allOf.slice(0, 8).map((item) => convertSchema(item, doc, depth + 1, seen));
  if (schema.additionalProperties === false) out.additionalProperties = false;
  else if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
    out.additionalProperties = convertSchema(schema.additionalProperties, doc, depth + 1, seen);
  }
  if (schema.nullable === true) {
    const base = { ...out };
    delete base.nullable;
    return { anyOf: [base, { type: "null" }] };
  }
  if (!out.type && !out.properties && !out.anyOf && !out.oneOf && !out.allOf && !out.enum) {
    return { type: "string" };
  }
  return out;
}

function argName(name, used) {
  let base = String(name).replace(/[^A-Za-z0-9_.-]/g, "_");
  if (!/^[A-Za-z_]/.test(base)) base = `p_${base}`;
  if (base === "body") base = "body_param";
  base = base.slice(0, 64);
  let candidate = base;
  let n = 2;
  while (used.has(candidate)) {
    candidate = `${base.slice(0, 60)}_${n}`;
    n += 1;
  }
  used.add(candidate);
  return candidate;
}

function readParam(raw, doc) {
  let param = raw;
  if (param && typeof param.$ref === "string") param = pointer(doc, param.$ref);
  if (!param || typeof param !== "object" || typeof param.name !== "string") return null;
  const place = String(param.in || "").toLowerCase();
  if (!["path", "query", "header"].includes(place)) return null;
  return {
    name: param.name,
    in: place,
    required: param.required === true || place === "path",
    schema: param.schema || { type: "string" },
  };
}

function collectParams(doc, lists) {
  const map = new Map();
  for (const list of lists) {
    if (!Array.isArray(list)) continue;
    for (const raw of list) {
      const param = readParam(raw, doc);
      if (!param) continue;
      map.set(`${param.in}:${param.name}`, param);
    }
  }
  return [...map.values()];
}

function methodEnum(schema, found) {
  if (!schema || typeof schema !== "object") return found;
  if (Array.isArray(schema)) {
    for (const item of schema) methodEnum(item, found);
    return found;
  }
  if (schema.properties && schema.properties.method && Array.isArray(schema.properties.method.enum)) {
    for (const item of schema.properties.method.enum) found.push(String(item).toLowerCase());
  }
  for (const value of Object.values(schema)) {
    if (value && typeof value === "object") methodEnum(value, found);
  }
  return found;
}

function toolName(operation, method, path, used) {
  const raw = typeof operation.operationId === "string" ? operation.operationId : `${method}_${path}`;
  let base = raw.replace(/[^A-Za-z0-9_-]/g, "_").replace(/_+/g, "_").replace(/^_+|_+$/g, "");
  if (!/^[A-Za-z]/.test(base)) base = `op_${base}`;
  base = base.slice(0, 64) || "op";
  let name = base;
  let n = 2;
  while (used.has(name) || !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(name)) {
    const suffix = `_${n}`;
    name = `${base.slice(0, 64 - suffix.length)}${suffix}`;
    n += 1;
  }
  used.add(name);
  return name;
}

function substituteServer(url, variables) {
  return url.replace(/\{([^}]+)\}/g, (match, name) => {
    const value = variables && variables[name] && variables[name].default;
    if (typeof value !== "string" || !value || /[{}\s]/.test(value)) return match;
    return value;
  });
}

function displayUrl(raw) {
  try {
    const url = new URL(raw);
    url.username = "";
    url.password = "";
    url.hash = "";
    return url.toString().slice(0, 200);
  } catch {
    return String(raw).slice(0, 180);
  }
}

export function classifyServer(entry, options = {}) {
  if (!entry || typeof entry.url !== "string") {
    return { url: "", blocked: true, reason: "absent", allowCall: false };
  }
  const rendered = substituteServer(entry.url, entry.variables);
  if (rendered.includes("{") || rendered.includes("}")) {
    return { url: displayUrl(rendered), blocked: true, reason: "template", allowCall: false };
  }
  const kind = classifyUrl(rendered, options);
  return {
    url: displayUrl(rendered),
    blocked: kind.blocked,
    reason: kind.reason,
    allowCall: kind.allowCall === true,
  };
}

function chooseOrigin(servers) {
  return servers.find((server) => server.allowCall) || null;
}

function requestBody(operation, doc) {
  let body = operation.requestBody;
  if (body && typeof body.$ref === "string") body = pointer(doc, body.$ref);
  if (!body || typeof body !== "object" || !body.content || typeof body.content !== "object") return null;
  const json = body.content["application/json"] || Object.values(body.content)[0];
  if (!json || !json.schema) return { required: body.required === true, schema: { type: "object" } };
  return { required: body.required === true, schema: json.schema };
}

export function extractTools(doc, options = {}) {
  const paths = doc && typeof doc.paths === "object" && doc.paths ? doc.paths : {};
  const documentServers = Array.isArray(doc.servers) ? doc.servers.map((entry) => classifyServer(entry, options)) : [];
  const base = options.baseUrl ? classifyServer({ url: options.baseUrl }, options) : null;
  if (base && base.blocked) throw new Error("Base URL is not a public HTTPS origin.");
  const documentOrigin = (base && base.allowCall && base.url) || chooseOrigin(documentServers)?.url || null;
  const tools = [];
  const rejections = [];
  const used = new Set();
  for (const path of Object.keys(paths)) {
    const item = paths[path];
    if (!item || typeof item !== "object") continue;
    const pathServers = Array.isArray(item.servers) ? item.servers.map((entry) => classifyServer(entry, options)) : null;
    for (const key of Object.keys(item)) {
      const lower = key.toLowerCase();
      if (PATH_SKIP.has(lower) || key.startsWith("x-")) continue;
      if (!isHttpMethod(lower)) {
        rejections.push({ path, method: key, reason: "unknown-method" });
        continue;
      }
      const operation = item[key];
      if (!operation || typeof operation !== "object") continue;
      const opServers = Array.isArray(operation.servers)
        ? operation.servers.map((entry) => classifyServer(entry, options))
        : null;
      const local = opServers || pathServers;
      let origin = documentOrigin;
      if (local) {
        const chosen = chooseOrigin(local);
        origin = chosen ? chosen.url : null;
      }
      const params = collectParams(doc, [item.parameters, operation.parameters]);
      const names = new Set(params.filter((param) => param.in === "path").map((param) => param.name));
      for (const match of path.matchAll(/\{([^}]+)\}/g)) {
        const name = match[1].replace(/[*+]$/, "");
        if (names.has(name)) continue;
        names.add(name);
        params.push({ name, in: "path", required: true, schema: { type: "string" } });
      }
      const body = requestBody(operation, doc);
      const usedArgs = new Set();
      const properties = {};
      const required = [];
      const parameters = [];
      for (const param of params) {
        const arg = argName(param.name, usedArgs);
        properties[arg] = convertSchema(param.schema, doc, 0, new Set());
        if (param.required) required.push(arg);
        parameters.push({ name: param.name, in: param.in, arg });
      }
      if (body) {
        properties.body = convertSchema(body.schema, doc, 0, new Set());
        if (body.required) required.push("body");
      }
      const inputSchema = {
        type: "object",
        properties,
        required: required.sort(),
        additionalProperties: false,
      };
      const enums = methodEnum(inputSchema, []);
      if (isDualMethod(enums)) {
        rejections.push({ path, method: lower, reason: "dual-method" });
        continue;
      }
      const name = toolName(operation, lower, path, used);
      const title = toolTitle(operation, lower, path);
      const annotations = toolAnnotations(operation, lower, title);
      tools.push({
        name,
        title,
        description: toolDescription(operation, title),
        method: lower,
        path,
        origin,
        parameters,
        inputSchema,
        annotations,
      });
    }
  }
  tools.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  return {
    tools,
    rejections,
    declaredServers: documentServers,
    callServer: documentOrigin,
    warnings: collectWarnings(doc, tools),
  };
}

const WALK_SKIP = new Set(["example", "examples", "default", "description", "summary", "externalDocs"]);

function usesComposition(node, doc, seen, depth) {
  if (!node || typeof node !== "object" || depth > 16) return false;
  if (Array.isArray(node)) return node.some((item) => usesComposition(item, doc, seen, depth + 1));
  if (node.oneOf || node.anyOf || node.allOf) return true;
  if (typeof node.$ref === "string" && node.$ref.startsWith("#/") && !seen.has(node.$ref)) {
    const target = pointer(doc, node.$ref);
    if (target) {
      seen.add(node.$ref);
      if (usesComposition(target, doc, seen, depth + 1)) return true;
    }
  }
  for (const [key, value] of Object.entries(node)) {
    if (WALK_SKIP.has(key) || key === "$ref") continue;
    if (value && typeof value === "object" && usesComposition(value, doc, seen, depth + 1)) return true;
  }
  return false;
}

function warning(code, message) {
  return { code, message };
}

export function collectWarnings(doc, tools) {
  const warnings = [];
  const schemes = doc.components && doc.components.securitySchemes;
  if (schemes && typeof schemes === "object" && !Array.isArray(schemes)) {
    let header = false;
    let query = false;
    for (const scheme of Object.values(schemes)) {
      const resolved = scheme && typeof scheme.$ref === "string" ? pointer(doc, scheme.$ref) : scheme;
      if (!resolved || resolved.type !== "apiKey") continue;
      const place = String(resolved.in || "").toLowerCase();
      if (place === "header") header = true;
      if (place === "query") query = true;
    }
    if (header) {
      warnings.push(warning(
        "custom-header-auth",
        "Custom API-key headers must be supplied via server-side env vars and never embedded in MCP URLs.",
      ));
    }
    if (query) {
      warnings.push(warning(
        "query-api-key-auth",
        "Query API keys must be supplied via server-side env vars and never embedded in MCP URLs.",
      ));
    }
  }
  const paths = doc.paths && typeof doc.paths === "object" ? Object.values(doc.paths) : [];
  if (paths.some((item) => usesComposition(item, doc, new Set(), 0))) {
    warnings.push(warning(
      "schema-composition",
      "An operation schema uses oneOf, anyOf, or allOf.",
    ));
  }
  if (!Array.isArray(tools) || tools.length === 0) {
    warnings.push(warning(
      "zero-tools-skills-only-risk",
      "This document produced no tools. A skills-only result can be rejected by a plugin upload.",
    ));
  }
  return warnings;
}
