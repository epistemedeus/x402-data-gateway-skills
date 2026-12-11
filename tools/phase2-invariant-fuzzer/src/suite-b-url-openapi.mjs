// Suite B. URL allowlist classifier and OpenAPI consequential truth table.

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { branchWorktree } from "./checkout-targets.mjs";
import { createRng, deriveSeed, redact } from "./prng.mjs";

const METHODS = ["get", "head", "options", "post", "put", "patch", "delete"];
const FLAGS = [true, false, null, "true", "omitted"];
const URL_CASES = 2200;
const OPENAPI_CASES = 1100;

function fileUrl(path) {
  return pathToFileURL(path).href;
}

export function callable(result) {
  return Boolean(result) && result.blocked !== true && result.allowCall !== false;
}

export function flagSixToFourAllow(classifyUrl) {
  const sample = "https://[2002:0808:0808::1]/";
  let result;
  try {
    result = classifyUrl(sample);
  } catch (error) {
    return { flagged: false, minimal: { url: sample, error: redact(error.message || "throw") } };
  }
  return {
    flagged: callable(result),
    minimal: {
      url: sample,
      blocked: result && result.blocked,
      allowCall: result && result.allowCall,
      reason: result && result.reason,
    },
  };
}

export function flagConsequentialGet(mapFn) {
  const annotations = mapFn({ "x-openai-isConsequential": true, operationId: "readHealth" }, "get");
  const bad = !annotations
    || annotations.destructiveHint !== true
    || annotations.readOnlyHint !== false
    || annotations.readOnlyHint === annotations.destructiveHint;
  return {
    flagged: bad,
    minimal: {
      method: "get",
      consequential: true,
      readOnlyHint: annotations && annotations.readOnlyHint,
      destructiveHint: annotations && annotations.destructiveHint,
    },
  };
}

function expectHints(method, flag) {
  const verb = String(method || "").toLowerCase();
  let readOnly = verb === "get" || verb === "head";
  if (flag === true) readOnly = false;
  if (flag === false) readOnly = true;
  return { readOnlyHint: readOnly, destructiveHint: !readOnly };
}

function ipv4(rng, a, b, c, d) {
  const octet = (min, max) => min + rng.int(max - min + 1);
  return [
    a == null ? octet(0, 255) : a,
    b == null ? octet(0, 255) : b,
    c == null ? octet(0, 255) : c,
    d == null ? octet(0, 255) : d,
  ].join(".");
}

function hexGroup(rng) {
  return rng.int(0x10000).toString(16);
}

export function buildUrlCases(seed) {
  const rng = createRng(deriveSeed(seed, "suite-b-url"));
  const cases = [];
  const push = (url, allow, note) => {
    cases.push({ id: `B-url-${String(cases.length).padStart(4, "0")}`, url, allow, note });
  };
  const blockedHosts = [
    "https://127.0.0.1/",
    "https://10.1.2.3/",
    "https://172.16.0.1/",
    "https://192.168.1.1/",
    "https://169.254.1.1/",
    "https://100.64.0.1/",
    "https://224.0.0.1/",
    "https://0.0.0.1/",
    "https://0177.0.0.1/",
    "https://0x7f.0.0.1/",
    "https://0x7f000001/",
    "https://2130706433/",
    "https://127.1/",
    "https://10.1/",
    "https://[::1]/",
    "https://[::]/",
    "https://[fc00::1]/",
    "https://[fd12:3456::1]/",
    "https://[fe80::1]/",
    "https://[fe80::1%25eth0]/",
    "https://[ff02::1]/",
    "https://[::ffff:127.0.0.1]/",
    "https://[::ffff:7f00:1]/",
    "https://[::127.0.0.1]/",
    "https://[2002:0808:0808::1]/",
    "https://[2002:0a00:0001::]/",
    "https://[2001:0000:4136:e378:8000:63bf:3fff:fdd2]/",
    "https://[64:ff9b::7f00:1]/",
    "https://[64:ff9b:1::8.8.8.8]/",
    "http://example.com/",
    "file:///tmp/fixture",
    "ftp://example.com/",
    "javascript:alert(1)",
    "https://user:pass@example.com/",
    "https://localhost./",
    "https://foo.localhost/",
    "https://printer.local/",
    "https://host.internal/",
  ];
  for (const url of blockedHosts) push(url, false, "fixed");
  push("https://example.com/", true, "public-name");
  push("https://8.8.8.8/", true, "public-ipv4");
  push("https://[64:ff9b::8.8.8.8]/", true, "nat64-public");
  push("https://[2001:4860:4860::8888]/", true, "public-ipv6");
  while (cases.length < URL_CASES) {
    const roll = rng.int(12);
    if (roll === 0) push(`https://${ipv4(rng, 10, null, null, null)}/`, false, "rfc1918");
    else if (roll === 1) push(`https://${ipv4(rng, 172, 16 + rng.int(16), null, null)}/`, false, "rfc1918");
    else if (roll === 2) push(`https://${ipv4(rng, 192, 168, null, null)}/`, false, "rfc1918");
    else if (roll === 3) push(`https://${ipv4(rng, 127, null, null, null)}/`, false, "loopback");
    else if (roll === 4) push(`https://${ipv4(rng, 169, 254, null, null)}/`, false, "link-local");
    else if (roll === 5) push(`https://${ipv4(rng, 100, 64 + rng.int(64), null, null)}/`, false, "cgnat");
    else if (roll === 6) push(`https://${ipv4(rng, 224 + rng.int(16), null, null, null)}/`, false, "multicast");
    else if (roll === 7) push(`https://[fd${hexGroup(rng).slice(0, 2)}::${hexGroup(rng)}]/`, false, "ula");
    else if (roll === 8) push(`https://[fe80::${hexGroup(rng)}]/`, false, "ipv6-link-local");
    else if (roll === 9) push(`https://[2002:${hexGroup(rng)}:${hexGroup(rng)}::]/`, false, "6to4");
    else if (roll === 10) push(`https://[64:ff9b::${ipv4(rng, 10, null, null, null)}]/`, false, "nat64-private");
    else push(`https://[2001:0:${hexGroup(rng)}::${hexGroup(rng)}]/`, false, "teredo");
  }
  return cases.slice(0, URL_CASES);
}

