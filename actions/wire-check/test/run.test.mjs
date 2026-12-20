import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { mkdtemp, readFile } from "node:fs/promises";
import http from "node:http";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { assessAddress, gradeFor, renderSummary, run } from "../run.mjs";

const root = fileURLToPath(new URL("../../..", import.meta.url));
const runPath = fileURLToPath(new URL("../run.mjs", import.meta.url));
const SECRET = "hunter2-wire";
const PAY_HEADER = "payheader-do-not-leak";
const CF_RAY = "ray-do-not-leak";

function json(body, extra = {}) {
  return {
    status: 200,
    headers: { "content-type": "application/json; charset=utf-8", ...extra },
    body: JSON.stringify(body),
  };
}

function listen(handler) {
  const seen = [];
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, "http://127.0.0.1");
    seen.push({
      method: req.method,
      path: url.pathname,
      ua: req.headers["user-agent"] || "",
      cookie: req.headers.cookie,
      authorization: req.headers.authorization,
    });
    handler(req, res, url);
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({
        seen,
        url: `http://127.0.0.1:${port}/`,
        close: () => new Promise((done) => server.close(done)),
      });
    });
  });
}

function aGrade(req, res, url) {
  if (url.pathname === "/llms.txt") {
    res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
    res.end("# Example\n\nThis site publishes an llms.txt file.\n");
    return;
  }
  if (url.pathname === "/.well-known/mcp/server-card.json") {
    const payload = json({ name: "Example", version: "1.0.0", transport: "streamable-http" });
    res.writeHead(payload.status, payload.headers);
    res.end(payload.body);
    return;
  }
  if (url.pathname === "/.well-known/ai-catalog.json") {
    const payload = json({ specVersion: "0.9", entries: [] });
    res.writeHead(payload.status, payload.headers);
    res.end(payload.body);
    return;
  }
  if (url.pathname === "/.well-known/agent-card.json") {
    const payload = json({ name: "Example", protocolVersion: "0.3.0", url: "https://example.com" });
    res.writeHead(payload.status, payload.headers);
    res.end(payload.body);
    return;
  }
  if (url.pathname === "/.well-known/x402") {
    const payload = json({ resources: [] });
    res.writeHead(payload.status, payload.headers);
    res.end(payload.body);
    return;
  }
  res.writeHead(200, {
    "content-type": "text/html; charset=utf-8",
    "payment-required": PAY_HEADER,
    "set-cookie": `session=${SECRET}; HttpOnly`,
    "x-secret": SECRET,
  });
  res.end(`<!doctype html><title>ok</title>${SECRET}`);
}

function cloudflare(req, res) {
  const ua = req.headers["user-agent"] || "";
  if (/GPTBot|ClaudeBot|PerplexityBot/.test(ua)) {
    res.writeHead(403, {
      server: "cloudflare",
      "cf-ray": CF_RAY,
      "content-type": "text/html",
      "set-cookie": `session=${SECRET}`,
    });
    res.end(`<html>Attention Required ${SECRET}</html>`);
    return;
  }
  const url = new URL(req.url, "http://127.0.0.1");
  if (url.pathname === "/") {
    res.writeHead(200, { "content-type": "text/html", "set-cookie": `session=${SECRET}` });
    res.end("<html>home</html>");
    return;
  }
  res.writeHead(404, { "content-type": "text/plain" });
  res.end("missing");
}

function fixed(status, headers = {}) {
  return (_req, res) => {
    res.writeHead(status, { "content-type": "text/plain", ...headers });
    res.end(status === 401 ? "unauthorized" : "nope");
  };
}

function parseOutput(text) {
  const score = Number(text.match(/^score=(.*)$/m)[1]);
  const grade = text.match(/^grade=(.*)$/m)[1];
  const failing = text.match(/^failing-checks=(.*)$/m)[1];
  const marker = text.match(/^report-json<<(\S+)$/m)[1];
  const json = text.split(`report-json<<${marker}\n`)[1].split(`\n${marker}`)[0];
  return { score, grade, failing, report: JSON.parse(json) };
}

function spawnRun(env) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [runPath], { env });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => { stdout += chunk; });
    child.stderr.on("data", (chunk) => { stderr += chunk; });
    child.on("close", (code) => resolve({ code, stdout, stderr }));
  });
}

function assertNoSecrets(text) {
  assert.equal(text.includes(SECRET), false);
  assert.equal(text.includes(PAY_HEADER), false);
  assert.equal(text.includes(CF_RAY), false);
  assert.equal(text.includes("\u2014"), false);
  assert.equal(text.toLowerCase().includes("set-cookie"), false);
  assert.equal(text.includes("Attention Required"), false);
}

test("grades use 90, 80, 70, and 60", () => {
  assert.equal(gradeFor(100), "A");
  assert.equal(gradeFor(90), "A");
  assert.equal(gradeFor(89), "B");
  assert.equal(gradeFor(80), "B");
  assert.equal(gradeFor(79), "C");
  assert.equal(gradeFor(70), "C");
  assert.equal(gradeFor(69), "D");
  assert.equal(gradeFor(60), "D");
  assert.equal(gradeFor(59), "F");
  assert.equal(gradeFor(0), "F");
});

