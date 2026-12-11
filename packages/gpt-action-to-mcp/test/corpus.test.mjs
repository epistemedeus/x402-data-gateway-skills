import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import test from "node:test";
import { convertOpenApi } from "../src/convert.mjs";
import { sha256 } from "../src/text.mjs";

const REF = "origin/research/dec10-custom-gpt-openapi-corpus";
const PREFIX = "research/dec10-custom-gpt-openapi-corpus";
const CALLABLE = new Set(["https", "placeholder"]);
const UNRESOLVED_HTTPS = new Set(["s048", "s091"]);

test("100 corpus documents match expected tool, hint, and server behavior", { timeout: 180000 }, () => {
  const root = execFileSync("git", ["rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
  const cards = JSON.parse(execFileSync("git", ["show", `${REF}:${PREFIX}/cards.json`], {
    cwd: root,
    maxBuffer: 20_000_000,
  }).toString("utf8"));
  assert.equal(cards.schemas.length, 100);
  let tools = 0;
  let hinted = 0;
  const failures = [];
  for (const schema of cards.schemas) {
    const bytes = execFileSync("git", ["show", `${REF}:${PREFIX}/${schema.file}`], {
      cwd: root,
      maxBuffer: 20_000_000,
    });
    assert.equal(sha256(bytes), schema.sha256, schema.id);
    let bundle;
    try {
      bundle = convertOpenApi(bytes.toString("utf8"));
    } catch (error) {
      failures.push(`${schema.id} ${error.message}`);
      continue;
    }
    const manifest = bundle.manifest;
    if (manifest.tools.length !== schema.operations) {
      failures.push(`${schema.id} tools ${manifest.tools.length} != ${schema.operations}`);
    }
    tools += manifest.tools.length;
    const classes = schema.server_classes;
    const callable = classes.length > 0 && classes.every((name) => CALLABLE.has(name)) && !UNRESOLVED_HTTPS.has(schema.id);
    if (callable && !manifest.callServer) failures.push(`${schema.id} missing call server`);
    if (!callable && manifest.callServer) failures.push(`${schema.id} unexpected call server`);
    for (const server of manifest.declaredServers) {
      if (!callable && server.blocked !== true) failures.push(`${schema.id} server not blocked`);
    }
    for (const tool of manifest.tools) {
      const read = tool.annotations.readOnlyHint === true;
      const write = tool.annotations.destructiveHint === true;
      if (!tool.title || tool.annotations.title !== tool.title || read === write) {
        failures.push(`${schema.id} hint ${tool.name}`);
      } else hinted += 1;
      if (!/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(tool.name)) failures.push(`${schema.id} name ${tool.name}`);
    }
    if (schema.id === "s015" && manifest.parser !== "yaml") failures.push("s015 parser");
    if (schema.id === "s058" && manifest.parser !== "yaml-relaxed") failures.push(`s058 parser ${manifest.parser}`);
    if (schema.id === "s078" && !manifest.rejections.some((item) => item.method === "post2")) {
      failures.push("s078 post2");
    }
    if (schema.id === "s022" && manifest.declaredServers[0].reason !== "invalid-host") {
      failures.push(`s022 ${manifest.declaredServers[0].reason}`);
    }
    if (UNRESOLVED_HTTPS.has(schema.id) && manifest.declaredServers[0].reason !== "invalid-host") {
      failures.push(`${schema.id} ${manifest.declaredServers[0].reason}`);
    }
  }
  assert.deepEqual(failures, []);
  assert.equal(tools, 939);
  assert.equal(hinted, 939);
});
