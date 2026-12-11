import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import test from "node:test";
import { pathToFileURL } from "node:url";
import { PATCH_CODES, PATCH_FRAMEWORKS, generatePatch } from "../src/patches/index.mjs";

async function load(source) {
  const dir = await mkdtemp(join(tmpdir(), "wire-patch-"));
  const file = join(dir, "patch.mjs");
  await writeFile(file, source);
  const checked = spawnSync(process.execPath, ["--check", file], { encoding: "utf8" });
  assert.equal(checked.status, 0, checked.stderr);
  const mod = await import(pathToFileURL(file).href);
  return { mod, cleanup: () => rm(dir, { recursive: true, force: true }) };
}

test("every framework emits a module for every failure code", async () => {
  assert.deepEqual(PATCH_FRAMEWORKS, ["cloudflare", "express", "fastify", "hono", "nextjs", "nginx", "vercel"]);
  for (const framework of PATCH_FRAMEWORKS) {
    for (const code of PATCH_CODES) {
      const patch = generatePatch({ framework, codes: [code] });
      assert.equal(patch.framework, framework);
      assert.deepEqual(patch.codes, [code]);
      assert.ok(patch.source.length > 80);
      assert.equal(patch.source.includes("\u2014") || patch.source.includes("\u2013"), false);
      if (framework === "nginx") continue;
      const loaded = await load(patch.source);
      try {
        if (framework === "express") assert.equal(typeof loaded.mod.handle, "function");
        if (framework === "vercel") assert.equal(typeof loaded.mod.default, "function");
        if (framework === "cloudflare") assert.equal(typeof loaded.mod.default.fetch, "function");
        if (framework === "nextjs") assert.equal(typeof loaded.mod.GET, "function");
        if (framework === "hono") assert.equal(typeof loaded.mod.apply, "function");
        if (framework === "fastify") assert.equal(typeof loaded.mod.routes, "function");
        if (patch.protocols.includes("mcp")) {
          assert.equal(loaded.mod.AI_CATALOG.specVersion, "0.9");
          assert.equal(Object.hasOwn(loaded.mod.SERVER_CARD, "specVersion"), false);
          assert.equal(loaded.mod.SERVER_CARD.name, "replace-me");
          const cardJson = JSON.stringify(loaded.mod.SERVER_CARD);
          const hex = createHash("sha256").update(cardJson).digest("hex");
          assert.equal(patch.source.includes(hex), true);
          assert.equal(patch.source.includes(`"${hex}"`) || patch.source.includes(`\\"${hex}\\"`), true);
        }
      } finally {
        await loaded.cleanup();
      }
    }
  }
});

test("nginx catalog quotes a SHA-256 ETag and the server card omits specVersion", () => {
  const patch = generatePatch({ framework: "nginx", codes: ["sep2127_missing_ai_catalog", "sep2127_missing_canonical_server_card"] });
  assert.match(patch.source, /specVersion\\?":"0\.9"/);
  assert.match(patch.source, /add_header ETag '"[0-9a-f]{64}"'/);
  const blocks = patch.source.split(/(?=location )/);
  const cards = blocks.filter((block) => /^location = \/(?:\.well-known\/mcp\/server-card\.json|mcp\/server-card)/.test(block));
  assert.ok(cards.length >= 2);
  for (const block of cards) assert.equal(block.includes("specVersion"), false);
  const catalog = blocks.find((block) => block.includes("ai-catalog.json"));
  assert.match(catalog, /charset=utf-8/);
  assert.match(catalog, /Access-Control-Allow-Origin/);
});

test("unknown framework and unknown code are rejected", () => {
  assert.throws(() => generatePatch({ framework: "django", codes: ["x402_not_402"] }), /unknown_framework/);
  assert.throws(() => generatePatch({ framework: "express", codes: ["ssrf_blocked"] }), /unknown_failure/);
});
