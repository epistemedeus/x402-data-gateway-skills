#!/usr/bin/env node
// Plan 33 K2: Neomorphic Commons in-path help and --handoff successor dossier builder
// for x402-data-gateway-skills CLIs, MCP tools, and HTTP 402/4xx error handlers.
// Zero third-party dependencies. Never reads wallets, env secrets, or pays.

import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const COMMONS_BASE_URL = "https://neomorphic.io/commons";
export const MAX_HANDOFF_BYTES = 32 * 1024;
export const MAX_402_HEADER_BYTES = 8192;

const RULES = [
  {
    match: ({ code, detail, headerBytes }) =>
      (typeof headerBytes === "number" && headerBytes > MAX_402_HEADER_BYTES) ||
      /header.*(too large|exceed|8\s?kb|16\s?kb)|hpe_header_overflow/i.test(`${code} ${detail}`),
    signature: "x402/payment-required/header-size-budget",
    summary: "PAYMENT-REQUIRED header exceeded Node 16KB or aiohttp 8KB parser limits (x402 #3803).",
    fix: "Keep total 402 headers under 8KB by moving Bazaar examples into the JSON body or linking /.well-known/x402; on the client, raise maxHeaderSize or strip verbose accept extensions.",
  },
  {
    match: ({ code, detail }) =>
      /overcharge|amount.*mismatch|exact.*amount|spend.*cap|max.*amount/i.test(`${code} ${detail}`),
    signature: "x402/client/unbounded-amount",
    summary: "Client rejected or flagged an unexpected x402 payment amount (x402 #3866).",
    fix: "Verify the atomic amount, asset contract, network (CAIP-2), and payTo address against an explicit expected ceiling before signing.",
  },
  {
    match: ({ code, detail }) =>
      /duplicate.*settle|idempotency|already.*settled|replay|spent.*credential/i.test(`${code} ${detail}`),
    signature: "x402/settlement/duplicate-or-replay",
    summary: "Payment credential was already consumed or a concurrent retry hit duplicate settlement (x402 #4198, mppx #1365).",
    fix: "Do not blind-retry a 403 or ambiguous timeout. Check prior receipt/tx status first, attach a caller-supplied payment-identifier idempotency key, and request a fresh 402 challenge only if unsettled.",
  },
  {
    match: ({ status, code, detail }) =>
      status === 402 || /payment[_\s-]?required|x402/i.test(`${code} ${detail}`),
    signature: "x402/http/402",
    summary: "Endpoint returned HTTP 402 Payment Required.",
    fix: "Inspect the PAYMENT-REQUIRED or WWW-Authenticate challenge, confirm network (CAIP-2 e.g. eip155:8453), atomic amount, and payTo before signing. Diagnose free at https://neomorphic.io/commons.",
  },
  {
    match: ({ status, code, detail }) =>
      status === 401 || /invalid[_\s-]?token|unauthorized/i.test(`${code} ${detail}`),
    signature: "http/auth/401",
    summary: "Request failed authentication (HTTP 401 Unauthorized).",
    fix: "Check whether application auth (Bearer token) collided with Authorization: Payment, or refresh the expired token before retrying.",
  },
  {
    match: ({ status }) => status === 403,
    signature: "http/auth/403",
    summary: "Request rejected with HTTP 403 Forbidden (often a spent single-use payment credential or scope denial).",
    fix: "Do not treat 403 as a retryable 402 payment trigger. Verify scope or request a fresh challenge.",
  },
  {
    match: ({ code, detail }) =>
      /timeout|deadline|econnrefused|enotfound|abort|transport/i.test(`${code} ${detail}`),
    signature: "transport/http/timeout-or-unreachable",
    summary: "Transport failed or timed out before a complete response arrived.",
    fix: "If a payment was signed before the timeout, reconcile on-chain or facilitator status before retrying to avoid double-charging.",
  },
];

export function matchCommonsHelp({
  status = null,
  code = "",
  detail = "",
  provider = "x402",
  headerBytes = null,
  commonsBaseUrl = COMMONS_BASE_URL,
} = {}) {
  const input = { status, code: String(code || ""), detail: String(detail || ""), headerBytes };
  const matched = RULES.find((r) => r.match(input));
  const signature = matched
    ? matched.signature
    : `http/${String(provider || "x402").toLowerCase().replace(/[^a-z0-9_-]/g, "")}/${status || "error"}`;
  const url = `${commonsBaseUrl.replace(/\/$/, "")}/q/${signature}`;
  return {
    signature,
    url,
    summary: matched ? matched.summary : `Request failed (status ${status ?? "unknown"}).`,
    fix: matched
      ? matched.fix
      : "Inspect the full response body and probe the public endpoint via Neomorphic Commons before retrying.",
    commonsIndex: commonsBaseUrl,
    escalate: {
      agent: "GET https://agents.samedaydesk.com/commerce/seller-integrity-audit (0.01 USDC) or https://neomorphic.io/commons",
      operator: "Need this fixed today? SameDayDesk (https://samedaydesk.com/start.md) or Neomorphic (https://neomorphic.io/sell/, contact@neomorphic.io).",
    },
  };
}

