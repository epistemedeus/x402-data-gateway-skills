// SPDX-License-Identifier: MIT
// Ethereum Keccak-256. Domain byte is 0x01. This is not NIST SHA3-256 (0x06).

const MASK = (1n << 64n) - 1n;
const RATE = 136;
const RC = [
  0x0000000000000001n, 0x0000000000008082n, 0x800000000000808an, 0x8000000080008000n,
  0x000000000000808bn, 0x0000000080000001n, 0x8000000080008081n, 0x8000000000008009n,
  0x000000000000008an, 0x0000000000000088n, 0x0000000080008009n, 0x000000008000000an,
  0x000000008000808bn, 0x800000000000008bn, 0x8000000000008089n, 0x8000000000008003n,
  0x8000000000008002n, 0x8000000000000080n, 0x000000000000800an, 0x800000008000000an,
  0x8000000080008081n, 0x8000000000008080n, 0x0000000080000001n, 0x8000000080008008n,
];
const ROT = [
  [0, 36, 3, 41, 18],
  [1, 44, 10, 45, 2],
  [62, 6, 43, 15, 61],
  [28, 55, 25, 21, 56],
  [27, 20, 39, 8, 14],
];

function rotl(value, bits) {
  if (bits === 0) return value;
  const shift = BigInt(bits);
  return ((value << shift) | (value >> (64n - shift))) & MASK;
}

function keccakF(lanes) {
  for (let round = 0; round < 24; round += 1) {
    const c = [0n, 0n, 0n, 0n, 0n];
    for (let x = 0; x < 5; x += 1) {
      c[x] = lanes[x] ^ lanes[x + 5] ^ lanes[x + 10] ^ lanes[x + 15] ^ lanes[x + 20];
    }
    const d = [0n, 0n, 0n, 0n, 0n];
    for (let x = 0; x < 5; x += 1) d[x] = c[(x + 4) % 5] ^ rotl(c[(x + 1) % 5], 1);
    for (let i = 0; i < 25; i += 1) lanes[i] = (lanes[i] ^ d[i % 5]) & MASK;
    const b = new Array(25).fill(0n);
    for (let x = 0; x < 5; x += 1) {
      for (let y = 0; y < 5; y += 1) {
        b[y + 5 * ((2 * x + 3 * y) % 5)] = rotl(lanes[x + 5 * y], ROT[x][y]);
      }
    }
    for (let y = 0; y < 5; y += 1) {
      for (let x = 0; x < 5; x += 1) {
        const index = x + 5 * y;
        lanes[index] = (b[index] ^ ((~b[((x + 1) % 5) + 5 * y]) & b[((x + 2) % 5) + 5 * y])) & MASK;
      }
    }
    lanes[0] = (lanes[0] ^ RC[round]) & MASK;
  }
}

function readLane(bytes, offset) {
  let value = 0n;
  for (let i = 0; i < 8; i += 1) value |= BigInt(bytes[offset + i] || 0) << BigInt(8 * i);
  return value;
}

function writeLane(bytes, offset, value) {
  let rest = value;
  for (let i = 0; i < 8; i += 1) {
    bytes[offset + i] = Number(rest & 0xffn);
    rest >>= 8n;
  }
}

export function keccak256Bytes(input) {
  const message = Buffer.isBuffer(input) ? input : Buffer.from(input);
  const blockCount = Math.floor((message.length + RATE) / RATE);
  const padded = Buffer.alloc(blockCount * RATE);
  message.copy(padded);
  const offset = message.length;
  padded[offset] = 0x01;
  padded[padded.length - 1] |= 0x80;
  const lanes = new Array(25).fill(0n);
  for (let block = 0; block < padded.length; block += RATE) {
    for (let lane = 0; lane < RATE / 8; lane += 1) {
      lanes[lane] ^= readLane(padded, block + lane * 8);
    }
    keccakF(lanes);
  }
  const out = Buffer.alloc(32);
  for (let lane = 0; lane < 4; lane += 1) writeLane(out, lane * 8, lanes[lane]);
  return out;
}

export function keccak256(input) {
  return `0x${keccak256Bytes(input).toString("hex")}`;
}

export const VALIDATION_RESPONSE_SIG = "validationResponse(bytes32,uint8,string,bytes32,string)";

export function functionSelector(signature = VALIDATION_RESPONSE_SIG) {
  return `0x${keccak256Bytes(signature).subarray(0, 4).toString("hex")}`;
}
