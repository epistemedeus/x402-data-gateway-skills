import { readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, extname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const datasetRoot = dirname(here);
const openData = dirname(datasetRoot);
const errors = [];

function fail(message) {
  errors.push(message);
}

function readJson(path) {
  const text = readFileSync(path, "utf8");
  try {
    return JSON.parse(text);
  } catch (error) {
    fail(`${path}: ${error.message}`);
    return null;
  }
}

function pct(numerator, denominator) {
  return Math.round((numerator / denominator) * 1000) / 10;
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i += 1;
        } else {
          quoted = false;
        }
      } else {
        field += ch;
      }
      continue;
    }
    if (ch === '"') {
      quoted = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n") {
      row.push(field);
      field = "";
      if (row.some((cell) => cell.length > 0)) rows.push(row);
      row = [];
    } else if (ch !== "\r") {
      field += ch;
    }
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  const [header, ...body] = rows;
  return body.map((cells) => Object.fromEntries(header.map((key, index) => [key, cells[index] ?? ""])));
}

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    const info = statSync(path);
    if (info.isDirectory()) walk(path, out);
    else out.push(path);
  }
  return out;
}

const summaryPath = join(datasetRoot, "data", "dec11-unified-summary.json");
const csvPath = join(datasetRoot, "data", "failure-taxonomy.csv");
const summary = readJson(summaryPath);
const csvRows = parseCsv(readFileSync(csvPath, "utf8"));

