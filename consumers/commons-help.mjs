#!/usr/bin/env node
import { parseArgs } from "node:util";
import { pathToFileURL } from "node:url";
import { observeCallerError } from "./caller-errors/caller-error-producer.mjs";

const index = "https://neomorphic.io/commons/skill.md";
const record = id => `https://neomorphic.io/commons/k/${id}/`;
const guides = new Map([
  ["header_overflow", {
    messageTemplate: "read_payment_headers",
    fix: "Read the header budget guide and try the unpaid offer with a client that accepts the header size.",
    url: record("ku_9bbb376b6e50f81960441e04b9d6b3c2"),
  }],
  ["payment_amount_mismatch", {
    messageTemplate: "check_agreed_terms",
    fix: "Match the exact agreed amount, asset, network and recipient before signing.",
    url: record("ku_94f5e98de68edde17111941e72721e1c"),
  }],
  ["duplicate_settlement", {
    messageTemplate: "reconcile_payment_receipt",
    fix: "Read the original payment receipt and reuse the purchase key before starting a replacement.",
    url: record("ku_e0cebd2f71bb4790e2303e5a7eac1f6d"),
  }],
]);
const upstream = new Map([
  ["UND_ERR_HEADERS_OVERFLOW", "header_overflow"],
  ["HPE_HEADER_OVERFLOW", "header_overflow"],
]);

function canonicalCode(code) {
  return upstream.get(code) ?? code;
}

export function matchCommonsHelp({ status, code } = {}) {
  const { fix, url } = guides.get(canonicalCode(code)) ?? {
    fix: status === 402
      ? "Confirm the amount, network, asset and recipient in the payment offer before signing."
      : "Check the operation and its input in the Commons quickstart.",
    url: index,
  };
  return { fix, url };
}

export function buildProblemHelpBody(failure = {}) {
  const status = Number.isInteger(failure.status) && failure.status >= 400 && failure.status < 600 ? failure.status : 400;
  const help = matchCommonsHelp(failure);
  return {
    type: "about:blank", title: status === 402 ? "Payment Required" : "Request failed", status,
    detail: `${help.fix} ${help.url}`, help,
  };
}

export function formatMcpErrorResult(failure = {}) {
  const { detail, help } = buildProblemHelpBody(failure);
  return { isError: true, content: [{ type: "text", text: detail }], structuredContent: { help } };
}

export function formatCliStderrHelp(failure = {}) {
  return buildProblemHelpBody(failure).detail;
}

export async function runCommonsHelp(argv, { stderr = process.stderr, recordCallerError, operatorQa = false } = {}) {
  let failure;
  try {
    const { values } = parseArgs({
      args: argv, options: { code: { type: "string" }, status: { type: "string" } },
    });
    failure = { code: canonicalCode(values.code), status: Number(values.status) };
  } catch {
    stderr.write("Supply a caller error with --code or an HTTP status with --status.\n");
    return 2;
  }
  if (!failure.code && !Number.isInteger(failure.status)) {
    stderr.write("Supply a caller error with --code or an HTTP status with --status.\n");
    return 2;
  }
  stderr.write(`${formatCliStderrHelp(failure)}\n`);
  if (failure.status !== 402 || failure.code) {
    await observeCallerError(recordCallerError, "cli", failure.code, guides.get(failure.code)?.messageTemplate, { qa: operatorQa });
  }
  return 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = await runCommonsHelp(process.argv.slice(2));
}
