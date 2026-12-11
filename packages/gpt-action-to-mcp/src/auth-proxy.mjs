const ENV_NAME = /^[A-Z][A-Z0-9_]{0,63}$/;
const QUERY_NAME = /^[A-Za-z0-9._~-]{1,64}$/;

export function utf8Base64(text) {
  const bytes = new TextEncoder().encode(String(text));
  let bin = "";
  for (let i = 0; i < bytes.length; i += 1) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

function token(value) {
  return String(value || "")
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 32);
}

function alloc(base, used) {
  let name = token(base).replace(/^_+/, "");
  if (!name || !/^[A-Z]/.test(name)) name = "UPSTREAM_API_KEY";
  name = name.slice(0, 64);
  if (!ENV_NAME.test(name)) name = "UPSTREAM_API_KEY";
  let candidate = name;
  let n = 2;
  while (used.has(candidate)) {
    const suffix = `_${n}`;
    candidate = `${name.slice(0, 64 - suffix.length)}${suffix}`;
    n += 1;
    if (n > 50) break;
  }
  used.add(candidate);
  return candidate;
}

function localScheme(doc, raw, seen = new Set(), depth = 0) {
  if (depth > 8) return null;
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
  if (typeof raw.$ref !== "string") return raw;
  if (!raw.$ref.startsWith("#/")) return null;
  if (seen.has(raw.$ref)) return null;
  seen.add(raw.$ref);
  const parts = raw.$ref.slice(2).split("/").map((part) => part.replaceAll("~1", "/").replaceAll("~0", "~"));
  if (parts.length > 32) return null;
  let cursor = doc;
  for (const part of parts) {
    if (!cursor || typeof cursor !== "object" || !(part in cursor)) return null;
    cursor = cursor[part];
  }
  if (!cursor || typeof cursor !== "object" || Array.isArray(cursor) || cursor === raw) return null;
  return localScheme(doc, cursor, seen, depth + 1);
}

export function mergeOwnerHeaders(callerHeaders, ownerHeaders) {
  const caller = callerHeaders && typeof callerHeaders === "object" ? callerHeaders : {};
  const owner = ownerHeaders && typeof ownerHeaders === "object" ? ownerHeaders : {};
  const owned = new Set(Object.keys(owner).map((name) => String(name).toLowerCase()));
  const out = {};
  for (const name of Object.keys(caller)) {
    if (owned.has(String(name).toLowerCase())) continue;
    out[name] = caller[name];
  }
  const written = new Set();
  for (const name of Object.keys(owner)) {
    const lower = String(name).toLowerCase();
    if (written.has(lower)) {
      for (const existing of Object.keys(out)) {
        if (String(existing).toLowerCase() === lower) delete out[existing];
      }
    }
    written.add(lower);
    out[name] = owner[name];
  }
  return out;
}

function mapScheme(id, scheme, used) {
  const type = String(scheme.type || "").toLowerCase();
  if (type === "apikey") {
    const place = String(scheme.in || "").toLowerCase();
    const name = typeof scheme.name === "string" ? scheme.name.trim() : "";
    if (!name || name.length > 64 || /[\r\n\u0000]/.test(name)) return null;
    if (place === "header") {
      return { id, kind: "header", headerName: name, env: alloc(`UPSTREAM_HEADER_${token(name)}`, used) };
    }
    if (place === "query" && QUERY_NAME.test(name)) {
      return { id, kind: "query", queryName: name, env: alloc(`UPSTREAM_QUERY_${token(name)}`, used) };
    }
    return null;
  }
  if (type === "http") {
    const httpScheme = String(scheme.scheme || "").toLowerCase();
    if (httpScheme === "bearer") return { id, kind: "bearer", env: alloc("UPSTREAM_BEARER_TOKEN", used) };
    if (httpScheme === "basic") {
      return {
        id,
        kind: "basic",
        userEnv: alloc("UPSTREAM_BASIC_USER", used),
        passEnv: alloc("UPSTREAM_BASIC_PASS", used),
      };
    }
    return null;
  }
  if (type === "oauth2") return { id, kind: "bearer", env: alloc("UPSTREAM_OAUTH_TOKEN", used) };
  if (type === "openidconnect") return { id, kind: "bearer", env: alloc("UPSTREAM_OIDC_TOKEN", used) };
  return null;
}

export function buildAuthProxyPlan(doc) {
  const schemes = doc && doc.components && doc.components.securitySchemes;
  const injections = [];
  const used = new Set();
  if (schemes && typeof schemes === "object" && !Array.isArray(schemes)) {
    for (const id of Object.keys(schemes)) {
      const scheme = localScheme(doc, schemes[id]);
      if (!scheme) continue;
      const injection = mapScheme(id, scheme, used);
      if (injection) injections.push(injection);
    }
  }
  return { secretsInArtifact: false, injections };
}