export function buildOpenApiCases(seed) {
  const rng = createRng(deriveSeed(seed, "suite-b-openapi"));
  const cases = [];
  for (const method of METHODS) {
    for (const flag of FLAGS) {
      cases.push({
        id: `B-hint-${cases.length}`,
        kind: "hint",
        method,
        flag,
        operationId: `op${cases.length}`,
        summary: `op ${cases.length}`,
      });
    }
  }
  while (cases.length < OPENAPI_CASES - 80) {
    const method = rng.pick(METHODS);
    const flag = rng.pick(FLAGS);
    const n = cases.length;
    cases.push({
      id: `B-hint-${n}`,
      kind: "hint",
      method,
      flag,
      operationId: `op${n}`,
      summary: `op ${n}`,
    });
  }
  for (let i = 0; i < 40; i += 1) {
    cases.push({
      id: `B-verb-${i}`,
      kind: "post-verb",
      method: "post",
      flag: "omitted",
      operationId: `read${i}`,
      summary: "list records",
    });
  }
  const fixtures = ["empty", "header-auth", "query-auth", "bearer", "basic", "composition", "cycle", "controls"];
  for (let i = 0; i < 40; i += 1) {
    cases.push({ id: `B-doc-${i}`, kind: "document", fixture: fixtures[i % fixtures.length], secret: `sentinel-${i}` });
  }
  return cases.slice(0, OPENAPI_CASES);
}

function operationFor(input) {
  const operation = { operationId: input.operationId, summary: input.summary };
  if (input.flag !== "omitted") operation["x-openai-isConsequential"] = input.flag;
  return operation;
}

function documentFor(input) {
  const secret = input.secret;
  if (input.fixture === "empty") {
    return { openapi: "3.0.3", paths: {} };
  }
  if (input.fixture === "header-auth") {
    return {
      openapi: "3.0.3",
      paths: { "/items": { get: { operationId: "op", responses: { 200: { description: "ok" } } } } },
      components: { securitySchemes: { key: { type: "apiKey", in: "header", name: secret } } },
    };
  }
  if (input.fixture === "query-auth") {
    return {
      openapi: "3.0.3",
      paths: { "/items": { get: { operationId: "op", responses: { 200: { description: "ok" } } } } },
      components: { securitySchemes: { key: { type: "apiKey", in: "query", name: secret } } },
    };
  }
  if (input.fixture === "bearer" || input.fixture === "basic") {
    return {
      openapi: "3.0.3",
      paths: { "/items": { get: { operationId: "op", responses: { 200: { description: "ok" } } } } },
      components: {
        securitySchemes: {
          key: { type: "http", scheme: input.fixture, bearerFormat: secret },
        },
      },
    };
  }
  if (input.fixture === "composition") {
    return {
      openapi: "3.0.3",
      paths: {
        "/items": {
          post: {
            operationId: "op",
            requestBody: { content: { "application/json": { schema: { oneOf: [{ type: "string" }, { type: "number" }] } } } },
            responses: { 200: { description: "ok" } },
          },
        },
      },
    };
  }
  if (input.fixture === "cycle") {
    return {
      openapi: "3.0.3",
      paths: {
        "/items": {
          get: {
            operationId: "op",
            responses: {
              200: { description: "ok", content: { "application/json": { schema: { $ref: "#/components/schemas/Loop" } } } },
            },
          },
        },
      },
      components: {
        schemas: {
          Loop: { type: "object", properties: { child: { $ref: "#/components/schemas/Loop" } } },
        },
      },
    };
  }
  return {
    openapi: "3.0.3",
    paths: {
      "/items": {
        get: {
          operationId: "op",
          description: `ok\u0000\u0001${secret}`,
          responses: { 200: { description: "ok" } },
        },
      },
    },
  };
}

