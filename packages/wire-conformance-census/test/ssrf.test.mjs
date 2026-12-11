import assert from "node:assert/strict";
import { createServer } from "node:http";
import test from "node:test";
import { LookupError, SsrfError, assertPublicUrl, assessAddress, nextUrl } from "../src/ssrf.mjs";
import { probeTarget, requestPublic } from "../src/probe.mjs";

const BLOCKED = [
  ["0.0.0.0", "unspecified"],
  ["0.8.8.8", "unspecified"],
  ["10.0.0.1", "private"],
  ["10.255.255.255", "private"],
  ["100.64.0.1", "cgnat"],
  ["100.127.255.254", "cgnat"],
  ["127.0.0.1", "loopback"],
  ["127.0.0.2", "loopback"],
  ["169.254.169.254", "link_local"],
  ["172.16.0.1", "private"],
  ["172.31.255.255", "private"],
  ["192.0.0.8", "protocol"],
  ["192.0.2.1", "documentation"],
  ["192.168.1.20", "private"],
  ["198.18.0.1", "benchmark"],
  ["198.19.255.1", "benchmark"],
  ["198.51.100.10", "documentation"],
  ["203.0.113.10", "documentation"],
  ["224.0.0.1", "multicast"],
  ["239.255.255.255", "multicast"],
  ["240.0.0.1", "reserved"],
  ["255.255.255.255", "reserved"],
  ["::", "unspecified"],
  ["::1", "loopback"],
  ["fc00::1", "ula"],
  ["fd12:3456:789a::1", "ula"],
  ["fe80::1", "link_local"],
  ["ff02::1", "multicast"],
  ["2001:db8::1", "documentation"],
  ["2001:0:4136:e378:8000:63bf:3fff:fdd2", "teredo"],
  ["2002:808:808::", "six_to_four"],
  ["::ffff:127.0.0.1", "ipv4_mapped"],
  ["::ffff:10.0.0.1", "ipv4_mapped"],
  ["::ffff:7f00:1", "ipv4_mapped"],
  ["::ffff:169.254.169.254", "ipv4_mapped"],
  ["::a01:203", "ipv4_compatible"],
  ["::ffff:a9fe:a9fe", "ipv4_mapped"],
  ["64:ff9b::7f00:1", "nat64"],
  ["64:ff9b::a00:1", "nat64"],
  ["64:ff9b::c0a8:1", "nat64"],
  ["64:ff9b:1::808:808", "nat64_local"],
];

const PUBLIC = [
  "1.1.1.1",
  "8.8.8.8",
  "100.63.255.255",
  "100.128.0.1",
  "172.15.255.255",
  "172.32.0.1",
  "192.0.1.1",
  "198.17.255.255",
  "198.20.0.1",
  "11.0.0.1",
  "169.255.1.1",
  "2606:4700:4700::1111",
  "::ffff:808:808",
  "::808:808",
  "64:ff9b::808:808",
];

test("blocks private, loopback, mapped, 6to4, Teredo, and NAT64 embeds", () => {
  for (const [ip, reason] of BLOCKED) {
    const verdict = assessAddress(ip);
    assert.equal(verdict.blocked, true, ip);
    assert.equal(verdict.reason, reason, ip);
  }
  for (const ip of PUBLIC) {
    const verdict = assessAddress(ip);
    assert.equal(verdict.blocked, false, ip);
  }
});

test("URL parser normalization still blocks disguised loopback", async () => {
  const disguised = [
    "https://0177.0.0.1/mcp",
    "https://127.1/mcp",
    "https://2130706433/mcp",
    "https://0x7f000001/mcp",
    "https://[::ffff:127.0.0.1]/mcp",
    "https://[::ffff:7f00:1]/mcp",
    "https://[2002:0808:0808::]/mcp",
    "https://[2001:0000:4136:e378:8000:63bf:3fff:fdd2]/mcp",
    "https://[64:ff9b::127.0.0.1]/mcp",
    "https://[64:ff9b:1::8.8.8.8]/mcp",
    "https://[fc00::1]/mcp",
    "https://[::10.1.2.3]/mcp",
  ];
  for (const url of disguised) {
    await assert.rejects(() => assertPublicUrl(url), SsrfError);
  }
  const allowed = await assertPublicUrl("https://[64:ff9b::8.8.8.8]/mcp");
  assert.equal(allowed.addresses[0].family, 6);
  const mapped = await assertPublicUrl("https://[::ffff:8.8.8.8]/");
  assert.equal(mapped.addresses.length, 1);
  const compatible = await assertPublicUrl("https://[::8.8.8.8]/");
  assert.equal(compatible.url.protocol, "https:");
});

