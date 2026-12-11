import assert from "node:assert/strict";
import { createServer } from "node:http";
import test from "node:test";
import { keccak256 } from "../src/keccak256.mjs";
import { SsrfError, assessAddress, assertPublicUrl } from "../src/ssrf.mjs";
import { validateWire } from "../src/validate.mjs";

const BLOCKED = [
  ["0.0.0.0", "unspecified"],
  ["10.1.2.3", "private"],
  ["100.64.0.1", "cgnat"],
  ["127.0.0.1", "loopback"],
  ["169.254.169.254", "link_local"],
  ["172.16.0.1", "private"],
  ["192.168.1.20", "private"],
  ["198.18.0.1", "benchmark"],
  ["224.0.0.1", "multicast"],
  ["255.255.255.255", "reserved"],
  ["::1", "loopback"],
  ["fc00::1", "ula"],
  ["fe80::1", "link_local"],
  ["2001:0:4136:e378:8000:63bf:3fff:fdd2", "teredo"],
  ["2002:808:808::", "six_to_four"],
  ["::ffff:127.0.0.1", "ipv4_mapped"],
  ["64:ff9b::7f00:1", "nat64"],
  ["64:ff9b:1::808:808", "nat64_local"],
];

function listen(server) {
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve(server.address().port));
  });
}

function close(server) {
  return new Promise((resolve) => server.close(() => resolve()));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

function send(res, status, body, headers = {}) {
  const payload = body == null ? "" : typeof body === "string" ? body : JSON.stringify(body);
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "content-length": Buffer.byteLength(payload),
    ...headers,
  });
  res.end(payload);
}

function origin(port) {
  return `http://127.0.0.1:${port}`;
}

function passRegistration(port) {
  const base = origin(port);
  return {
    type: "https://eips.ethereum.org/EIPS/eip-8004#registration-v1",
    name: "Pass Wire",
    description: "Local wire conformance agent",
    image: "",
    services: [
      { name: "MCP", endpoint: `${base}/mcp` },
      { name: "x402", endpoint: `${base}/pay` },
      { name: "MPP", endpoint: `${base}/mpp` },
      { name: "A2A", endpoint: `${base}/.well-known/agent-card.json` },
    ],
    registrations: [],
    active: true,
    x402Support: true,
  };
}

function passCatalog(port) {
  return {
    specVersion: "0.9",
    host: { displayName: "Pass Wire" },
    entries: [{
      identifier: "urn:pass:mcp",
      type: "application/mcp-server-card+json",
      url: `${origin(port)}/mcp/server-card`,
    }],
  };
}

function passCard(port) {
  return {
    name: "Pass Wire",
    version: "1.0.0",
    description: "Local MCP card",
    remotes: [{ type: "streamable-http", url: `${origin(port)}/mcp` }],
  };
}

function passAgentCard(port) {
  return {
    name: "Pass Wire",
    description: "Local agent card",
    url: `${origin(port)}/a2a`,
    version: "0.3.0",
    protocolVersion: "0.3.0",
    capabilities: {},
    defaultInputModes: ["text/plain"],
    defaultOutputModes: ["text/plain"],
    skills: [{ id: "ping", name: "Ping", description: "Ping" }],
  };
}

const PAYMENT = JSON.stringify({
  x402Version: 2,
  accepts: [{ scheme: "exact", network: "eip155:8453" }],
  extensions: { bazaar: { info: { method: "GET" }, schema: { type: "object" } } },
});

