// Local replay of PaymentRequiredV2Schema from
// x402-foundation/x402 typescript/packages/core/src/schemas/index.ts
// at commit c0b465d57feaa53422ab92b835f8e50b32be836d.
// This file does not import @x402/core. It copies the v2 object rules and
// runs them with zod, the same major dependency @x402/core 2.33.0 declares
// (zod ^4.6.6). Unknown keys are stripped by zod's default object behavior.
//
// Run from this directory:
//   npm install zod@4.6.6
//   node schema_check.mjs

import { createRequire } from "node:module";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { z } from "zod";

const require = createRequire(import.meta.url);
const zodVersion = require("zod/package.json").version;
const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "transcripts");

const PRINTABLE_ASCII_REGEX = /^[\x20-\x7e]+$/;
const NonEmptyString = z.string().min(1);
const OptionalAny = z.record(z.string(), z.unknown()).optional().nullable();
const NetworkSchemaV2 = z.string().regex(/^[-a-z0-9]{3,8}:[-_a-zA-Z0-9]{1,32}$/, {
  message: "Network must be in CAIP-2 format (e.g., 'eip155:84532')",
});
const ResourceInfoSchema = z.object({
  url: NonEmptyString,
  description: z
    .string()
    .nullish()
    .transform((v) => v ?? undefined),
  mimeType: z
    .string()
    .nullish()
    .transform((v) => v ?? undefined),
  serviceName: z
    .string()
    .min(1)
    .max(32)
    .regex(PRINTABLE_ASCII_REGEX)
    .nullish()
    .transform((v) => v ?? undefined),
  tags: z
    .array(z.string().min(1).max(32).regex(PRINTABLE_ASCII_REGEX))
    .max(5)
    .nullish()
    .transform((v) => v ?? undefined),
  iconUrl: z
    .string()
    .max(2048)
    .nullish()
    .transform((v) => v ?? undefined),
});
const PaymentRequirementsV2Schema = z.object({
  scheme: NonEmptyString,
  network: NetworkSchemaV2,
  amount: NonEmptyString,
  asset: NonEmptyString,
  payTo: NonEmptyString,
  maxTimeoutSeconds: z.number().positive(),
  extra: OptionalAny,
});
const PaymentRequiredV2Schema = z.object({
  x402Version: z.literal(2),
  error: z
    .string()
    .nullish()
    .transform((v) => v ?? undefined),
  resource: ResourceInfoSchema,
  accepts: z.array(PaymentRequirementsV2Schema).min(1).max(1024),
  extensions: OptionalAny,
});

function headerValue(text, name) {
  const want = name.toLowerCase();
  for (const line of text.split(/\r?\n/)) {
    const index = line.indexOf(":");
    if (index < 0) continue;
    if (line.slice(0, index).trim().toLowerCase() === want) return line.slice(index + 1).trim();
  }
  return null;
}

function decodePaymentRequired(value) {
  const padded = value + "=".repeat((4 - (value.length % 4)) % 4);
  return JSON.parse(Buffer.from(padded, "base64").toString("utf8"));
}

const results = [];
for (let n = 29; n <= 50; n++) {
  for (const pass of ["pass1", "pass2"]) {
    const file = join(root, `n${String(n).padStart(2, "0")}`, pass, "get.headers.txt");
    if (!existsSync(file)) continue;
    const headers = readFileSync(file, "utf8");
    const encoded = headerValue(headers, "payment-required");
    const decoded = decodePaymentRequired(encoded);
    const parsed = PaymentRequiredV2Schema.safeParse(decoded);
    const tags = decoded.resource ? decoded.resource.tags : null;
    results.push({
      n,
      pass,
      success: parsed.success,
      issue_count: parsed.success ? 0 : parsed.error.issues.length,
      issues: parsed.success
        ? []
        : parsed.error.issues.slice(0, 8).map((issue) => ({
            path: issue.path.join("."),
            code: issue.code,
            message: issue.message,
          })),
      tag_count: Array.isArray(tags) ? tags.length : null,
      tags: Array.isArray(tags) ? tags : null,
      serviceName: decoded.resource ? (decoded.resource.serviceName ?? null) : null,
      resource_url: decoded.resource ? (decoded.resource.url ?? null) : null,
      accept_count: Array.isArray(decoded.accepts) ? decoded.accepts.length : null,
      amounts: Array.isArray(decoded.accepts) ? decoded.accepts.map((accept) => accept.amount) : null,
    });
  }
}

const output = {
  checked_at_utc: new Date().toISOString(),
  zod_version: zodVersion,
  schema_source:
    "x402-foundation/x402 typescript/packages/core/src/schemas/index.ts @ c0b465d57feaa53422ab92b835f8e50b32be836d",
  note: "Local replay of PaymentRequiredV2Schema.safeParse on decoded PAYMENT-REQUIRED headers. Not an import of @x402/core. Unknown keys are stripped by zod object default.",
  results,
};
writeFileSync(join(here, "schema-check.json"), JSON.stringify(output, null, 2) + "\n");
const failed = results.filter((row) => !row.success);
console.log(`zod ${zodVersion} rows ${results.length} fail ${failed.length}`);
for (const row of failed) {
  console.log(`${row.n} ${row.pass} tags=${row.tag_count} ${row.issues.map((issue) => issue.path + ":" + issue.code).join(",")}`);
}