test("rejects names, credentials, downgrades, and mixed DNS answers", async () => {
  let called = false;
  const lookup = async () => {
    called = true;
    return [{ address: "1.1.1.1", family: 4 }];
  };
  await assert.rejects(() => assertPublicUrl("https://printer.local/mcp", { lookup }), SsrfError);
  await assert.rejects(() => assertPublicUrl("https://db.internal/mcp", { lookup }), SsrfError);
  await assert.rejects(() => assertPublicUrl("https://localhost./mcp", { lookup }), SsrfError);
  await assert.rejects(() => assertPublicUrl("https://user:pass@1.1.1.1/", { lookup }), SsrfError);
  await assert.rejects(() => assertPublicUrl("https://10.0.0.1/", { lookup }), SsrfError);
  assert.equal(called, false);
  await assert.rejects(
    () => assertPublicUrl("https://example.com/", {
      lookup: async () => [{ address: "1.1.1.1", family: 4 }, { address: "10.0.0.5", family: 4 }],
    }),
    SsrfError,
  );
  await assert.rejects(
    () => assertPublicUrl("https://example.com/", { lookup: async () => [] }),
    LookupError,
  );
  const ok = await assertPublicUrl("https://example.com/a", {
    lookup: async () => [{ address: "8.8.8.8", family: 4 }],
  });
  assert.equal(ok.addresses[0].address, "8.8.8.8");
  assert.throws(() => nextUrl("https://example.com/a", "http://example.com/b"), (error) => error.code === "scheme_downgrade");
  assert.equal(nextUrl("https://example.com/a/b", "/c").href, "https://example.com/c");
});

test("loopback flag allows only http://127.0.0.1", async () => {
  const ok = await assertPublicUrl("http://127.0.0.1:9/paid", { allowLoopbackForTests: true });
  assert.equal(ok.addresses[0].address, "127.0.0.1");
  await assert.rejects(() => assertPublicUrl("http://127.0.0.1:9/paid"), SsrfError);
  await assert.rejects(() => assertPublicUrl("https://127.0.0.1/paid", { allowLoopbackForTests: true }), SsrfError);
  await assert.rejects(() => assertPublicUrl("http://127.0.0.2/paid", { allowLoopbackForTests: true }), SsrfError);
  await assert.rejects(() => assertPublicUrl("http://localhost/paid", { allowLoopbackForTests: true }), SsrfError);
  const blocked = await probeTarget(
    { url: "https://10.1.2.3/paid", protocol: "x402" },
    { allowLoopbackForTests: true, timeoutMs: 500 },
  );
  assert.equal(blocked.outcome, "ssrf_blocked");
  assert.equal(blocked.verdict, "unreachable");
});

test("redirects are rechecked and stop after two hops", async () => {
  const hits = [];
  const server = createServer((req, res) => {
    hits.push(`${req.method} ${req.url}`);
    if (req.url === "/a") {
      res.writeHead(302, { Location: "/b" });
      res.end();
      return;
    }
    if (req.url === "/b") {
      res.writeHead(302, { Location: "/c" });
      res.end();
      return;
    }
    if (req.url === "/c") {
      res.writeHead(302, { Location: "/d" });
      res.end();
      return;
    }
    if (req.url === "/d") {
      res.writeHead(200, { "X-Hop": "d" });
      res.end("final");
      return;
    }
    if (req.url === "/private") {
      res.writeHead(302, { Location: "http://127.0.0.2/admin" });
      res.end();
      return;
    }
    if (req.url === "/mcp") {
      res.writeHead(302, { Location: "/stolen" });
      res.end("nope");
      return;
    }
    res.writeHead(204);
    res.end();
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  const base = `http://127.0.0.1:${port}`;
  const opts = { allowLoopbackForTests: true, timeoutMs: 2000 };
  try {
    const stopped = await requestPublic(`${base}/a`, { ...opts, method: "GET" });
    assert.equal(stopped.statusCode, 302);
    assert.equal(stopped.redirects, 2);
    assert.equal(hits.includes("GET /d"), false);
    const posted = await requestPublic(`${base}/mcp`, {
      ...opts,
      method: "POST",
      allowPost: true,
      body: "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{}}",
      headers: { "Content-Type": "application/json" },
    });
    assert.equal(posted.statusCode, 302);
    assert.equal(hits.includes("POST /stolen") || hits.includes("GET /stolen"), false);
    await assert.rejects(
      () => requestPublic(`${base}/private`, { ...opts, method: "GET" }),
      SsrfError,
    );
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});
