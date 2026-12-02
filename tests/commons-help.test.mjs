import test from "node:test";
import assert from "node:assert/strict";
import {
  matchCommonsHelp,
  buildProblemHelpBody,
  formatMcpErrorResult,
  formatCliStderrHelp,
  buildHandoffDossier,
  MAX_HANDOFF_BYTES,
} from "../consumers/commons-help.mjs";

test("matchCommonsHelp detects x402 #3803 oversized PAYMENT-REQUIRED header", () => {
  const help = matchCommonsHelp({ status: 402, headerBytes: 9100 });
  assert.equal(help.signature, "x402/payment-required/header-size-budget");
  assert.equal(help.url, "https://neomorphic.io/commons/q/x402/payment-required/header-size-budget");
  assert.ok(help.fix.includes("8KB"));
});

test("matchCommonsHelp detects x402 #3866 overcharge and #4198/mppx #1365 duplicate settlement", () => {
  const overcharge = matchCommonsHelp({ status: 402, detail: "exact amount mismatch above spend cap" });
  assert.equal(overcharge.signature, "x402/client/unbounded-amount");

  const dup = matchCommonsHelp({ status: 403, detail: "spent credential replay rejected" });
  assert.equal(dup.signature, "x402/settlement/duplicate-or-replay");
  assert.ok(dup.fix.includes("Do not blind-retry"));
});

test("buildProblemHelpBody embeds fix and Commons URL inside RFC 9457 detail", () => {
  const problem = buildProblemHelpBody({ status: 402, detail: "Unpaid request." });
  assert.equal(problem.status, 402);
  assert.ok(problem.detail.includes("Fix:"));
  assert.ok(problem.detail.includes("https://neomorphic.io/commons/q/x402/http/402"));
  assert.equal(problem.help.url, "https://neomorphic.io/commons/q/x402/http/402");
  assert.ok(problem.help.escalate.operator.includes("contact@neomorphic.io"));
});

test("formatMcpErrorResult returns isError true with readable text content", () => {
  const res = formatMcpErrorResult({ status: 403, detail: "Forbidden" });
  assert.equal(res.isError, true);
  assert.equal(res.content[0].type, "text");
  assert.ok(res.content[0].text.includes("Commons record: https://neomorphic.io/commons/q/http/auth/403"));
});

test("formatCliStderrHelp includes --handoff hint by default", () => {
  const txt = formatCliStderrHelp({ status: 402 });
  assert.ok(txt.includes("[commons-help] Record:"));
  assert.ok(txt.includes("--handoff"));
});

test("buildHandoffDossier builds a compact secret-free dossier under 32KB", () => {
  const dossier = buildHandoffDossier({
    task: "Diagnose 402 timeout on Base mainnet",
    endpoint: "https://agents.samedaydesk.com/extract",
    status: 504,
    code: "timeout",
    detail: "read_deadline",
    attempted: ["Checked unpaid 402 challenge"],
  });
  assert.equal(dossier.schema, "neomorphic.commons.handoff.v1");
  assert.equal(dossier.ttlDays, 7);
  assert.equal(dossier.commonsHelp.signature, "transport/http/timeout-or-unreachable");
  assert.ok(Buffer.byteLength(JSON.stringify(dossier), "utf8") < MAX_HANDOFF_BYTES);

  assert.throws(() => buildHandoffDossier({ task: "" }), /handoff_task_required/);
});
