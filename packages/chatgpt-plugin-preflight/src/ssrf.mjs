// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { lookup } from "node:dns/promises";
import { isIP } from "node:net";

export class ProbeError extends Error {
  constructor(code, message) {
    super(message || code);
    this.name = "ProbeError";
    this.code = code;
  }
}

export function assessAddress(address) {
  const raw = String(address).trim().toLowerCase().replace(/^\[|\]$/g, "");
  const kind = isIP(raw);
  if (kind === 4) return assessV4(raw);
  if (kind === 6) return assessV6(raw);
  return { reason: "invalid", blocked: true };
}

function assessV4(ip) {
  const parts = ip.split(".").map((part) => Number(part));
  if (parts.length !== 4 || parts.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) {
    return { reason: "invalid", blocked: true };
  }
  const [a, b] = parts;
  if (a === 127) return { reason: "loopback", blocked: true };
  if (a === 10) return { reason: "rfc1918", blocked: true };
  if (a === 172 && b >= 16 && b <= 31) return { reason: "rfc1918", blocked: true };
  if (a === 192 && b === 168) return { reason: "rfc1918", blocked: true };
  if (a === 100 && b >= 64 && b <= 127) return { reason: "cgnat", blocked: true };
  if (a === 169 && b === 254) return { reason: "link_local", blocked: true };
  if (a === 0) return { reason: "unspecified", blocked: true };
  if (a === 192 && b === 0 && parts[2] === 0) return { reason: "special", blocked: true };
  if (a === 198 && (b === 18 || b === 19)) return { reason: "benchmarking", blocked: true };
  if (a >= 224 && a <= 239) return { reason: "multicast", blocked: true };
  if (a >= 240) return { reason: "reserved", blocked: true };
  return { reason: "public", blocked: false };
}

function assessV6(ip) {
  const groups = expandV6(ip);
  if (!groups) return { reason: "invalid", blocked: true };
  const mapped = ipv4Mapped(groups);
  if (mapped) return assessV4(mapped);
  if (groups.every((group) => group === 0)) return { reason: "unspecified", blocked: true };
  if (groups[7] === 1 && groups.slice(0, 7).every((group) => group === 0)) {
    return { reason: "loopback", blocked: true };
  }
  if (groups[0] === 0x2002) return { reason: "6to4", blocked: true };
  if (groups[0] === 0x2001 && groups[1] === 0) return { reason: "teredo", blocked: true };
  if (groups[0] === 0x64 && groups[1] === 0xff9b && groups[2] === 1) {
    return { reason: "local_nat64", blocked: true };
  }
  if (groups[0] === 0x64 && groups[1] === 0xff9b && groups.slice(2, 6).every((group) => group === 0)) {
    const embedded = (((groups[6] << 16) | groups[7]) >>> 0);
    const v4 = [
      (embedded >>> 24) & 255,
      (embedded >>> 16) & 255,
      (embedded >>> 8) & 255,
      embedded & 255,
    ].join(".");
    const inner = assessV4(v4);
    if (inner.reason !== "public") return inner;
    return { reason: "public", blocked: false };
  }
  if ((groups[0] & 0xfe00) === 0xfc00) return { reason: "ula", blocked: true };
  if ((groups[0] & 0xffc0) === 0xfe80) return { reason: "link_local", blocked: true };
  if ((groups[0] & 0xff00) === 0xff00) return { reason: "multicast", blocked: true };
  return { reason: "public", blocked: false };
}

function ipv4Mapped(groups) {
  if (groups[5] !== 0xffff || groups.slice(0, 5).some((group) => group !== 0)) return null;
  const hi = groups[6];
  const lo = groups[7];
  return [(hi >> 8) & 255, hi & 255, (lo >> 8) & 255, lo & 255].join(".");
}

function expandV6(ip) {
  let text = ip.toLowerCase();
  if (text.includes(".")) {
    const last = text.lastIndexOf(":");
    const parts = text.slice(last + 1).split(".").map((part) => Number(part));
    if (parts.length !== 4 || parts.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) return null;
    const hi = ((parts[0] << 8) | parts[1]).toString(16);
    const lo = ((parts[2] << 8) | parts[3]).toString(16);
    text = text.slice(0, last + 1) + hi + ":" + lo;
  }
  const halves = text.split("::");
  if (halves.length > 2) return null;
  const head = halves[0] ? halves[0].split(":").filter(Boolean) : [];
  if (halves.length === 1) {
    if (head.length !== 8) return null;
    return head.map((group) => parseInt(group, 16));
  }
  const tail = halves[1] ? halves[1].split(":").filter(Boolean) : [];
  if (head.length + tail.length > 8) return null;
  const missing = 8 - head.length - tail.length;
  const groups = [...head, ...Array(missing).fill("0"), ...tail];
  if (groups.length !== 8) return null;
  return groups.map((group) => parseInt(group || "0", 16));
}

