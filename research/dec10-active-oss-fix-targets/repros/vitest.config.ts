import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const here = path.dirname(fileURLToPath(import.meta.url));
const x402Root = process.env.X402_ROOT ?? "/tmp/upstream/x402";
const a2aJsRoot = process.env.A2A_JS_ROOT ?? "/tmp/upstream/a2a-js";

export default defineConfig({
  test: {
    environment: "node",
    include: ["**/*.test.ts"],
    testTimeout: 15000,
  },
  resolve: {
    alias: {
      "@concordium/web-sdk/nodejs": path.join(here, "stubs/concordium-nodejs.ts"),
      "@concordium/web-sdk/transactions": path.join(here, "stubs/concordium-transactions.ts"),
      "@concordium/web-sdk": path.join(here, "stubs/concordium-sdk.ts"),
      "@x402/core/client": path.join(here, "stubs/x402-client.ts"),
      "@x402/core/http": path.join(here, "stubs/x402-http.ts"),
      "@x402/core/types": path.join(here, "stubs/x402-types.ts"),
    },
  },
  server: {
    fs: {
      allow: [here, x402Root, a2aJsRoot, "/tmp/upstream"],
    },
  },
});