test("an A-grade site scores 100 and the summary links stay free of secrets", async () => {
  const site = await listen(aGrade);
  const dir = await mkdtemp(path.join(tmpdir(), "wire-check-"));
  const summaryPath = path.join(dir, "summary.md");
  const outputPath = path.join(dir, "output.txt");
  try {
    const result = await run({
      url: site.url,
      allowLoopback: true,
      failBelow: 0,
      summaryPath,
      outputPath,
    });
    assert.equal(result.code, 0);
    assert.equal(result.report.score, 100);
    assert.equal(result.report.grade, "A");
    assert.deepEqual(result.report.failingChecks, []);
    const summary = await readFile(summaryPath, "utf8");
    const output = parseOutput(await readFile(outputPath, "utf8"));
    assert.equal(output.score, 100);
    assert.equal(output.grade, "A");
    assert.equal(output.failing, "");
    assert.equal(output.report.score, 100);
    for (const text of [summary, JSON.stringify(result.report), JSON.stringify(output.report)]) {
      assertNoSecrets(text);
      assert.match(text, /https:\/\/neomorphic\.io\/lab\/wire-check\?url=/);
      assert.match(text, /https:\/\/samedaydesk\.com\/api\/wire-repair\/diagnose\?url=/);
    }
    assert.match(summary, /\[Open the scored report\]\(https:\/\/neomorphic\.io\/lab\/wire-check\?url=/);
    assert.match(summary, /\[Diagnose this URL\]\(https:\/\/samedaydesk\.com\/api\/wire-repair\/diagnose\?url=/);
    const paths = new Set(site.seen.map((hit) => hit.path));
    for (const expected of ["/", "/llms.txt", "/.well-known/mcp/server-card.json", "/.well-known/ai-catalog.json", "/.well-known/agent-card.json", "/.well-known/x402"]) {
      assert.equal(paths.has(expected), true, expected);
    }
    assert.equal(site.seen.every((hit) => hit.method === "GET" && !hit.cookie && !hit.authorization), true);
    for (const name of ["GPTBot", "ClaudeBot", "PerplexityBot"]) {
      assert.equal(site.seen.some((hit) => hit.path === "/" && hit.ua.includes(name)), true, name);
      assert.equal(site.seen.some((hit) => hit.path !== "/" && hit.ua.includes(name)), false, name);
    }
  } finally {
    await site.close();
  }
});

test("Cloudflare AI bot 403 fails the bot check", async () => {
  const site = await listen(cloudflare);
  try {
    const result = await run({ url: site.url, allowLoopback: true, stepSummary: false });
    assert.equal(result.code, 0);
    assert.equal(result.report.score, 15);
    assert.equal(result.report.grade, "F");
    assert.equal(result.report.classification, "ai_bot_blocked");
    assert.equal(result.report.failingChecks.includes("ai_bots"), true);
    assert.equal(result.report.checks.find((item) => item.id === "ai_bots").cloudflare, true);
    assertNoSecrets(JSON.stringify(result.report));
    assert.match(result.report.checks.find((item) => item.id === "ai_bots").detail, /Cloudflare/);
  } finally {
    await site.close();
  }
});

function labeledBots(reply) {
  const PUBLIC = [{ address: "8.8.8.8", family: 4 }];
  const page = "<!doctype html><title>ok</title>";
  const llms = "# Example\n\nThis site publishes an llms.txt file.\n";
  const jsonBody = (body) => ({
    status: 200,
    headers: { "content-type": "application/json; charset=utf-8" },
    body: JSON.stringify(body),
  });
  return {
    url: "https://docs.example.com/page",
    stepSummary: false,
    env: {},
    resolve: async () => PUBLIC,
    requestImpl: async (target, { ua }) => {
      if (target.pathname === "/llms.txt") {
        return { status: 200, headers: { "content-type": "text/plain" }, body: llms };
      }
      if (target.pathname === "/.well-known/mcp/server-card.json") return jsonBody({ name: "Example" });
      if (target.pathname === "/.well-known/ai-catalog.json") return jsonBody({ specVersion: "0.9" });
      if (target.pathname === "/.well-known/agent-card.json") return jsonBody({ name: "Example" });
      if (target.pathname === "/.well-known/x402") return jsonBody({ resources: [] });
      if (target.pathname !== "/page") return { status: 404, body: "missing" };
      const name = /GPTBot/.test(ua) ? "GPTBot" : /ClaudeBot/.test(ua) ? "ClaudeBot" : /PerplexityBot/.test(ua) ? "PerplexityBot" : "browser";
      if (name === "browser") return { status: 200, headers: { "content-type": "text/html" }, body: page };
      return reply(name);
    },
  };
}

function aiBots(report) {
  return report.checks.find((item) => item.id === "ai_bots");
}

function summaryRow(report) {
  return renderSummary(report).split("\n").find((line) => line.startsWith("| AI bots |"));
}

test("a GPTBot-labeled HTTP 429 stays a rate limit with the same score", async () => {
  const result = await run({
    ...labeledBots((name) => name === "GPTBot" ? { status: 429, body: "slow down" } : { status: 200, body: "ok" }),
    failBelow: 80,
  });
  const bots = aiBots(result.report);
  assert.equal(result.code, 1);
  assert.equal(result.report.score, 75);
  assert.equal(result.report.grade, "C");
  assert.equal(result.report.classification, "gaps");
  assert.deepEqual(result.report.failingChecks, ["ai_bots"]);
  assert.equal(bots.pass, false);
  assert.equal(bots.earned, 0);
  assert.equal(bots.points, 25);
  assert.equal(Object.hasOwn(bots, "cloudflare"), false);
  assert.equal(bots.detail, "GPTBot HTTP 429. Rate limited. Retry after the limit resets.");
  assert.equal(summaryRow(result.report), `| AI bots | fail | 0/25 | ${bots.detail} |`);
  assert.doesNotMatch(bots.detail, /Blocked user agents|HTTP 403|diagnos|USD|offer=/i);
  assert.deepEqual(Object.keys(result.report), ["url", "score", "grade", "classification", "failingChecks", "checks", "badge", "links"]);
  assert.match(result.report.links.diagnose, /https:\/\/samedaydesk\.com\/api\/wire-repair\/diagnose\?url=/);
  assert.match(result.report.links.wireCheck, /https:\/\/neomorphic\.io\/lab\/wire-check\?url=/);
});

test("a Cloudflare hint on HTTP 429 does not relabel the status as 403", async () => {
  const result = await run(labeledBots((name) => name === "GPTBot"
    ? { status: 429, headers: { server: "cloudflare", "cf-ray": "inert-ray" }, body: "slow down" }
    : { status: 200, body: "ok" }));
  const bots = aiBots(result.report);
  assert.equal(result.report.score, 75);
  assert.equal(result.report.classification, "gaps");
  assert.equal(Object.hasOwn(bots, "cloudflare"), false);
  assert.match(bots.detail, /^GPTBot HTTP 429\./);
  assert.doesNotMatch(bots.detail, /HTTP 403/);
  assert.equal(summaryRow(result.report).includes("GPTBot HTTP 429"), true);
});

test("mixed bot statuses stay in one row with each observed code", async () => {
  const result = await run(labeledBots((name) => {
    if (name === "GPTBot") return { status: 429, headers: { "cf-ray": "inert-ray" }, body: "slow" };
    if (name === "ClaudeBot") return { status: 403, body: "no" };
    return { status: 200, body: "ok" };
  }));
  const bots = aiBots(result.report);
  assert.equal(result.report.score, 75);
  assert.equal(result.report.classification, "gaps");
  assert.equal(Object.hasOwn(bots, "cloudflare"), false);
  assert.match(bots.detail, /^GPTBot HTTP 429, ClaudeBot HTTP 403\./);
  assert.match(bots.detail, /Retry after the limit resets\./);
  assert.equal(summaryRow(result.report).includes("GPTBot HTTP 429, ClaudeBot HTTP 403"), true);
});

test("a missing bot response is reported as no response", async () => {
  const result = await run(labeledBots((name) => name === "GPTBot" ? { status: 0 } : { status: 200, body: "ok" }));
  const bots = aiBots(result.report);
  assert.equal(result.report.score, 75);
  assert.equal(result.report.classification, "gaps");
  assert.equal(bots.detail.startsWith("GPTBot no response."), true);
  assert.match(bots.detail, /Check connectivity and retry\./);
  assert.doesNotMatch(bots.detail, /Blocked user agents|HTTP 403|HTTP 0/);
});

test("HTTP 403 without the provider signal stays gaps and names the status", async () => {
  const result = await run(labeledBots(() => ({ status: 403, body: "forbidden" })));
  const bots = aiBots(result.report);
  assert.equal(result.report.score, 75);
  assert.equal(result.report.classification, "gaps");
  assert.equal(Object.hasOwn(bots, "cloudflare"), false);
  assert.match(bots.detail, /^GPTBot HTTP 403, ClaudeBot HTTP 403, PerplexityBot HTTP 403\./);
  assert.doesNotMatch(bots.detail, /Cloudflare|Rate limited/);
});

test("HTTP 403 with the current Cloudflare signal stays ai_bot_blocked", async () => {
  const all = await run(labeledBots(() => ({
    status: 403,
    headers: { server: "cloudflare", "cf-ray": "inert-ray" },
    body: "blocked",
  })));
  const one = await run(labeledBots((name) => name === "GPTBot"
    ? { status: 403, headers: { server: "cloudflare", "cf-ray": "inert-ray" }, body: "blocked" }
    : { status: 200, body: "ok" }));
  assert.equal(all.report.classification, "ai_bot_blocked");
  assert.equal(aiBots(all.report).cloudflare, true);
  assert.equal(aiBots(all.report).detail, "GPTBot HTTP 403 (Cloudflare signal), ClaudeBot HTTP 403 (Cloudflare signal), PerplexityBot HTTP 403 (Cloudflare signal).");
  assert.equal(one.report.classification, "ai_bot_blocked");
  assert.equal(aiBots(one.report).cloudflare, true);
  assert.equal(aiBots(one.report).detail, "GPTBot HTTP 403 (Cloudflare signal).");
  assert.equal(one.report.score, 75);
});

test("a genuine Cloudflare 403 keeps a simultaneous rate limit and missing response distinct", async () => {
  const result = await run(labeledBots((name) => {
    if (name === "GPTBot") return { status: 429, headers: { server: "cloudflare" } };
    if (name === "ClaudeBot") return { status: 403, headers: { server: "cloudflare" } };
    return { status: 0 };
  }));
  assert.equal(result.report.classification, "ai_bot_blocked");
  assert.equal(result.report.score, 75);
  assert.equal(aiBots(result.report).detail, "GPTBot HTTP 429, ClaudeBot HTTP 403 (Cloudflare signal), PerplexityBot no response. Rate limited. Retry after the limit resets.");
});

test("HTTP 402 on labeled bot requests still counts as allowed", async () => {
  const result = await run(labeledBots(() => ({ status: 402, headers: { "payment-required": "x" }, body: "pay" })));
  const bots = aiBots(result.report);
  assert.equal(result.report.score, 100);
  assert.equal(result.report.classification, "ok");
  assert.equal(bots.pass, true);
  assert.equal(bots.detail, "All three bot probes returned 2xx or 402.");
});

test("a later HTTP 200 recovers the bot check after a 429", async () => {
  const limited = await run(labeledBots((name) => name === "GPTBot" ? { status: 429, body: "slow" } : { status: 200, body: "ok" }));
  const recovered = await run(labeledBots(() => ({ status: 200, body: "ok" })));
  assert.equal(limited.report.score, 75);
  assert.equal(aiBots(limited.report).pass, false);
  assert.equal(recovered.report.score, 100);
  assert.equal(recovered.report.grade, "A");
  assert.equal(recovered.report.classification, "ok");
  assert.equal(aiBots(recovered.report).pass, true);
  assert.equal(aiBots(recovered.report).detail, "All three bot probes returned 2xx or 402.");
});

test("skipped bot probes keep the existing skip row", async () => {
  const result = await run({
    ...labeledBots(() => ({ status: 500, body: "no" })),
    checkBots: false,
  });
  const bots = aiBots(result.report);
  assert.equal(result.report.score, 100);
  assert.equal(bots.skipped, true);
  assert.equal(bots.detail, "Bot probes skipped.");
  assert.equal(summaryRow(result.report), "| AI bots | skipped | 25/25 | Bot probes skipped. |");
});

test("HTTP 401 is an auth gate and HTTP 404 is a dead URL", async () => {
  const gated = await listen(fixed(401, { "www-authenticate": "Bearer realm=api" }));
  const missing = await listen(fixed(404));
  const broken = await listen(fixed(500));
  try {
    const auth = await run({ url: gated.url, allowLoopback: true, stepSummary: false });
    assert.equal(auth.report.classification, "auth_gated");
    assert.deepEqual(auth.report.failingChecks, ["auth_gated"]);
    assert.equal(auth.report.score, 0);
    assert.equal(auth.report.grade, "F");
    assert.equal(JSON.stringify(auth.report).includes("not_found"), false);

    const dead = await run({ url: missing.url, allowLoopback: true, stepSummary: false });
    assert.equal(dead.report.classification, "not_found");
    assert.deepEqual(dead.report.failingChecks, ["not_found"]);
    assert.equal(JSON.stringify(dead.report).includes("auth_gated"), false);

    const server = await run({ url: broken.url, allowLoopback: true, stepSummary: false });
    assert.equal(server.report.classification, "server_error");
    assert.deepEqual(server.report.failingChecks, ["server_error"]);
  } finally {
    await gated.close();
    await missing.close();
    await broken.close();
  }
});

test("private targets are refused before a connection", async () => {
  let hits = 0;
  const site = await listen((_req, res) => {
    hits += 1;
    res.writeHead(500);
    res.end("no");
  });
  const errors = [];
  const logs = [];
  const originalError = console.error;
  const originalLog = console.log;
  console.error = (line) => errors.push(String(line));
  console.log = (line) => logs.push(String(line));
  try {
    const refused = await run({ url: site.url, allowLoopback: false, stepSummary: false });
    assert.equal(refused.code, 2);
    assert.equal(hits, 0);
    const cases = [
      ["https://10.1.2.3/secret", "rfc1918"],
      ["https://192.168.0.5/", "rfc1918"],
      ["https://172.16.0.9/", "rfc1918"],
      ["https://169.254.169.254/latest/meta-data", "link_local"],
      ["https://127.0.0.1/", "loopback"],
      ["https://[::1]/", "loopback"],
      ["https://[fc00::1]/", "ula"],
      ["https://0.0.0.0/", "unspecified"],
      ["https://2130706433/", "loopback"],
      ["https://0177.0.0.1/", "loopback"],
      ["http://example.com/", "scheme"],
      ["https://localhost/admin", "local_name"],
      ["https://metadata.google.internal/", "metadata"],
      ["file:///etc/passwd", "scheme"],
      ["https://user:s3cret-token@example.com/path", "credentials"],
    ];
    for (const [url, reason] of cases) {
      const result = await run({ url, allowLoopback: true, stepSummary: false });
      assert.equal(result.code, 2, url);
      assert.equal(result.error.reason, reason, url);
    }
    const text = `${errors.join("\n")}\n${logs.join("\n")}`;
    assert.equal(text.includes("s3cret-token"), false);
    assert.equal(hits, 0);
  } finally {
    console.error = originalError;
    console.log = originalLog;
    await site.close();
  }
});

test("a private DNS answer and a link-local redirect are refused", async () => {
  let fetched = false;
  const dns = await run({
    url: "https://public.example/docs",
    stepSummary: false,
    resolve: async () => [{ address: "10.2.2.2", family: 4 }, { address: "8.8.8.8", family: 4 }],
    requestImpl: async () => {
      fetched = true;
      return { status: 200, headers: { "content-type": "text/plain" }, body: "no" };
    },
  });
  assert.equal(dns.code, 2);
  assert.equal(dns.error.reason, "rfc1918");
  assert.equal(fetched, false);

  const site = await listen((_req, res) => {
    res.writeHead(302, { location: "https://169.254.169.254/latest/meta-data" });
    res.end();
  });
  try {
    const redirect = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    assert.equal(redirect.code, 2);
    assert.equal(redirect.error.reason, "link_local");
    assert.equal(site.seen.length > 0, true);
  } finally {
    await site.close();
  }
});

test("fail-below exits 1 only when the score is lower", async () => {
  const perfect = await listen(aGrade);
  const blocked = await listen(cloudflare);
  const partial = await listen((req, res, url) => {
    if (url.pathname === "/") {
      res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
      res.end("<html>home</html>");
      return;
    }
    if (url.pathname === "/.well-known/agent-card.json" || url.pathname === "/.well-known/x402") {
      res.writeHead(404, { "content-type": "text/plain" });
      res.end("missing");
      return;
    }
    aGrade(req, res, url);
  });
  try {
    const open = await run({ url: blocked.url, allowLoopback: true, failBelow: 0, stepSummary: false });
    assert.equal(open.code, 0);
    assert.equal(open.report.score, 15);
    const fail = await run({ url: blocked.url, allowLoopback: true, failBelow: 16, stepSummary: false });
    assert.equal(fail.code, 1);
    const equal = await run({ url: blocked.url, allowLoopback: true, failBelow: 15, stepSummary: false });
    assert.equal(equal.code, 0);

    const gradeB = await run({ url: partial.url, allowLoopback: true, failBelow: 80, stepSummary: false });
    assert.equal(gradeB.report.score, 80);
    assert.equal(gradeB.report.grade, "B");
    assert.equal(gradeB.code, 0);
    const belowB = await run({ url: partial.url, allowLoopback: true, failBelow: 81, stepSummary: false });
    assert.equal(belowB.code, 1);

    const exact = await run({ url: perfect.url, allowLoopback: true, failBelow: 100, stepSummary: false });
    assert.equal(exact.code, 0);
    let badHits = 0;
    const bad = await listen((_req, res) => {
      badHits += 1;
      res.writeHead(500);
      res.end("no");
    });
    const invalid = await run({ url: bad.url, allowLoopback: true, failBelow: 101, stepSummary: false });
    assert.equal(invalid.code, 2);
    assert.equal(invalid.error.reason, "fail-below");
    assert.equal(badHits, 0);
    await bad.close();
  } finally {
    await perfect.close();
    await blocked.close();
    await partial.close();
  }
});

test("the CLI exit code follows fail-below and still refuses private addresses", async () => {
  const site = await listen(cloudflare);
  const dir = await mkdtemp(path.join(tmpdir(), "wire-check-cli-"));
  const outputPath = path.join(dir, "output.txt");
  const summaryPath = path.join(dir, "summary.md");
  try {
    const failed = await spawnRun({
      PATH: process.env.PATH || "",
      NODE_TEST_CONTEXT: "child",
      WIRE_CHECK_ALLOW_LOOPBACK: "1",
      INPUT_URL: site.url,
      INPUT_FAIL_BELOW: "90",
      INPUT_CHECK_BOTS: "true",
      INPUT_GITHUB_STEP_SUMMARY: "true",
      GITHUB_OUTPUT: outputPath,
      GITHUB_STEP_SUMMARY: summaryPath,
    });
    assert.equal(failed.code, 1);
    const output = parseOutput(await readFile(outputPath, "utf8"));
    assert.equal(output.score, 15);
    assert.equal(output.grade, "F");
    assert.match(output.failing, /ai_bots/);
    const summary = await readFile(summaryPath, "utf8");
    assert.match(summary, /neomorphic\.io\/lab\/wire-check\?url=/);
    assert.match(summary, /samedaydesk\.com\/api\/wire-repair\/diagnose\?url=/);
    assertNoSecrets(`${summary}\n${JSON.stringify(output.report)}\n${failed.stdout}\n${failed.stderr}`);

    const hitsBefore = site.seen.length;
    const ungated = await spawnRun({
      PATH: process.env.PATH || "",
      WIRE_CHECK_ALLOW_LOOPBACK: "1",
      INPUT_URL: site.url,
      INPUT_FAIL_BELOW: "0",
    });
    assert.equal(ungated.code, 2);
    assert.match(ungated.stderr, /ssrf_blocked: scheme/);
    assert.equal(site.seen.length, hitsBefore);

    const privateNet = await spawnRun({
      PATH: process.env.PATH || "",
      NODE_TEST_CONTEXT: "child",
      WIRE_CHECK_ALLOW_LOOPBACK: "1",
      INPUT_URL: "https://10.9.8.7/latest",
      INPUT_FAIL_BELOW: "0",
    });
    assert.equal(privateNet.code, 2);
    assert.match(privateNet.stderr, /ssrf_blocked: rfc1918/);
    assert.equal(privateNet.stderr.includes("10.9.8.7"), false);
  } finally {
    await site.close();
  }
});

test("check-bots false skips bot requests and can still score 100", async () => {
  const site = await listen(aGrade);
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    assert.equal(result.code, 0);
    assert.equal(result.report.score, 100);
    assert.equal(result.report.checks.find((item) => item.id === "ai_bots").skipped, true);
    assert.equal(site.seen.some((hit) => /GPTBot|ClaudeBot|PerplexityBot/.test(hit.ua)), false);
  } finally {
    await site.close();
  }
});

test("a body larger than the read cap keeps the HTTP status already received", async () => {
  const site = await listen((req, res, url) => {
    if (url.pathname !== "/") {
      aGrade(req, res, url);
      return;
    }
    res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
    const chunk = Buffer.alloc(1024, 0x61);
    let sent = 0;
    const write = () => {
      while (sent < 160 * 1024) {
        if (!res.write(chunk)) {
          res.once("drain", write);
          return;
        }
        sent += chunk.length;
      }
      res.end();
    };
    write();
  });
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    assert.equal(result.code, 0);
    const origin = result.report.checks.find((item) => item.id === "origin");
    assert.equal(origin.pass, true);
    assert.match(origin.detail, /HTTP 200/);
  } finally {
    await site.close();
  }
});

