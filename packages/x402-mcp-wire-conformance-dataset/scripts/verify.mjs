#!/usr/bin/env node
// SPDX-License-Identifier: MIT
// Verifies the CC0 dataset: schema, SHA-256, and record hygiene.

import { createHash } from 'node:crypto';
import { readFile, readdir, stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const KEYWORDS = new Set([
  '$schema', '$id', 'title', 'description', 'type', 'additionalProperties',
  'required', 'properties', 'items', 'enum', 'const', 'minimum', 'maximum',
  'minItems', 'maxItems', 'minLength', 'maxLength', 'pattern',
]);

export const FORBIDDEN_KEYS = [
  'ip', 'email', 'phone', 'wallet', 'payer', 'payto', 'fromaddress', 'toaddress',
  'source_ips', 'creation_ip', 'user_agent', 'raw_query', 'kya_sub', 'kya_hid',
  'traceparent', 'nonce', 'userid',
];

const DATA_SCHEMAS = {
  'data/header-bytes.json': 'schema/header-bytes.schema.json',
  'data/cors-expose.json': 'schema/cors-expose.schema.json',
  'data/sep-2127-migration.json': 'schema/sep-2127-migration.schema.json',
  'data/cross-protocol-benchmark.json': 'schema/cross-protocol-benchmark.schema.json',
};

export const HASHED = [
  'LICENSE-CC0',
  'LICENSE-MIT',
  'README.md',
  'data/cors-expose.json',
  'data/cross-protocol-benchmark.json',
  'data/header-bytes.json',
  'data/sep-2127-migration.json',
  'schema/cors-expose.schema.json',
  'schema/cross-protocol-benchmark.schema.json',
  'schema/header-bytes.schema.json',
  'schema/json-schema-document.schema.json',
  'schema/sep-2127-migration.schema.json',
  'schema/sha256sums.schema.json',
  'scripts/verify.mjs',
];

const EXPOSE = [
  'PAYMENT-REQUIRED',
  'PAYMENT-RESPONSE',
  'X-PAYMENT-RESPONSE',
  'WWW-Authenticate',
  'Payment-Receipt',
];

function fail(message) {
  const error = new Error(message);
  error.code = 'dataset_invalid';
  throw error;
}

function same(left, right) {
  return JSON.stringify(left) === JSON.stringify(right);
}

function assertKeywords(schema, where) {
  for (const key of Object.keys(schema)) {
    if (!KEYWORDS.has(key)) fail(`${where} uses unsupported schema keyword ${key}`);
  }
}

function assertType(type, value, where) {
  if (type === 'object') {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) {
      fail(`${where} must be an object`);
    }
    return;
  }
  if (type === 'array') {
    if (!Array.isArray(value)) fail(`${where} must be an array`);
    return;
  }
  if (type === 'string') {
    if (typeof value !== 'string') fail(`${where} must be a string`);
    return;
  }
  if (type === 'integer') {
    if (typeof value !== 'number' || !Number.isInteger(value)) fail(`${where} must be an integer`);
    return;
  }
  if (type === 'number') {
    if (typeof value !== 'number' || Number.isNaN(value)) fail(`${where} must be a number`);
    return;
  }
  if (type === 'boolean') {
    if (typeof value !== 'boolean') fail(`${where} must be a boolean`);
    return;
  }
  fail(`${where} uses unsupported type ${type}`);
}

