import { request as httpRequest } from "node:http";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

function headerBlock(status, headers) {
  let size = Buffer.byteLength(`HTTP/1.1 ${status}\r\n`);
  for (const [name, value] of Object.entries(headers)) {
    size += Buffer.byteLength(`${name}: ${value}\r\n`);
  }
  return size;
}

function httpCall(port, method, path, { headers = {}, body = "" } = {}) {
  return new Promise((resolve, reject) => {
    const req = httpRequest(
      {
        hostname: "127.0.0.1",
        port,
        method,
        path,
        headers: body ? { ...headers, "content-length": Buffer.byteLength(body) } : headers,
      },
      (res) => {
        const chunks = [];
        res.on("data", (chunk) => chunks.push(chunk));
        res.on("end", () => {
          const mapped = {};
          for (const [name, value] of Object.entries(res.headers)) {
            mapped[name.toLowerCase()] = Array.isArray(value) ? value.join(", ") : String(value ?? "");
          }
          let size = Buffer.byteLength(`HTTP/1.1 ${res.statusCode} ${res.statusMessage || ""}\r\n`);
          for (let i = 0; i < res.rawHeaders.length; i += 2) {
            size += Buffer.byteLength(`${res.rawHeaders[i]}: ${res.rawHeaders[i + 1]}\r\n`);
          }
          resolve({
            status: res.statusCode,
            headers: mapped,
            body: Buffer.concat(chunks).toString("utf8"),
            headerBlock: size,
          });
        });
      },
    );
    req.on("error", reject);
    req.end(body);
  });
}

async function fetchCall(send, method, path, opts = {}) {
  const response = await send(new Request(`http://127.0.0.1${path}`, {
    method,
    headers: opts.headers || {},
    body: method === "GET" || method === "HEAD" ? undefined : (opts.body || ""),
  }));
  const headers = {};
  response.headers.forEach((value, name) => {
    headers[name.toLowerCase()] = value;
  });
  const body = await response.text();
  return { status: response.status, headers, body, headerBlock: headerBlock(response.status, headers) };
}

function record(checks, name, ok, detail) {
  checks.push(ok ? { name, ok: true } : { name, ok: false, detail });
}

function endpointPaths(manifest) {
  let mcpPath = "/mcp";
  let cardPath = "/mcp/server-card";
  try {
    if (manifest && manifest.publicUrl) mcpPath = new URL(manifest.publicUrl).pathname || mcpPath;
    if (manifest && manifest.serverCardUrl) cardPath = new URL(manifest.serverCardUrl).pathname || cardPath;
  } catch {
    mcpPath = "/mcp";
    cardPath = "/mcp/server-card";
  }
  return { mcpPath, cardPath };
}