function llmsSized(bytes, headers = {}) {
  const payload = Buffer.alloc(bytes, 0x61);
  return (req, res, url) => {
    if (url.pathname === "/llms.txt") {
      res.writeHead(200, { "content-type": "text/plain; charset=utf-8", ...headers });
      res.end(payload);
      return;
    }
    aGrade(req, res, url);
  };
}

function sizeCheck(report) {
  return report.checks.find((item) => item.id === "llms_txt_oversized");
}

test("a compact llms.txt under 100 KB passes and keeps the badge", async () => {
  const site = await listen(llmsSized(10585));
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(result.report);
    assert.equal(result.code, 0);
    assert.equal(result.report.score, 100);
    assert.equal(result.report.grade, "A");
    assert.deepEqual(result.report.failingChecks, []);
    assert.equal(size.pass, true);
    assert.equal(size.earned, 0);
    assert.equal(size.byteLength, 10585);
    assert.match(size.detail, /10,585 bytes within the 100,000 byte budget/);
    assert.equal(result.report.checks.find((item) => item.id === "llms_txt").pass, true);
    assert.match(result.report.badge, /^\[!\[Agent Wire Score\]\(https:\/\/neomorphic\.io\/api\/lab\/v1\/badge\.svg\?url=/);
    assert.match(result.report.links.diagnose, /https:\/\/samedaydesk\.com\/api\/wire-repair\/diagnose\?url=/);
    assert.equal(JSON.stringify(result.report).includes("\u2014"), false);
  } finally {
    await site.close();
  }
});

test("an llms.txt of exactly 100,000 bytes passes", async () => {
  const site = await listen(llmsSized(100000, { "content-length": "100000" }));
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(result.report);
    assert.equal(result.report.score, 100);
    assert.equal(result.report.grade, "A");
    assert.equal(size.pass, true);
    assert.equal(size.byteLength, 100000);
    assert.equal(result.report.failingChecks.includes("llms_txt_oversized"), false);
    assert.equal(result.report.checks.find((item) => item.id === "llms_txt").earned, 15);
  } finally {
    await site.close();
  }
});

