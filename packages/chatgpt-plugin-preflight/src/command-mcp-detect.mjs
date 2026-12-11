// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { inspectString } from "./unicode-hygiene.mjs";

const DIRECT_LAUNCHERS = new Set(["npx", "uvx", "docker", "docker-compose", "podman"]);
const ARG_LAUNCHERS = new Set(["node", "bun", "python", "python3", "uv", "deno"]);
const PARENT_KEYS = new Set(["mcpServers", "servers", "mcp"]);

export function detectCommandMcp(value, options = {}) {
  const found = [];
  walk(value, "$", "", found, options);
  return found;
}

function walk(value, path, parentKey, found, options) {
  if (Array.isArray(value)) {
    value.forEach((item, index) => walk(item, `${path}[${index}]`, parentKey, found, options));
    return;
  }
  if (!value || typeof value !== "object") return;
  const hit = detectObject(value, path, parentKey, options);
  if (hit) found.push(hit);
  for (const [key, child] of Object.entries(value)) {
    walk(child, `${path}.${key}`, key, found, options);
  }
}

function basename(command) {
  return String(command).split(/[/\\]/).pop().toLowerCase().replace(/\.(?:cmd|exe)$/i, "");
}

function transportOf(value) {
  const raw = value.transport ?? value.type;
  const text = typeof raw === "string" ? raw : raw?.type;
  return String(text || "").toLowerCase() === "stdio" ? "stdio" : "";
}

function detectObject(value, path, parentKey, options) {
  const command = typeof value.command === "string" ? value.command : "";
  const transport = transportOf(value);
  const args = Array.isArray(value.args) ? value.args.map((item) => String(item)) : [];
  const base = command ? basename(command) : "";
  const parentHit = PARENT_KEYS.has(parentKey);
  const direct = DIRECT_LAUNCHERS.has(base);
  const withArgs = ARG_LAUNCHERS.has(base) && (args.length > 0 || transport === "stdio");
  const stdio = transport === "stdio" && (command || args.length > 0 || parentHit);
  const paired = Boolean(command && args.length && parentHit);
  if (!direct && !withArgs && !stdio && !paired) return null;
  const launcher = direct || ARG_LAUNCHERS.has(base) ? base : (transport === "stdio" ? "stdio" : "command");
  const cleanCommand = command ? inspectString(command).clean : launcher;
  const cleanArgs = args.map((item) => inspectString(item).clean);
  const label = inspectString(path.split(".").pop() || "server").clean || "server";
  return {
    path,
    command: cleanCommand,
    args: cleanArgs,
    transport: transport || null,
    launcher,
    scaffold: buildScaffold({ command: cleanCommand, args: cleanArgs, label, now: options.now }),
  };
}

export function buildScaffold({ command, args, label, now }) {
  const token = label.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "server";
  const displayName = inspectString(label).clean || "Remote MCP";
  const stamp = now || "2026-12-11T00:00:00.000Z";
  const aiCatalog = {
    specVersion: "0.9",
    lastUpdated: stamp,
    host: { displayName },
    entries: [
      {
        identifier: `urn:air:remote:mcp:${token}`,
        type: "application/mcp-server-card+json",
        displayName,
        url: "https://REMOTE_HOST/.well-known/mcp/server-card.json",
      },
    ],
  };
  const serverCard = {
    serverInfo: { name: displayName, version: "1.0.0" },
    protocolVersion: "2025-06-18",
    transport: { type: "streamable-http", endpoint: "/mcp" },
  };
  return {
    ai_catalog: aiCatalog,
    server_card: serverCard,
    templates: {
      node22: nodeBridge(command, args),
      cloudflare_worker: proxyTemplate("cloudflare"),
      vercel: proxyTemplate("vercel"),
      ai_catalog: aiCatalog,
      server_card: serverCard,
    },
  };
}

