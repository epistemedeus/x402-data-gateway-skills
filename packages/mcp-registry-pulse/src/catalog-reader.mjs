// SPDX-License-Identifier: MIT
// Catalog reader. Accepts spec versions 0.9 and 1.0. Entry display names are
// optional. A locator is exactly one of url or data. Server cards omit specVersion.

function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function hasUrl(entry) {
  return typeof entry.url === "string" && entry.url.trim().length > 0;
}

function hasData(entry) {
  if (!Object.prototype.hasOwnProperty.call(entry, "data")) return false;
  const data = entry.data;
  if (data == null) return false;
  if (typeof data === "string") return data.trim().length > 0;
  return true;
}

export function readCatalog(value) {
  const errors = [];
  if (!isPlainObject(value)) {
    return { ok: false, specVersion: null, acceptedVersion: null, entries: 0, errors: ["catalog_shape"] };
  }
  const specVersion = typeof value.specVersion === "string" ? value.specVersion : null;
  const acceptedVersion = specVersion === "0.9" || specVersion === "1.0" ? specVersion : null;
  if (!acceptedVersion) errors.push("spec_version");
  if (!Array.isArray(value.entries)) {
    errors.push("entries");
  } else {
    value.entries.forEach((entry, index) => {
      if (!isPlainObject(entry)) {
        errors.push(`entry_shape:${index}`);
        return;
      }
      if (typeof entry.identifier !== "string" || entry.identifier.trim().length === 0) {
        errors.push(`entry_identifier:${index}`);
      }
      if (typeof entry.type !== "string" || entry.type.trim().length === 0) {
        errors.push(`entry_type:${index}`);
      }
      const urlPresent = hasUrl(entry);
      const dataPresent = hasData(entry);
      if (urlPresent === dataPresent) errors.push(`entry_locator:${index}`);
      if (Object.prototype.hasOwnProperty.call(entry, "displayName") && typeof entry.displayName !== "string") {
        errors.push(`entry_display_name:${index}`);
      }
    });
  }
  if (Object.prototype.hasOwnProperty.call(value, "host")) {
    const host = value.host;
    if (!isPlainObject(host) || typeof host.displayName !== "string" || host.displayName.trim().length === 0) {
      errors.push("host_display_name");
    }
  }
  return {
    ok: errors.length === 0,
    specVersion,
    acceptedVersion: errors.length === 0 ? acceptedVersion : null,
    entries: Array.isArray(value.entries) ? value.entries.length : 0,
    errors,
  };
}

export function looksLikeCatalog(value) {
  return isPlainObject(value) && (
    Object.prototype.hasOwnProperty.call(value, "specVersion")
    || Object.prototype.hasOwnProperty.call(value, "entries")
  );
}

export function isCardShaped(value) {
  if (!isPlainObject(value)) return false;
  const hasName = typeof value.name === "string" && value.name.trim().length > 0;
  const hasRemotes = Array.isArray(value.remotes);
  const hasSchema = typeof value.$schema === "string" && value.$schema.trim().length > 0;
  return hasName || hasRemotes || hasSchema;
}

export function readServerCard(value) {
  const errors = [];
  if (!isPlainObject(value)) {
    return { ok: false, hasSpecVersion: false, shaped: false, errors: ["card_shape"] };
  }
  const hasSpecVersion = Object.prototype.hasOwnProperty.call(value, "specVersion");
  const shaped = isCardShaped(value);
  if (!shaped) errors.push("card_shape");
  if (hasSpecVersion) errors.push("spec_version");
  return { ok: errors.length === 0, hasSpecVersion, shaped, errors };
}

export function catalogClass(value) {
  if (!looksLikeCatalog(value)) return "absent";
  const read = readCatalog(value);
  if (read.ok && read.acceptedVersion === "0.9") return "0_9";
  if (read.ok && read.acceptedVersion === "1.0") return "1_0";
  return "other";
}