test("an llms.txt over 100,000 bytes is flagged and deducts 15 points", async () => {
  const site = await listen(llmsSized(135734, { "content-length": "135734" }));
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(result.report);
    const presence = result.report.checks.find((item) => item.id === "llms_txt");
    assert.equal(result.code, 0);
    assert.equal(result.report.score, 85);
    assert.equal(result.report.grade, "B");
    assert.deepEqual(result.report.failingChecks, ["llms_txt_oversized"]);
    assert.equal(presence.pass, true);
    assert.equal(presence.earned, 15);
    assert.equal(size.pass, false);
    assert.equal(size.earned, -15);
    assert.equal(size.byteLength, 135734);
    assert.match(size.detail, /context-bloat: 135,734 bytes > 100,000 byte budget/);
    assert.match(size.detail, /Remove at least 35,734 bytes/);
    assert.match(size.detail, /compact index.*llms-full\.txt/);
    assert.match(size.detail, /Rerun Wire Check for free.*at most 100,000 bytes/);
    assert.match(size.detail, /confirm scope/);
    assert.doesNotMatch(size.detail, /offer=|agent_front_door|agent_workflow/);
    assert.equal(result.report.links.diagnose, "");
    assert.equal(size.detail.includes("249"), false);
    assert.equal(size.detail.includes("USD"), false);
    assert.equal(size.detail.includes("\u2014"), false);
    assert.match(result.report.badge, /badge\.svg\?url=/);
  } finally {
    await site.close();
  }
});

