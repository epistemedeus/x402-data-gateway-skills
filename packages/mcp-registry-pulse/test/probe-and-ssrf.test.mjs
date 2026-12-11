import assert from "node:assert/strict";
import { createServer } from "node:http";
import test from "node:test";
import { probeHost, requestPublic } from "../src/host-probe.mjs";
import { LookupError, SsrfError, assertPublicUrl, assessAddress, nextUrl } from "../src/ssrf.mjs";

const BLOCKED = [
  ["0.0.0.0", "unspecified"],
  ["10.0.0.1", "private"],
  ["100.64.0.1", "cgnat"],
  ["127.0.0.1", "loopback"],
  ["169.254.169.254", "link_local"],
  ["172.16.0.1", "private"],
  ["192.0.0.8", "protocol"],
  ["192.0.2.1", "documentation"],
  ["192.168.1.20", "private"],
  ["198.18.0.1", "benchmark"],
  ["198.51.100.10", "documentation"],
  ["203.0.113.10", "documentation"],
  ["224.0.0.1", "multicast"],
  ["240.0.0.1", "reserved"],
  ["::", "unspecified"],
  ["::1", "loopback"],
  ["fc00::1", "ula"],
  ["fe80::1", "link_local"],
  ["ff02::1", "multicast"],
  ["2001:db8::1", "documentation"],
  ["2001:0:4136:e378:8000:63bf:3fff:fdd2", "teredo"],
  ["2002:808:808::", "six_to_four"],
  ["::ffff:127.0.0.1", "ipv4_mapped"],
  ["::a01:203", "ipv4_compatible"],
  ["64:ff9b::7f00:1", "nat64"],
  ["64:ff9b:1::808:808", "nat64_local"],
];

const PUBLIC = ["1.1.1.1", "8.8.8.8", "100.128.0.1", "172.32.0.1", "2606:4700:4700::1111", "64:ff9b::808:808"];

function listen(handler) {
  const server = createServer(handler);
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve(server));
  });
}

function close(server) {
  return new Promise((resolve) => server.close(resolve));
}

function send(res, status, body, headers = {}) {
  const payload = body == null ? "" : JSON.stringify(body);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": String(Buffer.byteLength(payload)),
    ...headers,
  });
  res.end(payload);
}

const card = {
  name: "demo",
  version: "0.1.0",
  remotes: [{ type: "streamable-http", url: "http://127.0.0.1/mcp" }],
};

const catalog09 = {
  specVersion: "0.9",
  host: { displayName: "Demo" },
  entries: [{ identifier: "urn:demo:one", type: "http", url: "http://127.0.0.1/mcp" }],
};

const catalog10 = {
  specVersion: "1.0",
  host: { displayName: "Demo" },
  entries: [{
    identifier: "urn:demo:one",
    type: "http",
    url: "http://127.0.0.1/mcp",
    displayName: "Demo entry",
  }],
};

test("blocks private, loopback, mapped, 6to4, Teredo, and NAT64 embeds", () => {
  for (const [ip, reason] of BLOCKED) {
    const verdict = assessAddress(ip);
    assert.equal(verdict.blocked, true, ip);
    assert.equal(verdict.reason, reason, ip);
  }
  for (const ip of PUBLIC) assert.equal(assessAddress(ip).blocked, false, ip);
});

test("URL parser normalization still blocks disguised loopback and 6to4", async () => {
  const lookup = async () => {
    throw new Error("lookup_should_not_run");
  };
  const disguised = [
    "https://0177.0.0.1/mcp",
    "https://127.1/mcp",
    "https://2130706433/mcp",
    "https://0x7f000001/mcp",
    "https://[::ffff:127.0.0.1]/mcp",
    "https://[2002:0808:0808::]/mcp",
    "https://[2001:0000:4136:e378:8000:63bf:3fff:fdd2]/mcp",
    "https://[64:ff9b::127.0.0.1]/mcp",
    "https://[64:ff9b:1::8.8.8.8]/mcp",
    "https://[fc00::1]/mcp",
    "https://[::10.1.2.3]/mcp",
  ];
  for (const url of disguised) {
    await assert.rejects(() => assertPublicUrl(url, { lookup }), SsrfError);
  }
  await assert.rejects(() => assertPublicUrl("https://printer.local/mcp", { lookup }), SsrfError);
  await assert.rejects(() => assertPublicUrl("https://user:pass@1.1.1.1/", { lookup }), SsrfError);
  await assert.rejects(
    () => assertPublicUrl("https://example.test/", {
      lookup: async () => [{ address: "1.1.1.1", family: 4 }, { address: "10.0.0.5", family: 4 }],
    }),
    SsrfError,
  );
  await assert.rejects(
    () => assertPublicUrl("https://example.test/", { lookup: async () => [] }),
    LookupError,
  );
  const allowed = await assertPublicUrl("https://[64:ff9b::8.8.8.8]/mcp");
  assert.equal(allowed.addresses[0].family, 6);
  assert.throws(() => nextUrl("https://example.test/a", "http://example.test/b"), (error) => error.code === "scheme_downgrade");
});

