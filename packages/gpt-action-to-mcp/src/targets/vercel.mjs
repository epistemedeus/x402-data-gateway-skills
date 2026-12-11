import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { renderEdgeModule } from "./cloudflare-worker.mjs";

export function vercelConfig(bundle) {
  const mcpPath = new URL(bundle.manifest.publicUrl).pathname || "/mcp";
  const cardPath = new URL(bundle.manifest.serverCardUrl).pathname;
  const sources = [mcpPath, cardPath, "/.well-known/ai-catalog.json", "/.well-known/mcp/server-card.json"];
  const unique = [];
  for (const source of sources) {
    if (source && !unique.includes(source)) unique.push(source);
  }
  return { rewrites: unique.map((source) => ({ source, destination: "/api/mcp" })) };
}

export function emitVercel(dir, bundle) {
  const root = join(dir, "vercel");
  mkdirSync(join(root, "api"), { recursive: true });
  const source = renderEdgeModule(bundle, `export default {
  async fetch(request) {
    return handleRequest(request, process.env, MANIFEST, ASSETS);
  },
};
`);
  writeFileSync(join(root, "api", "mcp.mjs"), source);
  writeFileSync(join(root, "vercel.json"), `${JSON.stringify(vercelConfig(bundle), null, 2)}\n`);
  return root;
}
