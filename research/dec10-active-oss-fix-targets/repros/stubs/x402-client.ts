export class x402Client {}

export class x402HTTPClient {
  constructor(public inner?: unknown) {}

  getPaymentRequiredResponse(_getHeader: unknown, body: unknown) {
    return body;
  }

  async handlePaymentRequired() {
    return undefined;
  }

  encodePaymentSignatureHeader(payload: { id?: string }) {
    return { "PAYMENT-SIGNATURE": payload.id ?? "unsigned" };
  }

  async processPaymentResult() {
    return { recovered: true };
  }
}

export function x402ClientConfig() {
  return {};
}
