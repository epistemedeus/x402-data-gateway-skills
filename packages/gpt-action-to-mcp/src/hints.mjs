import { cleanText } from "./text.mjs";

export const SAFE_METHODS = Object.freeze(["get", "head", "options", "trace"]);
export const UNSAFE_METHODS = Object.freeze(["post", "put", "patch", "delete"]);
const METHODS = new Set([...SAFE_METHODS, ...UNSAFE_METHODS]);

const READ = /\b(get|list|search|find|query|read|fetch|inspect|check|validate|lookup|describe|show|view)\b/i;
const WRITE =
  /\b(create|update|delete|remove|destroy|send|write|submit|upload|insert|pay|charge|transfer|mint|burn|drop|purge|revoke|cancel|close|assign|unassign)\b/i;

const COACH =
  /^(always|never|do not|important|you must|you should|please|step\s+\d+)\b/i;

export function isHttpMethod(value) {
  return METHODS.has(String(value || "").toLowerCase());
}

export function isDualMethod(methods) {
  const list = methods.map((item) => String(item).toLowerCase());
  const safe = list.some((item) => SAFE_METHODS.includes(item));
  const unsafe = list.some((item) => UNSAFE_METHODS.includes(item));
  return safe && unsafe;
}

export function toolTitle(operation, method, path) {
  const summary = cleanText(operation.summary, 80);
  if (summary) return summary;
  const id = cleanText(operation.operationId, 80);
  if (id) return id;
  return cleanText(`${method.toUpperCase()} ${path}`, 80);
}

export function toolDescription(operation, title) {
  const raw = typeof operation.description === "string" ? operation.description : "";
  const kept = raw
    .split(/(?<=[.!?])\s+|\n+/)
    .map((part) => cleanText(part, 300))
    .filter((part) => part && !COACH.test(part));
  const text = kept.join(" ").trim();
  return cleanText(text || title, 300);
}

export function toolAnnotations(operation, method, title) {
  const verb = `${operation.operationId || ""} ${operation.summary || ""} ${operation.description || ""}`;
  const consequential = operation["x-openai-isConsequential"];
  let readOnly = false;
  if (consequential === true) readOnly = false;
  else if (SAFE_METHODS.includes(method)) readOnly = true;
  else if (method === "post") {
    const write = WRITE.test(verb);
    const read = READ.test(verb);
    readOnly = read && !write;
  }
  const idempotent = method !== "post" && method !== "patch";
  return {
    title,
    readOnlyHint: readOnly,
    destructiveHint: !readOnly,
    idempotentHint: idempotent,
    openWorldHint: true,
  };
}