test("probes a compliant host, a 1.0 catalog, and a broken server card", async () => {
  const seen = [];
  const server = await listen((req, res) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      const body = Buffer.concat(chunks).toString("utf8");
      seen.push({ method: req.method, url: req.url, qa: req.headers["x-pilot-qa"], body, session: req.headers["mcp-session-id"] });
      if (req.method === "OPTIONS") {
        res.writeHead(204, { Allow: "GET, HEAD, OPTIONS, POST" });
        res.end();
        return;
      }
      if (req.method === "HEAD") {
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end();
        return;
      }
      if (req.method === "POST" && req.url === "/mcp") {
        const parsed = JSON.parse(body);
        if (parsed.method === "initialize") {
          send(res, 200, {
            jsonrpc: "2.0",
            id: parsed.id,
            result: { protocolVersion: "2025-06-18", capabilities: {}, serverInfo: { name: "demo", version: "0.1.0" } },
          }, { "mcp-session-id": "sess-demo" });
          return;
        }
        if (parsed.method === "tools/list") {
          send(res, 200, {
            jsonrpc: "2.0",
            id: parsed.id,
            result: { tools: [{ name: "read", annotations: { readOnlyHint: true } }] },
          });
          return;
        }
        send(res, 400, { error: "refused" });
        return;
      }
      if (req.url === "/mcp/server-card" || req.url === "/.well-known/mcp/server-card.json") {
        send(res, 200, card);
        return;
      }
      if (req.url === "/.well-known/ai-catalog.json") {
        send(res, 200, catalog09);
        return;
      }
      if (req.url === "/.well-known/agent-card.json") {
        send(res, 200, { name: "demo" });
        return;
      }
      if (req.url === "/.well-known/agent-registration.json") {
        send(res, 200, { type: "registration" });
        return;
      }
      send(res, 404, { missing: true });
    });
  });
  const versionServer = await listen((req, res) => {
    if (req.url === "/.well-known/ai-catalog.json") {
      send(res, 200, catalog10);
      return;
    }
    send(res, 404, { missing: true });
  });
  const brokenServer = await listen((req, res) => {
    if (req.url === "/mcp/server-card" || req.url === "/.well-known/mcp/server-card.json") {
      send(res, 200, { ...card, specVersion: "0.9" });
      return;
    }
    send(res, 404, { missing: true });
  });
  const opts = { allowLoopbackForTests: true, timeoutMs: 2000, dnsTimeoutMs: 500 };
  try {
    const { port } = server.address();
    const compliant = await probeHost(`http://127.0.0.1:${port}/mcp`, opts);
    assert.equal(compliant.outcome, "checked");
    assert.equal(compliant.catalog, "0_9");
    assert.equal(compliant.canonical_200, 1);
    assert.equal(compliant.legacy_200, 1);
    assert.equal(compliant.server_card_spec_version, 0);
    assert.equal(compliant.initialize_ok, 1);
    assert.equal(compliant.tools_list_ok, 1);
    assert.equal(compliant.all_readonly_hint, 1);
    assert.equal(compliant.agent_card_200, 1);
    assert.equal(compliant.registration_200, 1);
    assert.ok(seen.every((item) => item.qa === "1"));
    assert.ok(seen.every((item) => ["GET", "HEAD", "OPTIONS", "POST"].includes(item.method)));
    const posts = seen.filter((item) => item.method === "POST").map((item) => JSON.parse(item.body).method);
    assert.deepEqual(posts.sort(), ["initialize", "tools/list"]);
    const listed = seen.find((item) => item.method === "POST" && item.body.includes("tools/list"));
    assert.equal(listed.session, "sess-demo");

    const { port: versionPort } = versionServer.address();
    const modern = await probeHost(`http://127.0.0.1:${versionPort}/mcp`, opts);
    assert.equal(modern.outcome, "checked");
    assert.equal(modern.catalog, "1_0");

    const { port: brokenPort } = brokenServer.address();
    const broken = await probeHost(`http://127.0.0.1:${brokenPort}/mcp`, opts);
    assert.equal(broken.outcome, "checked");
    assert.equal(broken.canonical_200, 1);
    assert.equal(broken.legacy_200, 1);
    assert.equal(broken.server_card_spec_version, 2);
  } finally {
    await Promise.all([close(server), close(versionServer), close(brokenServer)]);
  }
});

test("blocks redirects, private DNS answers, and 6to4 literals", async () => {
  const hits = [];
  const server = await listen((req, res) => {
    hits.push(`${req.method} ${req.url}`);
    if (req.url === "/six") {
      res.writeHead(302, { Location: "https://[2002:808:808::]/secret" });
      res.end();
      return;
    }
    if (req.url === "/private") {
      res.writeHead(302, { Location: "https://10.0.0.1/admin" });
      res.end();
      return;
    }
    res.writeHead(204);
    res.end();
  });
  const { port } = server.address();
  const base = `http://127.0.0.1:${port}`;
  const opts = { allowLoopbackForTests: true, timeoutMs: 1000 };
  try {
    await assert.rejects(() => requestPublic(`${base}/six`, { ...opts, method: "GET" }), (error) => error.code === "six_to_four");
    await assert.rejects(() => requestPublic(`${base}/private`, { ...opts, method: "GET" }), (error) => error.code === "private");
    assert.equal(hits.includes("GET /secret") || hits.includes("GET /admin"), false);
    const literal = await probeHost("https://[2002:808:808::]/mcp", opts);
    assert.equal(literal.outcome, "ssrf_blocked");
    const pinned = await probeHost("https://example.test/mcp", {
      ...opts,
      lookup: async () => [{ address: "2002:808:808::", family: 6 }],
    });
    assert.equal(pinned.outcome, "ssrf_blocked");
    assert.ok(pinned.failures.includes("ssrf_blocked"));
  } finally {
    await close(server);
  }
});