test("a size failure offers a free diagnosis of just the public origin", async () => {
  const url = "https://docs.example.com:8443/private/item?draft=yes#preview";
  const reads = [];
  const { report } = await run({
    url, checkBots: false, stepSummary: false, env: {},
    resolve: async () => [{ address: "8.8.8.8", family: 4 }],
    requestImpl: async (target) => {
      reads.push(target.hostname);
      if (target.pathname === "/llms.txt") return { status: 200, body: "é".repeat(67867) };
      if (target.pathname.endsWith("ai-catalog.json")) return { status: 404 };
      return json({ name: "Fixture" });
    },
  });
  assert.deepEqual(reads, Array(6).fill("docs.example.com"));
  assert.deepEqual(report.failingChecks, ["llms_txt_oversized", "ai_catalog"]);
  const summary = renderSummary(report);
  for (const link of Object.values(report.links)) {
    assert.deepEqual([...new URL(link).searchParams], [["url", "https://docs.example.com:8443/"]]);
    assert.ok(summary.includes(`](${link})`));
  }
  assert.equal(new URL(report.links.diagnose).pathname, "/api/wire-repair/diagnose");
  assert.match(summary, /free diagnosis.*public site root.*SameDayDesk/);
  assert.match(summary, /other failures separately/);
  assert.ok(report.badge.includes(encodeURIComponent(report.url)));
});

