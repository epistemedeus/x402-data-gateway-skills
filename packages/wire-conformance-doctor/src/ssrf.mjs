// SPDX-License-Identifier: MIT
// Fail-closed address guard. HTTPS only, unless allowLoopback is set for
// 127.0.0.1, ::1, or localhost. Blocks private, CGNAT, link-local, ULA,
// 6to4, Teredo, and local NAT64 before a socket opens.

import { lookup as dnsLookup } from "node:dns/promises";

export class SsrfError extends Error {
  constructor(code) {
    super(code);
    this.name = "SsrfError";
    this.code = code;
  }
}

export class LookupError extends Error {
  constructor(code) {
    super(code || "dns_failed");
    this.name = "LookupError";
    this.code = code || "dns_failed";
  }
}

const V4_RANGES = [
  ["0.0.0.0", 8, "unspecified"],
  ["10.0.0.0", 8, "private"],
  ["100.64.0.0", 10, "cgnat"],
  ["127.0.0.0", 8, "loopback"],
  ["169.254.0.0", 16, "link_local"],
  ["172.16.0.0", 12, "private"],
  ["192.0.0.0", 24, "protocol"],
  ["192.0.2.0", 24, "documentation"],
  ["192.168.0.0", 16, "private"],
  ["198.18.0.0", 15, "benchmark"],
  ["198.51.100.0", 24, "documentation"],
  ["203.0.113.0", 24, "documentation"],
  ["224.0.0.0", 4, "multicast"],
  ["240.0.0.0", 4, "reserved"],
];

function ipv4ToInt(ip) {
  const parts = String(ip).split(".");
  if (parts.length !== 4) return null;
  let value = 0;
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null;
    const n = Number(part);
    if (n > 255) return null;
    value = ((value << 8) | n) >>> 0;
  }
  return value;
}

function inPrefix(ipInt, base, bits) {
  const mask = bits === 0 ? 0 : (0xffffffff << (32 - bits)) >>> 0;
  return (ipInt & mask) === (base & mask);
}

export function assessIpv4(ip) {
  const value = ipv4ToInt(ip);
  if (value == null) return { family: 4, blocked: true, reason: "invalid" };
  for (const [base, bits, reason] of V4_RANGES) {
    if (inPrefix(value, ipv4ToInt(base), bits)) return { family: 4, blocked: true, reason };
  }
  return { family: 4, blocked: false, reason: "public" };
}

function parseIpv6(input) {
  let text = String(input).trim().toLowerCase();
  if (text.startsWith("[") && text.endsWith("]")) text = text.slice(1, -1);
  if (!text || text.includes("%")) return null;
  if (text.includes(".")) {
    const lastColon = text.lastIndexOf(":");
    if (lastColon < 0) return null;
    const v4 = ipv4ToInt(text.slice(lastColon + 1));
    if (v4 == null) return null;
    const hi = (v4 >>> 16).toString(16);
    const lo = (v4 & 0xffff).toString(16);
    text = `${text.slice(0, lastColon + 1)}${hi}:${lo}`;
  }
  const halves = text.split("::");
  if (halves.length > 2) return null;
  let groups;
  if (halves.length === 2) {
    const left = halves[0] === "" ? [] : halves[0].split(":");
    const right = halves[1] === "" ? [] : halves[1].split(":");
    if (left.some((group) => group === "") || right.some((group) => group === "")) return null;
    if (left.length + right.length > 7) return null;
    groups = left.concat(Array(8 - left.length - right.length).fill("0"), right);
  } else {
    groups = text.split(":");
  }
  if (groups.length !== 8) return null;
  const nums = [];
  for (const group of groups) {
    if (!/^[0-9a-f]{1,4}$/.test(group)) return null;
    nums.push(Number.parseInt(group, 16));
  }
  return nums;
}

function embeddedV4(groups, index) {
  return `${groups[index] >>> 8}.${groups[index] & 255}.${groups[index + 1] >>> 8}.${groups[index + 1] & 255}`;
}

export function assessIpv6(ip) {
  const groups = parseIpv6(ip);
  if (!groups) return { family: 6, blocked: true, reason: "invalid" };
  if (groups.every((n) => n === 0)) return { family: 6, blocked: true, reason: "unspecified" };
  if (groups.slice(0, 7).every((n) => n === 0) && groups[7] === 1) {
    return { family: 6, blocked: true, reason: "loopback" };
  }
  const mapped = groups.slice(0, 5).every((n) => n === 0) && groups[5] === 0xffff;
  if (mapped) {
    const inner = assessIpv4(embeddedV4(groups, 6));
    if (inner.blocked) return { family: 6, blocked: true, reason: "ipv4_mapped" };
    return { family: 6, blocked: false, reason: "public" };
  }
  const compatible = groups.slice(0, 6).every((n) => n === 0);
  if (compatible) {
    const inner = assessIpv4(embeddedV4(groups, 6));
    if (inner.blocked) return { family: 6, blocked: true, reason: "ipv4_compatible" };
    return { family: 6, blocked: false, reason: "public" };
  }
  if ((groups[0] & 0xfe00) === 0xfc00) return { family: 6, blocked: true, reason: "ula" };
  if ((groups[0] & 0xffc0) === 0xfe80) return { family: 6, blocked: true, reason: "link_local" };
  if ((groups[0] & 0xff00) === 0xff00) return { family: 6, blocked: true, reason: "multicast" };
  if (groups[0] === 0x2001 && groups[1] === 0x0db8) return { family: 6, blocked: true, reason: "documentation" };
  if (groups[0] === 0x2001 && groups[1] === 0x0000) return { family: 6, blocked: true, reason: "teredo" };
  if (groups[0] === 0x2002) return { family: 6, blocked: true, reason: "six_to_four" };
  if (groups[0] === 0x0064 && groups[1] === 0xff9b && groups[2] === 0x0001) {
    return { family: 6, blocked: true, reason: "nat64_local" };
  }
  const nat64 = groups[0] === 0x0064 && groups[1] === 0xff9b
    && groups[2] === 0 && groups[3] === 0 && groups[4] === 0 && groups[5] === 0;
  if (nat64) {
    const inner = assessIpv4(embeddedV4(groups, 6));
    if (inner.blocked) return { family: 6, blocked: true, reason: "nat64" };
    return { family: 6, blocked: false, reason: "public" };
  }
  return { family: 6, blocked: false, reason: "public" };
}

