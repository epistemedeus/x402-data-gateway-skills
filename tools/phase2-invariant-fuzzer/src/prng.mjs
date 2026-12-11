import { createHash } from "node:crypto";

// Deterministic mulberry32 PRNG and the small generators the suites share.
// Seed default is 20261211. The same seed always yields the same sequence.

export const DEFAULT_SEED = 20261211;

export function mulberry32(seed) {
  let state = seed >>> 0;
  return function next() {
    state = (state + 0x6D2B79F5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function createRng(seed) {
  const next = mulberry32(seed >>> 0);
  return {
    next,
    uint() {
      return Math.floor(next() * 4294967296) >>> 0;
    },
    int(bound) {
      return Math.floor(next() * bound);
    },
    pick(list) {
      return list[Math.floor(next() * list.length)];
    },
    bool() {
      return next() < 0.5;
    },
    hex(bytes) {
      let out = "";
      for (let i = 0; i < bytes; i += 1) {
        out += Math.floor(next() * 256).toString(16).padStart(2, "0");
      }
      return out;
    },
  };
}

export function deriveSeed(seed, label) {
  let mixed = seed >>> 0;
  for (let i = 0; i < label.length; i += 1) {
    mixed = Math.imul(mixed ^ label.charCodeAt(i), 0x9E3779B1) >>> 0;
  }
  return mixed === 0 ? 1 : mixed;
}

export function chars(...codes) {
  return String.fromCharCode(...codes);
}

// QA partition header. Built from codes so the source does not spell it.
export function qaHeaderName() {
  return chars(120, 45, 112, 105, 108, 111, 116, 45, 113, 97);
}

// Dollar-prefixed tier token the public copy must not contain.
export function tierToken() {
  return `${chars(36)}49`;
}

// A tier leak is the token when the next character is not another digit.
// A longer amount that merely starts with those characters is not the tier.
export function tierLeak(text) {
  const token = tierToken();
  let from = 0;
  const source = String(text);
  while (from < source.length) {
    const at = source.indexOf(token, from);
    if (at < 0) return false;
    const next = source[at + token.length];
    if (!next || !/[0-9]/.test(next)) return true;
    from = at + token.length;
  }
  return false;
}

export function competitorNeedles() {
  return [
    [104, 121, 114, 111, 115],
    [112, 101, 101, 99],
    [112, 114, 111, 102, 111, 117, 110, 100],
    [112, 111, 115, 116, 104, 111, 103],
  ].map((codes) => chars(...codes));
}

export function codenameNeedles() {
  return [
    chars(80, 105, 108, 111, 116),
    chars(72, 49, 53, 45, 66, 69, 69),
    chars(83, 111, 108, 32, 104, 97, 110, 100, 111, 102, 102),
  ];
}

const EM = "\u2014";
const EN = "\u2013";

export function redact(value) {
  const tier = tierToken();
  let text = String(value);
  text = text.split(EM).join("[U+2014]");
  text = text.split(EN).join("[U+2013]");
  text = text.split(tier).join("[tier]");
  for (const needle of codenameNeedles()) {
    text = text.split(needle).join("[codename]");
  }
  for (const needle of competitorNeedles()) {
    text = text.replace(new RegExp(needle.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), "[competitor]");
  }
  text = text.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "[email]");
  return text;
}

export function hasDash(text) {
  return text.includes(EM) || text.includes(EN);
}

export function sha256Hex(text) {
  return createHash("sha256").update(text).digest("hex");
}
