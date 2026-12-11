import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { convertOpenApi, writeBundle } from "../src/convert.mjs";
import { verifyLive } from "../src/verify-live.mjs";
import { sha256 } from "../src/text.mjs";

const REF = "origin/research/dec10-custom-gpt-openapi-corpus";
const PREFIX = "research/dec10-custom-gpt-openapi-corpus";

test("100 corpus schemas convert and boot on the wire", { timeout: 300000 }, async () => {
  const root = execFileSync("git", ["rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
  const cards = JSON.parse(execFileSync("git", ["show", `${REF}:${PREFIX}/cards.json`], {
    cwd: root,
    maxBuffer: 20_000_000,
  }).toString("utf8"));
  assert.equal(cards.schemas.length, 100);
  const failures = [];
  let converted = 0;
  let booted = 0;
  let workerOk = 0;
  let vercelOk = 0;
  let tools = 0;
  for (const schema of cards.schemas) {
    const bytes = execFileSync("git", ["show", `${REF}:${PREFIX}/${schema.file}`], {
      cwd: root,
      maxBuffer: 20_000_000,
    });
    if (sha256(bytes) !== schema.sha256) {
      failures.push(`${schema.id} sha256`);
      continue;
    }
    let bundle;
    try {
      bundle = convertOpenApi(bytes.toString("utf8"));
    } catch (error) {
      failures.push(`${schema.id} convert ${error.message}`);
      continue;
    }
    if (bundle.manifest.tools.length !== schema.operations) {
      failures.push(`${schema.id} tools ${bundle.manifest.tools.length} != ${schema.operations}`);
    }
    converted += 1;
    tools += bundle.manifest.tools.length;
    const dir = mkdtempSync(join(tmpdir(), "gpt-corpus-"));
    try {
      writeBundle(dir, bundle, { target: "all" });
      const node = await verifyLive(dir, { target: "node" });
      if (!node.ok) failures.push(`${schema.id} node ${node.checks.filter((item) => !item.ok).map((item) => item.name).join(",")}`);
      else booted += 1;
      const worker = await verifyLive(dir, { target: "cloudflare-worker" });
      if (!worker.ok) failures.push(`${schema.id} worker ${worker.checks.filter((item) => !item.ok).map((item) => item.name).join(",")}`);
      else workerOk += 1;
      const vercel = await verifyLive(dir, { target: "vercel" });
      if (!vercel.ok) failures.push(`${schema.id} vercel ${vercel.checks.filter((item) => !item.ok).map((item) => item.name).join(",")}`);
      else vercelOk += 1;
    } catch (error) {
      failures.push(`${schema.id} live ${error.message}`);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }
  assert.deepEqual(failures, []);
  assert.equal(converted, 100);
  assert.equal(booted, 100);
  assert.equal(workerOk, 100);
  assert.equal(vercelOk, 100);
  assert.equal(tools, 939);
});
