import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildCatalog, buildServerCard, cardResponse, publicUrls, safeVersion } from "./card.mjs";
import { extractTools, parseDocument } from "./openapi.mjs";
import { publicPayment } from "./payment.mjs";
import { renderSkill } from "./skill.mjs";
import { classifyUrl } from "./ssrf.mjs";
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
    tools: extracted.tools,
    rejections: extracted.rejections,
    warnings: extracted.warnings,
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
  });
  if (stored.length) throw new Error("Generated record kept a forbidden field.");
  const manifestJson = canonicalJson(manifest);
  const card = cardResponse(manifest);
  const catalog = canonicalJson(buildCatalog(manifest));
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
    catalogJson: catalog,
    skill,
    skillSha256: sha256(skill),
  };
}

export function writeBundle(dir, bundle) {
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "manifest.json"), bundle.manifestJson);
  writeFileSync(join(dir, "server-card.json"), bundle.cardJson);
  writeFileSync(join(dir, "ai-catalog.json"), bundle.catalogJson);
  writeFileSync(join(dir, "SKILL.md"), bundle.skill);
  writeFileSync(join(dir, "skill.sha256"), `${bundle.skillSha256}\n`);
}