test("a chunked llms.txt of 135,734 bytes is counted without Content-Length", async () => {
  const payload = Buffer.alloc(135734, 0x61);
  const site = await listen((req, res, url) => {
    if (url.pathname !== "/llms.txt") {
      aGrade(req, res, url);
      return;
    }
    res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
    res.write(payload.subarray(0, 60000));
    res.write(payload.subarray(60000));
    res.end();
  });
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(result.report);
    assert.equal(size.byteLength, 135734);
    assert.equal(size.pass, false);
    assert.equal(result.report.score, 85);
    assert.match(size.detail, /135,734 bytes > 100,000 byte budget/);
  } finally {
    await site.close();
  }
});

test("Content-Length above the read cap still reports the declared llms.txt size", async () => {
  const declared = 400000;
  const site = await listen((req, res, url) => {
    if (url.pathname !== "/llms.txt") {
      aGrade(req, res, url);
      return;
    }
    res.on("error", () => {});
    req.on("aborted", () => {});
    res.writeHead(200, {
      "content-type": "text/plain; charset=utf-8",
      "content-length": String(declared),
    });
    const chunk = Buffer.alloc(16384, 0x62);
    let sent = 0;
    const write = () => {
      if (res.destroyed || res.writableEnded) return;
      while (sent < declared) {
        const size = Math.min(chunk.length, declared - sent);
        const ok = res.write(size === chunk.length ? chunk : chunk.subarray(0, size));
        sent += size;
        if (!ok) {
          res.once("drain", write);
          return;
        }
      }
      if (!res.destroyed) res.end();
    };
    write();
  });
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(result.report);
    assert.equal(size.byteLength, declared);
    assert.equal(size.pass, false);
    assert.equal(result.report.score, 85);
    assert.match(size.detail, /Content-Length declares 400,000 bytes > 100,000 byte budget/);
  } finally {
    await site.close();
  }
});