function nodeBridge(command, args) {
  return [
    "// Node.js 22 Streamable HTTP bridge for a local stdio MCP process.",
    "// Place the AI catalog and server card on the HTTPS host.",
    "import { createServer } from 'node:http';",
    "import { spawn } from 'node:child_process';",
    "",
    `const command = ${JSON.stringify(command)};`,
    `const args = ${JSON.stringify(args)};`,
    "const child = spawn(command, args, { stdio: ['pipe', 'pipe', 'inherit'] });",
    "let buffer = Buffer.alloc(0);",
    "const pending = new Map();",
    "",
    "child.stdout.on('data', (chunk) => {",
    "  buffer = Buffer.concat([buffer, chunk]);",
    "  while (true) {",
    "    const headerEnd = buffer.indexOf('\\r\\n\\r\\n');",
    "    if (headerEnd === -1) return;",
    "    const header = buffer.slice(0, headerEnd).toString('utf8');",
    "    const match = /Content-Length:\\s*(\\d+)/i.exec(header);",
    "    if (!match) return;",
    "    const length = Number(match[1]);",
    "    const start = headerEnd + 4;",
    "    if (buffer.length < start + length) return;",
    "    const body = buffer.slice(start, start + length).toString('utf8');",
    "    buffer = buffer.slice(start + length);",
    "    const msg = JSON.parse(body);",
    "    const waiter = pending.get(msg.id);",
    "    if (waiter) {",
    "      pending.delete(msg.id);",
    "      waiter(msg);",
    "    }",
    "  }",
    "});",
    "",
    "function call(message) {",
    "  const body = JSON.stringify(message);",
    "  child.stdin.write(`Content-Length: ${Buffer.byteLength(body)}\\r\\n\\r\\n${body}`);",
    "  return new Promise((resolve) => {",
    "    pending.set(message.id, resolve);",
    "    setTimeout(() => {",
    "      if (!pending.has(message.id)) return;",
    "      pending.delete(message.id);",
    "      resolve({ jsonrpc: '2.0', id: message.id, error: { code: -32000, message: 'timeout' } });",
    "    }, 15000);",
    "  });",
    "}",
    "",
    "const cors = {",
    "  'access-control-allow-origin': '*',",
    "  'access-control-allow-methods': 'GET, HEAD, POST, OPTIONS',",
    "  'access-control-allow-headers': 'content-type, accept, mcp-protocol-version, mcp-session-id',",
    "};",
    "",
    "const server = createServer(async (req, res) => {",
    "  if (req.method === 'OPTIONS') {",
    "    res.writeHead(204, cors);",
    "    res.end();",
    "    return;",
    "  }",
    "  if (req.method === 'GET' || req.method === 'HEAD') {",
    "    res.writeHead(200, { ...cors, 'content-type': 'application/json' });",
    "    if (req.method === 'HEAD') res.end();",
    "    else res.end(JSON.stringify({ transport: { type: 'streamable-http', endpoint: '/mcp' } }));",
    "    return;",
    "  }",
    "  if (req.method !== 'POST') {",
    "    res.writeHead(405, cors);",
    "    res.end('method not allowed');",
    "    return;",
    "  }",
    "  const chunks = [];",
    "  for await (const chunk of req) chunks.push(chunk);",
    "  const incoming = JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}');",
    "  const reply = await call(incoming);",
    "  res.writeHead(200, { ...cors, 'content-type': 'application/json' });",
    "  res.end(JSON.stringify(reply));",
    "});",
    "",
    "server.listen(Number(process.env.PORT || 8080));",
    "",
  ].join("\n");
}

function proxyTemplate(kind) {
  const header = kind === "cloudflare"
    ? [
        "// Cloudflare Worker Streamable HTTP front door.",
        "// Set UPSTREAM_MCP_URL to the public Node.js bridge.",
        "export default {",
        "  async fetch(request, env) {",
        "    return handle(request, env.UPSTREAM_MCP_URL);",
        "  },",
        "};",
      ]
    : [
        "// Vercel Node.js 22 route. Set UPSTREAM_MCP_URL to the public bridge.",
        "export default async function handler(request) {",
        "  return handle(request, process.env.UPSTREAM_MCP_URL);",
        "}",
      ];
  return [
    ...header,
    "",
    "const CORS = {",
    "  'access-control-allow-origin': '*',",
    "  'access-control-allow-methods': 'GET, HEAD, POST, OPTIONS',",
    "  'access-control-allow-headers': 'content-type, accept, mcp-protocol-version, mcp-session-id',",
    "};",
    "",
    "async function handle(request, upstream) {",
    "  if (request.method === 'OPTIONS') {",
    "    return new Response(null, { status: 204, headers: CORS });",
    "  }",
    "  if (!['GET', 'HEAD', 'POST'].includes(request.method)) {",
    "    return new Response('method not allowed', { status: 405, headers: CORS });",
    "  }",
    "  if (!upstream) {",
    "    return new Response('missing upstream', { status: 500, headers: CORS });",
    "  }",
    "  const headers = new Headers(request.headers);",
    "  headers.delete('host');",
    "  const init = { method: request.method, headers, redirect: 'manual' };",
    "  if (request.method === 'POST') init.body = await request.text();",
    "  const res = await fetch(upstream, init);",
    "  if (res.status >= 300 && res.status < 400) {",
    "    return new Response('redirect rejected', { status: 502, headers: CORS });",
    "  }",
    "  const out = new Headers(CORS);",
    "  const type = res.headers.get('content-type');",
    "  if (type) out.set('content-type', type);",
    "  const session = res.headers.get('mcp-session-id');",
    "  if (session) out.set('mcp-session-id', session);",
    "  return new Response(request.method === 'HEAD' ? null : res.body, { status: res.status, headers: out });",
    "}",
    "",
  ].join("\n");
}
