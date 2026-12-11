import assert from "node:assert/strict";
import test from "node:test";
import { classifyIp, classifyUrl, parseIpv4 } from "../src/ssrf.mjs";

function blocked(url, reason) {
  const kind = classifyUrl(url, { allowHttp: true });
  assert.equal(kind.blocked, true, `${url} -> ${kind.reason}`);
  assert.equal(kind.allowCall, false, url);
  if (reason) assert.equal(kind.reason, reason, url);
}

function allowed(url) {
  const kind = classifyUrl(url);
  assert.equal(kind.blocked, false, `${url} -> ${kind.reason}`);
  assert.equal(kind.allowCall, true, url);
}

test("ipv4 parser covers octal, hex, decimal, and short forms", () => {
  assert.equal(parseIpv4("127.0.0.1"), 0x7f000001);
  assert.equal(parseIpv4("0177.0.0.1"), 0x7f000001);
  assert.equal(parseIpv4("0x7f.0.0.1"), 0x7f000001);
  assert.equal(parseIpv4("2130706433"), 0x7f000001);
  assert.equal(parseIpv4("127.1"), 0x7f000001);
  assert.equal(parseIpv4("127.0.1"), 0x7f000001);
  assert.equal(parseIpv4("08.8.8.8"), 0x08080808);
  assert.equal(parseIpv4("198.18.0.1"), 0xc6120001);
  assert.equal(parseIpv4("198.17.255.255"), 0xc611ffff);
  assert.equal(parseIpv4("198.20.0.1"), 0xc6140001);
  assert.equal(parseIpv4("999.1.1.1"), null);
});

test("benchmark range and its neighbors", () => {
  assert.equal(classifyIp("198.18.0.0").reason, "benchmark-range");
  assert.equal(classifyIp("198.18.0.1").reason, "benchmark-range");
  assert.equal(classifyIp("198.19.255.255").reason, "benchmark-range");
  assert.equal(classifyIp("198.17.255.255").special, false);
  assert.equal(classifyIp("198.20.0.1").special, false);
});

test("special ipv4 is refused", () => {
  const cases = [
    ["https://0.0.0.0/", "this-network"],
    ["https://10.1.2.3/", "private"],
    ["https://172.16.0.1/", "private"],
    ["https://172.31.255.255/", "private"],
    ["https://192.168.1.1/", "private"],
    ["https://100.64.0.1/", "cgnat"],
    ["https://100.127.255.255/", "cgnat"],
    ["https://127.0.0.1/", "loopback"],
    ["https://127.0.0.2/", "loopback"],
    ["http://127.1/", "loopback"],
    ["http://2130706433/", "loopback"],
    ["http://0177.0.0.1/", "loopback"],
    ["http://0x7f000001/", "loopback"],
    ["https://169.254.169.254/", "link-local"],
    ["https://192.0.0.8/", "ietf-protocol"],
    ["https://192.0.2.1/", "documentation"],
    ["https://198.51.100.10/", "documentation"],
    ["https://203.0.113.5/", "documentation"],
    ["https://198.18.0.1/", "benchmark-range"],
    ["https://198.19.255.255/", "benchmark-range"],
    ["https://224.0.0.1/", "multicast"],
    ["https://240.0.0.1/", "reserved"],
    ["https://255.255.255.255/", "reserved"],
  ];
  for (const [url, reason] of cases) blocked(url, reason);
});

test("public ipv4 and public names are callable over https", () => {
  for (const url of [
    "https://8.8.8.8/",
    "https://1.1.1.1/",
    "https://11.0.0.1/",
    "https://172.15.255.255/",
    "https://172.32.0.1/",
    "https://100.63.255.255/",
    "https://100.128.0.1/",
    "https://192.0.1.1/",
    "https://192.167.1.1/",
    "https://198.17.255.255/",
    "https://198.20.0.1/",
    "https://198.51.101.1/",
    "https://203.0.114.1/",
    "https://example.com/mcp",
    "https://api.your-crm.example.com/v1",
  ]) allowed(url);
});

