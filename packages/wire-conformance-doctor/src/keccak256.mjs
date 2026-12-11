// SPDX-License-Identifier: MIT
// Ethereum Keccak-256. Domain byte is 0x01. This is not NIST SHA3-256 (0x06).

const MASK = (1n << 64n) - 1n;

const RC = [
  0x0000000000000001n, 0x0000000000008082n, 0x800000000000808an,
  0x8000000080008000n, 0x000000000000808bn, 0x0000000080000001n,
  0x8000000080008081n, 0x8000000000008009n, 0x000000000000008an,
  0x0000000000000088n, 0x0000000080008009n, 0x000000008000000an,
  0x000000008000808bn, 0x800000000000008bn, 0x8000000000008089n,
  0x8000000000008003n, 0x8000000000008002n, 0x8000000000000080n,
  0x000000000000800an, 0x800000008000000an, 0x8000000080008081n,
  0x8000000000008080n, 0x0000000080000001n, 0x8000000080008008n,
];

function rotl64(value, bits) {
  const n = bits & 63;
  const x = value & MASK;
  if (n === 0) return x;
  return ((x << BigInt(n)) | (x >> BigInt(64 - n))) & MASK;
}

function keccakF1600(state) {
  const b = new Array(5);
  for (let round = 0; round < 24; round += 1) {
    const c = [0n, 0n, 0n, 0n, 0n];
    for (let x = 0; x < 5; x += 1) {
      c[x] = state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20];
    }
    for (let x = 0; x < 5; x += 1) {
      const d = c[(x + 4) % 5] ^ rotl64(c[(x + 1) % 5], 1);
      for (let y = 0; y < 25; y += 5) state[y + x] = (state[y + x] ^ d) & MASK;
    }

    let x = 1;
    let y = 0;
    let current = state[1];
    for (let t = 0; t < 24; t += 1) {
      const nextX = y;
      const nextY = (2 * x + 3 * y) % 5;
      const index = nextX + 5 * nextY;
      const next = state[index];
      state[index] = rotl64(current, ((t + 1) * (t + 2)) / 2);
      current = next;
      x = nextX;
      y = nextY;
    }

    for (let yOffset = 0; yOffset < 25; yOffset += 5) {
      for (let i = 0; i < 5; i += 1) b[i] = state[yOffset + i];
      for (let i = 0; i < 5; i += 1) {
        state[yOffset + i] = (b[i] ^ ((~b[(i + 1) % 5]) & b[(i + 2) % 5])) & MASK;
      }
    }
    state[0] = (state[0] ^ RC[round]) & MASK;
  }
}

function padKeccak(data) {
  const rate = 136;
  const padLen = rate - (data.length % rate);
  const out = Buffer.alloc(data.length + padLen);
  data.copy(out);
  out[data.length] = 0x01;
  out[out.length - 1] |= 0x80;
  return out;
}

function toBytes(input) {
  if (Buffer.isBuffer(input)) return input;
  if (input instanceof Uint8Array) return Buffer.from(input);
  if (typeof input === "string") return Buffer.from(input, "utf8");
  throw new TypeError("keccak_input");
}

export function keccak256(input) {
  const data = toBytes(input);
  const padded = padKeccak(data);
  const state = new Array(25).fill(0n);
  for (let offset = 0; offset < padded.length; offset += 136) {
    for (let i = 0; i < 136; i += 8) {
      let lane = 0n;
      const base = offset + i;
      for (let b = 0; b < 8; b += 1) lane |= BigInt(padded[base + b]) << BigInt(8 * b);
      state[i / 8] ^= lane;
    }
    keccakF1600(state);
  }
  const out = Buffer.alloc(32);
  for (let i = 0; i < 32; i += 1) {
    out[i] = Number((state[Math.floor(i / 8)] >> BigInt(8 * (i % 8))) & 0xffn);
  }
  return out;
}

export function keccak256Hex(input) {
  return `0x${keccak256(input).toString("hex")}`;
}
