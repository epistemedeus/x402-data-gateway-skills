// SPDX-License-Identifier: MIT
// Cache paid responses by url, schema digest, media type, and byte ceiling.
// Callers receive a cloned byte array and cannot mutate the stored bytes.

import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";

export function schemaDigestOf(value) {
  return createHash("sha256").update(JSON.stringify(value ?? null)).digest("hex");
}

export function contractCacheKey({ url, schemaDigest, mediaType, byteCeiling }) {
  return createHash("sha256").update(JSON.stringify([
    String(url),
    String(schemaDigest),
    String(mediaType || ""),
    Number(byteCeiling),
  ])).digest("hex");
}

function toBytes(value) {
  if (value instanceof Uint8Array) return value;
  if (typeof value === "string") return Buffer.from(value);
  throw new Error("cache_bytes_required");
}

function cloneBytes(bytes) {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  return copy;
}

export function createContractCache({ directory = null } = {}) {
  const memory = new Map();

  function binPath(key) {
    return directory ? join(directory, `${key}.bin`) : null;
  }

  function remember(key, bytes) {
    const stored = cloneBytes(bytes);
    memory.set(key, stored);
    if (!directory) return;
    mkdirSync(directory, { recursive: true });
    const dest = binPath(key);
    const tmp = `${dest}.${process.pid}.tmp`;
    writeFileSync(tmp, stored);
    renameSync(tmp, dest);
  }

  function readStored(key) {
    if (memory.has(key)) return memory.get(key);
    if (!directory) return null;
    try {
      const loaded = new Uint8Array(readFileSync(binPath(key)));
      memory.set(key, cloneBytes(loaded));
      return memory.get(key);
    } catch {
      return null;
    }
  }

  function set(keyParts, bytes) {
    const key = typeof keyParts === "string" ? keyParts : contractCacheKey(keyParts);
    const incoming = toBytes(bytes);
    const ceiling = keyParts && typeof keyParts === "object" ? Number(keyParts.byteCeiling) : null;
    if (ceiling != null && Number.isFinite(ceiling) && incoming.byteLength > ceiling) {
      return { ok: false, reason: "over_ceiling", key };
    }
    remember(key, incoming);
    return { ok: true, key, bytes: incoming.byteLength };
  }

  function get(keyParts) {
    const key = typeof keyParts === "string" ? keyParts : contractCacheKey(keyParts);
    const stored = readStored(key);
    if (!stored) return null;
    return {
      key,
      bytes: cloneBytes(stored),
      mediaType: keyParts && typeof keyParts === "object" ? keyParts.mediaType : null,
      schemaDigest: keyParts && typeof keyParts === "object" ? keyParts.schemaDigest : null,
    };
  }

  return { get, set, key: contractCacheKey };
}