test("special ipv6 and embeddings are refused", () => {
  const cases = [
    ["https://[::]/", "unspecified"],
    ["https://[::1]/", "loopback"],
    ["https://[2001::1]/", "teredo"],
    ["https://[2001:db8::1]/", "documentation"],
    ["https://[100::1]/", "discard"],
    ["https://[ff02::1]/", "multicast"],
    ["https://[fe80::1]/", "link-local"],
    ["https://[fec0::1]/", "site-local"],
    ["https://[fc00::1]/", "ula"],
    ["https://[fd12:3456::1]/", "ula"],
    ["https://[2001:10::1]/", "orchid"],
    ["https://[2001:20::1]/", "orchid"],
    ["https://[2001:2::1]/", "benchmark-range"],
    ["https://[3ffe::1]/", "6bone"],
    ["https://[::ffff:127.0.0.1]/", "loopback"],
    ["https://[::ffff:8.8.8.8]/", "ipv4-mapped"],
    ["https://[::ffff:198.18.0.1]/", "benchmark-range"],
    ["https://[::8.8.8.8]/", "ipv4-compatible"],
    ["https://[::7f00:1]/", "loopback"],
    ["https://[::ffff:0:8.8.8.8]/", "ipv4-translated"],
    ["https://[::ffff:0:198.18.0.1]/", "benchmark-range"],
    ["https://[64:ff9b::127.0.0.1]/", "loopback"],
    ["https://[64:ff9b::192.168.1.1]/", "private"],
    ["https://[64:ff9b::c612:1]/", "benchmark-range"],
    ["https://[64:ff9b:1::8.8.8.8]/", "nat64-prefix"],
    ["https://[2002:808:808::]/", "6to4"],
    ["https://[2002:c612:1::]/", "benchmark-range"],
    ["https://[2002:7f00:1::]/", "loopback"],
    ["https://[2001:4860:4860::5efe:8.8.8.8]/", "isatap"],
    ["https://[2001:4860:4860:0:200:5efe:c0a8:101]/", "private"],
    ["https://[2001:4860::5efe:c612:1]/", "benchmark-range"],
  ];
  for (const [url, reason] of cases) blocked(url, reason);
  assert.equal(cases.length, 31);
});

test("public nat64 and global ipv6 are callable, and 6to4 is not", () => {
  allowed("https://[64:ff9b::8.8.8.8]/");
  allowed("https://[2001:4860:4860::8888]/");
  blocked("https://[2002:808:808::]/", "6to4");
  assert.equal(classifyIp("2001:4860::").special, false);
});

test("names, schemes, and credentials are refused", () => {
  blocked("https://localhost/mcp", "localhost");
  blocked("https://localhost:8080/", "localhost");
  blocked("https://foo.localhost/", "localhost");
  blocked("https://localhost.localdomain/", "localhost");
  blocked("https://app.local/", "localhost");
  blocked("https://db.internal/", "localhost");
  blocked("https://hidden.onion/", "localhost");
  blocked("https://127.0.0.1.nip.io/", "localhost");
  blocked("https://8.8.8.8.sslip.io/", "localhost");
  blocked("https://app.localtest.me/", "localhost");
  blocked("https://app.ngrok.io/", "tunnel");
  blocked("https://app.ngrok.app/", "tunnel");
  blocked("https://app.ngrok-free.app/api", "tunnel");
  blocked("https://app.trycloudflare.com/", "tunnel");
  blocked("https://app.loca.lt/", "tunnel");
  blocked("http://user:secret@example.com/", "userinfo");
  blocked("https://example.com/?token=abc", "credential-query");
  blocked("file:///etc/passwd", "scheme");
  blocked("https://not a host/", "invalid-url");
  blocked("/relative", "invalid-url");
  const clear = classifyUrl("http://example.com/mcp");
  assert.equal(clear.blocked, false);
  assert.equal(clear.allowCall, false);
  assert.equal(clear.reason, "cleartext");
});
