import { utf8Base64 } from "./auth-proxy.mjs";

export const EDGE_HEADER_BUDGET = 6500;
const DEFAULT_ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const DEFAULT_NETWORK = "eip155:8453";
const MIN_ATOMIC = 10000n;
const MAX_ATOMIC = 349000000n;
const PRICE = /^(0|[1-9]\d*)(\.\d{1,6})?$/;
const CAIP2 = /^[-a-z0-9]{3,8}:[-a-zA-Z0-9]{1,32}$/;
const PAY_TO = /^[A-Za-z0-9._:-]{1,256}$/;
const TOKEN = /^[A-Za-z0-9:_-]{1,256}$/;

function asciiLabel(value, max, fallback) {
  const text = String(value ?? "")
    .replace(/[\u0000-\u001f\u007f]/g, " ")
    .replace(/\s+/g, " ")
    .replace(/[^\x20-\x7e]/g, "")
    .trim()
    .slice(0, max)
    .trim();
  return text || fallback;
}

function parseAmount(value) {
  const text = String(value ?? "").trim();
  if (!PRICE.test(text)) throw new Error("Price is a decimal from 0.01 USD through 349 USD.");
  const [whole, frac = ""] = text.split(".");
  const padded = `${frac}${"0".repeat(6)}`.slice(0, 6);
  const atomic = BigInt(whole) * 1000000n + BigInt(padded);
  if (atomic < MIN_ATOMIC || atomic > MAX_ATOMIC) {
    throw new Error("Price is a decimal from 0.01 USD through 349 USD.");
  }
  return atomic.toString();
}

function accept(scheme, network, asset, payTo, amount, extra) {
  return { scheme, network, amount, asset, payTo, maxTimeoutSeconds: 60, extra };
}

export function buildEdgeChallenge(options) {
  const atomic = parseAmount(options.amount);
  const network = options.network || DEFAULT_NETWORK;
  const asset = options.asset || DEFAULT_ASSET;
  const payTo = options.payTo || "";
  if (!CAIP2.test(network)) throw new Error("Network is a CAIP-2 identifier.");
  if (!TOKEN.test(asset)) throw new Error("Asset identifier is invalid.");
  if (!PAY_TO.test(payTo)) throw new Error("Payment destination is invalid.");
  const description = asciiLabel(options.description || "OpenAPI action tool call", 240, "OpenAPI action tool call");
  const serviceName = asciiLabel(options.serviceName || "OpenAPI action", 32, "OpenAPI action");
  const tags = (options.tags || ["action"]).map((tag) => asciiLabel(tag, 32, "")).filter(Boolean).slice(0, 5);
  const accepts = [accept("exact", network, asset, payTo, atomic, { name: "USD Coin", version: "2" })];
  if (options.mpp === true) {
    if (!options.mppNetwork || !CAIP2.test(options.mppNetwork)) throw new Error("MPP requires a CAIP-2 network.");
    accepts.push(accept("mpp", options.mppNetwork, asset, payTo, atomic, { rail: "tempo" }));
  }
  const challenge = {
    x402Version: 2,
    resource: {
      url: options.publicUrl,
      description,
      mimeType: "application/json",
      serviceName,
      tags,
    },
    accepts,
    extensions: {
      bazaar: {
        info: {
          input: {
            type: "mcp",
            toolName: options.toolName || "tool",
            inputSchema: { type: "object", properties: {} },
            transport: "streamable-http",
          },
          output: { type: "json" },
        },
        schema: {
          $schema: "https://json-schema.org/draft/2020-12/schema",
          type: "object",
          required: ["input"],
          properties: {
            input: {
              type: "object",
              required: ["type", "toolName", "inputSchema", "transport"],
              properties: {
                type: { type: "string", enum: ["mcp"] },
                toolName: { type: "string" },
                inputSchema: { type: "object" },
                transport: { type: "string", enum: ["streamable-http"] },
              },
            },
            output: {
              type: "object",
              properties: { type: { type: "string", enum: ["json"] } },
            },
          },
        },
      },
    },
  };
  const header = utf8Base64(JSON.stringify(challenge));
  const line = new TextEncoder().encode(`PAYMENT-REQUIRED: ${header}\r\n`).length;
  if (line > EDGE_HEADER_BUDGET) throw new Error("PAYMENT-REQUIRED exceeds the 6500 byte budget.");
  return { challenge, header, lineBytes: line };
}