function stripHost(hostname) {
  return String(hostname || "").trim().toLowerCase().replace(/^\[|\]$/g, "").replace(/\.$/, "");
}

function isLoopbackName(hostname) {
  if (hostname === "localhost") return true;
  if (!isIP(hostname)) return false;
  return assessAddress(hostname).reason === "loopback";
}

function blockedName(hostname, testMode) {
  if (!hostname || hostname.includes("{") || hostname.includes("}") || hostname.includes("%7b")) return "placeholder";
  if (/^\d+$/.test(hostname)) return "decimal_ip";
  if (/^(?:0\d+\.){3}0\d+$/.test(hostname)) return "ambiguous_ip";
  if (hostname.endsWith(".local") || hostname.endsWith(".internal") || hostname.endsWith(".localhost") || hostname.endsWith(".localdomain")) {
    return "local_name";
  }
  if (hostname === "localhost.localdomain" || hostname === "localhost") {
    return testMode ? "" : "local_name";
  }
  return "";
}

async function defaultResolve(hostname) {
  const rows = await lookup(hostname, { all: true, verbatim: true });
  return rows.map((row) => ({ address: row.address, family: row.family }));
}

function withTimeout(promise, ms) {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(Object.assign(new Error("timeout"), { code: "ETIMEDOUT" })), ms);
  });
  return Promise.race([promise.finally(() => clearTimeout(timer)), timeout]);
}

export async function pinTarget(urlString, options = {}) {
  let url;
  try {
    url = new URL(urlString);
  } catch {
    throw new ProbeError("ssrf_blocked", "url");
  }
  if (url.username || url.password) {
    const error = new ProbeError("ssrf_blocked", "credentials");
    throw error;
  }
  const hostname = stripHost(url.hostname);
  const nameBlock = blockedName(hostname, options.testMode === true);
  if (nameBlock) {
    const error = new ProbeError("ssrf_blocked", nameBlock);
    error.hostname = hostname;
    throw error;
  }
  const loopbackName = isLoopbackName(hostname);
  const schemeOk = url.protocol === "https:" || (options.testMode === true && url.protocol === "http:" && loopbackName);
  if (!schemeOk) {
    const error = new ProbeError("ssrf_blocked", "scheme");
    error.hostname = hostname;
    throw error;
  }
  let records;
  if (isIP(hostname)) {
    records = [{ address: hostname, family: isIP(hostname) }];
  } else {
    try {
      const resolve = options.resolve || defaultResolve;
      records = await withTimeout(Promise.resolve().then(() => resolve(hostname)), options.dnsTimeoutMs || 2000);
    } catch (error) {
      const wrapped = error.code === "ETIMEDOUT" || error.name === "TimeoutError"
        ? new ProbeError("timeout", "dns")
        : new ProbeError("dns_unresolved", "dns");
      wrapped.hostname = hostname;
      throw wrapped;
    }
  }
  if (!Array.isArray(records) || records.length === 0) {
    const error = new ProbeError("dns_unresolved", "dns");
    error.hostname = hostname;
    throw error;
  }
  const judged = records.map((record) => ({
    address: record.address,
    family: Number(record.family || isIP(record.address)),
    judgment: assessAddress(record.address),
  }));
  const blocked = judged.find((record) => record.judgment.reason !== "public" && !(options.testMode === true && record.judgment.reason === "loopback"));
  if (blocked) {
    const error = new ProbeError("ssrf_blocked", blocked.judgment.reason);
    error.hostname = hostname;
    throw error;
  }
  const chosen = judged[0];
  const port = url.port ? Number(url.port) : (url.protocol === "https:" ? 443 : 80);
  return {
    hostname,
    address: chosen.address,
    family: chosen.family,
    protocol: url.protocol,
    port,
    path: `${url.pathname || "/"}${url.search}`,
    origin: url.origin,
  };
}