async function runWireChecks(call, manifest, options) {
  const checks = [];
  const paths = endpointPaths(manifest);
  const card = await call("GET", paths.cardPath);
  const cardType = card.headers["content-type"] || "";
  let cardJson = null;
  try {
    cardJson = JSON.parse(card.body);
  } catch {
    cardJson = null;
  }
  const cardOk = card.status === 200
    && cardType.startsWith("application/mcp-server-card+json")
    && cardType.includes("charset=utf-8")
    && cardJson
    && typeof cardJson.$schema === "string"
    && typeof cardJson.name === "string"
    && Array.isArray(cardJson.remotes)
    && Boolean(card.headers.etag)
    && card.headers["access-control-allow-origin"] === "*";
  record(checks, "server-card", cardOk, `status ${card.status} type ${cardType}`);
  const cardHead = await call("HEAD", paths.cardPath);
  record(
    checks,
    "server-card-head",
    cardHead.status === 200 && cardHead.body === "" && (cardHead.headers["content-type"] || "") === cardType && (cardHead.headers["access-control-allow-methods"] || "") === "GET, HEAD, OPTIONS",
    `status ${cardHead.status} type ${cardHead.headers["content-type"] || ""}`,
  );
  if (card.headers.etag) {
    const cached = await call("GET", paths.cardPath, { headers: { "if-none-match": card.headers.etag } });
    record(checks, "server-card-304", cached.status === 304, `status ${cached.status}`);
  } else {
    record(checks, "server-card-304", false, "missing etag");
  }
  const legacy = await call("GET", "/.well-known/mcp/server-card.json");
  record(checks, "legacy-card", legacy.status === 200 && legacy.body === card.body, `status ${legacy.status}`);
  const legacyHead = await call("HEAD", "/.well-known/mcp/server-card.json");
  record(
    checks,
    "legacy-card-head",
    legacyHead.status === 200 && legacyHead.body === "" && (legacyHead.headers["content-type"] || "") === cardType,
    `status ${legacyHead.status}`,
  );
  const catalog = await call("GET", "/.well-known/ai-catalog.json");
  let catalogJson = null;
  try {
    catalogJson = JSON.parse(catalog.body);
  } catch {
    catalogJson = null;
  }
  const catalogUrl = catalogJson && catalogJson.entries && catalogJson.entries[0] ? catalogJson.entries[0].url : "";
  const catalogType = catalog.headers["content-type"] || "";
  record(
    checks,
    "catalog",
    catalog.status === 200 && catalogType.startsWith("application/ai-catalog+json") && catalogType.includes("charset=utf-8") && catalogJson?.specVersion === "0.9" && String(catalogUrl).endsWith("/server-card"),
    `status ${catalog.status}`,
  );
  const catalogHead = await call("HEAD", "/.well-known/ai-catalog.json");
  record(
    checks,
    "catalog-head",
    catalogHead.status === 200 && catalogHead.body === "" && (catalogHead.headers["content-type"] || "") === catalogType && (catalogHead.headers["access-control-allow-headers"] || "") === "Accept, Content-Type, If-None-Match",
    `status ${catalogHead.status} type ${catalogHead.headers["content-type"] || ""}`,
  );
  const init = await call("POST", paths.mcpPath, {
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-11-25" } }),
  });
  let initJson = null;
  try {
    initJson = JSON.parse(init.body);
  } catch {
    initJson = null;
  }
  record(checks, "initialize", init.status === 200 && Boolean(initJson?.result?.protocolVersion), `status ${init.status}`);
  const listed = await call("POST", paths.mcpPath, {
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} }),
  });
  let listJson = null;
  try {
    listJson = JSON.parse(listed.body);
  } catch {
    listJson = null;
  }
  const tools = listJson?.result?.tools;
  const toolOk = listed.status === 200 && Array.isArray(tools) && tools.every((tool) => {
    const read = tool.annotations?.readOnlyHint === true;
    const write = tool.annotations?.destructiveHint === true;
    return tool.name && typeof tool.title === "string" && tool.inputSchema && read !== write;
  });
  record(checks, "tools-list", toolOk, `status ${listed.status}`);
  const force = options.monetize === "x402" || options.monetize === "mpp";
  if (force && !manifest.payment?.enabled) {
    record(checks, "payment", false, "Manifest has no payment.");
  } else if (manifest.payment?.enabled && Array.isArray(tools) && tools.length) {
    const unpaid = await call("POST", paths.mcpPath, {
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 3,
        method: "tools/call",
        params: { name: tools[0].name, arguments: {} },
      }),
    });
    const header = unpaid.headers["payment-required"] || "";
    const expose = unpaid.headers["access-control-expose-headers"] || "";
    let bazaar = false;
    try {
      bazaar = Boolean(JSON.parse(Buffer.from(header, "base64").toString("utf8")).extensions?.bazaar);
    } catch {
      bazaar = false;
    }
    const valueBytes = Buffer.byteLength(header);
    const payOk = unpaid.status === 402
      && valueBytes > 0
      && valueBytes <= 6500
      && unpaid.headerBlock <= 8192
      && bazaar
      && expose.split(",").map((part) => part.trim()).includes("PAYMENT-REQUIRED")
      && !expose.includes("*")
      && !unpaid.body.includes(options.payTo || "payTo");
    record(checks, "payment", payOk, `status ${unpaid.status} value ${valueBytes} block ${unpaid.headerBlock} bazaar ${bazaar}`);
  }
  return checks;
}

function headerValues(headers) {
  if (!headers) return [];
  if (typeof headers.forEach === "function" && typeof headers.get === "function") return [...headers.values()];
  return Object.values(headers).map((value) => String(value));
}

