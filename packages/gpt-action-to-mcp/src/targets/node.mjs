import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { bundleSources, jsLiteral } from "./bundle.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = join(HERE, "..");

const NODE_FILES = [
  join(SRC, "text.mjs"),
  join(SRC, "ssrf.mjs"),
  join(SRC, "baggage.mjs"),
  join(SRC, "payment.mjs"),
  join(SRC, "card.mjs"),
  join(SRC, "auth-proxy.mjs"),
  join(SRC, "upstream.mjs"),
  join(SRC, "server.mjs"),
];

export function emitNode(dir, bundle) {
  const root = join(dir, "node");
  mkdirSync(root, { recursive: true });
  const runtime = bundleSources(NODE_FILES);
  const source = `import { pathToFileURL } from "node:url";
${runtime}
const MANIFEST = JSON.parse(${jsLiteral(JSON.stringify(bundle.manifest))});

export async function boot(options = {}) {
  const payTo = options.payTo !== undefined ? options.payTo : (process.env.GPT_ACTION_PAY_TO || "");
  const server = createMcpServer(MANIFEST, {
    legacyCard: true,
    payTo,
    verifyPayment: options.verifyPayment,
    transport: options.transport,
    lookup: options.lookup,
    allowHttp: options.allowHttp === true,
    env: options.env || process.env,
  });
  const host = options.host || process.env.HOST || "127.0.0.1";
  const port = Number(options.port ?? process.env.PORT ?? 0);
  const address = await listen(server, host, port);
  return { server, address };
}

const entry = process.argv[1] ? pathToFileURL(process.argv[1]).href : "";
if (entry === import.meta.url) {
  const booted = await boot();
  console.log("listening http://127.0.0.1:" + booted.address.port);
}
`;
  writeFileSync(join(root, "server.mjs"), source);
  return root;
}