function startPass() {
  const seen = { head: 0, options: 0, calls: 0 };
  const server = createServer(async (req, res) => {
    const port = server.address().port;
    const url = new URL(req.url, origin(port));
    if (req.method === "HEAD" && url.pathname === "/.well-known/agent-registration.json") {
      seen.head += 1;
      res.writeHead(200, { "content-type": "application/json; charset=utf-8" });
      res.end();
      return;
    }
    if (req.method === "OPTIONS" && url.pathname === "/pay") {
      seen.options += 1;
      res.writeHead(204, {
        allow: "GET, HEAD, OPTIONS",
        "access-control-allow-origin": "*",
        "access-control-allow-methods": "GET, HEAD, OPTIONS",
        "access-control-expose-headers": "payment-required",
      });
      res.end();
      return;
    }
    if (req.method === "POST" && url.pathname === "/mcp") {
      const message = JSON.parse(await readBody(req));
      if (message.method === "tools/call") seen.calls += 1;
      if (message.method === "initialize") {
        send(res, 200, {
          jsonrpc: "2.0",
          id: 1,
          result: {
            protocolVersion: "2025-06-18",
            capabilities: { tools: {} },
            serverInfo: { name: "pass", version: "0.1.0" },
          },
        });
        return;
      }
      if (message.method === "tools/list") {
        send(res, 200, {
          jsonrpc: "2.0",
          id: 2,
          result: {
            tools: [{
              name: "ping",
              description: "Ping",
              inputSchema: { type: "object" },
              annotations: { readOnlyHint: true, destructiveHint: false },
            }],
          },
        });
        return;
      }
      send(res, 200, { jsonrpc: "2.0", id: message.id, error: { code: -32601, message: "method" } });
      return;
    }
    if (req.method !== "GET") {
      send(res, 405, { error: "method" });
      return;
    }
    if (url.pathname === "/.well-known/agent-registration.json") {
      send(res, 200, passRegistration(port));
      return;
    }
    if (url.pathname === "/.well-known/ai-catalog.json") {
      send(res, 200, passCatalog(port));
      return;
    }
    if (url.pathname === "/mcp/server-card" || url.pathname === "/.well-known/mcp/server-card.json") {
      send(res, 200, passCard(port));
      return;
    }
    if (url.pathname === "/.well-known/agent-card.json") {
      send(res, 200, passAgentCard(port));
      return;
    }
    if (url.pathname === "/pay") {
      send(res, 402, {}, {
        "payment-required": PAYMENT,
        "access-control-allow-origin": "*",
        "access-control-expose-headers": "payment-required",
      });
      return;
    }
    if (url.pathname === "/mpp") {
      send(res, 402, {}, {
        "www-authenticate": "Payment realm=\"wire\", intent=\"charge\", method=\"tempo\", amount=\"1\", currency=\"USD\"",
        "access-control-allow-origin": "*",
        "access-control-expose-headers": "www-authenticate",
      });
      return;
    }
    send(res, 404, { error: "missing" });
  });
  return { server, seen };
}

test("blocks private, loopback, 6to4, Teredo, ULA, and NAT64 embeds", async () => {
  for (const [ip, reason] of BLOCKED) {
    const verdict = assessAddress(ip);
    assert.equal(verdict.blocked, true, ip);
    assert.equal(verdict.reason, reason, ip);
  }
  assert.equal(assessAddress("1.1.1.1").blocked, false);
  assert.equal(assessAddress("64:ff9b::808:808").blocked, false);
  assert.equal(assessAddress("2606:4700:4700::1111").blocked, false);
  await assert.rejects(() => assertPublicUrl("https://[2002:0808:0808::]/agent"), (error) => (
    error instanceof SsrfError && error.code === "six_to_four"
  ));
  await assert.rejects(() => validateWire("https://[2002:0808:0808::]/agent"), (error) => (
    error instanceof SsrfError && error.code === "six_to_four"
  ));
  await assert.rejects(() => assertPublicUrl("https://user:pass@1.1.1.1/"), SsrfError);
  await assert.rejects(() => assertPublicUrl("http://127.0.0.1/mcp"), SsrfError);
  const loopback = await assertPublicUrl("http://127.0.0.1/mcp", { allowLoopbackForTests: true });
  assert.equal(loopback.addresses[0].address, "127.0.0.1");
  await assert.rejects(() => assertPublicUrl("https://example.com/agent", {
    lookup: async () => [{ address: "10.1.2.3", family: 4 }],
  }), (error) => error instanceof SsrfError && error.code === "private");
});

