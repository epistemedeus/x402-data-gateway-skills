import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { planEnvNames } from "../auth-proxy.mjs";
import { bundleSources, jsLiteral } from "./bundle.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = join(HERE, "..");

const EDGE_FILES = [
  join(SRC, "ssrf.mjs"),
  join(SRC, "baggage.mjs"),
  join(SRC, "auth-proxy.mjs"),
  join(SRC, "challenge-pure.mjs"),
  join(SRC, "edge-runtime.mjs"),
];

function workerSlug(name) {
  const slug = String(name || "")
    .toLowerCase()
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 48);
  return slug || "gpt-action-mcp";
}

export function renderEdgeModule(bundle, footer) {
  const runtime = bundleSources(EDGE_FILES);
  return `${runtime}
const MANIFEST = JSON.parse(${jsLiteral(JSON.stringify(bundle.manifest))});
const CARD_BODY = ${jsLiteral(bundle.cardJson)};
const CARD_ETAG = ${jsLiteral(bundle.cardEtag)};
const CATALOG_BODY = ${jsLiteral(bundle.catalogJson)};
const CATALOG_ETAG = ${jsLiteral(bundle.catalogEtag)};
const ASSETS = { cardBody: CARD_BODY, cardEtag: CARD_ETAG, catalogBody: CATALOG_BODY, catalogEtag: CATALOG_ETAG };
${footer}
`;
}

function wranglerToml(bundle) {
  const names = planEnvNames(bundle.manifest.authProxyPlan);
  const lines = [
    `name = "${workerSlug(bundle.manifest.name)}"`,
    `main = "worker.mjs"`,
    `compatibility_date = "2026-12-01"`,
    "",
    "# Non-secret settings only. Do not put owner secrets in this file.",
  ];
  if (names.length === 0) lines.push("# This document declares no upstream owner secret.");
  for (const name of names) lines.push(`# wrangler secret put ${name}`);
  if (bundle.manifest.payment?.enabled) lines.push("# wrangler secret put GPT_ACTION_PAY_TO");
  lines.push("", "[vars]", `PUBLIC_URL = ${JSON.stringify(bundle.manifest.publicUrl)}`, "");
  return `${lines.join("\n")}`;
}

function deployDoc(bundle) {
  const names = planEnvNames(bundle.manifest.authProxyPlan);
  const secrets = names.length
    ? names.map((name) => `    wrangler secret put ${name}`).join("\n")
    : "    # No upstream owner secret is required.";
  const pay = bundle.manifest.payment?.enabled ? "\n    wrangler secret put GPT_ACTION_PAY_TO" : "";
  return `# Deploy the worker

1. From this directory, publish the worker.

    wrangler deploy

2. Store each owner secret in the worker environment. The values stay in the platform secret store.

${secrets}${pay}

3. Check discovery and the tool list.

    curl -D - https://<your-host>/mcp/server-card
    curl -D - https://<your-host>/.well-known/ai-catalog.json
    curl -D - https://<your-host>/.well-known/mcp/server-card.json
`;
}

export function emitCloudflare(dir, bundle) {
  const root = join(dir, "cloudflare");
  mkdirSync(root, { recursive: true });
  const source = renderEdgeModule(bundle, `export default {
  async fetch(request, env) {
    return handleRequest(request, env || {}, MANIFEST, ASSETS);
  },
};
`);
  writeFileSync(join(root, "worker.mjs"), source);
  writeFileSync(join(root, "wrangler.toml"), wranglerToml(bundle));
  writeFileSync(join(root, "DEPLOY.md"), deployDoc(bundle));
  return root;
}