if (summary) {
  const census = summary.studies.wire_census;
  const funnel = census.funnel;
  const eq = (actual, expected, label) => {
    if (actual !== expected) fail(`${label}: ${actual} != ${expected}`);
  };
  eq(funnel.harvested, funnel.attempted + funnel.not_attempted, "census harvested");
  eq(funnel.attempted, funnel.protocol_checked + funnel.unreachable, "census attempted");
  eq(
    funnel.unreachable,
    funnel.ssrf_blocked + funnel.dns_unresolved + funnel.connect_failed + funnel.tls_failed + funnel.timeout,
    "census unreachable"
  );
  eq(funnel.protocol_checked, funnel.http_responded, "census http");
  eq(funnel.http_responded, funnel.dns_tls_reachable, "census reachable");
  eq(funnel.protocol_checked, funnel.pass + funnel.warn + funnel.fail, "census verdicts");
  eq(
    funnel.ssrf_allowed,
    funnel.connect_failed + funnel.tls_failed + funnel.timeout + funnel.http_responded,
    "census ssrf_allowed"
  );
  eq(1200 + 800 + 141 + 405, funnel.harvested, "census target sum");
  const protocolSum = (key) => census.protocols.reduce((sum, row) => sum + row[key], 0);
  eq(protocolSum("targets"), 2546, "protocol targets");
  eq(protocolSum("http"), 2485, "protocol http");
  eq(protocolSum("pass"), 261, "protocol pass");
  eq(protocolSum("warn"), 10, "protocol warn");
  eq(protocolSum("fail"), 2214, "protocol fail");
  eq(protocolSum("unreachable"), 61, "protocol unreachable");
  eq(pct(261, 2485), census.checked_share.pass_percent, "pass percent");
  eq(pct(10, 2485), census.checked_share.warn_percent, "warn percent");
  eq(pct(2214, 2485), census.checked_share.fail_percent, "fail percent");
  eq(pct(61, 2546), census.checked_share.unreachable_of_attempted_percent, "unreachable percent");

  const x402 = census.x402;
  eq(x402.http_402_header_ready + x402.http_402_not_header_ready, x402.http_402, "402 split");
  eq(
    x402.value_bytes_at_most_6500 + x402.value_bytes_6501_to_8192 + x402.overflow_8192_value_or_block,
    x402.payment_headers_decoded,
    "header bands"
  );
  eq(
    x402.warn_band_otherwise_passing + x402.band_6501_to_8192_also_failing_another_condition,
    x402.value_bytes_6501_to_8192,
    "warn band"
  );
  eq(pct(198, 648), x402.header_ready_of_402_percent, "header ready percent");
  eq(pct(541, 647), x402.value_bytes_at_most_6500_percent, "6500 percent");
  eq(pct(28, 647), x402.value_bytes_6501_to_8192_percent, "6501 percent");
  eq(pct(78, 647), x402.overflow_8192_percent, "8192 percent");
  eq(pct(395, 648), x402.http_402_missing_cors_percent, "cors percent");
  eq(census.mcp.tools_with_hint + census.mcp.tools_without_hint, census.mcp.tools_list_tools, "tool hints");
  eq(pct(3827, 4548), census.mcp.tools_with_hint_percent, "hint percent");
  eq(pct(721, 4548), census.mcp.tools_without_hint_percent, "missing hint percent");

  const pulse = summary.studies.mcp_registry_pulse.funnel;
  eq(pulse.distinct_https_hosts, pulse.attempted + pulse.not_attempted, "pulse hosts");
  eq(pulse.attempted, pulse.checked + pulse.unreachable, "pulse attempted");
  eq(
    pulse.unreachable,
    pulse.ssrf_blocked + pulse.dns_unresolved + pulse.tls_failed + pulse.timeout + pulse.connect_failed,
    "pulse unreachable"
  );
  eq(pulse.https_remotes, pulse.distinct_https_hosts + pulse.remotes_collapsed, "pulse remotes");
  const adoption = summary.studies.mcp_registry_pulse.adoption;
  eq(
    adoption.ai_catalog_json_found,
    adoption.ai_catalog_spec_0_9 + adoption.ai_catalog_spec_1_0 + adoption.ai_catalog_spec_other,
    "catalog split"
  );

  const pre = summary.studies.chatgpt_plugin_preflight;
  eq(pre.funnel.harvested, pre.funnel.attempted + pre.funnel.not_attempted, "preflight harvested");
  eq(pre.funnel.attempted, pre.funnel.checked + pre.funnel.unreachable, "preflight attempted");
  eq(pre.inventory.https_remotes_seen, pre.funnel.harvested + pre.inventory.remotes_collapsed, "preflight remotes");
  eq(
    pre.funnel.unreachable,
    pre.funnel.ssrf_blocked +
      pre.funnel.dns_unresolved +
      pre.funnel.tls_failed +
      pre.funnel.timeout +
      pre.funnel.connect_failed +
      pre.funnel.redirect_rejected,
    "preflight unreachable"
  );

  const erc = summary.studies.erc8004_wire;
  eq(erc.funnel.harvested, erc.funnel.attempted + erc.funnel.not_attempted, "erc harvested");
  eq(erc.funnel.attempted, erc.funnel.checked + erc.funnel.unreachable, "erc attempted");
  eq(erc.funnel.unreachable, erc.funnel.timeout, "erc timeout");
  eq(erc.funnel.https_probes, erc.funnel.attempted, "erc https");
  const reg = erc.registry_reported;
  eq(reg.protocol_mcp + reg.protocol_a2a + reg.protocol_unknown, reg.protocol_count_sum, "erc protocol sum");
  eq(reg.agents - reg.protocol_count_sum, reg.agent_total_minus_protocol_sum, "erc protocol gap");
  eq(Math.round(erc.score.sum / erc.score.checked), erc.score.rounded_mean, "erc mean");
  eq(summary.attempt_rows_across_studies, 2546 + 962 + 120 + 110, "attempt rows");

  const byCode = new Map(census.failure_codes.map((row) => [row.code, row.count]));
  for (const row of csvRows) {
    const count = Number(row.count);
    if (!Number.isInteger(count)) fail(`csv count is not an integer: ${row.code}`);
    if (row.study === "wire-census" && byCode.get(row.code) !== count) {
      fail(`csv ${row.code} ${count} != json ${byCode.get(row.code)}`);
    }
  }
  if (csvRows.length < 8) fail("taxonomy csv is missing rows");
}

for (const rel of [
  "agent-protocol-wire-benchmarks-2026/context7.json",
  "mcp-x402-migration-cookbook/context7.json",
]) {
  const doc = readJson(join(openData, rel));
  if (!doc) continue;
  for (const key of ["projectTitle", "description", "folders", "excludeFolders", "rules"]) {
    if (!(key in doc)) fail(`${rel} missing ${key}`);
  }
  if (!Array.isArray(doc.folders) || doc.folders.length === 0) fail(`${rel} folders`);
  if (!Array.isArray(doc.rules) || doc.rules.length < 3) fail(`${rel} rules`);
}

const cookbook = join(openData, "mcp-x402-migration-cookbook");
for (const name of [
  "01-chatgpt-custom-gpt-actions-to-remote-mcp.md",
  "02-x402-8192b-header-overflow-and-cors-fix.md",
  "03-sep-2127-server-card-and-ai-catalog-migration.md",
  "04-stripe-checkout-metadata-non-cascade-and-agent-attribution.md",
  "05-erc8004-agent-registration-and-keccak256-response-hash.md",
  "README.md",
  "context7.json",
]) {
  try {
    statSync(join(cookbook, name));
  } catch {
    fail(`missing cookbook file ${name}`);
  }
}

