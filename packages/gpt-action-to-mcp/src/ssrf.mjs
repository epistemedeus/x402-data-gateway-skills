const HOSTNAME =
  /^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}\.?$/i;

const BLOCKED_SUFFIXES = [
  ".localhost",
  ".localdomain",
  ".local",
  ".internal",
  ".onion",
  ".nip.io",
  ".sslip.io",
  ".localtest.me",
  ".vcap.me",
  ".lvh.me",
  ".traefik.me",
];

const TUNNEL_SUFFIXES = [
  ".ngrok.io",
  ".ngrok.app",
  ".ngrok.dev",
  ".ngrok-free.app",
  ".trycloudflare.com",
  ".loca.lt",
  ".localhost.run",
  ".localtunnel.me",
  ".serveo.net",
  ".bore.pub",
  ".pagekite.me",
];

const EXACT_HOSTS = new Set([
  "localhost",
  "localhost.localdomain",
  "ip6-localhost",
  "ip6-loopback",
]);

function blocked(reason, extra = {}) {
  return { blocked: true, allowCall: false, reason, ...extra };
}

function open(reason, allowCall) {
  return { blocked: false, allowCall, reason };
}

export function parseIpv4(text) {
  if (typeof text !== "string") return null;
  const parts = text.trim().split(".");
  if (parts.length < 1 || parts.length > 4) return null;
  const widths = { 1: [32], 2: [8, 24], 3: [8, 8, 16], 4: [8, 8, 8, 8] }[parts.length];
  let value = 0;
  for (let i = 0; i < parts.length; i += 1) {
    const token = parts[i];
    if (!/^(?:0x[0-9a-f]+|\d+)$/i.test(token)) return null;
    let part;
    if (/^0x/i.test(token)) part = Number.parseInt(token.slice(2), 16);
    else if (/^0[0-7]+$/.test(token)) part = Number.parseInt(token, 8);
    else part = Number.parseInt(token, 10);
    if (!Number.isInteger(part) || part < 0 || part >= 2 ** widths[i]) return null;
    value = value * 2 ** widths[i] + part;
  }
  if (value > 0xffffffff) return null;
  return value >>> 0;
}

function top(n, bits) {
  return (n >>> (32 - bits)) >>> 0;
}

export function classifyIpv4(value) {
  const parsed = typeof value === "number" ? value >>> 0 : parseIpv4(value);
  if (parsed === null || parsed === undefined) return { special: false, reason: "invalid-ip" };
  const n = parsed >>> 0;
  if (top(n, 8) === 0) return { special: true, reason: "this-network" };
  if (top(n, 8) === 10) return { special: true, reason: "private" };
  if (top(n, 12) === top(0xac100000, 12)) return { special: true, reason: "private" };
  if (top(n, 16) === top(0xc0a80000, 16)) return { special: true, reason: "private" };
  if (top(n, 10) === top(0x64400000, 10)) return { special: true, reason: "cgnat" };
  if (top(n, 8) === 127) return { special: true, reason: "loopback" };
  if (top(n, 16) === top(0xa9fe0000, 16)) return { special: true, reason: "link-local" };
  if (top(n, 24) === top(0xc0000000, 24)) return { special: true, reason: "ietf-protocol" };
  if (top(n, 24) === top(0xc0000200, 24)) return { special: true, reason: "documentation" };
  if (top(n, 24) === top(0xc6336400, 24)) return { special: true, reason: "documentation" };
  if (top(n, 24) === top(0xcb007100, 24)) return { special: true, reason: "documentation" };
  if (top(n, 15) === top(0xc6120000, 15)) return { special: true, reason: "benchmark-range" };
  if (top(n, 4) === top(0xe0000000, 4)) return { special: true, reason: "multicast" };
  if (top(n, 4) === top(0xf0000000, 4)) return { special: true, reason: "reserved" };
  return { special: false, reason: "public" };
}

function hexGroup(token) {
  if (!/^[0-9a-f]{1,4}$/i.test(token)) return null;
  return Number.parseInt(token, 16);
}

