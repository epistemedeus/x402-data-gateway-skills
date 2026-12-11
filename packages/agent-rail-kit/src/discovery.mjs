// SEP-2127 discovery documents. Catalog specVersion is 0.9. Server cards omit specVersion.

export class RailConfigError extends Error {
  constructor(code) {
    super(code);
    this.name = "RailConfigError";
    this.code = code;
  }
}

export const CATALOG_SPEC_VERSION = "0.9";
export const CARD_MEDIA = "application/mcp-server-card+json";
export const CATALOG_MEDIA = "application/ai-catalog+json";

function requiredString(value, code, max = 200) {
  if (typeof value !== "string") throw new RailConfigError(code);
  const text = value.trim();
  if (text.length === 0 || text.length > max) throw new RailConfigError(code);
  return text;
}

function locator(entry) {
  const hasUrl = Object.prototype.hasOwnProperty.call(entry, "url") && entry.url != null;
  const hasData = Object.prototype.hasOwnProperty.call(entry, "data") && entry.data != null;
  if (hasUrl === hasData) throw new RailConfigError("catalog_entry_locator");
  if (hasUrl) {
    let url;
    try {
      url = new URL(entry.url);
    } catch {
      throw new RailConfigError("catalog_entry_locator");
    }
    if (url.protocol !== "https:") throw new RailConfigError("catalog_entry_locator");
    return { url: url.toString() };
  }
  return { data: entry.data };
}

function catalogEntry(entry) {
  if (entry == null || typeof entry !== "object" || Array.isArray(entry)) {
    throw new RailConfigError("catalog_entry");
  }
  if (Object.prototype.hasOwnProperty.call(entry, "specVersion")) {
    throw new RailConfigError("catalog_entry_spec_version");
  }
  const identifier = requiredString(entry.identifier, "catalog_entry", 240);
  const type = requiredString(entry.type, "catalog_entry", 120);
  return { identifier, type, ...locator(entry) };
}

export function buildDiscoveryDocuments(config = {}) {
  if (config.specVersion != null && config.specVersion !== CATALOG_SPEC_VERSION) {
    throw new RailConfigError("catalog_spec_version");
  }
  if (config.serverCard && Object.prototype.hasOwnProperty.call(config.serverCard, "specVersion")) {
    throw new RailConfigError("server_card_spec_version");
  }
  let originUrl;
  try {
    originUrl = new URL(config.origin);
  } catch {
    throw new RailConfigError("origin");
  }
  if (originUrl.protocol !== "https:" || originUrl.username || originUrl.password) {
    throw new RailConfigError("origin");
  }
  const origin = originUrl.origin;
  const hostname = originUrl.hostname;
  const displayName = requiredString(config.displayName || config.host?.displayName, "display_name", 120);
  if (config.host != null && requiredString(config.host.displayName, "display_name", 120) !== displayName) {
    throw new RailConfigError("display_name");
  }
  const serverName = requiredString(config.serverName || hostname.replaceAll(".", "-"), "server_name", 80);
  const description = requiredString(config.description || "Paid agent API.", "description", 400);
  const entries = Array.isArray(config.entries)
    ? config.entries.map(catalogEntry)
    : [catalogEntry({
      identifier: `urn:air:${hostname}:mcp:${serverName}`,
      type: CARD_MEDIA,
      url: `${origin}/mcp/server-card`,
    })];
  if (entries.length === 0) throw new RailConfigError("catalog_entry");
  const catalog = {
    specVersion: CATALOG_SPEC_VERSION,
    host: { displayName },
    entries,
  };
  const serverCard = {
    $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
    name: serverName,
    version: "0.1.0",
    title: displayName,
    description,
    websiteUrl: `${origin}/`,
    remotes: [{ type: "streamable-http", url: `${origin}/mcp` }],
  };
  if (Object.prototype.hasOwnProperty.call(serverCard, "specVersion")) {
    throw new RailConfigError("server_card_spec_version");
  }
  const registrations = config.registrations == null ? [] : config.registrations;
  if (!Array.isArray(registrations)) throw new RailConfigError("registrations");
  const registration = {
    type: "https://eips.ethereum.org/EIPS/eip-8004#registration-v1",
    name: serverName,
    description,
    services: [
      { name: "MCP", endpoint: `${origin}/mcp`, version: "2025-06-18" },
      { name: "A2A", endpoint: `${origin}/.well-known/agent-card.json`, version: "0.3.0" },
      { name: "web", endpoint: `${origin}/` },
    ],
    registrations,
    supportedTrust: [],
  };
  const agentCard = {
    name: displayName,
    description,
    url: `${origin}/`,
    version: "0.1.0",
    protocolVersion: "0.3.0",
    capabilities: {
      streaming: false,
      pushNotifications: false,
      stateTransitionHistory: false,
    },
    defaultInputModes: ["text/plain", "application/json"],
    defaultOutputModes: ["application/json"],
    skills: [{
      id: "paid-route",
      name: "Paid route",
      description: "Return the paid response after the rail accepts payment.",
      tags: ["payment"],
      inputModes: ["text/plain", "application/json"],
      outputModes: ["application/json"],
    }],
  };
  const cardBody = JSON.stringify(serverCard);
  return {
    origin,
    hostname,
    displayName,
    serverName,
    description,
    catalog: { path: "/.well-known/ai-catalog.json", media: CATALOG_MEDIA, body: JSON.stringify(catalog) },
    serverCard: { path: "/mcp/server-card", media: CARD_MEDIA, body: cardBody },
    serverCardLegacy: { path: "/.well-known/mcp/server-card.json", media: CARD_MEDIA, body: cardBody },
    registration: {
      path: "/.well-known/agent-registration.json",
      media: "application/json",
      body: JSON.stringify(registration),
    },
    agentCard: {
      path: "/.well-known/agent-card.json",
      media: "application/json",
      body: JSON.stringify(agentCard),
    },
  };
}