const requiredSnippets = [
  ["01-chatgpt-custom-gpt-actions-to-remote-mcp.md", ["U+202A", "Command MCP Server detected", "readOnlyHint", "The latest scan did not complete"]],
  ["02-x402-8192b-header-overflow-and-cors-fix.md", ["6500", "8192", "PAYMENT-REQUIRED", "Access-Control-Expose-Headers"]],
  ["03-sep-2127-server-card-and-ai-catalog-migration.md", ["server-card", "ai-catalog.json", "0.9", "1.0", "ETag"]],
  ["04-stripe-checkout-metadata-non-cascade-and-agent-attribution.md", ["payment_intent_data", "subscription_data", "Signature-Agent", "searchbot.json"]],
  ["05-erc8004-agent-registration-and-keccak256-response-hash.md", ["0x01", "0x06", "X-ERC8004-Response-Hash", "0xaaf400c4"]],
];
for (const [name, snippets] of requiredSnippets) {
  const text = readFileSync(join(cookbook, name), "utf8");
  for (const snippet of snippets) {
    if (!text.includes(snippet)) fail(`${name} missing ${snippet}`);
  }
}

const packets = join(openData, "upstream-oss-fix-packets");
const packetDirs = readdirSync(packets).filter((name) => statSync(join(packets, name)).isDirectory());
if (packetDirs.length !== 5) fail(`expected 5 fix packets, found ${packetDirs.length}`);
for (const dir of packetDirs) {
  const readme = readFileSync(join(packets, dir, "README.md"), "utf8");
  const patch = readFileSync(join(packets, dir, "fix.patch"), "utf8");
  if (!readme.includes("pr_submitted: false")) fail(`${dir} pr_submitted`);
  if (!/```[\s\S]*```/.test(readme)) fail(`${dir} missing fenced PR body or diff`);
  if (!patch.startsWith("diff --git ")) fail(`${dir} patch is not a unified diff`);
  const words = (readme.match(/PR body[\s\S]*?```([\s\S]*?)```/)?.[1] ?? "")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (words.length === 0 || words.length >= 120) fail(`${dir} PR body word count ${words.length}`);
}

const forbidden = [
  ["\u2014", "em dash"],
  ["\u2013", "en dash"],
  ["\u2012", "figure dash"],
  ["\u2015", "horizontal bar"],
  ["$" + "49", "price token"],
  ["\u202A", "U+202A character"],
  ["\u202B", "U+202B character"],
  ["\u202C", "U+202C character"],
  ["\u202D", "U+202D character"],
  ["\u202E", "U+202E character"],
];
const codenames = [
  new RegExp("\\b" + "Pil" + "ot" + "\\b"),
  new RegExp("\\b" + "Mo" + "ve 37" + "\\b"),
  new RegExp("\\b" + "Ne" + "on" + "\\b"),
  new RegExp("\\b" + "Hy" + "ros" + "\\b"),
  new RegExp("\\b" + "M" + "37" + "\\b"),
  new RegExp("\\bW" + "[45]" + "\\b"),
  new RegExp("\\b" + "BUI" + "LD-4" + "\\b"),
  new RegExp("\\b" + "gr" + "ok" + "\\b", "i"),
  new RegExp("X-" + "Pil" + "ot"),
  new RegExp("pil" + "ot_attr"),
  new RegExp("\\b" + "Wa" + "ve" + "\\s*[0-9]"),
];

for (const path of walk(openData)) {
  const ext = extname(path);
  if (![".md", ".json", ".csv", ".mjs", ".patch", ".txt", ""].includes(ext) && !path.endsWith("LICENSE-CC0") && !path.endsWith("LICENSE-MIT")) {
    continue;
  }
  if (!path.endsWith("LICENSE-CC0") && !path.endsWith("LICENSE-MIT") && ![".md", ".json", ".csv", ".mjs", ".patch"].includes(ext)) {
    continue;
  }
  const text = readFileSync(path, "utf8");
  for (const [needle, label] of forbidden) {
    if (text.includes(needle)) fail(`${path} contains ${label}`);
  }
  for (const pattern of codenames) {
    if (pattern.test(text)) fail(`${path} contains codename ${pattern}`);
  }
}

if (errors.length > 0) {
  for (const error of errors) console.error(error);
  console.error(`invalid: ${errors.length}`);
  process.exit(1);
}

console.log("ok");
console.log(`json ${summaryPath}`);
console.log(`csv rows ${csvRows.length}`);
console.log(`packets ${packetDirs.length}`);
console.log("context7 2");