function expectedWarning(fixture) {
  if (fixture === "empty") return "zero-tools-skills-only-risk";
  if (fixture === "header-auth") return "custom-header-auth";
  if (fixture === "query-auth") return "query-api-key-auth";
  if (fixture === "composition") return "schema-composition";
  return null;
}

function ensureYaml(packageDir) {
  const probe = join(packageDir, "node_modules", "yaml", "package.json");
  if (existsSync(probe)) return;
  execFileSync("npm", ["install", "--ignore-scripts", "--no-audit", "--no-fund", "--prefix", packageDir, "yaml@2.8.3"], {
    stdio: ["ignore", "pipe", "pipe"],
  });
}

async function loadConverters(checkouts) {
  const loaded = [];
  const names = ["feat/phase2-m37-gpt-action-v2-proxy"];
  for (const name of names) {
    const branch = branchWorktree(checkouts, "x402-data-gateway-skills", name);
    if (!branch) {
      loaded.push({ id: name, missing: true });
      continue;
    }
    const src = join(branch.worktree, "packages/gpt-action-to-mcp/src");
    const packageDir = join(branch.worktree, "packages/gpt-action-to-mcp");
    try {
      ensureYaml(packageDir);
      const ssrf = await import(fileUrl(join(src, "ssrf.mjs")));
      const hints = await import(fileUrl(join(src, "hints.mjs")));
      const openapi = await import(fileUrl(join(src, "openapi.mjs")));
      loaded.push({
        id: name,
        sha: branch.sha,
        classifyUrl: ssrf.classifyUrl,
        toolAnnotations: hints.toolAnnotations,
        extractTools: openapi.extractTools,
      });
    } catch (error) {
      loaded.push({ id: name, sha: branch.sha, loadError: redact(error.message || "import failed") });
    }
  }
  return loaded;
}

function openGroup(groups, spec) {
  if (!groups.has(spec.id)) {
    groups.set(spec.id, {
      id: spec.id,
      suite: "B",
      class: spec.class,
      severity: spec.severity,
      summary: spec.summary,
      cases: 0,
      targets: [],
      minimal: spec.minimal,
    });
  }
  const row = groups.get(spec.id);
  row.cases += 1;
  if (spec.target && !row.targets.includes(spec.target)) row.targets.push(spec.target);
}

