import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { renderEdgeModule } from "./cloudflare-worker.mjs";

const VERCEL = {
  rewrites: [
    { source: "/mcp", destination: "/api/mcp" },
    { source: "/mcp/server-card", destination: "/api/mcp" },
    { source: "/.well-known/ai-catalog.json", destination: "/api/mcp" },
    { source: "/.well-known/mcp/server-card.json", destination: "/api/mcp" },
  ],
};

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
  writeFileSync(join(root, "vercel.json"), `${JSON.stringify(VERCEL, null, 2)}\n`);
  return root;
}