test("a capped chunked llms.txt gives a lower bound, not a full size", async () => {
  const site = await listen((req, res, url) => {
    if (url.pathname !== "/llms.txt") return aGrade(req, res, url);
    res.writeHead(200, { "content-type": "text/plain" });
    res.write(Buffer.alloc(262144, 0x61));
    res.end(Buffer.alloc(131072, 0x62));
  });
  try {
    const { report } = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(report);
    assert.equal(size.earned, -15);
    assert.ok(size.byteLength >= 262144 && size.byteLength < 393216);
    assert.match(size.detail, /at least [0-9,]+ bytes > 100,000/);
    assert.match(size.detail, /incomplete/i);
  } finally {
    await site.close();
  }
});

test("a stalled GET keeps only observed size evidence and earns no presence points", async () => {
  let mode = "large";
  const site = await listen((req, res, url) => {
    if (mode === "other") {
      if (url.pathname === "/") return res.write("partial page");
      if (url.pathname.endsWith("ai-catalog.json")) return res.write('{"name":"valid"}');
    }
    if (url.pathname !== "/llms.txt" || mode === "other" || mode === "fixed") {
      return aGrade(req, res, url);
    }
    if (mode === "silent") return;
    res.writeHead(200, { "content-length": 200000 });
    res.write(Buffer.alloc(mode === "large" ? 135734 : 100000, 0x61));
  });
  const probe = async () => (await run({
    url: site.url, allowLoopback: true, timeoutMs: 250, checkBots: false, stepSummary: false,
  })).report;
  try {
    const large = await probe();
    assert.deepEqual(large.failingChecks, ["llms_txt", "llms_txt_oversized"]);
    assert.equal(large.score, 70);
    assert.equal(sizeCheck(large).byteLength, 135734);
    assert.match(sizeCheck(large).detail, /at least 135,734 bytes.*Remove at least 35,734 bytes/);
    assert.match(renderSummary(large), /HTTP 200, read timed out/);
    mode = "short";
    const short = await probe();
    assert.equal(short.score, 85);
    assert.equal(sizeCheck(short).byteLength, 100000);
    assert.equal(sizeCheck(short).skipped, true);
    mode = "silent";
    const silent = await probe();
    assert.equal(silent.score, 85);
    assert.equal(sizeCheck(silent).skipped, true);
    assert.equal(sizeCheck(silent).byteLength, undefined);
    assert.match(renderSummary(silent), /Timed out before HTTP status/);
    mode = "other";
    assert.deepEqual((await probe()).failingChecks, ["unreachable", "ai_catalog"]);
    mode = "fixed";
    assert.equal((await probe()).score, 100);
  } finally {
    await site.close();
  }
});

