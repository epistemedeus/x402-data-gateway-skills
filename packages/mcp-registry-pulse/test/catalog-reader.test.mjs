import assert from "node:assert/strict";
import test from "node:test";
import { readCatalog, readServerCard } from "../src/catalog-reader.mjs";
import { collectMcpRemotes, mergeHosts } from "../src/registry-walk.mjs";

function entry(extra = {}) {
  return { identifier: "urn:demo:one", type: "http", url: "https://example.test/mcp", ...extra };
}

test("accepts catalog spec versions 0.9 and 1.0 with optional entry display names", () => {
  const plain = readCatalog({
    specVersion: "0.9",
    entries: [entry()],
  });
  assert.equal(plain.ok, true);
  assert.equal(plain.acceptedVersion, "0.9");

  const named = readCatalog({
    specVersion: "1.0",
    host: { displayName: "Demo" },
    entries: [entry({ displayName: "Demo entry" })],
  });
  assert.equal(named.ok, true);
  assert.equal(named.acceptedVersion, "1.0");

  const unnamed = readCatalog({
    specVersion: "1.0",
    entries: [entry()],
  });
  assert.equal(unnamed.ok, true);

  const namedOld = readCatalog({
    specVersion: "0.9",
    host: { displayName: "Demo" },
    entries: [entry({ displayName: "Demo entry" })],
  });
  assert.equal(namedOld.ok, true);
});

test("requires host.displayName only when host is present", () => {
  const missing = readCatalog({
    specVersion: "0.9",
    host: {},
    entries: [entry()],
  });
  assert.equal(missing.ok, false);
  assert.ok(missing.errors.includes("host_display_name"));

  const blank = readCatalog({
    specVersion: "0.9",
    host: { displayName: "  " },
    entries: [entry()],
  });
  assert.equal(blank.ok, false);
});

test("accepts exactly one of url or data on each entry", () => {
  const dataOnly = readCatalog({
    specVersion: "0.9",
    entries: [{ identifier: "urn:demo:data", type: "inline", data: { hello: "world" } }],
  });
  assert.equal(dataOnly.ok, true);

  const both = readCatalog({
    specVersion: "0.9",
    entries: [entry({ data: { hello: "world" } })],
  });
  assert.equal(both.ok, false);
  assert.ok(both.errors.some((item) => item.startsWith("entry_locator")));

  const neither = readCatalog({
    specVersion: "0.9",
    entries: [{ identifier: "urn:demo:none", type: "http" }],
  });
  assert.equal(neither.ok, false);

  const badName = readCatalog({
    specVersion: "0.9",
    entries: [entry({ displayName: 12 })],
  });
  assert.equal(badName.ok, false);
  assert.ok(badName.errors.some((item) => item.startsWith("entry_display_name")));
});

test("rejects an unrecognized spec version and a non-string display name", () => {
  const other = readCatalog({ specVersion: "2.0", entries: [entry()] });
  assert.equal(other.ok, false);
  assert.equal(other.acceptedVersion, null);
  assert.ok(other.errors.includes("spec_version"));
});

test("rejects specVersion on MCP server cards and accepts cards that omit it", () => {
  const broken = readServerCard({
    name: "demo",
    version: "1.0.0",
    specVersion: "0.9",
    remotes: [{ type: "streamable-http", url: "https://example.test/mcp" }],
  });
  assert.equal(broken.ok, false);
  assert.equal(broken.hasSpecVersion, true);
  assert.ok(broken.errors.includes("spec_version"));

  const card = readServerCard({
    name: "demo",
    version: "1.0.0",
    remotes: [{ type: "streamable-http", url: "https://example.test/mcp" }],
  });
  assert.equal(card.ok, true);
  assert.equal(card.hasSpecVersion, false);
});

test("dedupes multi-tenant origins and skips placeholder hosts", () => {
  const collected = collectMcpRemotes([
    {
      server: {
        remotes: [
          { type: "streamable-http", url: "https://tenant.example/a" },
          { type: "streamable-http", url: "https://tenant.example/b?token=1" },
          { type: "streamable-http", url: "https://tenant.example/c" },
          { type: "streamable-http", url: "https://other.example/mcp" },
          { type: "streamable-http", url: "https://{host}/mcp" },
          { type: "sse", url: "https://tenant.example/sse" },
          { type: "streamable-http", url: "http://tenant.example/plain" },
        ],
      },
    },
  ]);
  assert.equal(collected.templatePlaceholderSkipped, 1);
  assert.equal(collected.queryStringsDropped, 1);
  assert.equal(collected.httpsRemotes, 4);
  assert.equal(collected.hosts.length, 2);
  const tenant = collected.hosts.find((host) => host.origin === "https://tenant.example");
  assert.equal(tenant.collapsed, 2);
  assert.equal(tenant.remote, "https://tenant.example/a");
  const collapsed = collected.hosts.reduce((sum, host) => sum + host.collapsed, 0);
  assert.equal(collected.httpsRemotes, collected.hosts.length + collapsed);

  const merged = mergeHosts(new Map(), collected.hosts);
  mergeHosts(merged, [{ origin: "https://tenant.example", remote: "https://tenant.example/d", collapsed: 3 }]);
  assert.equal(merged.get("https://tenant.example").collapsed, 6);
});
