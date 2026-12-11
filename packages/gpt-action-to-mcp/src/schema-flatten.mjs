import { cleanText } from "./text.mjs";

const MAX_DEPTH = 12;
const MAX_BRANCHES = 8;
const MAX_PROPS = 64;
const PRIMITIVE = new Set(["string", "number", "integer", "boolean", "null"]);

export function jsonPointer(doc, ref) {
  if (typeof ref !== "string" || !ref.startsWith("#/")) return null;
  let parts;
  try {
    parts = ref
      .slice(2)
      .split("/")
      .map((part) => part.replaceAll("~1", "/").replaceAll("~0", "~"));
  } catch {
    return null;
  }
  if (parts.length > 32) return null;
  let cursor = doc;
  for (const part of parts) {
    if (!cursor || typeof cursor !== "object" || !(part in cursor)) return null;
    cursor = cursor[part];
  }
  return cursor;
}

function warnOnce(warnings, seen, code, message) {
  if (seen.has(code)) return;
  seen.add(code);
  warnings.push({ code, message });
}

function clip(value, max = 300) {
  return cleanText(typeof value === "string" ? value : "", max);
}

function joinText(parts, max = 300) {
  const text = parts.filter((part) => typeof part === "string" && part.trim()).join(" ");
  return clip(text, max);
}

function isExternalRef(ref) {
  if (typeof ref !== "string" || ref.startsWith("#/") || ref === "#") return false;
  const lower = ref.toLowerCase();
  return (
    lower.startsWith("http://")
    || lower.startsWith("https://")
    || lower.startsWith("file://")
    || lower.startsWith("//")
    || !ref.startsWith("#")
  );
}

function capObject(schema) {
  return { type: "object", description: schema };
}

function copyEnum(list) {
  if (!Array.isArray(list)) return undefined;
  const out = [];
  for (const item of list) {
    if (!["string", "number", "boolean"].includes(typeof item)) continue;
    if (out.length >= 32) break;
    if (!out.includes(item)) out.push(item);
  }
  return out.length ? out : undefined;
}

function typesOf(schema) {
  if (!schema || typeof schema !== "object") return [];
  if (Array.isArray(schema.type)) return schema.type.map(String);
  if (typeof schema.type === "string") return [schema.type];
  if (schema.properties) return ["object"];
  if (schema.enum) return ["string"];
  return [];
}

function isObjectBranch(schema) {
  if (!schema || typeof schema !== "object") return false;
  if (schema.properties) return true;
  const types = typesOf(schema);
  return types.includes("object") || types.length === 0;
}

function isPrimitiveBranch(schema) {
  if (!schema || typeof schema !== "object" || schema.properties) return false;
  const types = typesOf(schema);
  if (schema.enum && types.every((item) => PRIMITIVE.has(item) || item === "string")) return true;
  return types.length > 0 && types.every((item) => PRIMITIVE.has(item));
}

function mergeProperty(left, right) {
  if (!left) return right;
  if (!right) return left;
  const description = joinText([left.description, right.description]);
  const enumValues = copyEnum([...(left.enum || []), ...(right.enum || [])]);
  if ((left.properties || right.properties) && (left.properties || left.type === "object" || right.properties || right.type === "object")) {
    const names = [];
    for (const name of [...Object.keys(left.properties || {}), ...Object.keys(right.properties || {})]) {
      if (!names.includes(name) && names.length < MAX_PROPS) names.push(name);
    }
    const properties = {};
    for (const name of names) properties[name] = mergeProperty(left.properties?.[name], right.properties?.[name]);
    const required = [...new Set([...(left.required || []), ...(right.required || [])])].filter((name) => names.includes(name)).slice(0, MAX_PROPS);
    const out = { type: "object", properties };
    if (required.length) out.required = required;
    if (description) out.description = description;
    if (enumValues) out.enum = enumValues;
    if (left.additionalProperties === false && right.additionalProperties === false) out.additionalProperties = false;
    return out;
  }
  const out = { ...left, ...right };
  if (description) out.description = description;
  else delete out.description;
  if (enumValues) out.enum = enumValues;
  else delete out.enum;
  return out;
}

function additionalIsSafe(branches) {
  return branches.every((branch) => {
    if (!branch || typeof branch !== "object") return true;
    if (branch.additionalProperties === false || branch.additionalProperties === undefined) return true;
    return false;
  });
}

