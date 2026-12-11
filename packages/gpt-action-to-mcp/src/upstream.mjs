import { request as httpRequest } from "node:http";
import { request as httpsRequest } from "node:https";
import { lookup } from "node:dns/promises";
import { mergeOwnerHeaders, redactSecrets } from "./auth-proxy.mjs";
import { classifyIp, classifyUrl } from "./ssrf.mjs";

const BODY_LIMIT = 64 * 1024;
const HARD_LIMIT = 1024 * 1024;

async function resolveAll(hostname, options) {
  if (options.lookup) return options.lookup(hostname);
  const records = await lookup(hostname, { all: true, verbatim: true });
  return records.map((record) => ({ address: record.address, family: record.family }));
}

function pinnedRequest(url, address, family, payload, headers) {
  return new Promise((resolve, reject) => {
    const transport = url.protocol === "https:" ? httpsRequest : httpRequest;
    const req = transport(
      {
        protocol: url.protocol,
        hostname: address,
        host: address,
        port: url.port || (url.protocol === "https:" ? 443 : 80),
        path: `${url.pathname}${url.search}`,
        method: payload.method,
        headers: { ...headers, host: url.host },
        servername: url.hostname,
        family,
        timeout: 10000,
      },
      (res) => {
        const chunks = [];
        let size = 0;
        res.on("data", (chunk) => {
          size += chunk.length;
          if (size > HARD_LIMIT) {
            req.destroy();
            reject(new Error("upstream-too-large"));
            return;
          }
          if (size <= BODY_LIMIT) chunks.push(chunk);
        });
        res.on("end", () => {
          resolve({
            status: res.statusCode || 0,
            body: Buffer.concat(chunks).subarray(0, BODY_LIMIT),
          });
        });
      },
    );
    req.on("timeout", () => {
      req.destroy();
      reject(new Error("upstream-timeout"));
    });
    req.on("error", () => reject(new Error("upstream-error")));
    if (payload.body) req.write(payload.body);
    req.end();
  });
}

export async function callUpstream(target, payload, options = {}) {
  const kind = classifyUrl(target, { allowHttp: options.allowHttp === true });
  if (kind.blocked || kind.allowCall !== true) {
    return { ok: false, reason: kind.reason || "blocked" };
  }
  const url = new URL(target);
  let address = null;
  let family = 4;
  const literal = classifyIp(url.hostname);
  if (literal.reason !== "invalid-ip") {
    if (literal.special) return { ok: false, reason: literal.reason };
    address = url.hostname.replace(/^\[|\]$/g, "");
    family = address.includes(":") ? 6 : 4;
  } else {
    let records;
    try {
      records = await resolveAll(url.hostname, options);
    } catch {
      return { ok: false, reason: "dns" };
    }
    if (!Array.isArray(records) || records.length === 0) return { ok: false, reason: "dns" };
    for (const record of records.slice(0, 8)) {
      const ip = classifyIp(record.address);
      if (ip.special) return { ok: false, reason: ip.reason };
    }
    address = records[0].address;
    family = records[0].family === 6 ? 6 : 4;
  }
  if (Array.isArray(options.secretQuery)) {
    for (const item of options.secretQuery) {
      if (!item || typeof item.name !== "string" || !item.name) continue;
      url.searchParams.append(item.name, String(item.value ?? ""));
    }
  }
  const headers = mergeOwnerHeaders(
    { accept: "application/json", ...(payload.headers || {}) },
    options.secretHeaders || {},
  );
  const outbound = { ...payload, headers };
  try {
    const result = options.transport
      ? await options.transport({ url: url.toString(), address, family, payload: outbound })
      : await pinnedRequest(url, address, family, outbound, headers);
    if (result.status >= 300 && result.status < 400) return { ok: false, reason: "redirect" };
    let body = result.body;
    if (body && options.redactValues?.length) {
      const text = Buffer.isBuffer(body) ? body.toString("utf8") : String(body);
      body = Buffer.from(redactSecrets(text, options.redactValues));
    }
    return { ok: true, status: result.status, body };
  } catch (error) {
    return { ok: false, reason: redactSecrets(error.message || "upstream-error", options.redactValues) };
  }
}

export function buildTarget(origin, path, parameters, args) {
  const url = new URL(origin);
  const rendered = path.replace(/\{([^}]+)\}/g, (_match, name) => {
    const param = parameters.find((item) => item.in === "path" && item.name === name);
    const value = args[param ? param.arg : name];
    if (value === undefined || value === null) throw new Error(`Missing path value ${name}`);
    return encodeURIComponent(String(value));
  });
  const extra = rendered.startsWith("/") ? rendered : `/${rendered}`;
  url.pathname = `${url.pathname.replace(/\/$/, "")}${extra}`;
  url.search = "";
  url.hash = "";
  const headers = {};
  for (const param of parameters) {
    const value = args[param.arg];
    if (value === undefined) continue;
    if (param.in === "query") url.searchParams.append(param.name, String(value));
    if (param.in === "header") {
      const text = String(value);
      if (/[\r\n\u0000]/.test(text) || text.length > 4000) throw new Error("Invalid header value");
      headers[param.name.toLowerCase()] = text;
    }
  }
  return { href: url.toString(), headers };
}