function envNames(injection) {
  if (!injection) return [];
  if (injection.kind === "basic") return [injection.userEnv, injection.passEnv];
  return injection.env ? [injection.env] : [];
}

export function authForOperation(doc, operation, plan) {
  const security = Array.isArray(operation && operation.security)
    ? operation.security
    : Array.isArray(doc && doc.security)
      ? doc.security
      : [];
  const byId = new Map((plan?.injections || []).map((item) => [item.id, item]));
  const anyOf = [];
  let dropped = 0;
  for (const requirement of security) {
    if (!requirement || typeof requirement !== "object" || Array.isArray(requirement)) continue;
    const names = Object.keys(requirement);
    if (names.length === 0) {
      anyOf.push([]);
      continue;
    }
    const group = [];
    let ok = true;
    for (const name of names) {
      const injection = byId.get(name);
      if (!injection) {
        ok = false;
        break;
      }
      group.push(...envNames(injection));
    }
    if (ok) anyOf.push(group);
    else dropped += 1;
  }
  if (security.length > 0 && anyOf.length === 0 && dropped > 0) return { anyOf: [], unsupported: true };
  return { anyOf };
}

function readSecret(env, name) {
  if (!name || !ENV_NAME.test(name)) return "";
  const value = env ? env[name] : "";
  if (typeof value !== "string") return "";
  const text = value.trim();
  if (!text || text.length > 4000 || /[\r\n\u0000]/.test(text)) return "";
  return text;
}

function indexInjections(plan) {
  const byEnv = new Map();
  for (const item of plan?.injections || []) {
    for (const name of envNames(item)) byEnv.set(name, item);
  }
  return byEnv;
}

function materialize(group, byEnv, env) {
  const headers = {};
  const query = [];
  const values = [];
  const basics = new Set();
  for (const name of group) {
    const item = byEnv.get(name);
    if (!item || basics.has(item.id)) continue;
    if (item.kind === "header") {
      const value = readSecret(env, item.env);
      if (!value) return null;
      headers[item.headerName] = value;
      values.push(value);
    } else if (item.kind === "query") {
      const value = readSecret(env, item.env);
      if (!value) return null;
      query.push({ name: item.queryName, value });
      values.push(value);
      const encoded = encodeURIComponent(value);
      if (encoded !== value) values.push(encoded);
    } else if (item.kind === "bearer") {
      const value = readSecret(env, item.env);
      if (!value) return null;
      headers.authorization = `Bearer ${value}`;
      values.push(value);
    } else if (item.kind === "basic") {
      basics.add(item.id);
      const user = readSecret(env, item.userEnv);
      const pass = readSecret(env, item.passEnv);
      if (!user || !pass) return null;
      const token = utf8Base64(`${user}:${pass}`);
      headers.authorization = `Basic ${token}`;
      values.push(user, pass, token);
    }
  }
  return { ok: true, headers, query, values };
}

export function applyOwnerAuth(plan, auth, env) {
  const requirement = auth && typeof auth === "object" ? auth : { anyOf: [] };
  if (requirement.unsupported === true) {
    return {
      ok: false,
      message: "Upstream auth scheme is not supported for server-side proxying.",
      headers: {},
      query: [],
      values: [],
    };
  }
  const groups = Array.isArray(requirement.anyOf) ? requirement.anyOf : [];
  if (groups.length === 0) return { ok: true, headers: {}, query: [], values: [] };
  const source = env || {};
  const byEnv = indexInjections(plan);
  for (const group of groups) {
    const ready = group.every((name) => readSecret(source, name));
    if (!ready) continue;
    const applied = materialize(group, byEnv, source);
    if (applied) return applied;
  }
  const missing = (groups[0] || []).find((name) => !readSecret(source, name)) || "UPSTREAM_API_KEY";
  return {
    ok: false,
    message: `Upstream secret env var ${missing} is not configured.`,
    headers: {},
    query: [],
    values: [],
  };
}

export function redactSecrets(text, secrets) {
  let out = String(text ?? "");
  const list = [...new Set((Array.isArray(secrets) ? secrets : []).filter((item) => typeof item === "string" && item.length > 0))];
  list.sort((a, b) => b.length - a.length);
  for (const secret of list) {
    if (out.includes(secret)) out = out.split(secret).join("[redacted]");
  }
  return out;
}

export function planEnvNames(plan) {
  const names = [];
  for (const item of plan?.injections || []) {
    for (const name of envNames(item)) {
      if (!names.includes(name)) names.push(name);
    }
  }
  return names;
}