function mergeAllOf(branches, seedDescription) {
  let properties = {};
  const required = [];
  const descriptions = seedDescription ? [seedDescription] : [];
  let sawObject = false;
  for (const branch of branches) {
    if (!branch || typeof branch !== "object") continue;
    if (branch.description) descriptions.push(branch.description);
    if (branch.type === "object" || branch.properties) sawObject = true;
    if (branch.properties) {
      const merged = mergeProperty({ type: "object", properties }, { type: "object", properties: branch.properties, required: branch.required });
      properties = merged.properties || {};
      for (const name of branch.required || []) {
        if (typeof name === "string" && !required.includes(name)) required.push(name);
      }
    } else if (Array.isArray(branch.required)) {
      for (const name of branch.required) {
        if (typeof name === "string" && !required.includes(name)) required.push(name);
      }
    }
  }
  const out = sawObject || Object.keys(properties).length ? { type: "object", properties } : { type: "object", properties: {} };
  const keptRequired = required.filter((name) => Object.prototype.hasOwnProperty.call(properties, name)).slice(0, MAX_PROPS);
  if (keptRequired.length) out.required = keptRequired.sort();
  const description = joinText(descriptions);
  if (description) out.description = description;
  if (additionalIsSafe(branches)) out.additionalProperties = false;
  return out;
}

function mergePrimitives(branches, note) {
  const enums = copyEnum(branches.flatMap((branch) => branch.enum || []));
  const types = [];
  for (const branch of branches) {
    for (const item of typesOf(branch)) {
      if (!types.includes(item)) types.push(item);
    }
  }
  const descriptions = branches.map((branch) => branch.description);
  const out = {};
  if (types.length === 1) out.type = types[0];
  else if (types.length > 1) out.type = types;
  if (enums) out.enum = enums;
  const description = joinText([note, ...descriptions]);
  if (description) out.description = description;
  if (!out.type && !out.enum) out.type = "string";
  return out;
}

function mergeObjectUnion(branches, note) {
  const names = [];
  for (const branch of branches) {
    for (const name of Object.keys(branch.properties || {})) {
      if (!names.includes(name) && names.length < MAX_PROPS) names.push(name);
    }
  }
  const properties = {};
  for (const name of names) {
    let current;
    for (const branch of branches) {
      if (branch.properties && branch.properties[name]) current = mergeProperty(current, branch.properties[name]);
    }
    if (current) properties[name] = current;
  }
  const sets = branches.map((branch) => new Set(Array.isArray(branch.required) ? branch.required : []));
  const required = names.filter((name) => sets.every((set) => set.has(name)));
  const out = { type: "object", properties };
  if (required.length) out.required = required.sort();
  if (additionalIsSafe(branches)) out.additionalProperties = false;
  const description = joinText([note, ...branches.map((branch) => branch.description)]);
  if (description) out.description = description;
  return out;
}

function unionNote(kind, count, discriminator) {
  const label = kind === "oneOf" ? "oneOf" : "anyOf";
  const base = `Normalized ${label} union of ${count} variants.`;
  return discriminator ? `${base} Discriminator property: ${discriminator}.` : base;
}

export function flattenSchema(schema, doc) {
  const warnings = [];
  const seen = new Set();
  const out = walk(schema, doc, 0, [], warnings, seen);
  return { schema: out, warnings };
}

function walk(schema, doc, depth, stack, warnings, seen) {
  if (depth > MAX_DEPTH) return capObject("Schema depth cap reached.");
  if (!schema || typeof schema !== "object" || Array.isArray(schema)) return { type: "object" };
  if (typeof schema.$ref === "string") return resolveRef(schema, doc, depth, stack, warnings, seen);
  if (Array.isArray(schema.allOf)) return flattenAll(schema, doc, depth, stack, warnings, seen);
  if (Array.isArray(schema.oneOf)) return flattenUnion(schema, "oneOf", doc, depth, stack, warnings, seen);
  if (Array.isArray(schema.anyOf)) return flattenUnion(schema, "anyOf", doc, depth, stack, warnings, seen);
  return copyPlain(schema, doc, depth, stack, warnings, seen);
}