export function assessAddress(ip) {
  const text = String(ip).trim();
  const bare = text.startsWith("[") && text.endsWith("]") ? text.slice(1, -1) : text;
  if (bare.includes(":")) return assessIpv6(bare);
  return assessIpv4(bare);
}

function blockedName(hostname) {
  const host = hostname.toLowerCase().replace(/\.$/, "");
  if (host === "localhost" || host.endsWith(".localhost")) return "localhost";
  if (host.endsWith(".local")) return "local";
  if (host.endsWith(".internal")) return "internal";
  return "";
}

function bareHost(hostname) {
  const host = String(hostname || "").toLowerCase().replace(/\.$/, "");
  if (host.startsWith("[") && host.endsWith("]")) return host.slice(1, -1);
  return host;
}

function isLoopbackHost(hostname) {
  const host = bareHost(hostname);
  return host === "127.0.0.1" || host === "::1" || host === "localhost";
}

export async function defaultLookup(hostname) {
  return dnsLookup(hostname, { all: true, verbatim: true });
}

export function cachedLookup(base = defaultLookup) {
  const cache = new Map();
  return (hostname) => {
    const key = hostname.toLowerCase();
    if (!cache.has(key)) cache.set(key, Promise.resolve().then(() => base(hostname)));
    return cache.get(key);
  };
}

function isIpLiteral(hostname) {
  const bare = hostname.startsWith("[") ? hostname.slice(1, -1) : hostname;
  if (bare.includes(":")) return assessIpv6(bare).reason !== "invalid";
  return ipv4ToInt(bare) != null;
}

export async function assertPublicUrl(input, options = {}) {
  if (typeof input !== "string" && !(input instanceof URL)) throw new SsrfError("invalid_url");
  const raw = input instanceof URL ? input.href : input;
  if (/[\u0000-\u001F\u007F\\]/.test(raw)) throw new SsrfError("control_char");
  let url;
  try {
    url = input instanceof URL ? new URL(input.href) : new URL(raw);
  } catch {
    throw new SsrfError("invalid_url");
  }
  if (url.username || url.password) throw new SsrfError("credentials");
  const loopback = isLoopbackHost(url.hostname);
  const allowLoopback = options.allowLoopback === true
    && (url.protocol === "http:" || url.protocol === "https:")
    && loopback;
  if (url.protocol !== "https:" && !allowLoopback) throw new SsrfError("scheme");
  const nameBlock = blockedName(url.hostname);
  if (nameBlock && !allowLoopback) throw new SsrfError(nameBlock);
  if (allowLoopback) {
    const v6 = bareHost(url.hostname) === "::1";
    return {
      url,
      addresses: [{ address: v6 ? "::1" : "127.0.0.1", family: v6 ? 6 : 4 }],
    };
  }
  let addresses;
  if (isIpLiteral(url.hostname)) {
    const bare = url.hostname.startsWith("[") ? url.hostname.slice(1, -1) : url.hostname;
    addresses = [{ address: bare, family: bare.includes(":") ? 6 : 4 }];
  } else {
    const lookup = options.lookup || defaultLookup;
    let found;
    try {
      found = await lookup(url.hostname);
    } catch (error) {
      throw new LookupError(error?.code || "dns_failed");
    }
    if (!Array.isArray(found) || found.length === 0) throw new LookupError("dns_empty");
    addresses = found.map((item) => ({
      address: item.address,
      family: item.family || (String(item.address).includes(":") ? 6 : 4),
    }));
  }
  for (const item of addresses) {
    const verdict = assessAddress(item.address);
    if (verdict.blocked) throw new SsrfError(verdict.reason);
  }
  return { url, addresses };
}

export function nextUrl(current, location) {
  const base = current instanceof URL ? current : new URL(current);
  let next;
  try {
    next = new URL(location, base);
  } catch {
    throw new SsrfError("bad_redirect");
  }
  if (base.protocol === "https:" && next.protocol !== "https:") throw new SsrfError("scheme_downgrade");
  return next;
}