test("passing local agent scores 100 and keeps responseHash outside the body", async () => {
  const { server, seen } = startPass();
  const port = await listen(server);
  try {
    const result = await validateWire(`${origin(port)}/.well-known/agent-registration.json`, {
      allowLoopbackForTests: true,
      responseUri: "https://example.com/wire-validation/pass",
    });
    assert.equal(result.receiptJson.score, 100);
    assert.deepEqual(result.receiptJson.failure_codes, []);
    assert.equal(result.receiptBytes.includes("responseHash"), false);
    assert.equal(Object.hasOwn(result.receiptJson, "responseHash"), false);
    assert.equal(result.responseHash, keccak256(result.receiptBytes));
    assert.equal(result.calldata.broadcast, false);
    assert.equal(result.calldata.unsigned, true);
    assert.equal(result.calldata.to, null);
    assert.equal(result.calldata.selector, "0x3d659a96");
    assert.equal(seen.calls, 0);
    assert.equal(seen.head, 1);
    assert.equal(seen.options, 1);
  } finally {
    await close(server);
  }
});

test("partial catalog scores the registration and the valid catalog checks only", async () => {
  const server = createServer((req, res) => {
    const port = server.address().port;
    const url = new URL(req.url, origin(port));
    if (url.pathname === "/.well-known/agent-registration.json") {
      send(res, 200, {
        type: "https://eips.ethereum.org/EIPS/eip-8004#registration-v1",
        name: "Partial Wire",
        description: "Partial",
        image: "",
        services: [{ name: "web", endpoint: `${origin(port)}/missing` }],
        registrations: [],
      });
      return;
    }
    if (url.pathname === "/.well-known/ai-catalog.json") {
      send(res, 200, {
        specVersion: "1.0",
        host: { displayName: "Partial Wire" },
        entries: [{
          identifier: "urn:partial:web",
          type: "application/mcp-server-card+json",
          url: `${origin(port)}/missing`,
        }],
      });
      return;
    }
    send(res, 404, { error: "missing" });
  });
  const port = await listen(server);
  try {
    const result = await validateWire(`${origin(port)}/.well-known/agent-registration.json`, {
      allowLoopbackForTests: true,
    });
    assert.equal(result.receiptJson.score, 34);
    assert.equal(result.receiptJson.failure_codes.includes("sep2127_spec_version"), true);
    assert.equal(result.receiptJson.failure_codes.includes("sep2127_missing_ai_catalog"), false);
    assert.equal(result.responseHash, keccak256(result.receiptBytes));
  } finally {
    await close(server);
  }
});

test("failing agent scores 0", async () => {
  const server = createServer((req, res) => {
    if (req.url === "/agent") send(res, 200, { ok: true });
    else send(res, 404, { error: "missing" });
  });
  const port = await listen(server);
  try {
    const result = await validateWire(`${origin(port)}/agent`, { allowLoopbackForTests: true });
    assert.equal(result.receiptJson.score, 0);
    assert.equal(result.receiptJson.failure_codes.includes("registration_type"), true);
    assert.equal(result.receiptJson.failure_codes.includes("sep2127_missing_ai_catalog"), true);
    assert.equal(result.receiptJson.failure_codes.includes("a2a_invalid_or_missing_card"), true);
    assert.equal(result.responseHash, keccak256(result.receiptBytes));
  } finally {
    await close(server);
  }
});

test("redirects are not followed", async () => {
  const seen = { secret: 0 };
  const server = createServer((req, res) => {
    if (req.url === "/secret") {
      seen.secret += 1;
      send(res, 200, { secret: true });
      return;
    }
    if (req.url === "/bounce") {
      res.writeHead(302, { location: "/secret" });
      res.end();
      return;
    }
    if (req.url === "/away") {
      res.writeHead(302, { location: "https://[2002:0808:0808::]/secret" });
      res.end();
      return;
    }
    send(res, 404, { error: "missing" });
  });
  const port = await listen(server);
  try {
    const local = await validateWire(`${origin(port)}/bounce`, { allowLoopbackForTests: true });
    const remote = await validateWire(`${origin(port)}/away`, { allowLoopbackForTests: true });
    assert.equal(seen.secret, 0);
    assert.equal(local.receiptJson.failure_codes.includes("redirect_rejected"), true);
    assert.equal(remote.receiptJson.failure_codes.includes("redirect_rejected"), true);
    assert.equal(local.receiptBytes.includes("responseHash"), false);
    assert.equal(local.responseHash, keccak256(local.receiptBytes));
  } finally {
    await close(server);
  }
});