function resolveRef(schema, doc, depth, stack, warnings, seen) {
  const ref = schema.$ref;
  if (isExternalRef(ref)) {
    warnOnce(
      warnings,
      seen,
      "external-ref-refused",
      "An external schema reference was refused and was not fetched.",
    );
    return capObject("External reference refused.");
  }
  if (!ref.startsWith("#/")) return capObject("External reference refused.");
  if (stack.includes(ref) || stack.length >= MAX_DEPTH) {
    warnOnce(warnings, seen, "schema-cycle-broken", "A cyclic schema reference was omitted.");
    return capObject("Recursive reference omitted.");
  }
  const target = jsonPointer(doc, ref);
  if (!target || typeof target !== "object" || Array.isArray(target)) return { type: "object" };
  stack.push(ref);
  const resolved = walk(target, doc, depth + 1, stack, warnings, seen);
  stack.pop();
  if (typeof schema.description === "string") {
    const description = clip(schema.description);
    if (description) resolved.description = description;
  }
  return resolved;
}

function parentSeed(schema, doc, depth, stack, warnings, seen) {
  const parent = { ...schema };
  delete parent.allOf;
  delete parent.oneOf;
  delete parent.anyOf;
  delete parent.$ref;
  const meaningful = parent.properties || parent.required || parent.type || parent.enum || parent.description;
  if (!meaningful) return null;
  return walk(parent, doc, depth + 1, stack, warnings, seen);
}

function flattenAll(schema, doc, depth, stack, warnings, seen) {
  const branches = [];
  const seed = parentSeed(schema, doc, depth, stack, warnings, seen);
  if (seed) branches.push(seed);
  for (const item of schema.allOf.slice(0, MAX_BRANCHES)) {
    branches.push(walk(item, doc, depth + 1, stack, warnings, seen));
  }
  return mergeAllOf(branches, clip(schema.description));
}

function flattenUnion(schema, kind, doc, depth, stack, warnings, seen) {
  const seed = parentSeed(schema, doc, depth, stack, warnings, seen);
  let branches = schema[kind].slice(0, MAX_BRANCHES).map((item) => walk(item, doc, depth + 1, stack, warnings, seen));
  if (seed && seed.properties) branches = branches.map((branch) => mergeProperty(seed, branch) || branch);
  const discriminator = schema.discriminator && typeof schema.discriminator.propertyName === "string"
    ? clip(schema.discriminator.propertyName, 40)
    : "";
  const note = joinText([clip(schema.description), unionNote(kind, branches.length, discriminator)]);
  if (branches.length === 1) {
    const only = branches[0];
    if (note && only && typeof only === "object") only.description = joinText([only.description, note]);
    return only;
  }
  const objects = branches.filter(isObjectBranch);
  const primitives = branches.filter(isPrimitiveBranch);
  if (objects.length === 0) return mergePrimitives(primitives.length ? primitives : branches, note);
  const merged = mergeObjectUnion(objects, note);
  if (primitives.length && objects.length !== branches.length) {
    const extra = primitives.map((branch) => typesOf(branch).join("|") || "value").join(", ");
    merged.description = joinText([merged.description, `Also allows ${extra}.`]);
  }
  return merged;
}

function copyPlain(schema, doc, depth, stack, warnings, seen) {
  const out = {};
  if (Array.isArray(schema.type)) out.type = schema.type.map(String).slice(0, 8);
  else if (typeof schema.type === "string") out.type = schema.type;
  const description = clip(schema.description);
  if (description) out.description = description;
  const enums = copyEnum(schema.enum);
  if (enums) out.enum = enums;
  if (typeof schema.format === "string") {
    const format = clip(schema.format, 40);
    if (format) out.format = format;
  }
  if (schema.properties && typeof schema.properties === "object" && !Array.isArray(schema.properties)) {
    out.properties = {};
    const names = Object.keys(schema.properties).slice(0, MAX_PROPS);
    for (const name of names) {
      out.properties[name] = walk(schema.properties[name], doc, depth + 1, stack, warnings, seen);
    }
  }
  if (Array.isArray(schema.required)) {
    out.required = schema.required.filter((item) => typeof item === "string").slice(0, MAX_PROPS);
  }
  if (schema.items) out.items = walk(schema.items, doc, depth + 1, stack, warnings, seen);
  if (schema.additionalProperties === false) out.additionalProperties = false;
  else if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
    out.additionalProperties = walk(schema.additionalProperties, doc, depth + 1, stack, warnings, seen);
  }
  if (schema.nullable === true) {
    if (typeof out.type === "string") out.type = [out.type, "null"];
    else out.description = joinText([out.description, "Value may be null."]);
  }
  if (!out.type && !out.properties && !out.enum && !out.items) return { type: "string", ...(out.description ? { description: out.description } : {}) };
  return out;
}