export function validate(schema, value, where = '$') {
  assertKeywords(schema, where);
  if (Object.hasOwn(schema, 'const') && !same(schema.const, value)) {
    fail(`${where} must be ${JSON.stringify(schema.const)}`);
  }
  if (schema.enum && !schema.enum.some((item) => same(item, value))) {
    fail(`${where} is outside the enum`);
  }
  if (schema.type) assertType(schema.type, value, where);
  if (schema.type === 'object') {
    const properties = schema.properties || {};
    for (const key of schema.required || []) {
      if (!Object.hasOwn(value, key)) fail(`${where}.${key} is required`);
    }
    for (const key of Object.keys(value)) {
      if (Object.hasOwn(properties, key)) {
        validate(properties[key], value[key], `${where}.${key}`);
      } else if (schema.additionalProperties === false) {
        fail(`${where}.${key} is not allowed`);
      } else if (schema.additionalProperties && typeof schema.additionalProperties === 'object') {
        validate(schema.additionalProperties, value[key], `${where}.${key}`);
      }
    }
  }
  if (schema.type === 'array') {
    if (schema.minItems !== undefined && value.length < schema.minItems) {
      fail(`${where} has fewer than ${schema.minItems} items`);
    }
    if (schema.maxItems !== undefined && value.length > schema.maxItems) {
      fail(`${where} has more than ${schema.maxItems} items`);
    }
    if (schema.items) {
      value.forEach((item, index) => validate(schema.items, item, `${where}[${index}]`));
    }
  }
  if (schema.type === 'string') {
    if (schema.minLength !== undefined && value.length < schema.minLength) {
      fail(`${where} is shorter than ${schema.minLength}`);
    }
    if (schema.maxLength !== undefined && value.length > schema.maxLength) {
      fail(`${where} is longer than ${schema.maxLength}`);
    }
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) {
      fail(`${where} does not match ${schema.pattern}`);
    }
  }
  if (schema.type === 'integer' || schema.type === 'number') {
    if (schema.minimum !== undefined && value < schema.minimum) {
      fail(`${where} is below ${schema.minimum}`);
    }
    if (schema.maximum !== undefined && value > schema.maximum) {
      fail(`${where} is above ${schema.maximum}`);
    }
  }
}

function canonicalKey(key) {
  return String(key).normalize('NFKC').toLowerCase();
}

export function assertRecordHygiene(value, where = '$') {
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertRecordHygiene(item, `${where}[${index}]`));
    return;
  }
  if (value && typeof value === 'object') {
    for (const key of Object.keys(value)) {
      if (FORBIDDEN_KEYS.includes(canonicalKey(key))) {
        fail(`${where}.${key} is a forbidden field`);
      }
      assertRecordHygiene(value[key], `${where}.${key}`);
    }
    return;
  }
  if (typeof value !== 'string') return;
  if (FORBIDDEN_KEYS.includes(canonicalKey(value))) {
    fail(`${where} stores a forbidden field name`);
  }
  if (/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/.test(value)) {
    fail(`${where} stores an email address`);
  }
  if (/\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b/.test(value)) {
    fail(`${where} stores an IP address`);
  }
  if (/\b0x[a-fA-F0-9]{40}\b/.test(value)) {
    fail(`${where} stores a wallet address`);
  }
  if (/checkout\.stripe\.com|\/checkout\?|\/care\/buy\?/i.test(value)) {
    fail(`${where} stores a checkout URL`);
  }
}

async function readJson(root, rel) {
  const text = await readFile(path.join(root, rel), 'utf8');
  try {
    return JSON.parse(text);
  } catch (error) {
    fail(`${rel} is not JSON: ${error.message}`);
  }
}

async function listJson(root, folder) {
  const names = (await readdir(path.join(root, folder))).filter((name) => name.endsWith('.json')).sort();
  return names.map((name) => `${folder}/${name}`);
}

function assertArithmetic(header, cors, sep, bench) {
  for (const cohort of header.cohorts) {
    const classes = Object.values(cohort.classes).reduce((sum, count) => sum + count, 0);
    const buckets = cohort.value_buckets.reduce((sum, bucket) => sum + bucket.count, 0);
    if (classes !== cohort.with_payment_required_value) {
      fail(`${cohort.id} class counts sum to ${classes}`);
    }
    if (buckets !== cohort.with_payment_required_value) {
      fail(`${cohort.id} buckets sum to ${buckets}`);
    }
  }
  if (header.limits.safe_budget_bytes !== 6500) fail('safe budget changed');
  if (header.limits.header_block_fail_at_or_over_bytes !== 8192) fail('block limit changed');
  if (header.gateway_routes.length !== 5) fail('gateway route count changed');
  for (const route of header.gateway_routes) {
    if (route.line_bytes !== route.value_bytes + 20) fail(`${route.route} line is not value plus 20`);
    if (route.value_bytes > 6480 || route.header_block_bytes >= 8192) {
      fail(`${route.route} is outside the safe budget`);
    }
    if (!same(route.expose_names, EXPOSE)) fail(`${route.route} expose list changed`);
  }
  const index = cors.cohorts.find((item) => item.id === 'index_v4_http_402');
  const bazaar = cors.cohorts.find((item) => item.id === 'bazaar_ready_402_2026_12_03');
  if (!index || index.http_402 !== 133 || index.cors_expose_headers_missing !== 89) {
    fail('index expose counts changed');
  }
  if (!bazaar || bazaar.responses !== 60 || bazaar.omits_payment_required !== 42) {
    fail('bazaar-ready expose counts changed');
  }
  if (!same(cors.required_expose_names, EXPOSE) || !same(cors.gateway.expose_names, EXPOSE)) {
    fail('required expose names changed');
  }
  if (sep.five_host_result.hosts_checked !== 5) fail('host count changed');
  if (sep.five_host_result.canonical_server_card_http_200 !== 0) fail('canonical card count changed');
  if (sep.five_host_result.ai_catalog_http_200 !== 0) fail('catalog count changed');
  if (sep.five_host_result.legacy_server_card_json_http_200 !== 5) fail('legacy card count changed');
  for (const host of sep.hosts) {
    if (host.server_card_status !== 404 || host.ai_catalog_status !== 404) fail(`${host.host} canonical path changed`);
    if (host.legacy_server_card_json_status !== 200) fail(`${host.host} legacy path changed`);
  }
  if (bench.erc8004.validators !== 0 || bench.erc8004.validations !== 0) fail('ERC-8004 validators changed');
  if (bench.erc8004.observations.some((item) => item.validators !== 0)) fail('ERC-8004 observation changed');
  if (bench.mpp.services !== 141) fail('MPP service count changed');
  if (bench.bazaar.resources !== 48532) fail('Bazaar resource count changed');
  if (bench.conformance_index.entries !== 386 || bench.conformance_index.artifact !== '2026-12-03-v4') {
    fail('conformance index identity changed');
  }
}