test("a missing llms.txt stays on the existing check", async () => {
  const site = await listen((req, res, url) => {
    if (url.pathname === "/llms.txt") {
      res.writeHead(404, { "content-type": "text/plain; charset=utf-8" });
      res.end("missing");
      return;
    }
    aGrade(req, res, url);
  });
  try {
    const result = await run({ url: site.url, allowLoopback: true, checkBots: false, stepSummary: false });
    const size = sizeCheck(result.report);
    const presence = result.report.checks.find((item) => item.id === "llms_txt");
    assert.equal(result.report.score, 85);
    assert.equal(result.report.grade, "B");
    assert.equal(presence.pass, false);
    assert.equal(presence.earned, 0);
    assert.equal(size.pass, true);
    assert.equal(size.earned, 0);
    assert.equal(Object.hasOwn(size, "byteLength"), false);
    assert.deepEqual(result.report.failingChecks, ["llms_txt"]);
    assert.match(size.detail, /100,000 byte budget applies to HTTP 200/);
  } finally {
    await site.close();
  }
});

test("mapped and documentation addresses stay blocked", () => {
  assert.equal(assessAddress("::ffff:10.0.0.1").reason, "rfc1918");
  assert.equal(assessAddress("::ffff:169.254.169.254").reason, "link_local");
  assert.equal(assessAddress("2001:db8::1").reason, "documentation");
  assert.equal(assessAddress("8.8.8.8").blocked, false);
});

test("the action stays dependency free and the quickstarts wire both servers", () => {
  const files = [
    "actions/wire-check/run.mjs",
    "actions/wire-check/action.yml",
    "actions/wire-check/README.md",
    "actions/wire-check/test/run.test.mjs",
    ".github/workflows/wire-check-action.yml",
    "README.md",
    "examples/quickstarts/README.md",
    "examples/quickstarts/cursor.mcp.json",
    "examples/quickstarts/claude-desktop.json",
    "examples/quickstarts/windsurf.mcp.json",
    "examples/quickstarts/claude-code.mcp.json",
    "examples/quickstarts/openai-agents.ts",
    "examples/quickstarts/openai-agents.py",
    "examples/quickstarts/langchain.py",
  ];
  for (const relative of files) {
    const text = readFileSync(path.join(root, relative), "utf8");
    assert.equal(text.includes("\u2014"), false, relative);
    if (!relative.endsWith("run.test.mjs")) assert.equal(text.includes("og1"), false, relative);
  }
  const source = readFileSync(runPath, "utf8");
  const imports = [...source.matchAll(/from\s+["']([^"']+)["']/g)].map((match) => match[1]);
  assert.equal(imports.length > 0, true);
  assert.equal(imports.every((item) => item.startsWith("node:")), true);

  for (const relative of ["examples/quickstarts/cursor.mcp.json", "examples/quickstarts/claude-desktop.json", "examples/quickstarts/windsurf.mcp.json", "examples/quickstarts/claude-code.mcp.json"]) {
    const config = JSON.parse(readFileSync(path.join(root, relative), "utf8"));
    const servers = Object.values(config.mcpServers);
    const remote = JSON.stringify(servers);
    assert.equal(remote.includes("https://agents.samedaydesk.com/mcp"), true, relative);
    assert.equal(remote.includes("@neomorphic/x402-mcp-bridge"), true, relative);
    assert.equal(remote.includes("3tool"), true, relative);
  }
});
