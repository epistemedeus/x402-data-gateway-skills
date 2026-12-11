import { classifyUrl } from "./ssrf.mjs";
import { asciiLabel, canonicalJson, sha256 } from "./text.mjs";

export const CARD_DESCRIPTION = "Streamable HTTP tools converted from an OpenAPI action document.";
export const CARD_SCHEMA = "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json";
export const PROTOCOLS = Object.freeze(["2025-11-25", "2025-06-18", "2025-03-26"]);

export function safeVersion(value) {
  if (typeof value !== "string") return "0.1.0";
  const text = value.trim();
  if (!/^[0-9][0-9A-Za-z.+-]{0,30}$/.test(text)) return "0.1.0";
  if (/[xX*^~]/.test(text)) return "0.1.0";
  return text;
}

export function publicUrls(publicUrl) {
  const kind = classifyUrl(publicUrl);
  if (kind.blocked || kind.allowCall !== true) {
    throw new Error("Public URL is an HTTPS origin.");
  }
  const url = new URL(publicUrl);
  url.hash = "";
  url.search = "";
  const base = url.toString().replace(/\/$/, "");
  const card = new URL(url.toString());
  const path = card.pathname.replace(/\/$/, "");
  card.pathname = `${path}/server-card`;
  const catalog = new URL(url.toString());
  catalog.pathname = "/.well-known/ai-catalog.json";
  const host = url.hostname;
  return { publicUrl: base, serverCardUrl: card.toString(), catalogUrl: catalog.toString(), host };
}

export function buildServerCard(manifest) {
  const card = {
    $schema: CARD_SCHEMA,
    name: manifest.name,
    version: manifest.version,
    description: CARD_DESCRIPTION,
    title: asciiLabel(manifest.title, 100, "OpenAPI action"),
    remotes: [
      {
        type: "streamable-http",
        url: manifest.publicUrl,
        supportedProtocolVersions: [...PROTOCOLS],
      },
    ],
  };
  if (manifest.conformance) {
    card._meta = {
      "io.neomorphic/conformance-receipt": {
        receiptUrl: manifest.conformance.receiptUrl,
        sellerPull: true,
      },
    };
  }
  return card;
}

export function buildCatalog(manifest) {
  return {
    specVersion: "1.0",
    entries: [
      {
        identifier: manifest.identifier,
        type: "application/mcp-server-card+json",
        url: manifest.serverCardUrl,
      },
    ],
  };
}

export function etag(body) {
  return `"${sha256(body)}"`;
}

export function cardResponse(manifest) {
  const body = canonicalJson(buildServerCard(manifest));
  return { body, etag: etag(body), sha256: sha256(body) };
}

export function catalogResponse(manifest) {
  const body = canonicalJson(buildCatalog(manifest));
  return { body, etag: etag(body) };
}
