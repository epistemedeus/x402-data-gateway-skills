#!/usr/bin/env node
import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const canonical = resolve(here, '../../../actions/x402-cors-and-tags-check/bin/check.mjs');
const vendored = resolve(here, 'vendor/bin/check.mjs');
const target = existsSync(canonical) ? canonical : vendored;
if (!existsSync(target)) {
  process.stderr.write('neomorphic-lab-doctor: checker files are missing.\n');
  process.exit(2);
}
await import(pathToFileURL(target).href);