export function expandIpv6(text) {
  if (typeof text !== "string") return null;
  let host = text.trim().toLowerCase().replace(/^\[|\]$/g, "");
  const zone = host.indexOf("%");
  if (zone >= 0) host = host.slice(0, zone);
  const dotted = host.lastIndexOf(".");
  if (dotted >= 0) {
    const colon = host.lastIndexOf(":");
    if (colon < 0) return null;
    const v4 = parseIpv4(host.slice(colon + 1));
    if (v4 === null) return null;
    const hi = (v4 >>> 16).toString(16);
    const lo = (v4 & 0xffff).toString(16);
    host = `${host.slice(0, colon)}:${hi}:${lo}`;
  }
  const halves = host.split("::");
  if (halves.length > 2) return null;
  const left = halves[0] === "" ? [] : halves[0].split(":");
  const right = halves.length === 2 ? (halves[1] === "" ? [] : halves[1].split(":")) : [];
  if (halves.length === 1 && left.length !== 8) return null;
  const missing = 8 - left.length - right.length;
  if (halves.length === 2 && missing < 1) return null;
  if (halves.length === 1 && missing !== 0) return null;
  const groups = [...left, ...Array(Math.max(missing, 0)).fill("0"), ...right];
  if (groups.length !== 8) return null;
  const out = groups.map(hexGroup);
  if (out.some((item) => item === null)) return null;
  return out;
}

function embedDecision(value, carrier, allowPublicCarrier) {
  const kind = classifyIpv4(value);
  if (kind.special) return { special: true, reason: kind.reason, carrier };
  if (allowPublicCarrier) return { special: false, reason: "public", carrier };
  return { special: true, reason: carrier, carrier };
}

export function classifyIpv6(text) {
  const g = Array.isArray(text) ? text : expandIpv6(text);
  if (!g || g.length !== 8) return { special: true, reason: "invalid-ip" };
  const zero = g.every((item) => item === 0);
  if (zero) return { special: true, reason: "unspecified" };
  if (g.slice(0, 7).every((item) => item === 0) && g[7] === 1) {
    return { special: true, reason: "loopback" };
  }
  if (g[0] === 0x2001 && g[1] === 0) return { special: true, reason: "teredo" };
  if (g[0] === 0x2001 && g[1] === 0x0db8) return { special: true, reason: "documentation" };
  if (g[0] === 0x0100 && g[1] === 0 && g[2] === 0 && g[3] === 0) {
    return { special: true, reason: "discard" };
  }
  if ((g[0] & 0xff00) === 0xff00) return { special: true, reason: "multicast" };
  if ((g[0] & 0xffc0) === 0xfe80) return { special: true, reason: "link-local" };
  if ((g[0] & 0xffc0) === 0xfec0) return { special: true, reason: "site-local" };
  if ((g[0] & 0xfe00) === 0xfc00) return { special: true, reason: "ula" };
  if (g[0] === 0x2001 && (g[1] & 0xfff0) === 0x0010) return { special: true, reason: "orchid" };
  if (g[0] === 0x2001 && (g[1] & 0xfff0) === 0x0020) return { special: true, reason: "orchid" };
  if (g[0] === 0x2001 && g[1] === 0x0002 && g[2] === 0) return { special: true, reason: "benchmark-range" };
  if ((g[0] & 0xffff) === 0x3ffe) return { special: true, reason: "6bone" };
  if ((g[4] === 0x0000 || g[4] === 0x0200) && g[5] === 0x5efe) {
    const embed = ((g[6] << 16) | g[7]) >>> 0;
    return embedDecision(embed, "isatap", false);
  }
  if (g.slice(0, 5).every((item) => item === 0) && g[5] === 0xffff) {
    const embed = ((g[6] << 16) | g[7]) >>> 0;
    return embedDecision(embed, "ipv4-mapped", false);
  }
  if (g.slice(0, 4).every((item) => item === 0) && g[4] === 0xffff && g[5] === 0) {
    const embed = ((g[6] << 16) | g[7]) >>> 0;
    return embedDecision(embed, "ipv4-translated", false);
  }
  if (g.slice(0, 6).every((item) => item === 0)) {
    const embed = ((g[6] << 16) | g[7]) >>> 0;
    return embedDecision(embed, "ipv4-compatible", false);
  }
  if (g[0] === 0x0064 && g[1] === 0xff9b && g.slice(2, 6).every((item) => item === 0)) {
    const embed = ((g[6] << 16) | g[7]) >>> 0;
    return embedDecision(embed, "nat64", true);
  }
  if (g[0] === 0x0064 && g[1] === 0xff9b) return { special: true, reason: "nat64-prefix" };
  if (g[0] === 0x2002) {
    const embed = ((g[1] << 16) | g[2]) >>> 0;
    return embedDecision(embed, "6to4", false);
  }
  return { special: false, reason: "public" };
}