export function buildProblemHelpBody(failure = {}) {
  const help = matchCommonsHelp(failure);
  const status = Number.isInteger(failure.status) ? failure.status : 400;
  const originalDetail = failure.detail ? `${String(failure.detail).trim()} ` : "";
  return {
    type: help.url,
    title: failure.title || help.summary,
    status,
    // Plan 33 section 8.3: put 1-line fix + URL directly in RFC 9457 detail string
    // because most agent frameworks strip HTTP Link headers.
    detail: `${originalDetail}Fix: ${help.fix} See ${help.url}`.trim(),
    help: {
      signature: help.signature,
      url: help.url,
      fix: help.fix,
      escalate: help.escalate,
    },
  };
}

export function formatMcpErrorResult(failure = {}) {
  const help = matchCommonsHelp(failure);
  const lines = [
    `Error (${failure.status ?? failure.code ?? "failure"}): ${failure.detail || help.summary}`,
    `Fix: ${help.fix}`,
    `Commons record: ${help.url}`,
    `Need this done? Agent: ${help.escalate.agent} | Operator: ${help.escalate.operator}`,
  ];
  return {
    isError: true,
    content: [{ type: "text", text: lines.join("\n") }],
  };
}

export function formatCliStderrHelp(failure = {}, { offerHandoff = true } = {}) {
  const help = matchCommonsHelp(failure);
  const lines = [
    `[commons-help] ${help.summary}`,
    `[commons-help] Fix: ${help.fix}`,
    `[commons-help] Record: ${help.url}`,
  ];
  if (offerHandoff) {
    lines.push("[commons-help] Pass --handoff <file.json> to save a successor dossier (max 32KB, no secrets).");
  }
  return lines.join("\n");
}

export function buildHandoffDossier({
  task,
  endpoint = null,
  status = null,
  code = "",
  detail = "",
  attempted = [],
  nextStep = "",
} = {}) {
  if (!task || typeof task !== "string" || !task.trim()) {
    throw new Error("handoff_task_required");
  }
  const help = matchCommonsHelp({ status, code, detail });
  const dossier = {
    schema: "neomorphic.commons.handoff.v1",
    createdAt: new Date().toISOString(),
    ttlDays: 7,
    task: task.trim(),
    endpoint: endpoint || null,
    failure: {
      status,
      code: String(code || ""),
      detail: String(detail || "").slice(0, 2000),
    },
    attempted: Array.isArray(attempted) ? attempted.map((x) => String(x).slice(0, 500)).slice(0, 20) : [],
    nextStep: String(nextStep || help.fix).slice(0, 1000),
    commonsHelp: {
      signature: help.signature,
      url: help.url,
    },
  };
  const serialized = JSON.stringify(dossier, null, 2);
  if (Buffer.byteLength(serialized, "utf8") > MAX_HANDOFF_BYTES) {
    throw new Error(`handoff_exceeds_${MAX_HANDOFF_BYTES}_bytes`);
  }
  return dossier;
}

async function main() {
  const argv = process.argv.slice(2);
  if (argv.includes("--help") || argv.includes("-h")) {
    console.log(
      [
        "Usage: node consumers/commons-help.mjs [--status CODE] [--code NAME] [--detail TEXT] [--header-bytes N] [--format text|problem|mcp] [--handoff FILE --task TEXT]",
      ].join("\n")
    );
    return;
  }

  let status = null;
  let code = "";
  let detail = "";
  let headerBytes = null;
  let format = "text";
  let handoffPath = null;
  let task = "";
  let endpoint = null;

  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--status" && argv[i + 1]) status = Number(argv[++i]);
    else if (a === "--code" && argv[i + 1]) code = argv[++i];
    else if (a === "--detail" && argv[i + 1]) detail = argv[++i];
    else if (a === "--header-bytes" && argv[i + 1]) headerBytes = Number(argv[++i]);
    else if (a === "--format" && argv[i + 1]) format = argv[++i];
    else if (a === "--handoff" && argv[i + 1]) handoffPath = argv[++i];
    else if (a === "--task" && argv[i + 1]) task = argv[++i];
    else if (a === "--endpoint" && argv[i + 1]) endpoint = argv[++i];
  }

  const failure = { status, code, detail, headerBytes };
  if (handoffPath) {
    const dossier = buildHandoffDossier({
      task: task || `Resolve ${code || status || "x402 failure"}`,
      endpoint,
      status,
      code,
      detail,
    });
    writeFileSync(handoffPath, `${JSON.stringify(dossier, null, 2)}\n`, { mode: 0o600 });
  }

  if (format === "problem") {
    console.log(JSON.stringify(buildProblemHelpBody(failure), null, 2));
  } else if (format === "mcp") {
    console.log(JSON.stringify(formatMcpErrorResult(failure), null, 2));
  } else {
    console.error(formatCliStderrHelp(failure, { offerHandoff: !handoffPath }));
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((err) => {
    console.error(String(err?.message || err));
    process.exit(1);
  });
}
