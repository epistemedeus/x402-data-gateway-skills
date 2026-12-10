export const grpcState = {
  waitCalls: 0,
};

export class ConcordiumGRPCNodeClient {
  constructor(
    public host: string,
    public port: number,
    public creds: unknown,
  ) {}

  async waitForTransactionFinalization(_hash: unknown, _timeoutMs: number) {
    grpcState.waitCalls += 1;
    if (grpcState.waitCalls === 1) {
      throw new Error("transaction not found.");
    }
  }

  async getBlockItemStatus(_hash: unknown) {
    return { status: "finalized" };
  }
}

export const credentials = {
  createSsl() {
    return { tls: true };
  },
  createInsecure() {
    return { tls: false };
  },
};