export function classifyIp(text) {
  if (typeof text !== "string") return { special: true, reason: "invalid-ip" };
  const raw = text.trim();
  if (raw.includes(":") || raw.startsWith("[")) {
    const kind = classifyIpv6(raw);
    return { special: kind.special !== false, reason: kind.reason };
  }
  const parsed = parseIpv4(raw);
  if (parsed === null) return { special: true, reason: "invalid-ip" };
  const kind = classifyIpv4(parsed);
  return { special: kind.special, reason: kind.reason };
}

function endsWith(host, suffix) {
  return host === suffix.slice(1) || host.endsWith(suffix);
}

export function classifyHost(hostname) {
  if (typeof hostname !== "string" || !hostname) return blocked("invalid-host");
  let host = hostname.normalize("NFKC").trim().toLowerCase();
  host = host.replace(/^\[|\]$/g, "");
  const zone = host.indexOf("%");
  if (zone >= 0) host = host.slice(0, zone);
  if (host.endsWith(".")) host = host.slice(0, -1);
  if (!host || host.includes(" ") || host.includes('"') || host.includes("'")) {
    return blocked("invalid-host");
  }
  if (host.includes(":")) {
    const kind = classifyIpv6(host);
    if (kind.special !== false) return blocked(kind.reason, { family: "ipv6" });
    return { blocked: false, allowCall: false, reason: "public-ip", family: "ipv6", host };
  }
  if (/^\d/.test(host) || host.includes(".")) {
    const v4 = parseIpv4(host);
    if (v4 !== null && host.split(".").every((part) => /^(?:0x[0-9a-f]+|\d+)$/i.test(part))) {
      const kind = classifyIpv4(v4);
      if (kind.special) return blocked(kind.reason, { family: "ipv4" });
      return { blocked: false, allowCall: false, reason: "public-ip", family: "ipv4", host };
    }
  }
  if (EXACT_HOSTS.has(host)) return blocked("localhost");
  if (BLOCKED_SUFFIXES.some((suffix) => endsWith(host, suffix))) return blocked("localhost");
  if (TUNNEL_SUFFIXES.some((suffix) => endsWith(host, suffix))) return blocked("tunnel");
  if (!HOSTNAME.test(host)) return blocked("invalid-host");
  return { blocked: false, allowCall: false, reason: "public-name", host };
}

export function classifyUrl(input, options = {}) {
  let url;
  try {
    url = new URL(input);
  } catch {
    return blocked("invalid-url");
  }
  const scheme = url.protocol.replace(":", "");
  if (scheme !== "https" && scheme !== "http") return blocked("scheme");
  if (url.username || url.password) return blocked("userinfo");
  const secret = ["token", "key", "secret", "password", "access_token", "api_key"];
  for (const name of url.searchParams.keys()) {
    if (secret.includes(name.toLowerCase())) return blocked("credential-query");
  }
  const host = classifyHost(url.hostname);
  if (host.blocked) return { ...host, scheme };
  const allowCall = scheme === "https" || (scheme === "http" && options.allowHttp === true);
  const reason = scheme === "https" ? "https" : "cleartext";
  return open(allowCall ? reason : "cleartext", allowCall);
}
