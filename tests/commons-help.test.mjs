import assert from "node:assert/strict";
import test from "node:test";
import { buildProblemHelpBody, formatMcpErrorResult, runCommonsHelp } from "../consumers/commons-help.mjs";

test("qualified code selects the same published record in problem, MCP and CLI output", async () => {
  const input = { status: 402, code: "HPE_HEADER_OVERFLOW", detail: "fixture private input" };
  const result = buildProblemHelpBody(input);
  assert.equal(result.status, 402);
  assert.equal(result.help.url, "https://neomorphic.io/commons/k/ku_9bbb376b6e50f81960441e04b9d6b3c2/");
  assert.ok(result.detail.includes(result.help.url));
  assert.equal(result.detail.includes(input.detail), false);
  assert.equal(formatMcpErrorResult(input).content[0].text, result.detail);
  assert.equal(formatMcpErrorResult(input).isError, true);
  const events = [];
  let stderr = "";
  const io = { stderr: { write: text => { stderr += text; } }, recordCallerError: event => events.push(event) };
  assert.equal(await runCommonsHelp(["--code", input.code, "--status", "402"], io), 0);
  assert.equal(stderr, result.detail + "\n");
  assert.deepEqual(events, [{ version: 1, surface: "cli", code: "header_overflow", messageTemplate: "read_payment_headers" }]);
  await runCommonsHelp(["--status", "402"], io);
  await runCommonsHelp(["--code", "payment_amount_mismatch"], { ...io, operatorQa: true });
  assert.equal(events.length, 1);
});

test("unknown input selects the quickstart, and the counter records only uncatalogued", async () => {
  const privateCode = "https://example.invalid/?email=fixture%40example.invalid";
  const events = [];
  let stderr = "";
  const io = { stderr: { write: text => { stderr += text; } }, recordCallerError: event => events.push(event) };
  assert.equal(await runCommonsHelp(["--code", privateCode], io), 0);
  assert.equal(stderr.includes(privateCode), false);
  assert.deepEqual(events, [{ version: 1, surface: "cli", code: "uncatalogued", messageTemplate: "uncatalogued" }]);
  assert.equal(await runCommonsHelp(["--detail", privateCode], io), 2);
  assert.equal(events.length, 1);
});