export async function verifyPackage(root = ROOT) {
  const meta = await readJson(root, 'schema/json-schema-document.schema.json');
  const schemaFiles = await listJson(root, 'schema');
  for (const rel of schemaFiles) {
    validate(meta, await readJson(root, rel), rel);
  }
  const dataFiles = await listJson(root, 'data');
  if (!same([...dataFiles].sort(), Object.keys(DATA_SCHEMAS).sort())) fail('data file list changed');
  const docs = {};
  for (const rel of dataFiles) {
    const schema = await readJson(root, DATA_SCHEMAS[rel]);
    const doc = await readJson(root, rel);
    validate(schema, doc, rel);
    assertRecordHygiene(doc, rel);
    docs[rel] = doc;
  }
  assertArithmetic(
    docs['data/header-bytes.json'],
    docs['data/cors-expose.json'],
    docs['data/sep-2127-migration.json'],
    docs['data/cross-protocol-benchmark.json'],
  );
  const sums = await readJson(root, 'SHA256SUMS.json');
  validate(await readJson(root, 'schema/sha256sums.schema.json'), sums, 'SHA256SUMS.json');
  if (sums.algorithm !== 'sha256') fail('manifest algorithm changed');
  const listed = sums.files.map((item) => item.path);
  if (!same(listed, HASHED)) fail(`manifest paths differ from the sealed set: ${listed.join(', ')}`);
  for (const item of sums.files) {
    const bytes = await readFile(path.join(root, item.path));
    const sha256 = createHash('sha256').update(bytes).digest('hex');
    if (bytes.length !== item.bytes) fail(`${item.path} byte length changed`);
    if (sha256 !== item.sha256) fail(`${item.path} SHA-256 changed`);
  }
  const present = new Set();
  async function walk(dir) {
    for (const name of await readdir(dir)) {
      if (name === 'node_modules' || name.startsWith('.')) continue;
      const full = path.join(dir, name);
      const info = await stat(full);
      if (info.isDirectory()) await walk(full);
      else if (name.endsWith('.json')) present.add(path.relative(root, full));
    }
  }
  await walk(root);
  for (const rel of present) {
    if (rel === 'SHA256SUMS.json' || rel.startsWith('test/')) continue;
    JSON.parse(await readFile(path.join(root, rel), 'utf8'));
  }
  return {
    files: sums.files.length,
    validators: docs['data/cross-protocol-benchmark.json'].erc8004.validators,
    mpp_services: docs['data/cross-protocol-benchmark.json'].mpp.services,
    bazaar_resources: docs['data/cross-protocol-benchmark.json'].bazaar.resources,
  };
}

const invoked = process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url;
if (invoked) {
  const report = await verifyPackage();
  console.log(`ok files=${report.files} validators=${report.validators} mpp_services=${report.mpp_services} bazaar_resources=${report.bazaar_resources}`);
}
