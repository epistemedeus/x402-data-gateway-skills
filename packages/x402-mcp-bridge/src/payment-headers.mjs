// SPDX-License-Identifier: MIT
// Keep payment credentials that a signer returns. Drop raw private keys and header injection.

const PAYMENT_HEADERS = new Set([
  "payment-signature",
  "x-payment",
  "payment",
  "payment-authorization",
]);

export function filterPaymentHeaders(headers) {
  const out = {};
  if (!headers || typeof headers !== "object") return out;
  for (const [name, value] of Object.entries(headers)) {
    const key = String(name).toLowerCase();
    if (!PAYMENT_HEADERS.has(key)) continue;
    if (typeof value !== "string" || value.length === 0 || value.length > 16384) continue;
    if (/[\r\n]/.test(value)) continue;
    if (/^0x[0-9a-fA-F]{64}$/.test(value.trim())) continue;
    out[key] = value;
  }
  return out;
}
