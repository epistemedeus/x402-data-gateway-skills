import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildServerCard, cardResponse, catalogResponse, publicUrls, safeVersion } from "./card.mjs";
import { buildFallbackTool } from "./fallback-tool.mjs";
import { extractTools, parseDocument } from "./openapi.mjs";
import { publicPayment } from "./payment.mjs";
import { renderSkill } from "./skill.mjs";
import { classifyUrl } from "./ssrf.mjs";
import { emitCloudflare } from "./targets/cloudflare-worker.mjs";
import { emitNode } from "./targets/node.mjs";
import { emitVercel } from "./targets/vercel.mjs";
import { PACKAGE_VERSION, canonicalJson, cleanText, forbiddenKeys, sha256 } from "./text.mjs";

const NAME = /^[a-zA-Z0-9.-]+\/[a-zA-Z0-9._-]+$/;

function identifier(host, name) {
  const slug = name
    .split("/")
    .pop()
    .toLowerCase()
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/^-|-$/g, "") || "action";
  return `urn:air:${host}:mcp:${slug}`;
}

export function convertOpenApi(text, options = {}) {
  const source = String(text);
  const parsed = parseDocument(source);
  const doc = parsed.document;
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) {
    throw new Error("OpenAPI document is an object.");
  }
  const urls = publicUrls(options.publicUrl || "https://example.com/mcp");
  const name = options.name || "io.neomorphic/gpt-action";
  if (!NAME.test(name) || name.length < 3 || name.length > 200) {
    throw new Error("Server name is reverse-DNS.");
  }
  const extracted = extractTools(doc, { baseUrl: options.baseUrl });
  let tools = extracted.tools;
  let warnings = extracted.warnings;
  if (options.fallbackTool === true && tools.length === 0) {
    tools = [buildFallbackTool(doc)];
    warnings = warnings.filter((item) => item.code !== "zero-tools-skills-only-risk");
  }
  const payment = publicPayment(options);
  let conformance = null;
  if (options.conformanceReceipt) {
    const kind = classifyUrl(options.conformanceReceipt);
    if (kind.blocked || kind.allowCall !== true) {
      throw new Error("Conformance receipt URL is a public HTTPS URL.");
    }
    conformance = { receiptUrl: new URL(options.conformanceReceipt).toString(), sellerPull: true };
  }
  const info = doc.info && typeof doc.info === "object" ? doc.info : {};
  const manifest = {
    generator: "gpt-action-to-mcp",
    generatorVersion: PACKAGE_VERSION,
    parser: parsed.parser,
    name,
    version: safeVersion(options.version || info.version),
    title: cleanText(options.title || info.title || "OpenAPI action", 100) || "OpenAPI action",
    description: cleanText(info.description || "", 300),
    publicUrl: urls.publicUrl,
    serverCardUrl: urls.serverCardUrl,
    catalogUrl: urls.catalogUrl,
    identifier: identifier(urls.host, name),
    sourceSha256: sha256(source),
    declaredServers: extracted.declaredServers,
    callServer: extracted.callServer,
    tools,
    rejections: extracted.rejections,
    warnings,
    authProxyPlan: extracted.authProxyPlan,
    payment,
    conformance,
    protocols: ["2025-11-25", "2025-06-18", "2025-03-26"],
  };
  const stored = forbiddenKeys({
    declaredServers: manifest.declaredServers,
    tools: manifest.tools.map((tool) => ({
      name: tool.name,
      annotations: tool.annotations,
    })),
    payment: manifest.payment,
    conformance: manifest.conformance,
    warnings: manifest.warnings,
    authProxyPlan: manifest.authProxyPlan,
  });
  if (stored.length) throw new Error("Generated record kept a forbidden field.");
  const manifestJson = canonicalJson(manifest);
  const card = cardResponse(manifest);
  const catalog = catalogResponse(manifest);
  const skill = renderSkill({
    ...manifest,
    manifestSha256: sha256(manifestJson),
    cardSha256: card.sha256,
  });
  return {
    manifest,
    manifestJson,
    card: buildServerCard(manifest),
    cardJson: card.body,
    catalogJson: catalog.body,
    cardEtag: card.etag,
    catalogEtag: catalog.etag,
    skill,
    skillSha256: sha256(skill),
  };
}

const TARGETS = new Set(["node", "cloudflare-worker", "vercel"]);

export function resolveTargets(value) {
  if (value === undefined || value === null || value === "" || value === "node" || value === true) return ["node"];
  const raw = Array.isArray(value) ? value : String(value).split(",");
  const items = raw.map((item) => String(item).trim()).filter(Boolean);
  if (items.includes("all")) return ["node", "cloudflare-worker", "vercel"];
  for (const item of items) {
    if (!TARGETS.has(item)) throw new Error("Target is node, cloudflare-worker, vercel, or all.");
  }
  return [...new Set(items)];
}

export function writeBundle(dir, bundle, options = {}) {
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "manifest.json"), bundle.manifestJson);
  writeFileSync(join(dir, "server-card.json"), bundle.cardJson);
  writeFileSync(join(dir, "ai-catalog.json"), bundle.catalogJson);
  writeFileSync(join(dir, "SKILL.md"), bundle.skill);
  writeFileSync(join(dir, "skill.sha256"), `${bundle.skillSha256}\n`);
  const targets = resolveTargets(options.target === undefined ? "node" : options.target);
  if (targets.includes("node")) emitNode(dir, bundle);
  if (targets.includes("cloudflare-worker")) emitCloudflare(dir, bundle);
  if (targets.includes("vercel")) emitVercel(dir, bundle);
}