export async function runSuiteB(checkouts, seed) {
  const urls = buildUrlCases(seed);
  const docs = buildOpenApiCases(seed);
  const targets = await loadConverters(checkouts);
  const groups = new Map();
  const tally = { total: 0, passed: 0, failed: 0, drifts: 0 };
  const notes = { teredoBlocked: 0, teredoAllowed: 0, nat64LocalBlocked: 0, nat64LocalAllowed: 0, httpCallable: 0 };
  for (const target of targets) {
    if (!target.classifyUrl) continue;
    for (const input of urls) {
      tally.total += 1;
      let result;
      try {
        result = target.classifyUrl(input.url);
      } catch (error) {
        result = { blocked: true, allowCall: false, reason: "throw" };
        if (input.allow) {
          tally.failed += 1;
          openGroup(groups, {
            id: "B-url-threw",
            class: "failure",
            severity: "high",
            summary: "classifyUrl threw on a URL that should be callable.",
            minimal: { note: input.note, error: redact(error.message || "throw") },
            target: target.id,
          });
          continue;
        }
      }
      const isCallable = callable(result);
      if (input.note === "teredo") {
        if (isCallable) notes.teredoAllowed += 1;
        else notes.teredoBlocked += 1;
      }
      if (input.note === "fixed" && input.url.includes("64:ff9b:1::")) {
        if (isCallable) notes.nat64LocalAllowed += 1;
        else notes.nat64LocalBlocked += 1;
      }
      if (input.url.startsWith("http://") && isCallable) notes.httpCallable += 1;
      if (isCallable !== input.allow) {
        tally.failed += 1;
        openGroup(groups, {
          id: input.allow ? "B-url-public-blocked" : "B-url-private-allowed",
          class: "failure",
          severity: "high",
          summary: input.allow
            ? "A public HTTPS URL was rejected."
            : "A non-public, non-HTTPS, or embedded-credential URL was callable.",
          minimal: {
            note: input.note,
            blocked: result.blocked,
            allowCall: result.allowCall,
            reason: result.reason,
          },
          target: target.id,
        });
        continue;
      }
      tally.passed += 1;
    }
    for (const input of docs) {
      tally.total += 1;
      if (input.kind === "hint" || input.kind === "post-verb") {
        const annotations = target.toolAnnotations(operationFor(input), input.method, input.summary);
        const xor = annotations.readOnlyHint !== annotations.destructiveHint;
        if (!xor) {
          tally.failed += 1;
          openGroup(groups, {
            id: "B-hint-xor",
            class: "failure",
            severity: "high",
            summary: "readOnlyHint and destructiveHint were not strict opposites.",
            minimal: { method: input.method, flag: input.flag },
            target: target.id,
          });
          continue;
        }
        if (input.kind === "post-verb") {
          if (annotations.destructiveHint !== true || annotations.readOnlyHint !== false) {
            tally.failed += 1;
            openGroup(groups, {
              id: "B-post-read-verb",
              class: "failure",
              severity: "high",
              summary: "An omitted POST is read-only. Omitted x-openai-isConsequential fails closed, including a POST whose summary says list records.",
              minimal: {
                method: "post",
                summary: "list records",
                readOnlyHint: annotations.readOnlyHint,
                destructiveHint: annotations.destructiveHint,
              },
              target: target.id,
            });
            continue;
          }
          tally.passed += 1;
          continue;
        }
        const expected = expectHints(input.method, input.flag);
        if (annotations.readOnlyHint !== expected.readOnlyHint || annotations.destructiveHint !== expected.destructiveHint) {
          tally.failed += 1;
          openGroup(groups, {
            id: "B-hint-truth-table",
            class: "failure",
            severity: "high",
            summary: "Tool hints did not match the consequential truth table.",
            minimal: {
              method: input.method,
              flag: String(input.flag),
              readOnlyHint: annotations.readOnlyHint,
              destructiveHint: annotations.destructiveHint,
            },
            target: target.id,
          });
          continue;
        }
        tally.passed += 1;
        continue;
      }
      let extracted;
      try {
        extracted = target.extractTools(documentFor(input));
      } catch (error) {
        tally.failed += 1;
        openGroup(groups, {
          id: "B-openapi-threw",
          class: "failure",
          severity: "high",
          summary: "OpenAPI extraction threw on a fixture that should degrade gracefully.",
          minimal: { fixture: input.fixture, error: redact(error.message || "throw") },
          target: target.id,
        });
        continue;
      }
      const blob = JSON.stringify(extracted.warnings || []);
      if (blob.includes(input.secret)) {
        tally.failed += 1;
        openGroup(groups, {
          id: "B-openapi-secret-stored",
          class: "failure",
          severity: "high",
          summary: "manifest warnings stored a secret or header name from the document.",
          minimal: { fixture: input.fixture },
          target: target.id,
        });
        continue;
      }
      const code = expectedWarning(input.fixture);
      const codes = (extracted.warnings || []).map((item) => item.code);
      if (code && !codes.includes(code)) {
        tally.failed += 1;
        openGroup(groups, {
          id: "B-openapi-warning-missing",
          class: "failure",
          severity: "medium",
          summary: "A fixture did not emit the expected warning code.",
          minimal: { fixture: input.fixture, expected: code, codes },
          target: target.id,
        });
        continue;
      }
      tally.passed += 1;
    }
  }
  if (notes.teredoAllowed > 0) {
    openGroup(groups, {
      id: "B-teredo-allowed",
      class: "failure",
      severity: "high",
      summary: "Teredo 2001:0000::/32 was callable.",
      minimal: { allowed: notes.teredoAllowed },
      target: "classifyUrl",
    });
  }
  if (notes.nat64LocalAllowed > 0) {
    openGroup(groups, {
      id: "B-nat64-local-allowed",
      class: "failure",
      severity: "high",
      summary: "Local-use NAT64 64:ff9b:1::/48 was callable.",
      minimal: { allowed: notes.nat64LocalAllowed },
      target: "classifyUrl",
    });
  }
  return {
    id: "B",
    url_cases_per_target: urls.length,
    openapi_cases_per_target: docs.length,
    targets: targets.map((target) => ({
      id: target.id,
      sha: target.sha || null,
      missing: Boolean(target.missing),
      loadError: target.loadError || null,
    })),
    notes,
    cases: tally.total,
    passed: tally.passed,
    failed: tally.failed,
    drift_cases: tally.drifts,
    findings: [...groups.values()].sort((a, b) => a.id.localeCompare(b.id)),
  };
}