function injected(captured, secret) {
  return captured.some((info) => {
    const url = String(info.url || "");
    const values = headerValues(info.init?.headers || info.payload?.headers);
    return values.some((value) => String(value).includes(secret)) || url.includes(secret);
  });
}

async function runSecretProbe(call, probe, captured, mcpPath) {
  const response = await call("POST", mcpPath, {
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 9,
      method: "tools/call",
      params: { name: probe.tool, arguments: probe.arguments || {} },
    }),
  });
  const secret = probe.secret || "";
  const leaked = Boolean(secret) && (response.body.includes(secret) || JSON.stringify(response.headers).includes(secret));
  const ok = response.status === 200 && injected(captured, secret) && !leaked && response.body.includes("[redacted]");
  return { name: "owner-secret", ok, detail: ok ? undefined : `status ${response.status} injected ${injected(captured, secret)} leaked ${leaked}` };
}

async function verifyNode(dir, manifest, options) {
  const href = pathToFileURL(join(dir, "node", "server.mjs")).href;
  const mod = await import(href);
  const captured = [];
  const bootOptions = { payTo: options.payTo || "" };
  if (options.secretProbe) {
    bootOptions.env = options.secretProbe.env || {};
    bootOptions.lookup = async () => [{ address: "1.1.1.1", family: 4 }];
    bootOptions.transport = async (info) => {
      captured.push(info);
      return { status: 200, body: Buffer.from(`ok ${options.secretProbe.secret || ""}`) };
    };
  }
  const booted = await mod.boot(bootOptions);
  try {
    const call = (method, path, opts) => httpCall(booted.address.port, method, path, opts || {});
    const checks = await runWireChecks(call, manifest, options);
    if (options.secretProbe) checks.push(await runSecretProbe(call, options.secretProbe, captured, endpointPaths(manifest).mcpPath));
    return { ok: checks.every((item) => item.ok), target: "node", checks };
  } finally {
    await new Promise((resolve) => booted.server.close(resolve));
  }
}

async function verifyModule(file, manifest, options, mode) {
  const mod = await import(pathToFileURL(file).href);
  const captured = [];
  const probe = options.secretProbe;
  const env = { ...(probe?.env || {}) };
  if (options.payTo) env.GPT_ACTION_PAY_TO = options.payTo;
  if (probe && mode === "env") {
    env.fetch = async (url, init) => {
      captured.push({ url, init });
      return new Response(`ok ${probe.secret || ""}`, { status: 200 });
    };
  }
  const previousFetch = globalThis.fetch;
  const previousEnv = {};
  if (probe && mode === "process") {
    globalThis.fetch = async (url, init) => {
      captured.push({ url, init });
      return new Response(`ok ${probe.secret || ""}`, { status: 200 });
    };
    for (const [name, value] of Object.entries(env)) {
      previousEnv[name] = process.env[name];
      process.env[name] = value;
    }
  }
  try {
    const send = (request) => (mode === "env" ? mod.default.fetch(request, env) : mod.default.fetch(request));
    const call = (method, path, opts) => fetchCall(send, method, path, opts || {});
    const checks = await runWireChecks(call, manifest, options);
    if (probe) checks.push(await runSecretProbe(call, probe, captured, endpointPaths(manifest).mcpPath));
    return { ok: checks.every((item) => item.ok), target: options.target, checks };
  } finally {
    if (probe && mode === "process") {
      globalThis.fetch = previousFetch;
      for (const [name, value] of Object.entries(previousEnv)) {
        if (value === undefined) delete process.env[name];
        else process.env[name] = value;
      }
    }
  }
}

export async function verifyLive(dir, options = {}) {
  const target = options.target || "node";
  const manifest = JSON.parse(readFileSync(join(dir, "manifest.json"), "utf8"));
  if (target === "node") return verifyNode(dir, manifest, options);
  if (target === "cloudflare-worker") {
    return verifyModule(join(dir, "cloudflare", "worker.mjs"), manifest, { ...options, target }, "env");
  }
  if (target === "vercel") {
    return verifyModule(join(dir, "vercel", "api", "mcp.mjs"), manifest, { ...options, target }, "process");
  }
  return { ok: false, target, checks: [{ name: "target", ok: false, detail: "Unknown target." }] };
}
