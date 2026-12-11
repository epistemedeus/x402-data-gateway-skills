// Ethereum Keccak-256. Domain byte 0x01. Not NIST SHA3-256 (domain 0x06).
// No node:* imports. Workers and Edge run this file as plain JavaScript.

export const KECCAK_DOMAIN = 0x01;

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

const ROT = [
  [0, 36, 3, 41, 18],
  [1, 44, 10, 45, 2],
  [62, 6, 43, 15, 61],
  [28, 55, 25, 21, 56],
  [27, 20, 39, 8, 14],
];

const MASK = (1n << 64n) - 1n;

function rotl(x, n) {
  const shift = BigInt(n);
  if (shift === 0n) return x;
  return ((x << shift) | (x >> (64n - shift))) & MASK;
}

function keccakF(state) {
  const c = new Array(5);
  const d = new Array(5);
  const b = new Array(25);
  for (let round = 0; round < 24; round += 1) {
    for (let x = 0; x < 5; x += 1) {
      c[x] = state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20];
    }
    for (let x = 0; x < 5; x += 1) {
      d[x] = c[(x + 4) % 5] ^ rotl(c[(x + 1) % 5], 1);
    }
    for (let i = 0; i < 25; i += 1) state[i] = (state[i] ^ d[i % 5]) & MASK;
    for (let x = 0; x < 5; x += 1) {
      for (let y = 0; y < 5; y += 1) {
        b[y + 5 * ((2 * x + 3 * y) % 5)] = rotl(state[x + 5 * y], ROT[x][y]);
      }
    }
    for (let y = 0; y < 5; y += 1) {
      for (let x = 0; x < 5; x += 1) {
        const index = x + 5 * y;
        const notNext = ~b[((x + 1) % 5) + 5 * y];
        state[index] = (b[index] ^ (notNext & b[((x + 2) % 5) + 5 * y])) & MASK;
      }
    }
    state[0] = (state[0] ^ RC[round]) & MASK;
  }
}

function toBytes(message) {
  if (message instanceof Uint8Array) return message;
  if (typeof message === "string") return new TextEncoder().encode(message);
  throw new TypeError("keccak_message");
}

export function sponge256(message, domain = KECCAK_DOMAIN) {
  const rate = 136;
  const msg = toBytes(message);
  const state = new Array(25).fill(0n);
  const buf = new Uint8Array(msg.length + rate);
  buf.set(msg);
  buf[msg.length] = domain & 0xff;
  const blockEnd = Math.floor(msg.length / rate) * rate + rate - 1;
  buf[blockEnd] ^= 0x80;
  for (let offset = 0; offset <= blockEnd; offset += rate) {
    for (let lane = 0; lane < 17; lane += 1) {
      let word = 0n;
      const base = offset + lane * 8;
      for (let byte = 0; byte < 8; byte += 1) {
        word |= BigInt(buf[base + byte]) << BigInt(8 * byte);
      }
      state[lane] ^= word;
    }
    keccakF(state);
  }
  const out = new Uint8Array(32);
  for (let lane = 0; lane < 4; lane += 1) {
    let word = state[lane];
    for (let byte = 0; byte < 8; byte += 1) {
      out[lane * 8 + byte] = Number(word & 0xffn);
      word >>= 8n;
    }
  }
  return out;
}

export function keccak256(message) {
  return sponge256(message, KECCAK_DOMAIN);
}

export function toHex(bytes) {
  let hex = "";
  for (const byte of bytes) hex += byte.toString(16).padStart(2, "0");
  return hex;
}

export function keccak256Hex(message) {
  return toHex(keccak256(message));
}

export function keccak256Prefixed(message) {
  return `0x${keccak256Hex(message)}`;
}

export function sponge256Hex(message, domain) {
  return toHex(sponge256(message, domain));
}
