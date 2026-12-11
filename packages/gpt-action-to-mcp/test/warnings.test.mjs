import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import test from "node:test";
import { convertOpenApi } from "../src/convert.mjs";

const SECRET = "super-secret-value";

const DOC = {
  openapi: "3.1.0",
  info: { title: "Warn", version: "1.0.0" },
  components: {
    securitySchemes: {
      HeaderKey: { type: "apiKey", in: "header", name: "X-Api-Key", example: SECRET },
      QueryKey: { type: "apiKey", in: "query", name: "api_key" },
      CookieKey: { type: "apiKey", in: "cookie", name: "sid" },
    },
    schemas: {
      Unused: { oneOf: [{ type: "string" }] },
    },
  },
  paths: {
    "/x": {
      post2: {
        requestBody: {
          content: {
            "application/json": {
              schema: { allOf: [{ type: "object" }] },
            },
          },
        },
        responses: { 200: { description: "ok" } },
      },
    },
  },
};

test("manifest warnings cover auth, composition, and an empty tool list", () => {
  const bundle = convertOpenApi(JSON.stringify(DOC));
  const codes = bundle.manifest.warnings.map((item) => item.code);
  assert.deepEqual(codes, [
    "custom-header-auth",
    "query-api-key-auth",
    "schema-composition",
    "zero-tools-skills-only-risk",
  ]);
  assert.equal(bundle.manifestJson.includes(SECRET), false);
  assert.equal(bundle.manifest.tools.length, 0);
  const plain = convertOpenApi(JSON.stringify({
    openapi: "3.1.0",
    info: { title: "Plain", version: "1.0.0" },
    servers: [{ url: "https://example.com" }],
    paths: {
      "/ping": {
        get: { operationId: "ping", responses: { 200: { description: "ok" } } },
      },
    },
  }));
  assert.deepEqual(plain.manifest.warnings, []);
});

test("check prints the warning codes", () => {
  const dir = mkdtempSync(join(tmpdir(), "gpt-action-"));
  const schema = join(dir, "action.json");
  writeFileSync(schema, JSON.stringify(DOC));
  const bin = fileURLToPath(new URL("../bin/gpt-action-to-mcp.mjs", import.meta.url));
  try {
    const result = spawnSync(process.execPath, [bin, "check", "--schema", schema], { encoding: "utf8" });
    assert.equal(result.status, 0, result.stderr);
    const body = JSON.parse(result.stdout);
    assert.deepEqual(body.warnings.map((item) => item.code), [
      "custom-header-auth",
      "query-api-key-auth",
      "schema-composition",
      "zero-tools-skills-only-risk",
    ]);
    assert.equal(result.stdout.includes(SECRET), false);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
