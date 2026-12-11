// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

const EXTRA = new Set([
  0x061c,
  0x200b, 0x200c, 0x200d, 0x200e, 0x200f,
  0x202a, 0x202b, 0x202c, 0x202d, 0x202e,
  0x2066, 0x2067, 0x2068, 0x2069,
  0xfeff,
]);

export function isUnsafeCodePoint(cp) {
  if (EXTRA.has(cp)) return true;
  if (cp <= 0x1f) return true;
  if (cp >= 0x7f && cp <= 0x9f) return true;
  return false;
}

export function formatCodePoint(cp) {
  return `U+${cp.toString(16).toUpperCase().padStart(4, "0")}`;
}

export function inspectString(value) {
  const text = String(value);
  let clean = "";
  const codepoints = [];
  for (const char of text) {
    const cp = char.codePointAt(0);
    if (isUnsafeCodePoint(cp)) codepoints.push(formatCodePoint(cp));
    else clean += char;
  }
  return { clean, codepoints };
}

export function inspectManifest(value) {
  const findings = [];
  const sanitized = sanitize(value, "$", findings);
  return { sanitized, findings };
}

function sanitize(value, path, findings) {
  if (typeof value === "string") {
    const inspected = inspectString(value);
    if (inspected.codepoints.length) {
      findings.push({
        code: "chatgpt_bidi_or_control_char",
        severity: "error",
        path,
        message: `Removed ${inspected.codepoints.length} invisible or control character(s)`,
        codepoints: inspected.codepoints,
      });
    }
    return inspected.clean;
  }
  if (Array.isArray(value)) {
    return value.map((item, index) => sanitize(item, `${path}[${index}]`, findings));
  }
  if (value && typeof value === "object") {
    const out = {};
    for (const [key, child] of Object.entries(value)) {
      const keyScan = inspectString(key);
      if (keyScan.codepoints.length) {
        findings.push({
          code: "chatgpt_bidi_or_control_char",
          severity: "error",
          path,
          message: `Removed ${keyScan.codepoints.length} invisible or control character(s) from a key`,
          codepoints: keyScan.codepoints,
        });
      }
      out[keyScan.clean] = sanitize(child, `${path}.${keyScan.clean}`, findings);
    }
    return out;
  }
  return value;
}
