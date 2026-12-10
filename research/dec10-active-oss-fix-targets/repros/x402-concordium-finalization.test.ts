import path from "node:path";
import { pathToFileURL } from "node:url";
import { beforeEach, expect, it } from "vitest";
import { grpcState } from "./stubs/concordium-nodejs";

const root = process.env.X402_ROOT ?? "/tmp/upstream/x402";
const signerUrl = pathToFileURL(
  path.join(root, "typescript/packages/mechanisms/concordium/src/signer.ts"),
).href;

const TX_HASH = "ab".repeat(32);

beforeEach(() => {
  grpcState.waitCalls = 0;
});

it("retries Concordium finalization when the node says the transaction is not found (issue 4492)", async () => {
  const { toConcordiumFacilitatorSigner } = await import(signerUrl);
  const signer = toConcordiumFacilitatorSigner(
    "4FmiTW2L4RvCsSVTjFAavYvrgnPLGNj43eiwPYmbhNqtAcMbWW",
    "not-a-real-key",
    { host: "127.0.0.1", port: 9, useTls: false },
  );
  await expect(signer.waitForFinalization(TX_HASH)).resolves.toMatchObject({
    txHash: TX_HASH,
    status: "finalized",
  });
  expect(grpcState.waitCalls).toBeGreaterThanOrEqual(2);
});
